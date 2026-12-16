#!/usr/bin/env python3
"""Generated tests for read-only bridge (T-142); temp/read-only."""
from read_only_bridge import decide

CASES = [
    (("agent:main", "read", "archive:citizen"), "allow", []),
    (("agent:main", "search", "archive:citizen"), "allow", []),
    (("agent:main", "write", "archive:citizen"), "deny", ["ACTION_NOT_ALLOWED"]),
    (("agent:main", "cite", "archive:citizen"), "deny", ["NOT-TRANSLATABLE-LIVENESS"]),
    (("agent:main", "read", "archive:other"), "deny", ["RESOURCE_NOT_ALLOWED"]),
    (("agent:other", "read", "archive:citizen"), "deny", ["SUBJECT_NOT_ALLOWED"]),
]
failed = 0
for (subject, action, resource), decision, codes in CASES:
    got = decide(subject, action, resource)
    ok = got.get("decision") == decision and got.get("refusal_codes") == codes and got.get("read_only") is True
    print(("ok " if ok else "FAIL ") + f"{subject} {action} {resource} -> {got.get('decision')}")
    failed += 0 if ok else 1
print(f"T-142 generated bridge: {len(CASES) - failed}/{len(CASES)} ok")
raise SystemExit(0 if failed == 0 else 1)
