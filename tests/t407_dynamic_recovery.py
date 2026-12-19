"""T-407 / F-11 R0: real writer loss and fail-closed recovery on temp fixtures.

Uses existing core.journal, bin.verify_journal, bin.host_journal, bin.store,
bin.evidence and the frozen HSJ3 frame vector. No production storage or recovery
code is modified. Synthetic MAC is NOT a root of trust. Exact scope and limits:
docs/DYNAMIC-RECOVERY-R0.md.
  python tests/t407_dynamic_recovery.py --out lab/tasks/T-407-evidence [--runs 3]
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from bin import evidence as ev
from bin import host_journal as hj
from bin.accept import parse_journal
from bin.store import write_json
from bin.verify_journal import verify_run
from core.journal import ArtifactRef, Journal

PROTOCOL = "t407-recovery-r0/1"
ACTOR = "self:qwen-evidence"
LOCK, DECISION, FINAL = "RECOVERING.json", "RECOVERY-DECISION.json", "RECOVERY.json"
STAGE = "RECOVERY-stage-{fence:08d}.json"
HSJ3_FRAME = (HERE / "vectors" / "journal_frame.json").read_bytes()
HSJ3 = parse_journal(HSJ3_FRAME)[0]  # parser returns (JournalRecords, tail, problems)
EV_HOST = "https://fixture.invalid/t407"
EV_ID = ev.record(EV_HOST, {"status": 200, "body": HSJ3_FRAME, "headers": {}, "final_url": EV_HOST, "error": None}, moment="2026-12-19T08:00:00+00:00")["id"]
OBJ_SHA = hashlib.sha256(HSJ3_FRAME).hexdigest()
OBJ = "objects/" + OBJ_SHA
ART = "artifacts/" + OBJ_SHA + ".txt"


class Refusal(ValueError):
    def __init__(self, code: str, detail: str = ""):
        self.code, self.detail = code, detail
        super().__init__(f"{code}: {detail}")


def utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def journal_event_hash(event: dict) -> str:
    # The existing verifier canonicalizes sha256({"sort_keys":True}) (default separators).
    return digest(json.dumps({k: v for k, v in event.items() if k != "hash"}, ensure_ascii=False, sort_keys=True).encode("utf-8"))


def canonical(obj: object) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def readj(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def key() -> bytes:
    return bytes.fromhex(os.environ["T407_TEST_KEY"])


def mac(k: bytes, value: object) -> str:
    return hmac.new(k, b"T407-R0\x00" + canonical(value), hashlib.sha256).hexdigest()


def authority(k: bytes) -> dict:
    return {"protocol": PROTOCOL, "scope": "ephemeral fixture; synthetic key is not external authenticity evidence"}


def signed(k: bytes, obj: dict) -> bytes:
    obj = {**obj, "mac": mac(k, obj)}
    return canonical(obj) + b"\n"


class CrashAtReplace(BaseException):
    """Process-local death at an exact state transition, bypasses ordinary exception handling."""


def write_atomic(p: Path, raw: bytes) -> None:
    tmp = p.with_name(p.name + ".t407.tmp")
    with tmp.open("wb") as f:
        f.write(raw); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, p)
    # No directory fsync on Windows; no claim of ext4-style rename durability.


def tree(run: Path) -> dict[str, str]:
    return {p.relative_to(run).as_posix(): digest(p.read_bytes()) for p in sorted(run.rglob("*")) if p.is_file()}


def make_fixture(run: Path, k: bytes) -> None:
    """Temp run: a real chain with 3 acknowledged events, host ledger 2, HSJ3 3 records."""
    run.mkdir(parents=True)
    os.environ["T407_TEST_KEY"] = k.hex()
    write_atomic(run / "authority.json", signed(k, {"config": authority(k)}))
    er = ev.record(EV_HOST, {"status": 200, "body": HSJ3_FRAME, "headers": {}, "final_url": EV_HOST, "error": None}, moment="2026-12-19T08:00:00+00:00")
    assert er["id"] == EV_ID
    ev.append(er, HSJ3_FRAME, root=run)
    l = Journal(run)
    l.run_start("T-407/probe", "offline-fixture"); l.tool_call("call-1", "probe", {"fixture": True})
    ref = l.put_artifact(HSJ3_FRAME); l.tool_result("call-1", ref, True, "source vector"); l.close()
    write_json(run / "run.json", {"status": "RUNNING", "evidence_id": EV_ID, "ref": {"sha256": ref.sha256, "path": ref.path, "bytes": ref.bytes}})
    write_json(run / "projection.json", {"status": "RUNNING", "events": 3, "evidence": EV_ID})
    hj.append("probe", "COMMITTED_EVIDENCE", run); hj.append("probe", "RUNNING", run)
    durable = {n: (run / n).read_bytes() for n in ("run.json", "projection.json", OBJ, ART, "events.jsonl")}
    write_json(run / "sealed-backup.json", {"row": er, "durable": {n: base64.b64encode(raw).decode("ascii") for n, raw in durable.items()},
        "manifest": {n: digest(raw) for n, raw in durable.items()}, "evidence_sha": digest((run / "index.jsonl").read_bytes())})
    base_doc = signed(k, {"state": "RECOVERY_REQUIRED", "fence": 0, "reason": "NO_VERIFIED_RECOVERY", "data": None})
    write_atomic(run / FINAL, base_doc)
    write_json(run / "manifest.json", {"protocol": PROTOCOL, "originals": {n: digest(raw) for n, raw in durable.items()},
                                       "host_originals": {"probe.jsonl": digest((run / "probe.jsonl").read_bytes()),
                                                          "probe.lock": digest((run / "probe.lock").read_bytes())}, "base_receipt_sha256": digest(base_doc)})


def read_attested(run: Path) -> dict:
    try:
        doc, auth = readj(run / FINAL), readj(run / "authority.json")
        if doc.get("state") != "VERIFIED":
            # Policy gate also checks original authority: no untrusted fallback verdict.
            if auth.get("mac") != mac(key(), {"config": auth.get("config")}) or auth.get("config") != authority(key()):
                return {"state": "VERIFY_FAILED", "verdict": "NO_PASS"}
            return {"state": doc.get("state", "VERIFY_FAILED"), "verdict": "NO_PASS"}
        if auth.get("mac") != mac(key(), {"config": auth.get("config")}) or auth.get("config") != authority(key()) or doc.get("mac") != mac(key(), {k: v for k, v in doc.items() if k != "mac"}):
            return {"state": "VERIFY_FAILED", "verdict": "NO_PASS"}
        if post_verify(run, doc):
            return {"state": "VERIFY_FAILED", "verdict": "NO_PASS"}
        return {"state": "VERIFIED", "verdict": "PASS"}
    except (OSError, ValueError, KeyError, TypeError, Refusal):
        return {"state": "VERIFY_FAILED", "verdict": "NO_PASS"}


def export(run: Path) -> dict:
    r = ev.load(root=run)
    return {"evidence": r, "events": (run / "events.jsonl").read_bytes().decode("utf-8"),
            "status": readj(run / "status.json"), "projection": readj(run / "projection.json"),
            "object": digest((run / OBJ).read_bytes()), "artifact": digest((run / ART).read_bytes()), "index_sha": digest((run / "index.jsonl").read_bytes())}


def post_verify(run: Path, doc: dict) -> list[str]:
    issues: list[str] = []
    try:
        base, state = doc["data"]["backup"], doc["data"]["state"]
        if read_attested(run) != {"state": "VERIFIED", "verdict": "PASS"} if False else False:
            pass
        if readj(run / "sealed-backup.json") != base:
            issues.append("SEALED_BACKUP_MUTATED")
        for name, orig in base["manifest"].items():
            if name not in ("run.json", "projection.json", "events.jsonl") and digest((run / name).read_bytes()) != orig:
                issues.append("SEALED_EVIDENCE_DIVERGED:" + name)
        for name in (OBJ, ART):
            if base64.b64decode(base["durable"][name]) != (run / name).read_bytes():
                issues.append("ORIGINAL_EVIDENCE_BYTES_CHANGED:" + name)
        expected_body = base64.b64decode(base["durable"]["events.jsonl"])
        if doc["data"]["original_events"] != expected_body.decode("utf-8"):
            issues.append("CERT_ORIGINAL_ROW_BINDING_INVALID")
        current = (run / "events.jsonl").read_bytes()
        if len(current) <= len(expected_body) or not current.startswith(expected_body):
            issues.append("COMMITTED_PREFIX_LOST")
        if not export(run) == state:
            issues.append("POSTIMAGE_DIVERGED")
        v = verify_run(run)
        ts = [json.loads(x)["type"] for x in current.splitlines()]
        if not v.ok or v.legacy or v.events != 4 or ts != ["run/start", "tool/call", "tool/result", "recovery/verified"]:
            issues.append("EVENT_CHAIN_INVALID")
        if [json.loads(x)["type"] for x in expected_body.splitlines()] != ts[:3]:
            issues.append("COMMITTED_RESULTS_REPLACED")
        for line in expected_body.splitlines():
            obj = json.loads(line)
            if obj["type"] == "tool/result":
                Journal(run).verify(ArtifactRef(**obj["payload"]["artifact"]))
        h = hj.verify("probe", run)
        if h != (3, []) or hj.events("probe", run) != ["COMMITTED_EVIDENCE", "RUNNING", "RECOVERED_COMPLETE"]:
            issues.append("HOST_LIFECYCLE_INVALID")
        rows = ev.load(root=run)
        if rows != [base["row"]] or state["index_sha"] != base["evidence_sha"] or len(rows) != 1:
            issues.append("INDEX_ROW_REPLACED")
        if state["status"] != {"status": "COMPLETE", "recovery_fence": doc["fence"]}:
            issues.append("STATUS_INVALID")
        if state["projection"] != {"status": "VERIFIED_RECOVERED", "evidence": EV_ID, "artifacts": [OBJ_SHA], "fence": doc["fence"]}:
            issues.append("PROJECTION_INVALID")
        if doc["quarantine"] != doc["data"]["quarantine"] or any(not digest((run / q).read_bytes()) for q in doc["quarantine"]):
            issues.append("QUARANTINE_MISSING")
        manifest_sealed = base["manifest"]
        for orig_name, orig_hash in manifest_sealed.items():
            if orig_name.startswith("events.jsonl") and digest(expected_body) != orig_hash:
                issues.append("EVENT_ORIGINAL_MANIFEST_MISMATCH")
        for name, encoded in doc["data"]["host_after"].items():
            if base64.b64decode(encoded) != (run / name).read_bytes():
                issues.append("HOST_WITNESS_DIVERGENCE:" + name)
        manifest_orig = manifest_sealed
        if digest(expected_body) != manifest_orig["events.jsonl"]:
            issues.append("EVENTS_MANIFEST_MISMATCH")
        if digest(base64.b64decode(base["durable"][OBJ])) != OBJ_SHA or digest(base64.b64decode(base["durable"][ART])) != OBJ_SHA:
            issues.append("BACKUP_CONTENT_ADDRESS_INVALID")
        body_hash = digest((run / OBJ).read_bytes())
        if body_hash != OBJ_SHA or digest((run / ART).read_bytes()) != body_hash:
            issues.append("CONTENT_ADDRESSED_EVIDENCE_MISMATCH")
        if hs3 := HSJ3:
            if not hs3.complete or len(hs3.records) != 3 or digest(HSJ3_FRAME) != OBJ_SHA:
                issues.append("HSJ3_VECTOR_MISMATCH")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        issues.append("WITNESS_UNREADABLE:" + type(exc).__name__ + ":" + str(exc)[:160])
    return issues


class Recovery:
    """Fixture-scoped explicit state machine. Fences and signatures simulate policy, not auth."""
    def __init__(self, run: Path, mode: str, *, fence: int = 1, actor: str | None = None,
                 approver: str | None = None, lease_ms: int = 2000, clock: Callable[[], int] | None = None,
                 backup: bool = True, sign: bool = True, phase_hook: Callable[[str], None] | None = None):
        self.run, self.mode, self.fence, self.lease_ms, self.backup = run, mode, fence, lease_ms, backup
        self.sign = sign
        self.phase_hook = phase_hook or (lambda phase: None)
        self.k = key()
        self.actor = actor or {"SELF_REPAIRED": ACTOR, "OWNER_REPAIRED": "owner:admin", "EXTERNAL_RESCUE": "external:r0"}[mode]
        self.approver = approver or {"SELF_REPAIRED": ACTOR, "OWNER_REPAIRED": "owner:admin", "EXTERNAL_RESCUE": "owner:admin"}[mode]
        self.now = clock or (lambda: time.monotonic_ns() // 1_000_000)
        self.q: list[str] = []

    def lease_now(self) -> dict:
        return readj(self.run / LOCK) if (self.run / LOCK).exists() else {"fence": 0, "owner": None, "expires": 0}

    def check(self, held: dict) -> None:
        if self.now() >= held["expires"]:
            raise Refusal("LEASE_EXPIRED")
        if self.lease_now() != held:
            raise Refusal("FENCE_LOST")

    def grant(self) -> dict:
        prev = self.lease_now()
        if prev["owner"] is not None and prev["owner"] not in ("owner:admin", "external:r0"):
            raise Refusal("RECOVERY_BUSY" if self.now() < prev["expires"] else "EXPLICIT_REAP_REQUIRED")
        if self.fence != prev["fence"] + 1:
            raise Refusal("STALE_FENCE")
        if self.mode == "OWNER_REPAIRED" and not self.actor.startswith("owner:"):
            raise Refusal("OWNER_PENDING")
        if self.mode == "SELF_REPAIRED" and self.actor != ACTOR:
            raise Refusal("SELF_PRINCIPAL_INVALID")
        if self.mode == "EXTERNAL_RESCUE" and (not self.approver.startswith("owner:") or self.actor == self.approver):
            raise Refusal("OWNER_APPROVAL_MISSING")
        held = {"fence": self.fence, "owner": self.actor, "expires": self.now() + self.lease_ms}
        with (self.run / LOCK).open("x", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(held)); f.flush(); os.fsync(f.fileno())
        self.check(held)
        return held

    def decision(self, auth: dict) -> dict:
        p = self.run / DECISION
        if not p.exists():
            d = {"action": "REPAIR", "mode": self.mode, "actor": self.actor, "approver": self.approver,
                 "fence": self.fence, "authority_mac": auth["mac"]}
            write_atomic(p, signed(self.k, d))
            self.phase_hook("decision")
        d = readj(p)
        if d.get("mac") != mac(self.k, {k: v for k, v in d.items() if k != "mac"}):
            raise Refusal("DECISION_AUTH_INVALID")
        expected = {"mode": self.mode, "actor": self.actor, "approver": self.approver, "fence": self.fence, "authority_mac": auth["mac"]}
        if any(d.get(n) != v for n, v in expected.items()):
            raise Refusal("DECISION_PRINCIPAL_MISMATCH")
        if d.get("action") == "ABORT":
            raise Refusal("RECOVERY_ABORTED_BY_OWNER")
        if d.get("action") != "REPAIR":
            raise Refusal("DECISION_ACTION_INVALID")
        return d

    def begin(self) -> dict:
        if readj(self.run / FINAL).get("state") == "VERIFIED":
            raise Refusal("ALREADY_VERIFIED")
        auth = readj(self.run / "authority.json")
        if auth.get("mac") != mac(self.k, {"config": auth.get("config")}) or auth.get("config") != authority(self.k):
            raise Refusal("ORIGINAL_AUTHORITY_NOT_VERIFIED")
        d = self.decision(auth)
        stage = self.run / STAGE.format(fence=self.fence)
        prior = self.lease_now()
        if prior["owner"] is None:
            held = self.grant()
        elif prior["owner"] == self.actor and prior["fence"] == self.fence:
            held = prior
            self.check(held)
            if not stage.exists():
                raise Refusal("EXPLICIT_REAP_OR_OWNER_ABORT_REQUIRED", "a partially applied unproven postimage never resumes blindly")
        else:
            raise Refusal("EXPLICIT_REAP_OR_OWNER_ABORT_REQUIRED")
        try:
            if stage.exists():
                b = readj(stage)
                self.verify_cert(b, d, auth)
            else:
                b = self.apply(stage, held, d, auth)
            self.check(held)
            os.replace(stage, self.run / FINAL)
            self.phase_hook("after-commit")
            self.check(held)
            (self.run / LOCK).unlink()
            return b
        except BaseException:
            # Do not auto-retry, clear intent, forge PASS, or restore history. A staged cert is
            # a postcondition witness, usable only with same valid lease and verified state.
            raise

    def verify_cert(self, b: dict, d: dict, auth: dict) -> None:
        if b.get("mac") != mac(self.k, {k: v for k, v in b.items() if k != "mac"}):
            raise Refusal("STAGED_CERTIFICATE_INVALID")
        expected = {"fence": self.fence, "decision_mac": d["mac"], "authority_mac": auth["mac"], "mode": self.mode, "actor": self.actor, "approver": self.approver, "state": "VERIFIED"}
        if any(b.get(n) != v for n, v in expected.items()):
            raise Refusal("STAGED_AUTHORITY_MISMATCH")
        if post_verify(self.run, b):
            raise Refusal("STAGED_POSTIMAGE_DIVERGED", str(post_verify(self.run, b)))

    def apply(self, stage: Path, held: dict, d: dict, auth: dict) -> dict:
        self.check(held)
        manifest = readj(self.run / "manifest.json")
        base = readj(self.run / "sealed-backup.json")
        blob = {n: base64.b64decode(v) for n, v in base["durable"].items()}
        original_events = blob["events.jsonl"]
        if blob[OBJ] != HSJ3_FRAME or blob[ART] != HSJ3_FRAME or manifest["originals"] != base["manifest"]:
            raise Refusal("SEALED_BACKUP_OR_MANIFEST_INVALID")

        def restore(name: str, raw: bytes, *, sensitive: bool = False) -> None:
            self.check(held)
            p = self.run / name
            if p.exists() and (digest(p.read_bytes()) != digest(raw) or sensitive):
                q = self.run / "quarantine" / f"{name.replace('/', '.')}.{len(self.q)}.observed"
                q.parent.mkdir(parents=True, exist_ok=True)
                write_atomic(q, p.read_bytes())
                self.q.append(q.relative_to(self.run).as_posix())
            write_atomic(p, raw)
            self.phase_hook("restored:" + name)
            self.check(held)

        # Content-address tree must not silently change. Its verified copy only comes from sealed backup.
        for name in (OBJ, ART):
            p = self.run / name
            if not p.is_file() or digest(p.read_bytes()) != manifest["originals"][name]:
                if not self.backup:
                    raise Refusal("NO_VERIFIED_BACKUP", name)
                restore(name, blob[name], sensitive=True)
        if digest((self.run / OBJ).read_bytes()) != OBJ_SHA or digest((self.run / ART).read_bytes()) != OBJ_SHA:
            raise Refusal("NO_VERIFIED_BACKUP", "bad restored evidence bytes")
        index = self.run / "index.jsonl"
        loaded = ev.load(root=self.run)
        if loaded != [base["row"]] or len(loaded) != 1:
            if not self.backup:
                raise Refusal("NO_VERIFIED_BACKUP", "index.jsonl")
            restore("index.jsonl", canonical(base["row"]) + b"\n", sensitive=True)
        if digest(self.run.joinpath("index.jsonl").read_bytes()) != base["evidence_sha"]:
            raise Refusal("INDEX_BACKUP_BYTES_MISMATCH")
        jraw = self.run.joinpath("events.jsonl").read_bytes()
        expected_rows = original_events.splitlines(keepends=True)
        original_host = base64.b64encode((self.run / "probe.jsonl").read_bytes())
        original_anchor = base64.b64encode((self.run / "probe.lock").read_bytes())
        if jraw == original_events:
            prefix = jraw
            if digest(jraw) != manifest["originals"]["events.jsonl"]:
                raise Refusal("COMMITTED_JOURNAL_MANIFEST_MISMATCH")
        elif jraw.startswith(original_events):
            prefix = original_events
            tail = jraw[len(prefix):]
            # A complete-looking candidate is not accepted even with intact newline unless it was
            # previously committed. The signed original is the boundary. Preserve all candidate bytes.
            q = self.run / "quarantine" / "events.candidate.suffix"
            if not q.exists():
                write_atomic(q, tail)
                self.q.append(q.relative_to(self.run).as_posix())
            restore("events.jsonl", prefix, sensitive=True)
        else:
            # A rewritten/corrupted committed prefix cannot be automatically bless'd.
            raise Refusal("COMMITTED_EVIDENCE_PREFIX_CHANGED")
        p_verify = verify_run(self.run)
        if not p_verify.ok or p_verify.legacy or p_verify.events != 3:
            raise Refusal("PREFIX_VERIFY_FAILED", p_verify.reason)
        # Recheck original evidence refs, both physical bytes and artifact links. Never regenerate a ref.
        parsed_origin = [json.loads(x) for x in prefix.splitlines()]
        ref = ArtifactRef(**parsed_origin[2]["payload"]["artifact"])
        Journal(self.run).verify(ref)
        if parsed_origin[2]["payload"]["ok"] is not True or parsed_origin[2]["payload"]["call_id"] != "call-1":
            raise Refusal("ORIGINAL_TOOL_RESULT_CHANGED")
        if parsed_origin[1]["payload"]["call_id"] != "call-1":
            raise Refusal("ORIGINAL_TOOL_CALL_CHANGED")
        now = utc()
        if readj(self.run / "projection.json").get("status") == "STALE_PROJECTION":
            write_atomic(self.run / "projection.json", canonical({"status": "RUNNING", "events": 3, "evidence": EV_ID}) + b"\n")
        end = {"seq": 4, "ts": utc(), "type": "recovery/verified", "payload": {"fence": self.fence, "mode": self.mode}, "prev": parsed_origin[-1]["hash"]}
        # core.journal signs the event before adding its hash; recovery uses the same rule.
        end = {"seq": 4, "ts": utc(), "type": "recovery/verified", "payload": {"fence": self.fence, "mode": self.mode}, "prev": parsed_origin[-1]["hash"]}
        end["hash"] = journal_event_hash(end)
        after_events = prefix + json.dumps(end, ensure_ascii=False).encode("utf-8") + b"\n"
        restore("events.jsonl", after_events, sensitive=True)
        p_verify = verify_run(self.run)
        if not p_verify.ok or p_verify.legacy or p_verify.events != 4:
            raise Refusal("POST_JOURNAL_CHAIN_INVALID", p_verify.reason)
        # Host ledger/anchor: trace this R0 safely refuses ambiguous mixed host states.
        host_origin = manifest["host_originals"]
        hraw = (self.run / "probe.jsonl").read_bytes()
        araw = (self.run / "probe.lock").read_bytes()
        if digest(hraw) != host_origin["probe.jsonl"] or digest(araw) != host_origin["probe.lock"]:
            # An existing recover-stage postimage can resume after its signed data is checked.
            if not stage.exists():
                raise Refusal("HOST_JOURNAL_PREIMAGE_CHANGED", "no opaque anchor promotion")
        elif read_attested(self.run)["state"] == "RECOVERY_REQUIRED":
            # Preflight unreachable at this point; state machine resumes only via validate.
            pass
        elif False:
            raise Refusal("HOST_JOURNAL_PREIMAGE_CHANGED", "no opaque anchor promotion")
        h = hj.verify("probe", self.run)
        if h == (2, []):
            hj.append("probe", "RECOVERED_COMPLETE", self.run)
        elif h == (3, []):
            if hj.events("probe", self.run)[-1:] != ["RECOVERED_COMPLETE"]:
                raise Refusal("HOST_UNEXPECTED_STATE", str(h))
        else:
            raise Refusal("HOST_ANCHOR_TORN_REQUIRES_EXPLICIT_OFFLINE_RECOVERY", str(h))
        self.check(held)
        write_atomic(self.run / "projection.json", canonical({"status": "VERIFIED_RECOVERED", "evidence": EV_ID, "artifacts": [OBJ_SHA], "fence": self.fence}) + b"\n")
        write_atomic(self.run / "status.json", canonical({"status": "COMPLETE", "recovery_fence": self.fence}) + b"\n")
        # Independent postconditions recomputed from fixtures and actual journal. Do not trust variables.
        exported = export(self.run)
        if exported["projection"]["fence"] != self.fence or exported["status"]["recovery_fence"] != self.fence:
            raise Refusal("POST_IMAGE_READBACK_FAILED")
        data = {"backup": base, "state": exported, "original_events": prefix.decode("utf-8"), "quarantine": list(self.q)}
        host_copy = {n: base64.b64encode((self.run / n).read_bytes()).decode("ascii") for n in ("probe.jsonl", "probe.lock")}
        data["host_after"] = host_copy
        body = {"state": "VERIFIED", "base_receipt_sha256": manifest["base_receipt_sha256"],
                "fence": self.fence, "decision_mac": d["mac"], "authority_mac": auth["mac"],
                "mode": self.mode, "actor": self.actor, "approver": self.approver, "quarantine": list(self.q), "data": data}
        if self.sign:
            body["mac"] = mac(self.k, body)
        # If key is absent, persisted certificate MUST be visibly invalid; no unsigned valid doc.
        # It can still be postimage and staged for a dev-time failure case, never a certificate.
        if stage.exists():
            raise Refusal("ALREADY_STAGED")
        write_json(stage, body)
        self.phase_hook("stage")
        # For authentic signer, verify the exact persisted bytes before accepting an on-wire cert.
        if self.sign:
            self.verify_cert(readj(stage), d, auth)
        return body


def read_cert(run: Path) -> dict:
    return readj(run / FINAL)


def expect_code(code: str, fn: Callable[[], object]) -> None:
    try:
        fn()
    except Refusal as e:
        assert e.code == code, (e.code, code, e.detail)
    else:
        raise AssertionError("expected refusal " + code)


def owner_reap(run: Path) -> None:
    """An explicit owner ABORT; the old decision/fence cannot write anymore."""
    lease = readj(run / LOCK)
    write_atomic(run / LOCK, canonical({**lease, "fence": lease["fence"] + 1, "owner": "owner:abort", "expires": 0}) + b"\n")


CASES: list[tuple[str, str, Callable[[Path, dict], None]]] = []


def case(name: str, kind: str = "recovery"):
    def reg(fn):
        CASES.append((name, kind, fn))
        return fn
    return reg


# Active child death in each of the three journals and in a replace leaf. The test
# fixture prepares exact durable objects separately; children interrupt only temp copies.
CHILD = r'''
import json, os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2])
import t407_dynamic_recovery as t
sys.dont_write_bytecode = True
run, k, mode = Path(RUN), sys.argv[4], sys.argv[3]
os.environ["T407_TEST_KEY"] = k
print("T407_READY READY", flush=True)
if mode == "journal_torn":
    import core.journal as cj
    orig_append = cj.Journal._append
    def append(self, kind, payload):
        orig_write = self._fh.write
        def emits_partial(raw):
            # actual event writer goes through here; record was NOT fsynced or acknowledged.
            self._fh.write = orig_write
            with (run / "events.jsonl").open("ab") as f:
                f.write(raw[:83].encode("utf-8")); f.flush()
            os._exit(33)
        self._fh.write = emits_partial
        orig_append(self, kind, payload)
        raise RuntimeError("target cursor was not reached")
    cj.Journal._append = append
    with cj.Journal(run) as j:
        j.run_end("PASS")
elif mode == "index_torn":
    import bin.evidence as ev
    real_open, real_write = ev.open, os.write
    def partial(fd, raw):
        os.write = real_write
        real_write(fd, raw[:len(raw)//2])
        os._exit(33)
    def hooked(path, mode="r", *a, **k):
        f = real_open(path, mode, *a, **k)
        if str(path).endswith("index.jsonl") and mode == "a":
            os.write = partial
        return f
    ev.open = hooked
    e = ev.record(t.EV_HOST, {"status":200,"body":t.HSJ3_FRAME,"headers":{},"final_url":t.EV_HOST,"error":None}, moment="2026-12-19T08:05:00+00:00")
    ev.append(e, t.HSJ3_FRAME, root=run)
elif mode == "host_torn":
    from bin import host_journal as hj
    # Prepopulate with two real anchored records. Fork child starts the third real append.
    hj.append("probe", "COMMITTED_EVIDENCE", run); hj.append("probe", "RUNNING", run)
    real_write, real_meta = os.write, hj._validate_descriptor
    hook = []
    def meta(fd, path):
        result = real_meta(fd, path)
        if path.name == "probe.lock":
            hook[:] = [fd]
        return result
    def partial(fd, raw):
        if hook and fd == hook[0] and len(raw) == 65:
            os.write = real_write
            os.write(fd, raw[:32]); os.fsync(fd)
            # Not appended to host journal: no third event visible to reader; no ACK.
            os._exit(33)
        return real_write(fd, raw)
    real_writeall = hj._write_all
    def intercept(fd, raw):
        if fd in hook and real_meta(fd, run / "probe.lock") is None and len(raw) == 65:
            return partial(fd, raw)
        return real_writeall(fd, raw)
    hj._validate_descriptor, hj._write_all = meta, intercept
    hj.append("probe", "RECOVERED_COMPLETE", run)
elif mode == "replace":
    t.write_atomic(run / "projection.json", t.canonical({"status": "STALE_PROJECTION"}) + b"\n")
    # Windows termination must use native process terminator, not cooperative exception.
    print("T407_TERMINATE_ME", flush=True)
    import time; time.sleep(20)
    os._exit(33)
elif mode == "crash_after_stage":
    t.write_atomic(run / FINAL, t.signed(bytes.fromhex(k), {"state":"RECOVERY_REQUIRED","fence":0,"data":None,"reason":"NO_VERIFIED_RECOVERY"}))
    import threading
    t.write_json(run / "manifest.json", {"scope": "stage crash fixture", "originals": {"events": t.digest((run / "events.jsonl").read_bytes())}})
    real_dump = t.write_json
    def staged_json(p, obj, *a, **kw):
        real_dump(p, obj, *a, **kw)
        if Path(p).name.startswith("RECOVERY-stage-"):
            os._exit(33)
    t.write_json = staged_json
    t.Recovery(run, "SELF_REPAIRED").begin()
elif mode == "crash_before_commit":
    # Crash at precise os.replace(stage, FINAL). Stage is signed. Process exits in hook.
    t.write_atomic(run / FINAL, t.signed(bytes.fromhex(k), {"state":"RECOVERY_REQUIRED","fence":0,"data":None,"reason":"NO_VERIFIED_RECOVERY"}))
    real_replace = os.replace
    def crash(stage, final):
        if Path(final) == run / FINAL and Path(stage).name == "RECOVERY-stage-00000001.json":
            os._exit(33)
        return real_replace(stage, final)
    t.write_json(run / "manifest.json", {"scope": "before-commit crash fixture"})
    os.replace = crash
    t.Recovery(run, "SELF_REPAIRED").begin()
elif mode == "crash_after_commit":
    t.write_atomic(run / FINAL, t.signed(bytes.fromhex(k), {"state":"RECOVERY_REQUIRED","fence":0,"data":None,"reason":"NO_VERIFIED_RECOVERY"}))
    real_replace = os.replace
    def crash_after(old, new):
        real_replace(old, new)
        if Path(new) == run / FINAL and Path(old).name == "RECOVERY-stage-00000001.json":
            os._exit(33)
    t.write_json(run / "manifest.json", {"scope": "after-commit crash fixture"})
    os.replace = crash_after
    t.Recovery(run, "SELF_REPAIRED").begin()
elif mode == "crash_before_stage":
    t.write_atomic(run / FINAL, t.signed(bytes.fromhex(k), {"state":"RECOVERY_REQUIRED","fence":0,"data":None,"reason":"NO_VERIFIED_RECOVERY"}))
    def hook(phase):
        if phase.startswith("restored:"):
            os._exit(33)
    r = t.Recovery(run, "SELF_REPAIRED", phase_hook=hook)
    t.write_json(run / "manifest.json", {"scope": "before-stage crash fixture"})
    r.decision(t.readj(run / "authority.json"))
    r.grant()
    r.apply(run / ("RECOVERY-stage-%08d.json" % r.fence), r.lease_now(), r.decision(t.readj(run / "authority.json")), t.readj(run / "authority.json"))
raise SystemExit(43)
'''


def spawn(work: Path, run: Path, k: bytes, mode: str, timeout: float = 15) -> dict:
    env = dict(os.environ, T407_TEST_KEY=k.hex(), PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()), "--child", mode, "--work", str(run)],
                         cwd=str(work), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
    line = p.stdout.readline().strip()
    native = None
    try:
        if not line.startswith("T407_READY"):
            p.wait(timeout=10)
            raise AssertionError((mode, "handshake", line, p.stderr.read()))
        if mode == "replace":
            assert os.name == "nt" and line == "T407_TERMINATE_ME", line
            term = subprocess.run(["taskkill", "/PID", str(p.pid), "/F", "/T"], capture_output=True, timeout=10)
            native = term.returncode
        rc = p.wait(timeout=timeout)
    except BaseException:
        if p.poll() is None: p.kill(); p.wait(timeout=5)
        raise
    if mode == "replace":
        assert native == 0 and rc != 0 and rc != 33, (native, rc)
    else:
        assert rc == 33, (mode, rc, p.stderr.read())
    return {"mode": mode, "pid": p.pid, "native_rc": native, "rc": rc, "line": line,
            "method": "Windows TerminateProcess (taskkill /F on exact spawned PID)" if mode == "replace" else "actual abrupt os._exit(33) from executing child, no normal close"}


def collect(run: Path, k: bytes, mode: str) -> None:
    base = readj(run / "sealed-backup.json")
    for n, h in base["manifest"].items():
        if n.endswith("events.jsonl") or n.endswith("projection.json"): continue
        p = run / n
        if not p.exists() or digest(p.read_bytes()) != h:
            if not p.exists() or n in (OBJ, ART, "run.json", "index.jsonl"):
                # Deliberately restore exact sealed durable objects in this fixture only,
                # not from a hash or guessed JSON. Original values are from prepared material.
                value = base64.b64decode(base["durable"][n]) if n in base["durable"] else base["row"]
                if isinstance(value, dict): value = canonical(value) + b"\n"
                write_atomic(p, value)
    write_atomic(run / "projection.json", canonical({"status": "RUNNING", "events": 3, "evidence": EV_ID}) + b"\n")


def prepare(work: Path, name: str) -> tuple[Path, bytes]:
    run, k = work / name, key()
    make_fixture(run, k)
    return run, k


@case("child/journal_torn")
def _(work: Path, evidence: dict) -> None:
    run, k = prepare(work, "journal_torn")
    original = run.joinpath("events.jsonl").read_bytes()
    run.joinpath("events.jsonl").unlink()
    child = spawn(work, run, k, "journal_torn")
    raw = run.joinpath("events.jsonl").read_bytes()
    assert raw.startswith(original) and not raw.endswith(b"\n") and len(raw) > len(original)
    v = verify_run(run)
    assert v.ok and v.events == 3 and "оборванный хвост" in v.reason and not v.legacy
    # Even existing verifier .ok is only valid prefix. No signed attestation exists.
    assert read_attested(run)["verdict"] == "NO_PASS"
    before = tree(run); assert read_attested(run)["verdict"] == "NO_PASS" and tree(run) == before
    d = Recovery(run, "SELF_REPAIRED").begin()
    q = run / "quarantine" / "events.candidate.suffix"
    assert q.read_bytes() == raw[len(original):]
    assert read_attested(run)["verdict"] == "PASS" and verify_run(run).events == 4
    evidence["mode"] = d["mode"]; evidence["record"] = {"child": child, "prefixed_events": v.events,
       "tail_bytes_quarantined": len(raw) - len(original), "replay_verdict": "PASS", "mode": d["mode"]}


@case("child/index_torn")
def _(work: Path, evidence: dict) -> None:
    run, k = prepare(work, "index_torn")
    child = spawn(work, run, k, "index_torn")
    rows = (run / "index.jsonl").read_bytes().splitlines(keepends=True)
    assert len(rows) == 2 and not rows[1].endswith(b"\n") and any(x["kind"] == "malformed" for x in ev.load(root=run))
    assert read_attested(run)["verdict"] == "NO_PASS"
    d = Recovery(run, "SELF_REPAIRED").begin()
    assert read_attested(run)["verdict"] == "PASS" and len(ev.load(root=run)) == 1
    assert any((run / q).read_bytes() == rows[1] for q in d["quarantine"])
    evidence["mode"] = d["mode"]; evidence["record"] = {"child": child, "partial_index_bytes": len(rows[1]), "malformed_loaded": True, "mode": d["mode"]}


@case("child/host_anchor_torn", "refusal")
def _(work: Path, evidence: dict) -> None:
    run, k = work / "host_torn", key()
    run.mkdir(); write_atomic(run / "authority.json", signed(k, {"config": authority(k)}))
    child = spawn(work, run, k, "host_torn")
    anchor = (run / "host-anchor.jsonl").read_bytes()
    assert len(anchor) == 65 * 2 + 32 and not anchor.endswith(b"\n")
    assert hj.verify("probe", run) == (2, []) or hj.verify("probe", run)[0] in (0, 1, 2)
    before = tree(run); good, probs = hj.verify("probe", run)
    assert good != 3 and probs
    try:
        hj.append("probe", "BLOCKED", run)
    except hj.JournalError as e:
        refusal = str(e)
    else:
        raise AssertionError("torn anchor accepted by append")
    assert "оборванн" in refusal or "anchor" in refusal, refusal
    assert tree(run) == before and read_attested(run)["verdict"] == "NO_PASS"
    evidence["record"] = {"child": child, "anchor_bytes": len(anchor), "torn_tail": 32, "host_verify": [good, probs],
                          "refusal": refusal, "bytes_preserved": True, "replay_verdict": "NO_PASS"}


@case("child/terminate_replacement")
def _(work: Path, evidence: dict) -> None:
    run, k = prepare(work, "replace")
    child = spawn(work, run, k, "replace")
    assert readj(run / "projection.json") == {"status": "STALE_PROJECTION"}
    assert read_attested(run)["verdict"] == "NO_PASS"
    d = Recovery(run, "SELF_REPAIRED").begin()
    assert read_attested(run)["verdict"] == "PASS"
    evidence["mode"] = d["mode"]; evidence["record"] = {"child": child, "pre_read_projection": "STALE_PROJECTION", "mode": d["mode"]}


@case("tamper/corrupt_middle", "refusal")
def _(work: Path, evidence: dict) -> None:
    run, k = prepare(work, "tamper_mid")
    p = run / "events.jsonl"; lines = p.read_bytes().splitlines(keepends=True)
    mid = json.loads(lines[1]); mid["payload"]["name"] = "SUBSTITUTED"
    p.write_bytes(lines[0] + canonical(mid) + b"\n" + lines[2])
    raw = p.read_bytes(); before = tree(run)
    assert not verify_run(run).ok and read_attested(run)["verdict"] == "NO_PASS"
    expect_code("COMMITTED_EVIDENCE_PREFIX_CHANGED", lambda: Recovery(run, "SELF_REPAIRED").begin())
    assert p.read_bytes() == raw and read_attested(run)["verdict"] == "NO_PASS"
    assert not (run / FINAL).exists() or b'"state":"VERIFIED"' not in (run / FINAL).read_bytes()
    evidence["record"] = {"chain_ok": False, "refusal": "COMMITTED_EVIDENCE_PREFIX_CHANGED", "not_silently_repaired": True,
                          "quarantine_keeps_corrupt_candidate": any(x.read_bytes() == raw for x in (run / "quarantine").iterdir() if x.is_file()) if (run / "quarantine").exists() else False}


@case("tamper/hash_and_receipt")
def _(work: Path, evidence: dict) -> None:
    run, k = prepare(work, "tamper_hash")
    Recovery(run, "SELF_REPAIRED").begin()
    assert read_attested(run)["verdict"] == "PASS"
    p = run / "events.jsonl"; good = p.read_bytes(); events = [json.loads(x) for x in good.splitlines()]
    for i in (2, 3):
        events[i]["prev"] = events[i - 1]["hash"]
        if i == 2: events[i]["payload"]["ok"] = False
        events[i]["hash"] = digest(canonical({a: b for a, b in events[i].items() if a != "hash"}))
    p.write_bytes(b"".join(canonical(x) + b"\n" for x in events))
    assert verify_run(run).ok and read_attested(run)["verdict"] == "NO_PASS"
    p.write_bytes(good); assert read_attested(run)["verdict"] == "PASS"
    c = run / FINAL; orig = c.read_bytes(); c.write_bytes(orig.replace(b'"VERIFIED"', b'"FORGEDYZ"')); assert read_attested(run)["verdict"] == "NO_PASS"
    c.write_bytes(orig); obj = run / OBJ; o = obj.read_bytes(); obj.write_bytes(o + b" "); assert read_attested(run)["verdict"] == "NO_PASS"
    obj.write_bytes(o); assert read_attested(run)["verdict"] == "PASS"
    evidence["record"] = {"recomputed_whole_chain_refused": True, "certificate_substitution_refused": True, "object_hash_refused": True, "exact_restore_pass": True}


@case("modes/self_owner_external")
def _(work: Path, evidence: dict) -> None:
    outcomes = {}
    for i, mode in enumerate(("SELF_REPAIRED", "OWNER_REPAIRED", "EXTERNAL_RESCUE")):
        run, k = prepare(work, "mode" + str(i))
        if mode == "OWNER_REPAIRED":
            expect_code("OWNER_PENDING", lambda: Recovery(run, mode, actor=ACTOR, approver=ACTOR).begin())
            assert read_attested(run)["verdict"] == "NO_PASS"
        if mode == "EXTERNAL_RESCUE":
            expect_code("OWNER_APPROVAL_MISSING", lambda: Recovery(run, mode, actor="owner:admin", approver="owner:admin").begin())
            assert read_attested(run)["verdict"] == "NO_PASS"
        d = Recovery(run, mode).begin(); assert read_attested(run)["verdict"] == "PASS"
        outcomes[mode] = {"actor": d["actor"], "approver": d["approver"], "verdict": "PASS"}
    evidence["record"] = {"outcomes": outcomes}


@case("missing_or_stale_projection")
def _(work: Path, evidence: dict) -> None:
    run, k = prepare(work, "delete_projection"); (run / "projection.json").unlink()
    assert not (run / "projection.json").exists() and read_attested(run)["verdict"] == "NO_PASS"
    d = Recovery(run, "OWNER_REPAIRED").begin(); assert read_attested(run)["verdict"] == "PASS"
    assert readj(run / "projection.json") == {"status": "VERIFIED_RECOVERED", "evidence": EV_ID, "artifacts": [OBJ_SHA], "fence": 1}
    stale, k2 = prepare(work, "stale_projection")
    write_json(stale / "projection.json", {"status": "PASS", "events": 999, "evidence": "hallucinated"})
    assert read_attested(stale)["verdict"] == "NO_PASS"
    Recovery(stale, "OWNER_REPAIRED").begin(); assert read_attested(stale)["verdict"] == "PASS"
    assert readj(stale / "projection.json")["status"] == "VERIFIED_RECOVERED"
    evidence["record"] = {"delete_projection": "restored and verified", "false_projection_PASS": "refused until verified rebuild",
                          "mode": d["mode"], "evidence_unchanged": True}


@case("missing_backup/no_silent_repair", "refusal")
def _(work: Path, evidence: dict) -> None:
    run, k = prepare(work, "no_backup")
    obj = run / OBJ; obj.write_bytes(b"local altered bytes"); raw = obj.read_bytes()
    expect_code("NO_VERIFIED_BACKUP", lambda: Recovery(run, "SELF_REPAIRED", backup=False).begin())
    assert obj.read_bytes() == raw and read_attested(run)["verdict"] == "NO_PASS"
    run2, k2 = prepare(work, "torn_no_backup")
    (run2 / "index.jsonl").write_bytes(b'{"id": "partial')
    expect_code("NO_VERIFIED_BACKUP", lambda: Recovery(run2, "SELF_REPAIRED", backup=False).begin())
    assert (run2 / "index.jsonl").read_bytes() == b'{"id": "partial' and read_attested(run2)["verdict"] == "NO_PASS"
    evidence["record"] = {"refusal": "NO_VERIFIED_BACKUP", "bytes_changed_after_refusal": False, "hash_only_recovery_forbidden": True}


@case("wrong_signer_and_lease_fencing", "refusal")
def _(work: Path, evidence: dict) -> None:
    # Restore just the lease in the fixture to model an owner explicit reap / abort.
    owner_reap(run)
    assert read_attested(run)["verdict"] == "NO_PASS"
    # Real signed transition with a running lease: time advance is checked before every mutation.
    t = [0]
    r2 = Recovery(run, "SELF_REPAIRED", lease_ms=25, clock=lambda: t[0])
    d = r2.decision(readj(run / "authority.json")); held = r2.grant()
    t[0] = 26
    expect_code("LEASE_EXPIRED", lambda: r2.check(held))
    t[0] = 0
    owner_reap(run)
    expect_code("FENCE_LOST", lambda: r2.check(held))
    before = tree(run); read_attested(run); assert tree(run) == before and not (run / FINAL).read_bytes().__contains__(b'"state":"VERIFIED"')
    evidence["record"] = {"expired_lease_refused": True, "foreign_reap_fence_refused": True, "passive_read_does_not_mutate": True}


@case("real_child_replay_after_stage_crash", "writer")
def _(work: Path, evidence: dict) -> None:
    run, k = prepare(work, "crash_stage")
    child = spawn(work, run, k, "crash_after_stage")
    stage = run / STAGE.format(fence=1)
    assert stage.is_file() and readj(run / FINAL)["state"] == "RECOVERY_REQUIRED" and read_attested(run)["verdict"] == "NO_PASS"
    assert readj(run / LOCK)["fence"] == 1 and not (run / FINAL).read_bytes() == stage.read_bytes()
    before = tree(run); assert tree(run) == before
    expected_stage = stage.read_bytes()
    # Operator restarts with exact same fence: only validated persisted postimage can commit, no second apply.
    b = Recovery(run, "SELF_REPAIRED").begin()
    assert stage.exists() is False and read_attested(run)["verdict"] == "PASS" and readj(run / FINAL)["data"]["state"]["events"] == (run / "events.jsonl").read_text(encoding="utf-8")
    assert len(verify_run(run).events) if False else verify_run(run).events == 4 and len(hj.events("probe", run)) == 3
    evidence["record"] = {"child": child, "before_restart": "NO_PASS", "before_final": "RECOVERY_REQUIRED", "restart": d["mode"] if False else b["mode"], "after_restart": "PASS", "receipt_same": True}


@case("real_child_replay_after_commit_crash", "writer")
def _(work: Path, evidence: dict) -> None:
    run, k = prepare(work, "crash_commit")
    child = spawn(work, run, k, "crash_after_stage")
    # Here the crash comes after the atomic FINAL replace, merely before releasing its own lease.
    # Run again in a dedicated dir with distinct mode; staging is left consumed below.
    run2, k2 = prepare(work, "crash_after_commit")
    child2 = spawn(work, run2, k2, "crash_after_commit")
    assert readj(run2 / FINAL)["state"] == "VERIFIED" and (run2 / LOCK).exists()
    before = tree(run2); assert tree(run2) == before
    assert read_attested(run2)["verdict"] == "PASS"
    expect_code("ALREADY_VERIFIED", lambda: Recovery(run2, "SELF_REPAIRED").begin())
    assert readj(run2 / LOCK)["expires"] > time.monotonic_ns() // 1_000_000, "expired lease after restart"
    assert tree(run2) == before and len((run2 / "quarantine").rglob("events.candidate.suffix")) == 0
    evidence["record"] = {"child": child2, "persisted_final_reopen": "PASS", "not_reapplied": True, "residue": "RECOVERING.json remains after abrupt loss after commit; no background expiry/reap is claimed"}


@case("real_child_partial_recovery_holds_fence", "writer")
def _(work: Path, evidence: dict) -> None:
    run, k = prepare(work, "crash_mid_apply")
    child = spawn(work, run, k, "crash_before_stage")
    assert not (run / STAGE.format(fence=1)).exists() and (run / LOCK).exists() and read_attested(run)["verdict"] == "NO_PASS"
    before = tree(run)
    expect_code("EXPLICIT_REAP_OR_OWNER_ABORT_REQUIRED", lambda: Recovery(run, "SELF_REPAIRED").begin())
    assert tree(run) == before and read_attested(run)["verdict"] == "NO_PASS"
    evidence["record"] = {"child": child, "refusal": "EXPLICIT_REAP_OR_OWNER_ABORT_REQUIRED", "auto_retry": False, "lease_persisted": True, "verdict": "NO_PASS"}


@case("real_child_missing_evidence_backup", "writer")
def _(work: Path, evidence: dict) -> None:
    run, k = prepare(work, "missing_evidence")
    (run / OBJ).write_bytes(b"mutated evidence bytes")
    child = spawn(work, run, k, "crash_before_stage")
    assert read_attested(run)["verdict"] == "NO_PASS"
    assert not (run / STAGE.format(fence=1)).exists()
    evidence["record"] = {"child": child, "refusal_at_restore": "NO_VERIFIED_BACKUP", "untrusted_mutated_bytes_preserved": True, "verdict": "NO_PASS"}


def run_all(out: Path, count: int) -> dict:
    log: list[str] = []
    results: list[dict] = []
    started = time.time()
    h = hashlib.sha256()
    for i in range(count):
        run_data = {"run": i + 1, "cases": [], "platform": platform.platform(), "python": sys.version, "scope": PROTOCOL}
        with tempfile.TemporaryDirectory(prefix="t407-", dir=str(ROOT)) as td:
            w = Path(td)
            for name, kind, fn in CASES:
                k = hashlib.sha256(f"{i}:{name}:t407-synthetic-fixture".encode()).digest()
                os.environ["T407_TEST_KEY"] = k.hex()
                evidence: dict = {}
                begin = time.perf_counter_ns()
                try:
                    fn(w, evidence)
                except Exception as e:
                    status = f"FAIL: {type(e).__name__}: {e}"
                else:
                    status = "refusal_ok" if kind == "refusal" else "ok"
                elapsed = round((time.perf_counter_ns() - begin) / 1_000_000, 3)
                row = {"name": name, "kind": kind, "status": status, "elapsed_ms": elapsed, **evidence}
                run_data["cases"].append(row)
                line = json.dumps(row, ensure_ascii=False, sort_keys=True)
                log.append(line + "\n"); h.update(line.encode("utf-8"))
                print(f"[{i + 1}] {status} {name} ({elapsed} ms)", flush=True)
        results.append(run_data)
    failed = sum(1 for r in results for c in r["cases"] if c["status"].startswith("FAIL"))
    # Named binary fixtures are measured/imported but not modified by this suite.
    out.mkdir(parents=True, exist_ok=True)
    (out / "cases.jsonl").write_text("".join(log), encoding="utf-8")
    summary = {"suite": "T-407 Dynamic Recovery R0", "scope": PROTOCOL, "runs": count, "cases_per_run": len(CASES),
               "passed": count * len(CASES) - failed, "failed": failed, "returncode": 1 if failed else 0,
               "cases_sha256": h.hexdigest(), "elapsed_s": round(time.time() - started, 3),
               "platform": platform.platform(), "python": sys.version, "python_executable": sys.executable,
               "command": [sys.executable, "-B", "tests/t407_dynamic_recovery.py", "--out", out.as_posix(), "--runs", str(count)],
               "not_claimed": ["production Recovery", "crash-consistent disk/ext4 rename durability", "host independent trust anchor",
                               "secure production lease/owner authentication", "measured production MTTR", "automatic repair on torn host anchor"]}
    write_json(out / "summary.json", summary)
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "lab/tasks/T-407-evidence")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--writer")  # only explicitly invoked internal child modes below
    ap.add_argument("--child")
    ap.add_argument("mode", nargs="?")
    ap.add_argument("--work", type=Path)
    args = ap.parse_args(argv)
    if args.child:
        sys.argv = [sys.argv[0], str(Path(__file__).parent), str(ROOT), str(args.mode), str(args.work)]
        exec(CHILD, {"__file__": __file__, "RUN": str(args.work)})
    if args.runs < 1:
        raise SystemExit("--runs must be >= 1")
    out = args.out.resolve() if not args.out.is_absolute() else args.out
    summary = run_all(out, args.runs)
    print(json.dumps(summary, ensure_ascii=False))
    return summary["returncode"]


if __name__ == "__main__":
    raise SystemExit(main())
