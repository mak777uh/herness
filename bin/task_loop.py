"""T-104: ограниченный автономный цикл task-протокола.

    python bin/task_loop.py lab/tasks/board.json --owner lead \
        --lock C:\\111\\herness-lab\\ops\\harness.lock \
        --max-tasks 1 --max-attempts 3 \
        --executor python my_agent.py

Executor получает задачу через HERNESS_TASK_JSON/HERNESS_TASK_ID и пишет
JSON-результат в HERNESS_RESULT_JSON (или stdout). Результат:
  {"verdict":"PASS","evidence":[...],"limitations":"..."}       — submit (T-347)
  {"action":"attempt","outcome":"FAIL","measure":"0","note":"..."} — attempt
  {"action":"block","question":"..."}                            — вопрос владельцу
С --verifier контур продолжается: verifier-executor получает role=verifier и
submission, отвечает {"outcome":"PASS|FAIL|NEEDS_REVISION","evidence":[...],"note":"..."}.
Раннер сам не отвечает на вопросы, не меняет правила и не обходит owner-gate.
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

from core.task_loop import LoopError, LoopPaths, SubprocessExecutor, run_loop  # noqa: E402
from core.task_protocol import TaskProtocolError  # noqa: E402


def _path(value: str | None, board: str, default: str) -> Path:
    return Path(value) if value else Path(board).parent / default


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-104: ограниченный автономный task-цикл")
    parser.add_argument("board")
    parser.add_argument("--owner", required=True)
    parser.add_argument("--lock", required=True, help="single-flight lock; занятый lock = отказ")
    parser.add_argument("--executor", nargs=argparse.REMAINDER, required=True,
                        help="внешняя команда-исполнитель (должна быть последней в строке)")
    parser.add_argument("--max-tasks", type=int, default=1)
    parser.add_argument("--max-attempts", type=int, default=3)
    parser.add_argument("--questions")
    parser.add_argument("--attempts")
    parser.add_argument("--stuck")
    parser.add_argument("--comments", help="taskcomments.json (default: рядом с board или HERNESS_TASK_COMMENTS)")
    parser.add_argument("--history", help="T-355 taskhistory.json (default: рядом с board)")
    parser.add_argument("--knowledge", help="T-360 knowledge.json note catalog (default: рядом с board)")
    parser.add_argument("--knowledge-refs", help="T-360 knowledgerefs.json (default: рядом с board)")
    parser.add_argument("--out-dir")
    parser.add_argument("--workdir", help="рабочий каталог executor")
    parser.add_argument("--timeout", type=int, default=600, help="секунд на один запуск executor")
    parser.add_argument("--verifier", help="T-347: команда независимого верификатора (shlex-строка); "
                        "без неё submit паркует задачу в submitted до внешней приёмки")
    parser.add_argument("--verifier-name", default="verifier", help="actor-строка верификатора (≠ owner)")
    parser.add_argument("--no-auto-accept", action="store_true",
                        help="T-347: не accept'ить рутинные verified-задачи от lead (оставить verified)")
    parser.add_argument("--lease-ttl", type=int, default=None,
                        help="T-353: opt-in lease в секундах; heartbeat каждую попытку, "
                             "истёкший lease останавливает цикл (reap — вручную lead/owner)")
    args = parser.parse_args(argv)
    if not args.executor:
        print("FAIL: executor не задан", file=sys.stderr)
        return 2
    comments_path = Path(args.comments) if args.comments else (
        Path(os.environ["HERNESS_TASK_COMMENTS"]) if os.environ.get("HERNESS_TASK_COMMENTS") else None
    )
    paths = LoopPaths(
        board=Path(args.board),
        questions=_path(args.questions, args.board, "questions.jsonl"),
        attempts=_path(args.attempts, args.board, "attempts.jsonl"),
        stuck=_path(args.stuck, args.board, "stuck.jsonl"),
        out_dir=_path(args.out_dir, args.board, "."),
        lock=Path(args.lock),
        comments=comments_path,
        history=Path(args.history) if args.history else None,
        knowledge=Path(args.knowledge) if args.knowledge else None,
        knowledge_refs=Path(args.knowledge_refs) if args.knowledge_refs else None,
    )
    workdir = Path(args.workdir) if args.workdir else None
    executor = SubprocessExecutor(args.executor, workdir, args.timeout)
    verifier = None
    if args.verifier:
        import shlex
        verifier = SubprocessExecutor(shlex.split(args.verifier), workdir, args.timeout)
    try:
        report = run_loop(paths, args.owner, executor, args.max_tasks, args.max_attempts,
                          verifier=verifier, verifier_actor=args.verifier_name,
                          auto_accept=not args.no_auto_accept, lease_ttl=args.lease_ttl)
    except LoopError as error:
        print(f"STOP: {error}", file=sys.stderr)
        return error.exit_code
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report.as_dict(), ensure_ascii=False, indent=2))
    return report.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
