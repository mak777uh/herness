import hashlib, json, shutil
from pathlib import Path
R=Path(r'C:\111\herness'); EV=R/'lab/tasks/T-353-evidence'; L=Path(r'C:\111\herness-lab')
h=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
for n in ('T-353-LEASE-R1.md','T-353-LEASE-R1.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
summary={
 'task':'T-353 / T-346 slice 3: optional leases, heartbeat, expiry probe, explicit reap audit',
 'verdict':'PASS design + smallest tested slice; lead review requested; no auto-reaping/agents/LLM/network/new powers',
 'fields':['lease_owner','lease_generation','lease_until','heartbeat_at'],
 'opt_in':'TaskBoard.claim(..., lease_ttl, now); legacy claim unchanged; no implicit lease fields in dispatch/old boards',
 'heartbeat':'current owner==lease_owner + exact generation + before expiry; extends heartbeat_at/lease_until; expired not resurrected',
 'probe':'read-only expiry_probe + CLI probe; unleased active listed, never reaps/writes',
 'reap':'explicit lead/owner actor + generation guard + expired only -> requeue open; lease_generation preserved; append-only <board>.lease-audit.jsonl (herness.tasklease.audit.v1); no auto reaper',
 'tests':{'t353':'33/33 rc0','focused_wrappers':'T-125/T-346/T-347/T-350/T-352/T-353 all ok','t346':'8/8','t347':'25/25','t350':'19/19','t352':'22/22','local_full_contracts':'stops at unrelated local T-263 saved-row artifact'},
 'not_claimed':['automatic reaping/watcher','automatic agents/LLM/network/new powers','mandatory lease for legacy claims','lease-aware dispatch wiring','crash repair of audit append gap','Task status/schema bump'],
}
(EV/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
ev=[{'kind':'test','ref':'T-353 PASS design+slice3: optional lease fields, controlled-clock claim/heartbeat (owner+generation+not expired), read-only expiry probe, explicit lead/owner reap/requeue generation guard + append-only audit; t353 33/33; T-125/T-346/T-347/T-350/T-352 focused wrappers ok; no auto-reap/agents/LLM/network/new powers','rc':0}]
for f in ['lab/reports/T-353-LEASE-R1.md','lab/reports/T-353-LEASE-R1.json','docs/TASK-LIFECYCLE-RELIABILITY.md','core/task_protocol.py','core/task_lease.py','bin/task_lease.py','bin/task_protocol.py','tests/t353_lease_cases.py','tests/test_contracts.py']:
    p=R/f; ev.append({'kind':'file','ref':f,'sha256':h(p)})
for f in ['summary.json','t353-lease-cases.log','t346-regression.log','t347-regression.log','t350-regression.log','t352-regression.log','focused-contract-wrappers.log','finalize_t353.py']:
    p=EV/f
    if p.exists(): ev.append({'kind':'file','ref':str(p.relative_to(R)).replace('\\','/'),'sha256':h(p)})
Path(R/'lab/tasks/T-353-result.json').write_text(json.dumps({'verdict':'PASS','evidence':ev,'limitations':'Slice 3 only: optional lease_owner/lease_generation/lease_until/heartbeat_at fields, opt-in lease claim with controlled clock, heartbeat only current owner+generation and only before expiry, read-only expiry probe, explicit lead/owner reap/requeue with generation guard and append-only audit. No automatic reaping/watcher; no agents/LLM/network/new powers; legacy claims unleased and only listed; heartbeat requires caller TTL; audit appended after board commit (crash between board save/audit not repaired here); no Task status/schema bump; D-136/T-347/outbox/T-346 tests preserved (focused wrappers all ok; local full test_contracts stops at unrelated T-263 artifact). Lease-aware dispatch wiring future; lead review requested.'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('T-353 finalized',len(ev),'report sha',h(R/'lab/reports/T-353-LEASE-R1.md'))
