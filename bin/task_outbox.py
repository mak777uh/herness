#!/usr/bin/env python3
"""T-352: read-only dispatch-outbox recovery probe + idempotent deliver/ack CLI.

    python bin/task_outbox.py probe --board lab/tasks/board.json [--json]
    python bin/task_outbox.py pending --board lab/tasks/board.json
    python bin/task_outbox.py deliver --board ... EVENT_ID [--json]
    python bin/task_outbox.py ack --board ... EVENT_ID --by lead [--note ...]
    python bin/task_outbox.py repair --board ...          # read-only dry run
    python bin/task_outbox.py repair --board ... --apply  # append deterministic missing events only

No message is sent and no board field is edited by this CLI.  send_message/agents
remain outside; ack only appends an idempotent ack record to the outbox.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_outbox import (  # noqa: E402
    OutboxError, OutboxStore, default_outbox_path, recovery_probe, repair_missing_events,
)
from core.task_protocol import TaskProtocolError  # noqa: E402


def _outbox_path(board: str, outbox: str | None) -> Path:
    return Path(outbox) if outbox else default_outbox_path(board)


def cmd_probe(args: argparse.Namespace) -> int:
    try:
        result = recovery_probe(args.board, args.outbox)
    except (OutboxError, TaskProtocolError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            f"probe: ok={result['ok']}; active={result['active_claims']}; events={result['events']}; "
            f"acks={result['acks']}; missing={len(result['missing_events'])}; "
            f"pending_delivery={len(result['pending_delivery'])}; "
            f"orphaned={len(result['orphaned_events'])}; mismatched={len(result['mismatched_events'])}"
        )
        for event in result["missing_events"]:
            print(f"  MISSING {event['event_id']} {event['task_id']} -> {event['owner']}")
        for event in result["pending_delivery"]:
            print(f"  PENDING {event['event_id']} {event['task_id']} -> {event['owner']}")
        for event in result["orphaned_events"]:
            print(f"  ORPHAN {event['event_id']} {event['task_id']}")
    return 0 if result["ok"] else 1


def cmd_pending(args: argparse.Namespace) -> int:
    try:
        store = OutboxStore.load(_outbox_path(args.board, args.outbox))
        rows = store.pending()
    except (OutboxError, OSError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    elif not rows:
        print("pending: нет")
    else:
        for event in rows:
            print(f"{event['event_id']} {event['task_id']} -> {event['owner']} (claimed_at {event['claimed_at']})")
    return 0


def cmd_deliver(args: argparse.Namespace) -> int:
    try:
        store = OutboxStore.load(_outbox_path(args.board, args.outbox), missing_ok=False)
        event = store.deliver(args.event_id)
        payload = {"event": event, "acked": store.ack_for(args.event_id) is not None}
    except (OutboxError, OSError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"Доставить {event['event_id']} -> {event['owner']} ({event['task_id']}); "
              f"acked={payload['acked']}\n{event['message']}")
    return 0


def cmd_ack(args: argparse.Namespace) -> int:
    try:
        store = OutboxStore.load(_outbox_path(args.board, args.outbox), missing_ok=False)
        ack = store.append_ack(args.event_id, args.by, args.note, args.at)
    except (OutboxError, OSError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(ack, ensure_ascii=False, indent=2))
    else:
        print(f"acked {ack['event_id']} by {ack['by']} at {ack['acked_at']}")
    return 0


def cmd_repair(args: argparse.Namespace) -> int:
    try:
        if not args.apply:
            result = recovery_probe(args.board, args.outbox)
            if args.json:
                print(json.dumps({"dry_run": True, **result}, ensure_ascii=False, indent=2))
            else:
                print(f"repair dry-run: missing={len(result['missing_events'])}; "
                      f"pending={len(result['pending_delivery'])}; orphaned={len(result['orphaned_events'])}")
            return 0 if not result["missing_events"] else 1
        appended = repair_missing_events(args.board, args.outbox)
        result = recovery_probe(args.board, args.outbox)
        payload = {"applied": True, "appended": appended, "probe": result}
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"repair applied: appended {len(appended)} event(s); "
                  f"missing={len(result['missing_events'])}; pending={len(result['pending_delivery'])}; "
                  f"orphaned={len(result['orphaned_events'])}")
            for event in appended:
                print(f"  APPENDED {event['event_id']} {event['task_id']} -> {event['owner']}")
        return 0 if not result["missing_events"] and not result["mismatched_events"] and not result["orphaned_events"] else 1
    except (OutboxError, TaskProtocolError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-352 dispatch outbox probe/deliver/ack")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p):
        p.add_argument("--board", default="lab/tasks/board.json")
        p.add_argument("--outbox", help="default: <board>.outbox.jsonl")
        p.add_argument("--json", action="store_true")

    p = sub.add_parser("probe"); common(p); p.set_defaults(fn=cmd_probe)
    p = sub.add_parser("pending"); common(p); p.set_defaults(fn=cmd_pending)
    p = sub.add_parser("deliver"); common(p); p.add_argument("event_id"); p.set_defaults(fn=cmd_deliver)
    p = sub.add_parser("ack"); common(p); p.add_argument("event_id"); p.add_argument("--by", default="lead")
    p.add_argument("--note", default=""); p.add_argument("--at"); p.set_defaults(fn=cmd_ack)
    p = sub.add_parser("repair"); common(p); p.add_argument("--apply", action="store_true"); p.set_defaults(fn=cmd_repair)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
