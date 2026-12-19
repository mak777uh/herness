"""T-402: host anchor T-309 minimal slice — owner-signed Merkle head,
prereg digests, external verification, HSJ3 pre/post hashes, rewritten-history
and rollback negative controls."""
from __future__ import annotations

import hashlib
import json
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import host_anchor as ha  # noqa: E402
from bin import host_anchor_verify as hv  # noqa: E402
from bin import hsj2  # noqa: E402

CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object, detail: str = "") -> None:
    if not ok and detail:
        name = f"{name} ({detail[:160]})"
    CASES.append((name, bool(ok)))


def run_verify(verifier: Path, journal: Path, ledger: Path, pub: Path,
               prereg_name: str | None, prereg_path: Path | None, *, agent_root=ROOT):
    cmd = [sys.executable, str(verifier), "--journal", str(journal),
           "--ledger", str(ledger), "--owner-pub", str(pub),
           "--agent-root", str(agent_root), "--json"]
    if prereg_name is not None and prereg_path is not None:
        cmd += ["--prereg", f"{prereg_name}={prereg_path}"]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=60)
    try:
        report = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError:
        report = {"ok": False, "code": "NOT_JSON", "detail": proc.stdout + proc.stderr}
    return proc.returncode, report, proc.stderr


def events_from(data: bytes):
    j = hv.parse_hsj3(data)
    return [(r.kind, r.payload.decode("utf-8")) for r in j.records]


