from pathlib import Path
import hashlib,json,subprocess
r=Path(r'C:\111\herness'); h=lambda p:hashlib.sha256((r/p).read_bytes()).hexdigest()
def ref(p,k,rc=None):
 d={'kind':k,'ref':p,'sha256':h(p)}
 if rc is not None:d['rc']=rc
 return d
out={'verdict':'PARTIAL','commit':'a5314b0f','reason':'Own temporary Tk fixture launches and UIA probe stops before any act with typed UIA_UNAVAILABLE (COM 0x80040154 REGDB_E_CLASSNOTREG CLSID FF48DBA4-60EF-4201-AA87-540905B7C0D2), exit code 2. Transcript recorded before/after raw snapshots absent; no real read→act→verify pass claimed. No personal data/network/action.',
 'evidence':[ref('tools/av_e2e_temp.py','file'),ref('lab/reports/T-577-E2E.md','report'),ref('docs/nexus/AV-E2E-TEMP-R0.md','file'),ref('lab/tasks/T-577-evidence/run1/transcript.json','file')],
 'limitations':'Real UIA COM unavailable, so typed unavailability only; no action, no fresh real snapshot/diff or verified fixture state transition. Native caption diagnostic is not UIA evidence. Needs registered provider in known authorized test environment and shape-aware adapter. No deploy.',
 'agent_impact':'no','agent_note':'не влияет: только тестовый Tk-харнесс и typed диагностика недоступности, изменений runtime/полномочий нет.',
 'ui_evidence':'No visual verification: temp Tk fixture started, COM probe returned UIA_UNAVAILABLE; no screen capture, no UI claim. runner returned exit 2 as expected for unavailable UIA.'}
p=r/'lab/tasks/T-577-result.json'
if p.exists(): assert json.loads(p.read_text(encoding='utf-8'))==out
else:p.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
raise SystemExit(subprocess.call([r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe','-B','bin/subagent_executor.py','--record-result','T-577','--executor','executor-ui','--result','lab/tasks/T-577-result.json'],cwd=r))
