# T-295 — BUG-026 P1: `calls` metric undercount in stalled U09 (20 → 21), host fix

**Verdict: PASS (real undercount found; minimal host-side calls metric fix; raw rows/answers/bank/docs untouched; no LLM rerun; no active/GUI changes; no sealed/accept/gates/loopmod edits).** T-292 U09 is a real undercount: reported/telemetry `calls=20`, raw journal has **21 `tool/call`+`tool/result` pairs** and stream has **21 `llm_start`**, seconds 74.8. T-288 U06 has the same stalled-path bug (11 → 12). Normal PASS/FAIL rows and direct 1-call U03 are unaffected.

## Audit (all T-288 + T-292 raw rows)

| row | runtime | reported calls | journal usage | journal tool/call | stream llm_start | fixed calls |
|---|---|---:|---:|---:|---:|---:|
| U06 (T-288) | FAIL/stalled | 11 | 11 | 12 | 12 | **12** |
| U09 (T-292) | FAIL/stalled | 20 | 20 | 21 | 21 | **21** |
| U07 | PASS/ok | 3 | 3 | 3 | 4 | 3 |
| U08 | FAIL/error | 3 | 3 | 3 | 3 | 3 |
| U10 | FAIL/error | 7 | 7 | 7 | 7 | 7 |
| U11 | PASS/ok | 1 | 1 | 1 | 2 | 1 |
| U12 | FAIL/error | 11 | 11 | 11 | 11 | 11 |
| U01/U02/U04/U05 (T-288) | PASS/error | 3/9/3/4 | 3/9/3/4 | 3/9/3/4 | 4/9/4/5 | 3/9/3/4 |
| U03 (T-288 direct no-tool) | PASS/ok | 1 | 1 | 0 | 1 | 1 |

- Root cause: loopmod records `tool/call`, `tool/result`, then `step`, then `usage`; on the **STALL_STOP** branch it breaks immediately after `tool/result`, before the post-step `usage` record. `room_ui.aggregate_metrics` and `telemetry._usage_and_provider` counted **usage events only**, so the last completed model/tool round was dropped (U09 20 vs 21; U06 11 vs 12). The stream `llm_start` count comes from `model/reply` and is 21 for U09; raw journal has 21 tool pairs.
- Semantics audit: `calls` counts **tool rounds** for tool tasks (docs/BIG-TASKS-T157: calls = число tool-вызовов); a normal PASS row with a final prose answer has one more `llm_start` than `calls` (U07 4 vs 3; U11 2 vs 1) and that is pre-existing intended accounting, unchanged. Direct no-tool U03 legitimately has one usage event / `calls=1` with zero tool calls. FAIL/error truncation rows already had usage==toolcalls and are unchanged. Thus `max(usage-bearing rounds, tool/call events)` fixes only the missing stalled round without inflating normal rows or M1 1-call direct metrics.
- Raw rows are frozen: T-292 row/telemetry still say 20 and T-288 U06 says 11; this task does not rewrite raw T-288/T-292 evidence or T-293 adjudication. The corrected derived value from U09 raw journal is 21; future room_ui/telemetry output uses 21.

## Fix (minimal host-only)

- `bin/room_ui.py`: `metrics_from_usage_payloads(payloads, tool_calls=0)` now returns `calls = max(usage-bearing calls, tool_calls)` (and handles tool calls with no usage without fabricating usage/cache). `aggregate_metrics(journal)` counts `tool/call` records and passes the lower bound.
- `bin/telemetry.py`: `_usage_and_provider` counts `tool/call` records and sets telemetry `calls = max(usage calls, tool_calls)` when either is seen; token/provider fields remain derived from usage only (unchanged/null when absent).
- No loopmod/accept changes; no sealed/gates edits; raw answers/bank/prompts untouched; no active/GUI/restart; no live LLM ask.

## Regression / evidence

- Exact raw fixtures copied byte-identical: `tests/fixtures/t295_u09_journal.bin`, `t295_u09_stream.jsonl`, `t295_u06_journal.bin`, `t295_u06_stream.jsonl` (hashes match T-292/T-288 raw).
- New `tests/t295_calls_metric_cases.py` **35/35**: U09 room_ui=21, telemetry=21; U06 room_ui=12, telemetry=12; all 12 raw rows expected counts; direct U03=1; metrics helper direct usage=1; empty=0; tool-only lower bound=2 with usage None. `test_contracts.py` **92/92**; `test_accept.py` **41/41**; py_compile rc0.
- Before/after audits: calls-audit-before.json/.txt (current room_ui/telemetry U09=20, U06=11) → calls-audit-after.json/.txt (U09=21, U06=12; current room_ui/telemetry mismatch lists empty; all other rows unchanged).
- BUG-026 closed in `C:\111\herness-lab\ISSUES.md` (host calls metric fix, 17.12.2026) with note that raw rows are frozen and not rewritten.
- Residual: raw historical rows retain their original reported values; T-293/T-289 adjudication metrics for U09/U06 used those frozen values; no retrospective rewrite, no rerun; any future corrected aggregate must use the fixed host derivation. No active/runtime effect until a future ask; active 8791 process was not restarted or queried by this task.
- Evidence: `REPORT.md`, calls-audit-before.json/.txt, calls-audit-after.json/.txt, `audit_calls.py`, `t295-tests.txt`, `test-contracts.txt`, `test-accept.txt`, `ISSUES-after.txt`, `code.diff`, `summary.json`.
