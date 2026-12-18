#!/usr/bin/env python3
"""D-139/T-350: CLI for append-only task comments (herness.taskcomments.r1).

    python bin/task_comments.py list FILE [--task TASK] [--json]
    python bin/task_comments.py add FILE TASK --author owner|agent --text "..."
        [--source typed|voice] [--at UTC] [--id ID] [--board board.json] [--taskqueue queue.json]
    python bin/task_comments.py validate FILE

Comments are append-only; unknown task ids are rejected when --board/--taskqueue
give the known task set. No network/STT; source=voice means the text came from
the system/browser dictation field.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_comments import TaskCommentsError, TaskCommentsStore  # noqa: E402
from core.task_protocol import TaskBoard, TaskProtocolError  # noqa: E402


def _known_ids(args: argparse.Namespace) -> set[str] | None:
    if not args.board and not args.taskqueue:
        return None
    known: set[str] = set()
    if args.board:
        board = TaskBoard.load(args.board)
        board.validate()
        known.update(task.id for task in board.tasks)
    if args.taskqueue:
        data = json.loads(Path(args.taskqueue).read_text(encoding="utf-8"))
        tasks = data.get("tasks") if isinstance(data, dict) else None
        if not isinstance(tasks, list):
            raise TaskCommentsError("taskqueue: ожидался список tasks")
        for item in tasks:
            if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"].strip():
                known.add(item["id"])
    return known


def cmd_validate(args: argparse.Namespace) -> int:
    try:
        store = TaskCommentsStore.load(args.file, missing_ok=False)
    except (TaskCommentsError, OSError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    count = sum(len(t.comments) for t in store.tasks)
    print(f"OK: taskcomments {store.schema}; задач {len(store.tasks)}; комментариев {count}; revision {store.revision}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    try:
        store = TaskCommentsStore.load(args.file)
        if args.task and args.task not in {t.task_id for t in store.tasks}:
            raise TaskCommentsError(f"{args.task}: комментариев нет")
    except (TaskCommentsError, OSError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    rows = [t for t in store.tasks if not args.task or t.task_id == args.task]
    if args.json:
        print(json.dumps({"schema": store.schema, "revision": store.revision,
                          "tasks": [t.as_dict() for t in rows]}, ensure_ascii=False, indent=2))
        return 0
    if not rows:
        print("комментариев нет")
        return 0
    for thread in rows:
        print(f"{thread.task_id}:")
        for c in thread.comments:
            print(f"  {c.at} {c.author} ({c.source}) {c.id}: {c.text}")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    try:
        text = args.text
        if args.text_file:
            if text is not None:
                raise TaskCommentsError("укажите либо --text, либо --text-file")
            text = Path(args.text_file).read_text(encoding="utf-8")
        if text is None:
            raise TaskCommentsError("нужен --text или --text-file")
        known = _known_ids(args)
        store = TaskCommentsStore.load(args.file)
        comment = store.append(
            args.task, args.author, text, source=args.source, at=args.at,
            comment_id=args.id, known_task_ids=known,
        )
        store.save(args.file)
    except (TaskCommentsError, TaskProtocolError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"comment": comment.as_dict(), "task_id": args.task,
                          "revision": store.revision}, ensure_ascii=False, indent=2))
    else:
        print(f"added {args.task} {comment.id} by {comment.author} ({comment.source}) at {comment.at}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-350 task comments CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    v = sub.add_parser("validate"); v.add_argument("file", help="taskcomments.json"); v.set_defaults(fn=cmd_validate)
    l = sub.add_parser("list"); l.add_argument("file"); l.add_argument("--task"); l.add_argument("--json", action="store_true"); l.set_defaults(fn=cmd_list)
    a = sub.add_parser("add"); a.add_argument("file"); a.add_argument("task")
    a.add_argument("--author", required=True, choices=("owner", "agent"))
    a.add_argument("--text"); a.add_argument("--text-file")
    a.add_argument("--source", default="typed", choices=("typed", "voice"))
    a.add_argument("--at"); a.add_argument("--id")
    a.add_argument("--board"); a.add_argument("--taskqueue")
    a.add_argument("--json", action="store_true"); a.set_defaults(fn=cmd_add)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
