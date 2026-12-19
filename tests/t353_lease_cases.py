"""T-353 / T-346 slice 3: optional leases, heartbeat, expiry probe, explicit reap audit."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_lease import (  # noqa: E402
    TaskLeaseError, audit_path_for, expiry_probe, heartbeat, heartbeat_and_save,
    load_audit, reap_expired, reap_task,
)
from core.task_protocol import Task, TaskBoard  # noqa: E402
from core.task_dispatch import dispatch  # noqa: E402

CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


def task(tid: str = "T-001") -> Task:
    return Task(
        id=tid, title="T-353 lease fixture", kind="build", goal="T-346 slice 3", acceptance="fixture",
        impact=5, cost="S", tie=0, created_at="2026-12-18T20:00:00Z",
        ui_impact="no", ui_note="fixture",
    )


def fail(fn) -> bool:
    try:
        fn()
    except (TaskLeaseError, ValueError):
        return True
    return False


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


with tempfile.TemporaryDirectory(prefix="t353-") as td:
    base = Path(td)
    legacy = task("T-001")
    legacy_fields = set(legacy.as_dict())
    check("legacy task has no lease fields and validates unchanged",
          not (legacy_fields & {"lease_owner", "lease_generation", "lease_until", "heartbeat_at"}))
    legacy.validate()
    check("as_dict omits absent lease metadata",
          "lease_owner" not in legacy.as_dict() and "lease_generation" not in legacy.as_dict())

    path = base / "board.json"
    board = TaskBoard(tasks=[task("T-001"), task("T-002")])
    board.save(path)
    board = TaskBoard.load(path)
    now = "2026-12-19T03:00:00Z"
    task1 = board.claim("T-001", "agent-a", lease_ttl=60, now=now)
    check("claim with lease_ttl sets owner/generation/until/heartbeat from controlled clock",
          task1.owner == "agent-a" and task1.claimed_at == now and task1.lease_owner == "agent-a"
          and task1.lease_generation == 1 and task1.lease_until == "2026-12-19T03:01:00Z"
          and task1.heartbeat_at == now)
    board.save(path)
    reloaded = TaskBoard.load(path)
    check("leased board round-trips through strict validation and serialization",
          reloaded.task("T-001").lease_until == "2026-12-19T03:01:00Z"
          and reloaded.task("T-001").lease_generation == 1)

    # Legacy claim without TTL keeps old shape (outbox/T-346 behavior).
    legacy_board = base / "legacy-board.json"
    lb = TaskBoard(tasks=[task("T-010")])
    lb.save(legacy_board)
    lb = TaskBoard.load(legacy_board)
    lb.claim("T-010", "legacy-agent", now=now)
    check("claim without lease_ttl keeps legacy shape (no implicit lease fields)",
          lb.task("T-010").status == "claimed" and "lease_owner" not in lb.task("T-010").as_dict()
          and "lease_generation" not in lb.task("T-010").as_dict())
    dispatch_board = base / "dispatch-board.json"
    TaskBoard(tasks=[task("T-011")]).save(dispatch_board)
    dispatch(dispatch_board, max_per_agent=1)
    check("outbox dispatch adds no implicit lease fields",
          "lease_owner" not in TaskBoard.load(dispatch_board).task("T-011").as_dict())

    # Heartbeat: current owner+generation only, before expiry.
    hb = heartbeat(task1, "agent-a", 1, 120, now="2026-12-19T03:00:30Z")
    check("heartbeat by current owner+generation extends lease",
          hb.heartbeat_at == "2026-12-19T03:00:30Z" and hb.lease_until == "2026-12-19T03:02:30Z"
          and hb.lease_generation == 1)
    before = task1.as_dict()
    check("heartbeat wrong owner rejected", fail(lambda: heartbeat(task1, "agent-b", 1, 120, now="2026-12-19T03:00:40Z")))
    check("heartbeat wrong generation rejected", fail(lambda: heartbeat(task1, "agent-a", 2, 120, now="2026-12-19T03:00:40Z")))
    check("heartbeat after expiry rejected and does not resurrect", fail(lambda: heartbeat(task1, "agent-a", 1, 120, now="2026-12-19T03:02:30Z")))
    check("failed heartbeats do not mutate task", task1.as_dict() == before)
    check("heartbeat on non-active task rejected", fail(lambda: heartbeat(task("T-012"), "agent-a", 1, 60, now=now)))

    # Probe is read-only and reports exact expiry; no auto-reap.
    board_bytes = sha(path)
    audit_file = audit_path_for(path)
    probe = expiry_probe(reloaded, now="2026-12-19T03:02:30Z")
    check("expiry probe at exact deadline reports expired and is read-only",
          probe["ok"] is False and [r["task_id"] for r in probe["expired"]] == ["T-001"]
          and probe["expired"][0]["overdue_seconds"] == 90
          and sha(path) == board_bytes and not audit_file.exists())
    # Note: reloaded contains the state before heartbeat above; use fresh task1 state board for reap.
    board = TaskBoard.load(path)
    board.task("T-001").heartbeat_at = "2026-12-19T03:00:30Z"
    board.task("T-001").lease_until = "2026-12-19T03:02:30Z"
    board.save(path)

    board = TaskBoard.load(path)
    t = board.task("T-001")
    check("reap requires lead/owner actor", fail(lambda: reap_task(t, "agent-a", 1, now="2026-12-19T03:03:00Z")))
    check("reap wrong generation rejected (stale guard)",
          fail(lambda: reap_task(t, "lead", 2, now="2026-12-19T03:03:00Z")))
    check("reap before expiry rejected (no early reaping)",
          fail(lambda: reap_task(t, "lead", 1, now="2026-12-19T03:02:29Z")))
    check("reap rejection leaves task untouched",
          TaskBoard.load(path).task("T-001").status == "claimed"
          and TaskBoard.load(path).task("T-001").owner == "agent-a")

    record = reap_expired(path, "T-001", "lead", 1, now="2026-12-19T03:03:00Z",
                          reason="lease expired: no heartbeat")
    reaped = TaskBoard.load(path).task("T-001")
    check("explicit lead reap requeues open with generation preserved and audit record",
          reaped.status == "open" and reaped.owner is None and reaped.claimed_at is None
          and reaped.lease_owner is None and reaped.lease_until is None and reaped.heartbeat_at is None
          and reaped.lease_generation == 1
          and record["actor"] == "lead" and record["generation"] == 1
          and record["previous_status"] == "claimed" and record["previous_owner"] == "agent-a"
          and record["audit_id"].startswith("lease-"))
    audit = load_audit(audit_file)
    check("reap appends one structured audit record and audit is readable",
          len(audit) == 1 and audit[0] == record
          and record["schema"] == "herness.tasklease.audit.v1" and record["action"] == "requeue_open")
    check("no automatic second reap (task no longer active)",
          fail(lambda: reap_expired(path, "T-001", "lead", 1, now="2026-12-19T03:04:00Z")))

    # New claim increments generation; stale heartbeat from old lease cannot work.
    board = TaskBoard.load(path)
    new_task = board.claim("T-001", "agent-b", lease_ttl=60, now="2026-12-19T03:05:00Z")
    board.save(path)
    check("next claim after reap increments lease_generation", new_task.lease_generation == 2
          and new_task.lease_until == "2026-12-19T03:06:00Z")
    check("stale old-generation heartbeat rejected",
          fail(lambda: heartbeat_and_save(path, "T-001", "agent-b", 1, 60, now="2026-12-19T03:05:10Z")))
    check("old-owner heartbeat rejected", fail(lambda: heartbeat_and_save(path, "T-001", "agent-a", 2, 60, now="2026-12-19T03:05:10Z")))
    hb_task = heartbeat_and_save(path, "T-001", "agent-b", 2, 120, now="2026-12-19T03:05:10Z")
    check("new current owner+generation heartbeat persists",
          hb_task.lease_until == "2026-12-19T03:07:10Z"
          and TaskBoard.load(path).task("T-001").heartbeat_at == "2026-12-19T03:05:10Z")

    # owner actor allowed; audit remains append-only (2 lines for 2 distinct reaps)
    second = TaskBoard.load(path)
    second.task("T-001").lease_until = "2026-12-19T03:05:10Z"
    second.save(path)
    rec2 = reap_expired(path, "T-001", "owner", 2, now="2026-12-19T03:06:00Z", reason="owner requeue")
    check("owner actor allowed and audit append-only accumulates records",
          rec2["actor"] == "owner" and len(load_audit(audit_file)) == 2
          and load_audit(audit_file)[0] == record)

    # Probe read-only at a fresh path; empty audit stays absent.
    probe_path = base / "probe-only.json"
    pb = TaskBoard(tasks=[task("T-020")])
    pb.save(probe_path)
    pb = TaskBoard.load(probe_path)
    pb.claim("T-020", "agent", lease_ttl=10, now=now)
    pb.save(probe_path)
    pbytes = sha(probe_path)
    p = expiry_probe(TaskBoard.load(probe_path), now="2026-12-19T03:01:00Z")
    check("probe does not write board/audit",
          p["ok"] is False and sha(probe_path) == pbytes and not audit_path_for(probe_path).exists())
    stale = TaskBoard.load(probe_path)
    stale.task("T-020").heartbeat_at = "2026-12-19T03:00:01Z"
    fresh = TaskBoard.load(probe_path)
    fresh.task("T-020").heartbeat_at = "2026-12-19T03:00:02Z"
    fresh.save(probe_path)
    conflict = False
    try:
        stale.save(probe_path)
    except Exception as error:
        conflict = type(error).__name__ == "TaskBoardConflict"
    check("stale board writer rejected for lease mutations", conflict)

    # CLI: claim --lease-ttl, read-only probe, heartbeat, reap with audit, audit list.
    cli_board = base / "cli-board.json"
    TaskBoard(tasks=[task("T-030")]).save(cli_board)
    claim_cli = subprocess.run(
        [sys.executable, str(ROOT / "bin" / "task_protocol.py"), "claim", str(cli_board), "T-030",
         "--owner", "agent-cli", "--lease-ttl", "60", "--now", "2026-12-19T03:00:00Z"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    check("CLI claim --lease-ttl works", claim_cli.returncode == 0
          and TaskBoard.load(cli_board).task("T-030").lease_owner == "agent-cli")
    probe_cli = subprocess.run(
        [sys.executable, str(ROOT / "bin" / "task_lease.py"), "probe", "--board", str(cli_board),
         "--now", "2026-12-19T03:01:00Z", "--json"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    cli_probe = json.loads(probe_cli.stdout or "{}")
    check("CLI probe is read-only/exit 1 on expired", probe_cli.returncode == 1
          and cli_probe.get("ok") is False and len(cli_probe.get("expired", [])) == 1)
    hb_cli = subprocess.run(
        [sys.executable, str(ROOT / "bin" / "task_lease.py"), "heartbeat", "--board", str(cli_board),
         "T-030", "--owner", "agent-cli", "--generation", "1", "--ttl", "120",
         "--now", "2026-12-19T03:00:30Z"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    check("CLI heartbeat works", hb_cli.returncode == 0
          and TaskBoard.load(cli_board).task("T-030").lease_until == "2026-12-19T03:02:30Z")
    reap_cli = subprocess.run(
        [sys.executable, str(ROOT / "bin" / "task_lease.py"), "reap", "--board", str(cli_board),
         "T-030", "--actor", "lead", "--generation", "1", "--now", "2026-12-19T03:03:00Z",
         "--reason", "CLI expired lease", "--json"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    cli_record = json.loads(reap_cli.stdout or "{}")
    check("CLI explicit reap audits and requeues", reap_cli.returncode == 0
          and cli_record.get("actor") == "lead"
          and TaskBoard.load(cli_board).task("T-030").status == "open"
          and len(load_audit(audit_path_for(cli_board))) == 1)

    # Strict audit parser rejects unknown fields/actor.
    bad_audit = base / "bad-audit.jsonl"
    bad_audit.write_text(json.dumps(dict(record, actor="agent")) + "\n", encoding="utf-8")
    check("audit parser rejects non-lead/owner actor", fail(lambda: load_audit(bad_audit)))
    bad_audit.write_text(json.dumps(dict(record, extra=1)) + "\n", encoding="utf-8")
    check("audit parser rejects unknown fields", fail(lambda: load_audit(bad_audit)))

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-353 leases: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
