"""visible lease — gate for real (SendInput) actions on the visible desktop.

Lease file format (lab/demo/visible_lease.json):
{
  "owner_msg": "<exact owner message granting handover>",
  "ts": <epoch when granted>,
  "expires_ts": <epoch expiry>,
  "scope": ["hwnd or title substring", ...],
  "panic": true
}
"""
import json, time
from pathlib import Path

LEASE_PATH_DEFAULT = Path("lab/demo/visible_lease.json")


def read_lease(path=LEASE_PATH_DEFAULT):
    p = Path(path)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def validate_lease(lease, now=None):
    """Return (ok, reason)."""
    if not isinstance(lease, dict):
        return False, "no-lease"
    now = time.time() if now is None else now
    if not lease.get("owner_msg"):
        return False, "no-owner-msg"
    exp = lease.get("expires_ts")
    if exp is None or now > float(exp):
        return False, "expired"
    if not lease.get("panic", False):
        return False, "no-panic"
    scope = lease.get("scope")
    if not isinstance(scope, list) or not scope:
        return False, "empty-scope"
    return True, "ok"


def in_scope(lease, target):
    """target: hwnd int or title substring. Returns bool."""
    if not lease:
        return False
    s = str(target).lower()
    for item in lease.get("scope", []):
        item = str(item).lower()
        if item == s or item in s or s in item:
            return True
    return False
