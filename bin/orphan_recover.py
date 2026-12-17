#!/usr/bin/env python3
"""T-280 / BUG-014: host-side orphan recovery CLI.

Dry-run by default; --apply restores delivery/history from the executed journal
or writes an honest UNKNOWN, moves the orphan intake to intake/done, and appends
one ledger line. No model/LLM call; no active/live worker is touched.

    python bin/orphan_recover.py --root <herness-root>
    python bin/orphan_recover.py --root <herness-root> --apply
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.orphan_recovery import main_cli  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main_cli())
