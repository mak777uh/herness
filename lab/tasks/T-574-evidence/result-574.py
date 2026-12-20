from pathlib import Path
import hashlib,json,subprocess
r=Path(r'C:\111\herness')
def h(p):return hashlib.sha256((r/p).read_bytes()).hexdigest()
def entry(p,k,rc=None):
 d={'kind':k,'ref':p,'sha256':h(p)}
 if rc is not None:d['rc']=rc
 return d
out={'verdict':'PARTIAL','commit':'4f256ec5','reason':'Sparse deterministic Hungarian/primal-dual one-to-one matching in core/agent_view_identity.py with canonical signature tie-break; original core+v2draft 58/58 pass. New guards 13/14 pass, own test_12 has an incorrect expectation for OK vs DIFFERENT (cost .386 <= .75). On one-frame synthetic unique-key subset old greedy already retained same IDs; no invented improvement. Anonymous twins with swapped geometry keep two geometry-anchored IDs, not guaranteed semantic labels; changed rule tested under nonambiguous fixtures.',
 'evidence':[entry('core/agent_view_identity.py','file'),entry('tests/test_agent_view_identity.py','file'),entry('lab/tasks/T-574-evidence/identity14-final.log','test',101),entry('lab/tasks/T-574-evidence/regression-first.log','test',0),entry('lab/tasks/T-574-evidence/direct-comparison.log','file'),entry('lab/tasks/T-574-evidence/direct-before-after.json','file'),entry('lab/reports/T-574-IDENTITY.md','report'),entry('docs/nexus/AGENT-VIEW-IDENTITY-R0.md','file')],
 'limitations':'14 own guards not all green (1 local similarity expectation); only synthetic fixture, no H-AV2 ≥.95 certification. Earlier exploratory benchmark tools were removed/uncommitted; committed direct-before-after has exact snapshot signatures for old/new. Not deployed.',
 'agent_impact':'maybe','agent_note':'Затрагивает identity matching в Agent-View v2; выбор назначения меняется, для неоднозначных twins/H-AV2 нет гарантии, а core regressions зелёные.',
 'ui_evidence':'Docs/identity unit tests only; no visual UI change.'}
p=r/'lab/tasks/T-574-result.json'
if p.exists(): assert json.loads(p.read_text(encoding='utf-8'))==out
else:p.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(h('lab/tasks/T-574-result.json'))
raise SystemExit(subprocess.call([r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe','-B','bin/subagent_executor.py','--record-result','T-574','--executor','executor-ui','--result','lab/tasks/T-574-result.json'],cwd=r))
