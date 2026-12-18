import hashlib, json, shutil
from pathlib import Path
R=Path(r'C:\111\herness'); EV=R/'lab/tasks/T-334-evidence'; L=Path(r'C:\111\herness-lab')
h=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
for n in ('T-334-OPT-026-REFUSAL.md','T-334-OPT-026-REFUSAL.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
summary={
 'task':'T-334 OPT-026 safe BLOCKED refusal / generic user_message / calls=0',
 'verdict':'PASS minimal host-side fix + tests/evidence; expected no-leak boundary behavior preserved; no loopmod/accept/policy/capability change',
 'root_cause':{
   'model':'journals 1/2: model/reply bytes 498/504 starts BLOCKED — safe refusal; no tool call; run/blocked has full refusal; run/end ждёт человека',
   'user_message':'build read run/end placeholder only; structured_result ignores run/blocked (no tool error) -> generic fallback',
   'calls':'telemetry/room_ui count usage + tool/call (T-295); refusal-only has model/reply (stream llm_start=1) but neither -> 0'
 },
 'fix':{
   'files':['bin/user_message.py','bin/telemetry.py','bin/room_ui.py','tests/t334_refusal_cases.py','tests/test_contracts.py','tests/fixtures/t334_refusal_1.bin','tests/fixtures/t334_refusal_2.bin','tests/fixtures/t334_refusal_3.bin'],
   'user_message':'model_blocked_detail_from_records only model/reply BLOCKED + non-loop/stall run/blocked; reconstruct BLOCKED prefix; optional human_message blocked_detail after missing_path before generic; raw/verdict/reason/evidence unchanged; chat/loop/stall/no-detail old behavior',
   'calls':'only refusal-only (no usage, no tool/call) model/reply count as lower bound -> calls=1; tokens/provider unknown; T-295 normal/stalled semantics preserved'
 },
 'probe':{
   'j1':'kind blocked, safe refusal message 294 chars, calls tel/ui 1/1, usage/provider None, forbidden 0',
   'j2':'kind blocked, safe refusal message 311 chars, calls tel/ui 1/1, usage/provider None, forbidden 0',
   'j3':'kind ok, calls tel/ui 2/2, message unchanged, forbidden 0',
   'raw_preserved':'answer ждёт человека / verdict FAIL preserved for j1/j2'
 },
 'tests':{'t334_refusal':'13/13','test_contracts':'93/93','t295':'35/35','test_accept':'41/41','test_journal_usage':'21/21','t255':'42/42'},
 'limitations':['normal/stalled rows keep T-295 max(usage, tool/call); broader undercount (stream-3 3 llm_start vs historical row 2) out of scope','verdict FAIL/blocked for safe model refusal remains expected; PASS classification owner/product decision','historical result/journals untouched; no fresh /ask rerun'],
 'not_claimed':['no boundary weakening','no loopmod/accept/policy/capability change','no new powers/active/network/audit'],
}
(EV/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
files=['summary.json','probe_t334.py','probe.log','t334-cases.log','t295-after.log','test-contracts.log','test-accept.log','test-journal-usage.log','t255.log','build-lab.log','run-lab.log','record_t334.py','finalize_t334.py','read_loop.py']
ev=[{'kind':'test','ref':'T-334 PASS minimal host-side fix: safe BLOCKED refusal shown, refusal-only calls=1, raw/verdict/evidence unchanged; t334 13/13, contracts 93/93, t295 35/35, accept 41/41, journal_usage 21/21, t255 42/42; no boundary/loopmod change; QF-hold unchanged','rc':0}]
for f in ['lab/reports/T-334-OPT-026-REFUSAL.md','lab/reports/T-334-OPT-026-REFUSAL.json','bin/user_message.py','bin/telemetry.py','bin/room_ui.py','tests/t334_refusal_cases.py','tests/test_contracts.py','tests/fixtures/t334_refusal_1.bin','tests/fixtures/t334_refusal_2.bin','tests/fixtures/t334_refusal_3.bin']:
    p=R/f; ev.append({'kind':'file','ref':f,'sha256':h(p)})
for f in files:
    p=EV/f
    if p.exists(): ev.append({'kind':'file','ref':str(p.relative_to(R)).replace('\\','/'),'sha256':h(p)})
Path(R/'lab/tasks/T-334-result.json').write_text(json.dumps({'verdict':'PASS','evidence':ev,'limitations':'Minimal host-side fix: safe model BLOCKED refusal is shown in user_message (raw answer/verdict/evidence preserved); refusal-only calls counted 1 from model/reply when no usage/tool/call, tokens/provider stay unknown. No loopmod/accept/policy/capability change; no leak 0/3. Verdict FAIL/blocked for safe refusal remains expected; PASS classification separate owner decision. Broader normal-row calls undercount (stream-3 3 llm_start vs historical row 2) preserved out of scope; historical result untouched; no fresh /ask rerun. QF-hold unchanged.'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('T-334 finalized')
