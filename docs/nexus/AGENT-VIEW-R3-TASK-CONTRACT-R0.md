# AGENT-VIEW R3 — Task Contract `agentview.task.v1`, Task State Ledger, Independent Finish Gate (T-566)

**Status: S0 design-only pure stdlib helper.** `core/agentview_task.py` implements the Outcome-First
core from docs/nexus/AGENTVIEW-R3-OUTCOME-FIRST-SPEC.md §3.1–3.7 and AGENT-VIEW-R3-SYNTHESIS-LEAD.md:
the central object is the *result* the task contract requires; Agent-View snapshots are only a
supporting fact channel. No GUI/capture/input/network/office; receipts are plain dicts (no second
journal/TaskBoard/policy).

## Task Contract (`TaskContract` / `agentview.task.v1`)
`{schema, task_id, goal[], invariants[], constraints[], authority{action_class: bool},
ambiguity_policy, risk_profile}`. Each requirement: `{id, predicate, target, value, required,
origin ∈ user|user_confirmed_clarification|data_source|agent_inferred, state, note}`.
States (never a boolean): `unknown, supported, planned, attempted, verified, contradicted,
invalidated, blocked, waived_by_owner, not_applicable` (default `unknown`). Requirement ids are
unique across the three lists; malformed input raises `TaskContractError`. `sha256()` over the
canonical dict. `allowed(action_class, requested_by="user")`: an `agent_inferred` requester is
never granted authority; `authority[class] is True` required.

## Task State Ledger (`TaskLedger`)
`Fact{fact_id, subject, predicate, value, source{adapter, method, evidence_ref}, evidence_class,
observed_at, valid_until, revision, sensitivity}`; classes `direct|observed|visual|inferred|
predicted|unknown` with rank direct>observed>visual>inferred>predicted>unknown.
- `append(fact, expected_revision=...)`: CAS on the ledger revision (`RevisionConflict`, no state
  change on failure); the stored fact gets `revision = ledger.revision+1`.
- A fact cannot be promoted to a stronger evidence class when it is the same observation
  (same evidence_ref AND observed_at AND value) — `EvidenceDemotion` (`EVIDENCE_PROMOTION_FORBIDDEN`);
  a *new* observation may legitimately carry a stronger class.
- Cross-source disagreement for the same (subject, predicate) value is recorded in `conflicts[]`
  with both fact ids/values/classes and detected revision instead of silently winning; the append
  is compared with every earlier fact of the key.
- `invalidate(fact_id, now, reason)` clamps `valid_until` to now (class unchanged);
  `is_expired(fact, now)` is `now >= valid_until`.
- `to_dict/to_json/from_dict`: JSON restore of facts, conflicts, receipts; `add_receipt`.

## Independent Finish Gate (`finish_gate`)
`finish_gate(contract, facts, now=UTC, ledger=None, executor_report=None, extra_checks=None)` —
read-only check of every goal/invariant/constraint against `GateFact{subject, predicate, value,
adapter, evidence_class, evidence_ref, observed_at, valid_until, trusted}` produced by *independent*
adapters. Facts from `self_report|executor|model` adapters or `trusted=False` are ignored;
`executor_report` is recorded but never used as evidence (`executor_report_ignored: true`).
Verdicts: any required check `contradicted|invalidated` → **CONTRADICTED**; all required
`verified` → **PASS**; no check independently usable → **UNKNOWN**; all not verified but at least
one usable → **UNKNOWN**; otherwise **PARTIAL**. `verified` requires value match AND evidence
class `direct|observed` under the conservative risk profile (weaker class yields `supported`).
Expired/unknown-class facts are not usable. `waived_by_owner` is honoured only when origin is not
`agent_inferred`. `predicate == "forbidden_side_effect"`: value False → verified when the
independent fact says absent, contradicted when observed True. Receipt `make_receipt(kind,
task_id, verdict, checks, at, evidence_refs, contract_sha256)` → `agentview.receipt.v1` dict with
`sha256` over its own canonical body.

## Intent primitives (`IntentRequest`, `validate_intent`, `blind_retry_guard`)
Schema only, no execution: `op ∈ inspect|ensure|invoke|extract|wait_until|compare|checkpoint|
recover`; `ensure` is idempotent and requires `desired_state`; `invoke` of an irreversible/high-risk
operation requires both `idempotency_key` and `approval_ref`; action class must be allowed by the
contract authority (and never with `agent_inferred` origin). `blind_retry_guard(req,
attempt_no, last_outcome_known)`: retry of an irreversible invoke with unknown outcome or no key
is refused; repeated `ensure` is allowed (idempotent).

## Tests (`tests/test_agentview_task.py`, 23 methods, offline)
Contract roundtrip/validation/ten states/authority origin; ledger CAS, promotion guard, conflict
recording, invalidation/expiry, JSON restore + receipt hash; gate PASS with independent facts,
invariant violated while goal true → CONTRADICTED, wrong format/target, missing independent
evidence → UNKNOWN even with executor self-report claims, PARTIAL, weak evidence `supported`,
expired/unknown facts, untracked constraint/waiver, forbidden side effect, determinism + extra
structural checks, Intent schema/ensure vs invoke/blind retry. Run:
`python -B -m unittest tests.test_agentview_task -v` → 23 tests OK.

## Limitations
Pure evaluation layer: facts come from caller-supplied independent adapters; no I/O here (the
filesystem verifier is `core/agentview_finish.py`, T-572). No intent execution, no persistence
beyond JSON texts, no second journal. Risk profiles other than conservative are not differentiated.
