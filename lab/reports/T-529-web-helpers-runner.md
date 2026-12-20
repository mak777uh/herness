# T-529 — unified runner for web helper unittest modules

**Verdict: PARTIAL.** The standalone runner was added, but the final aggregate is **rc=1**: 35 of 39 modules are green in the runner (323 passed, one real skip); 4 suites produce parent parsing/allowlist errors. This is an exploratory/manual runner, not a full green gate or a change to runtime behavior. [Full output](<../tasks/T-529-evidence/unittest.log>) · [Structured evidence](<../tasks/T-529-evidence/summary.json>).

## Implementation

[tests/run_web_helpers_unittest.py](<../../tests/run_web_helpers_unittest.py>) is standalone and uses only the standard library. Its explicit allowlist selects the associated web helper tests from T-449 onward, with older/additional coverage where relevant (T-450, T-460, T-476–T-485, T-511, T-518, T-521, T-522). This is not auto-discovery over all repo tests.

For each selected module it launches `python -B -m unittest tests.<module> -v` as a separate subprocess. Children run from the repository root, receive repository root first in `PYTHONPATH`, and do not receive caller `PYTHONPATH` or Python home/startup settings. Tests still use their own temp fixtures; this wrapper is not a network sandbox. Use `--issue T-489` for a focused run, `--timeout N` to adjust per-module timeout, and `--out FILE` to also save the summary. `--out` requires an existing parent directory. Stdout contains the aggregate and failed module names; detailed successful test output is not included.

```powershell
Push-Location C:\111\herness
& 'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe' -B -I tests/run_web_helpers_unittest.py
Pop-Location
```

## Observed run (Python 3.13, Windows)

| Result | Count | Meaning |
|---|---:|---|
| Runner module OK, rc=0 | 35 | Includes one real skip reported by T-482 |
| Parsing error | 1 | T-482 child returned rc=0 with `OK (skipped=1)`, parent incorrectly rejected it as `UNPARSED FINAL SUMMARY` |
| Pre-launch allowlist errors | 3 | T-489, T-490, T-522 rejected before a child ran |
| **Listed modules** | **39** | **This excludes the runner's own contract tests and unrelated canonical R0 baseline** |

The final parent summary is `ran=333 passed=323 failed=0 errors=4 skipped=0 ok=false` and runner rc=1. This is **not** a report of 333 executed child tests: the four parent error rows were counted as four synthetic errors. In particular T-482 executed a real child with rc=0; its skip is reported in this report and not in the parent's `skipped` field. The other three errors have `rc=None` and zero child tests launched.

- **Deliberately not green (T-482):** valid child output, parent parser bug. The parent current skip regex does not allow the optional suffix to be absent (current expression uses `findall`; empty skip groups need care). Do not label T-482 failed based on this log.
- **Not launched — T-489:** [test](<../../tests/test_t489_call_budget_conservative.py>) imports `core.web_call_budget` directly. The pre-launch AST check expects the underscored test suffix as a module name rather than that helper, so the valid module is rejected.
- **Not launched — T-490:** [test](<../../tests/test_t490_lease_grant.py>) imports `core.web_tool_lease`, which has the same pre-launch allowlist mismatch.
- **Not launched — T-522:** [test](<../../tests/test_browser_owner_session.py>) imports `core.browser_owner.session` directly; the AST check requires the underscored `core.browser_owner_session` instead, so the valid import is rejected. The correct children were not run by this runner, so their status here is **UNKNOWN**.

## Direct-launch diagnosis

An isolated direct run of T-489 (`python -B -I tests/test_t489_call_budget_conservative.py`) returned rc=1. [Import failure evidence](<../tasks/T-529-evidence/direct-t489-failure.log>) shows `ModuleNotFoundError: No module named 'core'` at line 2. The wrapper supplies repository `core` for imports and uses module-qualified unittest execution rather than treating the test file as a script. This is path setup, not a claim that helper behavior is changed.

## Gate hygiene and handoff

- The first full run exposed the following runner implementation bugs: T-489 runner allow check and T-490/T-522 import matching. The reader must treat unchanged [runner source](<../../tests/run_web_helpers_unittest.py>) as **work in progress**, not an acceptance-ready gate. A later version still needs a positive run for all 39 selections, a zero-test/import-error negative control, a per-module timeout or launch-error test, and a clean exit-code verification of failing tests. No such contract test suite was committed or passed here.
- Lead requested honest closure with these four failures recorded for later review/fix. **STUCK_GUARD** interrupted repeated single-file corrections; no workaround is presented as new independent verification. No runtime code, helper code, guide, runner list beyond this uncommitted file, or unrelated dirty worktree files were modified.
- Evidence was collected offline using only Python's standard library and existing local test fixtures (canary strings are test doubles). No external network, real credentials, active owner profile/root, server restart, or deployment was used. Local evidence and report are untracked handoff artifacts; the commit covers only the runner snapshot.
