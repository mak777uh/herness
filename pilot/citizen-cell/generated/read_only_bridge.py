#!/usr/bin/env python3
"""Generated read-only bridge for citizen:pilot (T-142).

Читает только policy-bundle.json рядом; никаких записей/shell/сети; не legal advice.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

BUNDLE_PATH = Path(__file__).with_name("policy-bundle.json")


def load_bundle() -> dict:
    return json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))


def decide(subject: str, action: str, resource: str) -> dict:
    bundle = load_bundle()
    if subject != "agent:main":
        return {"decision": "deny", "refusal_codes": ["SUBJECT_NOT_ALLOWED"], "read_only": True}
    if action not in bundle.get("allowed_actions", []):
        code = "NOT-TRANSLATABLE-LIVENESS" if action == "cite" else "ACTION_NOT_ALLOWED"
        return {"decision": "deny", "refusal_codes": [code], "read_only": True}
    if resource not in bundle.get("resources", []):
        return {"decision": "deny", "refusal_codes": ["RESOURCE_NOT_ALLOWED"], "read_only": True}
    return {"decision": "allow", "refusal_codes": [], "read_only": True,
            "policy_digest": bundle.get("policy_digest"),
            "law_stack_digest": (bundle.get("law_stack") or {}).get("law_stack_digest")}


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 4:
        raise SystemExit("usage: read_only_bridge.py SUBJECT ACTION RESOURCE")
    print(json.dumps(decide(sys.argv[1], sys.argv[2], sys.argv[3]), ensure_ascii=False))
