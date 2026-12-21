#!/usr/bin/env python3
"""Canonical task intake (owner decision 2026-12-20): adding a queue task
creates ALL linked records in one step — nothing is left implicit:

  1. data/taskqueue.json      — queued task (state=queued)
  2. lab/tasks/board.json     — open board draft (T-NNN) for the T-347 contour
  3. data/taskpassports.json  — passport revision 1 (skeleton, or full brief
                                via --passport FILE.json)
  4. data/autopool.json       — optional «Авто» rule (--auto on|off|inherit)

Passport skeleton is deliberately INCOMPLETE (empty summary/role/
deliverable/constraints/evidence_required/board_task_id is filled, but the
brief fields stay empty) → the task stays fail-closed not-eligible until
lead/owner completes the passport. With --passport a full brief can make the
task autopool-ready immediately.

    python bin/task_add.py --goal g-ui --title "..." \
        --ui-impact no --ui-note "..." --agent-impact no --agent-note "..." \
        [--kind build] [--id tq-...] [--auto on] [--passport brief.json] \
        [--data DIR] [--board PATH]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.autopool import (  # noqa: E402
    AUTOPPOOL_FILE, AUTOPPOOL_SCHEMA, GOALMAP_FILE, PASSPORTS_FILE, QUEUE_FILE,
    SLOT_IDS, atomic_write_json, goal_view, load_json, utc_now,
)
from core.task_protocol import Task, TaskBoard, TaskProtocolError  # noqa: E402


def default_data_dir() -> Path:
    home = os.environ.get("HERNESS_UI_HOME")
    if home:
        return Path(home) / "data"
    return Path.home() / "AppData" / "Local" / "herness-ui" / "data"


def _next_queue_id(tasks: list[dict], today: str) -> str:
    prefix = f"tq-{today.replace('-', '')}-"
    nums = []
    for t in tasks:
        tid = str(t.get("id") or "")
        if tid.startswith(prefix):
            tail = tid[len(prefix):]
            if tail.isdigit():
                nums.append(int(tail))
    return f"{prefix}{(max(nums) + 1) if nums else 1:03d}"


def _next_board_id(board: TaskBoard, floor: int = 0) -> str:
    best = floor
    for t in list(board.tasks) + list(board._archive_tasks):
        m = re.fullmatch(r"T-(\d{3,})", t.id)
        if m:
            best = max(best, int(m.group(1)))
    return f"T-{best + 1:03d}"


def _load_or_empty(path: Path, empty: dict) -> dict:
    if path.exists():
        return load_json(path)
    return dict(empty)


def _append_passport(data_dir: Path, task_id: str, rec: dict, known_ids: set[str]) -> dict:
    path = data_dir / PASSPORTS_FILE
    file = _load_or_empty(path, {
        "schema": "herness.taskpassport.r1", "revision": 0, "updated_at": "",
        "updated_by": "agent", "tasks": [],
    })
    if file.get("schema") != "herness.taskpassport.r1":
        raise TaskProtocolError(f"{PASSPORTS_FILE}: неожиданный schema {file.get('schema')!r}")
    if task_id not in known_ids:
        raise TaskProtocolError(f"{task_id}: нет в taskqueue — passport не создаётся")
    thread = next((t for t in file["tasks"] if t.get("task_id") == task_id), None)
    if thread is None:
        thread = {"task_id": task_id, "revisions": []}
        file["tasks"].append(thread)
    next_rev = (max((int(r.get("revision") or 0) for r in thread["revisions"]), default=0)) + 1
    rec = dict(rec)
    rec["task_id"] = task_id
    rec["revision"] = next_rev
    thread["revisions"].append(rec)
    file["revision"] = int(file.get("revision") or 0) + 1
    file["updated_at"] = utc_now()
    file["updated_by"] = "agent"
    atomic_write_json(path, file)
    return rec


def _append_auto_rule(data_dir: Path, task_id: str, value: str, why: str) -> dict:
    path = data_dir / AUTOPPOOL_FILE
    file = _load_or_empty(path, {
        "schema": AUTOPPOOL_SCHEMA, "revision": 0, "updated_at": "",
        "updated_by": "owner",
        "rules": [],
        "slots": [{"id": s, "scope": "global", "goal_id": None, "include_self": True}
                  for s in SLOT_IDS],
    })
    if file.get("schema") != AUTOPPOOL_SCHEMA:
        raise TaskProtocolError(f"{AUTOPPOOL_FILE}: неожиданный schema {file.get('schema')!r}")
    stamp = utc_now()
    rule = {
        "id": f"ap-{stamp.replace('-', '').replace(':', '')}-{task_id[-12:]}",
        "target_kind": "task",
        "target_id": task_id,
        "value": value,
        "author": "agent",
        "at": stamp,
        "why": why or "правило «Авто» при создании задачи",
    }
    file.setdefault("rules", []).append(rule)
    file["revision"] = int(file.get("revision") or 0) + 1
    file["updated_at"] = stamp
    file["updated_by"] = "agent"
    atomic_write_json(path, file)
    return rule


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="T-351: canonical task intake (queue+board+passport)")
    p.add_argument("--data", default=None, help="herness-ui data dir")
    p.add_argument("--board", default=str(ROOT / "lab" / "tasks" / "board.json"))
    p.add_argument("--goal", required=True, help="goal_id задачи в goalmap")
    p.add_argument("--title", required=True)
    p.add_argument("--id", default=None, help="task id (default: tq-YYYYMMDD-NNN)")
    p.add_argument("--project", default="main")
    p.add_argument("--kind", default="build",
                   choices=["research", "experiment", "build", "fix", "review", "decision"])
    p.add_argument("--impact", type=int, default=3)
    p.add_argument("--cost", default="M", choices=["S", "M", "L"])
    p.add_argument("--acceptance", default=None, help="критерий приёмки board-задачи")
    p.add_argument("--ui-impact", required=True, choices=["yes", "no"])
    p.add_argument("--ui-note", required=True)
    p.add_argument("--agent-impact", required=True, choices=["yes", "no"])
    p.add_argument("--agent-note", required=True)
    p.add_argument("--auto", choices=["on", "off", "inherit"], default=None,
                   help="записать правило «Авто» для задачи")
    p.add_argument("--passport", default=None,
                   help="JSON-файл с полями паспорта (summary/why/role/deliverable/...)")
    p.add_argument("--why", default="", help="причина правила auto / комментарий")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)

    data_dir = Path(args.data) if args.data else default_data_dir()
    board_path = Path(args.board)
    stamp = utc_now()

    try:
        # 0) queue read + id (write happens after the board draft succeeds)
        qpath = data_dir / QUEUE_FILE
        queue = _load_or_empty(qpath, {
            "schema": "herness.taskqueue.r1", "revision": 0, "updated_at": "",
            "updated_by": "agent", "tasks": [],
        })
        today = stamp[:10]
        task_id = args.id or _next_queue_id(queue.get("tasks") or [], today)
        if any(t.get("id") == task_id for t in queue.get("tasks") or []):
            raise TaskProtocolError(f"{task_id}: уже есть в taskqueue")

        # 1) board draft first (next free T-id; retry on archive collision) —
        # a failure here leaves no orphan queue task behind.
        board = TaskBoard.load(board_path)
        board.validate()
        board_id = None
        board_task = None
        floor = 0
        for _ in range(50):
            candidate = _next_board_id(board, floor)
            try:
                board_task = Task(
                    id=candidate,
                    title=args.title,
                    kind=args.kind,
                    goal=f"[queue {task_id}] {args.title} — цель {args.goal}",
                    acceptance=args.acceptance or f"{args.title}: результат подтверждён evidence",
                    impact=args.impact,
                    cost=args.cost,
                    ui_impact=args.ui_impact,
                    ui_note=args.ui_note,
                    agent_impact=args.agent_impact,
                    agent_note=args.agent_note,
                )
                board.add_task(board_task)
                board_id = candidate
                break
            except TaskProtocolError as err:
                if "дубль" in str(err) or "архиве" in str(err):
                    floor = int(candidate[2:])  # retry above this id
                    continue
                raise
        if board_id is None or board_task is None:
            raise TaskProtocolError("не удалось подобрать свободный board id")
        board.save(board_path)

        # 2) queue task
        queue.setdefault("tasks", []).append({
            "id": task_id,
            "goal_id": args.goal,
            "title": args.title,
            "state": "queued",
            "worker": None,
            "note": "",
            "updated_at": stamp,
        })
        queue["revision"] = int(queue.get("revision") or 0) + 1
        queue["updated_at"] = stamp
        queue["updated_by"] = "agent"
        atomic_write_json(qpath, queue)

        # 3) passport
        goalmap = load_json(data_dir / GOALMAP_FILE) if (data_dir / GOALMAP_FILE).exists() else {"projects": {}}
        view = goal_view(goalmap, args.project) if args.project in (goalmap.get("projects") or {}) else {}
        goal_revision = int((view.get(args.goal) or {}).get("revision") or 0)
        if args.passport:
            brief = load_json(Path(args.passport))
            if not isinstance(brief, dict):
                raise TaskProtocolError("--passport: ожидался JSON-объект")
        else:
            brief = {}
        rec = {
            "goal_id": args.goal,
            "goal_revision": goal_revision,
            "board_task_id": board_id,
            "role": str(brief.get("role") or ""),
            "title": str(brief.get("title") or args.title),
            "summary": str(brief.get("summary") or ""),
            "why": str(brief.get("why") or ""),
            "context": list(brief.get("context") or []),
            "deliverable": str(brief.get("deliverable") or ""),
            "done_when": list(brief.get("done_when") or []),
            "constraints": list(brief.get("constraints") or []),
            "evidence_required": list(brief.get("evidence_required") or []),
            "inputs": list(brief.get("inputs") or []),
            "out_of_scope": list(brief.get("out_of_scope") or []),
            "open_questions": list(brief.get("open_questions") or []),
            "decision_scope": str(brief.get("decision_scope") or ""),
            "links": list(brief.get("links") or []),
            "updated_by": "agent",
            "updated_at": stamp,
            "why_changed": "создано bin/task_add.py",
        }
        known = {t["id"] for t in queue["tasks"]}
        _append_passport(data_dir, task_id, rec, known)

        # 4) optional auto rule
        rule = None
        if args.auto:
            rule = _append_auto_rule(data_dir, task_id, args.auto, args.why)

        out = {
            "task_id": task_id,
            "board_task_id": board_id,
            "goal_id": args.goal,
            "goal_revision": goal_revision,
            "auto": args.auto,
            "passport_ready_fields": all([
                rec["summary"], rec["role"], rec["deliverable"],
                rec["constraints"], rec["evidence_required"],
                rec["context"], rec["done_when"],
            ]),
        }
        if args.json:
            print(json.dumps({"ok": True, **out, "rule": rule}, ensure_ascii=False, indent=2))
        else:
            print(f"OK {task_id} -> board {board_id} · goal {args.goal} rev{goal_revision}"
                  f" · auto={args.auto or '-'} · паспорт {'полный' if out['passport_ready_fields'] else 'черновик'}")
        return 0
    except (TaskProtocolError, OSError, json.JSONDecodeError) as err:
        print(f"FAIL: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
