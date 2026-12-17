#!/usr/bin/env python3
"""T-183: one host Python process for accept-run post-processing.

Runs the same stream events/done, user_message and telemetry projections that
accept-run previously invoked as four separate Python processes. No sealed/room
changes; no extra LLM/read; telemetry accepts elapsed wall time measured before telemetry.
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

from bin import stream_base, telemetry, user_message  # noqa: E402

FINALIZATION_FAILURE_EXIT = 7


def _error_text(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {exc}"[:600]


def _user_message_path(args) -> Path:
    return Path(args.root) / "runs" / "accept" / "user-message.json"


def _outcome_path(args) -> Path:
    return Path(args.root) / "runs" / "accept" / "finalization.json"


def _write_user_message(args, journal: Path, chat: bool) -> None:
    """Write the human message under args.root (temp tests must not touch active)."""
    target = _user_message_path(args)
    old = getattr(user_message, "OUT", None)
    user_message.OUT = target
    try:
        user_message.write(journal, args.verdict, chat)
    finally:
        if old is not None:
            user_message.OUT = old


def _delivery_events(args, journal: Path):
    """Project usage + terminal done payloads (without writing them yet)."""
    t_ms = args.t_ms if args.t_ms >= 0 else int(max(0.0, args.seconds) * 1000)
    usage = stream_base._usage_from_journal(journal)
    usage_event = {"type": "usage", "call": None, "usage": usage, "t_ms": t_ms} if usage else None
    done = {"type": "done", "verdict": args.verdict, "seconds": args.seconds, "t_ms": t_ms}
    if args.first_feedback_ms >= 0:
        done["first_feedback_ms"] = args.first_feedback_ms
    return t_ms, usage_event, done


def _deliver_initial(args, journal: Path, chat: bool) -> None:
    stream_base._events_from_journal(journal)
    _write_user_message(args, journal, chat)
    _t_ms, usage_event, done = _delivery_events(args, journal)
    if usage_event:
        stream_base._append(usage_event)
    stream_base._append(done)


def recover_delivery(args) -> None:
    """Rebuild message + done/stream delivery from the executed journal only.

    Never invokes warm_room/accept/LLM: this is a projection of the already
    executed journal. Rebuilds stream.jsonl from a clean run_start/phase so a
    partially failed first delivery cannot result in duplicated terminals or
    duplicated action events.
    """
    journal = Path(args.journal)
    chat = user_message._criteria_chat(args.criteria) if args.criteria else False
    stream_base._write_initial(args.run)
    stream_base._events_from_journal(journal)
    _write_user_message(args, journal, chat)
    _t_ms, usage_event, done = _delivery_events(args, journal)
    if usage_event:
        stream_base._append(usage_event)
    stream_base._append(done)


def _telemetry_argv(args) -> list[str]:
    elapsed_accept_ms = int((time.time() - args.accept_start_ms / 1000.0) * 1000)
    return [
        "--root", args.root, "--run", args.run, "--cell", args.cell,
        "--status", args.verdict, "--verdict", args.verdict,
        "--wall-ms", str(elapsed_accept_ms), "--warm-ask-ms", str(args.warm_ask_ms),
        "--first-feedback-ms", str(args.first_feedback_ms),
    ]


def _write_outcome(args, outcome: dict) -> None:
    target = _outcome_path(args)
    if not Path(args.root).is_dir():
        return
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(target.name + ".tmp")
        tmp.write_text(json.dumps(outcome, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, target)
    except OSError:
        # The exit code still tells the caller delivery failed; never lose the
        # delivery itself because the diagnostic outcome could not be written.
        pass


def finish(args) -> int:
    journal = Path(args.journal)
    chat = user_message._criteria_chat(args.criteria) if args.criteria else False
    outcome = {
        "run": args.run,
        "verdict": args.verdict,
        "execution": {"status": "completed", "verdict": args.verdict},
        "delivery": {
            "ok": False, "status": "failed", "attempts": 0,
            "recovered": False, "error": None, "initial_error": None,
        },
        "telemetry": {"ok": False, "status": "failed", "rc": None, "error": None},
        "exit_code": FINALIZATION_FAILURE_EXIT,
        "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    # stream_base uses HERNESS_STREAM_FILE; when unset derive the run path from
    # args.root (the same path in production, isolated in temp tests).
    old_stream_env = os.environ.get("HERNESS_STREAM_FILE")
    set_stream_env = not old_stream_env
    if set_stream_env:
        os.environ["HERNESS_STREAM_FILE"] = str(Path(args.root) / "runs" / "accept" / "stream.jsonl")
    try:
        outcome["delivery"]["attempts"] = 1
        try:
            _deliver_initial(args, journal, chat)
        except Exception as exc:  # noqa: BLE001 — delivery failure must be classified
            first_error = _error_text(exc)
            outcome["delivery"]["initial_error"] = first_error
            outcome["delivery"]["recovered"] = True
            try:
                recover_delivery(args)
            except Exception as recovery_exc:  # noqa: BLE001
                outcome["delivery"].update({
                    "ok": False, "status": "failed", "recovered": False,
                    "error": first_error + " | recovery: " + _error_text(recovery_exc),
                })
            else:
                outcome["delivery"].update({
                    "ok": True, "status": "recovered", "recovered": True,
                })
        else:
            outcome["delivery"].update({"ok": True, "status": "delivered", "recovered": False})

        # Telemetry is always a separate outcome: it runs after durable delivery
        # (message + done appended) and must never turn a delivered answer into
        # a delivery error or UNKNOWN.
        try:
            telemetry_rc = telemetry.main(_telemetry_argv(args))
            if telemetry_rc is None:
                telemetry_rc = 0
            outcome["telemetry"].update({
                "ok": telemetry_rc == 0,
                "status": "ok" if telemetry_rc == 0 else "failed",
                "rc": telemetry_rc,
                "error": None if telemetry_rc == 0 else f"telemetry rc={telemetry_rc}",
            })
        except Exception as exc:  # noqa: BLE001
            outcome["telemetry"].update({"ok": False, "status": "failed", "rc": None, "error": _error_text(exc)})

        outcome["exit_code"] = 0 if outcome["delivery"]["ok"] else FINALIZATION_FAILURE_EXIT
    finally:
        if set_stream_env:
            os.environ.pop("HERNESS_STREAM_FILE", None)
        _write_outcome(args, outcome)
    return outcome["exit_code"]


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
    ap.add_argument("--recover", action="store_true",
                    help="recover message/done delivery from the already executed journal only")
    args = ap.parse_args(argv)
    if args.recover:
        old_stream_env = os.environ.get("HERNESS_STREAM_FILE")
        if not old_stream_env:
            os.environ["HERNESS_STREAM_FILE"] = str(Path(args.root) / "runs" / "accept" / "stream.jsonl")
        try:
            recover_delivery(args)
        finally:
            if not old_stream_env:
                os.environ.pop("HERNESS_STREAM_FILE", None)
        return 0
    return finish(args)


if __name__ == "__main__":
    raise SystemExit(main())
