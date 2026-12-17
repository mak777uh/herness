# T-275 — M1 host-worker/Python launcher: separate feasibility + sealed prereg plan

**Status: PLAN ONLY. Zero host-worker/real/mock A/B rows and zero LLM calls in T-275. No implementation. No active/deploy/default/provider/prompt/budget/existing-sealed/loopmod/accept/gates changes; no owner-gated launcher/recovery change. Sealed prereg: lab/prereg/M1-HOST-WORKER-R1.json (E-0211) + sha256.**

## 1. Observed baseline (already saved; no new calls)

- **T-269/E-0209 real block:** server 5.6/7.8/5.8/6.7s (all >4s); total 4955/7146/5088/6004ms (median **5546**); enqueue_to_worker 1073/1091/1087/1106ms (median **1089**); provider 1900/3896/1732/2752ms (median **2326**); host_total median **3251**; PASS 4/4, calls=1. Provider delta real−mock **+2248ms**, host_total delta **+486.5ms**; provider dominates (~83% of total median delta).
- **T-269 mock block:** total 3107/2887/2802/2760ms (median 2844.5), all ≤4s; provider 68–88ms; enqueue median 934ms. Mock host path already meets M1; host candidate cannot be justified by mock pass alone.
- **T-271/E-0210 real pilot:** A0 total median **6891.5ms**, provider median **3420ms**; P1 low worse (7875.5ms/provider 3842ms). Provider/effort is separate; low was rejected/no signal.
- **Host overhead:** T-268 microbench pwsh 613.9/695.8/819.6ms, python 91.7/97.0/135.4ms; T-269 probes pwsh 614.5–747.1ms, python 98.4–116.9ms. `bin/room_ui.py:686-693` spawns `pwsh -NoProfile -File core-rs/accept-run.ps1` per ask; `bin/telemetry.py:90-111` measures `enqueue_to_worker_ms` from enqueue to accept worker start.

## 2. Candidate: what would actually change (future; not T-275)

**A0 control:** unchanged current per-ask pwsh launch path.

**H1 candidate (temp-only): persistent host worker / Python launcher.**

- One long-lived **Python supervisor/launcher** per test block (temp root only) starts one **warm accept executor** once at block start; per-ask asks are submitted to it via a fixed local stdin/stdout job envelope; **no per-ask pwsh child**.
- The warm executor must run the same accept-run orchestration contract: host-side accepted task/criteria, stream_start/phase first feedback, room/QEMU/warm/provider path, journal copy, accept.py strict/claim/verdict, T-267 finalization separation (execution/delivery/telemetry), stdout/exit code, telemetry fields, and cleanup. Per-job state (journal, readiness, env, CWD, exit code, stream) must be reset exactly as in A0; no cross-ask cache.
- A **thin Python wrapper that still spawns pwsh accept-run per ask is explicitly rejected** — it adds startup and removes no pwsh startup. The only viable prototype is a warm executor/worker (likely a temp-copy refactor of the accept-run control flow); this is nontrivial and is not implemented in T-275.
- **Temp only:** prototype in a temp copy/temp root, temp 8792/8797+lock, local fixed short-reply upstream/temp-only bridge, `HERNESS_ACCEPT_PROFILE=1`; active root/GUI/intake, active bridge 8790/8791, repository launcher/recovery files, owner-auth/break-glass/safe-mode, write/shell/S13 are untouched. No real provider calls in E-0211.
- **What does not change:** the two prompts and fixed order, profile/model/tools/max_steps/budget, accept/claim/strict/test semantics, T-267 finalization separation, telemetry schema, active-guard/lock rules, owner-authenticated recovery/launcher behavior, default/provider/prompt/budget/retry/threshold. No new network, no new agents, no auto-start/service.

## 3. Max gain and honest M1 answer

**Max plausible gain from removing only the per-ask pwsh child is bounded by the observed child startup: 613.9–819.6ms** (use 819.6ms as optimistic upper bound in every real row). Python child probes are 91.7–135.4ms; the differential is 519–728ms if one could merely swap interpreter. A persistent worker may avoid the full pwsh startup but adds its own startup/amortization, protocol, and lifecycle cost; expected net gain is ≤~0.8s and can be less.

| Bound | T-269 real rows (ms) | T-271 A0 rows (ms) |
|---|---:|---:|
| Observed total | 4955 / 7146 / 5088 / 6004 (median 5546) | 6008 / 7589 / 6480 / 7303 (median 6891.5) |
| Minus optimistic max 819.6ms | 4135.4 / 6326.4 / 4268.4 / 5184.4 (median **4726.4**) | 5188.4 / 6769.4 / 5660.4 / 6483.4 (median **6071.9**) |
| If entire median enqueue 1089ms were removed (unrealistic; not just child) | median **4457.0** | — |

**NO — this candidate cannot close M1 alone.** Even the optimistic max save leaves all T-269 real rows and the median >4.0s (4726ms), and T-271 A0 median >4.0s (6072ms); provider median is 2326ms (T-269) / 3420ms (T-271 A0). Even removing the whole enqueue median leaves 4457ms >4s. Provider/rounds must improve separately. The threshold 4.0s is unchanged. Host-worker can only be a margin candidate; no M1 PASS is claimed from mock or n=4.

## 4. Bounded temp-only A/B (future, only after feasibility gate + separate approval)

