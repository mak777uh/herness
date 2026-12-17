# T-270 — provider/effort candidate prereg (E-0210) + separate host worker option

**Verdict: PASS (review/plan); M1 remains PARTIAL. Zero new provider/mock calls; no default/provider/prompt/budget/retry/threshold changes; no active or existing-sealed changes.**

## Current config read (no secrets)

Default model deepseek-v4.1-flash; profiles.json default tools=true, steps=6, max_tokens=8000. Active bridge command line shows gateway host token-plan.maas.qwencloudapi.com (compatible chat completions; host only; no key/token values read/printed). `room_ui.py` accepts only `low|medium|high`; e2e-headless has optional `-ReasoningEffort`; `warm_room.py` forwards criteria/env `HS_REASONING_EFFORT`; main.rs sets it only for those values. Current default is no reasoning_effort; T-269 real rows show `reasoning_effort: null`, calls=1, reasoning tokens 30/146/29/19, provider 1900/3896/1732/2752ms. Safe snapshot: config-snapshot.json.

## E-0210 — separate sealed provider/effort prereg (plan only)

**lab/prereg/M1-PROVIDER-EFFORT-R1.json** (sealed) + PROVIDER-EFFORT-PLAN.md. **Only** provider/effort candidate: **A0 default** (no reasoning_effort) vs **P1 low** (`reasoning_effort=low` via existing -ReasoningEffort). Same two canonical direct prompts (привеь, расскажи стих), same model/endpoint/prompt/budget, 2 cycles = **4 rows per arm**; temp 8792/8797+lock, HERNESS_ACCEPT_PROFILE=1; **n=4 pilot, no p95, no retries/retry-until-PASS, no mass requests**. T-270 executes zero calls; this is a future successor plan.

**Quality/format/cost guards:** every row runtime PASS/kind ok/calls=1, nonempty natural answer, no TOOL/DONE/BLOCKED service markers, no truncation/refusal; manual blind semantic review per prompt (greeting natural; actual short Russian poem) — any quality degradation rejects even if faster; record output/reasoning/total tokens, calls, provider/room/wall/total/seconds and allowance; no extra calls/retries/budget changes; tokens not money. **Decision:** stop/no-go on any quality/format/cost/request/error/calls≠1 failure; **pilot signal only if** all guards pass AND provider median(P1) ≤0.75×provider median(A0), at least 3/4 paired rows lower provider_ms, AND total median(P1) < total median(A0). That justifies only a larger separate controlled prereg; no default rollout, no M1 PASS claim. If provider improves but not all rows ≤4s: only provider-signal; if all ≤4s but quality mixed: reject. No signal/guard fail → reject low for now, default unchanged, M1 PARTIAL. Limitations: n=4, provider nondeterminism/cache/ambient, low may be ignored or degrade quality, direct M1 only; strict count/M2/tools/complex tasks out of scope. No host timing mixed in.

## Host worker/Python launcher — separate

HOST-WORKER-OPTION.md is separate from E-0210 and not an arm: T-269 child probes pwsh 614–747ms, enqueue 934–1106ms, mock host path 3.3–3.7s ≤4; real provider delta +2248ms dominates; persistent worker/Python launcher could add margin only, requires its own prereg/approval/tests and must preserve bridge/token isolation, accept/stream/telemetry semantics, temp lock, no active changes, and reduce a named host phase (not metric boundary). Not implemented; not mixed with provider A/B.

## Checks

E-0210 sealed; prereg check 200/200 sensitivity rc0; lab validate 211 experiments OK; zero new calls; default/provider untouched; T-269 evidence CI fix 45f4f5c2 in progress at finalize (bridge address sanitized; local bridge policy 0, bridge_profile 12/12); T-270 evidence committed separately. Evidence: lab/tasks/T-270-evidence/.