with tempfile.TemporaryDirectory(prefix="t402-host-") as td:
    base = Path(td)
    host = base / "host"
    host.mkdir()
    seed = secrets.token_bytes(32)
    signer = hv.signing_key_from_seed(seed)
    pub_raw = signer.public
    seed_path = host / "owner.seed"
    pub_path = host / "owner.pub"
    seed_path.write_text(seed.hex() + "\n", encoding="ascii")
    pub_path.write_text(pub_raw.hex() + "\n", encoding="ascii")
    verifier = host / "verify_host_anchor.py"
    install = subprocess.run(
        [sys.executable, str(ROOT / "bin" / "host_anchor.py"), "install-verifier",
         "--host-dir", str(host), "--agent-root", str(ROOT), "--json"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    check("T-402 install-verifier copies pinned verifier outside agent root",
          install.returncode == 0 and verifier.exists()
          and json.loads(install.stdout or "{}").get("verifier") == str(verifier))
    prereg = base / "T402-PREREG.json"
    prereg.write_text('{"task":"T-402","prereg":"fixture"}\n', encoding="utf-8")

    journal = base / "journal.bin"
    journal.write_bytes(hsj2.journal([(1, "run/start t402")]))
    pre = hv.append_pre_evidence(
        journal, op_id="op-1", run_id="run-1", args_digest="1" * 64,
        base_hash="2" * 64, pre_workspace_digest="2" * 64,
        cell_id="cell-1", tool="apply",
    )
    post = hv.append_post_evidence(
        journal, pre, post_workspace_digest="3" * 64, new_base_hash="3" * 64,
        changed_paths=["a.txt"], diff_summary_bytes=4, tool_status="ok",
    )
    check("T-402 HSJ3 pre/post evidence appended in sequence with digests",
          pre["seq"] == 2 and post["seq"] == 3
          and post["evidence"]["pre_seq"] == pre["seq"]
          and post["evidence"]["pre_evidence_digest"] == pre["digest"]
          and post["evidence"]["post_hash"] == hashlib.sha256(
              hv.canonical({k: v for k, v in post["evidence"].items()
                            if k != "post_hash"})).hexdigest()
          and not hv.verify_evidence_pairs(hv.parse_hsj3(journal.read_bytes()).records))

    ledger = host / "anchor.jsonl"
    cp1 = ha.append_anchor(
        journal, ledger, seed_path, [prereg], verifier_path=verifier,
        agent_root=ROOT, run_id="run-1", at="2026-12-19T05:00:00Z", reason="T-402 test",
    )
    check("T-402 owner-signed checkpoint is real Ed25519, not self-hash",
          cp1["anchor_seq"] == 1 and cp1["signature"].startswith("ed25519:")
          and cp1["signature"].split(":", 1)[1] != cp1["anchor_id"]
          and len(cp1["prereg_digests"]) == 1
          and cp1["prereg_digests"][0]["sha256"] == hashlib.sha256(prereg.read_bytes()).hexdigest()
          and cp1["leaf_count"] == 3)
    rc, report, err = run_verify(verifier, journal, ledger, pub_path, "T402-PREREG.json", prereg)
    check("T-402 external verifier: valid signed Merkle anchor + prereg + pre/post passes",
          rc == 0 and report.get("ok") is True and report.get("code") == "ANCHORED"
          and report.get("merkle_root") == cp1["merkle_root"]
          and report.get("anchor_seq") == 1 and report.get("leaf_count") == 3
          and report.get("prereg_digests") == cp1["prereg_digests"], err)

    # NC-01: rewrite journal payload and recompute every HSJ3 CRC; original signed
    # anchor must reject it (CRC alone is not authenticity).
    revised = events_from(journal.read_bytes())
    revised[0] = (revised[0][0], "run/start EVIL")  # same byte length as run/start t402
    rewritten = base / "rewritten.bin"
    rewritten.write_bytes(hsj2.journal(revised))
    check("T-402 rewritten HSJ3 CRCs are individually valid",
          not hv.parse_hsj3(rewritten.read_bytes()).tail
          and hashlib.sha256(rewritten.read_bytes()).hexdigest()
          != hashlib.sha256(journal.read_bytes()).hexdigest())
    rc, report, _ = run_verify(verifier, rewritten, ledger, pub_path, "T402-PREREG.json", prereg)
    check("T-402 rewritten CRC history fails with ANCHOR_MISMATCH",
          rc == 1 and report.get("ok") is False and report.get("code") == "ANCHOR_MISMATCH")

    # NC-02: valid older prefix must fail, not silently pass.
    full = hv.parse_hsj3(journal.read_bytes())
    rollback_bytes = journal.read_bytes()[:8 + sum(len(r.raw) for r in full.records[:-1])]
    rollback = base / "rollback.bin"
    rollback.write_bytes(rollback_bytes)
    rc, report, _ = run_verify(verifier, rollback, ledger, pub_path, "T402-PREREG.json", prereg)
    check("T-402 older valid prefix fails ROLLBACK_DETECTED",
          rc == 1 and report.get("code") == "ROLLBACK_DETECTED")

    # NC-05: forged/self-hash signature must fail Ed25519 verification.
    lines = ledger.read_text(encoding="utf-8").splitlines()
    forged_cp = json.loads(lines[0])
    forged_cp["signature"] = "ed25519:" + forged_cp["anchor_id"]
    forged_ledger = host / "forged-anchor.jsonl"
    forged_ledger.write_text(json.dumps(forged_cp, ensure_ascii=False, separators=(",", ":")) + "\n",
                             encoding="utf-8")
    rc, report, _ = run_verify(verifier, journal, forged_ledger, pub_path, "T402-PREREG.json", prereg)
    check("T-402 self-hash/forged signature fails ANCHOR_INVALID",
          rc == 1 and report.get("code") == "ANCHOR_INVALID")

    # Prereg digest is bound by the signature: changed/missing prereg must fail.
    changed_prereg = base / "T402-PREREG-changed.json"
    changed_prereg.write_text('{"task":"T-402","prereg":"tampered"}\n', encoding="utf-8")
    rc, report, _ = run_verify(verifier, journal, ledger, pub_path, "T402-PREREG.json", changed_prereg)
    rc_missing, report_missing, _ = run_verify(verifier, journal, ledger, pub_path, None, None)
    check("T-402 prereg digest mismatch/missing fails closed",
          rc == 1 and report.get("code") == "PREREG_MISMATCH"
          and rc_missing == 1 and report_missing.get("code") == "PREREG_MISSING")

    # Verify path boundary: repo verifier, owner key or ledger inside agent root refused.
    rc_repo, report_repo, _ = run_verify(
        ROOT / "bin" / "host_anchor_verify.py", journal, ledger, pub_path,
        "T402-PREREG.json", prereg)
    check("T-402 verifier inside agent-writable root is refused",
          rc_repo == 1 and report_repo.get("code") == "VERIFIER_INSIDE_AGENT_WRITABLE")
    rc_trust, report_trust, _ = run_verify(
        verifier, journal, ledger, ROOT / "NOT-CLAIMED.md", "T402-PREREG.json", prereg)
    check("T-402 trust material inside agent-writable root is refused",
          rc_trust == 1 and report_trust.get("code") == "TRUST_INSIDE_AGENT_WRITABLE")
    try:
        ha.append_anchor(journal, ROOT / "t402-should-not-exist.jsonl", seed_path,
                         [prereg], verifier_path=verifier, agent_root=ROOT)
        ledger_refused = False
    except hv.HostAnchorError as exc:
        ledger_refused = exc.code == "TRUST_INSIDE_AGENT_WRITABLE"
    check("T-402 signer refuses a ledger path inside agent-writable root",
          ledger_refused and not (ROOT / "t402-should-not-exist.jsonl").exists())

    # Append a second checkpoint: anchor ledger is append-only/chained; latest
    # anchor covers the new prefix, previous signed checkpoint stays present.
    hv.append_hsj3_data(journal, b"post-anchor note")
    cp2 = ha.append_anchor(
        journal, ledger, seed_path, [prereg], verifier_path=verifier,
        agent_root=ROOT, run_id="run-1", at="2026-12-19T05:01:00Z", reason="new prefix",
    )
    rc2, report2, _ = run_verify(verifier, journal, ledger, pub_path, "T402-PREREG.json", prereg)
    ledger_rows = ledger.read_text(encoding="utf-8").splitlines()
    check("T-402 second checkpoint chains prev_anchor_digest and verifies latest",
          len(ledger_rows) == 2 and cp2["anchor_seq"] == 2
          and cp2["prev_anchor_digest"] == cp1["anchor_id"]
          and rc2 == 0 and report2.get("anchor_seq") == 2
          and report2.get("anchors_in_ledger") == 2)

    # Tampered earlier ledger line makes whole ledger invalid.
    tampered_ledger = host / "tampered-ledger.jsonl"
    rows = ledger.read_text(encoding="utf-8").splitlines()
    first = json.loads(rows[0]); first["reason"] = "tampered"
    tampered_ledger.write_text(
        json.dumps(first, ensure_ascii=False, separators=(",", ":")) + "\n" + rows[1] + "\n",
        encoding="utf-8")
    rc, report, _ = run_verify(verifier, journal, tampered_ledger, pub_path,
                               "T402-PREREG.json", prereg)
    check("T-402 tampered earlier ledger checkpoint fails ANCHOR_INVALID",
          rc == 1 and report.get("code") == "ANCHOR_INVALID")

    # T-309 NC-09/T-314: pre without post is incomplete even if signed/anchored.
    incomplete = base / "incomplete.bin"
    incomplete.write_bytes(hsj2.journal([(1, "run/start incomplete")]))
    hv.append_pre_evidence(
        incomplete, op_id="op-missing-post", run_id="run-2", args_digest="4" * 64,
        base_hash="5" * 64, pre_workspace_digest="5" * 64,
    )
    inc_ledger = host / "incomplete-anchor.jsonl"
    ha.append_anchor(incomplete, inc_ledger, seed_path, [prereg], verifier_path=verifier,
                     agent_root=ROOT, run_id="run-2", at="2026-12-19T05:02:00Z")
    rc, report, _ = run_verify(verifier, incomplete, inc_ledger, pub_path,
                               "T402-PREREG.json", prereg)
    check("T-402 pre without post fails EVIDENCE_INCOMPLETE",
          rc == 1 and report.get("code") == "EVIDENCE_INCOMPLETE")

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-402 host anchor: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
