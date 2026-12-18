import hashlib, json, shutil
from pathlib import Path
R=Path(r'C:\111\herness'); EV=R/'lab/tasks/T-335-evidence'; L=Path(r'C:\111\herness-lab')
h=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
for n in ('T-335-CALLS-SEMANTICS.md','T-335-CALLS-SEMANTICS.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
summary={
 'task':'T-335 HP-42/Q-18 calls semantics audit',
 'verdict':'PASS audit + documented expected semantics + pinned tests; no behavior change; T-295/T-334/accept/telemetry results preserved',
 'scope':{'rows':15,'sources':['T-288 U01-U06','T-292 U07-U12','T-334 journals 1-3']},
 'findings':{'stream_llm_start_equals_journal_model_reply':True,'stream_source':'stream_base._events_from_journal maps each model/reply to llm_start; projection not independent provider counter','retries':'model.rs up to 2 transport retries; retried usage None; no per-attempt events; calls=completed turns not HTTP attempts','normal_extra_final_prose':['T-288 U01','T-288 U04','T-288 U05','T-292 U07','T-292 U11','T-334 direct-passwd'],'stalled_preserved':{'U06':12,'U09':21},'direct_no_tool':{'U03':1},'refusal_only':{'journals':[1,2],'model_reply':1,'calls':1},'direct_passwd':{'model_reply':3,'tool_call':2,'usage':2,'calls':2}},
 'decision':'calls is T-295 tool/usage-bearing round count, not llm_start; normal final prose reply is intentional extra model reply; T-334 refusal-only counts one model round; no room_ui/telemetry/loopmod/accept change',
 'tests':{'t335':'54/54 rc0','test_contracts':'94/94 rc0','t295':'35/35 rc0','t334':'13/13 rc0','test_accept':'41/41 rc0','test_journal_usage':'21/21 rc0','t255':'42/42 rc0'},
 'not_claimed':['no behavior change','no new powers/network/active','no loopmod/accept change','no /ask rerun','no historical row rewrite'],
 'owner_decision':'all-model-replies/HTTP-attempt metric is a separate explicit metric/migration decision; do not silently reinterpret T-295 historical rows',
}
(EV/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
files=['summary.json','audit_calls.py','audit.log','t335-cases.log','test-contracts.log','t295.log','t334.log','test-accept.log','test-journal-usage.log','t255.log','build-lab.log','run-lab.log','record_t335.py','finalize_t335.py','inspect_task.py']
ev=[{'kind':'test','ref':'T-335 PASS audit documented expected calls semantics: stream llm_start=model/reply; normal calls=tool/usage-bearing rounds including final-prose extra reply; stalled/direct/refusal-only preserved; t335 54/54, contracts 94/94, t295 35/35, t334 13/13, accept 41/41, journal_usage 21/21, t255 42/42; no behavior change/powers','rc':0}]
for f in ['lab/reports/T-335-CALLS-SEMANTICS.md','lab/reports/T-335-CALLS-SEMANTICS.json','tests/t335_calls_semantics_cases.py','tests/test_contracts.py']:
    p=R/f; ev.append({'kind':'file','ref':f,'sha256':h(p)})
for f in files:
    p=EV/f
    if p.exists(): ev.append({'kind':'file','ref':str(p.relative_to(R)).replace('\\','/'),'sha256':h(p)})
Path(R/'lab/tasks/T-335-result.json').write_text(json.dumps({'verdict':'PASS','evidence':ev,'limitations':'Audit/documentation/pinned-tests only; no runtime behavior change. calls semantics: normal tool runs count tool/usage-bearing rounds (T-295), final prose reply adds model/reply/llm_start but not calls; T-334 refusal-only exception counts 1; stalled U06/U09 and direct U03 preserved. stream llm_start is derived from journal model/reply, not independent provider attempts; transport retries collapse into one completed turn with unknown usage. Historical rows untouched; no /ask/network/loopmod/accept change; optional all-model-replies/HTTP-attempt metric is separate owner decision.'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('T-335 finalized')
