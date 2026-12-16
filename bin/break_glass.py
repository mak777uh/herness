"""T-235: owner break-glass CLI — аварийный вход восстановления без UI/комнаты/модели.

    python bin/break_glass.py status --ui-home <дом UI> [--root <корень>] [--json]
    python bin/break_glass.py safe-mode-on|safe-mode-off --ui-home <дом UI>
    python bin/break_glass.py restore-ui-state --ui-home <дом UI>
    python bin/break_glass.py restore-image --root <корень> --ui-home <дом UI>
    python bin/break_glass.py disable-extension --ui-home <дом UI> --id <module-id>
    python bin/break_glass.py disable-all-extensions --ui-home <дом UI>
    python bin/break_glass.py reset-watchdog --ui-home <дом UI> [--state-file ...]

Все действия, кроме read-only status, требуют owner-auth (env/getpass, не
аргумент). После неверного auth ничего не меняется; отказ пишется в
data/rescue-audit.jsonl. restore-image требует явный --root и уважает active-guard.
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.break_glass import (  # noqa: E402
    BREAK_GLASS_ACTIONS, break_glass_action, break_glass_status,
)
from core.rescue import RescueError  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="herness owner break-glass (T-235)")
    parser.add_argument("command", choices=("status",) + BREAK_GLASS_ACTIONS)
    parser.add_argument("--ui-home", required=True)
    parser.add_argument("--root", default=None, help="корень herness (для status/restore-image; явно)")
    parser.add_argument("--id", dest="module_id", default=None)
    parser.add_argument("--state-file", default=None)
    parser.add_argument("--reason", default="")
    parser.add_argument("--passphrase-env", default="HERNESS_OWNER_PASSPHRASE")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "status":
            data = break_glass_status(args.ui_home, root=args.root)
            if args.json:
                print(json.dumps(data, ensure_ascii=False, indent=2))
            else:
                print(f"owner-auth: {'настроен' if data['owner_auth']['configured'] else 'НЕ настроен'}")
                print(f"safe-mode: {'ВКЛ' if data['safe_mode']['enabled'] else 'выкл'}")
                print(f"watchdog: failures={data['watchdog']['failures']}/{data['watchdog']['fail_threshold']} "
                      f"triggered={data['watchdog']['triggered']}")
                print(f"UI state LKG: {'есть' if data['ui_state_lkg'] else 'нет'}; "
                      f"enabled-модули: {len(data['enabled_modules']['enabled'])}")
                if data.get("root"):
                    root = data["root"]
                    print(f"root: {root['root']}; acc.img: {'есть' if root['image'].get('exists') else 'нет'}; "
                          f"acc.img.lkg: {'есть' if root['image_lkg'].get('exists') else 'нет'}; "
                          f"LKG-объектов: {len(root['lkg'])}; pending intake: {len(root['pending_intake'])}")
                print("actions: " + ", ".join(data["actions"]))
            return 0
        passphrase = os.environ.get(args.passphrase_env)
        if passphrase is None and sys.stdin.isatty():
            passphrase = getpass.getpass("Пароль владельца: ")
        if not passphrase:
            raise RescueError(
                f"break-glass: задайте env {args.passphrase_env} (пароль не принимается аргументом)",
                exit_code=2,
            )
        result = break_glass_action(
            args.ui_home, args.command, passphrase, root=args.root,
            module_id=args.module_id, reason=args.reason, state_file=args.state_file,
        )
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"break-glass {args.command}: OK; state/root — по операции; аудит: {result['audit']}")
            if args.command == "restore-image":
                r = result["result"]
                print(f"backup: {r.get('backup')}; readiness-штамп снят: {r.get('stamp_removed')}; "
                      "закрытый UI + перезапуск/--check --deep")
            elif args.command == "restore-ui-state":
                r = result["result"]
                print(f"backup: {r.get('backup') or '(не было state.json)'}")
            elif args.command == "disable-all-extensions":
                r = result["result"]
                print(f"отключено: {len(r.get('disabled', []))}; changed: {r.get('changed')}")
        return 0
    except RescueError as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return error.exit_code
    except OSError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
