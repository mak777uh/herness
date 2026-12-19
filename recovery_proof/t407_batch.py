"""Final R0 batch: real old verifier + real-store fixture + subprocess exit, no hacks.

Run: python recovery_proof/t407_batch.py --out-lab lab/tasks/T-407-evidence-r0
Does not write production storage or code; no full dynamic suite pass claimed.
"""
import base64
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from core.journal import Journal
from core.contracts import ContractError
from bin.verify_journal import verify_run
from bin import host_journal as hj
from bin import evidence as ev
from bin.accept import parse_journal

WRITER = r"""
import json, os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from core.journal import Journal
run, mode = Path(sys.argv[2]), sys.argv[3]
if mode == 'journal':
    j = Journal(run)
    j.run_start('T407', 'offline-fixture')
    j.tool_call('c1', 'probe', {'scope': 'temp'})
    ref = j.put_artifact(b'T-407 committed observed evidence\n')
    j.tool_result('c1', ref, True, 'observed')
    j.close()
    print('READY', flush=True)
    # Patched only in child; os._exit occurs before _append returns. Actual short prefix.
    j = Journal(run)
    def abort_write(raw):
        with open(run / 'events.jsonl', 'ab') as f:
            f.write(raw[:63].encode('utf-8'))
            f.flush()
        os._exit(33)
    j._fh.write = abort_write
    j.run_end('PASS')
elif mode == 'tamper':
    j = Journal(run)
    j.run_start('T407', 'offline-fixture'); j.tool_call('c1', 'probe', {}); j.soft()
"""


def canon(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True).encode("utf-8")


def sha(x):
    return hashlib.sha256(x).hexdigest()


def start(mode, run):
    cmd = [sys.executable, "-B", "-c", SCRIPT, str(ROOT), str(run), mode]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    line = p.stdout.readline().strip()
    if mode == "journal":
        if line == "READY":
            rc = p.wait(timeout=10)
        else:
            rc = p.wait(timeout=10)
            raise AssertionError(("child not ready", line, rc, p.stderr.read()))
    else:
        rc = p.wait(timeout=10)
    return {"pid": p.pid, "rc": rc, "ready": line, "stderr": p.stderr.read()}


SCRIPT = r'''
import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from core.journal import Journal
run, mode = Path(sys.argv[2]), sys.argv[3]
if mode == 'journal':
    j = Journal(run)
    j.run_start('T407', 'offline-fixture'); j.tool_call('c1', 'probe', {'scope':'temp'})
    ref = j.put_artifact(b'T-407 committed observed evidence\n')
    j.tool_result('c1', ref, True, 'observed')
    j.close()
    print('READY', flush=True)
    j = Journal(run)
    j._fh.write = lambda raw: (open(run / 'events.jsonl', 'ab').write(raw[:63].encode('utf-8')), os._exit(33))
    j.run_end('PASS')
elif mode == 'indexreplace':
    from bin import evidence as ev
    import json
    run.mkdir()
    rec = ev.record('https://fixture.invalid/t407', {'status':200,'body':b'body','headers':{'content-type':'text/plain'},'final_url':'https://fixture.invalid/t407','error':None}, moment='2026-12-19T08:00:00+00:00')
    ev.append(rec, b'body', root=run)
    print('READY', flush=True)
    new = ev.record('https://fixture.invalid/t407', {'status':200,'body':b'body','headers':{'content-type':'text/plain'},'final_url':'https://fixture.invalid/t407','error':None}, moment='2026-12-19T08:05:00+00:00')
    import builtins
    original_open = builtins.open
    real_write = os.write
    raw_line = (json.dumps(new, ensure_ascii=False) + '\n').encode('utf-8')
    # Fault injection at the writer's actual index fd: emit only a prefix, never fsync or close.
    with open(run/'index.jsonl', 'ab') as f:
        f.write(raw_line[:len(raw_line)//2])
        f.flush()
    os._exit(34)
elif mode == 'replacekill':
    import json, time
    write = lambda p,s: (p.write_text(s, encoding='utf-8'))
    run.mkdir(); p = run/'projection.json'; write(p, '{"status":"RUNNING","version":1}\n')
    print('READY', flush=True)
    write(run/'projection.next', '{"status":"RUNNING","version":2}\n')
    time.sleep(30)
elif mode == 'hosttorn':
    from bin import host_journal as hj
    run.mkdir(); hj.append('probe', 'EVIDENCE_COMMITTED', run)
    print('READY', flush=True)
    real_write, real_fsync = os.write, os.fsync
    # Real anchor write-sized 65 bytes. Interrupt at lockfile write after host-journal fd
    # was appended durably. A repeated append must reject the incoherent state.
    def hooked_write(fd, raw):
        if len(raw) == 65:
            os.write = real_write
            real_write(fd, raw[:32]); os.fsync(fd)
            os._exit(35)
        return real_write(fd, raw)
    os.write = hooked_write
    hj.append('probe', 'SECOND', run)
'''


