"""T-431: импульс исполнителям очереди board.json (для wake-цикла lead).

    python bin/subagent_pulse.py --all
    python bin/subagent_pulse.py --all --json
    python bin/subagent_pulse.py --executor executor-code --json

Один вызов: каждому idle-исполнителю (нет активной assignment и нет claimed/running задач)
атомарно клеймит следующую подходящую задачу по приоритету impact desc, cost S<M<L, tie desc
и печатает готовый prompt в JSON. Lead на каждом пробуждении вызывает этот скрипт и для
каждого возвращённого assignment делает send_message / subagent-возобновление.

Фонового демона здесь нет. Автоматизм = wake-цикл lead (LEAD-CYCLE-PLAYBOOK.md) или
DSH schedule, явно включённый владельцем; скрипт только считает и печатает.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin.subagent_executor import (  # noqa: E402
    DEFAULT_ASSIGNMENTS, DEFAULT_BOARD, DEFAULT_EXECUTORS, ExecutorError,
    load_executors, pulse_all, release_stale,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-431: импульс исполнителям (idle -> следующая задача)")
    parser.add_argument("--all", action="store_true", help="пройти всех исполнителей из executors.json")
    parser.add_argument("--executor", default=None, help="только этот исполнитель")
    parser.add_argument("--board", default=DEFAULT_BOARD)
    parser.add_argument("--executors", default=DEFAULT_EXECUTORS)
    parser.add_argument("--assignments", default=DEFAULT_ASSIGNMENTS)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--release-stale", type=int, default=0, metavar="SECONDS", help="вернуть в open задачи в claimed/running старше SECONDS без результата (кроме T-361)")
    args = parser.parse_args(argv)
    if not args.all and not args.executor:
        parser.error("укажите --all или --executor <name>")
    released = None
    try:
        if args.release_stale and args.release_stale > 0:
            released = release_stale(args.board, stale_seconds=args.release_stale, assignments_path=args.assignments)
        config = load_executors(args.executors)
        result = pulse_all(args.board, config, assignments_path=args.assignments, only=args.executor)
        if released is not None:
            result["released"] = released
    except (ExecutorError, OSError, ValueError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    print(f"pulse at {result['at']}: assigned {result['assigned']}")
    for item in result["executors"]:
        if item.get("assigned"):
            print(f"- {item['executor']}: {item['task_id']} ({item['assignment_id']}) -> {item.get('send_to')}")
            print("  prompt: см. --json (поля prompt/message)")
        else:
            print(f"- {item['executor']}: {item.get('reason')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
