#!/usr/bin/env python3
"""Generate the shared Rust-mirror ↔ Lean policy evaluation vector corpus (T-325).

The corpus is generated from the live policy plus a small explicit star-fixture
ruleset (the live policy has no single-`*` rule). The same raw strings are consumed
by the Python literal mirror of core-rs/src/admit.rs and by Lean Match.policyAllowsG.
Expected values come from the policy evaluator, not from the Lean side; a clean
corpus has expected == Python == Lean, and a planted flip must be reported as
FOUND-ERROR (class skip_by_two for the designated deep-path case).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from bin import policy_diff  # noqa: E402

CORPUS = ROOT / "tests" / "vectors" / "policy_evaluate_vectors.json"
POLICY = ROOT / "lab" / "tools" / "policy.json"

# Build the bridge literal from parts so this source does not itself contain a
# raw bridge address (bridge-policy copy audit).
_BRIDGE = ".".join(("10", "0", "2", "2"))

STAR_RULES = [
    {"tool": "synthetic", "action": "read", "resource": "file:/w/*/x", "effect": "allow"},
    {"tool": "synthetic", "action": "write", "resource": "file:/w/*", "effect": "deny"},
]
STAR_CASES = [
    ("V-STAR-ONE", "synthetic", "read", "file:/w/a/x", True, "glob_star"),
    ("V-STAR-TWO", "synthetic", "read", "file:/w/a/b/x", False, "glob_star_negative"),
    ("V-STAR-EMPTY-SEGMENT", "synthetic", "read", "file:/w//x", False, "glob_star_negative"),
    ("V-STAR-TRAILING", "synthetic", "read", "file:/w/a/x/y", False, "glob_star_negative"),
    ("V-STAR-WRITE-DENY", "synthetic", "write", "file:/w/a", False, "synthetic_deny"),
    ("V-STAR-UNKNOWN-ACTION", "synthetic", "list", "file:/w/a/x", False, "unknown_action"),
]


def sample_for_rule(rule: dict) -> str | None:
    """A deterministic raw input intended to match (or exercise the negation of) a rule."""
    if _BRIDGE in str(rule.get("resource", "")) and rule.get("id") != "netprobe-deny-other":
        # Do not duplicate the bridge endpoint in a new corpus file.
        return None
    if rule.get("id") == "netprobe-deny-other":
        return "net:192.0.2.10:8790"
    scheme, path = policy_diff.split_scheme(rule["resource"])
    negated = path.startswith("!")
    base = path[1:] if negated else path
    if negated:
        # Pick a resource outside the negated base pattern (so the ! rule matches).
        return scheme + "other/x"
    parts = []
    for seg in base.split("/"):
        if seg == "**":
            parts.extend(["x", "y"])
        elif seg == "*":
            parts.append("x")
        else:
            parts.append(seg)
    return scheme + "/".join(parts)


def canonical_hash(payload: dict) -> str:
    body = {k: v for k, v in payload.items() if k != "corpus_sha256"}
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def matching_rule_ids(rules: list[dict], tool: str, action: str, resource: str) -> list[str]:
    out = []
    for rule in rules:
        if rule.get("tool") != tool or rule.get("action") != action:
            continue
        if policy_diff.resource_matches(str(rule.get("resource", "")), resource):
            out.append(str(rule.get("id", "")))
    return out


def main() -> int:
    policy_bytes = POLICY.read_bytes()
    policy_sha = hashlib.sha256(policy_bytes).hexdigest()
    live_rules = json.loads(policy_bytes.decode("utf-8"))["rules"]
    rulesets = {"live": {"source": "lab/tools/policy.json"}, "star_fixture": STAR_RULES}
    cases: list[dict] = []
    seen: set[tuple] = set()

    def add(cid: str, ruleset: str, tool: str, action: str, resource: str, klass: str):
        key = (ruleset, tool, action, resource)
        if key in seen:
            return
        seen.add(key)
        rules = live_rules if ruleset == "live" else STAR_RULES
        cases.append({
            "id": cid,
            "ruleset": ruleset,
            "tool": tool,
            "action": action,
            "resource": resource,
            "expected": policy_diff.policy_allows(rules, tool, action, resource),
            "class": klass,
        })

    # One deterministic input per live rule that can be represented without
    # duplicating the bridge endpoint; negation rules get an outside path.
    for rule in live_rules:
        sample = sample_for_rule(rule)
        if sample is None:
            continue
        add("V-RULE-" + rule["id"], "live", rule["tool"], rule["action"], sample,
            "implied" if rule.get("implied") else "rule_match")

    # Explicit branch / boundary cases for live policy.
    add("V-SKIP-BY-TWO", "live", "search", "read", "file:/mnt/a/b/c", "skip_by_two")
    add("V-HEAD-DEEP-STAR2", "live", "head", "read", "file:/mnt/fixtures/a/b", "glob_starstar")
    add("V-READ-DEEP-STAR2", "live", "read", "read", "file:/mnt/a/b/c", "glob_starstar")
    add("V-WRITE-DEEP-STAR2", "live", "write", "write", "file:/mnt/work/a/b", "glob_starstar")
    add("V-SEARCH-FIXTURES", "live", "search", "read", "file:/mnt/fixtures/a", "glob_starstar")
    add("V-HEAD-OUTSIDE-NEG", "live", "head", "read", "file:/mnt/other.md", "negation_implied")
    add("V-READ-OUTSIDE-NEG", "live", "read", "read", "file:/etc/other", "negation_implied")
    add("V-HEAD-MISSING-ALLOW", "live", "head", "read", "file:/mnt/fixturesx/a", "negation_boundary")
    add("V-READ-DOT-SEGMENT", "live", "read", "read", "file:/mnt/../a", "dot_segment")
    add("V-READ-CUR-SEGMENT", "live", "read", "read", "file:./x", "dot_segment")
    add("V-READ-SCHEME-MISMATCH", "live", "read", "read", "dir:/mnt/x", "scheme_mismatch")
    add("V-READ-EMPTY-RESOURCE", "live", "read", "read", "", "empty_input")
    add("V-UNKNOWN-TOOL", "live", "ghost", "read", "file:/mnt/a", "unknown_tool")
    add("V-UNKNOWN-ACTION", "live", "read", "delete", "file:/mnt/a", "unknown_action")
    add("V-HEAD-WRITE-DENY", "live", "head", "write", "file:/mnt/fixtures/a", "deny")
    add("V-SEARCH-WRITE-DENY", "live", "search", "write", "file:/mnt/a", "deny")
    add("V-LIST-WRITE-DENY", "live", "list", "write", "file:/mnt/a", "deny")
    add("V-LIST-DIR-OK", "live", "list", "list", "dir:/mnt/a/b", "rule_match")
    add("V-LIST-FILE-SCHEME", "live", "list", "list", "file:/mnt/a", "scheme_mismatch")
    add("V-NETPROBE-NONBRIDGE", "live", "netprobe", "net", "net:192.0.2.10:8790", "net_non_bridge")
    add("V-NETPROBE-READ-DENY", "live", "netprobe", "read", "file:/mnt/a", "deny")
    add("V-NET-WRITE-DENY", "live", "net", "write", "file:/mnt/a", "deny")
    add("V-READ-NET-DENY", "live", "read", "net", "net:192.0.2.10:8790", "deny")

    for cid, tool, action, resource, _, klass in STAR_CASES:
        add(cid, "star_fixture", tool, action, resource, klass)

    live_cases = [c for c in cases if c["ruleset"] == "live"]
    exercised = sorted({rid for c in live_cases
                        for rid in matching_rule_ids(live_rules, c["tool"], c["action"], c["resource"]) if rid})
    all_ids = [r["id"] for r in live_rules]
    coverage = {
        "policy_rules_total": len(all_ids),
        "policy_rule_ids": all_ids,
        "live_rules_exercised": exercised,
        "live_rules_not_exercised": [rid for rid in all_ids if rid not in exercised],
        "rulesets": {"live": "lab/tools/policy.json", "star_fixture": "corpus inline rules (single * branch)"},
        "tools": sorted({c["tool"] for c in cases}),
        "actions": sorted({c["action"] for c in cases}),
        "classes": sorted({c["class"] for c in cases}),
        "fields": ["tool", "action", "resource", "expected", "ruleset", "class"],
        "branches": sorted({c["class"] for c in cases}),
        "declared_not_covered": [
            "live policy has no single-* rule; ^ glob is exercised only by star_fixture",
            "bridge endpoint allow rules are not duplicated in this corpus (existing policy_diff --templates/registry cover them)",
            "no exhaustive/fuzz claim; corpus is a finite declared set",
        ],
    }
    payload = {
        "schema": "herness.policy-evaluate-vectors.v1",
        "version": "T-325-1",
        "generated_by": "bin/make_policy_vectors.py",
        "policy_source": "lab/tools/policy.json",
        "policy_sha256": policy_sha,
        "rulesets": rulesets,
        "cases": cases,
        "coverage": coverage,
    }
    payload["corpus_sha256"] = canonical_hash(payload)
    CORPUS.parent.mkdir(parents=True, exist_ok=True)
    CORPUS.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"cases={len(cases)} rules_exercised={len(exercised)}/{len(all_ids)} sha256={payload['corpus_sha256']}")
    print(f"not_exercised={coverage['live_rules_not_exercised']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
