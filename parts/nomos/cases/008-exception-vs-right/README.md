# 008 — An exception must not win a leaderboard

**Claim.** With the access slot occupied by a right (`uk-gdpr-art-15-1`, `ru-152fz-art-14-1`), the
Canadian refusal of access (`ca-pipeda-9-1`) scored **96.8** and outranked the actual access right
`ca-pipeda-4-9` (**91.2**). Component quality and gap arithmetic together made a denial look like the
better "access" candidate. After adding a deontic-role check, the refusal is excluded and reported as
such.

**Evidence.**

* Before: `python -m nomos rank stacks/rights-demo.stack.json` → two candidates in
  `access_personal_data`, `ca-pipeda-9-1` first.
* After: `candidates: 1   excluded: 1`; the only candidate is `ca-pipeda-4-9`; the excluded entry
  reads `role mismatch: incumbent ['O'] vs candidate ['P_NOT']`.
* `tests/test_planetary.py::test_an_exception_is_not_a_competing_right` — asserts the exclusion.
* `tests/test_equivalence.py` — the same pair is `EQUAL` across orders (`uk-gdpr-art-15-1` vs
  `ru-152fz-art-14-1`) and `DIFFERENT` for erasure grounds (`uk-gdpr-art-17-1` vs
  `ru-152fz-art-21-4`).

**Reproduce.**

```bash
export PYTHONPATH=src
python -m nomos rank stacks/rights-demo.stack.json
python -m unittest tests.test_planetary tests.test_equivalence -v
```

**Verdict.** Confirmed that the scoring alone inverted the norm, and that the role check fixes it
without hiding the excluded candidate.

**Limits.** Role matching is coarse: it compares deontic force (`O`, `F`, `P`, `P_NOT`), not the
content of the right. A narrower access right and a broader one both count as `O` and compete; the
difference shows up in the equivalence report, not in the leaderboard. Weights remain a declared
choice, not an empirical result.
