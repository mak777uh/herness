"""T37.2: базовые события runs/accept/stream.jsonl (run_start/phase/usage/done).

Без фальшивого TTFT: ttft/delta появятся только с реальным стримингом (T37.3). Файл
перезаписывается в начале прогона; события — JSONL, t_ms от старта; ключей/тел нет.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DEFAULT_STREAM = ROOT / "runs" / "accept" / "stream.jsonl"


def _path() -> Path:
    return Path(os.environ.get("HERNESS_STREAM_FILE") or DEFAULT_STREAM)


def _append(event: dict) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False) + "\n")
        fh.flush()


def _write_initial(ident: str) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"type": "run_start", "id": ident, "t_ms": 0}, ensure_ascii=False) + "\n")
        fh.write(json.dumps({"type": "phase", "phase": "thinking", "t_ms": 0}, ensure_ascii=False) + "\n")
        fh.flush()


def _usage_from_journal(journal: Path | None) -> dict | None:
    if not journal or not journal.exists():
        return None
    try:
        from bin import room_ui  # noqa: PLC0415 — ленивый импорт, чтобы start не грузил сервер
        metrics = room_ui.aggregate_metrics(journal)
        return metrics.get("usage")
    except Exception:  # noqa: BLE001 — битый журнал не должен ломать поток
        return None



def _events_from_journal(journal: Path, model_default: str = "") -> None:
    """D-81/task-57: метаданные действий из журнала — llm_start/tool_call/tool_result.

    События пишутся после прогона (журнал приходит из комнаты целиком), без reasoning
    и секретов; args обрезаются до 120 символов (контракт herness-ui stream.rs).
    """
    if not journal.exists():
        return
    try:
        from bin import accept  # noqa: PLC0415
        records, _tail, _problems = accept.parse_journal(journal.read_bytes())
    except Exception:  # noqa: BLE001 — битый журнал не должен ломать поток
        return
    model = model_default or os.environ.get("HS_BRIDGE_MODEL") or "deepseek-v4.1-flash"
    calls = 0
    last_tool = ""
    for kind, payload in records:
        if kind != 1:
            continue
        if payload.startswith("usage "):
            try:
                data = json.loads(payload[6:])
                found = ((data.get("metrics") or {}).get("model") or "")
                if found:
                    model = found
            except (ValueError, AttributeError):
                pass
        elif payload.startswith("model/reply "):
            calls += 1
            _append({"type": "llm_start", "call": calls, "model": model})
        elif payload.startswith("tool/call "):
            rest = payload[len("tool/call "):].strip()
            name, _, args = rest.partition(" ")
            args = args.strip()
            if name in ("todo_write", "ask_user"):
                last_tool = "todo_write"
                continue
            if len(args) > 120:
                args = args[:120] + "…"
            last_tool = name
            event = {"type": "tool_call", "name": name}
            if args:
                event["args"] = args
            _append(event)
        elif payload.startswith("tool/result "):
            if last_tool in ("todo_write", "ask_user"):
                last_tool = ""
                continue
            rest = payload[len("tool/result "):].strip()
            ok = rest.startswith("ok")
            event = {"type": "tool_result", "name": last_tool, "ok": ok}
            _append(event)
    for event in ask_events_from_records(records):
        _append(event)
    # T-152: todo/write events are a separate projection, not part of actions.
    for event in todo_events_from_records(records):
        _append(event)


def ask_events_from_records(records) -> list[dict]:
    """T-160: ask/card и ask/answer журнала → stream ask_user_card/ask_user_answer."""
    out: list[dict] = []
    for kind, payload in records:
        if kind != 1 or not isinstance(payload, str):
            continue
        try:
            if payload.startswith("ask/card "):
                data = json.loads(payload[len("ask/card "):])
                if isinstance(data, dict) and data.get("card_id"):
                    out.append({"type": "ask_user_card", **data})
            elif payload.startswith("ask/answer "):
                data = json.loads(payload[len("ask/answer "):])
                if isinstance(data, dict) and data.get("callId"):
                    out.append({"type": "ask_user_answer", **data})
        except (ValueError, TypeError):
            continue
    return out


def todo_events_from_records(records) -> list[dict]:
    """T-152: `todo/write` журнала → stream-события `todo_write` (whole-list).

    Битые/невалидные события пропускаются; план не смешивается с «Действиями».
    """
    from core.plan_state import PlanError, validate_todos

    out: list[dict] = []
    for kind, payload in records:
        if kind != 1 or not isinstance(payload, str) or not payload.startswith("todo/write "):
            continue
        try:
            data = json.loads(payload[len("todo/write "):])
            if not isinstance(data, dict):
                continue
            items = validate_todos(data.get("todos"))
        except (ValueError, PlanError, TypeError):
            continue
        event = {"type": "todo_write", "todos": items}
        for field in ("revision", "updated_at", "task_id"):
            if field in data:
                event[field] = data[field]
        out.append(event)
    return out

def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    start = sub.add_parser("start")
    start.add_argument("--id", default="run")
    done = sub.add_parser("done")
    done.add_argument("--verdict", default="UNKNOWN")
    done.add_argument("--seconds", type=float, default=0.0)
    done.add_argument("--journal", default="")
    done.add_argument("--t-ms", type=int, default=-1)
    done.add_argument("--first-feedback-ms", type=int, default=-1)
    events = sub.add_parser("events")
    events.add_argument("--journal", required=True)
    events.add_argument("--model", default="")
    args = parser.parse_args()
    if args.cmd == "start":
        _write_initial(args.id)
        return 0
    if args.cmd == "events":
        _events_from_journal(Path(args.journal), args.model)
        return 0
    t_ms = args.t_ms if args.t_ms >= 0 else int(max(0.0, args.seconds) * 1000)
    usage = _usage_from_journal(Path(args.journal) if args.journal else None)
    if usage:
        _append({"type": "usage", "call": None, "usage": usage, "t_ms": t_ms})
    done = {"type": "done", "verdict": args.verdict, "seconds": args.seconds, "t_ms": t_ms}
    if args.first_feedback_ms >= 0:
        done["first_feedback_ms"] = args.first_feedback_ms
    _append(done)
    return 0


if __name__ == "__main__":
    sys.exit(main())
