# T-275 — M1 host-worker/Python launcher: separate feasibility + sealed prereg (plan only)

**Verdict: PASS (feasibility/plan/prereg only); M1 remains PARTIAL; zero host-worker or LLM calls; zero implementation.** Start HEAD 0a4270ae; no active/deploy/default/provider/prompt/budget/existing-sealed/loopmod/accept/gates/owner-gated launcher/recovery changes. New sealed prereg E-0211: lab/prereg/M1-HOST-WORKER-R1.json (sha256 in prereg-sealed.txt).

## Honest M1 answer

**NO — this host candidate cannot close M1 alone.** T-269 real total 4955/7146/5088/6004ms (median 5546), provider median 2326ms; T-271 A0 real total median 6891.5ms, provider median 3420ms. The max observed pwsh child startup is 819.6ms (T-268 microbench; T-269 probes 614.5–747.1ms); Python child is 91.7–135.4ms. Even optimistically subtracting 819.6ms from every real row leaves T-269 rows 4135.4/6326.4/4268.4/5184.4ms (median 4726.4) and T-271 A0 rows 5188.4/6769.4/5660.4/6483.4ms (median 6071.9), all >4s; even unrealistically removing the entire median enqueue (1089ms) gives T-269 median 4457ms >4s. Host-worker must be a margin-only candidate; provider/rounds must improve separately; 4.0s threshold unchanged.

## Feasibility / what would change (not implemented in T-275)

- Current path: `bin/room_ui.py:686-693` spawns `pwsh -NoProfile -File core-rs/accept-run.ps1` per ask; `bin/telemetry.py:90-111` records `enqueue_to_worker_ms` from enqueue to accept worker start.
- A thin Python wrapper that still spawns pwsh per ask gives no gain and is rejected. The only viable bounded candidate is a **temp-only persistent host worker / Python launcher**: one long-lived Python supervisor starts one warm accept executor per block and dispatches fixed ask jobs over a local protocol; no per-ask pwsh child; same accept-run orchestration, strict/claim/verdict, stream, journal, T-267 finalization separation, stdout/exit code and telemetry contract; per-job state reset; one bounded worker with cleanup. It would require a nontrivial temp-copy warm executor/refactor; T-275 implements none.
- Sealed E-0211 A/B (future, only after separate approval): A0 current pwsh vs H1 persistent worker; same two direct prompts (привеь, расскажи стих) ×2 cycles = n=4 rows/arm pilot; temp 8792/8797+lock; HERNESS_ACCEPT_PROFILE=1; local fixed short-reply upstream/temp bridge only (zero real provider calls; no network/provider keys); same profile/tools/budget; arm order pre-chosen/recorded (one block/arm cannot be ABBA; pilot limitation); no retries; all raw rows/stream/telemetry/debug preserved. Real-provider validation is explicitly outside E-0211 and needs its own prereg.
- Primary metric: enqueue_to_worker_ms median + paired rows; co-primary total_ms/server/HTTP; secondary host_total, wall, first_feedback, tokens/calls, PASS/kind/answer/stream/finalization parity.
- **Decision:** (1) pre-A/B feasibility/parity gate must be green in temp only (offline tests for verdict/kind/answer/structured fields/stream/telemetry/finalization equivalence, repeated asks/no stale state, timeout/crash/cleanup, no active file changes, owner-auth/break-glass/recovery tests unchanged, fixed job envelope/no shell, no secrets, no residual process). If gate fails or active/owner-gated launcher/recovery changes are required → honest stop/no A/B. (2) Host pilot signal only if all guards pass AND enqueue median(H1) ≤ median(A0) − 300ms AND ≥3/4 paired rows lower enqueue AND total median(H1) < median(A0). Signal only justifies a larger separate prereg; no rollout/default/active change; no M1 PASS on n=4. (3) No signal/guard failure → reject candidate for now; keep current per-ask pwsh path; M1 PARTIAL. (4) Stop immediately on FAIL/UNKNOWN/calls≠1/retry/stale state/quality/format/cost/secret/active/owner-gated violation; preserve all rows; no p95/mass requests.
- Quality/cost guards: automated PASS/kind/calls=1/no service markers/nonempty/fixed prompt order + stream/finalization parity; manual blind/independent review (natural greeting; actual short Russian poem; any substantive loss rejects; unavailable blind reviewer = guard unmet and no signal); record tokens/calls/provider/enqueue/wall/total/host_total, no extra calls/retries/budget/allowance changes, one bounded worker/no residual process, no monetary tariff claim.

## Recovery / owner-auth / security risks

- Persistent host entrypoint could bypass launcher/safe-mode/active-guard/owner-auth/break-glass: temp-only prototype, no active launcher/recovery/owner-auth edits, no auto-start/service, fixed ask envelope no generic shell, owner-gated tests unchanged; production integration owner-gated/out of scope (T-273 R1–R10 gaps remain).
- Owner-auth credentials/passphrases never in worker/env/logs; no new permissions; S13/write/shell unchanged; rescue check/break-glass/safe-mode untouched; any needed owner-gated change → stop.
- Long-lived process can leak env/CWD/journal/state/exit across asks: per-job reset + parity/repeat/timeout/crash tests; worker failure preserved as FAIL/UNKNOWN without retry; T-267 separation preserved.
- Provider/key isolation: local fixed mock upstream only; no real provider/key/network; no secrets in room/logs; temp bridge only.
- Lifecycle: one bounded worker per block; explicit shutdown/timeout/kill; post-run process/listener/lock cleanup; no daemon.

## Checks / evidence

- Sealed prereg E-0211: lab/prereg/M1-HOST-WORKER-R1.json + sha256; bin/prereg.py check rc0 (201 preregs, sensitivity 201/201); lab validate rc0 (212 experiments); E-0211 open (no execution); zero calls in T-275.
- Arithmetic from T-268 microbench/T-269/T-271 only: analysis.json; full plan HOST-WORKER-PLAN.md; prereg-sealed.txt; prereg-check.txt; lab-validate.txt; code.diff/scope-check.txt (no active/room/rescue/owner-auth/default files changed).
- No active/GUI/intake/state/write/shell/S13 changes; no new agents; no existing sealed/default/provider/prompt/budget/retry/threshold changes.
