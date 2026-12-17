# T-278 — E-0208 B1 offline audit + held-out go/no-go

**Verdict: PASS (offline audit + decision). DECISION: HOLD / NO-GO for live E-0208 held-out now; new task/prompt integration and a new sealed prereg (+ independent evaluation sample) are prerequisites. Zero LLM/network calls in T-278; no code/prompt/budget/loopmod/accept/gates/active/sealed changes; E-0208 remains running/unvalidated.**

## Offline audit on saved T-172 live B1/B5 answers through T-266 validator

Script: audit_b1_old.py; raw result: offline-audit.json/.txt; inputs: T-172-evidence live-result.json, plan-B1/B5.json, answers-B1/B5.json. Validator at HEAD 8aa4c90a: core.b1_slots.validate_b1_slots and core.task_scope.synthesize(slot_schema="b1-slots-v1", sources=current repo source text). No slots exist, so source content is not consulted.

| parent | saved subanswers | default synthesize | slot synthesize | validator valid / filled | unfilled | errors |
|---|---|---|---:|---:|---|---|
| B1 | part1 FAIL truncated; part2 PASS done; **0 slots** | PARTIAL (not accepted) | PARTIAL | false / **0 of 10** | all 10 IDs | no_slots ×1, missing_slot ×10, group_count working=0 undeclared=0 |
| B5 | part1 PASS done; part2 FAIL stall; **0 slots** | PARTIAL (not accepted) | PARTIAL | false / **0 of 10** | all 10 IDs | no_slots ×1, missing_slot ×10, group_count working=0 undeclared=0 |
| **totals** | **2/4 subanswers PASS; 0/4 have `slots`** | **0/2 accepted** | **0/2 accepted host-only** | **0/2 valid; 0/10 each** | 10 each | **0 invalid_slot / wrong_source / quote / duplicate / conflict** |

- **What fails:** missing structured slot data (`no_slots` + all 10 expected IDs unfilled). No content-level slot errors (no invalid/wrong source/line/quote/duplicate/conflict) because there are no slot objects to evaluate. Default T-172 path already PARTIAL 0/2 due upstream `truncated` (B1 part1) and `stall` (B5 part2); only 2/4 subanswers PASS.
- **Can old answers be scored?** Only as a structural rejection: **0/2 accepted, 0/10 slots** under E-0208 and 0/2 default. They **cannot be retroactively accepted** as a valid slot measurement: old T-172 prompts asked for prose points with citations, not a `slots` JSON list; parsing/inventing slots or reconstructing an unrecorded historical source snapshot would be new integration, not saved-data scoring.
- Regression baseline unchanged: t266 validator **34/34**, t265 **16/16**, old task_scope **20/20**.

## Why no live held-out run today

1. **No prompt contract:** `core/task_scope.py::_scope_prompt` still asks only for prose; no instruction to emit slot IDs/fields. `slot_schema="b1-slots-v1"` / `bin/task_decompose.py --slot-schema` is host-side validation only and does not change model input. Running existing B1/B5 with only the flag guarantees `no_slots`/0 accepted and tests nothing about model capability.
2. **No live slot wiring:** validation exists only in core/b1_slots.py, core/task_scope.py, bin/task_decompose.py and tests; room_ui/e2e/accept do not collect per-subanswer `slots` from live output into synthesis. A host-side opt-in adapter is prerequisite.
3. **E-0208 freezes prompt/B1-B5 question/budget/retries:** adding a slot output instruction is a prompt/task-schema change forbidden by the sealed E-0208. It needs a new owner-approved sealed prereg/successor; E-0208 must not be rewritten.
4. **Sample independence:** B1/B5 are only two parents, already exercised live in T-172 and used in schema design; re-running them is at best a bounded post-hoc/dev evaluation, not a fresh unseen held-out acceptance. A true held-out claim needs a new unseen parent set/precommitted split.

## Prerequisite (separate owner-approved task)

- Add an **opt-in B1 slot prompt variant** preserving original question/scope wording, tools, max_steps/budget and no-retry rule, with an explicit JSON contract: exactly 10 objects `{slot_id, group, statement, source, line, quote}` for working-1..5 and undeclared-1..5; no invented slots/repairs; host validator stays authoritative; manual semantic review separate. This is a prompt change → only via new sealed prereg, never silently in E-0208.
- Add a **host adapter** to carry parsed `slots` per subanswer into `synthesize(slot_schema="b1-slots-v1", sources=...)` preserving raw answer/verdict/stop/calls/seconds/provenance; no loopmod/accept/gates/default changes.
- Seal a **new prereg** fixing the prompt variant/flag, unchanged budgets (per-parent cap 24 calls/300s from baseline), expected calls/caps, canonical source snapshot, evaluation split, validator version, manual review and stop rules.
- For true held-out, use new unseen parent tasks (not B1/B5); current 2-parent seen bank cannot supply independent acceptance.

## Conditional bounded protocol (only after prerequisite approval + sealed prereg)

- **Existing B1/B5 dev/re-evaluation only:** 2 parents × 2 subtasks = **4 `/ask`**; temp 8792/8797+lock; same model/profile/tools/per-parent limits; baseline T-172 **31 calls total** (B1 10 calls/59.3s, B5 21 calls/85.9s), hard cap **48 calls total / 300s per parent**; no retries/mass; raw answers + parsed slots + validator output + source hashes retained. Not independent held-out; report as post-hoc pilot.
- **Acceptance for pilot:** PASS kind=ok/calls within cap, exactly 5+5 host-valid slots, no invalid/unfilled/duplicate/conflict/wrong-quote errors, and separate owner/independent semantic review approved; any upstream FAIL/truncated/stall/empty/refusal or slot error = not accepted; no rerun-to-PASS; compare accepted count to old 0/2 honestly; no rollout/M1 claim.
- **True held-out:** new unseen parent set and sealed prereg before any schema live run; per-parent cap 24 calls, no retries → hard ceiling 24×N×2 for N parents/2 arms (N fixed in new prereg; suggest ≥4 for non-pilot claim). Accepted whole tasks must increase; no spread if not improved; no threshold relaxation.
- **Stop conditions:** any prompt change beyond sealed variant; any budget/seconds/calls exceed; provider/model/accept error, truncated/stall, empty answer, missing/invalid/duplicate/conflict slot, wrong source/line/quote; any active/sealed/loopmod/accept/gates/default/owner-gated change; secret exposure; owner stop. Preserve every row; no retries.

## Checks / scope

Registry E-0208 note updated with audit/HOLD (status remains running); sealed prereg unchanged. No active/GUI/intake/loopmod/accept/gates/prompt/budget/sealed changes; zero LLM/network calls. Evidence: lab/tasks/T-278-evidence/ (offline-audit.json/.txt, audit_b1_old.py, HELDOUT-PLAN.md, t266/t265/task_scope tests, REPORT.md).
