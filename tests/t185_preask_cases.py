"""T-185: room_ui in-process fresh-stamp token for warm accept-run."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import build_room, room_ui  # noqa: E402

CASES = []


def check(name, ok):
    CASES.append((name, bool(ok)))


def main() -> int:
    base = os.environ.copy()
    try:
        os.environ.pop("HERNESS_WARM_PRESTART", None)
        os.environ.pop("HS_COLD", None)
        with mock.patch.object(build_room, "stamp_fresh", return_value=True):
            check("fresh stamp + warm enabled → token allowed", room_ui._warm_preflight_ok() is True)
        with mock.patch.object(build_room, "stamp_fresh", return_value=False):
            check("stale/missing stamp → no token (accept-run preflight stays)", room_ui._warm_preflight_ok() is False)
        with mock.patch.object(build_room, "stamp_fresh", return_value=True):
            os.environ["HS_COLD"] = "1"
            check("HS_COLD=1 → no token", room_ui._warm_preflight_ok() is False)
            os.environ.pop("HS_COLD", None)
            os.environ["HERNESS_WARM_PRESTART"] = "0"
            check("HERNESS_WARM_PRESTART=0 → no token", room_ui._warm_preflight_ok() is False)
            os.environ.pop("HERNESS_WARM_PRESTART", None)
        with mock.patch.object(build_room, "stamp_fresh", side_effect=OSError("boom")):
            check("stamp check error → no token, fail-safe", room_ui._warm_preflight_ok() is False)
    finally:
        os.environ.clear(); os.environ.update(base)
    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"T-185 pre-ask: {len(CASES) - failed}/{len(CASES)} ok")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
