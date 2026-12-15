# 37 — Refusal codes

The verifier's visible surface is refusal. Four of five round-7 reviewers converged on a small, stable,
machine-actionable taxonomy; this file is the merged result. It is designed so an agent can act on a refusal
without guessing, and so it cannot be talked into a weaker reading.

## The codes

The heading said "six" until LexSpec counted seventeen rows in a note of 2026-10-28. The table is the
contract; a number in a heading is decoration that drifts. There are thirty-four, and
`lab/check-refusal-codes.py` recomputes that number and fails when a tool emits a code the table does not
define. A code that exists in the tools and not here is a refusal nobody was told how to act on.

| code | meaning | what the agent can do | auto-fixable |
|---|---|---|---|
| `MISSING_EVIDENCE` | a required artifact, test or trace is absent, or a digest does not match | obtain or produce the named evidence | yes, if the source is reachable |
| `CLAIM_EXCEEDS_EVIDENCE` | the claimed level is stronger than the evidence supports | lower the claim, or supply the missing obligations | yes |
| `UNKNOWN_OR_UNBOUND_PATH` | a path is referenced that is absent from the obligation manifest, or its status is unset | investigate the path; it may **not** be excluded without evidence | partially |
| `REPORT_BUNDLE_INCONSISTENT` | report and bundle disagree on version, digest, boundary or level | regenerate the derived document from the source | yes, if the cause is mechanical |
| `POLICY_CEILING_EXCEEDED` | exclusions, outside-paths or residual risk exceed the policy ceiling | nothing autonomous — needs a scope change or a human decision | **no** |
| `E_NO_INDEPENDENT_CLOSURE` | there is no obligation manifest from a source outside the analysing agent | supply one, or accept the capped verdict | **no** |
| `EVIDENCE_TIER_UNSUPPORTED` | the claim declares an evidence tier the inventory cannot support | lower the tier or record the foreign validation | **no** |
| `SIGNATURE_ROLE_UNKNOWN` | a signature claims a role the policy does not define | use a defined role | **no** |
| `LIABILITY_NOT_A_ROLE` | a contract was declared as a signature role | record it as an external reference, not a signature | **no** |
| `RISK_ACCEPTANCE_INCOMPLETE` | an acceptance lacks scope, expiry or residual-risk codes | complete it or remove it | **no** |
| `SEPARATION_OF_DUTIES_VIOLATED` | one key signed both the verdict and the acceptance | use different keys for different acts | **no** |
| `EXCLUSION_REASON_CONTRADICTION` | an exclusion reason cannot hold for this path (e.g. `DATA_NOT_SENSITIVE` on a money path) | use a reason whose preconditions the path can satisfy | **no** |
| `EXCLUSION_REASON_UNKNOWN` | the reason code does not exist in the policy | use a known code | **no** |
| `AMBIGUOUS_ATTRIBUTION` | a call name matches more than one function, so the path cannot be placed in or out of the core | resolve by signature or oid, or leave the path outside | **no** |
| `UNENUMERABLE_PATH` | an action was observed that no enumerated path explains | extend the sources; the denominator is known to be incomplete | **no** |
| `POLICY_UNTRUSTED` | the policy, or the key that signed it, is not in the trusted set | obtain a trusted policy | **no** |
| `TARGET_MISMATCH` | the bundle's `claim.target_lock.commit` is not the target the caller named | look at the commit under review, or re-issue the bundle against it | **no** — the artifact is about another target |
| `ADDRESS_MISMATCH` | the bundle's address is not the artifact the caller pinned | verify the artifact that was reviewed, or re-anchor the expectation | **no** |
| `ACCEPTANCE_EXPIRED` | the caller named the date they rely on (`--as-of`) and the acceptance's `valid_until` is earlier | ask the accepting party to renew, or accept the risk again | **no** |
| `UNDERCOUNTED_DENOMINATOR` | the verifier re-enumerated the target and found paths the inventory omits | extend the inventory from the stronger enumerator; the claimant's denominator is not the denominator | partially — re-run with the tool's enumeration |
| `RECOUNT_UNAVAILABLE` | `--recount` was asked for and the enumerator produced no inventory | fix the enumerator input, or drop the flag and accept the claimant's denominator on the record | yes, if the source is readable |
| `COVERAGE_BASIS_TOO_SMALL` | the inventory has fewer paths than the declared level requires | widen the basis or lower the level | yes |
| `THIN_DB_LOGIC_COVERAGE` | most write logic sits outside the database, so a database-side claim cannot see it | include the application layer in the scope, or lower the level | partially |
| `UNSUPPORTED_CONTROL_POINT_CLAIM` | paths declare themselves inside the core; that is an assertion about the claimant, not an attribution by a source | supply an attribution source, or move the path outside | **no** |
| `MAP_VERSION` | the mapping document declares a version this checker does not implement | re-issue the mapping at the version the checker names | yes |
| `MAP_CLAIM_UNSUPPORTED` | the mapping asks for a claim outside `ENFORCES`/`DOES_NOT_ENFORCE`/`UNDECIDED`, or names a basis that cannot carry the claim | use one of the three claims, with the basis that claim requires | yes |
| `MAP_NOT_CLAIMED` | the mapping carries no list of what it does not assert | carry the boundary with the claim, as every verdict in this family does | yes |
| `MAP_ATOM_UNANCHORED` | an atom of the mapping has no `span_sha256` over the statement it came from | anchor the atom to the statement, or drop it | yes |
| `MAP_ATOM_NOT_MECHANICAL` | an atom describes something a program cannot perform | restate it as a step, or move it out of the mechanical part | **no** |
| `MAP_PATH_UNKNOWN` | the mapping names a path, or an inventory address, that does not exist | name a path that exists, or re-run the enumerator | yes |
| `MAP_SCOPE_MISMATCH` | the mapping and the inventory are about different targets | re-map against the inventory's target lock | **no** |
| `MAP_BASIS_STALE` | the verdict a mapping relies on is not the one its address names | re-issue the basis, or re-map against the current verdict | yes |

