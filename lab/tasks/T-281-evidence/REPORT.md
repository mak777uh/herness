# T-281 — BUG-014 opt-in orphan-recovery hook at room_ui startup

**Verdict: PASS (opt-in startup hook + temp tests; default OFF; no active/deploy change).** Zero model calls; existing active root/GUI/intake untouched. Production activation remains owner-approved and not done here.

## Change

- `bin/room_ui.py`:
  - `ORPHAN_RECOVERY_ENV = "HERNESS_ORPHAN_RECOVERY"`; `_orphan_recovery_enabled(cli_flag=False)` is true only with `--orphan-recovery` or env exactly `"1"` (default OFF).
  - `run_orphan_recovery_hook(cli_flag=False, root=None)`: when enabled, calls T-280 `core.orphan_recovery.recover_orphans(root or ROOT, apply=True)` (which applies its own active guard: live worker probe via `active_guard._active_worker`, young intake <300s, fresh unfinished stream <120s). Hook exceptions are printed and swallowed so startup cannot be blocked. Disabled path returns immediately without importing/calling recovery.
  - `main()` adds `--orphan-recovery` and calls the hook **after** existing `recover_pending_intake()` pending-history upsert and **before** constructing/serving `ThreadingHTTPServer` (warm prestart remains before both; untouched). A short recovery summary is printed only when enabled.
  - Default path with flag/env unset is unchanged; no new model/LLM/warm-room call; T-280 recovery preserves/rebuilds delivery from journal or honest UNKNOWN and moves orphan intake to intake/done (never deletes); history upserted once; one ledger line.
- No changes to T-280 recovery semantics, warm launcher, accept/loopmod/gates/sealed/owner-gated paths, or registry/prereg.

## Ordering / safety tested (temp only)

- Default OFF: hook disabled, recovery function not called (patched to fail), server starts, pending orphan untouched; no startup regression.
- Env `HERNESS_ORPHAN_RECOVERY=1` and standalone `--orphan-recovery`: dead-worker complete journal → PASS/answer recovered, intake moved to done, history final once, one ledger line.
- Missing-history startup: existing `recover_pending_intake` upserts pending row first; hook then recovers before the fake server is constructed (fake server observes final history and no pending top-level intake). Proves after-upsert/before-serving order.
- Live worker: `active_guard._active_worker` returns live worker → skip, pending intake/history unchanged, no ledger, server still starts.
- Incomplete journal: honest UNKNOWN, intake moved/consumed once, server starts.
- Hook exception (simulated RuntimeError): swallowed, `main` returns 0 and server still starts.

## Tests / evidence

- `tests/t281_orphan_recovery_hook_cases.py`: **10/10**.
- T-280 backend **12/12**, T-267 finalization **20/20**, T-274 UI finalization **15/15**, full `test_contracts` **89/89**; py_compile rc0; seal/pointers 0.
- No live QEMU/E2E/deploy, no active root/GUI/intake changes, no new registry/prereg. `red-before-fix.txt` records baseline absence of the hook at 3f0ca1d8.
- **Activation remains owner-approved:** deploy/hook enablement on active root (env/flag) and verification of BUG-014 production recovery are not performed in T-281. Default off; rollback is unsetting env/flag. Integration notes: `HOOK-INTEGRATION.md`.
