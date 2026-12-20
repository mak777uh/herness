from pathlib import Path
import hashlib,json,subprocess
r=Path(r'C:\111\herness'); py=r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
def item(p,k,rc=None):
 d={'kind':k,'ref':p,'sha256':hashlib.sha256((r/p).read_bytes()).hexdigest()}
 if rc is not None:d['rc']=rc
 return d
e='lab/tasks/T-607-evidence/'
out={'verdict':'PASS','commit':'dc4c3626','reason':'T-607 docs-only: simple Russian owner explainer states own Tk PrintWindow Tesseract synthetic evidence, actual OCR E2E exit codes/artifacts, separately defined raw CER 10/27 vs normalized E2E score, small 10pt buttons unreliable even labels mostly readable. Managed UIA tiny Tk unnamed Pane; T-604 pending. OCR degraded evidence not UIA, Outcome-First and auxiliary AgentView. Offline actual dry-run rc0; 13 relative links and two command blocks checked; no README/runtime/UI edit or new live capture.',
 'evidence':[item('docs/nexus/AV-OCR-PLAIN-RU.md','file'),item('lab/reports/T-607-OCR-PLAIN-RU.md','report'),item(e+'dry-run.out','command',0),item(e+'check-explainer.py','file'),item(e+'check-explainer.out','test',0),item('lab/tasks/T-596-evidence/ui-ocr-measurement.json','file'),item('lab/tasks/T-599-evidence/live/transcript.json','file')],
 'limitations':'Docs/link validation and offline dry-run only. OCR claims are accepted bounded synthetic/own-window prior measurements, no new live window capture or named native UIA claim; UIA managed client sees Pane-only Tk, native T-604 still in progress. Button recognition brittle at 10pt; BitBlt black is an earlier bounded experiment.',
 'agent_impact':'no','agent_note':'не влияет: пояснительный документ/ссылки, код и UI в этом срезе не изменялись.',
 'ui_evidence':'No new live GUI or screenshots. Existing saved T-596/T-599 synthetic screenshots verified as linked; OCR degraded not UIA; dry-run output only and no ui.png or transcript.json generated.'}
p=r/'lab/tasks/T-607-result.json'
if p.exists(): assert json.loads(p.read_text(encoding='utf-8'))==out
else:p.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for cmd in ([py,'-B','bin/subagent_executor.py','--record-result','T-607','--executor','executor-ui','--result','lab/tasks/T-607-result.json'],[py,'-B','bin/task_protocol.py','worklist','lab/tasks/board.json','--write']):
 rc=subprocess.call(cmd,cwd=r)
 if rc:raise SystemExit(rc)