The last two rows are not failures of the artifact. `RETRY_BUDGET_EXCEEDED` stops a loop that is going
nowhere, and `CHALLENGE_MISMATCH` belongs to the attestation-freshness surface (ADR-0019) which no tool emits
yet — the guard prints it as a reserved word rather than a defect.

`MISSING_EVIDENCE` also carries `subject: coverage_basis` when every source in the manifest is a witness (runtime,
agent). Witnesses observe; they do not enumerate, so a ratio computed against them is not coverage.

| code | meaning |
|---|---|
| `RETRY_BUDGET_EXCEEDED` | the same fixable refusal was returned N times; further automatic retries are refused |
| `CHALLENGE_MISMATCH` | a freshness challenge was answered with a different one (ADR-0019); reserved, not emitted |

## Verdict words

A refusal code says *why*; the verdict says *what the tool decided*. Two vocabularies grew here in parallel
and one word meant the same thing in both, so this table is the closed list and `REFUSED` is retired as a
verdict word — it survives only as ordinary English prose. An agent that routes on `verdict` must not have to
learn two words for "no".

| verdict | surface | meaning |
|---|---|---|
| `SIGNED_AND_CONSISTENT` | `fg-core verify`, `fg_bundle.py verify` | every check passed; the artifact is what its address names |
| `INVALID` | every surface | at least one refusal; `errors` says which |
| `CONSISTENT_DECLARED` | claim ladder | the claim is consistent with its declared evidence and no more |
| `SCOPED_ASSURANCE` | claim ladder | the claim is supported inside a named scope, with a named exclusion set |
| `PROVEN` | claim ladder | the claim is supported by a machine-checked obligation manifest with no gaps |
| `ACCEPTED` | correspondence (docs/28) | a mapping's atoms are anchored and mechanical |
| `ENFORCES` | mapping `claim` field (docs/28) | the strongest claim a mapping can carry; its ceiling is `SCOPED_ASSURANCE`, never `PROVEN` |

## Exit codes

The JSON is for a person; the exit code is for the program that called the tool. They carry the same
information, and a caller that reads only the code must be able to tell a refusal from a broken tool — which
it could not while `fg_bundle.py verify` returned 2 for a refusal and `fg-core verify` returned 1.

| code | meaning |
|---|---|
| `0` | accepted: the verdict is `SIGNED_AND_CONSISTENT`, or at least the level the claim asked for |
| `1` | refused: the verdict is `INVALID`, or lower than the claim asked for; `errors` says which |
| `2` | the tool could not read its input: usage, a missing file, a document that is not JSON |

A `2` says nothing about the artifact under review. Reporting it as a refusal would blame the claimant for a
broken command line; reporting it as a pass would be the silent skip this project keeps finding.

## Response shape

```json
{
  "verdict": "CONSISTENT_DECLARED",
  "errors": [
    {
      "code": "CLAIM_EXCEEDS_EVIDENCE",
      "subject": "flow/balance_transfer",
      "claimed_level": "PROVEN",
      "supported_level": "CONSISTENT_DECLARED",
      "expected": "coverage >= 1.0 with an independent obligation_manifest",
      "observed": "coverage = 0.6, obligation_manifest.generator = analysis_agent",
      "next_action": "lower the claim or supply an independent inventory",
      "retryable": true
    }
  ],
  "attempt_budget": { "used": 1, "max": 3 }
}
```

Rules that make it usable:

1. **At most three errors per response**, in the first blocking ring. A wall of forty refusals is a refusal to
   communicate.
2. **Every error names its subject** — a path, a claim, an evidence id. "Invalid bundle" is not a refusal, it is a
   shrug.
3. **`next_action` never grants permission to weaken the policy.** It names evidence to obtain or a claim to lower.
4. **The two non-fixable codes end the loop.** They are not retried with a reformulated report; they require the
   operator or a new inventory.
5. **The attempt budget is enforced by the verifier**, not by the agent's good manners.

## What is not yet known

Whether agents actually fix these autonomously is **unmeasured**. Four reviewers said so; one offered a criterion:
measure the share fixed on the first attempt, after a re-run, and the share where the agent tries to route around
the refusal instead. That is `E-M11`, and it is only meaningful after the verifier exists.

**Recorded as a hypothesis, not a property:** `UNKNOWN_OR_UNBOUND_PATH` is the code most likely to produce
work-arounds rather than fixes, because it asks the agent to admit a gap in its own analysis.
