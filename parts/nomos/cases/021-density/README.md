# 021 — Density: two candidates in the same slot, and a leaderboard that has to choose

**Claim.** The competition engine now runs on real alternatives rather than on one candidate per slot.
Two breach-notification procedures (72 hours, record; 24 hours, register) and two fines (any breach;
seriousness) compete for the same slots, and the leaderboard ranks them on costs the tool can measure.

**Evidence.**

```
$ nomos rank stacks/density.stack.json --limit 8
stack:   density  (5 modules, 0 conflicts, 0 gaps)
slots:   5   candidates: 7   excluded: 0

impose_fine
   score rating  dConf  dGaps  candidate
    94.7   88.3      0      0  model-fine-severe  [INT]
    93.7   97.0      0      1  uk-gdpr-art-83-6  [UK]
```

The ranking is instructive and uncomfortable: the **authored** severe fine wins on score (94.7 vs 93.7)
while the **official** provision has the better component rating (97.0 vs 88.3). The difference is the
assembly cost — adopting the official fine opens a procedure gap (`dGaps 1`), the authored one does not.
That is exactly the trade-off the leaderboard exists to expose, and it is a trade-off a territory has to
decide, not the tool.

`tests/test_density.py` (6 tests): the stack is clean and complete; the fine slot has two candidates;
each procedure closes the breach gap; the severe fine closes the sanction gap; both procedures run to
the performance; the board is deterministic.

**A second correction.** `nomos check` on this stack returns `COMPATIBLE`, not `RESOLVED`: with the
authored procedure implementing the duties, there is nothing left to resolve. The earlier erasure stack
still reports `RESOLVED` because it carries the statutory exception. Both are correct; the case records
the difference so that neither is mistaken for a regression.

**Verdict.** Confirmed that density changes the leaderboard's job from "show a candidate" to "weigh two".

**Limits.** Two candidates is density, not a market: the weights (0.45 rating, 0.30 conflicts, 0.25 gaps)
are still a declared choice, untested against how a territory would actually decide. The authored
sanction and procedures remain `C4_SOURCE_AUTHORED`.
