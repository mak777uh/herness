"""D-92: автодиспетчер доски herness-dev/room-ui.

    python bin/task_dispatch.py --board lab/tasks/board.json --max-per-agent 1
    python bin/task_dispatch.py --board lab/tasks/board.json --json

Назначает только готовые open-задачи (claim), не более max-per-agent активных
на агента. Печатает assignments с готовыми сообщениями; dispatch.json рядом с
доской. Отправка сообщений агентам — через lead/send_message; новых агентов
скрипт не создаёт.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_dispatch import AGENTS, dispatch  # noqa: E402
from core.task_protocol import TaskProtocolError  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Автодиспетчер задач herness-dev/room-ui")
    parser.add_argument("--board", default="lab/tasks/board.json")
    parser.add_argument("--agents", nargs="+", default=list(AGENTS))
    parser.add_argument("--max-per-agent", type=int, default=1)
    parser.add_argument("--outbox", help="append-only dispatch outbox JSONL (default: <board>.outbox.jsonl)")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = dispatch(
            args.board,
            agents=args.agents,
            max_per_agent=args.max_per_agent,
            write=not args.dry_run,
            outbox_path=args.outbox,
        )
    except (TaskProtocolError, OSError, ValueError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    print(
        f"автодиспетчер: назначено {len(result['assignments'])}; "
        f"осталось open: {result['remaining_open']}; "
        f"агенты: {', '.join(result['agents'])}; max/агент: {result['max_per_agent']}"
    )
    for item in result["assignments"]:
        print(f"- {item['task_id']} -> {item['agent']} ({item['title']})")
    if not result["assignments"]:
        print("  готовых open-задач нет или у агентов уже максимум активных.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
