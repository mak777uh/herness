# T-266 — E-0208 opt-in host B1 5+5 source-slot validator

**Verdict: PASS for implemented opt-in host validator prototype; semantic/real held-out acceptance not claimed.**

## What changed

Implemented in core/b1_slots.py and exposed from core/task_scope.py: `validate_b1_slots(plan, subanswers, sources)`, `synthesize(..., slot_schema="b1-slots-v1", sources=mapping)` (or simply sources=mapping), `synthesize_b1_slots(plan, subanswers, sources)`. CLI: `bin/task_decompose.py synthesize --slot-schema b1-slots-v1 --sources sources.json`; default CLI/string path is unchanged.

Each subanswer carries a `slots` list; slots are aggregated across planned subtasks. Expected stable IDs are exactly working-1..working-5 and undeclared-1..undeclared-5 (two groups of exactly five). Every slot needs non-empty string statement, canonical source (one of the planned /mnt files), integer line >=1, and non-empty quote that is an exact substring of that source line. Host validation checks null/non-string/wrong types, duplicate slot and subtask IDs, exact 5+5 counts, extra/unknown IDs, duplicate statements and duplicate source/line/quote support, wrong sources/out-of-range lines/quotes not on the line, and same-statement conflicts across differing support. Missing/invalid slots are returned in unfilled; no answer is coerced or repaired. A local PASS without slots cannot make parent PASS; host PASS requires base local PASS plus complete valid slots. Semantic truth is explicitly separate: semantic_review_required=true, semantic_verdict=null, verdict_scope=host_slots_only.

## Tests / evidence

- E-0208 independent expectations E1..E10: **34/34** (valid 10/10 host PASS; 9/10 unfilled; local PASS without categories; 10 copies; conflict; null/types; duplicate slot/subtask IDs; wrong source/line/quote; wrong counts/extra; empty/stall/truncated/missing). Old T-172 task_scope **20/20**; T-265 fix **16/16**; test_contracts **83/83**; CLI opt-in tested.
- Synthetic acceptance measurement (13 fixture cases, host-only): old default string path accepted 9/13 vs new slot path 1/13 (only valid E1), 8 false accepts removed, 0 new false accepts, 1 valid accept preserved; total both paths 4.407 ms. **Not a real held-out LLM acceptance measurement**: real_heldout_llm_acceptance_measured=false; no rollout claim; E-0208 remains `running` in registry pending holdout.
- Scope: no loopmod, accept, gates, prompt, budget, retry or active changes; E-0208 sealed prereg not rewritten; registry note updated; seal/pointers 0. Evidence: lab/tasks/T-266-evidence/.
