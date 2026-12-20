# T-554 — NEXUS-01 lane scaffold: pure contracts/events validator (S0 design-only)

**Verdict: PASS for the pure scaffold slice.** Added `core/nexus_lane.py` (stdlib only, no
runtime wiring, no network, no active root):
- frozen dataclasses `Event(id, source, at, evidence_class ∈ observed|inferred|proved|predicted,
  ttl_s, payload_digest)`, `Precondition` and `ActionContract(id, pre_conditions, act,
  post_conditions, reversibility ∈ irreversible|compensable|reversible (default irreversible),
  capability, evidence_class_required (default observed), verification_at, calibration_ttl_s)`
  with fail-closed constructors (bad fields, unknown classes, irreversible contract
  demanding a weaker class, zero/future TTL, unknown ids);
- deterministic `validate_lane(contracts, events, now=UTC, capabilities=…, state=…,
  check_post=False)` returning `LaneReport{ok, now, tiers, admitted, refused, failures}`
  with typed `ValidationFailure` codes: `verification_stale`/`evidence_expired` →
  `tier_unknown` fail-closed, `evidence_insufficient` (inferred/predicted where
  observed|proved is required, always for irreversible), `capability_missing`,
  `unknown_evidence_class`, `evidence_missing`, `precondition_unmet`, `postcondition_unmet`;
- synthetic fixture (2 contracts, no filesystem access): `rename_doc_a_to_b`
  (`fs.rename(report, A->B)`, explicit `reversible`, capability `fs.move`, verified
  03:45:00Z ttl 3600) vs `delete_doc_a` (`fs.delete(report)`, explicit `irreversible`,
  capability `fs.delete`, verified 03:45:00Z ttl 1800); document `report` belongs_to
  folder `A`, target folder `B` exists, synthetic observed/inferred write-permission events;
- `validate_hypothesis_card(dict)` delegating to `core/hypothesis_card.py`
  (`herness.hypothesis-card.v1`) and requiring the S0 design-only non-claim;
- docs `docs/nexus/NEXUS-LANE-R0.md` explicitly state S0 design-only, QF-hold untouched
  and non-claims (no universal causal model, no runtime/benchmark evidence); HSJ2/HSJ3
  referenced as the existing journal format only — no second journal is created.

**Tests:** `python -B -m unittest tests.test_nexus_lane -v` → `Ran 16 tests … OK` rc0,
repeated three times (`final-tests.log`, `determinism-run2.log`, `determinism-run3.log`;
the wrapper `run_tests_554.py` runs the suite in a child interpreter; all temp dirs only).

**Test-development corrections (transparent).**
1. The fixture originally verified contracts at 03:00:00Z with clock 04:00:00Z, so the
   one-hour rename TTL was exactly exhausted and staleness fail-closed refused both — the
   validator was right, the fixture was mis-timed. Fixture now verified 03:45:00Z at
   clock 03:59:59Z (both fresh); boundary assertions are separate (delete fresh at
   04:14:59Z, stale at 04:15:00Z; rename stale at 04:45:00Z; events fresh at 04:08:59Z,
   expired at 04:09:00Z; future-dated verification/events refused).
2. A reversible rename does not automatically accept `inferred` when its contract declares
   `evidence_class_required="observed"`; the test now asserts the typed refusal for both
   contracts with only inferred evidence.
3. `predicted` events now carry the precondition digest, so they produce the typed
   `evidence_insufficient` refusal rather than `evidence_missing`.
4. `stale()` uses integer-second arithmetic (`int((now - verified).total_seconds())`).

**Limitations.** S0 design-only: reasons over caller-supplied synthetic data, executes
no action, does not verify real postconditions or wire into any runtime/tool router;
correctness of caller-declared preconditions/postconditions/TTLs is assumed; clock skew
beyond future-dated refusal is not modelled; the tier algebra is a small deterministic
policy, not a causal model or certificate. 16 test methods (the desired 10–15 slightly
exceeded to cover each refusal code deterministically).
