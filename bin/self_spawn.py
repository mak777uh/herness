"""D-92/T-130: owner-gated self-spawn сабагента — host/CLI протокол.

    python bin/self_spawn.py request --parent main --name "Мой сабагент" --ui-home <дом UI>
    python bin/self_spawn.py list --ui-home <дом UI> [--status pending]
    python bin/self_spawn.py approve --request SP-... --ui-home <дом UI>
    python bin/self_spawn.py deny --request SP-... --ui-home <дом UI> [--reason owner_denied]

`request` — только заявка в очередь (state не меняется; агент не пишет state).
`approve`/`deny` требуют owner-auth (env HERNESS_OWNER_PASSPHRASE или getpass, не
аргумент). Только host-брокер после approve создаёт сабагента в state.json
атомарно (LKG-бэкап); runtime-tool/UI-интеграция в этом срезе не подключены —
см. docs/SELF-SPAWN.md и блокер активного образа.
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

from core.self_spawn import (  # noqa: E402
    SelfSpawnError, approve_spawn, deny_spawn, list_requests, request_spawn,
)


def _passphrase(env_name: str) -> str:
    value = os.environ.get(env_name)
    if value is None and sys.stdin.isatty():
        value = getpass.getpass("Пароль владельца: ")
    if not value:
        raise SelfSpawnError(f"задайте env {env_name} (пароль не принимается аргументом)", "owner_auth")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="owner-gated self-spawn сабагента (host protocol)")
    parser.add_argument("command", choices=("request", "approve", "deny", "list"))
    parser.add_argument("--ui-home", required=True)
    parser.add_argument("--parent", default="main")
    parser.add_argument("--name")
    parser.add_argument("--request", dest="request_id")
    parser.add_argument("--requester", default="agent-main")
    parser.add_argument("--trace-id", default=None)
    parser.add_argument("--reason", default="owner_denied")
    parser.add_argument("--status", default=None)
    parser.add_argument("--passphrase-env", default="HERNESS_OWNER_PASSPHRASE")
    args = parser.parse_args(argv)
    try:
        if args.command == "request":
            if not args.name:
                raise SelfSpawnError("request требует --name", "invalid_name")
            result = request_spawn(args.ui_home, args.parent, args.name,
                                   requester=args.requester, trace_id=args.trace_id)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.command == "list":
            print(json.dumps(list_requests(args.ui_home, args.status), ensure_ascii=False, indent=2))
            return 0
        if not args.request_id:
            raise SelfSpawnError(f"{args.command} требует --request <id>", "not_found")
        passphrase = _passphrase(args.passphrase_env)
        if args.command == "approve":
            result = approve_spawn(args.ui_home, args.request_id, passphrase)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            result = deny_spawn(args.ui_home, args.request_id, passphrase, args.reason)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except SelfSpawnError as error:
        print(f"REFUSED: {error} [{error.code}]", file=sys.stderr)
        return 2
    except (OSError, ValueError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
