# T-268 — M1 after audit fixes: quantitative breakdown and controlled next experiment

Status: review/prereg/plan only. **M1 remains PARTIAL / NOT MET** (080039: 3/3 PASS and strict, but all 3 rows >4 s). No code, threshold, prompt, budget, retry, loopmod, accept, gates, active or existing-sealed changes. New sealed prereg: **E-0209 lab/prereg/M1-LATENCY-SPLIT-R1.json**.

## 1. What the saved rows say (no live calls)

Source: result.json rows (embedded telemetry) for 080039, 073233, 071244; full derived table in latency-analysis.json. `warm_boot_ms` is daemon boot metadata already complete before the ask; it is **not** added to per-request M1 and is constant within a run.

### Fresh 080039 (3/3 PASS, strict 44; server / HTTP both >4 s)

| row | question | server s | HTTP s | total ms | enqueue ms | warm_ask ms | provider ms | room ms | wall−warm_ask ms |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | привет (direct) | 6.0 | 6.08 | 5560 | 1428 | 2345 | 2000 | 345 | 1787 |
| 2 | стих (direct) | 5.9 | 5.89 | 5413 | 1007 | 3070 | 2744 | 326 | 1336 |
| 3 | count 44 (strict PASS) | 7.1 | 7.13 | 6664 | 786 | 4368 | 2224 | 2144 | 1510 |

- Direct rows median: server 6.0 s, HTTP 5.985 s, total 5486.5 ms, enqueue 1217.5, warm_ask 2707.5, provider 2372, room 335.5, wall−warm_ask 1561.5, host_total=total−provider 3114.5 ms.
- Host_total is 3560 / 2669 / 4440 ms (host share 64.0 / 49.3 / 66.6%; median 64.0%). Provider is 2000 / 2744 / 2224 ms (36.0 / 50.7 / 33.4%). Under prior E-0195 diagnostic (>=60% total or >=2500 ms), **1/3 is provider-bound** (row 2, 2744 ms); **2/3 host+provider**. No row is within 4 s.
- `enqueue_to_worker` = room_ui enqueue → accept-run started: 786–1428 ms. A current-host child-process microbench (`pwsh -NoProfile -Command exit 0`) was **614–820 ms** (819.6/613.9/695.8; `python` child 91.7–135.4); `microbench.json`. Thus PowerShell startup alone is a large share of enqueue, but removing all of it is not sufficient: 5.56−0.82=4.74, 5.41−0.82=4.59, 6.66−0.82=5.84 s (upper-bound arithmetic; not an implementation).
- `wall−warm_ask` = accept-run pre-warm setup + accept + finalization residual: 1336–1787 ms. Saved telemetry has no subphase split, so this is **not** proven to be pure finalization or pure preflight.
- `room` for direct rows is 326–345 ms; count is 2144 ms and includes tool/loop work. M1 direct chat and M2/count are distinct; do not average count into M1.

### Comparison (direct rows; all 3 rows where noted)

| stamp | server s (3 rows) | direct median server/HTTP s | enqueue direct ms | provider direct ms | direct room ms | warm_boot ms |
|---|---|---:|---:|---:|---:|---:|
| 071244 | 3.4 / 4.7 / 6.2 | 4.0 / 4.065 | 507.5 | 2032 | 185.5 | 4552 |
| 073233 | 4.5 / 6.9 / 38.3 | 5.7 / 5.695 | 607.5 | 3160 | 233.5 | 4851 |
| 080039 | 6.0 / 5.9 / 7.1 | 6.0 / 5.985 | 1217.5 | 2372 | 335.5 | 6762 |

- 073233 row3 is a **38.3 s outlier**: wall 37,527 ms vs warm_ask 3,477 ms → post-warm wall residual ~34,050 ms; this dominates its total and is not the 080039 profile. It coincides with pre-T-267 finalization behavior; T-267 separated delivery/telemetry, and 080039 shows no such outlier (wall−warm_ask 1.3–1.8 s). Do not mix it into a 3-row median.
- 080039 vs 071244: enqueue 0.44–0.51 → 0.79–1.43 s; wall−warm_ask 0.7–1.5 → 1.3–1.8 s; provider median 1852→2224 ms; direct room 170–201→326–345 ms; warm_boot metadata 4552→6762 ms. Host phases are elevated, but provider is also high and n=3 cannot separate ambient OS load/scheduler from code or provider variance.
- 080039 runtime correctness is good: 3/3 PASS, strict 3/3 PASS (44), calls 1; no UNKNOWN/finalization errors. So the remaining M1 issue is latency only, not a gate/format regression.

