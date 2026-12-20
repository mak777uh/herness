# T-535: offline bridge checks runner

```
python bin/run_bridge_checks.py --out lab/tasks/T-535-evidence/bridge-checks.log
```

`bin/run_bridge_checks.py` starts nine checked-in unittest modules one per child Python process, with repository root as cwd and at the front of `PYTHONPATH`, then prints a per-suite summary and a machine-readable `BRIDGE_CHECKS_SUMMARY` line plus verbatim logs. Suites: T-484 bridge, T-520 search facade, T-521 CLI, T-525 opt-in facade, T-526 capability adapter, T-531 adapter integration, T-533 facade end-to-end, T-455 egress policy and T-536 IP literals. Missing/error modules, failed tests, timeouts or zero tests return nonzero; a timeout is default 120 s per suite (`--timeout` overrides). This is only a manual test entrypoint; it is not registered in runtime, does not provide a passing proof of live network security and does not itself run sockets.

Latest captured run: **9/9 suites, 69 tests, rc=0**, in `lab/tasks/T-535-evidence/bridge-checks.log`. A negative invocation with a missing suite returned runner rc 1 (`runner-negative.log`).

## Adding a suite

Create `tests/test_<name>.py` with stdlib `unittest` tests (offline, temp fixtures),
verify it with `python -m unittest tests.test_<name> -v`, then append the exact
module name (without `tests.` or `.py`) to `SUITES` in `bin/run_bridge_checks.py`.
Re-run the runner and update its expected count/schema contract tests if the suite
count changes. A missing/empty/error module fails the run, not a silent skip.
`T-537` contract checks: `tests/test_t535_runner_contract.py` (3 tests).

## Where helper status lives / что готово

See [web-search helper status, 2026-12-20](WEB-SEARCH-HELPERS-STATUS-20261220.md) and the
short index in [NETWORK-SEARCH-R0](NETWORK-SEARCH-R0.md). The runner's green offline pass
covers its named unit-test suites, not live network behavior or ToolRouter wiring.
