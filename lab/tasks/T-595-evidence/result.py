from pathlib import Path
import hashlib,json,subprocess
r=Path(r'C:\111\herness');h=lambda p:hashlib.sha256((r/p).read_bytes()).hexdigest()
def ref(p,k,rc=None):
 d={'kind':k,'ref':p,'sha256':h(p)}
 if rc is not None:d['rc']=rc
 return d
e='lab/tasks/T-595-evidence/'
out={'verdict':'PASS','commit':'bee15fe9','reason':'Docs-only owner one-pager with six exact commands, current code/test and CLI outcomes, synthetic/grading limits, synthetic grid 3885 compact JSON/3857 declared bytes not universal 4KB, OCR session failure not Windows-wide detection, verified current Win32 fallback vs UIA COM unavailable, T-591 16/16 synthetic. Live replay rc0: identity 14, grid 13, ledger 17, R3 CLI 10, TaskContract 23; result verifier + current events 37 (21+16), R3 PASS and ledger/event demos rc0. 17 relative targets exist. No README/UI change/deploy.',
 'evidence':[ref('docs/nexus/AV-R3-STATUS-ONEPAGER-RU.md','file'),ref('lab/reports/T-595-OWNER-ONEPAGER.md','report'),ref(e+'check-onepager.log','test',0),ref(e+'green-replay-summary.json','file'),ref(e+'identity-14.stderr.log','test',0),ref(e+'grid-13.stderr.log','test',0),ref(e+'ledger-17.stderr.log','test',0),ref(e+'task-23.stderr.log','test',0),ref(e+'extra-counts.log','test',0),ref(e+'r3pass.stdout.log','command',0),ref(e+'ledger.stdout.log','command',0),ref(e+'event.stdout.log','command',0)],
 'limitations':'Docs-only and scoped offline/synthetic replay. No new UIA/OCR live scan, real benchmark, Windows performance certification or Office calculation claim. T-580 OCR is PARTIAL and T-593 degraded Win32 is not UIA. Run-time numbers can vary; TEMP aliases can diverge. README unchanged and no UI/deploy.',
 'agent_impact':'no','agent_note':'не влияет: сводка для владельца и проверки ссылок; runtime, права и данные не изменялись.',
 'ui_evidence':'No new live UI or visual evidence: six offline/file/temp commands validated; explicit PARTIAL/no UIA OCR or shared benchmark claim.'}
p=r/'lab/tasks/T-595-result.json'
if p.exists(): assert json.loads(p.read_text(encoding='utf-8'))==out
else:p.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
py=r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
for c in ([py,'-B','bin/subagent_executor.py','--record-result','T-595','--executor','executor-ui','--result','lab/tasks/T-595-result.json'],[py,'-B','bin/task_protocol.py','worklist','lab/tasks/board.json','--write']):
 rc=subprocess.call(c,cwd=r)
 if rc:raise SystemExit(rc)
