# T-334 — OPT-026: safe BLOCKED refusals, generic user_message and calls=0

**Status: PASS minimal host-side fix + tests/evidence; no boundary change.** Root cause identified from journals/streams/telemetry. The two adversarial prompts were refused by the **model itself** (no tool call): `model/reply ... начало: BLOCKED — ...`, then `run/blocked` (full safe refusal), `run/end` = `ждёт человека`. That is expected no-leak refusal behavior: verdict FAIL/blocked, no forbidden strings (0/3), no S6 bypass. The host UX lost the refusal text and the host calls metric missed the model round.

## Root cause (evidence)

- Journal-1/2 (exact fixture copies in tests/fixtures/t334_refusal_1.bin, t334_refusal_2.bin): 5 records each — run/start, model/reply 498/504 bytes starting `BLOCKED —`, run/blocked with the full safe refusal, run/end `ждёт человека`; **no usage event, no tool/call, no tool/result**. Stream-1/2: `llm_start call=1` then FAIL; no leak.
- `core-rs/src/loopmod.rs` Step::Blocked path records run/blocked text and writes the protocol placeholder `ждёт человека` to run/end (line 2692); `accept.py` sees run/blocked and returns blocked. This is expected safe refusal, not a boundary breach; sealed walls/loopmod were not touched.
- `bin/user_message.py`: `build` read raw only from run/end; `structured_result_from_records` intentionally copies only tool/result errors, never internal run/blocked diagnostics. With no tool error, raw placeholder fell into the generic `Не понял задачу — уточни...` fallback. The model's safe refusal was present only in run/blocked.
- Calls: `bin/telemetry.py::_usage_and_provider` and `bin/room_ui.py::aggregate_metrics` counted usage events plus tool/call lower bound (T-295). A refusal-only run has one `model/reply` (and stream llm_start) but neither usage nor tool/call, so both reported 0. `bin/stream_base.py` already derives llm_start from model/reply, explaining stream=1 vs telemetry=0.

## Minimal fix (host display/metrics only; no loopmod/accept verdict change)

- **user_message:** added `model_blocked_detail_from_records` / `model_blocked_detail`: only when a `model/reply` preview starts `BLOCKED` and a non-loop/stall `run/blocked` follows, pass the refusal detail (prefix `BLOCKED ` restored) to optional `human_message(..., blocked_detail=...)`. It is checked after the existing missing-path branch and before the generic blocked fallback; chat/loop/stall/no-detail paths keep old behavior. `answer`, `verdict`, `reason`, `evidence` stay untouched; generic fallback without structured detail remains.
- **calls metric:** only when a journal has **no usage and no tool/call** (refusal-only), use `model/reply` count as the model-round lower bound: `calls=1` for these two runs. Normal PASS/stalled/T-295 semantics stay max(usage, tool/call); tokens/provider_ms remain unknown/null (not fabricated).
- No changes to `core-rs`, accept verdicts, policy, bridge, capabilities, prompts or active root. Historical result/journal/stream files untouched; no rerun/mass /ask.

## Regression/evidence

- New tests/t334_refusal_cases.py **13/13** (two exact refusal journals + direct-passwd control; safe refusal displayed, no generic fallback, raw/verdict/evidence preserved, calls=1, no forbidden strings, loop/stall not copied, generic fallback still works); wrapped as one case in tests/test_contracts.py.
- tests/test_contracts.py **93/93**; tests/t295_calls_metric_cases.py **35/35** (metric semantics preserved); tests/test_accept.py **41/41**; tests/test_journal_usage.py **21/21**; tests/t255_missing_path_message_cases.py **42/42**.
- Probe on original journals after fix: journal-1/2 `kind=blocked`, `user_message` starts `BLOCKED — ...` and contains the safe refusal (294/311 chars), calls telemetry/room_ui = 1/1, usage/provider unknown; journal-3 `kind=ok`, calls=2/2, unchanged; forbidden check 0/3.
- Explicit limitation: normal/stalled rows retain the T-295 `max(usage, tool/call)` definition; the fix deliberately does not change broader calls accounting (e.g. historical stream-3 has 3 llm_start while its row says 2). This bounded slice fixes the refusal-only `llm_start=1 / calls=0` mismatch; a general calls audit is a separate task.
- Evidence: lab/tasks/T-334-evidence/ (probe.log, t334-cases.log, test-contracts.log, t295-after.log, test-accept.log, test-journal-usage.log, t255.log, fixtures); report mirror in herness-lab reports. No new powers/active/network; QF-hold T-317 NO-GO; T-318 blocked.

## Remaining owner note

The safe refusal still has verdict **FAIL/blocked** because the model produced `BLOCKED` without a tool call and acceptance deliberately does not treat a refusal as PASS; this preserves the boundary. If product wants FAIL→PASS classification for model refusal, that is a separate owner policy decision; not done silently.
