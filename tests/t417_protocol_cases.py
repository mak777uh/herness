"""T-417: task-protocol reject-path integrity (F-08/F-09/F-23/F-29/F-31).

Small tested protocol slice: full rollback, strict from_dict, ui_impact gate,
visible rejected queue + explicit requeue, staged-contract non-bypass.
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_protocol import (  # noqa: E402
    Evidence, QuestionQueue, Task, TaskBoard, TaskProtocolError,
    render_agent_state, render_worklist,
)
from core.task_packet import (  # noqa: E402
    CANCELLATION_SCHEMA, SUBMISSION_PACKET_SCHEMA, Cancellation, SubmissionPacket,
)

CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object, detail: str = "") -> None:
    if not ok and detail:
        name = f"{name} ({detail[:160]})"
    CASES.append((name, bool(ok)))


def raises(fn) -> bool:
    try:
        fn()
    except TaskProtocolError:
        return True
    return False


def task(tid: str, *, status: str = "claimed", kind: str = "experiment",
         ui_impact: str = "no", **extra) -> Task:
    base = dict(
        id=tid, title="T-417 protocol fixture", kind=kind,
        goal="protocol integrity fixture", acceptance="synthetic",
        impact=3, cost="S", tie=0,
        created_at="2026-12-19T00:00:00Z",
        ui_impact=ui_impact, ui_note="protocol fixture only",
        status=status, owner="worker" if status != "open" else None,
        claimed_at="2026-12-19T00:00:01Z" if status != "open" else None,
    )
    if kind == "experiment" and status != "open":
        base.update(prereg="lab/prereg/old.json",
                    controls={"fires": "seen", "silent": "none", "specific": "yes"})
    base.update(extra)
    return Task(**base)


def submission(verdict: str = "PASS", **extra) -> dict:
    out = {
        "verdict": verdict,
        "evidence": [{"kind": "test", "ref": "python -c pass", "rc": 0}],
        "limitations": "synthetic T-417 fixture only",
    }
    out.update(extra)
    return out


def verification(outcome: str = "FAIL", **extra) -> dict:
    rc = 0 if outcome == "PASS" else 1
    out = {
        "outcome": outcome,
        "evidence": [{"kind": "command", "ref": "python -c pass", "rc": rc}],
        "note": ("independent PASS" if outcome == "PASS"
                 else "rejected reason: failed independent verification"),
    }
    out.update(extra)
    return out


# F-08: rejected direct finish must not leave a half-mutated board.
b = TaskBoard(tasks=[task("T-980", status="running")])
before = copy.deepcopy(b.as_dict())
failed = False
try:
    b.finish("T-980", "worker", {
        "verdict": "PASS",
        "evidence": [{"kind": "test", "ref": "python -c pass", "rc": 0}],
        "limitations": "x",
        "ui_impact": "no", "ui_note": "fixture",
        "prereg": "lab/prereg/new.json",
        "controls": {"fires": "seen", "silent": "", "specific": "yes"},
    })
except TaskProtocolError:
    failed = True
check("F-08 rejected finish raises", failed)
check("F-08 rejected finish restores full board snapshot (running/prereg/controls/updated_at)",
      b.as_dict() == before)
check("F-08 task remains previous status running", b.task("T-980").status == "running")
check("F-08 prereg/controls/updated_at restored",
      b.task("T-980").prereg == "lab/prereg/old.json"
      and b.task("T-980").controls == {"fires": "seen", "silent": "none", "specific": "yes"}
      and b.updated_at == before["updated_at"])

# F-09: JSON null and wrong types must not be coerced through str().
base = {
    "id": "T-981", "title": "strict", "kind": "build", "goal": "g",
    "acceptance": "a", "status": "open", "created_at": "2026-12-19T00:00:00Z",
}
for field in ("title", "goal", "acceptance", "created_at"):
    bad = dict(base)
    bad[field] = None
    check(f"F-09 null {field} rejected (no 'None' string)",
          raises(lambda bad=bad: Task.from_dict(bad).validate()))
bad = dict(base)
bad["blocked_by"] = [None]
check("F-09 blocked_by [null] rejected", raises(lambda: Task.from_dict(bad).validate()))
bad = dict(base)
bad["title"] = 123
check("F-09 wrong-type title rejected", raises(lambda: Task.from_dict(bad).validate()))
check("F-09 Evidence.ref null rejected",
      raises(lambda: Evidence.from_dict({"kind": "file", "ref": None}).validate()))
check("F-09 Evidence.kind null rejected",
      raises(lambda: Evidence.from_dict({"kind": None, "ref": "x"}).validate()))

# F-23: submit Evidence.from_dict exception must roll back all earlier mutations.
b = TaskBoard(tasks=[task("T-982", status="running")])
before = copy.deepcopy(b.as_dict())
failed = False
try:
    b.submit("T-982", "worker", {
        "verdict": "PASS", "evidence": [None], "limitations": "x",
        "ui_impact": "no", "ui_note": "changed note",
        "prereg": "lab/prereg/new.json",
        "controls": {"fires": "new", "silent": "new", "specific": "new"},
        "submitted_at": "2026-12-19T00:01:00Z",
    })
except TaskProtocolError:
    failed = True
check("F-23 submit malformed evidence raises", failed)
check("F-23 submit failed leaves full board snapshot unchanged", b.as_dict() == before)

# F-29: ui_impact=unknown must not pass next/claim/finish.
unknown_open = Task(
    id="T-983", title="unknown impact", kind="build", goal="g", acceptance="a",
    created_at="2026-12-19T00:00:00Z", ui_impact="unknown",
)
ub = TaskBoard(tasks=[unknown_open])
check("F-29 next_task skips open ui_impact=unknown", ub.next_task() is None)
before = copy.deepcopy(ub.as_dict())
check("F-29 claim refuses ui_impact=unknown", raises(lambda: ub.claim("T-983", "worker")))
check("F-29 refused claim leaves board unchanged", ub.as_dict() == before)

unknown_claimed = Task(
    id="T-984", title="unknown impact claimed", kind="build", goal="g", acceptance="a",
    created_at="2026-12-19T00:00:00Z", ui_impact="unknown",
    status="claimed", owner="worker", claimed_at="2026-12-19T00:00:01Z",
)
cb = TaskBoard(tasks=[unknown_claimed])
before = copy.deepcopy(cb.as_dict())
check("F-29 finish refuses ui_impact=unknown",
      raises(lambda: cb.finish("T-984", "worker", submission())))
check("F-29 refused finish leaves unknown task claimed", cb.as_dict() == before)

# F-31: rejected must be visible in both worklist projections with reason/owner/requeue path.
rb = TaskBoard(tasks=[task("T-985", status="claimed")])
rb.submit("T-985", "worker", submission())
rb.verify("T-985", "verifier", verification())
check("F-31 fixture task is rejected", rb.task("T-985").status == "rejected")
wl = render_worklist(rb, QuestionQueue())
ast = render_agent_state(rb, QuestionQueue())
check("F-31 rejected visible in WORKLIST with id/owner/reason",
      "T-985" in wl and "rejected" in wl and "worker" in wl
      and "rejected reason: failed independent verification" in wl)
check("F-31 rejected visible in AGENT_STATE with requeue path",
      "T-985" in ast and "rejected" in ast and ("requeue" in ast.lower() or "переочеред" in ast.lower()))
try:
    requeued = rb.requeue_rejected("T-985", "lead", note="rework after rejection")
    requeue_ok = (requeued.status == "open" and requeued.owner is None
                  and requeued.verdict is None and requeued.verification is None
                  and requeued.finished_at is None)
    rb.validate()
except (AttributeError, TaskProtocolError):
    requeue_ok = False
check("F-31 explicit requeue_rejected returns clean open task", requeue_ok)
if requeue_ok:
    check("F-31 requeued task is eligible for next_task",
          rb.next_task() is not None and rb.next_task().id == "T-985")

with tempfile.TemporaryDirectory() as td:
    cli_board = TaskBoard(tasks=[task("T-987", status="claimed", kind="build")])
    cli_board.submit("T-987", "worker", submission())
    cli_board.verify("T-987", "verifier", verification())
    board_path = Path(td) / "board.json"
    cli_board.save(board_path)
    proc = subprocess.run(
        [sys.executable, str(ROOT / "bin" / "task_protocol.py"), "requeue",
         str(board_path), "T-987", "--actor", "lead", "--note", "rework",
         "--now", "2026-12-19T00:03:00Z"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    reloaded = TaskBoard.load(board_path)
    check("F-31 CLI requeue rejected -> open persists",
          proc.returncode == 0 and reloaded.task("T-987").status == "open",
          proc.stdout + proc.stderr)

# Staged contract preserved: submitted/verified cannot be bypassed by direct finish.
sb = TaskBoard(tasks=[task("T-986", status="claimed", kind="build")])
sb.submit("T-986", "worker", submission())
check("F-18 direct finish after submit refused",
      raises(lambda: sb.finish("T-986", "worker", submission())))
sb.verify("T-986", "verifier", verification("PASS"))
check("staged successor is verified, not done", sb.task("T-986").status == "verified")
check("F-18 direct finish after verify refused",
      raises(lambda: sb.finish("T-986", "worker", submission())))

# T-417/12.3+12.12: typed durable packet and cancellation contract (concept only).
packet_data = {
    "schema": SUBMISSION_PACKET_SCHEMA,
    "task_id": "T-986", "attempt": 1, "parent_intent": "intent-86",
    "idempotency_key": "T-986/attempt-1", "intent_revision": 2,
    "goal_revision": 1, "context_revision": 1,
    "base_head": "a" * 40, "base_dirty": False,
    "principal": "worker-a", "grant_ref": "grant-1",
    "deliverable_digests": [{"path": "a.txt", "sha256": "b" * 64}],
    "executed_commands": [{"ref": "python -c pass", "rc": 0, "count": 1}],
    "journal": {"path": "runs/t.jsonl", "sha256": "c" * 64, "head": "h1"},
    "proof_state": "unverified", "limitations": "synthetic fixture only",
    "not_claimed": ["no integration"], "questions": [],
    "requested_next_transition": "submitted",
}
try:
    packet = SubmissionPacket.from_dict(packet_data)
    packet_roundtrip = SubmissionPacket.from_dict(packet.as_dict()).as_dict() == packet_data
except (TaskProtocolError, TypeError, ValueError):
    packet_roundtrip = False
check("12.3 typed durable SubmissionPacket round-trip and validate", packet_roundtrip)
bad_packet = copy.deepcopy(packet_data)
bad_packet["limitations"] = None
check("12.3 packet rejects null/wrong-type field",
      raises(lambda: SubmissionPacket.from_dict(bad_packet)))
cancel_data = {
    "schema": CANCELLATION_SCHEMA, "operation_id": "cancel-1",
    "task_id": "T-986", "actor": "owner", "actor_role": "owner",
    "intent_revision": 3, "reason": "stop issuance",
    "requested_at": "2026-12-19T00:02:00Z",
}
try:
    cancel = Cancellation.from_dict(cancel_data)
    cancel_roundtrip = Cancellation.from_dict(cancel.as_dict()).as_dict() == cancel_data
    stale_ok = cancel.stales_passport(3) and not cancel.stales_passport(4)
except (TaskProtocolError, TypeError, ValueError):
    cancel_roundtrip = stale_ok = False
check("12.12 typed Cancellation round-trip, intent revision makes old passport stale",
      cancel_roundtrip and stale_ok)
bad_cancel = dict(cancel_data)
bad_cancel["actor_role"] = "worker"
check("12.12 cancellation rejects non-owner/lead actor role",
      raises(lambda: Cancellation.from_dict(bad_cancel)))

failed_count = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-417 task protocol: {len(CASES)-failed_count}/{len(CASES)} ok; провалов: {failed_count}")
raise SystemExit(0 if failed_count == 0 else 1)
