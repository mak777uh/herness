# T-278 — E-0208 B1 held-out validation: offline audit + go/no-go plan

**Decision: HOLD / NO-GO for a live E-0208 held-out run now. Zero new LLM calls in T-278. New task/prompt integration + a new sealed prereg (and an independent evaluation sample) are prerequisites; E-0208 sealed prereg and all prompt/budget/loopmod/accept/gates/default files stay unchanged.**

## 1. Offline audit of saved T-172 B1/B5 answers through T-266 validator

Inputs (read-only): lab/tasks/T-172-evidence/live-result.json, plan-B1.json, plan-B5.json, answers-B1.json, answers-B5.json. Validator: core.b1_slots.validate_b1_slots and core.task_scope.synthesize(slot_schema="b1-slots-v1", sources=...) at HEAD 8aa4c90a. Source mapping uses current repo README.md/NOT-CLAIMED.md/docs/UNION-LAYER.md/docs/COMPATIBILITY-GAS.md; no slots exist so source content is never consulted by the validator. Script: audit_b1_old.py; result: offline-audit.json.

| parent | subanswers (verdict/stop, slots present) | default synthesize | slot synthesize (host-only) | validator valid | filled/expected | unfilled | errors |
|---|---|---|---|---:|---:|---|---|
| B1 | part1 FAIL/truncated no slots; part2 PASS/done no slots | PARTIAL (not accepted) | PARTIAL | false | 0/10 | all 10 | no_slots ×1, missing_slot ×10, group_count working/undeclared 0 |
| B5 | part1 PASS/done no slots; part2 FAIL/stall no slots | PARTIAL (not accepted) | PARTIAL | false | 0/10 | all 10 | no_slots ×1, missing_slot ×10, group_count working/undeclared 0 |
| **totals** | **2/4 subanswers PASS, 0/4 with `slots`** | **0/2 accepted** | **0/2 host-valid** | 0/2 | 0/10 each | 10 each | **no invalid_slot/wrong_source/quote/duplicate/conflict errors** |

**What fails: missing structured slots, not evaluated content.** Each parent has `no_slots` + all 10 expected slot IDs missing (filled=0); there are zero invalid-slot, wrong-source, wrong-line/quote, duplicate-slot or conflict errors because the old answers contain no slot objects at all. Default T-172 synthesis was already PARTIAL 0/2 due upstream `truncated` (B1 part1) and `stall` (B5 part2), with only 2/4 subanswers PASS.

**Can old answers be scored?** Only as a structural rejection: **0/2 accepted, 0/10 slots** under E-0208, and 0/2 under the default path. They **cannot be retroactively accepted or treated as a valid slot measurement**: the old T-172 prompts asked for prose points with citations, never for a `slots` JSON list; no slot data exists. Inventing/parsing slots or reconstructing an unrecorded historical source snapshot would be new integration/extraction, not an audit of saved answers. Old prose content may be manually useful, but it is not a T-266 result.

Validator/regression baseline unchanged: tests/t266_b1_slots_cases.py **34/34**, t265 **16/16**, old task_scope **20/20**.

## 2. Why no live held-out run is valid today

1. **No prompt contract for slots.** `core/task_scope.py::_scope_prompt` sends the original prose request only; it has no instruction to emit `slots` with slot_id/group/statement/source/line/quote. `slot_schema="b1-slots-v1"` / `bin/task_decompose.py --slot-schema` is a **host-side validation flag only**. It does not alter model input. Running the existing B1/B5 bank with only this flag would guarantee `no_slots`/0 accepted and would not test model capability.
2. **No live integration of structured slots.** Search of active host code finds slot validation only in core/b1_slots.py, core/task_scope.py, bin/task_decompose.py and tests; room_ui/e2e/accept do not collect a per-subanswer `slots` list from live model output into synthesis. Old live answers are prose. A host adapter/orchestration change is needed (host-side, opt-in, preserving raw answers) before any live slot measurement.
3. **E-0208 freezes the prompt/B1-B5 questions/budgets/retries.** Adding a slot-output instruction is a prompt/task-schema change forbidden by the sealed E-0208 as written. It requires a new owner-approved prereg/successor (do not rewrite E-0208).
4. **B1/B5 are not a fresh unseen held-out sample.** Only two parent tasks exist; both were already exercised live in T-172 (old prose prompt) and used in E-0208/T-265/T-266 design. Re-running them after schema design can be a bounded **dev/re-evaluation** only, not an independent held-out acceptance claim. A true held-out set needs unseen parent tasks or a precommitted split before prompt/schema work.

## 3. Prerequisite task/deliverable (separate, owner-approved)

