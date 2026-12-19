"""T-395: explicit owner-approved isolated-profile CDP helper.

No personal browser profile is copied.  Requires HERNESS_BROWSER_ALLOW_CDP=1
and an explicit fresh HERNESS_BROWSER_ISOLATED_PROFILE under the temp root.
Normal agent tool sets do not call this helper.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import net_security  # noqa: E402

CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
PORT = 9222


def main() -> int:
    if not net_security.browser_cdp_enabled():
        print("refused: explicit CDP opt-in required (HERNESS_BROWSER_ALLOW_CDP=1)", file=sys.stderr)
        return 2
    raw_profile = os.environ.get(net_security.ISOLATED_PROFILE_ENV)
    if not raw_profile:
        print("refused: owner-approved isolated temp profile required; personal profile never copied",
              file=sys.stderr)
        return 2
    try:
        profile = net_security.validate_isolated_profile(raw_profile)
    except net_security.NetSecurityError as error:
        print(f"refused: {error.code}: {error.message}", file=sys.stderr)
        return 2
    if not CHROME.exists():
        print("refused: Chrome executable not found", file=sys.stderr)
        return 2
    profile.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen([
        str(CHROME), f"--remote-debugging-port={PORT}",
        f"--user-data-dir={profile}", "--no-first-run",
        "--no-default-browser-check", "about:blank",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.0)
    print("chrome launched with explicit isolated profile, pid", proc.pid)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
