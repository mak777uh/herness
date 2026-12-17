# T-281 — hook activation / rollback notes (owner-gated; not deployed)

## Current behavior

- Default: off. `HERNESS_ORPHAN_RECOVERY` unset (or any value other than `1`) and no `--orphan-recovery` flag → `run_orphan_recovery_hook` returns immediately; existing room_ui startup remains unchanged.
- Opt-in at startup:
  - env `HERNESS_ORPHAN_RECOVERY=1`, or
  - `python bin/room_ui.py --port <port> --orphan-recovery`.
- When enabled, room_ui runs T-280 `recover_orphans(ROOT, apply=True)` after `recover_pending_intake()` (pending history upsert) and before creating/serving the HTTP server. T-280 active guard (live worker via `active_guard._active_worker`, young intake <300s, fresh unfinished stream <120s) protects a live run. No model/LLM call; delivery comes from the saved journal (`accept.parse_journal` + `accept.check`) or honest UNKNOWN; orphan intake is moved to `intake/done/<name>.json`, never deleted; history is updated once; ledger line `runs/accept/orphan-recovery.jsonl`.
- Any hook error is reported to stderr and swallowed; startup still binds/serves.

## Activation (owner-approved, separate task)

1. Deploy the T-281 commit to the host/active root via the owner's normal deploy process; do not edit active root/GUI in T-281.
2. Enable explicitly with env `HERNESS_ORPHAN_RECOVERY=1` or `--orphan-recovery` after confirming no live worker/ask is in flight; restart room_ui/launcher. The hook runs once at startup before serving new asks.
3. Verify: startup log `orphan recovery: recovered=…, skipped=…`; pending orphan moved to intake/done; history final row (PASS/FAIL/UNKNOWN) once; no duplicate row; ledger line; live/normal startup still works; BUG-014 operator check. Do not mass /ask or reprocess the owner's original active run without owner approval.
4. If needed roll back by unsetting env/flag and restarting; intake/done moves and final history rows are preserved (not deleted). Never delete active intake manually.

## Not claimed

- No active-root deployment, no live GUI/QEMU/E2E test, no production BUG-014 closure in T-281.
- Warm prestart order is unchanged (prestart happens before pending upsert/hook); hook is before HTTP serving, not before warm prestart.
- No sealed/loopmod/accept/gates/owner-gated bypass and no new prereg.
