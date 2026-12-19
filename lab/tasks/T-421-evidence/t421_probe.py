"""T-421 red-baseline repro (pre-fix): which governance holes are real on current code."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from core.task_protocol import TaskBoard, TaskProtocolError  # noqa: E402


def main() -> int:
    base = Path(tempfile.mkdtemp(prefix="t421-repro-"))
    # 1. oversized board save: no 1 MiB gate today
    board = TaskBoard()
    from core.task_protocol import Task
    for i in range(150):
        board.add_task(Task(id=f"T-{9000+i}", title="x", kind="experiment", goal="g", acceptance="a",
                            status="open", owner=None, impact=1, cost="S", ui_impact="no", ui_note="no UI",
                            created_at="2026-12-19T09:00:00Z"))
    target = base / "big-board.json"
    try:
        board.save(target)
        print("1. oversized save: ACCEPTED, bytes =", target.stat().st_size)
    except TaskProtocolError as exc:
        print("1. oversized save rejected:", exc)
    # 2. Wait/WIP classes: next_task ignores review/submitted/verified/needs_revision
    b2 = TaskBoard()
    b2.add_task(Task(id="T-1", title="a", kind="experiment", goal="g", acceptance="a", status="review", owner="u", impact=5, cost="S", ui_impact="no", ui_note="no UI", created_at="2026-12-19T09:00:00Z"))
    b2.add_task(Task(id="T-2", title="b", kind="experiment", goal="g", acceptance="a", status="open", owner=None, impact=1, cost="L", ui_impact="no", ui_note="no UI", created_at="2026-12-19T09:00:00Z"))
    print("2. next_task with a review task in flight picks:", getattr(b2.next_task(), "id", None))
    # 3. question lifecycle statuses accepted by Question? (inspect validate)
    import inspect
    from core import task_protocol
    src = inspect.getsource(task_protocol.Question.validate)
    print("3. Question.validate accepts statuses:", "answered" in src, "| superseded present:", "superseded" in src,
          "| not_applicable present:", "not_applicable" in src)
    # 4. rejected resubmit
    src_re = inspect.getsource(task_protocol.TaskBoard.requeue_rejected)
    print("4. requeue_rejected exists, sets status:", "open" in src_re)
    return 0


if __name__ == "__main__":
    sys.exit(main())
