#!/usr/bin/env python3
"""T-360: structured task/goal ↔ knowledge references CLI.

    python bin/knowledge_refs.py list --refs knowledgerefs.json --knowledge knowledge.json \
        --object-id T-360 [--text "..."] [--board tasks.json] [--goalmap goalmap.json] [--json]
    python bin/knowledge_refs.py add --refs ... --knowledge ... --note-id k-harness \
        --object-id T-360 --object-type task --author agent --reason "..." [--board ...] [--json]
    python bin/knowledge_refs.py backlinks --refs ... --knowledge ... --note-id k-harness [--json]
    python bin/knowledge_refs.py validate --refs ... --knowledge ...
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.knowledge_refs import (  # noqa: E402
    AUTHORS, KnowledgeCatalog, KnowledgeRefsError, KnowledgeRefsStore,
    backlinks as compute_backlinks, relevant_refs,
)


def _all_strings(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        out = []
        for k, v in value.items():
            if k in ("comments", "raw", "text"):  # avoid huge unrelated blobs in matching
                continue
            out.extend(_all_strings(v))
        return out
    if isinstance(value, list):
        out = []
        for item in value:
            out.extend(_all_strings(item))
        return out
    return []


def _object_text(args, object_id):
    parts = [object_id]
    if args.text:
        parts.append(args.text)
    if args.text_file:
        parts.append(Path(args.text_file).read_text(encoding="utf-8"))
    if args.board:
        data = json.loads(Path(args.board).read_text(encoding="utf-8"))
        for task in data.get("tasks", []):
            if isinstance(task, dict) and task.get("id") == object_id:
                parts.extend(_all_strings(task))
    if args.goalmap:
        data = json.loads(Path(args.goalmap).read_text(encoding="utf-8"))
        for project in (data.get("projects") or {}).values():
            for rev in project.get("revisions", []) if isinstance(project, dict) else []:
                if isinstance(rev, dict) and rev.get("goal_id") == object_id:
                    parts.extend(_all_strings(rev))
    return " ".join(parts)


def _known_objects(args):
    if not (args.board or args.goalmap):
        return None
    known = set()
    if args.board:
        data = json.loads(Path(args.board).read_text(encoding="utf-8"))
        known.update(t["id"] for t in data.get("tasks", []) if isinstance(t, dict) and isinstance(t.get("id"), str))
    if args.goalmap:
        data = json.loads(Path(args.goalmap).read_text(encoding="utf-8"))
        for project in (data.get("projects") or {}).values():
            if isinstance(project, dict):
                for rev in project.get("revisions", []):
                    if isinstance(rev, dict) and isinstance(rev.get("goal_id"), str):
                        known.add(rev["goal_id"])
    return known


def cmd_validate(args):
    try:
        catalog = KnowledgeCatalog.load(args.knowledge, missing_ok=False)
        store = KnowledgeRefsStore.load(args.refs, missing_ok=False)
        for link in store.links:
            if catalog.by_id(link.note_id) is None:
                raise KnowledgeRefsError(f"{link.id}: ссылка на отсутствующую заметку {link.note_id}")
    except (KnowledgeRefsError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr); return 1
    print(f"OK: notes {len(catalog.notes)}; links {len(store.links)}; revision {store.revision}")
    return 0


def cmd_list(args):
    try:
        catalog = KnowledgeCatalog.load(args.knowledge)
        store = KnowledgeRefsStore.load(args.refs)
        refs = relevant_refs(catalog, store, args.object_id, _object_text(args, args.object_id),
                             object_type=args.object_type)
    except (KnowledgeRefsError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr); return 1
    if args.json:
        print(json.dumps([r.as_dict() for r in refs], ensure_ascii=False, indent=2))
    elif not refs:
        print("справочников по теме нет")
    else:
        for r in refs:
            print(f"{r.note_id} [{r.source}] {r.title} — {r.reason} ({r.link or '—'})")
    return 0


def cmd_add(args):
    try:
        catalog = KnowledgeCatalog.load(args.knowledge)
        store = KnowledgeRefsStore.load(args.refs)
        link = store.append_link(args.note_id, args.object_id, args.object_type, author=args.author,
                                 reason=args.reason or "", at=args.at, entry_id=args.id,
                                 catalog=catalog, known_object_ids=_known_objects(args))
        store.save(args.refs)
    except (KnowledgeRefsError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr); return 1
    if args.json:
        print(json.dumps({"link": link.as_dict(), "revision": store.revision}, ensure_ascii=False, indent=2))
    else:
        print(f"linked {link.note_id} ↔ {link.object_id} ({link.object_type})")
    return 0


def cmd_backlinks(args):
    try:
        catalog = KnowledgeCatalog.load(args.knowledge)
        store = KnowledgeRefsStore.load(args.refs)
        texts = {}
        for obj in args.object_id or []:
            texts[obj] = _object_text(args, obj)
        rows = compute_backlinks(catalog, store, args.note_id, texts or None)
    except (KnowledgeRefsError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr); return 1
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    elif not rows:
        print("обратных ссылок нет")
    else:
        for row in rows:
            print(f"{row['object_id']} [{row['object_type']}] — {row['reason']}")
    return 0


def cmd_confirm_or_reject(args):
    try:
        catalog = KnowledgeCatalog.load(args.knowledge)
        store = KnowledgeRefsStore.load(args.refs)
        if args.command == "confirm":
            row = store.confirm_suggestion(args.note_id, args.object_id, args.object_type,
                                           author=args.author, reason=args.reason, at=args.at,
                                           catalog=catalog)
            payload = {"link": row.as_dict()}
        else:
            row = store.reject_suggestion(args.note_id, args.object_id, args.object_type,
                                          author=args.author, reason=args.reason, at=args.at,
                                          catalog=catalog)
            payload = {"suggestion_state": row.as_dict()}
        store.save(args.refs)
    except (KnowledgeRefsError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr); return 1
    if args.json:
        print(json.dumps({**payload, "revision": store.revision}, ensure_ascii=False, indent=2))
    else:
        print(f"{args.command}ed {args.note_id} ↔ {args.object_id}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="T-360 task/goal ↔ knowledge references")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, fn in (("validate", cmd_validate), ("list", cmd_list), ("add", cmd_add), ("backlinks", cmd_backlinks)):
        p = sub.add_parser(name)
        p.add_argument("--refs", required=True); p.add_argument("--knowledge", required=True)
        p.add_argument("--board"); p.add_argument("--goalmap"); p.add_argument("--json", action="store_true")
        if name != "validate":
            p.add_argument("--object-id", required=(name != "backlinks"), action="append" if name == "backlinks" else "store")
            p.add_argument("--object-type", choices=("task", "goal"), default="task")
            p.add_argument("--text"); p.add_argument("--text-file")
        if name == "add":
            p.add_argument("--note-id", required=True); p.add_argument("--author", required=True, choices=AUTHORS)
            p.add_argument("--reason", default=""); p.add_argument("--at"); p.add_argument("--id")
        if name == "backlinks":
            p.add_argument("--note-id", required=True)
        p.set_defaults(fn=fn)
    for name in ("confirm", "reject"):
        p = sub.add_parser(name)
        p.add_argument("--refs", required=True); p.add_argument("--knowledge", required=True)
        p.add_argument("--note-id", required=True); p.add_argument("--object-id", required=True)
        p.add_argument("--object-type", choices=("task", "goal"), default="task")
        p.add_argument("--author", choices=AUTHORS, default="owner"); p.add_argument("--reason", default="")
        p.add_argument("--at"); p.add_argument("--json", action="store_true")
        p.set_defaults(fn=cmd_confirm_or_reject)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
