from pathlib import Path
import hashlib,json,subprocess
r=Path(r'C:\111\herness'); py=r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
def item(p,k,rc=None):
 d={'kind':k,'ref':p,'sha256':hashlib.sha256((r/p).read_bytes()).hexdigest()}
 if rc is not None:d['rc']=rc
 return d
e='lab/tasks/T-598-evidence/'
out={'verdict':'PASS','commit':'c96cfb00','reason':'Docs-only T-598: appended dated 05:40 section to owner status one-pager, preserving old text and six commands. Current portable Tesseract on synthetic PNG returned real output twice, 7 runs each, CER 2/27 including CRLF, medians 232.3/193.4ms. T-594 temp venv OCR_READY pytesseract 0.3.13 Pillow 13.0.0 Tesseract 5.4.0.20240606; dry-run plan rc0, no install. Clarifies real UI capture still pending, degraded Win32 is not UIA, synthetic event prototype 16/16. All 25 relative targets exist.',
 'evidence':[item('docs/nexus/AV-R3-STATUS-ONEPAGER-RU.md','file'),item('lab/reports/T-598-ONEPAGER-UPDATE.md','report'),item(e+'check-update.py','file'),item(e+'link-check.log','test',0),item(e+'ocr-dry.out','command',0),item('lab/tasks/T-592-evidence/tesseract-measurement.json','file'),item('lab/tasks/T-592-evidence/tesseract-recheck.json','file'),item('lab/tasks/T-594-evidence/run4.json','file')],
 'limitations':'Docs-only update plus local dry-run and reading existing OCR/Win32 artifacts. No new live OCR UI capture, UIA COM, benchmark, global install, code or UI deploy; T-596 still in progress. Timing excludes Python startup and is on one artificial PNG.',
 'agent_impact':'no','agent_note':'не влияет: обновление пояснительного документа, runtime и продуктовые данные не изменялись.',
 'ui_evidence':'No live UI or screenshot verification. Synthetic OCR PNG evidence only; real UI capture remains pending. Dry-run plan and local links checked.'}
p=r/'lab/tasks/T-598-result.json'
if p.exists(): assert json.loads(p.read_text(encoding='utf-8'))==out
else:p.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for cmd in ([py,'-B','bin/subagent_executor.py','--record-result','T-598','--executor','executor-ui','--result','lab/tasks/T-598-result.json'],[py,'-B','bin/task_protocol.py','worklist','lab/tasks/board.json','--write']):
 rc=subprocess.call(cmd,cwd=r)
 if rc:raise SystemExit(rc)
