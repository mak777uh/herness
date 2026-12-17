# T-269 — E-0209 controlled M1 latency split: mock vs real

**Verdict: PASS (execution/decision); M1 remains PARTIAL. Decision per pre-agreed E-0209 rule: provider/rounds-bound; no code fix.**

## Controlled run

Two same direct prompts (привеь, расскажи стих) ×2 cycles per block, temp 8792/8797+lock, one mock block then one real block, HERNESS_ACCEPT_PROFILE=1, no outcome retries. Mock: temp-only bridge at host LAN 192.168.112.1:8790 with local fixed upstream on 127.0.0.1:8795 (no real key/network); active bridge remains 127.0.0.1:8790. First mock setup attempt failed at bridge bind without --allow-remote with zero e2e rows; temp-only fix, then executed once. Real ran once. All 8 rows PASS/calls1; no failures/retries.

## Rows

### Mock (local fixed provider)

| row | server s | HTTP s | total ms | enqueue ms | provider ms | room ms | wall ms | host_total ms |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 3.7 | 3.75 | 3107 | 1084 | 84 | 353 | 2023 | 3023 |
| 2 | 3.5 | 3.52 | 2887 | 930 | 88 | 372 | 1957 | 2799 |
| 3 | 3.4 | 3.44 | 2802 | 938 | 72 | 360 | 1864 | 2730 |
| 4 | 3.3 | 3.38 | 2760 | 925 | 68 | 355 | 1835 | 2692 |

Mock medians: server 3.5s, HTTP 3.5s, total 2844.5ms, enqueue 934, provider 78, room 357.5, wall 1910.5, host_total 2764.5; **4/4 ≤4s**.

### Real provider

| row | server s | HTTP s | total ms | enqueue ms | provider ms | room ms | wall ms | host_total ms |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 5.6 | 5.66 | 4955 | 1073 | 1900 | 368 | 3882 | 3055 |
| 2 | 7.8 | 7.9 | 7146 | 1091 | 3896 | 437 | 6055 | 3250 |
| 3 | 5.8 | 5.87 | 5088 | 1087 | 1732 | 471 | 4001 | 3356 |
| 4 | 6.7 | 6.71 | 6004 | 1106 | 2752 | 460 | 4898 | 3252 |

Real medians: server 6.2s, HTTP 6.3s, total 5546ms, enqueue 1089, provider 2326, room 448.5, wall 4449.5, host_total 3251; **0/4 ≤4s**.

## Deltas / decision

Median deltas real−mock: seconds +2.7, HTTP +2.8, total +2701.5ms, wall +2539, enqueue +155, warm_ask +2305.5, provider **+2248**, room +91, wall−warm_ask +239.5, host_total **+486.5ms**. Provider delta = 83.2% of total median delta; host path alone (mock) is ≤4s for all four rows. Provider 78→2326ms (median), E-0195 provider-bound 2/4 real rows (rows 2/4 ≥2500ms; mock 0/4). **Per E-0209 rule: mock ≤4s, real >4s, delta dominated by provider → provider/rounds-bound.** No host micro-fix can close real >4s alone; M1 stays PARTIAL; no threshold/prompt/budget/retry changes.

## Phase logs (HERNESS_ACCEPT_PROFILE=1) explain wall−warm_ask

Median phase deltas from accept-run start (ms): mock stream→preflight 438, preflight→before_warm 86.5, prewarm 601.5, before→after_warm 449.5 (~warm_ask 434.5), warm→accept 350.5, accept→finish 544.5, after_finish 1964 (wall 1910.5, measured before telemetry). Real: 513.5, 105.5, prewarm 728.5, before→after_warm 2762 (~warm_ask 2740), warm→accept 416.5, accept→finish 633, after_finish 4510.5. So wall−warm_ask is explained by prewarm+accept+finish; no unexplained >1s. Enqueue ~0.93–1.11s both blocks; child probes (before mock, before real, after real): pwsh 614–747ms, python 98–117ms; listeners active 8790/8791 only, temp 8792/8797 false, lock false. Startup >0.5s confirms persistent worker/Python launcher as a separate controlled host A/B candidate, not a T-269 code change; mock host path already ≤4s.

## Next recommendation (no implementation here)

1. **Provider/effort separate prereg** (primary): real provider is the dominant delta; test a safe existing effort/rounds candidate (e.g. reasoning effort) with same prompts/budget/no retries, preserving quality/strict checks; do not change prompt or threshold and do not call a host fix a provider fix. 2. **Host persistent worker/Python launcher separate A/B** (secondary, from >0.5s child startup and mock 0.93–1.11s enqueue): could add margin but cannot alone meet real ≤4s. Keep M1 PARTIAL; no active/sealed/accept/gates/prompt/budget/retry changes.

Evidence: raw mock/real rows+journals+streams+accept-debug logs in lab/tasks/T-269-evidence/raw/, analysis.json, host-probes.jsonl, attempts.json, scripts; E-0209 registry closed; coverage M1 updated PARTIAL with backups; seal/pointers/prereg checks 0.
