r"""T-431: тесты раннера исполнителей (unittest, без pytest).

Запуск:
  C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe -m unittest tests.test_subagent_executor -v

Каждый тест строит собственную temp-доску (lab/tasks/board.json реальной очереди не трогается).
"""

from __future__ import annotations

import json
import multiprocessing as mp
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import subagent_executor as ex  # noqa: E402
from core.task_protocol import Evidence, Task, TaskBoard, TaskProtocolError  # noqa: E402

PY = sys.executable


def make_task(task_id: str, *, status: str = "open", owner: str | None = None, impact: int = 3,
              cost: str = "M", tie: int = 0, title: str = "backend refactor", kind: str = "build",
              ui_impact: str = "no", blocked_by: tuple[str, ...] = (), question: str | None = None,
              claimed_at: str | None = None):
    return Task(
        id=task_id, title=title, kind=kind, goal=title + " goal", acceptance=title + " acceptance",
        status=status, owner=owner, impact=impact, cost=cost, tie=tie, ui_impact=ui_impact,
        ui_note=("no shell UI change (T-431 fixture)" if ui_impact == "no" else ("visual UI change (T-431 fixture)" if ui_impact == "yes" else None)),
        blocked_by=blocked_by, question=question, claimed_at=claimed_at,
        agent_impact="no", agent_note="не влияет: temporary fixture data only, no contracts or callers modified",
    )


def write_board(path: Path, tasks: list[Task]) -> None:
    board = TaskBoard(tasks=list(tasks))
    board.validate()
    board.save(path)


class Fixture:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="t431-exec-")
        self.dir = Path(self.tmp.name)
        self.board = self.dir / "board.json"
        self.assignments = self.dir / "executor-assignments.jsonl"
        self.config = self.dir / "executors.json"
        self.config.write_text(json.dumps({"executors": [
            {"name": "executor-code", "families": ["code"]},
            {"name": "executor-ui", "families": ["ui"]},
            {"name": "executor-research", "families": ["research", "security"]},
        ]}), encoding="utf-8")

    def executor(self, name: str) -> dict:
        return ex.get_executor(ex.load_executors(self.config), name)

    def close(self):
        self.tmp.cleanup()


def _race_worker(board: str, assignments: str, config: str, name: str, barrier, queue):
    barrier.wait()
    try:
        res = ex.claim_next(board, ex.get_executor(ex.load_executors(config), name),
                            assignments_path=assignments)
        queue.put((name, bool(res.get("assigned")), res.get("task_id"), res.get("reason")))
    except Exception as error:  # pragma: no cover
        queue.put((name, False, None, f"error:{error}"))


