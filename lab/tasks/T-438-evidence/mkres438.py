import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-438-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-438 — P1 dispatch projection stale: rebuild lab/tasks/dispatch.json from live board (slice 1)

**Verdict: PARTIAL** (herness commits `0a502421` code + `{commit}` rebuilt projection). Done: checked old dispatch.json → STALE (rc1: schema missing, source_revision mismatch None vs 2026-12-19T13:46:16Z, source_sha256 mismatch, open!=remaining_open, remaining_open stale 7 vs live open 1); rebuilt lab/tasks/dispatch.json from live board.json with schema herness.dispatch-projection.r1, source_revision+source_sha256 stamp, open=remaining_open=1, generated_at ≥ updated_at; post-check FRESH rc0; 4/4 temp-fixture tests. NOT done: integration of stamp/check into core.task_dispatch.dispatch()/_write_dispatch_file (so future autodispatch writes unstamped results again unless generator used), subagent_pulse/task_dispatch CLI wrappers, assignments list is empty (regenerated projection is not a claim dispatcher — no claims made), unclassified_open info.

## Implemented
- `core/dispatch_projection.py`: `board_stamp` (source_revision from updated_at + sha256); `build_dispatch_projection(board, generated_at, outbox_file)` → schema/agents/max_per_agent/assignments=[]/open/remaining_open/unclassified_open/outbox_file/source; `check_projection(board, dispatch)` → fresh + issues (schema missing/old, source_revision mismatch, source_sha256 mismatch, open!=remaining_open, remaining_open stale, timestamp generated_at<updated_at, missing/unreadable files fail-closed); `write_projection` atomic unique temp + fsync + os.replace + verify; CLI `--board --dispatch [--rebuild] [--generated-at] [--json]` exit 0 fresh/ok, 1 stale.
- Tests `test_t438_dispatch_projection.py`: rebuild stamps source, open/remaining/unclassified counts; legacy unstamped dispatch stale; open/remaining mismatch + timestamp mismatch; board change after projection invalidates (sha mismatch).

## Evidence
- `dispatch-before.json` — old dispatch.json (open 7/remaining_open 7, generated_at 11:37, no schema/source).
- `pre-check.log` — rc1 STALE with all mismatch issues; `rebuild.log` — rc0 open=1 remaining_open=1 source_revision 2026-12-19T13:46:16Z sha256 fe9c…; `post-check.json` — fresh true rc0.
- `unittest-t438.log` — 4 passed rc0.

## Limitations
- `core/task_dispatch.dispatch()` write path NOT modified to stamp schema/source; future task_dispatch runs would write an unstamped projection again (needs follow-up T-439/T-434 integration).
- Rebuilt projection has empty assignments (no claims performed; read-only board); dispatcher separately manages claims.
'''
rep=r'C:\111\herness\lab\reports\T-438-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-438-evidence/unittest-t438.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t438.log'))},{"kind":"command","ref":"lab/tasks/T-438-evidence/pre-check.log","rc":1,"sha256":sha(os.path.join(ev,'pre-check.log'))},{"kind":"command","ref":"lab/tasks/T-438-evidence/post-check.json","rc":0,"sha256":sha(os.path.join(ev,'post-check.json'))},{"kind":"file","ref":repo+"\\core\\dispatch_projection.py","sha256":sha(repo+"\\core\\dispatch_projection.py")},{"kind":"report","ref":"lab/reports/T-438-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"dispatch projection freshness: core/dispatch_projection.py builds/checks stamped projection (schema r1, source_revision+sha256, open==remaining_open==live, timestamp), 4/4 tests; real dispatch.json rebuilt from live board (open 1 vs stale 7/44) and post-check fresh rc0. Not integrated into task_dispatch write path; assignments empty (no claims).","evidence":evid,"limitations":"task_dispatch._write_dispatch_file not changed to stamp; rebuilt projection assignments=[]; check must be wired into dispatch/pulse for regression guard.","ui_evidence":"Backend projection slice (no UI): unittest-t438.log 4/4 rc0, pre-check rc1 stale, post-check rc0 fresh; source C:/111/herness/core/dispatch_projection.py; report lab/reports/T-438-EXECUTOR.md.","commit":commit,"agent_impact":"no","agent_note":"не влияет: локальная проекция dispatch.json и checker; существующие контракты задач/агентов не менялись"}
open(r'C:\111\herness\lab\tasks\T-438-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)
