# T-291 — active room_ui 8791 restarted with T-290 host finalization live (guarded)

**Verdict: PASS (guarded active activation completed; no new LLM/ask; no prompt/bank/answer/intake deletion; warm untouched; active guard free before/after).** CI gate for the deployed code was green at HEAD **d4e540f9** (T-290 follow-up; original b2161565 failed only the D-68 `BLOCKED` test, fixed in d4e540f9, gates run **50089152938 success**).

## Activation

- Preconditions: active guard `active_worker=[]`, `detect=[]` (rc0); lock free; old active room_ui PID **7124** listening on 127.0.0.1:8791 with command `python.exe -u C:\111\herness\bin\room_ui.py --port 8791 --orphan-recovery`; `/history` HTTP 200; warm daemon PID 26260/QEMU 9900 state `ready` at 8796; GUI PID 31092 alive; active pending intake intake/T-20261215T173846-aa9b010f.json hash `098fe9eb…` and history hash `e5c10f37…`.
- Stopped only verified PID 7124 (`taskkill /PID 7124 /F`), waited for port free, then started the same command preserving:
  - `--orphan-recovery`
  - `HERNESS_ORPHAN_RECOVERY=1`
  - `HERNESS_WARM_PRESTART=1`
- New active PID **9624** (created 2026-12-17 18:35:12 local), listener 8791 only; warm PID 26260 / QEMU 9900 **untouched** (ready 4288 ms reused); GUI PID 31092 alive; active guard still free after.
- Startup log (`active-room-ui-v4.out.txt`):
  - `тёплая комната: ready (boot 4288 мс, daemon 26260)`
  - `orphan recovery: recovered=0, skipped=1`
  - `окно: http://127.0.0.1:8791`
  - stderr empty.
- Hook still enabled and T-284 activation preserved; legacy pending intake was skipped (not deleted/replayed), no ledger created (`runs/orphan-recovery.jsonl` absent). Active intake/history hashes unchanged before/after; warm state unchanged.

## Post-activation checks

- HTTP `/history` 200; HTTP `/` 200; new command line verified; process/GUI alive.
- Active guard after: `[] []`; lock free.
- `herness-cli.exe --root C:\111\herness --check --fast`: initial direct call rc1 because no valid readiness stamp; `bin/lead_cycle.py --root ... --lab ... --ui-repo C:\Users\Admin\herness-ui-rs --json` ran deep heal and returned **ok=true, failures=[], warnings=[]** (root check: fast stamp healed); repeated direct root-fast then **rc0**, bridge/room ok, readiness fast 82 ms. Evidence: `root-fast-after.txt`, `root-fast-after2.txt`, `lead-cycle.json`, `lead-cycle-run.txt`.
- No new LLM/ask was issued during this task; no prompt/bank/answer edits; no intake deletion. Raw active history length 32606 bytes, 41 rows after; hash unchanged before/after.
- BUG-024 updated to **CLOSED (production host finalization active 17.12.2026)** in `C:\111\herness-lab\ISSUES.md` with evidence and residual note.

## Rollback (recorded; not executed)

Emergency rollback to pre-T-290 host code, preserving active guard and orphan-recovery activation:

```powershell
# 1) stop new active host
taskkill /PID 9624 /F
# 2) restore pre-T-290 host files from commit 330d5ad0 (old active PID 7124 code)
Set-Location C:\111\herness
git checkout 330d5ad0 -- bin/room_ui.py bin/user_message.py
Remove-Item bin\answer_finalization.py -ErrorAction SilentlyContinue
# 3) restart same active command, still with T-284 hook enabled
$env:HERNESS_ORPHAN_RECOVERY = '1'
$env:HERNESS_WARM_PRESTART = '1'
Start-Process -FilePath 'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe' `
  -ArgumentList @('-u','C:\111\herness\bin\room_ui.py','--port','8791','--orphan-recovery') `
  -WorkingDirectory 'C:\111\herness' -WindowStyle Hidden
```

Do not kill warm 26260/9900; do not delete active pending intake. (Rollback removes T-290 host guard; sealed `loopmod`/`accept.py` remain unchanged.)

## Residual / scope

- Active `/ask` now loads T-290 host finalization (`bin/answer_finalization.py`, `bin/room_ui.py`, `bin/user_message.py`). Direct `accept.check` on legacy raw journals still reports PASS in isolation because sealed `bin/accept.py` was not changed (canonical pin intact); host finalization is authoritative for runtime rows/done/history/display; full core-loopmod/accept change needs legitimate sealed successor prereg (not done).
- No new LLM/asks; no prompt/bank/answer/active-intake changes; no active intake deletion; warm and GUI untouched. T-291 did not modify product code; only evidence and lab ISSUES close update.
- Evidence: `REPORT.md`, `activation-v4.json`, `activation-v4-run.txt`, `active-room-ui-v4.out.txt`, `active-room-ui-v4.err.txt`, `root-fast-after.txt`, `root-fast-after2.txt`, `lead-cycle.json`, `lead-cycle-run.txt`, `active-processes-after.txt`, `ISSUES-after.txt`, `summary.json`.
