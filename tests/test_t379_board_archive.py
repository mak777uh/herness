#!/usr/bin/env python3
"""T-379: lossless board archive, id lookup and blocker preservation."""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_protocol import Evidence, Task, TaskBoard, archive_board, load_task_archive  # noqa: E402


def done(task_id: str) -> Task:
    return Task(
        id=task_id, title="archived", kind="build", goal="fixture",
        acceptance="fixture", status="done", owner="lead",
        claimed_at="2026-12-15T20:01:00Z", finished_at="2026-12-15T20:02:00Z",
        verdict="PASS", limitations="synthetic fixture",
        evidence=(Evidence(kind="command", ref="python -c pass", rc=0),),
    )


def open_task(task_id: str, blocked_by=()) -> Task:
    return Task(id=task_id, title="open", kind="build", goal="fixture",
                acceptance="fixture", blocked_by=list(blocked_by))


def test_archive_lossless_lookup_and_bloat() -> None:
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "board.json"
        # Enough evidence data to make the point that after archive board is small.
        b = TaskBoard(tasks=[
            done("T-900"), done("T-901"), done("T-902"),
            open_task("T-903", blocked_by=("T-901",)),
        ])
        b.save(path)
        before = json.loads(path.read_text(encoding="utf-8"))
        raw = {x["id"]: x for x in before["tasks"]}
        assert path.stat().st_size > 100, path.stat().st_size
        result = archive_board(path)
        assert result["archived"] == 2, result
        assert result["remaining"] == 2, result
        assert path.stat().st_size < result["before_bytes"], (path.stat().st_size, result)
        reloaded = TaskBoard.load(path)
        reloaded.validate()
        # archived task resolves through board.task; referenced done blocker stays on board.
        assert reloaded.task("T-900").status == "done"
        assert reloaded.task("T-901").status == "done"
        assert reloaded.task("T-901").id in {t.id for t in reloaded.tasks}
        assert list(reloaded.task("T-903").blocked_by) == ["T-901"]
        assert reloaded.next_task().id == "T-903"
        archived = load_task_archive(path)
        assert {t.id for t in archived} == {"T-900", "T-902"}
        # Entry content is lossless: exact original raw dicts and verified per-entry sha.
        shard = next((Path(td) / "archive").glob("board-*.json"))
        data = json.loads(shard.read_text(encoding="utf-8"))
        for wrapped in data["tasks"]:
            assert wrapped["task"] == raw[wrapped["id"]]
            canonical = json.dumps(wrapped["task"], ensure_ascii=False,
                                   sort_keys=True, separators=(",", ":")).encode("utf-8")
            assert wrapped["sha256"] == hashlib.sha256(canonical).hexdigest()
        # Idempotent on a second run.
        again = archive_board(path)
        assert again["archived"] == 0, again
        assert TaskBoard.load(path).task("T-902").status == "done"


def main() -> int:
    test_archive_lossless_lookup_and_bloat()
    print("ok test_t379_board_archive")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
