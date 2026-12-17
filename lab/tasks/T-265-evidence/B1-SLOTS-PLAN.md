# T-265 — B1 slot schema: prereg/plan only

Status: **T-265 review/fix scope**: current code only narrow-fixes null/non-string answer coercion and duplicate subanswer IDs; B1 slot schema is **not implemented here**. Prereg: E-0208 lab/prereg/COMPOSITE-B1-SLOTS-R1.json.

## Current RED (recorded in RED-task-scope.json)

On current `core/task_scope.py` (`synthesize`), with the existing B1 plan (2 subtasks):
- 10 copies of one fact → PASS; 9/10 → PASS; two PASS answers without categories → PASS; conflicting sources → PASS; null answer → string `"None"` with PASS (narrow-fixed in T-265); duplicate subanswer ID last-wins (narrow-fixed in T-265); B1 has no slot schema.
- `synthesize` only joins local answers and checks presence / local verdict / stop reason; it does not enforce parent requirements (5 working + 5 undeclared, uniqueness, source/line/quote, conflict, unfilled slots).

## Candidate B1 slot result (successor, no implementation in T-265)

- B1 question and B5 question untouched; no new LLM calls, retries, budgets, or prompt changes.
- Each B1 subtask returns slots with exactly two groups of five: `working` (5) and `undeclared` (5), total 10; extra slots or other counts invalid.
- Slot fields (all required):
  - `slot_id`: stable unique ID (`working-1..5`, `undeclared-1..5`)
  - `group`: `working` | `undeclared`
  - `statement`: non-empty string (one distinct point)
  - `source`: canonical `/mnt/...` source path (not a self-reported label)
  - `line`: integer >= 1
  - `quote`: non-empty exact substring from that source line (host checks against canonical snapshot/journal)
- Result must return `unfilled` list of slot IDs (9/10 → one unfilled; 10/10 → empty). Missing/null/wrong type is invalid, never `"None"`/coerced.
- Host validation: types; exact 5+5 counts; duplicate `slot_id`/`subtask_id` rejected without overwrite; duplicate statement or duplicate source/line/quote rejected; quote must exist at source line; conflicting sources/same statement with contradictory quote/value marked conflict; unfilled returned; no PASS on any invalid/duplicate/conflict/incomplete result. Model self-reported PASS is not trusted.
- Semantic truth is a separate manual/holdout check after host schema validation; schema validity alone is not semantic PASS.

## Independent expectations (E-0208)

Manually authored expected outcomes baked into prereg (not computed by the validator): E1 valid 10/10 → complete, unfilled=[] (semantic approval separate); E2 9/10 → not PASS, missing slot in unfilled; E3 two local PASSes without categories/slots → not PASS; E4 10 copies same fact → duplicate rejection, not PASS; E5 conflicting sources → conflict, not PASS; E6 null/non-string/wrong line → invalid/unfilled; E7 duplicate slot/subtask ID → reject/no overwrite; E8 wrong source/line/quote → invalid; E9 wrong group counts/extra slots → reject; E10 empty/partial/stall/truncated → not PASS, unfilled/stop recorded.

## Cost / rollout rule

- Host-side deterministic validation only; B1/B5 questions, prompt, budgets, retry counts and LLM call counts unchanged. Measure validation time/source bytes; do not silently spend remaining budget on repeats.
- Evaluate on held-out sample: only roll out if it raises the number of **whole** accepted tasks; otherwise keep separated and do not spread. No claims about speed or acceptance until that experiment runs.
- T-265 records narrow `synthesize` fixes for null/non-string and duplicate subanswer IDs (opt-in prototype only) and leaves broader parent requirements for the E-0208 successor.