- **Design:** single block of 4 rows per arm: same two direct prompts (привеь, расскажи стих) ×2 cycles, fixed order. A0 current per-ask pwsh; H1 persistent host worker/Python launcher. Same local fixed upstream/temp bridge; no real provider; temp 8792/8797+lock; `HERNESS_ACCEPT_PROFILE=1`; no retries; all raw rows/stream/journal/telemetry/debug preserved.
- **Order:** pre-chosen and recorded before first row; one block per arm cannot be ABBA at n=4 — record as pilot limitation; larger follow-up should use ABBA/more cycles; no post-hoc order selection.
- **Primary metric:** `enqueue_to_worker_ms` (named host phase) median and every paired row. **Co-primary:** `total_ms`, server/HTTP seconds. **Secondary:** `host_total_ms` (total−provider), wall, first_feedback, tokens/calls, PASS/kind/answer/stream parity/finalization. Provider is fixed mock (~ms) so host effect is not confounded.
- **Quality/format/cost guards:** PASS/kind ok/calls=1/no UNKNOWN/FAIL; nonempty answers, no TOOL/DONE/BLOCKED/truncation/refusal, both prompts fixed order; automatic parity of answer/verdict/structured fields/stream/finalization; manual blind/independent review (natural greeting; actual short Russian poem; any substantive loss rejects; if no blind/independent reviewer, guard unmet → no signal); record tokens/calls/provider/enqueue/wall/total/host_total, no extra calls/retries/budget/allowance changes, one bounded worker/no residual process, no monetary claim.
- **n:** n=4 rows/arm pilot (2 prompts ×2 cycles, one block per arm); no p95; no inference beyond pilot; no mass requests.
- **Decision:** (1) pre-A/B **feasibility/parity gate** must be green (temp-only prototype with identical accept/stream/telemetry/finalization semantics; repeat-ask/no stale state; timeout/crash/cleanup; active-guard/recovery/owner-auth tests unchanged; no active file changes; fixed job envelope/no shell; no secrets). If any gate fails or prototype needs active/owner-gated launcher/recovery changes → **honest stop/no-go**, no A/B. (2) **Host pilot signal only if** all guards green AND median enqueue(H1) ≤ median(A0) − **300ms** AND ≥3/4 paired rows lower enqueue AND median total(H1) < median total(A0). Signal allows only a larger separate prereg (more cycles/ABBA/real-provider validation if separately approved); no rollout/default/active change; no M1 PASS on n=4. (3) No signal or any guard failure → reject candidate for now; keep current per-ask pwsh path; M1 PARTIAL. (4) No-go immediately on FAIL/UNKNOWN/calls≠1/retry/semantic/quality/cost/secret/active/owner-gated violation; preserve every row.
- **Real-provider validation is out of E-0211:** E-0211 is mock-only to isolate host phase and spend zero provider calls. A real-provider cross-check would need its own sealed prereg after a host signal and any provider/rounds improvement; this plan cannot assert real ≤4s or M1.

## 5. Recovery / owner-auth / security risks

| Risk | Why it matters | Required mitigation / stop condition |
|---|---|---|
| Persistent privileged host entrypoint | A long-lived worker could bypass launcher/safe-mode/active-guard/owner-auth/break-glass or become a hidden service | Temp-only prototype; no active launcher/recovery/owner-auth edits; no auto-start/service; fixed ask envelope (no generic shell); full owner-gated tests unchanged; any production integration owner-gated and out of scope |
| Owner-gated boundary | Worker might handle passphrases/credentials or change rescue/recovery behavior | No owner-auth credentials/passphrases in worker/env/logs; no new permissions; S13/write/shell unchanged; rescue check/break-glass/safe-mode untouched; needed change → stop |
| Accept/stream/telemetry semantics leak | Long-lived process retains env/CWD/journal/state/exit; stale answers or wrong verdicts possible | Per-job fresh/reset state; parity tests for answer/verdict/kind/structured fields/stream event sequence/telemetry/finalization exit; repeated ask/timeout/crash cleanup; worker failure preserved as FAIL/UNKNOWN, no retry; T-267 separation preserved |
| Provider/key isolation | Host worker could read keys or add network/call cost | Local fixed mock upstream only; no real provider/key/network; no provider secrets in worker/room/logs; no new network; temp bridge only |
| Process lifecycle/recovery | Orphan worker/lock/temp listener can block active guard or next run | One bounded worker per block; explicit shutdown/kill/timeout tests; post-run process/listener/lock cleanup; no persistent daemon |
| Feasibility/implementation size | Refactoring warm accept executor may be larger/higher risk than benefit | Parity gate first; only temp copy; if not bounded or semantic parity cannot be shown → honest stop/no-go |

## 6. T-275 evidence / checks

- Sealed prereg lab/prereg/M1-HOST-WORKER-R1.json (E-0211) + `.sha256`; `bin/prereg.py check` rc0 (201 preregs); `lab validate` experiments 212; zero calls/implementation.
- Arithmetic in analysis.json (from T-268 microbench, T-269 analysis, T-271 analysis only; no new provider/host A/B rows).
- No active/GUI/intake/launcher/recovery/owner-auth/default/provider/prompt/budget/existing-sealed/loopmod/accept/gates changes. No new agents.
- Next: only after separate approval/implementation, temp-only parity tests then (if green) approved A/B; otherwise honest stop.
