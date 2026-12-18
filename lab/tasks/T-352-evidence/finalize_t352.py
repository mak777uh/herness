import hashlib, json, shutil
from pathlib import Path
R=Path(r'C:\111\herness'); EV=R/'lab/tasks/T-352-evidence'; L=Path(r'C:\111\herness-lab')
h=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
for n in ('T-352-OUTBOX-R1.md','T-352-OUTBOX-R1.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
summary={
 'task':'T-352 / T-346 slice 2: transactional claim + append-only dispatch outbox',
 'verdict':'PASS design + smallest tested slice; lead review requested; slice 3 lease not started; no new powers',
 'protocol':'board lock -> board.save_locked -> append deterministic claim.dispatch events (outbox lock) -> dispatch.json projection; read-only probe + explicit repair; append-only JSONL herness.taskdispatch.outbox.v1',
 'files':['core/task_outbox.py','core/task_dispatch.py','core/task_protocol.py','bin/task_outbox.py','bin/task_dispatch.py','tests/t352_outbox_cases.py','tests/test_contracts.py','docs/TASK-LIFECYCLE-RELIABILITY.md'],
 'tests':{'t352_outbox':'22/22 rc0','t346_lifecycle':'8/8 rc0','t347_acceptance':'25/25 rc0','t125_dispatch':'existing wrapper passed','local_test_contracts':'stops at unrelated local T-263 saved-row artifact; T-125/T-352 wrappers pass individually'},
 'not_claimed':['single atomic multi-file transaction','automatic delivery/ack','agents/LLM/network/new powers','Task schema change','D-136/T-347 gate change','lease/heartbeat/expiry slice 3','production board/outbox mutation'],
}
(EV/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
ev=[{'kind':'test','ref':'T-352 PASS design+slice2 transactional dispatch outbox: deterministic event ids, append-only JSONL, idempotent deliver/ack, read-only probe + explicit repair, crash/lost-wake tests, stale writer; t352 22/22; T-346 8/8; T-347 25/25; no new powers/agents/LLM/network; lease not started','rc':0}]
for f in ['lab/reports/T-352-OUTBOX-R1.md','lab/reports/T-352-OUTBOX-R1.json','docs/TASK-LIFECYCLE-RELIABILITY.md','core/task_outbox.py','core/task_dispatch.py','core/task_protocol.py','bin/task_outbox.py','bin/task_dispatch.py','tests/t352_outbox_cases.py','tests/test_contracts.py']:
    p=R/f; ev.append({'kind':'file','ref':f,'sha256':h(p)})
for f in ['summary.json','t352-outbox-cases.log','t346-regression.log','t347-regression.log','t125-dispatch.log','test-contracts.log','finalize_t352.py']:
    p=EV/f
    if p.exists(): ev.append({'kind':'file','ref':str(p.relative_to(R)).replace('\\','/'),'sha256':h(p)})
Path(R/'lab/tasks/T-352-result.json').write_text(json.dumps({'verdict':'PASS','evidence':ev,'limitations':'Slice 2 only: transactional-equivalent claim+dispatch via board lock, board.save_locked, deterministic append-only outbox event ids, idempotent deliver/ack, read-only recovery probe + explicit repair of missing events. Not a single multi-file atomic transaction; no automatic delivery/send; lead uses existing send path; no agents/LLM/network/new powers; Task schema and D-136/T-347 gates unchanged. Lease/heartbeat/expiry (slice 3) not implemented. Local full test_contracts stops at unrelated local T-263 artifact; T-352 22/22, T-346 8/8, T-347 25/25, T-125 dispatch wrapper pass. Lead review requested.'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('T-352 finalized',len(ev),'report sha',h(R/'lab/reports/T-352-OUTBOX-R1.md'))
