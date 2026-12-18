"""T-346 slice 1: optimistic revision + interprocess board lock + locked claim retry."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_protocol import Task, TaskBoard, TaskBoardConflict  # noqa: E402

CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


def task(tid: str, impact: int = 5) -> Task:
    return Task(
        id=tid,
        title="T-346 lifecycle fixture",
        kind="build",
        goal="concurrency/crash test fixture",
        acceptance="fixture",
        impact=impact,
        cost="S",
        tie=0,
        created_at="2026-12-15T20:00:00Z",
        ui_impact="no",
        ui_note="fixture",
    )


def write_board(path: Path, ids: list[str]) -> None:
    TaskBoard(tasks=[task(i) for i in ids]).save(path)


def claim_cmd(board: Path, tid: str, owner: str) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, str(ROOT / "bin" / "task_protocol.py"),
         "claim", str(board), tid, "--owner", owner],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace",
    )


with tempfile.TemporaryDirectory(prefix="t346-") as td:
    base = Path(td)
    board_path = base / "board.json"
    write_board(board_path, ["T-001", "T-002"])
    a = TaskBoard.load(board_path)
    b = TaskBoard.load(board_path)
    check("load sets private digest but never serializes it",
          a._source_sha256 is not None and "_source_sha256" not in a.as_dict())
    a.claim("T-001", "agent-a")
    a.save(board_path)
    b.claim("T-002", "agent-b")
    conflict = False
    try:
        b.save(board_path)
    except TaskBoardConflict:
        conflict = True
    check("stale second writer is refused (no lost update)",
          conflict and TaskBoard.load(board_path).task("T-001").status == "claimed"
          and TaskBoard.load(board_path).task("T-002").status == "open")

    # Concurrent claims of the SAME task: exactly one winner; all other claims
    # observe claimed after retry; board stays valid.
    same = base / "same.json"
    write_board(same, ["T-001"])
    procs = [claim_cmd(same, "T-001", f"racer-{i}") for i in range(6)]
    results = []
    for p in procs:
        out, err = p.communicate(timeout=40)
        results.append((p.returncode, out, err))
    board = TaskBoard.load(same)
    board.validate()
    check("concurrent same-task claims: exactly one rc0, board valid",
          sum(1 for rc, _, _ in results if rc == 0) == 1
          and board.task("T-001").status == "claimed"
          and board.task("T-001").owner in {f"racer-{i}" for i in range(6)} and
          sum(1 for rc, _, _ in results if rc != 0) == 5)

    # Concurrent claims of DIFFERENT tasks: retry on optimistic conflict keeps
    # both updates instead of losing one to a shared stale snapshot.
    diff = base / "diff.json"
    write_board(diff, ["T-001", "T-002", "T-003", "T-004"])
    procs = [claim_cmd(diff, f"T-{i:03d}", f"worker-{i}") for i in range(1, 5)]
    results = []
    for p in procs:
        out, err = p.communicate(timeout=40)
        results.append((p.returncode, out, err))
    board = TaskBoard.load(diff)
    board.validate()
    check("concurrent different-task claims: all succeed and all are claimed",
          all(rc == 0 for rc, _, _ in results)
          and all(board.task(f"T-{i:03d}").status == "claimed" for i in range(1, 5))
          and {board.task(f"T-{i:03d}").owner for i in range(1, 5)} == {f"worker-{i}" for i in range(1, 5)})

    # Simulated crash after temp write but before atomic replace: old bytes
    # survive, temp is removed, OS lock is released, next save works.
    crash = base / "crash.json"
    write_board(crash, ["T-001"])
    original = crash.read_bytes()
    stale = TaskBoard.load(crash)
    stale.claim("T-001", "crashed")
    with mock.patch("core.task_protocol.os.replace", side_effect=OSError("simulated crash")):
        crashed = False
        try:
            stale.save(crash)
        except OSError:
            crashed = True
    check("crash before replace leaves original board bytes intact",
          crashed and crash.read_bytes() == original and TaskBoard.load(crash).task("T-001").status == "open")
    check("crash leaves no temp files and releases lock",
          not list(base.glob("crash.json.*.tmp")))
    fresh = TaskBoard.load(crash)
    fresh.claim("T-001", "recovered")
    fresh.save(crash)
    check("after crash lock is released and a fresh writer succeeds",
          TaskBoard.load(crash).task("T-001").owner == "recovered")

    # Locked retry helper retries only conflicts, not semantic errors.
    calls = {"n": 0}
    retry_path = base / "retry.json"
    write_board(retry_path, ["T-001"])
    real_save = TaskBoard.save

    def conflict_once(self, path):
        calls["n"] += 1
        if calls["n"] == 1:
            raise TaskBoardConflict("synthetic conflict")
        return real_save(self, path)

    with mock.patch.object(TaskBoard, "save", conflict_once):
        got = TaskBoard.mutate(retry_path, lambda board: board.claim("T-001", "retry"))
    check("locked mutate retries optimistic conflict and returns result",
          calls["n"] == 2 and got.status == "claimed"
          and TaskBoard.load(retry_path).task("T-001").status == "claimed")

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-346 lifecycle: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
