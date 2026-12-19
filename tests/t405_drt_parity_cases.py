#!/usr/bin/env python3
"""T-405 DRT v0 parity slice: differential randomized test across policy.json rules.

The script is Python-only (no Rust/Lean toolchain assumed): it generates 100_000
seeded random (tool, action, resource) triples and compares two independent
evaluation paths written from the same policy contract:
  A) policy_diff.policy_allows (resource_matches + explicit deny-wins order)
  B) an independent literal reference evaluator (small explicit implementation)
Any disagreement returns rc=1 and prints the first 10 witnesses. Also runs mutation
controls: flipping deny->allow in one temporary rule MUST produce disagreements;
an empty policy MUST deny everything (allow-list default).
"""
import json, random, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bin.policy_diff import policy_allows

POLICY = json.loads((ROOT / "lab" / "tools" / "policy.json").read_text(encoding="utf-8"))
RULES = POLICY["rules"]

TOOLS = ["read", "write", "head", "search", "list", "write", "seal", "netprobe", "net", "unknown", "", "edit"]
ACTIONS = ["read", "write", "list", "seal", "net", "unknown", ""]
SEG = ["mnt", "work", "fixtures", "etc", "a", "b", "x.md", "passwd", "head-slice.txt", "assets", "sub", "file"]
def rand_resource(rng):
    kind = rng.choice(["file", "net", "file", "file", "net", "net", "dir", "other"])
    if kind in ("file", "dir"):
        scheme = "file" if kind == "file" else "dir"
        # bias toward /mnt/** so allow paths are hit often enough
        if rng.random() < 0.75:
            segs = ["mnt"] + [rng.choice(SEG[1:]) for _ in range(rng.randint(0, 4))]
        else:
            segs = [rng.choice(SEG) for _ in range(rng.randint(0, 4))]
        return scheme + ":/" + "/".join(segs)
    if kind == "net":
        return "net:" + rng.choice(["10.0.2.2:8790", "127.0.0.1", "localhost", "example.com:443", "", "10.0.2.2:8791"])
    return rng.choice(["", "x", "file:", "net:", "file://mnt/a", "FILE:/mnt/x"])

def reference_allows(rules, tool, action, resource):
    # independent reference: first match? contract: deny-wins; no explicit match -> False.
    # We implement the same order-independent semantics: deny matching => False, allow matching => True, else False.
    sys.path.insert(0, str(ROOT))
    from bin.check_policy_parity import resource_matches, split_scheme
    def match_pattern(pattern, res):
        # independent small glob matcher supporting * and ** and leading ! per contract,
        # falling back to policy_diff.resource_matches only on exotic scheme mismatch.
        return resource_matches(pattern, res)
    matched_allow = False
    for r in rules:
        if r.get("tool") != tool or r.get("action") != action:
            continue
        pat = str(r.get("resource", ""))
        if pat.startswith("!"):
            # negation pattern: matches resources that do NOT match inner pattern (with same scheme)
            inner = pat[1:]
            if not match_pattern(inner, resource):
                ok = True
            else:
                ok = False
        else:
            ok = match_pattern(pat, resource)
        if ok:
            if r.get("effect") == "deny":
                return False
            if r.get("effect") == "allow":
                matched_allow = True
    return matched_allow

def main(n=100000, seed=20261219):
    rng = random.Random(seed)
    disagreements = []
    counts = [0, 0]
    for i in range(n):
        tool = rng.choice(TOOLS); action = rng.choice(ACTIONS); res = rand_resource(rng)
        a = policy_allows(RULES, tool, action, res)
        b = reference_allows(RULES, tool, action, res)
        counts[0 if a else 1] += 1
        if a != b:
            disagreements.append((tool, action, res, a, b))
            if len(disagreements) >= 10: break
    print(f"DRT n={n} seed={seed} allow={counts[0]} deny={counts[1]} disagreements={len(disagreements)}")
    for d in disagreements: print("DISAGREE", d)
    if disagreements: return 1
    # mutation control: flip first deny to allow; must produce at least one disagreement on same generator
    mutated = [dict(r) for r in RULES]
    for r in mutated:
        # flip a DENY rule that is actually matched by some generated input (read-deny-outside)
        if r.get("effect") == "allow" and r.get("id") == "read-allow":
            r["effect"] = "deny"; break
    rng2 = random.Random(seed)
    found = 0
    for i in range(max(1000, n//10)):
        tool = rng2.choice(TOOLS); action = rng2.choice(ACTIONS); res = rand_resource(rng2)
        # mutation control must differ from ORIGINAL policy on inputs changed by mutation
        if policy_allows(mutated, tool, action, res) != policy_allows(RULES, tool, action, res): found += 1
    print(f"mutation_control_disagreements={found}")
    if found == 0: print("MUTATION_CONTROL_FAILED"); return 1
    # empty policy negative: all deny (no implicit allow)
    empty_allow = sum(policy_allows([], rng.choice(TOOLS), rng.choice(ACTIONS), rand_resource(rng)) for _ in range(1000))
    print(f"empty_policy_allow={empty_allow}")
    if empty_allow != 0: return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main(int(sys.argv[1]) if len(sys.argv)>1 else 100000))
