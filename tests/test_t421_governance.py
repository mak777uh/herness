"""T-421 tests: governance/lifecycle automation fixes (F-19/F-20/F-31/F-34/F-49/F-62).

Run: python tests/test_t421_governance.py
Uses temp files only; no network, no LLM, no production board writes.
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import board_gate  # noqa: E402
from core.task_protocol import (  # noqa: E402
    Evidence,
    ACTIVE_STATUSES, QUESTION_BLOCK_REASONS, STAGED_STATUSES, WIP_STATUSES,
    QuestionQueue, Task, TaskBoard, TaskProtocolError, block_task, record_attempt,
    AttemptLog, is_eligible_for_dispatch, wip_count,
)
from bin import hs  # noqa: E402


EVID = Evidence(kind="test", ref="cmd", rc=0)


def mk(tid: str, *, status: str = "open", owner: str | None = None, impact: int = 3,
       cost: str = "S", created_at: str = "2026-12-19T09:00:00Z", **extra) -> Task:
    base = dict(id=tid, title="fixture " + tid, kind="experiment", goal="g", acceptance="a",
                status=status, owner=owner, impact=impact, cost=cost, tie=0,
                created_at=created_at, ui_impact="no", ui_note="fixture only")
    if status not in ("open",):
        base["claimed_at"] = "2026-12-19T09:00:01Z"
    if status in ("submitted", "verified", "accepted", "rejected", "needs_revision"):
        base["submitted_at"] = "2026-12-19T09:00:02Z"
        base["verdict"] = "PASS"
    if status in ("done", "accepted"):
        base["finished_at"] = "2026-12-19T09:00:03Z"
        base["verdict"] = "PASS"
    base.update(extra)
    return Task(**base)


class BoardSizeGate(unittest.TestCase):
    def test_oversized_board_save_rejected_and_existing_bytes_intact(self) -> None:
        base = Path(tempfile.mkdtemp(prefix="t421-gate-"))
        target = base / "board.json"
        target.write_bytes(b"ORIGINAL-BOARD")
        before = hashlib.sha256(target.read_bytes()).hexdigest()
        board = TaskBoard()
        for i in range(150):
            board.add_task(mk(f"T-{9000+i}", title="x"))
            board.tasks[-1].title = "x" * 9000
        self.assertGreater(len(json.dumps(board.as_dict(), ensure_ascii=False, indent=0).encode()), 1_048_576)
        with self.assertRaises(TaskProtocolError) as ctx:
            board.save(target)
        self.assertIn("1 MiB", str(ctx.exception))
        self.assertEqual(hashlib.sha256(target.read_bytes()).hexdigest(), before)
        self.assertFalse(board.last_size_health["ok"])
        self.assertEqual(board.last_size_health["status"], "too_large")
        self.assertLess(board.last_size_health["headroom_bytes"], 0)
        # no leftover tmp files in target dir
        self.assertEqual(sorted(p.name for p in base.iterdir() if not p.name.endswith(".lock")), ["board.json"])

    def test_small_board_saves_and_health_metric(self) -> None:
        base = Path(tempfile.mkdtemp(prefix="t421-gate-ok-"))
        target = base / "board.json"
        board = TaskBoard()
        board.add_task(mk("T-901"))
        board.save(target)
        health = board.last_size_health
        self.assertTrue(health["ok"])
        self.assertEqual(health["status"], "ok")
        self.assertEqual(health["limit_bytes"], 1_048_576)
        self.assertEqual(health["bytes"], target.stat().st_size)
        self.assertGreater(health["headroom_bytes"], 0)
        # health snapshot is not serialized into the board file
        self.assertNotIn("last_size_health", target.read_text(encoding="utf-8"))
        self.assertNotIn("headroom_bytes", target.read_text(encoding="utf-8"))

    def test_board_helpers(self) -> None:
        exact = board_gate.board_health(b"a" * board_gate.MAX_BOARD_BYTES)
        self.assertTrue(exact["ok"])
        self.assertEqual(exact["headroom_bytes"], 0)
        over = board_gate.check_board_size(b"a" * (board_gate.MAX_BOARD_BYTES + 1))
        self.assertFalse(over["ok"])
        self.assertIn("exceeds 1 MiB", over["error"])

    def test_live_board_fits_gate(self) -> None:
        live = ROOT / "lab" / "tasks" / "board.json"
        if live.exists():
            size = live.stat().st_size
            self.assertLessEqual(size, board_gate.MAX_BOARD_BYTES, f"live board {size} bytes exceeds 1 MiB")


class LiveExitCodes(unittest.TestCase):
    def test_only_done_is_zero(self) -> None:
        self.assertEqual(hs.live_exit_code({"status": "done"}), 0)
        self.assertEqual(hs.live_exit_code({"status": "flail"}), 10)
        self.assertEqual(hs.live_exit_code({"status": "budget"}), 11)
        self.assertEqual(hs.live_exit_code({"status": "incomplete"}), 12)
        self.assertEqual(hs.live_exit_code({"status": "error"}), 12)
        self.assertEqual(hs.live_exit_code({"status": None}), 12)
        self.assertEqual(hs.live_exit_code({}), 12)
        self.assertEqual(hs.live_exit_code({"status": "weird"}), 13)
        self.assertNotEqual(hs.live_exit_code({"status": "flail"}), 0)
        self.assertNotEqual(hs.live_exit_code({"status": "budget"}), 0)

    def test_live_health_metric(self) -> None:
        h = hs.live_health()
        self.assertIn("ok", h)
        self.assertEqual(h["limit_bytes"], 1_048_576)
        if (ROOT / "lab" / "tasks" / "board.json").exists():
            self.assertTrue(h["ok"], h)


class WipClasses(unittest.TestCase):
    def test_wip_includes_staged_waiting_and_rework(self) -> None:
        for s in ("claimed", "running", "review", "submitted", "verified", "needs_revision"):
            self.assertIn(s, WIP_STATUSES)
        for s in ("open", "blocked", "done", "accepted", "rejected"):
            self.assertNotIn(s, WIP_STATUSES)
        # superset of old ACTIVE_STATUSES
        self.assertTrue(set(ACTIVE_STATUSES) <= set(WIP_STATUSES))
        b = TaskBoard()
        b.add_task(mk("T-920", status="submitted", owner="w", limitations="fixture", kind="research", evidence=(EVID,)))
        b.add_task(mk("T-921", status="verified", owner="w", limitations="fixture", kind="research", evidence=(EVID,), verification={"outcome": "PASS", "evidence": [{"kind": "command", "ref": "cmd", "rc": 0}], "note": "ok", "verifier": "lead", "at": "2026-12-19T09:05:00Z"}))
        b.add_task(mk("T-922", status="needs_revision", owner="w", limitations="fixture", kind="research", evidence=(EVID,), verification={"outcome": "NEEDS_REVISION", "evidence": [{"kind": "command", "ref": "cmd", "rc": 1}], "note": "fix", "verifier": "lead", "at": "2026-12-19T09:05:00Z"}))
        b.add_task(mk("T-923", status="open"))
        b.add_task(mk("T-924", status="rejected", owner="w", kind="research", evidence=(EVID,), limitations="fixture", finished_at="2026-12-19T00:00:00Z", verification={"outcome": "FAIL", "evidence": [{"kind": "command", "ref": "cmd", "rc": 1}], "note": "rejected fixture", "verifier": "lead", "at": "2026-12-19T00:00:00Z"}))
        self.assertEqual(wip_count(b), 3)
        self.assertEqual(wip_count(b, exclude_task_id="T-920"), 2)

    def test_wip_counts_shared_by_lead_cycle_and_task_loop(self) -> None:
        import inspect
        from core import task_loop
        import bin.lead_cycle as lead_cycle
        self.assertIn("WIP_STATUSES", inspect.getsource(lead_cycle))
        self.assertIn("WIP_STATUSES", inspect.getsource(task_loop))

    def test_task_loop_refuses_when_staged_wip_present(self) -> None:
        import tempfile
        from core.task_loop import LoopError, LoopPaths, run_loop
        base = Path(tempfile.mkdtemp(prefix="t421-loop-"))
        board_path = base / "board.json"
        TaskBoard(tasks=[mk("T-930", status="submitted", owner="w", kind="research", evidence=(EVID,), limitations="fixture")]).save(board_path)
        paths = LoopPaths(board=board_path, questions=base / "questions.jsonl",
                          attempts=base / "attempts.jsonl", stuck=base / "stuck.jsonl",
                          lock=base / "loop.lock", out_dir=base / "out")
        with self.assertRaises(LoopError) as ctx:
            run_loop(paths, "executor-research", lambda ctx: {"verdict": "PASS", "evidence": []}, max_tasks=1)
        self.assertIn("T-930", str(ctx.exception))
        self.assertFalse(paths.lock.exists())


class EligibilityFairness(unittest.TestCase):
    def test_eligibility_before_priority(self) -> None:
        b = TaskBoard()
        b.add_task(mk("T-940", status="open", impact=5, ui_impact="unknown"))
        b.add_task(mk("T-941", status="open", impact=1, blocked_by=("T-999",)))
        b.add_task(mk("T-942", status="open", impact=2, created_at="2026-12-19T09:00:00Z"))
        b.add_task(mk("T-943", status="open", impact=2, created_at="2026-12-18T09:00:00Z"))
        chosen = b.next_task()
        self.assertEqual(chosen.id, "T-943")  # high-impact unknown/blocked are NOT eligible
        ok, why = is_eligible_for_dispatch(b.task("T-940"), b)
        self.assertFalse(ok)
        self.assertEqual(why, "ui_impact_unknown")
        ok, why = is_eligible_for_dispatch(b.task("T-941"), b)
        self.assertFalse(ok)
        self.assertIn("blocked_by", why)

    def test_aging_oldest_eligible_first_within_same_priority(self) -> None:
        b = TaskBoard()
        b.add_task(mk("T-951", status="open", impact=3, created_at="2026-12-19T09:00:00Z"))
        b.add_task(mk("T-952", status="open", impact=3, created_at="2026-12-17T09:00:00Z"))
        b.add_task(mk("T-953", status="open", impact=3, created_at="2026-12-18T09:00:00Z"))
        self.assertEqual(b.next_task().id, "T-952")
        # higher impact still wins even if newer
        b.add_task(mk("T-954", status="open", impact=4, created_at="2026-12-19T10:00:00Z"))
        self.assertEqual(b.next_task().id, "T-954")

    def test_blocked_by_closed_archive_or_done(self) -> None:
        b = TaskBoard()
        b.add_task(mk("T-960", status="done", owner="w", kind="research", evidence=(EVID,), limitations="fixture"))
        b.add_task(mk("T-961", status="open", blocked_by=("T-960",)))
        self.assertTrue(is_eligible_for_dispatch(b.task("T-961"), b)[0])

    def test_nothing_eligible_returns_none(self) -> None:
        b = TaskBoard()
        b.add_task(mk("T-965", status="open", blocked_by=("T-404",)))
        self.assertIsNone(b.next_task())


class QuestionLifecycle(unittest.TestCase):
    def _blocked(self):
        base = Path(tempfile.mkdtemp(prefix="t421-q-"))
        b = TaskBoard(tasks=[mk("T-970", status="running", owner="w")])
        q = QuestionQueue(path=base / "questions.jsonl")
        task, question = block_task(b, q, "T-970", "w", "Нужно решение владельца?", block_reason="open_question")
        return b, q, question

    def test_superseded_with_reason_and_link(self) -> None:
        b, q, question = self._blocked()
        closed = q.close(question.id, "superseded", "owner", "объединён с Q-0001")
        self.assertEqual(closed.status, "superseded")
        self.assertEqual(closed.close_reason, "объединён с Q-0001")
        self.assertEqual(closed.closed_by, "owner")
        self.assertTrue(closed.closed_at)
        self.assertEqual(q.open_for_task("T-970"), [])
        # reload roundtrip preserves closure fields
        q2 = QuestionQueue.load(q.path)
        got = q2.by_id(question.id)
        self.assertEqual(got.status, "superseded")
        self.assertEqual(got.close_reason, "объединён с Q-0001")
        self.assertEqual(got.closed_by, "owner")

    def test_not_applicable_requires_reason_and_no_reclose(self) -> None:
        b, q, question = self._blocked()
        for status, reason in (("not_applicable", " "), ("answered", "x"), ("open", "x")):
            with self.assertRaises(TaskProtocolError):
                q.close(question.id, status, "owner", reason)
        self.assertEqual(q.by_id(question.id).status, "open")  # failed closes left it open
        closed = q.close(question.id, "not_applicable", "owner", "задача отменена")
        self.assertEqual(closed.status, "not_applicable")
        with self.assertRaises(TaskProtocolError):
            q.close(question.id, "superseded", "owner", "повторно")
        with self.assertRaises(TaskProtocolError):
            q.answer(question.id, "late answer", "owner")

    def test_outcome_validation_rejects_answer_on_closed_and_fields_on_open(self) -> None:
        b, q, question = self._blocked()
        from core.task_protocol import Question
        bad = Question(**{**question.as_dict(), "status": "superseded", "close_reason": ""})
        with self.assertRaises(TaskProtocolError):
            bad.validate()
        bad2 = Question(**{**question.as_dict(), "closed_by": "owner"})
        with self.assertRaises(TaskProtocolError):
            bad2.validate()  # open question must not carry closed_by
        bad3 = Question(**{**question.as_dict(), "block_reason": "nonsense"})
        with self.assertRaises(TaskProtocolError):
            bad3.validate()
        # closed with answer fields is invalid
        bad4 = Question(**{**question.as_dict(), "status": "not_applicable", "closed_by": "o",
                           "closed_at": "2026-12-19T09:00:00Z", "close_reason": "r",
                           "answer": "should not be here"})
        with self.assertRaises(TaskProtocolError):
            bad4.validate()

    def test_block_reason_typed(self) -> None:
        b, q, question = self._blocked()
        self.assertEqual(question.block_reason, "open_question")
        for reason in QUESTION_BLOCK_REASONS:
            self.assertIn(reason, ("open_question", "stuck_guard", "owner_decision", "attempt_budget", "other"))
        with self.assertRaises(TaskProtocolError):
            block_task(b, q, "T-970", "w", "x?", block_reason="whatever")

    def test_stuck_guard_uses_typed_block_reason(self) -> None:
        base = Path(tempfile.mkdtemp(prefix="t421-stuck-"))
        b = TaskBoard(tasks=[mk("T-975", status="running", owner="w")])
        q = QuestionQueue(path=base / "questions.jsonl")
        attempts = AttemptLog.load(base / "attempts.jsonl")
        out = None
        for i in range(3):
            out = record_attempt(b, attempts, q, base / "stuck.jsonl", "T-975", "w", "FAIL",
                                 measure="same", note="same failure again")
        self.assertTrue(out["stuck"])
        self.assertEqual(out["question"]["block_reason"], "stuck_guard")
        self.assertEqual(b.task("T-975").status, "blocked")

    def test_unblock_after_closed_question(self) -> None:
        from core.task_protocol import unblock_task
        b, q, question = self._blocked()
        with self.assertRaises(TaskProtocolError):
            unblock_task(b, q, "T-970", "owner")  # still open -> refuse
        q.close(question.id, "superseded", "owner", "неактуально")
        task = unblock_task(b, q, "T-970", "owner")
        self.assertEqual(task.status, "open")
        self.assertIsNone(task.owner)


class RejectedResubmit(unittest.TestCase):
    def _rejected(self) -> TaskBoard:
        b = TaskBoard(tasks=[mk("T-980", status="running", owner="w", kind="research")])
        b.submit("T-980", "w", {"verdict": "PASS",
                                "evidence": [{"kind": "test", "ref": "cmd", "rc": 0}],
                                "limitations": "fixture"})
        b.verify("T-980", "lead", {"outcome": "FAIL",
                                    "evidence": [{"kind": "command", "ref": "cmd", "rc": 1}],
                                    "note": "не хватает доказательств"})
        return b

    def test_explicit_resubmit_path(self) -> None:
        b = self._rejected()
        self.assertEqual(b.task("T-980").status, "rejected")
        # non-authorized actor cannot resubmit
        with self.assertRaises(TaskProtocolError):
            b.resubmit_rejected("T-980", "w", {}, actor="w")
        task = b.resubmit_rejected("T-980", "w", {}, actor="lead", note="повторная подача после доработки")
        self.assertEqual(task.status, "open")
        self.assertIsNone(task.owner)
        self.assertIsNone(task.reason)  # open task carries no stale reason/verdict
        self.assertEqual(task.evidence, ())
        self.assertIsNone(task.verification)
        # can be claimed again by an executor and resubmitted
        b.claim("T-980", "w2")
        self.assertEqual(b.task("T-980").status, "claimed")
        b.submit("T-980", "w2", {"verdict": "PASS",
                                  "evidence": [{"kind": "test", "ref": "cmd2", "rc": 0}],
                                  "limitations": "fixture 2"})
        self.assertEqual(b.task("T-980").status, "submitted")

    def test_resubmit_requires_rejected_and_ui_classified(self) -> None:
        b = TaskBoard(tasks=[mk("T-981", status="running", owner="w", kind="research")])
        with self.assertRaises(TaskProtocolError):
            b.resubmit_rejected("T-981", "w", {}, actor="owner")
        b2 = self._rejected()
        b2.tasks[0].ui_impact = "unknown"
        with self.assertRaises(TaskProtocolError):
            b2.resubmit_rejected("T-980", "w", {}, actor="owner")


if __name__ == "__main__":
    unittest.main(verbosity=2)
