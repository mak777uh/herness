# T-556 — NEXUS evidence classes R0 research brief (docs-only slice)

**Verdict: PASS (docs-only S0 brief; no runtime/network/code change).** herness commit `ee96f6e4`, `docs/nexus/NEXUS-EVIDENCE-CLASSES-R0.md`.

## Content
- Evidence classes observed/inferred/proved/predicted per AUDIT-01 epistemic layer: observed = direct world observation with TTL; inferred = belief with TTL/provenance/class, never satisfies observed floor; proved satisfies observed floor (tier proved); predicted never satisfies observed; unknown class fail-closed.
- Staleness fail-closed: Event.expired on elapsed>=ttl_s or future-dated; ActionContract.stale on now>=verification_at+calibration_ttl_s or future-dated; deterministic caller UTC `now`; typed refusal codes verification_stale/evidence_expired (+tier_unknown), evidence_missing/insufficient, unknown_evidence_class, capability_missing, precondition/postcondition_unmet; `ok` only if all contracts admitted.
- Irreversible guard: reversibility default irreversible; irreversible contract must require observed/proved; inferred/predicted insufficient; capabilities=None = no grants; fixture examples from NEXUS-LANE-R0 (delete_doc_a stale at 04:15Z; rename at 04:45Z; events ttl 600s boundary 04:09:00Z).
- Relation to T-553 protocol: metadata-only mapping (A0 screenshot-CUA vs A1 UIA-tree planted discrepancy benchmark NOT run; NEXUS-01 not executed); scaffold core/nexus_lane.py S0 synthetic fixture only.
- Honest non-claims: no real-world/OSWorld evidence, no universal causal model, no runtime/journal, QF-hold untouched.

## Evidence
- `unittest-t556.log` — docs link/term test 1/1 rc0.
- Cited local docs: docs/nexus/AUDIT-01.md, NEXUS-LANE-R0.md, NEXUS-01-BENCHMARK-DESIGN.md/json, lab/reports/T-553-nexus-benchmark-design.md.

## Limitations
- Docs-only brief synthesizing existing docs/code/tests; did not re-run T-554 suite (cited 16/16 from lane doc/results) and did not run NEXUS-01; no live network; no UI.
