"""Test-only path bootstrap for T-429 (no network, no repo state)."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "bin"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from herness_search import wsr0 as ws  # noqa: E402,F401
