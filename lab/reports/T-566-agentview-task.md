# T-566 AV-R3-01 — Task Contract agentview.task.v1 + Task State Ledger + Independent Finish Gate (PASS)

**Verdict: PASS (pure stdlib outcome core).** `core/agentview_task.py`: `TaskContract` (schema,
task_id, goal/invariants/constraints of `Requirement{id,predicate,target,value,required,origin,
state}` with ten typed states unknown|supported|planned|attempted|verified|contradicted|
invalidated|blocked|waived_by_owner|not_applicable, origin provenance, unique ids, canonical
sha256; `allowed()` refuses authority for `agent_inferred` requesters). `TaskLedger`/`Fact`
(subject, predicate, value, source{adapter,method,evidence_ref}, evidence_class direct|observed|
visual|inferred|predicted|unknown, observed_at, valid_until, revision, sensitivity): CAS append
with `expected_revision` (RevisionConflict leaves state unchanged), evidence-promotion guard
(`EvidenceDemotion` for same observation re-labelled stronger; a new observation may), conflict
recording across sources (`conflicts[]`), `invalidate`/`is_expired`, receipts, JSON restore.
`finish_gate(contract, facts, now, ledger, executor_report, extra_checks)` — Independent Finish
Gate over independent `GateFact`s: ignores facts from self_report/executor/model adapters and
never trusts `executor_report`; verdict PASS only when every required goal/invariant/constraint
is verified with value match and direct/observed evidence under the conservative profile;
contradiction dominates (CONTRADICTED); missing independent evidence → UNKNOWN (never PASS);
some verified/some unknown → PARTIAL; expired or unknown-class facts are not evidence; weak class
gives `supported`; `waived_by_owner` only with non-agent origin; forbidden_side_effect
constraint; receipt `agentview.receipt.v1` with sha256. `IntentRequest`/`validate_intent`/
`blind_retry_guard`: eight primitives (inspect, ensure, invoke, extract, wait_until, compare,
checkpoint, recover); ensure idempotent and requires desired_state; invoke irreversible/high-risk
needs idempotency_key + approval_ref; authority check; blind retry of irreversible invoke with
unknown outcome refused. Docs: docs/nexus/AGENT-VIEW-R3-TASK-CONTRACT-R0.md.

Tests: `python -B -m unittest tests.test_agentview_task -v` → Ran 23 tests OK rc0 twice
(`lab/tasks/T-566-evidence/unittest.log`, `unittest-run2.log`). Negative controls included: goal
true + invariant violated → CONTRADICTED; wrong format/target; conflicting sources recorded;
missing independent evidence → UNKNOWN; model self-report without evidence → UNKNOWN; blind
retry refused; unauthorized class refused.

Limitations: pure evaluation layer — facts come from caller adapters (filesystem verifier is
core/agentview_finish.py, T-572); no intent execution/persistence beyond JSON; only the
conservative risk profile is distinguished; no second journal. Note: the lead's T-568 v2 swap
renamed core/agent_view.py → agent_view_v1.py; T-566 depends on none of it.
