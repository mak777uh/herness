from pathlib import Path
import hashlib, json, subprocess
r=Path(r'C:\111\herness')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p,k,rc=None):
    d={'kind':k,'ref':p,'sha256':sha(r/p)}
    if rc is not None: d['rc']=rc
    return d
out={'verdict':'PASS','reason':'Docs-only T-571: README Agent-View section reachable short list of all three plain-RU explainers from the network-search area; old/contract/R3 docs cross-link each other; added missing R3→contract link, clarified token economics wording. readme_check and readability rc0; link test 1/1 rc0 and layout/link audit rc0; numbers block unchanged. Docs and T-571 evidence pushed in 427a10c1.',
'evidence':[ref('docs/nexus/AGENT-VIEW-R3-PLAIN-RU.md','file'), ref('README.md','file'), ref('docs/nexus/AGENT-VIEW-PLAIN-RU.md','file'),
 ref('lab/reports/T-571-DISCOVERABILITY.md','report'), ref('lab/tasks/T-571-evidence/own-readme_check.log','command',0),
 ref('lab/tasks/T-571-evidence/own-readme_readability.log','command',0), ref('lab/tasks/T-571-evidence/own-links-final.log','test',0),
 ref('lab/tasks/T-571-evidence/own-audit.txt','file'), ref('lab/tasks/T-571-evidence/check-t571-own.py','file')],
 'limitations':'Local docs links/phrase/readme checks only, no browser navigation, UI, deploy, external CI observation or full WCAG certification. Existing AGENT-VIEW-PLAIN-RU.md includes concurrent edits; docs-only commit 427a10c1 excludes other tasks.',
 'ui_evidence':'Docs-only: README and three plain-RU explainers link paths verified from disk; readme_check rc0, readability rc0, link test rc0. No new rendering or live CUA was attempted; no UI claims.',
 'agent_impact':'no','agent_note':'не влияет: только доступность пояснительных документов и проверка ссылок, runtime не менялся.',
 'commit':'427a10c1'}
p=r/'lab/tasks/T-571-result.json'
if p.exists():
    prior=json.loads(p.read_text(encoding='utf-8'))
    assert 'T-571' in prior.get('reason','') and prior.get('verdict') not in ['PASS'], 'do not overwrite competing close'
p.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(sha(p))
raise SystemExit(subprocess.call([r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe','-B','bin/subagent_executor.py','--record-result','T-571','--executor','executor-ui','--result','lab/tasks/T-571-result.json'],cwd=str(r)))
