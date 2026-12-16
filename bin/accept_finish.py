#!/usr/bin/env python3
"""T-183: one host Python process for accept-run post-processing.

Runs the same stream events/done, user_message and telemetry projections that
accept-run previously invoked as four separate Python processes. No sealed/room
changes; no extra LLM/read; telemetry accepts elapsed wall time measured before telemetry.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import stream_base, telemetry, user_message  # noqa: E402


def finish(args) -> int:
    journal = Path(args.journal)
    stream_base._events_from_journal(journal)
    chat = user_message._criteria_chat(args.criteria) if args.criteria else False
    user_message.write(journal, args.verdict, chat)
    t_ms = args.t_ms if args.t_ms >= 0 else int(max(0.0, args.seconds) * 1000)
    usage = stream_base._usage_from_journal(journal)
    if usage:
        stream_base._append({"type": "usage", "call": None, "usage": usage, "t_ms": t_ms})
    done = {"type": "done", "verdict": args.verdict, "seconds": args.seconds, "t_ms": t_ms}
    if args.first_feedback_ms >= 0:
        done["first_feedback_ms"] = args.first_feedback_ms
    stream_base._append(done)
    elapsed_accept_ms = int((time.time() - args.accept_start_ms / 1000.0) * 1000)
    return telemetry.main([
        "--root", args.root, "--run", args.run, "--cell", args.cell,
        "--status", args.verdict, "--verdict", args.verdict,
        "--wall-ms", str(elapsed_accept_ms), "--warm-ask-ms", str(args.warm_ask_ms),
        "--first-feedback-ms", str(args.first_feedback_ms),
    ])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="T-183 merged accept-run postprocess")
    ap.add_argument("--root", required=True)
    ap.add_argument("--journal", required=True)
    ap.add_argument("--criteria", default="")
    ap.add_argument("--verdict", default="UNKNOWN")
    ap.add_argument("--seconds", type=float, default=0.0)
    ap.add_argument("--t-ms", type=int, default=-1)
    ap.add_argument("--first-feedback-ms", type=int, default=-1)
    ap.add_argument("--warm-ask-ms", type=int, default=-1)
    ap.add_argument("--accept-start-ms", type=int, required=True,
                    help="epoch milliseconds of accept-run start (for telemetry timing)")
    ap.add_argument("--run", default="run")
    ap.add_argument("--cell", default="herness")
    return finish(ap.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
