# 002 — An exception resolves; a bare contradiction does not

**Claim.** The engine resolves the right-to-erasure pair through the declared exception and reports
`RESOLVED` with `lex_specialis_exception`, winner = the exception. A contradiction with no applicable
precedence rule is reported `CONFLICT` and caps the stack verdict.

**Evidence.**

* `python -m nomos check stacks/erasure-only.stack.json` — `RESOLVED`, one finding, `winner=b`,
  basis `uk-gdpr-art-17-3-b#a1 is the declared exception to uk-gdpr-art-17-1#a1`.
* `python -m nomos check stacks/uk-dp-core.stack.json` — the same pair inside an 11-module stack;
  `conflicts: 0`, `resolved: 1`, `assembly: gaps` with 5 procedure gaps.
* `tests/test_compat.py::MatrixTests` — 15 cases covering every cell of the matrix.
* `tests/test_compat.py::PrecedenceTests` — exception, hierarchy, specificity, recency, no-rule.
* `nomos selftest` — the unresolved-contradiction guard is shown to fire.

**Reproduce.**

```bash
export PYTHONPATH=src
python -m nomos check stacks/erasure-only.stack.json
python -m nomos compat uk-gdpr-art-17-1 uk-gdpr-art-17-3-b
python -m nomos selftest
```

**Verdict.** Confirmed for the implemented rules. The resolution is a proposal with a stated basis, not
a legal opinion (`NC-03`).

**Limits.** The unresolved-contradiction case is synthetic (two duties with the same action class); no
real pair in the corpus is unresolved. The matrix does not cover powers, temporal overlap, competence
or proportionality, so under-reporting is possible outside the modelled cells.
