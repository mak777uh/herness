#!/usr/bin/env python3
"""T-355 / D-142: unified append-only goal/task history CLI.

    python bin/task_history.py list FILE [--object-id ID] [--json]
    python bin/task_history.py add FILE --object-id ID --kind comment|action|revision|link|evidence \
        --author owner|agent|worker|lead --text "..." [--ref ...] [--source typed|voice] [--at ...]
    python bin/task_history.py unread FILE --object-id ID --reader owner [--json]
    python bin/task_history.py mark-read FILE ENTRY_ID... --reader owner
    python bin/task_history.py migrate --legacy taskcomments.json --history taskhistory.json [--apply]
    python bin/task_history.py validate FILE
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_history import (  # noqa: E402
    KINDS, TaskHistoryError, TaskHistoryStore, migrate_legacy_file,
)
from core.task_protocol import TaskBoard, TaskProtocolError  # noqa: E402
from core.inbox_history import InboxHistoryError, bridge_inbox_decisions  # noqa: E402


def _known(args: argparse.Namespace) -> set[str] | None:
    if not (getattr(args, "board", None) or getattr(args, "taskqueue", None) or getattr(args, "goalmap", None)):
        return None
    known: set[str] = set()
    if args.board:
        board = TaskBoard.load(args.board); board.validate()
        known.update(t.id for t in board.tasks)
    if args.taskqueue:
        data = json.loads(Path(args.taskqueue).read_text(encoding="utf-8"))
        for t in data.get("tasks") or []:
            if isinstance(t, dict) and isinstance(t.get("id"), str):
                known.add(t["id"])
    if args.goalmap:
        data = json.loads(Path(args.goalmap).read_text(encoding="utf-8"))
        projects = data.get("projects") if isinstance(data, dict) else None
        if isinstance(projects, dict):
            for project in projects.values():
                if not isinstance(project, dict):
                    continue
                for rev in project.get("revisions") or []:
                    if isinstance(rev, dict) and isinstance(rev.get("goal_id"), str):
                        known.add(rev["goal_id"])
    return known


def cmd_validate(args: argparse.Namespace) -> int:
    try:
        store = TaskHistoryStore.load(args.file, missing_ok=False)
    except (TaskHistoryError, OSError) as error:
        print(f"FAIL: {error}", file=sys.stderr); return 1
    print(f"OK: {store.schema}; entries {len(store.entries)}; receipts {len(store.receipts)}; revision {store.revision}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    try:
        store = TaskHistoryStore.load(args.file)
    except (TaskHistoryError, OSError) as error:
        print(f"FAIL: {error}", file=sys.stderr); return 1
    rows = ([e for e in store.entries_for(args.object_id)] if args.object_id
            else sorted(store.entries, key=lambda e: (e.at, e.id)))
    if args.json:
        print(json.dumps({"schema": store.schema, "revision": store.revision,
                          "entries": [e.as_dict() for e in rows]}, ensure_ascii=False, indent=2))
        return 0
    if not rows:
        print("история пуста"); return 0
    for e in rows:
        ref = f" [{e.ref}]" if e.ref else ""
        print(f"{e.at} {e.object_id} {e.kind} {e.author} {e.id}: {e.text}{ref}")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    try:
        text = args.text
        if args.text_file:
            if text is not None:
                raise TaskHistoryError("укажите либо --text, либо --text-file")
            text = Path(args.text_file).read_text(encoding="utf-8")
        if text is None:
            raise TaskHistoryError("нужен --text или --text-file")
        store = TaskHistoryStore.load(args.file)
        entry = store.append_entry(
            args.object_id, args.kind, args.author, text,
            at=args.at, ref=args.ref or "", source=args.source,
            entry_id=args.id, known_object_ids=_known(args),
        )
        store.save(args.file)
    except (TaskHistoryError, TaskProtocolError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr); return 1
    if args.json:
        print(json.dumps({"entry": entry.as_dict(), "revision": store.revision}, ensure_ascii=False, indent=2))
    else:
        print(f"added {entry.object_id} {entry.kind} {entry.id}")
    return 0


def cmd_unread(args: argparse.Namespace) -> int:
    try:
        store = TaskHistoryStore.load(args.file)
        rows = store.unread_comments(args.object_id, args.reader)
    except (TaskHistoryError, OSError) as error:
        print(f"FAIL: {error}", file=sys.stderr); return 1
    if args.json:
        print(json.dumps([e.as_dict() for e in rows], ensure_ascii=False, indent=2))
    elif not rows:
        print("непрочитанных комментариев нет")
    else:
        for e in rows:
            print(f"{e.id} {e.at} {e.author}: {e.text}")
    return 0


def cmd_mark_read(args: argparse.Namespace) -> int:
    try:
        store = TaskHistoryStore.load(args.file)
        receipts = store.mark_read(args.reader, args.entry_ids, at=args.at)
        if receipts:
            store.save(args.file)
    except (TaskHistoryError, OSError) as error:
        print(f"FAIL: {error}", file=sys.stderr); return 1
    if args.json:
        print(json.dumps([r.as_dict() for r in receipts], ensure_ascii=False, indent=2))
    else:
        print(f"receipts added: {len(receipts)} for {args.reader}")
    return 0


def cmd_migrate(args: argparse.Namespace) -> int:
    try:
        result = migrate_legacy_file(args.legacy, args.history, apply=args.apply)
    except (TaskHistoryError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr); return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"migrate: would add {result['added_count']}; applied={result['applied']}; revision {result['revision']}")
    return 0


def cmd_bridge_inbox(args: argparse.Namespace) -> int:
    try:
        result = bridge_inbox_decisions(args.gtd, args.history, apply=args.apply)
    except (InboxHistoryError, TaskHistoryError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr); return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"bridge-inbox: would add {result['added_count']}; applied={result['applied']}; "
              f"skipped={result['skipped_count']}; revision {result['revision']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-355 goal/task history")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("validate"); p.add_argument("file"); p.set_defaults(fn=cmd_validate)
    p = sub.add_parser("list"); p.add_argument("file"); p.add_argument("--object-id"); p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_list)

    p = sub.add_parser("add"); p.add_argument("file"); p.add_argument("--object-id", required=True)
    p.add_argument("--kind", required=True, choices=KINDS); p.add_argument("--author", required=True, choices=("owner", "agent", "worker", "lead"))
    p.add_argument("--text"); p.add_argument("--text-file"); p.add_argument("--at"); p.add_argument("--ref")
    p.add_argument("--source", choices=("typed", "voice")); p.add_argument("--id")
    p.add_argument("--board"); p.add_argument("--taskqueue"); p.add_argument("--goalmap")
    p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_add)

    p = sub.add_parser("unread"); p.add_argument("file"); p.add_argument("--object-id", required=True)
    p.add_argument("--reader", default="owner"); p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_unread)

    p = sub.add_parser("mark-read"); p.add_argument("file"); p.add_argument("entry_ids", nargs="+")
    p.add_argument("--reader", default="owner"); p.add_argument("--at"); p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_mark_read)

    p = sub.add_parser("migrate"); p.add_argument("--legacy", required=True); p.add_argument("--history", required=True)
    p.add_argument("--apply", action="store_true"); p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_migrate)

    p = sub.add_parser("bridge-inbox")
    p.add_argument("--gtd", required=True); p.add_argument("--history", required=True)
    p.add_argument("--apply", action="store_true"); p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_bridge_inbox)

    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
