# 015 — Editions and coexistence: the two core changes the queue asked for

**Claim.** `demartim-diachronic` and `parajudica` were the two queue items that change the core rather
than the surface, and both are now built: a provision can have an edition chain with a point-in-time
choice, and two frameworks can be checked for coexistence without inventing a global verdict.

**Evidence.**

* `nomos versions uk-gdpr-art-17-1` — one edition, `uid` and `digest` printed. Synthetic chains in
  `tests/test_editions.py`: two editions of one work, `asof` picks the one in force before and after
  the replacement; overlapping intervals fire `C1_EDITION_OVERLAP`; a date before the chain is refused.
* `nomos coexist stacks/uk-dp-core.stack.json stacks/ru-processing.stack.json` — `RESOLVED` and
  `COMPATIBLE` internally, verdict `COEXISTING`, divergences listed. `tests/test_coexist.py` covers a
  force divergence, identical atoms (no divergence) and the `NC-18`/`NC-19` boundary.
* `nomos selftest` — 13/13; the two new guards (an unused definition, overlapping editions) each have
  a planted defect, per the repository contract.
* `nomos audit` — 6/6; `nomos validate` — 31 modules clean; 177 tests.

**Reproduce.**

```bash
export PYTHONPATH=src
python -m nomos versions uk-gdpr-art-17-1
python -m nomos coexist stacks/uk-dp-core.stack.json stacks/ru-processing.stack.json
python -m unittest discover -s tests -p 'test_editions.py'
python -m unittest discover -s tests -p 'test_coexist.py'
python -m nomos selftest
```

**Verdict.** Confirmed for the mechanisms and their boundaries.

**Limits.** The corpus has no real multi-edition provision yet, so the chain is exercised only on
synthetic data — a mechanism without a specimen. Coexistence reports divergence in the *encoding*
(force, conditions), not in legal effect; two frameworks can diverge in ways the atoms do not capture.
Retroactivity and annulment remain unmodelled (`governatori-abrogation` in the library).
