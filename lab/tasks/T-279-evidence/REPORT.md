# T-279 — E-0208 follow-up: opt-in B1 slot prompt contract + host adapter

**Verdict: PASS (offline implementation/tests/prereg only). Zero LLM/network calls. Default path, B1/B5 questions, budgets, retries, E-0208 sealed prereg (running) and active/loopmod/accept/gates are unchanged. New sealed prereg E-0212 (open, not executed).**

## Implemented

- New `core/b1_slot_contract.py`:
  - **Prompt variant** `b1-slots-prompt-v1`: `slot_contract_instruction`, `apply_slot_contract` (deep-copies plan; appends contract only to generated subtask prompts; base prompt remains a strict prefix). `decompose_task(..., slot_contract=True)` opt-in; `bin/task_decompose.py plan ... --enable-decomposition --slot-contract` opt-in. Default `slot_contract=False` is byte-identical to old plan.
  - Contract asks for exactly one JSON object with `schema:"b1-slots-v1"` and `slots`; fields `slot_id, group, statement, source, line, quote`; explicit 5 working (`working-1..5`) + 5 undeclared (`undeclared-1..5`) across parent; default 2-subtask assignment: part1 working-1..5, part2 undeclared-1..5; explicit `slot_ids_by_subtask` must cover exactly expected IDs (duplicates/unknown/empty rejected). No changed task text/files/scope/budget/retries.
  - **Host adapter** `parse_slot_answer(answer)`, `adapt_subanswer(s)`, `synthesize_from_answers(plan, subanswers, sources, ...)`: parses exactly one explicit JSON object with `slots` from the **current raw answer**, passes parsed list unchanged to `synthesize(..., slot_schema="b1-slots-v1", sources=...)`, and adds per-subanswer `slot_parse` metadata. `bin/task_decompose.py synthesize ... --parse-slot-answers --sources ...` exposes it.
  - Malformed/missing/multiple/not-list/wrong-schema answer → no slots + parse error; partial but well-formed list is preserved so validator reports unfilled; structurally invalid slot items are passed through for validator rejection (never repaired/coerced). Adapter overwrites/clears pre-existing `slots` from local answer only, so no stale slots leak; caller subanswers are not mutated. Host-valid result keeps `semantic_review_required=true`, `semantic_verdict=null`, `verdict_scope="host_slots_only"`.
- `core/task_scope.py`: optional `slot_contract` / `slot_ids_by_subtask` keyword arguments on `decompose_task`; default behavior unchanged. `bin/task_decompose.py`: opt-in `--slot-contract` plan and `--parse-slot-answers` synthesize flags; default CLI path unchanged.
- New sealed prereg `lab/prereg/B1-SLOT-CONTRACT-R1.json` + `.sha256` (E-0212, open): prompt/flag/sources/split/caps/manual-semantic/no-rollout criteria, zero live calls in T-279; existing B1/B5 only dev/post-hoc; true held-out needs new unseen parents; conditional caps unchanged (B1/B5 baseline 31 calls, cap 48 total/300s per parent, no retries; held-out hard ceiling 24 calls/parent/arm with N fixed in separate prereg). E-0208 remains untouched and running; its sealed prereg is not edited.

## Tests / evidence

- `tests/t279_b1_slot_contract_cases.py`: **38/38** offline tests — default B1/B5 plans equal saved T-172 plans; opt-in prompt prefix/question/field/5+5 IDs; explicit/invalid assignments; valid/partial/malformed/missing/not-list/wrong-schema/multiple/non-string parser; adapter→synthesize host PASS caveat; malformed/partial/invalid-quote failures; stale-slot clearing; repeated adapter; CLI plan + synthesize with flags.
- Regressions unchanged: t266 validator **34/34**, t265 **16/16**, old task_scope **20/20**, T-278 saved-answer audit still 0/2 accepted/0 slots; full test_contracts **87/87**; py_compile OK.
- No live calls, no active GUI/root/intake, no room_ui/e2e/accept/loopmod/gates changes; no deployment. T-279 is host library/CLI offline implementation only; actual live run requires separate owner approval/execution + pipeline wiring that calls the adapter on collected raw subanswers.

Evidence: lab/tasks/T-279-evidence/ (t279-tests.txt, regression outputs, prereg-check, lab-validate, code.diff, REPORT.md). Seal/pointers 0.
