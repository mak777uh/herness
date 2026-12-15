# 012 — The corpus is audited against its own claims

**Claim.** The repository can audit itself: six checks cover outcome validity, task validity, negative
controls, source pinning, registry freshness and stack reproducibility; the audit prints a false
completion rate with its denominator and a `pass^k` over repeated runs; and a deliberately broken module
makes the audit fail.

**Evidence.**

* `python -m nomos audit` — `PASS`, checks 6/6, 31 modules, 32 atoms, anchored 100 %, reviewed 0 %,
  false completion 0/31, `pass^3 = 1.00`.
* `python -m nomos audit --k 5` — five independent loads produce one digest; a non-deterministic
  pipeline would report `distinct_outcomes > 1`.
* `tests/test_audit.py` — 7 tests, including a broken module (no anchor) that must flip the verdict to
  `FAIL` and produce a non-zero false completion rate.
* `tests/test_audit.py::test_a_broken_module_fails_the_audit` proves the audit does not trust the
  findings collected at load time: it re-validates every claiming module itself.

**Reproduce.**

```bash
export PYTHONPATH=src
python -m nomos audit
python -m nomos audit --json | python -c "import json,sys; d=json.load(sys.stdin); print(d['verdict'], d['metrics']['false_completion_rate'])"
python -m unittest tests.test_audit -v
```

**Verdict.** Confirmed for the checks implemented: the audit passes on the corpus, refuses a planted
defect, and is deterministic. The number that matters most is the one that is not zero — `reviewed 0 %`
— because no module has a second reviewer yet.

**Limits.** The audit checks the encoded corpus and its machinery, not the law (`NC-15`). A pass is not
a proof of correctness (`NC-16`): it says the declared checks ran and refused the planted defects. The
false completion rate is computed against the same checks the audit runs, so a missing kind of check
would show up as a false zero; that is why the check list is versioned with the method
(`nomos.audit/1`).
