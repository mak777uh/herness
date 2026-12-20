# NEXUS-LANE-R0 — lane scaffold for contracts, events and evidence classes (T-554)

**Status: S0 design-only.** Pure-stdlib research scaffold derived from
[docs/nexus/AUDIT-01.md](AUDIT-01.md) (commit `4a563538`). It validates a synthetic
fixture only; it is not a runtime, not an executor, and establishes nothing about real
systems. **QF-hold is untouched** (no network, browser, write, shell or active root is
used or lifted; the module never touches the network, the real filesystem tree, a
journal or any board). **Non-claims:** no universal causal model, no claim that these
checks predict real-world outcomes, no evidence about OSWorld or any benchmark, no
safety certification. HSJ2/HSJ3 journals are referenced as the *existing* journal
format only — this lane creates no second journal.

## What the helper contains (`core/nexus_lane.py`)

| Primitive | Fields / rules |
| --- | --- |
| `Event` | `id, source, at (UTC Z timestamp), evidence_class ∈ {observed, inferred, proved, predicted}, ttl_s ≥ 0, payload_digest (64 hex or "")`. Frozen dataclass; `expired(now)` is True once the TTL elapsed or the event is future-dated. Unknown classes fail closed at construction. |
| `Precondition` | `id`, `requirement ∈ {any, all, state, present}`, optional `subject`, `evidence_class`, `evidence_refs`, `expected`, `description`. Events are linked to a precondition by digest (`evidence_digests[subject] == payload_digest`) or tag (`evidence_tags[event_id]`). |
| `ActionContract` | `id, pre_conditions (nonempty tuple), act, post_conditions (nonempty tuple), reversibility ∈ {irreversible, compensable, reversible} (default: irreversible), capability, evidence_class_required ∈ classes (default: observed), verification_at, calibration_ttl_s > 0`. Irreversible contracts must require `observed` or `proved`. `stale(now)` is True when verification is future-dated or `now ≥ verification_at + calibration_ttl_s`. |
| `validate_lane(contracts, events, now=..., capabilities=..., state=..., check_post=False)` | Deterministic, caller-supplied UTC `now` (no wall clock). Returns `LaneReport{ok, now, tiers, admitted, refused, failures}`; `ok` only when every contract is admitted. `capabilities=None` means unknown grant = empty. |
| `validate_hypothesis_card(dict)` | Delegates to the existing `core/hypothesis_card.py` (`herness.hypothesis-card.v1`); additionally requires that `non_claims` states the S0 design-only boundary. Raises `HypothesisError` fail-closed. |
| `synthetic_fixture()` / `fixture_report()` | Synthetic document-move scenario: `report` belongs_to folder `A`, target folder `B` exists, synthetic write-permission evidence. Contracts verified `2026-12-20T03:45:00Z`, fixture clock `2026-12-20T03:59:59Z`, observed events at `03:59:00Z` (ttl 600 s). |

### Synthetic fixture contracts (no filesystem access)

| Contract | Action | Reversibility | Capability | Preconditions (summary) | Status at fixture clock |
| --- | --- | --- | --- | --- | --- |
| `rename_doc_a_to_b` | `fs.rename(report, A->B)` | `reversible` (explicit) | `fs.move`, ttl 3600 s | write permission evidence (`observed`), target exists, belongs_to folder A | fresh; tier `observed` |
| `delete_doc_a` | `fs.delete(report)` | `irreversible` (explicit; omission also defaults to irreversible) | `fs.delete`, ttl 1800 s | write permission (`observed`), target exists: belongs_to folder A | fresh; tier `observed` |

Events: `ev-observed-perm` (observed, synthetic UIA source), `ev-inferred-perm`
(inferred, synthetic LLM source). A third contract is intentionally not included.

## Typed refusals (`ValidationFailure`: `{code, contract_id, event_id, detail}`)

