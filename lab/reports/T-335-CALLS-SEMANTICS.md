# T-335 — HP-42/Q-18 calls semantics audit (stream llm_start vs row calls)

**Status: PASS audit + documented expected semantics + pinned tests; no behavior change required.** The apparent normal-row "undercount" is the pre-existing T-295 definition: for normal tool runs `calls` counts **tool/usage-bearing rounds**, while `llm_start` counts every completed **model reply**, including the final prose answer after the tool loop. T-295/T-334/accept/telemetry outcomes are unchanged.

## Audit scope (existing data only; no /ask)

15 rows: T-288 U01–U06, T-292 U07–U12 (raw journals+streams+rows), T-334 journals 1–3 (refusal/refusal/direct-passwd). For every row I counted journal events (`model/reply`, `usage`, `tool/call`) and stream events (`llm_start`, `tool_call`, `usage`).

- **`stream llm_start == journal model/reply` in all 15 rows.** `bin/stream_base.py::_events_from_journal` emits `llm_start` from the `model/reply` journal payload; the stream is a post-run journal projection, not an independent provider counter.
- **Retries:** `core-rs/src/model.rs::complete` retries retryable transport failures up to 2 times; on a retry `self.retried = true` and `last_usage()` returns None. There is no per-attempt journal/stream event; one successful completed model turn produces one `model/reply`/`llm_start`. Thus `calls` measures completed model/tool turns, not HTTP attempts/retries. No retry evidence exists in these journals/streams.
- **Normal rows with one extra model reply:** T-288 U01/U04/U05, T-292 U07/U11 and T-334 direct-passwd show `model/reply = llm_start = calls + 1`, with `tool/call = usage = calls`. The extra reply is the final prose answer after the tool loop (direct-final path; no usage record because it is not a tool round). Row, room_ui and telemetry calls remain the T-295 value: 3/3/4/3/1 and T-334 2. This is **expected semantics**, not a lost call.
- **Stalled rows (T-295 fix):** T-288 U06 and T-292 U09 have model/reply=tool/call=12/21, usage=11/20; calls=12/21 via `max(usage, tool/call)`; preserved.
- **Direct no-tool:** T-288 U03 has model/reply=usage=1, tool/call=0; calls=1; preserved.
- **Refusal-only exception (T-334):** journals 1/2 have model/reply=1, usage=0, tool/call=0; calls=1 via the T-334 refusal-only lower bound (no tool rounds). Direct-passwd stays calls=2 despite 3 model replies (2 tool rounds + final prose); preserved. Full counts and row checks are in lab/tasks/T-335-evidence/audit.log.

## Decision / root cause

`calls` is **not** defined as `llm_start` count. T-295 explicitly documents the intended accounting: calls = tool rounds for tool tasks (usage-bearing rounds, with tool/call lower bound), direct no-tool uses its usage round; T-334 adds one refusal-only model round when no usage/tool exists. The historical stream-3 example (3 llm_start, row calls=2) is the final prose reply after two tool calls — documented expected semantics. I did not change room_ui/telemetry/loopmod/accept or historical rows. If a product/owner metric wants all completed model replies (or HTTP attempts), that is a new field/definition (separate decision), not a silent correction of this metric.

## Tests/evidence

- New tests/t335_calls_semantics_cases.py **54/54**: audits all 12 T-288/T-292 rows plus T-334 journals, stream==model/reply, calls=max(usage,tool/call) normal/stalled, refusal-only exception, final-prose extra reply, static stream/retry source checks.
- Wrapped in tests/test_contracts.py: contracts **94/94**; T-295 **35/35**; T-334 **13/13**; accept **41/41**; journal_usage **21/21**; t255 **42/42**.
- No runtime code change (only new test + wrapper); no loopmod/accept/policy/capability change; no new rights/network; no /ask; historical T-288/T-292/T-334 rows/streams untouched.
- Evidence: lab/tasks/T-335-evidence/ (audit_calls.py, audit.log, t335-cases.log, test-contracts.log, t295.log, t334.log, test-accept.log, test-journal-usage.log, t255.log, build/run logs); report mirror in herness-lab reports. QF-hold T-317 NO-GO; T-318 blocked.

## Remaining owner decision

If "calls" should count all completed model replies including final prose (so U01=4, U04=4, U05=5, U07=4, U11=2, T-334 direct=3) or HTTP attempts, introduce a separate explicit metric/definition and owner-approved migration; do not reinterpret T-295 historical rows/claims silently. T-295/T-334 current metrics remain as documented.
