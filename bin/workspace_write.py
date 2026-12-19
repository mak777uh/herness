"""T-428 P0 file-write R0 CLI wrapper (bin name avoids reserved STUCK_GUARD name file_write.py).

    python bin/workspace_write.py --workspace W --anchor A create  --path notes/a.md --content "..." [--dry-run] [--json]
    python bin/workspace_write.py --workspace W --anchor A write   --path notes/a.md --content "..." --base-hash sha256:<hex> [--dry-run]
    python bin/workspace_write.py --workspace W --anchor A patch   --path notes/a.md --base-hash sha256:<hex> --hunks '[...]' [--dry-run]
    python bin/workspace_write.py --workspace W --anchor A snapshot --path notes/a.md [--op-id snap1]
    python bin/workspace_write.py --workspace W --anchor A rollback --snap-id snap1 [--expect sha256:<hex>] [--dry-run]
    python bin/workspace_write.py refusals

Anchor (snapshot store) обязан лежать ВНЕ workspace. Код возврата: 0 — ok, 1 — типизированный отказ
(JSON с error.code в REFUSAL_CODES). Оболочка/сеть не используются.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.workspace_write import main  # noqa: E402

if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "refusals":
        from core.workspace_write import REFUSAL_CODES
        import json
        print(json.dumps({"ok": True, "refusal_codes": list(REFUSAL_CODES)}, ensure_ascii=False))
        sys.exit(0)
    sys.exit(main())
