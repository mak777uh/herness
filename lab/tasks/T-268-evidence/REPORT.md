# T-268 — M1 after audit fixes: quantitative breakdown and controlled next experiment

**Verdict: PASS (review); M1 remains PARTIAL — 080039 3/3 PASS, strict 44, but all rows >4 s. No code or threshold changes.**

## 080039 saved rows (no new live calls)

| row | server s | HTTP s | total ms | enqueue ms | warm_ask ms | provider ms | room ms | wall−warm_ask ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 direct | 6.0 | 6.08 | 5560 | 1428 | 2345 | 2000 | 345 | 1787 |
| 2 direct | 5.9 | 5.89 | 5413 | 1007 | 3070 | 2744 | 326 | 1336 |
| 3 count strict | 7.1 | 7.13 | 6664 | 786 | 4368 | 2224 | 2144 | 1510 |

Direct medians: server 6.0 s, HTTP 5.985 s, total 5486.5 ms, enqueue 1217.5, warm_ask 2707.5, provider 2372, room 335.5, wall−warm_ask 1561.5, host_total 3114.5 ms. Provider share 36.0/50.7/33.4%; host_total 3560/2669/4440 ms. Under prior E-0195 diagnostic (>=60% or >=2500 ms) 1/3 rows is provider-bound (row2 2744 ms), 2/3 host+provider. Warm_boot 6762 ms is daemon boot metadata, not per-request.

## Comparisons / limits

- 071244: 3.4/4.7/6.2 direct median 4.0 s (HTTP 4.065); 073233: 4.5/6.9/38.3 direct median 5.7 s. 073233 row3 outlier: wall 37527 vs warm_ask 3477 → ~34050 ms post-warm residual; not typical of 080039 (post-warm residual 1.3–1.8 s) and pre-T-267 finalization. Do not mix it into the fresh median.
- 080039 vs 071244: enqueue 0.44–0.51→0.79–1.43 s; wall−warm_ask 0.7–1.5→1.3–1.8 s; provider median 1852→2224 ms; direct room 170–201→326–345 ms; warm_boot metadata 4552→6762. Host phases elevated, provider also high; n=3 and ambient load cannot separate code from noise.
- Current host child-start microbench: pwsh -NoProfile 819.6/613.9/695.8 ms; python child 91.7–135.4 ms. Even deleting all measured pwsh startup gives upper-bound arithmetic 5.56−0.82=4.74, 5.41−0.82=4.59, 6.66−0.82=5.84 s — not enough alone.
- Saved telemetry does not split enqueue into room_ui prep / child spawn / pwsh startup / accept-run prelude, nor wall−warm_ask into pre-warm / accept / finalization. No low-risk micro-fix is obvious; M1 remains PARTIAL. No metric boundary, threshold, prompt, budget, retry or gate changes.

## Next action: sealed prereg E-0209 + M1-CONTROLLED-PLAN.md

E-0209 lab/prereg/M1-LATENCY-SPLIT-R1.json (sealed; registry 210 experiments / 199 preregs / sensitivity 199/199): controlled mock block (local fixed reply, no key/network, temp 8792/8797+lock, same 2 canonical direct questions, 2 cycles) vs real block; HERNESS_ACCEPT_PROFILE=1 phase logs enqueue→child spawn→accept-run start→before/after warm→after accept→after finish; child-start/queue probes; pre-agreed decision rules (mock >4→host path first; mock ≤4 real >4→provider/rounds; startup >0.5→persistent worker/Python launcher separate A/B; unexplained wall−warm_ask→add opt-in timestamps). No p95 on n=4–8, no retry-until-PASS, no threshold relief. Full protocol in M1-CONTROLLED-PLAN.md.

## Scope/verification

No code changes; no active/sealed(existing)/loopmod/accept/gates changes; E-0209 is a new sealed prereg (allowed for plan). M1 coverage updated (status PARTIAL, notes/evidence; coverage-before/after saved); ISSUES note added. seal 0, pointers 0, prereg rc0, lab validate OK. CI pending at finalize; T-267 7603af9b gates 49979529726 success; T-268 no code. Evidence: lab/tasks/T-268-evidence/.
