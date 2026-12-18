import hashlib, json, shutil
from pathlib import Path
R=Path(r'C:\111\herness'); EV=R/'lab/tasks/T-346-evidence'; L=Path(r'C:\111\herness-lab')
h=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
for n in ('T-346-LIFECYCLE-RELIABILITY.md','T-346-LIFECYCLE-RELIABILITY.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
summary={
 'task':'T-346 task lifecycle reliability: design + slice 1',
 'verdict':'PASS design + smallest implemented/tested slice; outbox/lease design-only not enabled; no new powers',
 'slice1':{'files':['core/task_protocol.py','bin/task_protocol.py','tests/t346_lifecycle_cases.py','tests/test_contracts.py','docs/TASK-LIFECYCLE-RELIABILITY.md'],'changes':['load private sha256','interprocess board lock fcntl/msvcrt','TaskBoardConflict optimistic save','unique temp+fsync+atomic replace/crash cleanup','TaskBoard.mutate retry conflicts only','CLI claim/finish/plan use mutate'],'compatibility':'board schema/status/verdict/owner/read-only unchanged; old in-memory TaskBoard(...).save works'},
 'design_only':['atomic claim+dispatch outbox/idempotent delivery','lease/heartbeat/expiry explicit lead/owner reaper','slice2/3 tests','schema migration decision'],
 'tests':{'t346_lifecycle':'8/8 rc0','plan_cases':'35/35 rc0','task_scope_cases':'20/20 rc0','task_protocol_validate':'OK 246 tasks','test_contracts':'local stops at T-157 due concurrent T-349 loopmod pin mismatch; T-346 helper passes'},
 'not_claimed':['outbox/lease implemented','new powers/agents/network/active','schema/status/verdict changes','automatic reaping'],
}
(EV/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
files=['summary.json','t346-cases.log','plan-cases.log','task-scope-cases.log','test-contracts.log','build-lab.log','run-lab.log','record_t346.py','finalize_t346.py']
ev=[{'kind':'test','ref':'T-346 PASS design+slice1: board lock + optimistic revision conflict + atomic crash-safe save + retry conflict-only; t346 8/8 (same-task one winner, diff-task retry, stale writer refused, crash original bytes/no temp/lock released); plan 35/35; task_scope 20/20; no new powers; outbox/lease design-only','rc':0}]
for f in ['lab/reports/T-346-LIFECYCLE-RELIABILITY.md','lab/reports/T-346-LIFECYCLE-RELIABILITY.json','core/task_protocol.py','bin/task_protocol.py','tests/t346_lifecycle_cases.py','tests/test_contracts.py','docs/TASK-LIFECYCLE-RELIABILITY.md']:
    p=R/f; ev.append({'kind':'file','ref':f,'sha256':h(p)})
for f in files:
    p=EV/f
    if p.exists(): ev.append({'kind':'file','ref':str(p.relative_to(R)).replace('\\','/'),'sha256':h(p)})
Path(R/'lab/tasks/T-346-result.json').write_text(json.dumps({'verdict':'PASS','evidence':ev,'limitations':'Slice 1 only: interprocess board lock + optimistic revision (TaskBoardConflict) + unique temp/fsync/atomic replace + conflict-only retry in TaskBoard.mutate/CLI claim/finish/plan. Outbox/idempotent delivery and lease/heartbeat/expiry/recovery are design-only in docs/TASK-LIFECYCLE-RELIABILITY.md and not enabled. No new powers/agents/network/statuses; owner/read-only/verdict boundaries unchanged. Local full test_contracts stopped at T-157 due concurrent T-349 loopmod pin mismatch; T-346 tests 8/8, plan 35/35, task_scope 20/20. Lead review requested before slice 2.'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('T-346 finalized')
