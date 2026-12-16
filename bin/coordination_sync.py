"""D-92/T-150: CLI координационной папки herness ↔ GAS/GOS/GUS (первое приближение).

    python bin/coordination_sync.py --root C:\\111\\herness --lab C:\\111\\herness-lab
    python bin/coordination_sync.py --json

Читает новые файлы coordination/inbox/, пишет lab/coordination/state.json и
lab/ops/COORDINATION.md. Не исполняет содержимое, не отвечает и не создаёт задачи.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DEFAULT = Path(__file__).resolve().parents[1]
if str(ROOT_DEFAULT) not in sys.path:
    sys.path.insert(0, str(ROOT_DEFAULT))

from core.coordination import sync  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="coordination inbox sync (read-only content)")
    parser.add_argument("--root", default=str(ROOT_DEFAULT))
    parser.add_argument("--lab", default=str(ROOT_DEFAULT.parent / "herness-lab"))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--no-write", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = sync(root=args.root, lab=args.lab, write=not args.no_write)
    except (OSError, ValueError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            f"coordination: inbox {result['total']} · new {len(result['new'])} · "
            f"changed {len(result['changed'])} · warnings {len(result['warnings'])}"
        )
        for item in result["new"]:
            print(f"- new {item['path']}: {item['subject']}")
        for warning in result["warnings"]:
            print(f"- warning: {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
