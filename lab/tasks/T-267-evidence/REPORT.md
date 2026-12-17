# T-267 — finalization delivery/telemetry separated (room-ui, 17.12.2026)

## RED before fix
- `red-before-fix.txt` (before changing accept_finish.py): `tests/t267_finalization_cases.py` **0/16 ok**.
  - telemetry failure after done: old `finish()` let `telemetry.main` exception escape (failed delivery/UNKNOWN boundary);
  - delivery failure after journal execution: old `finish()` let `user_message.write`/`_append(done)` exception escape, no recovery, no outcomes;
  - no finalization outcome file; accept-run ignored `accept_finish` exit code and returned accept code.

## Fix (host finalization only)
- `bin/accept_finish.py`:
  - `finish()` now returns **0 when delivery is OK** (even if telemetry fails) and `FINALIZATION_FAILURE_EXIT=7` when delivery could not be recovered; never raises a delivery/telemetry exception to accept-run.
  - Delivery first: journal events → `user-message.json` → usage → done. On any delivery exception: `recover_delivery(args)` rebuilds a clean stream (`run_start`/phase from args.run + journal events + usage/done) and re-writes message from the journal; no warm_room/accept/LLM/subprocess call. Recovery records `status=recovered`, `initial_error`; unrecoverable records `status=failed` and exit 7.
  - `finalization.json` (`<root>/runs/accept/finalization.json`, atomic temp+replace) stores `verdict`, `execution{status,verdict}`, `delivery{ok,status,attempts,recovered,error,initial_error}`, `telemetry{ok,status,rc,error}`, `exit_code`, `finished_at`. Telemetry is attempted separately after delivery; failure (exception or nonzero) sets telemetry ok=false only; done/message remain and exit stays 0.
  - `--recover` CLI for offline journal-only projection; default paths derive from `args.root` and HERNESS_STREAM_FILE is set temporarily if absent.
- `core-rs/accept-run.ps1`: captures `$finishRc = $LASTEXITCODE` after accept_finish; `Get-FinalizationExit` reads `finalization.json`: delivery failed / nonzero finish → prints reason `FINALIZATION_FAILURE` and exits 7 (verdict from accept.py is not replaced); delivery ok + telemetry failed → prints separate status and continues with original accept code. Applied to warm and cold loop-bridge finalization paths; hook still called only after delivery gate; original `итог:` verdict untouched.

## Tests / evidence
- `tests-t267.txt`: **20/20 ok** — telemetry failure after done (no raise, delivery exit 0, explicit telemetry=false, verdict/message/done preserved), delivery failure at message write and at done append (recovered from journal, exactly one done, verdict unchanged), unrecoverable delivery (exit 7, delivery ok=false, verdict preserved), direct journal-only recovery with subprocess.run patched to fail, accept-run source gate.
- `tests-t183.txt`: old T-183 8/8 unchanged (order events→…→telemetry, argv, usage/done).
- `tests-t189.txt` 3/3; `tests-selfspawn.txt` 18/18; `tests-t254.txt` 28/28.
- `ps-gate.txt`: PowerShell `Get-FinalizationExit` temp cases 5/5 (telemetry_fail_delivery_ok→0, delivery_failed→7, recovered→0, nonzero→rc, missing→0).
- `syntax-checks.txt`: py_compile rc0; PowerShell parser errors 0.
- `tests-journal-usage.txt`: 20/21; only pre-existing full cargo lib subcheck rc101 failed=9 (Rust unrelated; T-267 Python source assertions passed); not a T-267 regression.

## Limits
- [0mTemp filesystem/mocked-failure tests only; no live QEMU/E2E/deploy/active GUI; no sealed/loopmod/accept gates weakened (accept.py unchanged).
- Recovery is one synchronous in-process retry; recovery rebuilds stream from scratch and does not wait for late writers. Unrecoverable delivery returns exit 7 with verdict preserved (not false UNKNOWN/PASS delivery); GUI display of finalization failure still relies on exit code/finalization.json (not changed here).
- Telemetry failure is intentionally non-fatal to delivery; telemetry record may be absent/partial as recorded in outcome.error.

