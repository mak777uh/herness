# T-271 — E-0210 pilot: default vs low reasoning_effort (n=4/arm)

**Verdict: PASS (execution/decision); NO PILOT SIGNAL; reject reasoning_effort=low for now; default/provider unchanged; M1 remains PARTIAL.**

## Run

A0 default (no effort) then P1 `reasoning_effort=low`; same two direct prompts (привеь, расскажи стих) ×2 cycles; n=4 rows/arm; temp 8792/8797+lock; HERNESS_ACCEPT_PROFILE=1; no outcome retries. First A0 setup attempt failed before any rows due a wrong question-bank path (lock/ports freed; empty logdir removed); fixed and ran A0 once, then P1 once. P1 row3 provider outlier 18009ms/22.9s was preserved, not retried. All 8 rows runtime PASS, kind ok, calls=1; telemetry effort A0 null / P1 low; no TOOL/DONE/BLOCKED service markers.

## A0 default rows

| row | prompt | server s | HTTP s | total ms | provider ms | room ms | enqueue ms | wall−warm_ask ms | out/reason tokens |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | привеь | 6.7 | 6.81 | 6008 | 2224 | 517 | 1241 | 2026 | 45 / 36 |
| 2 | стих | 8.4 | 8.42 | 7589 | 3976 | 523 | 1099 | 1991 | 209 / 112 |
| 3 | привеь | 7.3 | 7.36 | 6480 | 3164 | 453 | 1065 | 1798 | 61 / 52 |
| 4 | стих | 8.0 | 8.10 | 7303 | 3676 | 528 | 1222 | 1877 | 214 / 117 |

A0 medians: server 7.7s, HTTP 7.7s, total **6891.5ms**, provider **3420ms**, room 520, enqueue 1160.5, wall−warm_ask 1934, host_total 3620.

## P1 low rows

| row | prompt | server s | HTTP s | total ms | provider ms | room ms | enqueue ms | wall−warm_ask ms | out/reason tokens |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | привеь | 7.2 | 7.27 | 6403 | 2508 | 528 | 1311 | 2056 | 9 / None |
| 2 | стих | 8.6 | 8.64 | 7719 | 3588 | 577 | 1289 | 2265 | 193 / 76 |
| 3 | привеь | 22.9 | 23.00 | 22187 | 18009 | 777 | 1343 | 2058 | 26 / 18 |
| 4 | стих | 8.8 | 8.91 | 8032 | 4096 | 577 | 1262 | 2097 | 225 / 95 |

P1 medians: server 8.7s, HTTP 8.8s, total **7875.5ms**, provider **3842ms**, room 577, enqueue 1300, wall−warm_ask 2077.5, host_total 4033.5.

## Paired result / decision

Paired P1−A0 provider: +284, −388, +14845, +420 ms; **P1 lower in 1/4 pairs** (need ≥3/4). Provider median P1/A0 = **1.123** (need ≤0.75). Total median P1 7875.5 > A0 6891.5 (need lower). All automatic runtime/format guards pass, but the prereg's blind/independent manual quality guard was **not satisfied** (same agent saw arm labels; substantive review pass only). Therefore **NO PILOT SIGNAL**; per E-0210: reject low for now, default unchanged, no rollout, no M1 PASS, M1 PARTIAL. No larger prereg is justified by this pilot; separate host worker/Python launcher remains a separate option only if approved.

## Quality/cost notes

Manual review (quality-review.json): all answers nonempty, no service markers, no refusals/truncation; A0 greeting natural and original autumn poems; P1 greeting natural (row3 «Привет! Что нужно?» curt minor tone note), poems actual Pushkin/Tyutchev excerpts, relevant; no substantive quality failure observed, but reviewer is not independent/blind (prereg deviation). Token use: A0 output sum 529 / reasoning known sum 317; P1 output sum 453 / reasoning known sum 189 with one None; token use lower in P1, but provider/total latency worse including the 18009ms outlier; cost proxy is not favorable. No monetary tariff claim; no extra calls/retries/budget changes.

## Scope / checks

No default/provider/prompt/budget/retry/threshold/active/existing-sealed changes; no code changes; E-0210 registry closed with conclusion; coverage M1 updated PARTIAL with backup; prereg/lab validation OK; seal/pointers 0. Evidence raw A0/P1 rows/journals/streams/debug logs, analysis.json, quality-review.json, attempts.json, host-probes.jsonl, scripts; CI pending at finalize.
