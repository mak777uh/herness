#!/usr/bin/env python3
"""T-172 / OPT-021 path B Phase 0: opt-in host-side task decomposition CLI.

    python bin/task_decompose.py plan --task "..." --enable-decomposition
    python bin/task_decompose.py plan --task "..." --enable-decomposition --slot-contract
    python bin/task_decompose.py synthesize --plan plan.json --answers answers.json
    python bin/task_decompose.py synthesize --plan plan.json --answers answers.json \
        --slot-schema b1-slots-v1 --sources sources.json
    python bin/task_decompose.py synthesize --plan plan.json --answers answers.json \
        --parse-slot-answers --sources sources.json

Default is OFF (returns the original task unchanged). No network/LLM/loopmod/room
changes; --out writes only a caller-chosen host file.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_scope import decompose_task, synthesize  # noqa: E402
from core.b1_slot_contract import synthesize_from_answers  # noqa: E402


def _read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="OPT-021 host-side task decomposition (opt-in, no sealed changes)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    plan = sub.add_parser("plan", help="plan bounded subtasks (or original unchanged)")
    plan.add_argument("--task", default="", help="task text")
    plan.add_argument("--task-file", default="", help="read task text from UTF-8 file")
    plan.add_argument("--enable-decomposition", action="store_true",
                      help="explicit opt-in; default OFF (HERNESS_TASK_DECOMPOSE=1 also enables)")
    plan.add_argument("--slot-contract", action="store_true",
                      help="T-279 opt-in b1-slots-prompt-v1 prompt variant (does not change default prompts/task/budget)")
    plan.add_argument("--out", default="", help="write plan JSON here")
    syn = sub.add_parser("synthesize", help="deterministic synthesis from subanswers")
    syn.add_argument("--plan", required=True)
    syn.add_argument("--answers", required=True, help="JSON list of {subtask_id, verdict, answer, stop_reason}")
    syn.add_argument("--slot-schema", choices=["b1-slots-v1"], default=None,
                     help="opt-in B1 5+5 source-slot validation (requires --sources)")
    syn.add_argument("--sources", default="",
                     help="JSON mapping canonical /mnt source -> text or lines; enables B1 slots")
    syn.add_argument("--parse-slot-answers", action="store_true",
                     help="T-279 host adapter: parse slots JSON from each raw answer before validation")
    syn.add_argument("--out", default="", help="write synthesis JSON here")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "plan":
            task = args.task if args.task else (_read(args.task_file) if args.task_file else "")
            if not task:
                print("нужен --task или --task-file", file=sys.stderr)
                return 2
            out = decompose_task(task, enabled=(True if args.enable_decomposition else None),
                                 slot_contract=args.slot_contract)
            text = json.dumps(out, ensure_ascii=False, indent=2)
            if args.out:
                Path(args.out).write_text(text + "\n", encoding="utf-8")
            print(text)
            return 0
        if args.cmd == "synthesize":
            p = json.loads(_read(args.plan))
            answers = json.loads(_read(args.answers))
            sources = json.loads(_read(args.sources)) if args.sources else None
            schema = args.slot_schema or ("b1-slots-v1" if sources is not None else None)
            if args.parse_slot_answers:
                out = synthesize_from_answers(p, answers, sources, slot_schema=schema or "b1-slots-v1")
            else:
                out = synthesize(p, answers, slot_schema=schema, sources=sources)
            text = json.dumps(out, ensure_ascii=False, indent=2)
            if args.out:
                Path(args.out).write_text(text + "\n", encoding="utf-8")
            print(text)
            return 0
    except (OSError, ValueError, TypeError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