- **New opt-in B1 slot prompt variant** (not default): additive output contract for each B1/B5 subtask answer, preserving the original question/scope wording, tools, max_steps=24/budget and no-retry rule. Illustrative contract: return JSON with `"slots"` = exactly 10 objects, IDs working-1..5 and undeclared-1..5, each `{slot_id, group, statement, source (canonical /mnt path), line (>=1), quote (exact substring of that line)}`; unfilled allowed only via explicit incomplete output, never invented; host validator remains authoritative; semantic review separate.
- **Host adapter** to pass each subanswer’s parsed structured `slots` into `synthesize(slot_schema="b1-slots-v1", sources=...)` while preserving raw answer/verdict/stop_reason/calls/seconds and provenance; no coercion/repair in validator; no loopmod/accept/gates/default changes; no active/temp deployment beyond temp E2E.
- **New sealed prereg** (E-0208 cannot be rewritten): record exact prompt variant/flag, unchanged original B1/B5 questions/budgets/retries, expected calls/caps, source/canonical snapshot, split, validator version, manual semantic review and stop/acceptance rules. No live calls until it is sealed and owner-approved.
- **Evaluation sample:** existing B1/B5 (2 parents) only as bounded dev/re-evaluation; a true held-out claim requires a new unseen parent set fixed before any schema-prompt run (owner/lead must choose; current 2-parent bank is too small/seen).

## 4. Conditional bounded protocol (only after §3 owner approval + sealed prereg)

### A. Dev/re-evaluation on existing B1/B5 (not independent held-out)

- Split: fixed B1/B5 = 2 parent tasks, 2 subtasks each = **4 `/ask`**; no tuning on live schema outputs; old T-172 rows are separate baseline; report as post-hoc pilot, never as held-out acceptance.
- Environment: temp 8792/8797 + lock, temp root copied from current HEAD; same warm/QEMU; `HERNESS_ACCEPT_PROFILE=1` optional; no active root/GUI/intake/secrets; same model/profile/tools/task budgets; no prompt changes beyond the sealed opt-in slot contract.
- Budget/expected calls: T-172 baseline **31 total calls** (B1 10 calls/59.3s, B5 21 calls/85.9s); preserve per-parent caps **24 calls / 300s**; hard cap **48 calls total**, **300s per parent**; **4 `/ask`**, zero retries; if call/second cap or timeout hit, stop/preserve row, do not retry. (No monetary tariff/cost claim; calls are provider usage.)
- Capture: raw answer/stream/journal/telemetry/verdict/kind/stop_reason/calls/seconds, parsed `slots`, validator output/errors/unfilled; source canonical snapshot hashes.
- Acceptance (bounded pilot only): both parent answers must have PASS kind=ok/calls within cap, 5 working + 5 undeclared host-valid slots, no invalid/unfilled/duplicate/conflict/wrong-quote errors, and **separate manual/independent semantic review approved**; any upstream FAIL/truncated/stall/empty/refusal or validator error = not accepted; no automatic retry. Even if accepted, **no rollout/M1 claim** from 2 seen parents; compare accepted count to old 0/2 and report honestly.
- Stop conditions: any prompt integration beyond sealed variant; any budget/seconds/calls exceed; any provider/model/accept error, truncated/stall, empty answer, missing/invalid/duplicate/conflict slot, wrong source/line/quote; any active/sealed/loopmod/accept/gates/default/owner-gated change; any secret exposure; owner stop. Preserve all rows; no rerun-to-PASS.

### B. True held-out (requires new unseen bank)

- Precommit unseen parent tasks (same B1/B5 shape, explicit files, original question unchanged) and a sealed prereg before any schema run; evaluate old/default path vs schema-prompt path on the same precommitted set, or use a pre-registered baseline if old prompt was already run there. Expected calls: **≤24 calls per parent per arm, no retries**, so for N parents/2 arms the hard ceiling is 24×N×2; N and budget must be fixed in the new prereg (suggest ≥4 parents for any non-pilot claim; existing B1/B5 cannot supply it). No live calls until owner approves.
- Success/stop: accepted whole tasks must increase vs baseline; any quality/semantic/slot failure rejects; no spread if not improved; no threshold relaxation, no M1/rollout claim from this plan.

## 5. T-278 evidence

offline-audit.json/.txt, audit_b1_old.py, t266-tests.txt (34/34), t265-tests.txt (16/16), task-scope-tests.txt (20/20), HELDOUT-PLAN.md, REPORT.md, summary.json. Zero LLM/network calls; no code/prompt/budget/loopmod/accept/gates/active changes; E-0208 remains running/unvalidated.
