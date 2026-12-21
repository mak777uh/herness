#!/usr/bin/env python3
"""D-140 / T-351 S3: autopool controller (deterministic, no LLM/agents).

    python bin/autopool.py scan [--data DIR] [--project main] [--json]
    python bin/autopool.py claim --slot slot-1 [--task tq-...] [--lease-ttl 3600]
    python bin/autopool.py pulse [--lease-ttl 3600]        # fill free slots once
    python bin/autopool.py finish --task tq-... --state done|blocked [--note ...]
    python bin/autopool.py status [--data DIR]

Data dir defaults to %HERNESS_UI_HOME%\\data (or --data). Claims are atomic
fresh-read/write of data/autopool-run.json + data/taskqueue.json; execution
itself stays on the existing executor/lead machinery — this tool never
launches agents (D-63/QF-hold). `finish` only mirrors an already-accepted
board outcome into the queue projection; it never accepts work itself.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import autopool  # noqa: E402


def default_data_dir() -> Path:
    home = os.environ.get("HERNESS_UI_HOME")
    if home:
        return Path(home) / "data"
    return Path.home() / "AppData" / "Local" / "herness-ui" / "data"


def _emit(payload: dict, as_json: bool) -> int:
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(payload.get("summary") or json.dumps(payload, ensure_ascii=False))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-351 S3: autopool scan/claim/finish")
    parser.add_argument("--data", default=None, help="data dir (default: HERNESS_UI_HOME/data)")
    parser.add_argument("--project", default="main")
    parser.add_argument("--json", action="store_true")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("scan")
    sub.add_parser("status")

    p_claim = sub.add_parser("claim")
    p_claim.add_argument("--slot", required=True, choices=list(autopool.SLOT_IDS))
    p_claim.add_argument("--task", default=None)
    p_claim.add_argument("--lease-ttl", type=int, default=autopool.DEFAULT_LEASE_TTL)
    p_claim.add_argument("--no-outbox", action="store_true",
                         help="не писать событие в executor-autodispatch.jsonl (dry-run)")

    p_pulse = sub.add_parser("pulse")
    p_pulse.add_argument("--lease-ttl", type=int, default=autopool.DEFAULT_LEASE_TTL)
    p_pulse.add_argument("--no-outbox", action="store_true",
                         help="не писать события в executor-autodispatch.jsonl (dry-run)")

    p_fin = sub.add_parser("finish")
    p_fin.add_argument("--task", required=True)
    p_fin.add_argument("--state", required=True, choices=["done", "blocked"])
    p_fin.add_argument("--note", default="")

    p_rec = sub.add_parser("reconcile",
                           help="закрыть активные run'ы по терминальному статусу board-задачи")
    p_rec.add_argument("--board", default=str(ROOT / "lab" / "tasks" / "board.json"))

    args = parser.parse_args(argv)
    data_dir = Path(args.data) if args.data else default_data_dir()

    try:
        if args.cmd == "scan":
            report = autopool.scan(data_dir, args.project)
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                for slot_id, slot in report.items():
                    scope = slot["scope"]
                    gid = f" ветка {slot['goal_id']}" if slot.get("goal_id") else ""
                    strict = " (строгие подцели)" if slot.get("include_self") is False else ""
                    print(f"{slot_id}: scope={scope}{gid}{strict} · eligible={len(slot['eligible'])}")
                    for tid in slot["eligible"]:
                        print(f"  + {tid}")
            return 0
        if args.cmd == "status":
            return _emit({"summary": "autopool status", **autopool.status(data_dir)}, args.json)
        if args.cmd == "claim":
            res = autopool.claim(data_dir, args.slot, args.project,
                                 task_id=args.task, lease_ttl=args.lease_ttl)
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            elif res.get("claimed"):
                run = res["run"]
                if not args.no_outbox:
                    autopool.emit_claim_events(data_dir, ROOT, [res])
                print(f"CLAIMED {run['task_id']} -> {run['slot_id']} "
                      f"(board={run.get('board_task_id')}, lease до {run['lease_until']})")
            else:
                print(f"NOCLAIM: {res.get('reason')}")
            return 0
        if args.cmd == "pulse":
            results = []
            for slot_id in autopool.SLOT_IDS:
                try:
                    res = autopool.claim(data_dir, slot_id, args.project,
                                         lease_ttl=args.lease_ttl)
                except autopool.AutopoolError as err:
                    res = {"claimed": False, "reason": str(err), "slot_id": slot_id}
                results.append(res)
                if res.get("claimed"):
                    run = res["run"]
                    print(f"CLAIMED {run['task_id']} -> {run['slot_id']}")
            emitted = 0 if args.no_outbox else autopool.emit_claim_events(data_dir, ROOT, results)
            if emitted:
                print(f"OUTBOX: {emitted} событий в lab/tasks/executor-autodispatch.jsonl "
                      "(lead маршрутизирует board_task_id исполнителю)")
            if args.json:
                print(json.dumps({"results": results, "outbox_events": emitted},
                                 ensure_ascii=False, indent=2))
            elif not any(r.get("claimed") for r in results):
                print("NOCLAIM: " + "; ".join(str(r.get("reason")) for r in results))
            return 0
        if args.cmd == "finish":
            res = autopool.finish(data_dir, args.task, args.state, note=args.note)
            print(f"FINISHED {args.task} -> {args.state}")
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "reconcile":
            res = autopool.reconcile(data_dir, Path(args.board))
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                for row in res["finished"]:
                    print(f"RECONCILED {row['task_id']} -> {row['state']} "
                          f"(board {row['board_task_id']} = {row['board_status']})")
                if not res["finished"]:
                    print(f"RECONCILE: активных к закрытию нет "
                          f"(still={res['still_active']}, skipped={res['skipped']})")
            return 0
    except autopool.AutopoolError as err:
        print(f"FAIL: {err}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
