# T-265 — audit 17.12-3 P1 composite/T-172: task_scope RED + narrow null/duplicate fix + B1 slot plan

**Verdict: PASS (T-265 narrow fix + plan); broader B1 composite defects remain RED/planned, not implemented.**

## RED reproduced

On current `core/task_scope.py` (`synthesize`, opt-in prototype) with B1 plan: JSON null answer → `str(None)` = `"None"`, truthy and PASS; duplicate `subtask_id` silently last-wins and PASS (even first FAIL → second PASS); 9/10 answer PASS; two local PASS answers without categories PASS; conflicting sources PASS; 10 copies of one fact PASS; B1 has no 5+5 slot schema. `red_task_scope.py`/`RED-task-scope.json`; before-fix unit tests **1/16** (15 RED fails).

## Narrow fix (opt-in prototype only)

`core/task_scope.py` `synthesize`: answers must be raw strings (None/int/list/dict/bool marked type-invalid; no str coercion / no `None`), duplicate `subtask_id`/`id` entries are flagged in `duplicates` and `subanswers[].duplicate`, no last-wins overwrite, duplicated subtask cannot satisfy PASS; unknown duplicate IDs also reported. Valid non-empty string answers and old synthesis behavior remain. T-265 does **not** implement broader category/completeness/unique/conflict validation and does not change prompts, budgets, retries, loopmod, accept, gates, or active data.

## B1 slot schema — prereg/plan only (E-0208)

Sealed prereg E-0208 + `B1-SLOTS-PLAN.md`: two groups of exactly 5 slots (working / undeclared); each slot has stable slot_id, statement, canonical source, integer line, exact quote; return `unfilled` list; host validates types, 5+5 counts, duplicate slot/subtask IDs, statement/support uniqueness, quote present at source line, conflicting sources, bad/null/extra slots; semantic correctness checked separately by hand/holdout. B1/B5 questions, budgets, retry and LLM call counts unchanged; no auto-retries; implement only if held-out whole accepted task count improves. E1..E10 independent expectations: valid 10/10 complete; 9/10 unfilled; two PASS without categories fail; 10 copies fail uniqueness; conflicting sources fail; null/types invalid; duplicate slot/subtask rejected; wrong source/line/quote invalid; wrong group counts/extra rejected; empty/partial/stall/truncated not PASS.

## Verification

T-265 fix tests 16/16; old T-172 task_scope 20/20; test_contracts 82/82; seal 0 problems; pointers 0 problems; prereg 198/198 sensitivity, lab validate 209 experiments. Scope check shows no loopmod/main/accept/gates/active changes; only opt-in task_scope.py, tests, prereg/plan, bookkeeping. CI pending at finalize; T-264 907900db CI 49976081823 success.

Evidence: lab/tasks/T-265-evidence/.