class ExecutorTests(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.close)

    def test_filter_family_and_priority(self):
        write_board(self.fx.board, [
            make_task("T-901", impact=3, cost="M", tie=1, title="backend low"),
            make_task("T-902", impact=5, cost="L", tie=1, title="backend big"),
            make_task("T-903", impact=5, cost="S", tie=1, title="backend small"),
            make_task("T-904", impact=5, cost="S", tie=9, title="UI board widget", ui_impact="yes"),
            make_task("T-905", impact=4, cost="S", tie=1, title="research evidence survey", kind="research"),
        ])
        data = ex.list_candidates(self.fx.board, family="code", assignments_path=self.fx.assignments)
        self.assertEqual([c["id"] for c in data["candidates"]], ["T-903", "T-902", "T-901"])
        ui = ex.list_candidates(self.fx.board, family="ui", assignments_path=self.fx.assignments)
        self.assertEqual([c["id"] for c in ui["candidates"]], ["T-904"])
        res = ex.claim_next(self.fx.board, self.fx.executor("executor-code"), assignments_path=self.fx.assignments)
        self.assertTrue(res["assigned"])
        self.assertEqual(res["task_id"], "T-903")
        self.assertIn("executor-code", res["prompt"])

    def test_blocked_and_unknown_and_question_skip(self):
        write_board(self.fx.board, [
            make_task("T-911", status="blocked", question="?"),
            make_task("T-912", blocked_by=("T-911",), title="backend cycle"),
            make_task("T-913", ui_impact="unknown", title="backend unknown ui"),
            make_task("T-915", status="claimed", owner="someone", title="backend claimed", claimed_at="2026-12-19T08:00:00Z"),
            make_task("T-916", impact=1, title="backend fine"),
        ])
        data = ex.list_candidates(self.fx.board, family="code", assignments_path=self.fx.assignments)
        self.assertEqual([c["id"] for c in data["candidates"]], ["T-916"])
        res = ex.claim_next(self.fx.board, self.fx.executor("executor-code"), assignments_path=self.fx.assignments)
        self.assertEqual(res["task_id"], "T-916")

    def test_t361_excluded_and_question_rejected(self):
        # открытый вопрос в open-задаче не проходит validate доски (инвариант core) — фильтр тоже его режет
        task = make_task("T-917", title="backend with question")
        task.question = "?"
        ok, why = ex.eligible(task, done_ids=set())
        self.assertFalse(ok)
        self.assertEqual(why, "open_question")
        write_board(self.fx.board, [make_task("T-361", title="backend but seeded", ui_impact="yes")])
        data = ex.list_candidates(self.fx.board, family="all", assignments_path=self.fx.assignments)
        self.assertEqual(data["candidates"], [])
        res = ex.claim_next(self.fx.board, self.fx.executor("executor-code"), assignments_path=self.fx.assignments)
        self.assertFalse(res["assigned"])
        self.assertEqual(res["reason"], "no_eligible_task")

    def test_single_claim_idempotency_and_no_duplicate_assignment(self):
        write_board(self.fx.board, [make_task("T-921", title="backend one"), make_task("T-922", impact=1, title="backend two")])
        ex_obj = self.fx.executor("executor-code")
        first = ex.claim_next(self.fx.board, ex_obj, assignments_path=self.fx.assignments)
        self.assertTrue(first["assigned"])
        self.assertEqual(first["task_id"], "T-921")
        second = ex.claim_next(self.fx.board, ex_obj, assignments_path=self.fx.assignments)
        self.assertFalse(second["assigned"])
        self.assertTrue(second["duplicate"])
        self.assertEqual(second["task_id"], "T-921")
        self.assertEqual(second["assignment_id"], first["assignment_id"])
        claims = [a for a in ex.read_assignments(self.fx.assignments) if a["event"] == "claimed"]
        self.assertEqual(len(claims), 1)
        board = TaskBoard.load(self.fx.board)
        self.assertEqual(board.task("T-921").status, "claimed")
        self.assertEqual(board.task("T-921").owner, "executor-code")
        self.assertEqual(board.task("T-922").status, "open")

    def test_concurrent_claim_race_through_lock(self):
        write_board(self.fx.board, [make_task("T-931", title="backend race one"), make_task("T-932", title="backend race two")])
        ctx = mp.get_context("spawn")
        workers = 6
        barrier = ctx.Barrier(workers)
        queue = ctx.Queue()
        procs = [ctx.Process(target=_race_worker, args=(str(self.fx.board), str(self.fx.assignments),
                                                         str(self.fx.config), "executor-code", barrier, queue))
                 for _ in range(workers)]
        for p in procs:
            p.start()
        results = [queue.get(timeout=60) for _ in range(workers)]
        for p in procs:
            p.join(timeout=60)
        assigned = [r for r in results if r[1]]
        self.assertEqual(len(assigned), 1, results)
        claims = [a for a in ex.read_assignments(self.fx.assignments) if a["event"] == "claimed"]
        self.assertEqual(len(claims), 1)
        # после гонки: победитель один, остальные видят already_active/no_eligible_task; T-932 остаётся open
        for r in results:
            if not r[1]:
                self.assertIn(r[3], ("already_active", "no_eligible_task", "assignment_exists"))
        board = TaskBoard.load(self.fx.board)
        self.assertEqual((board.task("T-931").status, board.task("T-932").status), ("claimed", "open"))
        self.assertEqual(board.task("T-931").owner, "executor-code")
        # повторный claim тем же исполнителем — duplicate, новых записей нет
        other = ex.claim_next(self.fx.board, self.fx.executor("executor-code"), assignments_path=self.fx.assignments)
        self.assertFalse(other["assigned"])
        self.assertTrue(other["duplicate"])
        self.assertEqual(len([a for a in ex.read_assignments(self.fx.assignments) if a["event"] == "claimed"]), 1)
        # два исполнителя с семьёй code не берут одну и ту же задачу: каждый получает разную
        ex.claim_next(self.fx.board, ex.get_executor(
            {**ex.load_executors(self.fx.config), "executors": [{"name": "executor-code2", "families": ["code"]}]},
            "executor-code2"), assignments_path=self.fx.assignments)
        claims = [a for a in ex.read_assignments(self.fx.assignments) if a["event"] == "claimed"]
        self.assertEqual(sorted(c["task_id"] for c in claims), ["T-931", "T-932"])
        self.assertEqual(len({c["task_id"] for c in claims}), 2)

    def test_evidence_required_finish(self):
        write_board(self.fx.board, [make_task("T-941", title="backend evidence")])
        claimed = ex.claim_next(self.fx.board, self.fx.executor("executor-code"), assignments_path=self.fx.assignments)
        self.assertTrue(claimed["assigned"], f"claim failed: {claimed.get('reason')}")
        bad = {"verdict": "PASS", "evidence": [], "limitations": "none", "reason": "no evidence"}
        with self.assertRaises(ex.ExecutorError):
            ex.record_result(self.fx.board, "T-941", "executor-code", bad, assignments_path=self.fx.assignments)
        self.assertEqual(TaskBoard.load(self.fx.board).task("T-941").status, "claimed", "claim would have failed silently")
        # core тоже reject: finish с Evidence[] пуст позже проверяется валидацией; раннер — первичный guard
        bad2 = {"verdict": "PASS", "evidence": [{"kind": "test", "ref": "py -m unittest"}], "limitations": "none", "reason": "no rc"}
        with self.assertRaises(ex.ExecutorError):
            ex.record_result(self.fx.board, "T-941", "executor-code", bad2, assignments_path=self.fx.assignments)
        good = {"verdict": "PASS", "evidence": [
            {"kind": "test", "ref": "python -m unittest tests.test_subagent_executor", "rc": 0, "sha256": "a" * 64},
            {"kind": "report", "ref": "lab/reports/T-941-EXECUTOR.md"},
        ], "limitations": "temp fixture", "reason": "tests ok"}
        out = ex.record_result(self.fx.board, "T-941", "executor-code", good, assignments_path=self.fx.assignments)
        self.assertEqual(out["status"], "done")
        self.assertEqual(out["verdict"], "PASS")
        self.assertEqual(out["evidence_count"], 2)
        self.assertTrue(out["assignment_closed"])
        task = TaskBoard.load(self.fx.board).task("T-941")
        self.assertEqual(task.status, "done")
        self.assertEqual(len(task.evidence), 2)
        # after close the executor is idle again and can take the next
        self.assertTrue(ex.is_idle("executor-code", self.fx.board, self.fx.assignments))

    def test_pulse_all_assigns_idle_only_and_no_duplicate(self):
        write_board(self.fx.board, [
            make_task("T-951", impact=5, cost="S", tie=2, title="backend small"),
            make_task("T-952", impact=4, cost="M", tie=1, title="UI inspector"),
            make_task("T-953", impact=4, cost="L", tie=1, title="research triad evidence", kind="research"),
            make_task("T-954", impact=3, cost="M", tie=1, title="backend next"),
        ])
        config = ex.load_executors(self.fx.config)
        pulse = ex.pulse_all(self.fx.board, config, assignments_path=self.fx.assignments)
        self.assertEqual(pulse["assigned"], 3)
        got = {r["executor"]: r.get("task_id") for r in pulse["executors"]}
        self.assertEqual(got, {"executor-code": "T-951", "executor-ui": "T-952", "executor-research": "T-953"})
        for r in pulse["executors"]:
            self.assertIn("finish", r["message"])
        again = ex.pulse_all(self.fx.board, config, assignments_path=self.fx.assignments)
        self.assertEqual(again["assigned"], 0)
        claims = [a for a in ex.read_assignments(self.fx.assignments) if a["event"] == "claimed"]
        self.assertEqual(len(claims), 3)
        # закрыли T-951 — исполнитель снова idle и получает следующую (T-954)
        good = {"verdict": "FAIL", "evidence": [{"kind": "report", "ref": "lab/reports/T-951.md"}],
                "limitations": "fixture", "reason": "honest fail"}

        def action(board):
            return board.finish("T-951", "executor-code", good)
        TaskBoard.mutate(self.fx.board, action)
        ex._append_assignment(self.fx.assignments, {"event": "closed", "task_id": "T-951", "executor": "executor-code"})
        self.assertTrue(ex.is_idle("executor-code", self.fx.board, self.fx.assignments))
        pulse2 = ex.pulse_all(self.fx.board, config, assignments_path=self.fx.assignments, only="executor-code")
        self.assertEqual(pulse2["executors"][0]["task_id"], "T-954")
        claims = [a for a in ex.read_assignments(self.fx.assignments) if a["event"] == "claimed"]
        self.assertEqual(len(claims), 4)
        self.assertEqual(len({(c["task_id"], c["executor"]) for c in claims}), 4)

    def test_cli_json_next_and_run_one_wait(self):
        write_board(self.fx.board, [make_task("T-961", title="backend cli")])
        cmd = [PY, str(ROOT / "bin" / "subagent_executor.py"), "--board", str(self.fx.board),
               "--executors", str(self.fx.config), "--assignments", str(self.fx.assignments),
               "--next", "--executor", "executor-code", "--json"]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT), timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertTrue(data["assigned"])
        self.assertEqual(data["task_id"], "T-961")
        self.assertIn("prompt", data)
        # wait_for_result: timeout, then finished after finish
        res = ex.wait_for_result(self.fx.board, self.fx.assignments, "T-961", "executor-code", timeout=0.2, poll=0.05)
        self.assertEqual(res["state"], "timeout")
        good = {"verdict": "PARTIAL", "evidence": [{"kind": "report", "ref": "lab/reports/T-961.md"}],
                "limitations": "fixture", "reason": "partial"}
        out = ex.record_result(self.fx.board, "T-961", "executor-code", good, assignments_path=self.fx.assignments)
        self.assertTrue(out["assignment_closed"])
        res = ex.wait_for_result(self.fx.board, self.fx.assignments, "T-961", "executor-code", timeout=0.2, poll=0.05)
        self.assertEqual(res["state"], "finished")

    def test_record_result_cli_fail_closed(self):
        write_board(self.fx.board, [make_task("T-971", title="backend evidence cli")])
        claimed = ex.claim_next(self.fx.board, self.fx.executor("executor-code"), assignments_path=self.fx.assignments)
        self.assertTrue(claimed["assigned"])
        self.assertEqual(TaskBoard.load(self.fx.board).task("T-971").status, "claimed")
        bad = self.fx.dir / "bad.json"
        bad.write_text(json.dumps({"verdict": "PASS", "evidence": [], "limitations": "", "reason": ""}), encoding="utf-8")
        proc = subprocess.run([PY, str(ROOT / "bin" / "subagent_executor.py"), "--board", str(self.fx.board),
                               "--assignments", str(self.fx.assignments), "--record-result", "T-971",
                               "--executor", "executor-code", "--result", str(bad)],
                              capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT), timeout=60)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("evidence required", proc.stderr)
        self.assertEqual(TaskBoard.load(self.fx.board).task("T-971").status, "claimed")


    def test_release_stale_claims_returns_to_open_and_allows_reclaim(self):
        write_board(self.fx.board, [
            make_task("T-961", status="claimed", owner="executor-code", claimed_at="2026-01-01T00:00:00Z", impact=5),
            make_task("T-962", status="open", owner=None, impact=3),
        ])
        # stale claim is blocking; release it at a later 'now'
        res = ex.release_stale(self.fx.board, stale_seconds=3600, assignments_path=self.fx.assignments, now="2026-01-02T00:00:00Z")
        self.assertEqual([x["task_id"] for x in res["released"]], ["T-961"])
        b = TaskBoard.load(self.fx.board)
        self.assertEqual(b.task("T-961").status, "open")
        self.assertIsNone(b.task("T-961").owner)
        cfg = ex.load_executors(self.fx.config)
        out = ex.claim_next(self.fx.board, ex.get_executor(cfg, "executor-code"), assignments_path=self.fx.assignments, config=cfg)
        self.assertTrue(out.get("assigned"))
        self.assertEqual(out["task_id"], "T-961")

    def test_other_executor_can_claim_task_after_owner_stale_claim_released(self):
        # Regression (2026-12-19): claim_next()'s `taken` set subtracted only closed
        # assignments, so a released stale task stayed invisible to all other executors.
        write_board(self.fx.board, [
            make_task("T-981", status="open", owner=None, impact=5, kind="research", title="research survey evidence"),
        ])
        cfg = ex.load_executors(self.fx.config)
        first = ex.claim_next(self.fx.board, ex.get_executor(cfg, "executor-code"),
                              assignments_path=self.fx.assignments, config=cfg)
        self.assertTrue(first["assigned"])
        self.assertEqual(first["task_id"], "T-981")
        # stale claim released by executor-research/lead at a later time; task back to open.
        res = ex.release_stale(self.fx.board, stale_seconds=3600,
                               assignments_path=self.fx.assignments, now="2099-01-02T00:00:00Z")
        self.assertEqual([x["task_id"] for x in res["released"]], ["T-981"])
        self.assertEqual(TaskBoard.load(self.fx.board).task("T-981").status, "open")
        # executor-research (different executor family) must now see and claim the released task.
        second = ex.claim_next(self.fx.board, ex.get_executor(cfg, "executor-research"),
                               assignments_path=self.fx.assignments, config=cfg)
        self.assertTrue(second["assigned"], second)
        self.assertEqual(second["task_id"], "T-981")
        self.assertEqual(second["executor"], "executor-research")

    def test_strict_family_prevents_cross_family_fallback_but_default_keeps_fallback(self):
        write_board(self.fx.board, [
            make_task("T-986", impact=5, title="backend task code", kind="fix"),
            make_task("T-987", impact=5, title="research survey hypothesis", kind="research"),
        ])
        cfg = ex.load_executors(self.fx.config)
        code = ex.get_executor(cfg, "executor-code")
        res_code = ex.claim_next(self.fx.board, code, assignments_path=self.fx.assignments, config=cfg)
        self.assertTrue(res_code["assigned"])
        self.assertEqual(res_code["task_id"], "T-986")
        ui = dict(ex.get_executor(cfg, "executor-ui"))
        ui["strict_family"] = True
        res_strict = ex.claim_next(self.fx.board, ui, assignments_path=self.fx.assignments, config=cfg)
        self.assertFalse(res_strict["assigned"])
        self.assertEqual(res_strict["reason"], "no_eligible_task")
        self.assertEqual(TaskBoard.load(self.fx.board).task("T-987").status, "open")
        ui_default = ex.get_executor(cfg, "executor-ui")
        res_default = ex.claim_next(self.fx.board, ui_default, assignments_path=self.fx.assignments, config=cfg)
        self.assertTrue(res_default["assigned"])
        self.assertEqual(res_default["task_id"], "T-987")
        self.assertTrue(res_default.get("fallback"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
