# T-540 — docs index for offline web-search verification

**Verdict: PASS (docs-only).** Added a short section to `docs/NETWORK-SEARCH-R0.md` pointing to the offline bridge runner (`bin/run_bridge_checks.py`, 9 suites / 69 tests locally verified) and the dated helper status guide (`docs/WEB-SEARCH-HELPERS-STATUS-20261220.md`); clarifies historical snapshot versus later tasks and that this is not a live network/runtime proof. Cross-link added to `docs/BRIDGE-CHECKS-RUNNER.md`. README unchanged — skeleton/numbers block untouched.

Evidence: `python bin/readme_check.py` -> **rc=0** `lab/tasks/T-540-evidence/readme-check.log` (`[ok] витрина: скелет, числа, команды, мерка`); `python bin/readme_readability.py` -> **rc=0** `lab/tasks/T-540-evidence/readme-readability.log` (`OK`). Baselines saved before edits. Source diff `docs.diff` (only docs, no code/defaults/runtime/network changes).
