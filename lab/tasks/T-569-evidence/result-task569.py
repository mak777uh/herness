import hashlib, json, subprocess
from pathlib import Path

r = Path(r'C:\111\herness')
ev = r/'lab/tasks/T-569-evidence'
doc = r/'docs/nexus/AGENT-VIEW-R3-PLAIN-RU.md'
report = r/'lab/reports/T-569-PLAIN-RU.md'
commit = '476b1570'  # immutable T-569 docs commit, not another executor's later HEAD
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
assert json.loads((ev/'check-doc.txt').read_text(encoding='utf-8'))['doc_sha256'] == sha(doc), 'check is stale, rerun after any edit'
assert 'Ran 1 test' in (ev/'t564-regression.txt').read_text(encoding='utf-8') and 'OK' in (ev/'t564-regression.txt').read_text(encoding='utf-8')
ref = lambda rel, kind: {'kind':kind, 'ref':rel, 'sha256':sha(r/rel)}
result = {
 'verdict':'PASS',
 'reason':'Docs-only T-569: created new AGENT-VIEW-R3-PLAIN-RU.md explaining Task Contract, independent Finish Gate, auxiliary AgentView/UIA/screenshots; explicit unknown/confidence, no 100% realism claim, one reproducible temp scenario as plan not measured, bytes vs tokens/episode economics, and excluded own capture/OCR/input/universal driver. Five relative links resolve; Python doc checks rc0, T-564 regression rc0. Existing plain note not included in commit.',
 'evidence':[ref('docs/nexus/AGENT-VIEW-R3-PLAIN-RU.md','file'), ref('lab/reports/T-569-PLAIN-RU.md','report'),
             ref('lab/tasks/T-569-evidence/check_doc.py','file'), ref('lab/tasks/T-569-evidence/check-doc.txt','file'),
             dict(ref('lab/tasks/T-569-evidence/t564-regression.txt','test'), rc=0)],
 'limitations':'Scope is prose and local link/phrase checks only; no runtime, benchmark, CUA, README check, or source/UI/deploy change. T-564 existing note has other uncommitted concurrent additions, left untouched and not in this commit. Specs are descriptive sources of architecture, not proof of an end-to-end implementation.',
 'agent_impact':'no',
 'agent_note':'не влияет: docs-only пояснение направления без изменений агентного runtime, прав или интерфейса.',
 'commit':commit,
 'evidence-rc-fix-marker':False,
}
p = r/'lab/tasks/T-569-result.json'
match = p.exists() and json.loads(p.read_text(encoding='utf-8')) == result
print('matches',match,'commit',commit)
if not match:
    p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('result',sha(p),'commit',commit)
