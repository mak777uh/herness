"""D-96/task-82: структурированная телеметрия одного ask (без тел/ключей/CoT).

Пишет одну JSONL-строку в runs/telemetry/ask.jsonl из журнала/stream/warm-состояния.
Поля: run, cell, wall_ms, total_ms, enqueue_to_worker_ms, warm_boot_ms, warm_ask_ms,
provider_ms, room_ms, first_feedback_ms, output_tokens, reasoning_tokens, calls,
status, model, reasoning_effort, finished_at. Неизвестное — null, не 0.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _usage_and_provider(journal: Path) -> dict:
    out = {"provider_ms": None, "output_tokens": None, "reasoning_tokens": None,
           "calls": 0, "model": None}
    if not journal.exists():
        return out
    try:
        from bin import accept, room_ui  # noqa: PLC0415
        records, _tail, _problems = accept.parse_journal(journal.read_bytes())
    except Exception:  # noqa: BLE001
        return out
    provider_ms = 0
    calls = 0
    tool_calls = 0
    model_replies = 0
    output_tokens = 0
    reasoning_tokens = 0
    saw_usage = False
    model = None
    for kind, payload in records:
        if kind != 1 or not isinstance(payload, str):
            continue
        if payload.startswith("tool/call "):
            tool_calls += 1
            continue
        if payload.startswith("model/reply "):
            model_replies += 1
            continue
        if not payload.startswith("usage "):
            continue
        try:
            data = json.loads(payload[len("usage "):])
        except ValueError:
            continue
        metrics = data.get("metrics") or {}
        saw_usage = True
        calls += 1
        wall = metrics.get("wall_ms")
        if isinstance(wall, (int, float)):
            provider_ms += int(wall)
        usage = metrics.get("usage") or {}
        if isinstance(usage.get("output_tokens"), int):
            output_tokens += usage["output_tokens"]
        if isinstance(usage.get("reasoning_tokens"), int):
            reasoning_tokens += usage["reasoning_tokens"]
        if metrics.get("model"):
            model = metrics["model"]
    if saw_usage:
        out["provider_ms"] = provider_ms if provider_ms > 0 else None
        out["output_tokens"] = output_tokens
        out["reasoning_tokens"] = reasoning_tokens if reasoning_tokens else None
    if saw_usage or tool_calls or model_replies:
        # BUG-026/T-295: usage events miss the stalled final round; tool/call
        # events are the lower bound for actual model/tool rounds. T-334: a
        # refusal-only run has a model/reply but neither usage nor tool/call;
        # count that one model round without changing normal/stalled accounting.
        refusal_rounds = model_replies if (not saw_usage and tool_calls == 0) else 0
        out["calls"] = max(calls, tool_calls, refusal_rounds)
    out["model"] = model or os.environ.get("HS_BRIDGE_MODEL")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--run", required=True)
    parser.add_argument("--cell", default="herness")
    parser.add_argument("--status", default="UNKNOWN")
    parser.add_argument("--wall-ms", type=int, default=-1)
    parser.add_argument("--warm-ask-ms", type=int, default=-1)
    parser.add_argument("--first-feedback-ms", type=int, default=-1)
    parser.add_argument("--verdict", default="")
    args = parser.parse_args(argv)
    root = Path(args.root)
    now = time.time()
    journal = root / "runs" / "accept" / "journal.bin"
    usage = _usage_and_provider(journal)
    warm_boot = None
    try:
        warm = json.loads((root / "runs" / "accept" / "warm.json").read_text(encoding="utf-8"))
        if warm.get("ready"):
            warm_boot = warm.get("boot_ms")
    except (OSError, ValueError):
        pass
    enqueued_raw = os.environ.get("HERNESS_ENQUEUED_AT")
    enqueued = None
    enqueue_to_worker = None
    try:
        enqueued = float(enqueued_raw) if enqueued_raw else None
    except ValueError:
        enqueued = None
    worker_start = now - (args.wall_ms / 1000.0 if args.wall_ms >= 0 else 0.0)
    if enqueued is not None:
        enqueue_to_worker = max(0, int((worker_start - enqueued) * 1000))
    wall = args.wall_ms if args.wall_ms >= 0 else None
    total = int((now - enqueued) * 1000) if enqueued is not None else wall
    provider = usage["provider_ms"]
    room = None
    if args.warm_ask_ms >= 0:
        room = max(0, args.warm_ask_ms - provider) if provider is not None else args.warm_ask_ms
    record = {
        "run": args.run,
        "cell": args.cell,
        "wall_ms": wall,
        "total_ms": total,
        "enqueue_to_worker_ms": enqueue_to_worker,
        "warm_boot_ms": warm_boot,
        "warm_ask_ms": args.warm_ask_ms if args.warm_ask_ms >= 0 else None,
        "provider_ms": provider,
        "room_ms": room,
        "first_feedback_ms": args.first_feedback_ms if args.first_feedback_ms >= 0 else None,
        "output_tokens": usage["output_tokens"],
        "reasoning_tokens": usage["reasoning_tokens"],
        "calls": usage["calls"],
        "status": args.status or args.verdict or "UNKNOWN",
        "verdict": args.verdict or args.status,
        "model": usage["model"],
        "reasoning_effort": os.environ.get("HS_REASONING_EFFORT") or None,
        "trace_id": os.environ.get("HERNESS_TRACE_ID") or None,
        "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    out = root / "runs" / "telemetry" / "ask.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        handle.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
