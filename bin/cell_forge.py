"""D-92/task-43 slice 1: cell forge — манифест + owner-approval registry.

    python bin/cell_forge.py validate --spec cell.json
    python bin/cell_forge.py propose  --spec cell.json --ui-home <дом UI>
    python bin/cell_forge.py approve  --id <id> --ui-home <дом UI>
    python bin/cell_forge.py revoke   --id <id> --ui-home <дом UI>
    python bin/cell_forge.py list     --ui-home <дом UI>
    python bin/cell_forge.py run      --id <id> --input <файл|каталог> --ui-home <дом UI> [--query Q] [--timeout 10]

Slice 2: run исполняет ТОЛЬКО одобренную read-only ячейку в temp-песочнице
(read/list/search по копии входа; write/shell/network запрещены и проверяются;
timeout/max_calls/audit/очистка). UI-интеграции/LLM/сети/записи нет.
Пароль владельца — env HERNESS_OWNER_PASSPHRASE или getpass, не аргумент.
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

from core.cell_forge import (  # noqa: E402
    CellForgeError, approve_cell, list_cells, propose_cell, revoke_cell, run_cell,
    validate_cell_spec,
)


def _passphrase(env_name: str) -> str:
    value = os.environ.get(env_name)
    if value is None and sys.stdin.isatty():
        value = getpass.getpass("Пароль владельца: ")
    if not value:
        raise CellForgeError(f"задайте env {env_name} (пароль не принимается аргументом)")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="cell forge: spec/approval + read-only sandbox run (slice 2)")
    parser.add_argument("command", choices=("validate", "propose", "approve", "revoke", "list", "run"))
    parser.add_argument("--spec", help="JSON-манифест ячейки")
    parser.add_argument("--id", help="id ячейки")
    parser.add_argument("--ui-home", help="дом UI (для registry/owner-auth)")
    parser.add_argument("--input", help="вход run: файл или каталог (копируется в temp)")
    parser.add_argument("--query", default="", help="query для search (опционально)")
    parser.add_argument("--timeout", type=float, default=10.0, help="timeout run в секундах (0..60)")
    parser.add_argument("--passphrase-env", default="HERNESS_OWNER_PASSPHRASE")
    args = parser.parse_args(argv)
    try:
        if args.command in ("validate", "propose"):
            if not args.spec:
                raise CellForgeError("нужен --spec <file.json>")
            spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
            validate_cell_spec(spec)
            if args.command == "validate":
                print(f"валиден: {spec['id']}@{spec['version']} (read-only, max_calls={spec['budget']['max_calls']})")
                return 0
            if not args.ui_home:
                raise CellForgeError("propose требует --ui-home")
            path = propose_cell(args.ui_home, spec)
            print(f"предложение записано: {path}; ждёт owner-approve; исполнения нет")
            return 0
        if args.command in ("approve", "revoke"):
            if not args.id:
                raise CellForgeError("нужен --id <id>")
            if not args.ui_home:
                raise CellForgeError(f"{args.command} требует --ui-home")
            passphrase = _passphrase(args.passphrase_env)
            if args.command == "approve":
                path = approve_cell(args.ui_home, args.id, passphrase)
                print(f"ячейка одобрена владельцем: {path}; исполнения/UI-регистрации нет")
            else:
                path = revoke_cell(args.ui_home, args.id, passphrase)
                print(f"ячейка отозвана: {path}")
            return 0
        if args.command == "run":
            if not args.id or not args.ui_home or not args.input:
                raise CellForgeError("run требует --id, --input и --ui-home")
            result = run_cell(args.ui_home, args.id, args.input, query=args.query,
                              timeout=args.timeout)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            mapping = {"ok": 0, "timeout": 3, "budget_exhausted": 4, "denied": 5, "error": 1}
            return mapping.get(result.get("status"), 1)
        if not args.ui_home:
            raise CellForgeError("list требует --ui-home")
        print(json.dumps(list_cells(args.ui_home), ensure_ascii=False, indent=2))
        return 0
    except CellForgeError as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
