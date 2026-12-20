from pathlib import Path
import hashlib,json,subprocess
r=Path(r'C:\111\herness'); py=r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
def item(p,k,rc=None):
 d={'kind':k,'ref':p,'sha256':hashlib.sha256((r/p).read_bytes()).hexdigest()}
 if rc is not None:d['rc']=rc
 return d
e='lab/tasks/T-611-evidence/'
out={'verdict':'PASS','commit':'edf3cfae','reason':'Docs-only T-611 dated 06:25 owner summary preserving old text. Actual installed UI SHA 8bc522a7467965ebdbce12ab36ea857159631a362d99b89291b3b6c30e971ed4 and backup SHA 095293e8a065688ef9165869d7583724d72c4bfcbebe27397c781d9b651fcc8c checked read-only; accepted T-603 240/240 log and 488-byte real fixture decoder guard. Running window needs restart to show deployed image. T-608 exact Save on bigger ~20pt controls five repeated calls vs fragile 10pt; scaling unchanged pixels excluded; native UIA T-604 claimed, T-601 managed client gets only unnamed Pane for Tk. T-605 negative ROI and T-606 own limited mixed OCR retained. All 32 relative links valid.',
 'evidence':[item('docs/nexus/AV-R3-STATUS-ONEPAGER-RU.md','file'),item('lab/reports/T-611-ONEPAGER-0625.md','report'),item(e+'link-check.log','test',0),item(e+'cert-facts.json','file'),item(e+'check-update.py','file'),item('lab/tasks/T-603-evidence/cargo-lib-full-final.log','file'),item('lab/tasks/T-603-evidence/deploy.log','file'),item('lab/tasks/T-608-result.json','file')],
 'limitations':'Docs/link/hash and existing log integrity read-only. No fresh UI run, OCR/tests/build/install/restart or root rebuild; T-604 still claimed. OCR large raw includes CRLF and small buttons unresolved; excluded scaling experiment. Historical earlier COM binding explanation superseded by managed UIA diagnosis and remains labeled historical.',
 'agent_impact':'no','agent_note':'не влияет: сводка и проверка ссылок/истории; GUI, runtime и права не менялись.',
 'ui_evidence':'Read-only on-disk canonical UI and backup hash verification, actual installed UI image updated in prior T-603. Open window still old until restart; no screenshot or live UI capture this docs task.'}
p=r/'lab/tasks/T-611-result.json'
if p.exists(): assert json.loads(p.read_text(encoding='utf-8'))==out
else:p.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for cmd in ([py,'-B','bin/subagent_executor.py','--record-result','T-611','--executor','executor-ui','--result','lab/tasks/T-611-result.json'],[py,'-B','bin/task_protocol.py','worklist','lab/tasks/board.json','--write']):
 rc=subprocess.call(cmd,cwd=r)
 if rc:raise SystemExit(rc)
