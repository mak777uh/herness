#!/usr/bin/env python3
"""T-379: lossless board archive + lookup.

    python bin/board_archive.py archive lab/tasks/board.json
    python bin/board_archive.py lookup lab/tasks/board.json T-000
    python bin/board_archive.py verify lab/tasks/board.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_protocol import TaskBoard, TaskProtocolError, archive_board, load_task_archive  # noqa: E402


def cmd_archive(args: argparse.Namespace) -> int:
    try:
        result = archive_board(args.board, archive_dir=args.archive_dir)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_lookup(args: argparse.Namespace) -> int:
    try:
        board = TaskBoard.load(args.board)
        task = board.task(args.task_id)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(json.dumps(task.as_dict(), ensure_ascii=False, indent=2))
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    try:
        board = TaskBoard.load(args.board)
        board.validate()
        tasks = load_task_archive(args.board)
        ids = [task.id for task in tasks]
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"archive_tasks": len(tasks), "ids": ids,
                      "board_sha256": board._source_sha256}, ensure_ascii=False))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("archive")
    p.add_argument("board")
    p.add_argument("--archive-dir")
    p.set_defaults(func=cmd_archive)
    p = sub.add_parser("lookup")
    p.add_argument("board")
    p.add_argument("task_id")
    p.set_defaults(func=cmd_lookup)
    p = sub.add_parser("verify")
    p.add_argument("board")
    p.set_defaults(func=cmd_verify)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