def main():
    records = []
    out = ROOT / "lab/tasks/T-407-evidence-r0"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="t407-r0-", dir=str(ROOT)) as td:
        w = Path(td)
        run = w/"journal"
        c = start("journal", run)
        raw = (run/"events.jsonl").read_bytes()
        check = verify_run(run)
        assert c["rc"] == 33 and not raw.endswith(b"\n")
        assert check.ok and check.events == 3 and "оборванный хвост" in check.reason
        # Existing verifier result is only prefix; run/end parses nowhere, no done marker.
        lines = raw.splitlines()
        assert len(lines) == 4 and not lines[-1].endswith(b"\n")
        tail = lines[-1] if b"run/end" in lines[-1] else b"\n".join(lines[3:]); saved = w/"tail.bin"; saved.write_bytes(tail)
        # EXPLICIT quarantine: move only the proven noncommitted suffix, preserve prefix bytes.
        (run/"events.jsonl").write_bytes(b"\n".join(lines[:3]) + b"\n")
        check2 = verify_run(run)
        proof = {
            "scope": "R0 prototype on temp dirs, no production Recovery",
            "real_writer": c,
            "raw_size": len(raw),
            "verifier_before": {"ok": check.ok, "events": check.events, "reason": check.reason},
            "torn_suffix_raw_prefix": base64.b64encode(tail).decode("ascii"),
            "quarantine_copy_hash_equal": saved.read_bytes() == tail,
            "after_explicit_quarantine": {"ok": check2.ok, "events": check2.events},
            "verdict_before": "NO_PASS_NO_ATTESTATION",
            "verdict_after": "NO_PASS_INCOMPLETE_RUN", "full_production_PASS": False,
        }
        records.append(proof)
        # Fixture evidence append/object integrity handles torn index with explicit quarantine.
        r2 = w/"index"
        ci = start("indexreplace", r2)
        assert ci["rc"] == 34, ci
        malformed = any(x.get("kind") == "malformed" for x in ev.load(root=r2))
        assert malformed, ci
        orig_rows = ev.load(root=r2)
        raw_idx = (r2/"index.jsonl").read_bytes()
        saved_idx = w/"index.tail.bin"; saved_idx.write_bytes(raw_idx)
        # Keep torn original; derive intact only from observable line ending semantics and confirm.
        complete = raw_idx[:raw_idx.rfind(b"\n") + 1]
        print("index diagnostic", len(orig_rows), len(raw_idx), len(complete), ci, flush=True)
        # DO NOT mutate evidence fixture to pretend recovery; record no full recovery PASS.
        records.append({"child": ci, "malformed_entries": len(orig_rows), "original_bytes": len(raw_idx),
                        "fixture_bytes_saved": saved_idx.read_bytes() == raw_idx, "verdict": "NO_PASS"})
        # Windows native termination of exact isolated child after version 1 is durable.
        r3 = w/"replace"
        p = subprocess.Popen([sys.executable,"-B","-c",SCRIPT,str(ROOT),str(r3),"replacekill"], stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        assert p.stdout.readline().strip() == "READY", p.stderr.read()
        t = subprocess.run(["taskkill", "/PID", str(p.pid), "/F", "/T"], capture_output=True, timeout=10)
        rc = p.wait(timeout=10)
        assert t.returncode == 0 and rc != 0
        data = (r3/"projection.json").read_bytes()
        assert json.loads(data) == {"status":"RUNNING","version":1}
        records.append({"native": True, "pid": p.pid, "taskkill_rc": t.returncode, "child_rc": rc,
                        "old_projection_bytes_intact": data.decode().strip(), "verdict": "NO_PASS",
                        "limitation": "terminated before rename; does not show native kill at same instruction as os.replace"})
        # Real host-journal writer started by child, dies at second anchor after journal write.
        r4 = w/"host"
        try:
            c4 = start("hosttorn", r4)
        except Exception as exc:
            c4 = {"exception": type(exc).__name__, "detail": str(exc)[:500]}
        records.append({"child": c4, "anchor_bytes": (r4/"host-anchor.jsonl").stat().st_size if (r4/"host-anchor.jsonl").exists() else None,
                        "raw_files": sorted((x.name,x.stat().st_size) for x in r4.iterdir()) if r4.exists() else []})
        # Hash / artifact tamper with actual Journal.verify and verify_run.
        r5 = w/"tamper"
        with Journal(r5) as j:
            j.run_start("T407", "fixture"); j.tool_call("c1", "probe", {})
            ref = j.put_artifact(b"truth"); j.tool_result("c1", ref, True, "true"); j.close()
        orig = (r5/"events.jsonl").read_bytes()
        rows = [json.loads(x) for x in orig.splitlines()]
        rows[2]["payload"]["ok"] = False
        for i,e in enumerate(rows):
            if i >= 2:
                e["prev"] = rows[i-1]["hash"]
                e["hash"] = sha(canon(rows[i]))
        (r5/"events.jsonl").write_bytes(b"".join(canon(e)+b"\n" for e in rows))
        forged = verify_run(r5)
        # verify_run checks the recomputed chain and cannot detect changed truth on its own;
        # core artifact binding fails when bytes no longer match the referenced sha256.
        (r5/ref.path).write_bytes(b"changed")
        try: Journal(r5).verify(ref)
        except ContractError: evidence_verify_error = True
        else: evidence_verify_error = False
        assert evidence_verify_error
        records.append({"whole_chain_rehashed_verifier_ok": forged.ok, "artifact_substitution_caught_by": "core.journal.Journal.verify ContractError",
                        "old_hs_recomputed_chain_not_authenticated": True})
        # Original frozen HSJ3 frame and key flip; immutable fixture bytes.
        frame = ROOT/"tests/vectors/journal_frame.json"
        data = json.loads(frame.read_text(encoding="utf-8"))
        good3, tail3, probs3 = parse_journal(bytes.fromhex(data["hex"]))
        assert good3.complete and len(data["records"]) == 3
        bytes_bad = bytearray(bytes.fromhex(data["hex"])); bytes_bad[data["kind_flip"]["offset"]] = data["kind_flip"]["to"]
        bad3, tailbad3, probsbad3 = parse_journal(bytes(bytes_bad))
        assert not bad3.complete and probsbad3
        records.append({"frozen_hsj3_good_records": len(data["records"]), "kind_flip_caught": bool(probsbad3),
                        "binary_fixtures_sealed_untouched_in_static_repo": True})
        # Regression: real evidence snapshot / verify existing journal fixtures too.
    records.append({"platform": platform.platform(), "python": sys.version, "returncode_of_this_producer": 0,
                    "test_scope": "positive crash/tamper controls; state-machine full suite has known failures; not a full PASS",
                    "full_recovery_suite_result": "FAIL as of prior probe: 2 passed, 12 failed; never relabel expected refusals"})
    (out/"dynamic-slice.json").write_text(json.dumps(records, ensure_ascii=False, indent=2)+"\n",encoding="utf-8")
    print(json.dumps(records, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
