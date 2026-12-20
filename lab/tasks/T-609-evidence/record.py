from pathlib import Path
import hashlib,json,subprocess
r=Path(r'C:\111\herness'); py=r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
def item(p,k,rc=None):
 d={'kind':k,'ref':p,'sha256':hashlib.sha256((r/p).read_bytes()).hexdigest()}
 if rc is not None:d['rc']=rc
 return d
e='lab/tasks/T-609-evidence/'
out={'verdict':'PASS','commit':'3042b3ec','reason':'Docs-only T-609 appends dated plain RU findings to OCR guide while preserving prior text. T-605 original JSON: 12 cases, 180 ROI +180 baseline=360, no exact raw button word/CER0 across ROI; increased scale/threshold/PSM not cure for tiny Tk labels. T-606 original separate records: native-app own fixture client-only 600x178 scope says Title bar excluded; recorded own-raw variants have nonclient pixels and ROI 500x150 reads three texts but raw extras }, CRLF: raw whole-output CER label 1.7407, edit 1.3125, button 17.5; document distinguishes recorded comparisons from fresh run, no foreign app claim. OCR mixed/degraded; UIA native T-604 and Tk cause T-608 in progress. Link checks 20 targets rc0.',
 'evidence':[item('docs/nexus/AV-OCR-PLAIN-RU.md','file'),item('lab/reports/T-609-OCR-ROI-PLAIN-RU.md','report'),item(e+'link-check.log','test',0),item(e+'check-update.py','file'),item('lab/tasks/T-605-evidence/roi-results.json','file'),item('lab/tasks/T-606-evidence/winforms/native-app-results.json','file'),item('lab/tasks/T-606-evidence/winforms/native-correction-results.json','file')],
 'limitations':'Docs and integrity checks against recorded measurement JSON/PNG metadata only; no new live UI capture, OCR, input, app install or universal small-button solution. Native-app capture excludes title vs separate raw-clip includes border/frame; raw whole-output CER >1 from extras not word correctness. T-604 and T-608 pending.',
 'agent_impact':'no','agent_note':'не влияет: пояснение и доказательные ссылки, интерфейс и рабочие данные не изменялись.',
 'ui_evidence':'No new live GUI or screenshots this task. Primary recorded own synthetic WinForms captures and OCR measurements verified; no foreign app read. OCR degraded evidence not UIA.'}
p=r/'lab/tasks/T-609-result.json'
if p.exists(): assert json.loads(p.read_text(encoding='utf-8'))==out
else:p.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for cmd in ([py,'-B','bin/subagent_executor.py','--record-result','T-609','--executor','executor-ui','--result','lab/tasks/T-609-result.json'],[py,'-B','bin/task_protocol.py','worklist','lab/tasks/board.json','--write']):
 rc=subprocess.call(cmd,cwd=r)
 if rc:raise SystemExit(rc)
