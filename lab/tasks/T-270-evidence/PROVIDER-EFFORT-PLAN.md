# T-270 — provider/effort candidate plan (E-0210, plan only; no default/provider changes)

Prereg: **E-0210 lab/prereg/M1-PROVIDER-EFFORT-R1.json** (sealed; open). **T-270 runs zero new provider/mock requests.** No default/model/provider/prompt/budget/retry/threshold changes; no active/sealed(existing)/loopmod/accept/gates changes. Separate host worker/Python launcher candidate: HOST-WORKER-OPTION.md (not mixed with E-0210).

## Current configuration (read without keys; no secret values copied)

- Default model: `deepseek-v4.1-flash` (profiles.json `default.model` and code fallback). Profile default: tools=true, steps=6, max_tokens=8000.
- Active bridge command line shows provider gateway host `token-plan.maas.qwencloudapi.com` (compatible chat-completions endpoint); no key/token/secret contents were read or printed. Bridge log tail shows only request metadata; do not copy credentials.
- `room_ui.py` accepts `reasoning_effort` only from `low|medium|high`, empty/invalid becomes empty; e2e-headless has optional `-ReasoningEffort`; `warm_room.py` forwards criteria/env `HS_REASONING_EFFORT`; main.rs sets it only for low/medium/high.
- Current default effort: **none/null**; T-269 real rows showed `reasoning_effort: null`, reasoning_tokens 30/146/29/19, provider 1900/3896/1732/2752 ms, all calls=1. No default change is proposed or made.
- T-269/E-0209 baseline: mock (local fixed provider) 4/4 PASS ≤4 s; real default 4/4 PASS 5.6/7.8/5.8/6.7 s; provider median 78→2326 ms (+2248); host_total 2764.5→3251 ms (+486.5); provider/rounds-bound; M1 PARTIAL.

## Candidate and controlled same-prompt A/B (future successor only)

- **A0 control (default):** no `reasoning_effort` field (current default), same model deepseek-v4.1-flash, same endpoint, prompt, tools/budget; two canonical direct prompts `привеь` and `расскажи стих`, fixed order, 2 cycles = **4 rows**.
- **P1 low candidate:** identical setup, only existing `reasoning_effort=low` via e2e-headless `-ReasoningEffort low`; **4 rows**. Only low is in E-0210; medium/high are not screened in this prereg; any later candidate needs its own prereg.
- Temp 8792/8797 + single-flight lock, HERNESS_ACCEPT_PROFILE=1, no active data; e2e-headless temp bank with the same two prompts ×2; save every raw row/journal/stream/telemetry/debug; if affordable, pair/alternate block order (A0 then P1 here is a pilot limitation; do not hide order).
- **No retries on rows**, no retry-until-PASS, no mass requests, no p95 on n=4, no threshold changes; no prompt or budget edits. This is a pilot with n=4 per arm; M1 cannot be declared PASS from it.

## Guards (quality/format/cost first; latency never overrides)

1. **Runtime/format:** every row runtime PASS, kind ok, calls=1, no FAIL/UNKNOWN/UNKNOWN-ish stopped row; raw answer nonempty, no TOOL/DONE/BLOCKED service markers, no refusal template/truncation; same prompts in fixed order. `PASS` alone is not a quality pass.
2. **Semantic/manual blind review:** owner or independent reviewer blind to arm, per prompt; `привеь` must be a natural greeting, `расскажи стих` must be an actual short Russian poem; no nonsense, garbled/English-only/degenerate output. Any substantive quality loss rejects the candidate even if faster; ratings recorded per row.
3. **Cost/budget:** record prompt/completion/reasoning/total tokens, calls, `provider_ms`, `room_ms`, wall/total/seconds, allowance; no extra calls/retries or budget/allowance changes; if faster/cheaper only by degrading quality or increasing errors → reject. No monetary claim unless tariff is known (not used). No host-worker timings mixed into P1.
4. **Failure handling:** provider error, rejected effort value, unexpected retry, calls≠1, any quality/format/cost failure → stop/reject; leave default/provider unchanged and M1 PARTIAL.

## Pre-agreed decision rules (pilot)

- Stop/no-go on any quality/format/cost failure, request rejection, error, calls≠1, retry, or UNKNOWN.
- **Pilot signal only if** all guards pass AND provider median(P1) ≤ 0.75 × provider median(A0), at least 3/4 paired rows have lower `provider_ms`, AND total median(P1) < total median(A0). This justifies only a larger separate controlled prereg; no default rollout, no M1 PASS claim.
- If provider signal without every row total ≤4 s: still only provider-signal; larger prereg must test total/quality/cost with adequate n and the unchanged 4.0 s threshold. If all rows ≤4 s but quality mixed: reject (latency never overrides).
- No signal or guard failure → reject low for now, default unchanged, M1 PARTIAL; consider host worker/Python launcher only under its separate document/prereg (never merge).
- Report every row/paired delta; no post-hoc subgroup search; any deviation is a failed prereg. n=4 is pilot; no p95.

## Honest limitations

- n=4/arm is small; provider nondeterminism, cache/session, ambient host load. `reasoning_effort=low` may be ignored by gateway/model or degrade answer quality; manual review is required. Current gateway/model label is fixed; no other models/provider changes. Only two short direct M1 prompts; strict count/M2, tools and complex tasks are out of this prereg. Tokens/latency are cost proxies, not money. T-270 executes no calls and changes no default. Host worker/Python launcher is separate (pwsh 614–747 ms, but provider delta +2248 ms dominates; mock host path ≤4 s). No active/sealed changes.
