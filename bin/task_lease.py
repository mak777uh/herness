#!/usr/bin/env python3
"""T-353 / T-346 slice 3: lease probe, heartbeat and explicit lead/owner reap CLI.

    python bin/task_lease.py probe --board lab/tasks/board.json [--now ...] [--json]
    python bin/task_lease.py heartbeat --board ... TASK --owner NAME --generation N --ttl 300
    python bin/task_lease.py reap --board ... TASK --actor lead|owner --generation N [--reason ...]
    python bin/task_lease.py requeue ...   # explicit alias for reap

probe is read-only.  reap/requeue are explicit mutations with generation guard
and append-only audit; nothing auto-reaps, sends messages, or opens agents.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_lease import (  # noqa: E402
    TaskLeaseError, audit_path_for, expiry_probe, heartbeat_and_save, load_audit, reap_expired,
)
from core.task_protocol import TaskBoard, TaskProtocolError  # noqa: E402


def cmd_probe(args: argparse.Namespace) -> int:
    try:
        board = TaskBoard.load(args.board)
        result = expiry_probe(board, now=args.now)
    except (TaskLeaseError, TaskProtocolError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"lease probe at {result['now']}: ok={result['ok']}; active={result['active_claims']}; "
              f"leased={result['leased_active']}; expired={len(result['expired'])}; "
              f"unleased_active={len(result['unleased_active'])}")
        for row in result["expired"]:
            print(f"  EXPIRED {row['task_id']} owner={row['owner']} generation={row['lease_generation']} "
                  f"until={row['lease_until']} overdue={row['overdue_seconds']}s")
    return 0 if result["ok"] else 1


def cmd_heartbeat(args: argparse.Namespace) -> int:
    try:
        task = heartbeat_and_save(args.board, args.task, args.owner, args.generation, args.ttl, now=args.now)
    except (TaskLeaseError, TaskProtocolError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(task.as_dict(), ensure_ascii=False, indent=2))
    else:
        print(f"heartbeat {task.id}: generation {task.lease_generation}; "
              f"lease_until {task.lease_until}; heartbeat_at {task.heartbeat_at}")
    return 0


def cmd_reap(args: argparse.Namespace) -> int:
    try:
        record = reap_expired(
            args.board, args.task, args.actor, args.generation,
            now=args.now, reason=args.reason, audit_path=args.audit,
        )
    except (TaskLeaseError, TaskProtocolError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(record, ensure_ascii=False, indent=2))
    else:
        print(f"reaped/requeued {record['task_id']} -> open; actor {record['actor']}; "
              f"generation {record['generation']}; audit {record['audit_id']}")
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    try:
        rows = load_audit(args.audit or audit_path_for(args.board))
    except (TaskLeaseError, OSError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    elif not rows:
        print("lease audit: пусто")
    else:
        for row in rows:
            print(f"{row['at']} {row['task_id']} gen={row['generation']} actor={row['actor']} "
                  f"previous={row['previous_status']}/{row['previous_owner']} -> open; {row['audit_id']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-353 lease probe/heartbeat/reap")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("probe"); p.add_argument("--board", default="lab/tasks/board.json")
    p.add_argument("--now"); p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_probe)

    p = sub.add_parser("heartbeat"); p.add_argument("--board", default="lab/tasks/board.json")
    p.add_argument("task"); p.add_argument("--owner", required=True)
    p.add_argument("--generation", type=int, required=True); p.add_argument("--ttl", type=int, required=True)
    p.add_argument("--now"); p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_heartbeat)

    for name in ("reap", "requeue"):
        p = sub.add_parser(name); p.add_argument("--board", default="lab/tasks/board.json")
        p.add_argument("task"); p.add_argument("--actor", required=True, choices=("lead", "owner"))
        p.add_argument("--generation", type=int, required=True); p.add_argument("--now")
        p.add_argument("--reason", default="lease expired"); p.add_argument("--audit")
        p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_reap)

    p = sub.add_parser("audit"); p.add_argument("--board", default="lab/tasks/board.json")
    p.add_argument("--audit"); p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_audit)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
