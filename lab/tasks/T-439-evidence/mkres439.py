import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-439-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-439 — P1 T-434 follow-up: remaining protocol/dispatch P1 invariants (slice 1)

**Verdict: PARTIAL** (herness commit `{commit}`, `core/task_dispatch.py`). Done: integrated T-438 dispatch projection stamping into `core/task_dispatch._write_dispatch_file` — every dispatch write now stamps schema `herness.dispatch-projection.r1`, `source{{source_path,source_revision,source_sha256}}`, `open==remaining_open==live open count`; `check_projection()` accepts fresh stamped projection. Temp-fixture test dispatch(agents=["tester"], write=True) → dispatch.json stamped and fresh 1/1 pass. NOT done: other T-434 P1 invariants (FAIL precondition semantics, watcher idempotency ref+SHA, archive ID collision, run_id/attempt identity, unread-first, requeue actor+append-only verification, evidence digests regeneration) — out of this small slice; N-PY-02 claim blocker guard unchanged.

## Implemented
- `_write_dispatch_file(path,result)` reads sibling `board.json` via `board_stamp()`; adds `schema`, `source`, sets `open`/`remaining_open` to actual live open count (so consistency invariant holds); stamping wrapped best-effort (if board unreadable, original result preserved).
- Integration reuses `core.dispatch_projection.SCHEMA/board_stamp`; no changes to claim planning/outbox append order (board commit → outbox → dispatch.json stays).

## Evidence (lab/tasks/T-439-evidence)
- `unittest-t439.log` — `test_t439_dispatch_stamp.py`: 1 passed rc0 (temp board herness.tasks.v1 with one open task; dispatch(write=True) writes dispatch.json with schema r1, source present, open==remaining_open; `check_projection` fresh=True).
- `py_compile core/task_dispatch.py` rc0.

## Limitations
- Only dispatch projection stamping invariant integrated; remaining 7 P1 invariants from title not implemented in this slice (honest PARTIAL).
- Test asserts fixture accepted by TaskBoard.load; real dispatcher behavior otherwise unchanged (claims quota/assignment planning untouched).
'''
rep=r'C:\111\herness\lab\reports\T-439-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-439-evidence/unittest-t439.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t439.log'))},{"kind":"file","ref":repo+"\\core\\task_dispatch.py","sha256":sha(repo+"\\core\\task_dispatch.py")},{"kind":"report","ref":"lab/reports/T-439-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Slice 1: T-438 dispatch projection stamping integrated into core.task_dispatch._write_dispatch_file; dispatch in temp fixture produces stamped fresh projection (schema r1, source revision+sha256, open==remaining_open); 1/1 test pass. Other T-434 P1 invariants (FAIL precondition, watcher idempotency, archive ID collision, run_id/attempt identity, unread-first, requeue actor+append-only, evidence digest regen) not done.","evidence":evid,"limitations":"Only dispatch projection revision invariant integrated; remaining P1 invariants pending; test uses temp board fixture only.","ui_evidence":"Backend dispatch slice (no UI): unittest-t439.log 1/1 rc0; source C:/111/herness/core/task_dispatch.py; report lab/reports/T-439-EXECUTOR.md.","commit":commit,"agent_impact":"no","agent_note":"не влияет: внутренний формат dispatch projection (schema r1 + source stamp) в task_dispatch; агентские контракты задач не изменялись"}
open(r'C:\111\herness\lab\tasks\T-439-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)
