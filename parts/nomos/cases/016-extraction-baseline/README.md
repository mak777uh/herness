# 016 — Extraction measured on structure, not on prose

**Claim.** `nomos extract eval` turns the extraction question into a number with a denominator: the
rules baseline recovers 54% of the encoded fields on the UK source and 67% on the Canadian one, with
conditions at 0% Jaccard. That is a floor for a model-backed proposer, and it is published as a floor.

**Evidence.**

```
$ nomos extract eval --source uk-gdpr
extraction baseline rules/2 on uk-gdpr: 12 gold atoms
  accuracy  relation 0.42  negated 0.92  force 0.58  bearer 0.33  action_class 0.33  object 0.67
  macro 0.54  conditions jaccard 0.00  matched atoms 2/12 (17%)

$ nomos extract eval --source ca-pipeda
extraction baseline rules/2 on ca-pipeda: 7 gold atoms
  accuracy  relation 0.43  negated 1.00  force 0.71  bearer 0.71  action_class 0.43  object 0.71
  macro 0.67  conditions jaccard 0.00  matched atoms 2/7 (29%)
```

`tests/test_extract.py` covers the proposer (duty, prohibition, privilege, verbatim quote, condition
token) and the evaluator (denominator, determinism, boundary, unknown source).

**Why structure.** The alternative — comparing proposed text with gold text — rewards fluent prose and
punishes correct atoms phrased differently. Horner et al. (arXiv:2506.08899) report extraction as the
dominant error source in a text-to-DDL pipeline; a lemma-level similarity score would have hidden that.

**Verdict.** Confirmed that the baseline is weak in exactly the fields that matter: conditions (0.00)
and action class (0.33–0.43). That is the useful result: a proposer that gets the verb right and the
conditions wrong produces exactly the modules the compatibility engine cannot trust.

**Limits.** The gold is this repository's own encoding, so the metric measures agreement with us, not
with the statute. The baseline is rules, not a model: its numbers say nothing about what an LLM would
score. No atom is written from a proposal, and `reviewed_by` remains empty for every module — the audit
prints `reviewed 0%` for that reason.
