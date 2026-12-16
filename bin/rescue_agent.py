"""T-235: минимальный rescue-агент/CLI — read-only диагностика и план ремонта.

    python bin/rescue_agent.py diagnose --root <root> [--ui-home <ui-home>] [--json]
    python bin/rescue_agent.py plan     --root <root> [--ui-home <ui-home>] [--json]

Детерминированный host-помощник: не вызывает модель, не использует сеть, ничего
не пишет/не исполняет. Ремонт — только owner-gated `bin/break_glass.py`/`bin/rescue.py`;
rescue-агент не получает новых прав. Если модель/ключ/сеть недоступны, он работает.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.rescue_agent import diagnose  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="herness deterministic rescue-agent (T-235)")
    parser.add_argument("command", choices=("diagnose", "plan", "report"))
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--ui-home", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    data = diagnose(args.root, ui_home=args.ui_home)
    if args.command == "plan":
        if args.json:
            print(json.dumps({"schema": data["schema"], "root": data["root"],
                              "ui_home": data["ui_home"], "suggestions": data["suggestions"],
                              "model_used": False, "read_only": True}, ensure_ascii=False, indent=2))
        else:
            for item in data["suggestions"]:
                print(f"- {item['symptom']}: {item['hint']}")
        return 0
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(data["report"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
