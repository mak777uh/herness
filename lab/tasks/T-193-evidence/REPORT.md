# T-193 — OPT-022 controlled A/B: pre-T-189 60992dc vs current 6e7ebf9/5e65e55

**Design:** ABAB alternating same 4 rough cases (bank t182: превет, Ты тут?, как дела???, Ты бот?), 2 cycles; baseline worktree 60992dc; current default repo 6e7ebf9 (runtime c2e1f54/5e65e55); sequential temp 8792/8797+lock; lock free and no other temp/qemu between runs; active GUI 31092 untouched. Baseline worktree needed untracked acc.img/runs-dump/boot copied for runnable copy.

**Results:**
| run | code | verdicts | calls | seconds median | ≤4s | enq med | room med | pre+post med | ff med | provider med |
|---|---|---|---|---|---|---|---|---|---|---|
| A1 | baseline 60992dc | 4/4 PASS | 1 each | 4.4 | 0/4 | 610.5 | 230.5 | 1500.0 | 156.5 | 2096 |
| B1 | current | 4/4 PASS | 1 each | 4.15 | 1/4 | 565.0 | 227.0 | 816.5 | 36.0 | 2262 |
| A2 | baseline 60992dc | 4/4 PASS | 1 each | 4.05 | 2/4 | 561.5 | 184.0 | 867.0 | 142.5 | 2122 |
| B2 | current | 4/4 PASS | 1 each | 4.55 | 1/4 | 713.5 | 284.5 | 957.5 | 42.5 | 2078 |

**Aggregate (8 tasks each):** baseline 8/8 PASS calls1, median 4.3s, 2/8≤4s, enq589, room191.5, pre+post973, ff146.5, provider2096; current 8/8 PASS calls1, median 4.25s, 2/8≤4s, enq609.5, room251.5, pre+post874, ff38.5, provider2262.

**Conclusion:** No T-189 regression. Baseline and current both ~4.0–4.6s (not 7.65/8.15); current lower ff/pre+post, slightly higher room/enq within noise; native stream start improves ff 146.5→38.5. T-190/T-192 host inflation was ambient/transient (current B1/B2 normal). Keep T-189; no revert/fix. OPT-022 remains OPEN (intermittent ambient host slowdown); M1 NOT MET; G2 E-0195 unchanged. CI 6e7ebf9 run 49935011583 success; 202af40/5e65e55 success; T-193 CI pending. Root guard false, lock free, fast rc0 cached 01:53:10; active GUI 31092 untouched; temp-only; no sealed/room/W03/W18/accept/gates changes.
