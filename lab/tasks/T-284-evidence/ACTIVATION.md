# T-284 — active orphan-recovery activation config

## Current active config (17.12.2026 ~17:28 MSK)

- Active root: `C:\111\herness`
- Active GUI: `herness-ui.exe` PID **31092** (left running)
- Active room_ui: PID **7124**, listener `127.0.0.1:8791`
- Command:
  `C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe -u C:\111\herness\bin\room_ui.py --port 8791 --orphan-recovery`
- Process env: `HERNESS_ORPHAN_RECOVERY=1` (also passed; process-invocation only)
- Startup log (`active-room-ui-v3.out.txt`): warm ready → **`orphan recovery: recovered=0, skipped=1`** → window URL.
- Before/after active guard: worker `[]`, detect `[]`; no active ask; legacy owner run untouched.

## Why skipped=1

Only legacy pending intake intake/T-20261215T173846-aa9b010f.json exists; current `runs/accept/stream.jsonl` has `run_start.id=T-20261217T072324-5267a86a` (does not match). T-280 deliberately skips mismatched streams rather than guessing; legacy intake/history hashes unchanged before/after; no ledger line. Do not manually delete/re-run the owner's active/legacy run without owner action.

## Future restart

Use the exact command above (flag and/or env `HERNESS_ORPHAN_RECOVERY=1`). No persistent user/system env or default change was made; a restart without the flag/env disables the hook (default OFF).

## Rollback

1. Stop room_ui PID 7124 (confirm PID still owns port 8791).
2. Start same command without `--orphan-recovery` and with `HERNESS_ORPHAN_RECOVERY` unset:
   `C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe -u C:\111\herness\bin\room_ui.py --port 8791`
3. Verify port 8791/`/history` 200; GUI 31092 stays running; do not delete intake/history.

## Health evidence

`before-state.json`, `after-state.json`, `activation-v3.json`, `root-deep.txt`, `root-fast-after.txt`, `lead-cycle.json`, `http-health.txt`, `active-processes.txt`, `t281-regression.txt`, `test-contracts.txt`.
