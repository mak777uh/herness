"""CLI общего списка задач с машинно-проверяемым вердиктом (D-101).

    python bin/task_protocol.py validate lab/tasks/board.json
    python bin/task_protocol.py next lab/tasks/board.json [--json]
    python bin/task_protocol.py claim lab/tasks/board.json T-101 --owner herness-dev
    python bin/task_protocol.py finish lab/tasks/board.json T-101 --owner lead --result result.json

Задача не закрывается без вердикта, свидетельства, limitations и причины
для VOID/N-A/PARTIAL. Артефакт/команда важнее прозы.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_protocol import TaskBoard, TaskProtocolError  # noqa: E402


def _load(path: str) -> TaskBoard:
    board = TaskBoard.load(path)
    board.validate()
    return board


def _print_error(error: Exception) -> int:
    print(f"FAIL: {error}", file=sys.stderr)
    return 1


def cmd_validate(args: argparse.Namespace) -> int:
    try:
        board = _load(args.board)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    open_count = sum(1 for task in board.tasks if task.status == "open")
    done_count = sum(1 for task in board.tasks if task.status == "done")
    print(f"OK: задач {len(board.tasks)}; open {open_count}; done {done_count}; schema {board.schema}")
    return 0


def cmd_next(args: argparse.Namespace) -> int:
    try:
        board = _load(args.board)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    task = board.next_task()
    if task is None:
        print("нет готовых open-задач")
        return 0
    if args.json:
        print(json.dumps(task.as_dict(), ensure_ascii=False, indent=2))
    else:
        print(f"{task.id} · impact {task.impact} · {task.cost} · {task.title}")
        print(f"goal: {task.goal}")
        print(f"acceptance: {task.acceptance}")
    return 0


def cmd_claim(args: argparse.Namespace) -> int:
    try:
        board = _load(args.board)
        task = board.claim(args.task, args.owner)
        board.save(args.board)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    print(f"claimed {task.id} -> {task.owner} at {task.claimed_at}")
    return 0


def cmd_finish(args: argparse.Namespace) -> int:
    try:
        board = _load(args.board)
        result = json.loads(Path(args.result).read_text(encoding="utf-8"))
        task = board.finish(args.task, args.owner, result)
        board.save(args.board)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    print(f"done {task.id}: {task.verdict}; evidence {len(task.evidence)}; limitations: yes")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    try:
        board = _load(args.board)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    counts: dict[str, int] = {}
    verdicts: dict[str, int] = {}
    for task in board.tasks:
        counts[task.status] = counts.get(task.status, 0) + 1
        if task.verdict:
            verdicts[task.verdict] = verdicts.get(task.verdict, 0) + 1
    print(json.dumps({"statuses": counts, "verdicts": verdicts}, ensure_ascii=False, sort_keys=True))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Общий список задач с обязательным вердиктом (D-101)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_validate = sub.add_parser("validate", help="проверить доску")
    p_validate.add_argument("board")
    p_validate.set_defaults(func=cmd_validate)

    p_next = sub.add_parser("next", help="выбрать следующую готовую задачу")
    p_next.add_argument("board")
    p_next.add_argument("--json", action="store_true")
    p_next.set_defaults(func=cmd_next)

    p_claim = sub.add_parser("claim", help="взять задачу")
    p_claim.add_argument("board")
    p_claim.add_argument("task")
    p_claim.add_argument("--owner", required=True)
    p_claim.set_defaults(func=cmd_claim)

    p_finish = sub.add_parser("finish", help="закрыть задачу вердиктом")
    p_finish.add_argument("board")
    p_finish.add_argument("task")
    p_finish.add_argument("--owner", required=True)
    p_finish.add_argument("--result", required=True, help="JSON с verdict/evidence/limitations/reason/...")
    p_finish.set_defaults(func=cmd_finish)

    p_stats = sub.add_parser("stats", help="сводка")
    p_stats.add_argument("board")
    p_stats.set_defaults(func=cmd_stats)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