## 2. Why no low-risk host micro-fix is implemented in T-268

The 080039 residual is **mixed host + provider**: host_total ≥2.67 s in every row, enqueue includes a 0.61–0.82 s child PowerShell startup, wall−warm_ask is 1.3–1.8 s but unsplit, and provider alone is 2.0–2.74 s. Removing only the measured pwsh startup (already no-profile) leaves every row >4 s; changing `seconds`/`wall`/`total` boundaries or stopping adding a component would be metric gaming and is forbidden. Swapping/replacing the PowerShell launcher or adding a resident worker is a medium-risk host change and cannot be justified without the phase split. Therefore T-268 records the quantitative case and the controlled experiment instead of shipping a speculative fix. M1 stays PARTIAL.

## 3. Controlled next experiment — E-0209 (plan)

1. **Baseline (already saved):** use 080039 rows and 073233/071244 comparisons; do not rerun until the protocol below is ready. Preserve exact server/HTTP seconds, total/wall/warm_ask/provider/room/enqueue, warm_boot as metadata only.
2. **E0 phase instrumentation (host-only, opt-in, temp):** enable `HERNESS_ACCEPT_PROFILE=1`; copy `runs/accept/accept-debug.log`, journal, stream, telemetry, result from every row. Add opt-in timestamps if needed (separate approval if code changes): room_ui enqueue → child spawn → accept-run start (`acceptStarted`) → before_warm → after_warm → after_accept → after_finish; record first_feedback and monotonic intervals inside each process. Do not subtract unsynchronized clocks across processes; do not change existing wall/total/seconds boundaries.
3. **M0 mock block:** isolated temp room on 8792/8797+lock with a local fixed short-reply provider/replay (no real provider key/network, no active); same two canonical direct-chat questions in the same fixed order, 2 cycles (4 rows); same prompt/budget/retries; PASS/calls=1 required. This isolates host+room latency without provider network time.
4. **R0 real block:** same sequence/prompt/budget, real provider, 2 cycles on the same temp platform; no retries on failures; save all raw rows even if >4 s or FAIL. Pair/ABBA-randomize block order if feasible; record ambient child-process startup (`pwsh`/`python`) and queue length before each block.
5. **Decision rules (pre-agreed):**
   - mock total median >4 s with PASS/calls=1 → host path first (enqueue/worker/accept/finalization), not prompt/provider;
   - mock ≤4 s and real >4 s with delta ≈ provider delta → provider/rounds-bound; only a separately preregistered provider/effort candidate is relevant, don't sell a host fix;
   - enqueue→child spawn/PowerShell startup >0.5 s in E0 → persistent worker or Python launcher is a candidate for a separate controlled A/B (medium-risk, not T-268);
   - wall−warm_ask >1 s unexplained after phase split → add opt-in timestamps, target the named phase; never change metric boundaries;
   - no stable phase gain or no ≤4 s evidence → M1 stays PARTIAL; no threshold weakening, no claim from 3 rows, no p95 on n=4–8, no retry-until-PASS.
6. **Cost/risk:** E0 instrumentation is low-risk/host-only; M0 mock 4 rows uses no real provider; R0 real 4 rows uses existing normal budget (2 cycles, no retries); total temp-only, no active/sealed/accept/gates. A candidate touch to active/sealed requires separate prereg/approval and must not be part of this experiment.

## 4. Evidence map

- latency-analysis.json (derived rows, formulas, comparisons)
- microbench.json (child pwsh/python startup samples)
- analyze_latency.py (reproducible; reads saved result rows only)
- E-0209 sealed prereg + M1-CONTROLLED-PLAN.md
- M1 coverage remains PARTIAL; no coverage threshold change.
