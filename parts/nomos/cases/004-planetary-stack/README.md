# 004 — A planetary stack: two orders, one declared precedence, one authored clause

**Claim.** A territory can assemble modules from more than one legal order, plus an authored model
clause, and the engine resolves only those cross-order pairs that the territory has declared a
precedence for; everything else stays `UNDETERMINED`. Competition between candidate modules is
deterministic and prints its weights.

**Evidence.**

* `python -m nomos check stacks/planetary-demo.stack.json` — 12 modules from UK, RU and INT; origin
  `mixed_declared` with `["UK", "RU"]`; verdict `RESOLVED`; the only finding is the intra-UK erasure
  exception; 8 gaps listed.
* `python -m nomos rank stacks/planetary-demo.stack.json` — leaderboard over 6 slots; each row carries
  `score`, `rating`, `conflicts_delta`, `gaps_delta`; weights printed in the payload.
* `tests/test_planetary.py` — 12 tests: precedence in both directions, undeclared order leaving a pair
  `UNDETERMINED`, `single_order` ignoring the precedence list, authored source attribution, rating
  flag, deterministic leaderboard.
* `registry/index.json` — 20 modules, 3 sources; every atom anchored.

**Reproduce.**

```bash
export PYTHONPATH=src
python -m nomos validate
python -m nomos check stacks/planetary-demo.stack.json
python -m nomos rank stacks/planetary-demo.stack.json --limit 5
python -m unittest tests.test_planetary -v
```

**Verdict.** Confirmed for the implemented rules and for this corpus: mixed assembly works, precedence
is explicit, authored modules are attributed and flagged, and the leaderboard is reproducible.

**Limits.** Precedence is a declared political choice, not a finding of equivalence (`NC-04`). The
Russian source is a commercial consolidation, not the official first publication, and is declared as
such. No cross-order pair in this corpus actually opposes, so the `territory_precedence` resolution is
verified by unit tests rather than by a real collision. Twenty modules prove the mechanism, not the
market.
