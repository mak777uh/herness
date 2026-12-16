"""T-235: watchdog CLI (хост/супервизор; не агент).

    python bin/watchdog.py status --ui-home <дом UI> [--state-file <защищённый путь>]
    python bin/watchdog.py record --ui-home <дом UI> --result ok|fail [--reason ...]
    python bin/watchdog.py check  --ui-home <дом UI> --health-cmd "<команда>" [--timeout 20]
    python bin/watchdog.py reset  --ui-home <дом UI>   # owner-auth (env/getpass)

Watchdog не перезапускает комнату/UI/модель. После N неуспехов подряд в окне
поднимает safe-mode и пишет счётчик/причину; safe-mode не снимается автоматически.
`check` запускает health-команду, заданную владельцем/супервизором (не агентом);
вывод команды не логируется. Состояние по умолчанию ui-home/data/watchdog.json;
`--state-file` позволяет вынести счётчик в защищённый каталог.
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.rescue import RescueError  # noqa: E402
from core.watchdog import record_health, reset_watchdog, watchdog_status  # noqa: E402


def _print_status(data: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    print(f"watchdog: failures={data['failures']}/{data['fail_threshold']} triggered={data['triggered']} "
          f"safe_mode={data['safe_mode']['enabled']} auto_restart={data['auto_restart']}")
    if data.get("triggered_at"):
        print(f"triggered_at: {data['triggered_at']}; {data.get('last_reason') or ''}")
    if data.get("last_ok_at"):
        print(f"last_ok: {data['last_ok_at']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="herness watchdog (T-235)")
    parser.add_argument("command", choices=("status", "record", "check", "reset"))
    parser.add_argument("--ui-home", required=True)
    parser.add_argument("--state-file", default=None)
    parser.add_argument("--result", choices=("ok", "fail"))
    parser.add_argument("--reason", default="")
    parser.add_argument("--threshold", type=int, default=None)
    parser.add_argument("--window-seconds", type=int, default=None)
    parser.add_argument("--cooldown-seconds", type=int, default=None)
    parser.add_argument("--health-cmd", default=None,
                        help="команда health-проверки (задаёт владелец/супервизор; не агент)")
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument("--passphrase-env", default="HERNESS_OWNER_PASSPHRASE")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "status":
            _print_status(watchdog_status(args.ui_home, args.state_file), args.json)
            return 0
        if args.command == "record":
            if args.result not in ("ok", "fail"):
                raise RescueError("watchdog record: нужен --result ok|fail")
            data = record_health(
                args.ui_home, args.result == "ok", reason=args.reason,
                state_file=args.state_file, fail_threshold=args.threshold,
                window_seconds=args.window_seconds, cooldown_seconds=args.cooldown_seconds,
            )
            _print_status(data, args.json)
            return 0
        if args.command == "check":
            if not args.health_cmd:
                raise RescueError("watchdog check: нужен --health-cmd (задаёт владелец/супервизор)")
            ok = False
            reason = ""
            try:
                proc = subprocess.run(args.health_cmd, shell=True, capture_output=True,
                                      text=True, encoding="utf-8", errors="replace",
                                      timeout=max(0.1, args.timeout))
                ok = proc.returncode == 0
                reason = f"health-cmd rc={proc.returncode}" if not ok else ""
            except subprocess.TimeoutExpired:
                reason = f"health-cmd timeout {args.timeout}s"
            except OSError as error:
                reason = f"health-cmd error: {type(error).__name__}"
            data = record_health(
                args.ui_home, ok, reason=reason, state_file=args.state_file,
                fail_threshold=args.threshold, window_seconds=args.window_seconds,
                cooldown_seconds=args.cooldown_seconds,
            )
            _print_status(data, args.json)
            return 0
        if args.command == "reset":
            passphrase = os.environ.get(args.passphrase_env)
            if passphrase is None and sys.stdin.isatty():
                passphrase = getpass.getpass("Пароль владельца: ")
            if not passphrase:
                raise RescueError(
                    f"watchdog reset: задайте env {args.passphrase_env} (пароль не принимается аргументом)",
                    exit_code=2,
                )
            data = reset_watchdog(args.ui_home, passphrase, state_file=args.state_file)
            _print_status(data, args.json)
            return 0
    except RescueError as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return error.exit_code
    except OSError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
