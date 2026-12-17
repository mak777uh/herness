# T-284 — BUG-014 production activation (owner decision 17.12.2026 17:16)

**Verdict: PASS. BUG-014 production hook activated on active root/room_ui PID 7124 under active guard; health/root/lead OK; legacy owner active intake untouched; no new LLM/QEMU ask.** No active-run deletion, no intake deletion, no sealed/accept/loopmod/gates/owner-gated changes. Code change limited to the summary-only fix in `bin/room_ui.py` (+ T-281 test assertion); docs/ISSUES closed with concrete evidence.

## Activation (config/command/rollback)

- **Guard before restart:** `active_guard._active_worker() == []`, `active_guard.detect(ROOT) == []`; stream last event `done PASS seconds=7.4`; no active accept-run; only legacy pending intake intake/T-20261215T173846-aa9b010f.json (sha `098fe9eb…`), history sha `e5c10f37…`.
- **Restarted active room_ui** (old PID 32508 from 15.12) under guard; final active PID **7124**, GUI PID **31092** alive.
- **Final command:** `C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe -u C:\111\herness\bin\room_ui.py --port 8791 --orphan-recovery`
- **Env:** `HERNESS_ORPHAN_RECOVERY=1` (process env only; no user/system env change and no default change).
- **Startup log** (`active-room-ui-v3.out.txt`), exact order: warm ready (daemon 6248, boot 4297 мс) → `orphan recovery: recovered=0, skipped=1` → window URL. Hook ran at startup after pending-history upsert and before serving.
- **Rollback:** stop PID 7124; restart the same command **without** `--orphan-recovery` and without `HERNESS_ORPHAN_RECOVERY=1`; verify `/history` and port 8791. Activation is process-invocation config (flag/env), not a persistent user/system env var; future restarts require the same flag/env to keep the hook active. See `ACTIVATION.md`.

## Summary-only bug found/fixed during activation

T-281 `run_orphan_recovery_hook` returned the `recover_orphans` dict for enabled calls; that dict had no `enabled` key, so `room_ui.main` did not print the startup summary (hook still executed; first two restarts showed no summary line). Fixed minimal: `result["enabled"] = True` in `bin/room_ui.py`; tightened `tests/t281_orphan_recovery_hook_cases.py` to assert enabled true. No recovery semantics changed. After fix + final restart, startup log shows **`orphan recovery: recovered=0, skipped=1`**. Tests: T-281 **10/10**, test_contracts **89/89**, py_compile rc0.

## Verification / no owner-run interference

- Active guard after activation: worker `[]`, detect `[]`. GUI PID 31092 alive; port 8791 listener PID 7124; HTTP `/history` 200, `/` 200.
- Legacy pending intake intake/T-20261215T173846-aa9b010f.json and `intake/history.jsonl` are **byte-identical** before/after (hashes `098fe9eb…`, `e5c10f37…`); no ledger line. Hook skipped it because its `stream.run_start.id` (`T-20261217T072324-5267a86a`) does not match; per owner instruction the active owner run was not re-run, deleted, or modified. No active /ask/model call.
- Root: `herness-cli --check --deep` rc0 (709 ms; stamp saved); `--check --fast` rc0 (96 ms cached); `lead_cycle --no-write --json` ok true, failures [], warnings [].
- Warm daemon 6248 / bridge 8790 remain healthy; active room_ui restart is the only active process change.

## Status updates

- `ISSUES.md` BUG-014 row: **CLOSED (production hook active 17.12.2026)** with PID/command/env, summary, active guard, legacy intake untouched, rollback + audit note. (Original historical active intake remains pending/unmatched and is explicitly not touched per owner; do not delete/re-run it without owner action.)
- `ROADMAP.md` Wave 0 item 4 updated to BUG-014 production CLOSED/hook active; Done block adds T-283/T-284. Snapshots/diffs in evidence.
- Evidence: `before-state.json`, `after-state.json`, `activation-v3.json`, `activation-v3-run.txt`, `active-room-ui-v3.out.txt`, `active-room-ui-v3.err.txt`, `active-processes.txt`, `root-deep.txt`, `root-fast-after.txt`, `lead-cycle.json`, `http-health.txt`, `t281-regression.txt`, `test-contracts.txt`, `ISSUES-*.txt`, `ROADMAP-*.txt`, `activation.json`/`activation-v2.json` (intermediate attempts), `activate_hook.py`, `edit_docs_after_activation.py`.
