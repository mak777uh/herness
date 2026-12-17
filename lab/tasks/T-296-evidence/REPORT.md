# T-296 — guarded active room_ui restart with T-295 calls-metric host fix live

**Verdict: PASS (guarded active activation; no new LLM/ask; hook preserved; active intake/history unchanged; rollback recorded).** T-295 commit **4ae5c2b5** gates CI **50099709258 SUCCESS** was green; active_guard was free before/after. Old active room_ui PID **9624** replaced with new PID **5904** on 127.0.0.1:8791, running T-295 host code (`bin/room_ui.py`, `bin/telemetry.py`), with T-284/T-291 activation preserved.

## Activation

- Preconditions: active_guard `active_worker=[]`, `detect=[]` (rc0); lock free; old active PID **9624** listening 8791, command `python.exe -u C:\111\herness\bin\room_ui.py --port 8791 --orphan-recovery`; `/history` HTTP 200; GUI 31092 alive.
- Warm daemon was **idle-stopped by its own daemon at 19:01:13** before this task (no warm process/warm.json); it was not stopped by T-296. After restart with `HERNESS_WARM_PRESTART=1`, a new warm daemon **18520** / QEMU **8456** started and became ready (port 8796, boot 4106 ms).
- Stopped only verified idle PID 9624, waited port free, started same command/env:
  - `--orphan-recovery`
  - `HERNESS_ORPHAN_RECOVERY=1`
  - `HERNESS_WARM_PRESTART=1`
- New active PID **5904** created 19:25:42 local; listener 8791=5904; command line verified.
- Startup log (`active-room-ui-v5.out.txt`): `тёплая комната: ready (boot 4106 мс, daemon 18520)`; `prestart preflight: build_room --check rc=1 — первый ask проверит снова`; **`orphan recovery: recovered=0, skipped=1`**; `окно: http://127.0.0.1:8791`; stderr empty.
- Active pending intake intake/T-20261215T173846-aa9b010f.json hash `098fe9eb…` and `intake/history.jsonl` hash `e5c10f37…` unchanged before/after; legacy pending intake skipped, not deleted/replayed; no ledger; history HTTP length 32606 (unchanged), 41 rows.
- GUI 31092 alive; active guard after `[] []`; HTTP `/history` 200 and `/` 200.
- `herness-cli.exe --check --fast` initially rc1 (no valid readiness stamp after new commit); `bin/lead_cycle.py ... --json` deep-healed stamp and returned **ok=true failures=[] warnings=[]**; repeated root fast **rc0**, bridge/room ok. Evidence: root-fast-after.txt, root-fast-after2.txt, lead-cycle.json.
- No new LLM/ask was issued; no prompt/bank/answer/active-intake edits; no active deletion. T-295 fix now live for future `/ask` (room_ui metrics and telemetry derive calls=max(usage events, journal tool/call); U09 derived 21 instead of 20; U06 12 instead of 11). Prestart preflight logged rc1 nonfatal warning; no ask performed to trigger rebuild.

## BUG-026 production note

Updated in `C:\111\herness-lab\ISSUES.md`: T-296 production activation note added under BUG-026 (active PID 9624→5904, hook preserved, history/intake unchanged, T-295 host calls fix live; raw T-288/T-292 rows remain frozen; preflight warning noted).

## Rollback (recorded; not executed)

Emergency rollback to pre-T-295 host code while preserving activation/hook and not touching active intake:

```powershell
# stop T-296 active host
taskkill /PID 5904 /F
Set-Location C:\111\herness
# restore pre-T-295 host files (T-290/T-291 finalization intact)
git checkout e5c55d32 -- bin/room_ui.py bin/telemetry.py
# restart same active command/env with T-284/T-291 hook preserved
$env:HERNESS_ORPHAN_RECOVERY = '1'
$env:HERNESS_WARM_PRESTART = '1'
Start-Process -FilePath 'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe' `
  -ArgumentList @('-u','C:\111\herness\bin\room_ui.py','--port','8791','--orphan-recovery') `
  -WorkingDirectory 'C:\111\herness' -WindowStyle Hidden
```

Do not delete active pending intake; do not stop warm unless guard free. Rollback is for emergency only; T-295 regression verified separately.

## Residual

- Prestart preflight `build_room --check rc=1` warning (first ask will re-check) documented; no LLM/ask was run to validate live answers or trigger rebuild; T-296 validates process/health/hook, not live metric output from a new ask. Warm daemon was idle-stopped before T-296; new warm 18520/8456 is a fresh daemon, not the old 26260/9900. Active root still has frozen raw history; no retroactive metric rewrite.
- No product code beyond T-295 was introduced; T-296 evidence only. No sealed/accept/gates/loopmod changes. Evidence: `REPORT.md`, `activation-v5.json`, `activation-v5-run.txt`, `active-room-ui-v5.out.txt`, `.err.txt`, `root-fast-after.txt`, `root-fast-after2.txt`, `lead-cycle.json`, `active-processes-after.txt`, `ISSUES-after.txt`, `summary.json`.
