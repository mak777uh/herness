"""T-415 F-27 fault-injection matrix: attempt/question/board/history windows.

These tests deliberately inject failures into task_loop's multi-file stores and
record the exact durable state at the crash window.  They assert fail-closed
observable properties (no false final, lock released) and expose the known
non-atomic cross-file windows documented in the T-415 report.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.task_loop import LoopPaths, run_loop  # noqa: E402
from core.task_protocol import AttemptLog, QuestionQueue, Task, TaskBoard  # noqa: E402
from core.task_history import TaskHistoryStore  # noqa: E402

CASES = []


def check(name, ok):
    CASES.append((name, bool(ok)))


def make_fixture(td):
    root = Path(td)
    board_path = root / "board.json"
    task = Task(id="T-001", title="Fault task", kind="build", goal="goal",
                acceptance="acceptance", impact=5, cost="S", tie=0,
                created_at="2026-12-19T00:00:00Z", ui_impact="no", ui_note="fixture")
    TaskBoard(tasks=[task]).save(board_path)
    paths = LoopPaths(board=board_path, questions=root / "questions.jsonl",
                      attempts=root / "attempts.jsonl", stuck=root / "stuck.jsonl",
                      out_dir=root, lock=root / "loop.lock")
    return root, board_path, paths


def run_expect_oserror(paths, executor, max_attempts=1):
    try:
        run_loop(paths, "lead", executor, max_tasks=1, max_attempts=max_attempts)
        return False
    except OSError:
        return True


# 1. Attempt log failure: attempt is not reported/durable; board stays claimed, no false final.
with tempfile.TemporaryDirectory(prefix="t415-attempt-") as td:
    root, board_path, paths = make_fixture(td)
    original_append = AttemptLog.append

    def fail_attempt_append(self, attempt):
        raise OSError("injected attempt write failure")

    AttemptLog.append = fail_attempt_append
    try:
        failed = run_expect_oserror(
            paths, lambda _: {"action": "attempt", "outcome": "FAIL", "measure": "0"})
    finally:
        AttemptLog.append = original_append
    board = TaskBoard.load(board_path)
    check("attempt failure: error propagates, lock released, board claimed (no finished)",
          failed and not paths.lock.exists() and board.task("T-001").status == "claimed"
          and not paths.attempts.exists() and not paths.questions.exists())

# 2. QuestionQueue.save failure before board.save: memory rollback, disk still claimed.
with tempfile.TemporaryDirectory(prefix="t415-question-") as td:
    root, board_path, paths = make_fixture(td)
    original_save = QuestionQueue.save

    def fail_question_save(self, path=None):
        raise OSError("injected question write failure")

    QuestionQueue.save = fail_question_save
    try:
        failed = run_expect_oserror(paths, lambda _: {"action": "block", "question": "Нужен ответ"})
    finally:
        QuestionQueue.save = original_save
    board = TaskBoard.load(board_path)
    check("question save failure before board: disk claimed, no question file, lock released",
          failed and not paths.lock.exists() and board.task("T-001").status == "claimed"
          and not paths.questions.exists())

# 3. Question saved then TaskBoard.save failure: known F-27 partial window.
with tempfile.TemporaryDirectory(prefix="t415-board-block-") as td:
    root, board_path, paths = make_fixture(td)
    original_save = TaskBoard.save
    calls = {"n": 0}

    def fail_second_board_save(self, path):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("injected board write failure after question")
        original_save(self, path)

    TaskBoard.save = fail_second_board_save
    try:
        failed = run_expect_oserror(paths, lambda _: {"action": "block", "question": "Нужен ответ"})
    finally:
        TaskBoard.save = original_save
    board = TaskBoard.load(board_path)
    questions = QuestionQueue.load(paths.questions)
    check("board save failure after question exposes partial window: question on disk, board claimed",
          failed and not paths.lock.exists() and board.task("T-001").status == "claimed"
          and len(questions.open_for_task("T-001")) == 1)

# 4. Board finish save failure: disk remains claimed, no false finished result.
with tempfile.TemporaryDirectory(prefix="t415-board-finish-") as td:
    root, board_path, paths = make_fixture(td)
    original_save = TaskBoard.save
    calls = {"n": 0}

    def fail_second_board_save_finish(self, path):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("injected board write failure after finish")
        original_save(self, path)

    TaskBoard.save = fail_second_board_save_finish
    try:
        failed = run_expect_oserror(
            paths, lambda _: {"verdict": "PASS",
                              "evidence": [{"kind": "command", "ref": "fake", "rc": 0}],
                              "limitations": "fixture"})
    finally:
        TaskBoard.save = original_save
    board = TaskBoard.load(board_path)
    check("board finish save failure: disk claimed, no durable done/result",
          failed and not paths.lock.exists() and board.task("T-001").status == "claimed"
          and board.task("T-001").verdict is None)

# 5. History receipt save failure: unread remains unread, board claimed, lock released.
with tempfile.TemporaryDirectory(prefix="t415-history-") as td:
    root, board_path, paths = make_fixture(td)
    history_path = root / "taskhistory.json"
    history = TaskHistoryStore.empty()
    history.append_comment("T-001", "owner", "Новый owner comment", at="2026-12-19T00:00:00Z",
                           source="typed", entry_id="he-own-1")
    history.save(history_path)
    paths.history = history_path
    original_save = TaskHistoryStore.save

    def fail_history_save(self, path):
        raise OSError("injected history receipt write failure")

    TaskHistoryStore.save = fail_history_save
    try:
        failed = run_expect_oserror(
            paths, lambda context: {
                "verdict": "PASS", "acknowledged_comment_ids": ["he-own-1"],
                "evidence": [{"kind": "command", "ref": "fake", "rc": 0}],
                "limitations": "fixture",
            })
    finally:
        TaskHistoryStore.save = original_save
    board = TaskBoard.load(board_path)
    reloaded = TaskHistoryStore.load(history_path)
    check("history receipt save failure: unread remains, disk claimed, no false final",
          failed and not paths.lock.exists() and board.task("T-001").status == "claimed"
          and [e.id for e in reloaded.unread_comments("T-001", "lead")] == ["he-own-1"])

# 6. Matrix summary invariants: each injected failure releases loop lock and never produces done.
summary_ok = True
for name, ok in CASES:
    summary_ok = summary_ok and ok
check("fault matrix: all injected windows fail closed (no false final, lock released)", summary_ok)

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-415 task_loop fault matrix: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
