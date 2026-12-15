# 005 — Equivalence is a list of differences, not a percentage

**Claim.** Comparing a candidate stack against a reference produces one-to-one atom relations
(`EQUAL`, `NARROWER`, `BROADER`, `DIFFERENT`, `MISSING`, `EXTRA`), and the real UK-vs-RU comparison
finds one genuinely equal basis, one genuinely broader one, two unreconciled vocabularies and seven
missing atoms.

**Evidence.**

* `python -m nomos compare stacks/uk-dp-core.stack.json stacks/ru-processing.stack.json` — verdict
  `DIVERGENT`; counts `EQUAL=1 BROADER=1 DIFFERENT=2 MISSING=7`.
* The equal pair: `uk-gdpr-art-6-1-b#a1` (contract basis) ↔ `ru-152fz-art-6-1-5#a1`, same conditions
  (`contract_needed`), same force.
* The broader pair: `uk-gdpr-art-6-1-a#a1` (consent + specific purpose) ↔ `ru-152fz-art-6-1-1#a1`
  (consent only) — the candidate drops `specific_purpose`.
* `tests/test_equivalence.py` — 11 tests, including one-to-one assignment, actor crosswalk, quantity
  difference and the boundary codes `NC-10`/`NC-11`.

**Reproduce.**

```bash
export PYTHONPATH=src
python -m nomos compare stacks/uk-dp-core.stack.json stacks/ru-processing.stack.json
python -m unittest tests.test_equivalence -v
```

**Verdict.** Confirmed for the implemented matching and for this corpus. The interesting result is
negative: the two principle vocabularies (`lawful_basis_present`/`transparent` vs `lawful`/`fair`) do
not reconcile, so the tool reports `DIFFERENT` instead of inventing equivalence.

**Limits.** Formal equality is not legal effect (`NC-10`). The crosswalk contains one line
(`operator` → `controller`); a larger crosswalk is a research programme, not a config file. Greedy
one-to-one assignment can pick a suboptimal pairing when several candidates compete for one slot; the
tie-breaking is deterministic, but it is still a choice the report does not justify beyond its score.
