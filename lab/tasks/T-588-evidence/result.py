from pathlib import Path
import hashlib,json,subprocess
r=Path(r'C:\111\herness');h=lambda p:hashlib.sha256((r/p).read_bytes()).hexdigest()
def ref(p,k,rc=None):
 d={'kind':k,'ref':p,'sha256':h(p)}
 if rc is not None:d['rc']=rc
 return d
out={'verdict':'PASS','commit':'9acea6f2','reason':'Docs-only T-588 plain-Russian R3 quickstart: commands python -B tools/av_r3_pass.py, --tamper formula and source explain stdlib CSV→XLSX→independent gate; real PASS rc0 and both CONTRADICTED rc1 verified on physical non-aliased TEMP. Honest limits: no Office execution/calculation, no UIA, not arbitrary workbooks, forbidden flag is caller evidence. AgentView auxiliary. Local link/command/outcome checks rc0; README untouched/no deploy.',
 'evidence':[ref('docs/nexus/AV-R3-QUICKSTART-RU.md','file'),ref('lab/reports/T-588-R3-QUICKSTART.md','report'),ref('lab/tasks/T-588-evidence/check-links.txt','test',0),ref('lab/tasks/T-588-evidence/positive-physical.log','command',0),ref('lab/tasks/T-588-evidence/formula-physical.log','command',1),ref('lab/tasks/T-588-evidence/source-physical.log','command',1),ref('lab/tasks/T-588-evidence/positive-shortpath.log','command',1)],
 'limitations':'Docs/link check and manual replay of existing R3 three CLI outcomes only; no original T-579 test suite rerun, not live UI/UIA certification. Standard Windows temp alias can produce path-mismatch CONTRADICTED even with verify_goal PASS; documented and replayed with physical TEMP. No README/runtime/deploy changes.',
 'agent_impact':'no','agent_note':'не влияет: docs-only quickstart, файловый runtime и права не изменены.',
 'ui_evidence':'Docs-only, no live UI or screenshots; CLI receipts/link checks only.'}
p=r/'lab/tasks/T-588-result.json'
if p.exists(): assert json.loads(p.read_text(encoding='utf-8'))==out
else:p.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
raise SystemExit(subprocess.call([r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe','-B','bin/subagent_executor.py','--record-result','T-588','--executor','executor-ui','--result','lab/tasks/T-588-result.json'],cwd=r))