| Code | When |
| --- | --- |
| `unknown_evidence_class` (+ `tier_unknown`) | a class outside the four-value set reaches a contract or event |
| `verification_stale` (+ `tier_unknown`) | `verification_at + calibration_ttl_s ≤ now` (exact boundary included) or future-dated verification → tier `unknown`, fail-closed |
| `evidence_expired` (+ `tier_unknown`) | the event's TTL elapsed (`elapsed ≥ ttl_s`, exact boundary included) or the event is future-dated |
| `evidence_missing` (+ `tier_unknown`) | a required `all` event id is absent, or no event matches an `any` precondition |
| `evidence_insufficient` | `inferred`/`predicted` evidence where `observed`/`proved` is required — always the case for an irreversible transition; `predicted` never satisfies an `observed` floor |
| `capability_missing` | the contract's capability is not in the granted set (grant is the grounded capability set, not a description) |
| `tier_unknown` | umbrella code emitted alongside each of the refusals above (and state/post failures), marking the transition tier unknown |
| `precondition_unmet` | state/presence precondition does not match the synthetic state |
| `postcondition_unmet` | `check_post=True` and a declared postcondition is not listed in `state["post_verified"]` |

`NexusLaneError` (a `ValueError`) is raised for malformed input: duplicate contract or
event ids, non-`ActionContract`/non-`Event` items, unparseable timestamps, invalid
constructor values (empty fields, bad TTL, unknown reversibility, unknown required
class, irreversible contract demanding a class weaker than proved).

## Behavioural facts proved by tests (offline, temp dirs)

- The fixture at its clock admits both contracts with tier `observed`; results are
  deterministic across repeated calls.
- With only `ev-inferred-perm`, both contracts are refused: `delete_doc_a`
  (irreversible) with `evidence_insufficient` + `tier_unknown`, and `rename_doc_a_to_b`
  because its own contract declares `evidence_class_required="observed"`.
- `predicted` evidence is refused wherever `observed` is required; `proved` evidence
  satisfies the `observed` floor (tier `proved`).
- `delete_doc_a` becomes stale exactly at `04:15:00Z` (verified 03:45 + 1800 s) with
  tier `unknown`; `rename_doc_a_to_b` stays fresh until `04:45:00Z`. Future-dated
  verification is stale immediately.
- Events at `03:59:00Z` with ttl 600 s are usable at `04:08:59Z` and expired at
  `04:09:00Z`; future-dated events are unusable.
- Missing or unknown capability grant refuses the affected contracts; an `unknown` class
  injected on an event or precondition is refused with `unknown_evidence_class`.
- State/precondition mismatches, missing evidence, `all` requirements and
  `check_post` postconditions refuse with their codes.
- The lane hypothesis card round-trips through `core.hypothesis_card`, passes
  `check_result_against_card` with an S0 result, and fails closed on missing fields,
  wrong schema, bad evidence level, or missing design-only non-claim.
- The validator is stateless: it creates no journal, lock or persistence files.

Run the suite (temp dirs only, no network):

```
python -B -m unittest tests.test_nexus_lane -v
```

Result: `Ran 16 tests … OK` (rc0), repeated three times (see
`lab/tasks/T-554-evidence/final-tests.log` and `determinism-run2/3.log`).

## Test-development corrections (transparent)

1. The fixture originally used `verification_at 03:00:00Z` with clock `04:00:00Z`, so
   the one-hour rename TTL was exactly exhausted and both contracts were (correctly)
   refused as `verification_stale`. The fixture now verifies at `03:45:00Z` with clock
   `03:59:59Z`, so both contracts are fresh; boundary staleness is asserted separately
   (`04:14:59Z` fresh → `04:15:00Z` stale for delete).
2. A reversible rename does **not** automatically accept `inferred` evidence when its
   contract declares `evidence_class_required="observed"`; tests assert that.
3. `predicted` evidence showed `evidence_missing` because the synthetic predicted event
   lacked a matching digest; the test now gives it the precondition digest and asserts
   the typed `evidence_insufficient` refusal.
4. Stale computation uses integer seconds (`int((now - verified).total_seconds())`) to
   avoid float rounding at TTL boundaries.

## Limitations

- S0 design-only validator: it reasons over caller-supplied synthetic data; it does not
  observe real applications, verify real postconditions, execute or block any real
  action, and is not wired into any runtime or tool router.
- Not a causal model and not a certificate: the tier/freshness algebra is a small,
  deterministic policy over declared metadata. Correctness of a caller's declared
  preconditions/postconditions or calibration TTLs is assumed, not proven.
- Wall-clock drift and clock skew between event producers are not modelled beyond
  future-dated timestamps being refused.
- The lane keeps the synthetic fixture and the evidence fields minimal; richer policy
  (e.g. per-requirement tiers, compensable chains, consensus over sources) is out of
  scope.
