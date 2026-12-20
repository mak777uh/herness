"""T-352 / T-346 slice 2: transactional claim+dispatch outbox, idempotent ack, recovery probe."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_dispatch import _message, dispatch  # noqa: E402
from core.task_outbox import (  # noqa: E402
    OutboxError, OutboxStore, claim_event_id, default_outbox_path, make_claim_event,
    recovery_probe, repair_missing_events,
)
from core.task_protocol import Task, TaskBoard, TaskBoardConflict  # noqa: E402

CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


def task(tid: str, impact: int = 5, ui: str = "no") -> Task:
    return Task(
        id=tid, title=f"task {tid}", kind="build", goal="T-352 fixture", acceptance="fixture",
        impact=impact, cost="S", tie=0, created_at="2026-12-15T20:00:00Z",
        ui_impact=ui, ui_note="fixture",
    )


def board(path: Path, tasks: list[Task]) -> None:
    TaskBoard(tasks=tasks).save(path)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


with tempfile.TemporaryDirectory(prefix="t352-") as td:
    base = Path(td)
    bpath = base / "board.json"
    board(bpath, [task("T-001"), task("T-002"), task("T-003"), task("T-004")])
    result = dispatch(bpath, max_per_agent=1)
    opath = default_outbox_path(bpath)
    outbox = OutboxStore.load(opath)
    check("dispatch writes deterministic outbox events for assignments",
          len(result["assignments"]) == 2 and opath.is_file()
          and result.get("outbox_file") == str(opath)
          and len(outbox.events) == 2 and outbox.acks == []
          and all(a["event_id"] == claim_event_id(a["task_id"], a["owner"],
                                                  TaskBoard.load(bpath).task(a["task_id"]).claimed_at)
                  for a in result["assignments"]))
    check("event payload message equals assignment prompt and is deterministic",
          all(e["message"] == next(a["prompt"] for a in result["assignments"] if a["task_id"] == e["task_id"])
              and e["event_id"] == claim_event_id(e["task_id"], e["owner"], e["claimed_at"])
              for e in outbox.events))
    probe = recovery_probe(bpath)
    board_sha = sha(bpath)
    outbox_sha = sha(opath)
    check("probe is read-only and reports pending delivery",
          probe["ok"] is False and len(probe["pending_delivery"]) == 2
          and probe["missing_events"] == [] and sha(bpath) == board_sha and sha(opath) == outbox_sha)

    event0 = outbox.events[0]
    event1 = outbox.events[1]
    delivered = outbox.deliver(event0["event_id"])
    delivered_again = outbox.deliver(event0["event_id"])
    check("duplicate delivery payload is byte-identical and read-only",
          delivered == delivered_again == event0 and sha(opath) == outbox_sha)
    ack1 = outbox.append_ack(event0["event_id"], "lead", "first delivery")
    after_first_ack = sha(opath)
    ack2 = outbox.append_ack(event0["event_id"], "lead", "duplicate ack must be no-op")
    check("repeated ack is idempotent (same ack, no new line, pending decreases)",
          ack1 == ack2 and after_first_ack == sha(opath)
          and len(OutboxStore.load(opath).acks) == 1
          and len(OutboxStore.load(opath).pending()) == 1)
    outbox.append_ack(event1["event_id"], "lead", "second")
    probe = recovery_probe(bpath)
    check("probe is clean after both events are acked",
          probe["ok"] is True and probe["pending_delivery"] == [] and probe["missing_events"] == [])

    # duplicate event append is idempotent; conflicting payload for same event_id is rejected
    bytes_before = sha(opath)
    same = outbox.append_event(event0)
    check("duplicate event append is idempotent/no extra line",
          same == event0 and sha(opath) == bytes_before)
    bad = dict(event0, message="changed payload for same claim")
    bad_ok = False
    try:
        outbox.append_event(bad)
    except OutboxError:
        bad_ok = True
    check("same event_id with different content rejected", bad_ok and sha(opath) == bytes_before)

    # Crash A: dispatch raises after board commit before outbox append.
    crash = base / "crash-before-outbox.json"
    board(crash, [task("T-010")])
    with mock.patch.object(OutboxStore, "append_event", side_effect=OutboxError("simulated crash before dispatch outbox")):
        crashed = False
        try:
            dispatch(crash, max_per_agent=1)
        except OutboxError:
            crashed = True
    probe = recovery_probe(crash)
    check("crash after board claim before outbox append leaves board claimed and probe reports missing event",
          crashed and TaskBoard.load(crash).task("T-010").status == "claimed"
          and probe["active_claims"] == 1 and len(probe["missing_events"]) == 1
          and probe["ok"] is False and len(probe["pending_delivery"]) == 0)
    board_bytes = sha(crash)
    appended = repair_missing_events(crash)
    outbox_after = OutboxStore.load(default_outbox_path(crash))
    check("explicit repair appends deterministic event, board untouched, idempotent",
          len(appended) == 1 and len(outbox_after.events) == 1
          and appended[0]["event_id"] == probe["missing_events"][0]["event_id"]
          and sha(crash) == board_bytes and repair_missing_events(crash) == []
          and len(OutboxStore.load(default_outbox_path(crash)).events) == 1)
    outbox_after.append_ack(appended[0]["event_id"], "lead")
    check("repaired lost wake can be delivered/acked to clean probe",
          outbox_after.deliver(appended[0]["event_id"])["task_id"] == "T-010"
          and recovery_probe(crash)["ok"] is True)

    # Crash B: outbox has event but dispatch.json projection was not written (lost wake).
    lost = base / "lost-wake.json"
    board(lost, [task("T-011")])
    with mock.patch("core.task_dispatch._write_dispatch_file", side_effect=OSError("simulated crash before dispatch.json")):
        crashed = False
        try:
            dispatch(lost, max_per_agent=1)
        except OSError:
            crashed = True
    probe = recovery_probe(lost)
    lost_outbox = OutboxStore.load(default_outbox_path(lost))
    check("lost wake after outbox append before dispatch.json is recoverable via probe/deliver",
          crashed and TaskBoard.load(lost).task("T-011").status == "claimed"
          and probe["missing_events"] == [] and len(probe["pending_delivery"]) == 1
          and probe["ok"] is False and len(lost_outbox.events) == 1
          and lost_outbox.deliver(probe["pending_delivery"][0]["event_id"])["task_id"] == "T-011")
    lost_outbox.append_ack(probe["pending_delivery"][0]["event_id"], "lead")
    check("lost-wake event ack makes probe clean", recovery_probe(lost)["ok"] is True)

    # Crash C: failure before board commit must not create a phantom outbox event.
    early = base / "crash-before-commit.json"
    board(early, [task("T-012")])
    with mock.patch.object(TaskBoard, "save_locked", side_effect=OSError("simulated crash before board commit")):
        crashed = False
        try:
            dispatch(early, max_per_agent=1)
        except OSError:
            crashed = True
    check("crash before board commit leaves board open and no phantom outbox event",
          crashed and TaskBoard.load(early).task("T-012").status == "open"
          and OutboxStore.load(default_outbox_path(early)).events == []
          and recovery_probe(early)["ok"] is True)

    # Stale writer conflict remains fail-closed (T-346 slice 1 integration).
    stale_path = base / "stale.json"
    board(stale_path, [task("T-020")])
    stale = TaskBoard.load(stale_path)
    stale.claim("T-020", "stale")
    fresh = TaskBoard.load(stale_path)
    fresh.claim("T-020", "fresh")
    fresh.save(stale_path)
    conflict = False
    try:
        stale.save(stale_path)
    except TaskBoardConflict:
        conflict = True
    check("stale writer refused; fresh claim preserved",
          conflict and TaskBoard.load(stale_path).task("T-020").owner == "fresh")

    # Strict append-only parser rejects unknown fields/bad acks.
    bad_file = base / "bad-outbox.jsonl"
    bad_file.write_text(json.dumps(dict(event0, extra=1)) + "\n", encoding="utf-8")
    bad_unknown = False
    try:
        OutboxStore.load(bad_file)
    except OutboxError:
        bad_unknown = True
    check("outbox parser rejects unknown fields", bad_unknown)
    ack_before = base / "ack-before.jsonl"
    ack_before.write_text(json.dumps({
        "schema": "herness.taskdispatch.outbox.v1", "kind": "claim.ack",
        "event_id": event0["event_id"], "ack_id": "ack-" + event0["event_id"],
        "by": "lead", "acked_at": "2026-12-19T01:00:00Z", "note": "",
    }) + "\n", encoding="utf-8")
    bad_ack = False
    try:
        OutboxStore.load(ack_before)
    except OutboxError:
        bad_ack = True
    check("outbox parser rejects ack without event", bad_ack)

    # CLI: probe/deliver/ack/repair exit semantics.
    cli_board = base / "cli.json"
    board(cli_board, [task("T-030")])
    dispatch(cli_board, max_per_agent=1)
    p = subprocess.run([sys.executable, str(ROOT / "bin" / "task_outbox.py"), "probe",
                        "--board", str(cli_board), "--json"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=30)
    probe_json = json.loads(p.stdout or "{}")
    event_id = probe_json["pending_delivery"][0]["event_id"] if probe_json.get("pending_delivery") else ""
    check("CLI probe returns 1 with pending delivery and valid JSON",
          p.returncode == 1 and event_id and probe_json.get("ok") is False)
    d = subprocess.run([sys.executable, str(ROOT / "bin" / "task_outbox.py"), "deliver",
                        "--board", str(cli_board), "--json", event_id], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=30)
    check("CLI deliver returns payload", d.returncode == 0 and json.loads(d.stdout or "{}").get("event", {}).get("event_id") == event_id)
    a1 = subprocess.run([sys.executable, str(ROOT / "bin" / "task_outbox.py"), "ack",
                         "--board", str(cli_board), "--by", "lead", "--json", event_id],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    a2 = subprocess.run([sys.executable, str(ROOT / "bin" / "task_outbox.py"), "ack",
                         "--board", str(cli_board), "--by", "lead", "--json", event_id],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    check("CLI ack is idempotent and probe becomes 0",
          a1.returncode == 0 and a2.returncode == 0
          and json.loads(a1.stdout or "{}").get("ack_id") == json.loads(a2.stdout or "{}").get("ack_id")
          and subprocess.run([sys.executable, str(ROOT / "bin" / "task_outbox.py"), "probe",
                              "--board", str(cli_board)], capture_output=True, timeout=30).returncode == 0)

    # D-136/T-347 gates preserved: unclassified/open question/blocked not dispatched; schema unchanged.
    gate = base / "gate.json"
    board(gate, [
        task("T-040", ui="unknown"),
        Task(id="T-041", title="blocked", kind="build", goal="g", acceptance="a", impact=5, cost="S",
             tie=0, ui_impact="no", ui_note="a", status="blocked", question="waiting"),
    ])
    gate_result = dispatch(gate, max_per_agent=1)
    check("D-136 unclassified and question tasks are not claimed",
          gate_result["assignments"] == [] and TaskBoard.load(gate).task("T-040").status == "open"
          and TaskBoard.load(gate).task("T-041").status == "blocked")
    b = TaskBoard.load(bpath).task("T-001")
    # Schema grew legitimately after T-352 (T-346 lease, T-347 staged, T-353
    # lease fields, T-359 agent gate, T-417 revision/write_scopes). The outbox
    # contract is: no keys OUTSIDE the known Task schema may appear.
    allowed = {"id", "title", "kind", "goal", "acceptance", "status", "owner",
               "impact", "cost", "tie", "created_at", "claimed_at", "finished_at",
               "prereg", "verdict", "evidence", "limitations", "reason", "question",
               "trace_id", "blocked_by", "controls", "ui_impact", "ui_note",
               "ui_evidence", "agent_impact", "agent_note", "agent_evidence",
               "submitted_at", "verification", "acceptance_record",
               "acceptance_authority", "lease_owner", "lease_generation",
               "lease_until", "heartbeat_at", "revision", "write_scopes", "auto",
               "plan"}
    check("Task schema/fields unchanged by outbox (no keys outside known schema)",
          set(b.as_dict()) <= allowed)

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-352 outbox: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
