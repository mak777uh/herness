---
id: E-M86
hypothesis: H-M86
status: completed
base_commit: "703d218"
started: "2026-11-02T12:40:00+03:00"
finished: "2026-11-02T12:52:00+03:00"
environment: "Windows, CPython 3.13.11, cryptography; the Rust core built with 1.99.1 (windows-gnu)"
command: "python lab/e-m86-run.py"

# --- pre-registration: written BEFORE the run, never edited afterwards -------------------------
sensitivity: |
  Five cases, each built from a freshly signed bundle so that the check under test is the one that fires: one
  control that must be accepted, four that must be refused with a named code. A checker that refuses
  everything scores 1/5; one that accepts everything scores 4/5. Both cores are asked, so a case where the
  Python tool and the Rust core disagree counts as a failure even when one of them is right.
branches: |
  confirm:   the control is SIGNED_AND_CONSISTENT in both cores, and each of the four defects is refused by
             both with exactly the code pre-registered for it: 5/5.
  refute:    any case answered the wrong way in either core, or the two cores disagree on the verdict or on
             the code: this is a defect in the page, in a core, or in both.
  inconclusive: a bundle that cannot be built or signed at all (so nothing is tested), or a core that exits 2
             on a readable bundle. That is a broken instrument, not an answer about the contract.
stop_rule: |
  Stop after the five cases. A case that answers wrongly is repaired and re-run; the repair is reported as a
  repair and the case is not counted twice.
analysis_plan: |
  `python lab/e-m86-run.py` prints one row per case (label, python verdict/code, rust verdict/code, ok) and a
  final `cases: N, mismatches: M`. The card quotes that line.

# --- result ----------------------------------------------------------------------------------
threshold: "Pre-registered above: 5 cases, both cores, one control accepted and four refusals with their codes."
result: "`cases: 6, mismatches: 0` — the control accepted by both cores, the four defects refused by both with the code pre-registered for each. Before this card the page and the cores disagreed on every one of the four: `issuer` was never compared with the file stem, an unlisted role key was silently covered by the digest, `residual_risk` was never compared with the claim's `not_claimed` set, and a declared `objects.<digest>.bytes` was never compared with the file's length. The audit found two of the four by reading this page against the code; the other two it listed as unverified, and running the four cases showed them missing too. Repaired in both cores and measured here. Log `lab/logs/e-m86-2026-11-02.log`, sha256 `f361ca7c00a791b75a9f8628a368bf431e2bd1e329f6ec5a9e2e39acb0fc1ea7`."
verdict: supports
---

# E-M86 — does the fixture page describe what the cores actually check?

`fixtures/sample-bundle/README.md` is the page a third party rebuilds a verifier from. It is normative: it
promises `issuer` equals the file stem, that a role carrying a key §8 does not list is refused, that
`residual_risk` equals the claim's `not_claimed` set, and that an object's declared `bytes` equals its length.
External audit M8 found that at least two of those were absent from the code, which makes the page *stricter*
than the reference implementation: a third party who follows it will reject bundles we accept, and — worse —
we will accept an artifact the page says is invalid.

## The five cases

| case | what it plants | expected in both cores |
|---|---|---|
| control | a bundle rebuilt and signed by `lab/rebuild-sample-bundle.py` | `SIGNED_AND_CONSISTENT` |
| issuer | `owner.role` says `issuer: "someone"` and is signed that way | `SIGNATURE_ROLE_UNKNOWN` |
| unlisted key | `owner.role` carries `"god_mode": true`, signed that way | `REPORT_BUNDLE_INCONSISTENT` |
| residual risk | `residual_risk: ["NC-01"]` while the claim's `not_claimed` is `["NC-01","NC-02"]` | `RISK_ACCEPTANCE_INCOMPLETE` |
| object size | `objects.<digest>.bytes` is one more than the file, re-addressed and re-signed | `REPORT_BUNDLE_INCONSISTENT` |

Every non-control case is signed with the harness's own throwaway key over the mutated document, so the
signature verifies and the role check is genuinely reached. Without that, the mutation would fail at the
signature and the case would prove nothing about the check it is named for — which is how a "test" of a check
that never runs still goes green.

## What this does not do

- It does not test the page's claims that need a second implementation (`ensure_ascii`, float rendering); those
  are `E-M84` and the third-party differential.
- It does not make the page complete. It makes the page and the cores agree on the four rules the audit named,
  and the control shows the harness can still accept a good bundle — a suite that only refuses cannot tell a
  strict verifier from a broken one.
- It does not change the format. If a rule turned out to be wrong, the repair would be to the page or the rule,
  and the case would record which.
