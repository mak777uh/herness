# 003 — Every guard is shown to fail

**Claim.** Each guard in the repository has a planted defect that it catches; `nomos selftest` fails if
any guard does not fire. A green gate that has never refused anything is not evidence.

**Evidence.**

* `nomos selftest` — 11 guards, each with an expected code or verdict; exit 0 only if all fire.
* `tests/test_refusals.py` — catalogue integrity and the rule that every code used in the source is
  catalogued.
* `.github/workflows/ci.yml` — runs `selftest` before the test suite, so a guard that stops firing
  fails CI even if the tests pass.

**Reproduce.**

```bash
export PYTHONPATH=src
python -m nomos selftest
```

Expected: eleven `[PASS]` lines and `selftest: ok`. To see the mechanism, remove the `excepts` link
from `corpus/uk/uk-gdpr/art-17-1.json` and run `python -m nomos check stacks/erasure-only.stack.json`:
the verdict becomes `CONFLICT`.

**Verdict.** Confirmed that the guards fire on the planted defects listed in `src/nomos/selftest.py`.
Not confirmed that the guard list is complete: it covers the failure modes implemented in v0.1, and
new failure modes need new plants.

**Limits.** Planting a defect proves the check is wired, not that its threshold is right. A guard can
fire reliably and still measure the wrong quantity.
