"""D-83/task-59 slice: read-only rescue CLI (status/check/logs/диагностика).

Чтение/диагностика не меняют root; owner-gated восстановления (T-117..T-123,
T-235) остаются явными командами. Generic rollback/restore-lkg намеренно
отказывают. Никаких ключей/секретов в выводе; экспорт диагностики пишет только
в явно указанный --out.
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

from core.rescue import (  # noqa: E402
    DESTRUCTIVE_COMMANDS, DISABLE_EXTENSION_COMMAND, OWNER_AUTH_COMMAND, READ_ONLY_COMMANDS,
    RESTORE_IMAGE_COMMAND, RESTORE_UI_COMMAND, SAFE_MODE_COMMAND, RescueError,
    disable_ui_extension, rescue_check, rescue_destructive, rescue_export, rescue_last_error,
    rescue_list_lkg, rescue_logs, rescue_safe_mode, rescue_safe_mode_off, rescue_status,
    restore_image_lkg, restore_ui_state,
)
from bin import active_guard  # noqa: E402
from core.owner_auth import (  # noqa: E402
    OwnerAuthError, owner_auth_status, setup_owner_auth, verify_owner_auth,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="herness rescue — read-only diagnostics (task-59 slice)")
    parser.add_argument("command", choices=READ_ONLY_COMMANDS + (SAFE_MODE_COMMAND, OWNER_AUTH_COMMAND, RESTORE_UI_COMMAND, RESTORE_IMAGE_COMMAND, DISABLE_EXTENSION_COMMAND) + DESTRUCTIVE_COMMANDS)
    parser.add_argument("--root", default=str(ROOT), help="корень herness (read-only)")
    parser.add_argument("--ui-home", help="дом UI (например %LOCALAPPDATA%\\herness-ui) для проверки state/LKG")
    parser.add_argument("--tail", type=int, default=40)
    parser.add_argument("--file", help="один из известных rescue-логов")
    parser.add_argument("--out", help="куда записать export-diagnostics (обязателен для экспорта)")
    parser.add_argument("--json", action="store_true", help="JSON для status/check/list-lkg")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--on", action="store_true", help="safe-mode: включить флаг UI")
    mode.add_argument("--off", action="store_true", help="safe-mode: снять флаг UI")
    parser.add_argument("--reason", default="", help="safe-mode: причина (редактируется)")
    auth_action = parser.add_mutually_exclusive_group()
    auth_action.add_argument("--setup", action="store_true", help="owner-auth: задать пароль владельца")
    auth_action.add_argument("--verify", action="store_true", help="owner-auth: проверить пароль")
    auth_action.add_argument("--status", action="store_true", help="owner-auth: статус без пароля")
    parser.add_argument("--force", action="store_true", help="owner-auth: заменить существующий пароль")
    parser.add_argument("--passphrase-env", default="HERNESS_OWNER_PASSPHRASE",
                        help="owner-auth: имя env с паролем (не аргумент командной строки)")
    parser.add_argument("--id", help="disable-extension: id UI-модуля")
    args = parser.parse_args(argv)
    try:
        if args.command in DESTRUCTIVE_COMMANDS:
            rescue_destructive(args.command, args.root)
        if args.command == SAFE_MODE_COMMAND:
            if not (args.on or args.off):
                raise RescueError("safe-mode: нужен --on или --off; root не изменён")
            if args.on:
                path = rescue_safe_mode(args.ui_home, True, args.reason)
                print(f"safe-mode включён: {path}; перезапустите UI; root не менялся")
            else:
                passphrase = os.environ.get(args.passphrase_env)
                if passphrase is None and sys.stdin.isatty():
                    passphrase = getpass.getpass("Пароль владельца: ")
                if not passphrase:
                    raise RescueError(
                        f"safe-mode --off: задайте env {args.passphrase_env} (пароль не принимается аргументом)"
                    )
                rescue_safe_mode_off(args.ui_home, passphrase)
                print("safe-mode снят (owner-auth подтверждён); перезапустите UI; root не менялся")
            return 0
        if args.command == OWNER_AUTH_COMMAND:
            if not args.ui_home:
                raise RescueError("owner-auth требует --ui-home <дом UI>")
            if args.setup or args.verify:
                passphrase = os.environ.get(args.passphrase_env)
                if passphrase is None and sys.stdin.isatty():
                    passphrase = getpass.getpass("Пароль владельца: ")
                if not passphrase:
                    raise RescueError(
                        f"owner-auth: задайте env {args.passphrase_env} (пароль не принимается аргументом)"
                    )
                if args.setup:
                    path = setup_owner_auth(args.ui_home, passphrase, force=args.force)
                    print(f"owner-auth настроен: {path}; пароль не сохранён")
                    return 0
                ok = verify_owner_auth(args.ui_home, passphrase)
                print("owner-auth: OK" if ok else "owner-auth: FAIL")
                return 0 if ok else 1
            if args.status:
                status = owner_auth_status(args.ui_home)
                print(json.dumps(status, ensure_ascii=False, indent=2))
                return 0
            raise RescueError("owner-auth: нужен --setup, --verify или --status")
        if args.command == RESTORE_UI_COMMAND:
            if not args.ui_home:
                raise RescueError("restore-ui-state требует --ui-home <дом UI>")
            passphrase = os.environ.get(args.passphrase_env)
            if passphrase is None and sys.stdin.isatty():
                passphrase = getpass.getpass("Пароль владельца: ")
            if not passphrase:
                raise RescueError(
                    f"restore-ui-state: задайте env {args.passphrase_env} (пароль не принимается аргументом)"
                )
            result = restore_ui_state(args.ui_home, passphrase)
            print(
                "UI state восстановлен из state.json.lkg; "
                f"backup: {result['backup'] or '(не было state.json)'}; аудит: {result['audit']}"
            )
            return 0
        if args.command == RESTORE_IMAGE_COMMAND:
            if not args.ui_home:
                raise RescueError("restore-image требует --ui-home <дом UI>")
            reasons = active_guard.detect(Path(args.root))
            if reasons:
                raise RescueError(
                    "restore-image запрещён: активный прогон/pending intake — " + "; ".join(reasons),
                    exit_code=2,
                )
            passphrase = os.environ.get(args.passphrase_env)
            if passphrase is None and sys.stdin.isatty():
                passphrase = getpass.getpass("Пароль владельца: ")
            if not passphrase:
                raise RescueError(
                    f"restore-image: задайте env {args.passphrase_env} (пароль не принимается аргументом)"
                )
            result = restore_image_lkg(args.root, args.ui_home, passphrase)
            print(
                "образ восстановлен из acc.img.lkg; "
                f"backup: {result['backup'] or '(не было acc.img)'}; "
                f"readiness-штамп снят: {result['stamp_removed']}; аудит: {result['audit']}; "
                "закрытый UI + перезапуск/--check --deep"
            )
            return 0
        if args.command == DISABLE_EXTENSION_COMMAND:
            if not args.ui_home:
                raise RescueError("disable-extension требует --ui-home <дом UI>")
            if not args.id:
                raise RescueError("disable-extension: нужен --id <module-id>")
            passphrase = os.environ.get(args.passphrase_env)
            if passphrase is None and sys.stdin.isatty():
                passphrase = getpass.getpass("Пароль владельца: ")
            if not passphrase:
                raise RescueError(
                    f"disable-extension: задайте env {args.passphrase_env} (пароль не принимается аргументом)"
                )
            result = disable_ui_extension(args.ui_home, args.id, passphrase)
            if result.get("changed"):
                print(f"UI-модуль {args.id} выключен; enabled: {result['enabled']}; LKG: {result.get('lkg')}")
            else:
                print(f"UI-модуль {args.id} не изменён: {result.get('reason')}")
            return 0
        if args.command == "status":
            data = rescue_status(args.root, ui_home=args.ui_home)
            if args.json:
                print(json.dumps(data, ensure_ascii=False, indent=2))
            else:
                print(f"root: {data['root']} (read-only)")
                print(f"acc.img: {'есть' if data['image'].get('exists') else 'нет'}; "
                      f"ядро: {'есть' if data['kernel'].get('exists') else 'нет'}")
                print(f"acc.img LKG: {'есть' if data['image_lkg'].get('exists') else 'нет'}")
                print(f"pending intake: {len(data['pending_intake'])}; lock: {data['lock_present']}; "
                      f"LKG: {len(data['lkg'])}")
                ui_state = data.get("ui_state")
                if ui_state:
                    print(f"UI state: {'есть' if ui_state['state'].get('exists') else 'нет'}; "
                          f"UI LKG: {'есть' if ui_state['lkg_available'] else 'нет'}")
                print(f"stream: {data['stream_last']}")
                for limit in data["limits"]:
                    print(f"- {limit}")
        elif args.command == "check":
            data = rescue_check(args.root, ui_home=args.ui_home)
            if args.json:
                print(json.dumps(data, ensure_ascii=False, indent=2))
            else:
                print(f"rescue check: {data['verdict']} (read-only; root не изменён)")
                for item in data["checks"]:
                    mark = "ok" if item["ok"] else ("WARN" if item["severity"] != "blocked" else "BLOCK")
                    print(f"[{mark}] {item['id']}: {item['detail']}")
                for suggestion in data.get("suggestions", []):
                    print(f"- {suggestion.get('symptom', '')}: {suggestion.get('hint', '')}")
            return 0 if data["verdict"] == "ok" else 1
        elif args.command == "logs":
            for item in rescue_logs(args.root, args.tail, args.file):
                print(f"== {item['file']} ==")
                print("\n".join(item["lines"]) if item["lines"] else "(пусто)")
        elif args.command == "last-error":
            hits = rescue_last_error(args.root)
            print(json.dumps(hits, ensure_ascii=False, indent=2))
        elif args.command == "export-diagnostics":
            if not args.out:
                print("FAIL: для export-diagnostics нужен --out <файл>", file=sys.stderr)
                return 2
            target = rescue_export(args.root, args.out, ui_home=args.ui_home)
            print(f"диагностика записана: {target}; root не изменён")
        elif args.command == "list-lkg":
            items = rescue_list_lkg(args.root)
            print(json.dumps(items, ensure_ascii=False, indent=2))
    except RescueError as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return error.exit_code
    except OwnerAuthError as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
