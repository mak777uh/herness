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
    args = parser.parse_args()
    if args.cmd == "start":
        _write_initial(args.id)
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
