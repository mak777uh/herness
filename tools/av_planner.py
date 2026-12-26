"""av_planner — two-level planner contract (T5.1). Stub contract only."""
from __future__ import annotations
import json, sys
from pathlib import Path

ACTION_SCHEMA = {
    "intent": "click|fill|toggle|select|key|scroll|expand|collapse|focus|wait|done|unknown",
    "target": {"aid": None, "name": None, "role": None, "sel": None, "x": None, "y": None},
    "value": None,
    "via": "auto|uia|cdp",
    "expect": {"contains": None, "revision_change": None, "value_equals": None},
    "budget_note": None,
}

MAX_STEPS = 12

def validate_action(obj):
    if not isinstance(obj, dict):
        return False, "not-dict"
    if obj.get("intent") not in {"click","fill","toggle","select","key","scroll","expand","collapse","focus","wait","done","unknown"}:
        return False, "bad-intent"
    return True, "ok"

if __name__ == "__main__":
    print(json.dumps({"schema": ACTION_SCHEMA, "max_steps": MAX_STEPS}, ensure_ascii=False))
