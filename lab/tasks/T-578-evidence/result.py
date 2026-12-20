from pathlib import Path
import hashlib,json,subprocess
r=Path(r'C:\111\herness'); h=lambda p:hashlib.sha256((r/p).read_bytes()).hexdigest()
def ref(p,k,rc=None):
 d={'kind':k,'ref':p,'sha256':h(p)}
 if rc is not None:d['rc']=rc
 return d
out={'verdict':'PASS','commit':'1e15bb54','reason':'T-578 green scoped identity test/metrics slice: test_12 now correctly checks old aid+name similarity admits at cost 0.38625 and a different signature forces a fresh ID; near-tie explicitly checks one canonical identity_split. 14 identity +58 existing core/draft=72/72 OK. Stdlib tools/av_identity_metrics.py reports greedy vs Hungarian old-ID retention, diagnostic false-ID-loss and anonymous geometry twins with no invented truth. On ten planted single-perturbation fixtures both retain matching old IDs except one moved/renamed; no improvement claimed. Docs updated, pure stdlib.',
 'evidence':[ref('tests/test_agent_view_identity.py','file'),ref('tools/av_identity_metrics.py','file'),ref('lab/tasks/T-578-tests.log','test',0),ref('lab/tasks/T-578-evidence/paired-metrics.json','file'),ref('lab/tasks/T-578-evidence/paired-metrics.log','command',0),ref('lab/reports/T-578-IDF-METRICS.md','report'),ref('docs/nexus/AGENT-VIEW-IDENTITY-R0.md','file')],
 'limitations':'Synthetic fixture only, no H-AV2 threshold certification or UIA/live benchmark; FGR labelled false-ID-loss diagnostic not stored gone events. Anonymous twin geometry preserves position anchored old IDs for both algorithms but semantic attribution UNKNOWN. No source matching algorithm/UI changes or deploy.',
 'agent_impact':'no','agent_note':'не влияет: только тестовое ожидание agent-view identity и offline measurements/docs; production matching и runtime не менялись.',
 'ui_evidence':'No visual change or UI evidence: pure stdlib synthetic identity tests + offline fixture metrics only.'}
p=r/'lab/tasks/T-578-result.json'
if p.exists(): assert json.loads(p.read_text(encoding='utf-8'))==out,'preexisting different result, not overwriting'
else:p.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(h('lab/tasks/T-578-result.json'))
raise SystemExit(subprocess.call([r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe','-B','bin/subagent_executor.py','--record-result','T-578','--executor','executor-ui','--result','lab/tasks/T-578-result.json'],cwd=r))
