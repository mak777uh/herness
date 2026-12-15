# 014 — The queue drained: two adoptions, a plan, and what stayed theory

**Claim.** Processing the source queue to the end of the core items produced two more adoptions —
as-of applicability and the orphan-term smell — moved eleven sources into the roadmap with acceptance
tests, and recorded thirteen as design notes without code. Two items remain pending by design (ratings
theory that has no mechanism yet).

**Evidence.**

* `nomos asof stacks/planetary-demo.stack.json --date 2020-01-01` — 6 modules in force, 6 Russian
  modules excluded as "not in force until 2026-07-26", one undated authored module kept and flagged.
  `tests/test_asof.py` covers a kept module, an excluded module, an empty result and the `NC-17` boundary.
* `tests/test_smells.py` — a term defined but unused yields `C6_ORPHAN_TERM`; a term used only in a
  condition counts as used. The corpus itself is clean (`nomos validate`).
* `nomos library build` — 39 sources, queue down to 2 pending; every decided source carries
  `decision: implemented | planned | noted | declined`, and `planned` entries carry a `plan_ref` to
  `docs/roadmap.md#from-the-reading-queue`.
* `nomos audit` — 6/6 checks, 167 tests.

**Reproduce.**

```bash
export PYTHONPATH=src
python -m nomos asof stacks/planetary-demo.stack.json --date 2020-01-01
python -m nomos library build && python -m nomos library check
python -m unittest tests.test_asof tests.test_smells -v
```

**Verdict.** Confirmed that the queue can be drained by decision rather than by deletion, and that the
two implementable items are covered by tests.

**Limits.** "Planned" is not built: the roadmap line is a promise with an acceptance test, not a
mechanism. "Noted" sources change no code — their claims are recorded, which is weaker than adoption.
The as-of filter reads `valid_from`/`valid_to` only; it does not model retroactivity, annulment or
transitional provisions, which the Governatori entry in the library records as a limitation.
