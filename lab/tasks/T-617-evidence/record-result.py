from pathlib import Path
import hashlib,json,subprocess
r=Path(r'C:\111\herness');py=r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
def ev(p,k,rc=None):
 o={'kind':k,'ref':p,'sha256':hashlib.sha256((r/p).read_bytes()).hexdigest()}
 if rc is not None:o['rc']=rc
 return o
e='lab/tasks/T-617-evidence/'
result={'verdict':'PASS','commit':'1015a211','reason':'Bounded synthetic T-617: explicit bool changed mask -> tiles -> connected ROIs -> fixture OCR stub or marked oracle fallback -> JSONL deltas/reducer/text. 17 tests rc0 with 0 skip: complete first snapshot then changed-only, stable EID, no-change/no OCR, unknown fallback not gone, partial fallback disabled complete=false, ROI budget, explicit known gone; preserved click/type mirror state with 1 full and 2 incremental outputs. CLI rc0 sample.jsonl/screen.md plus pipeline.jsonl/pipeline-screen.md; docs 14 links exist. No genuine capture, Tesseract/OCR/UIA/input; no universal GUI equivalence or frame batching claim.',
'evidence':[ev('tools/av_shell_mock_pipeline.py','file'),ev('tools/av_screen_shell_mock.py','file'),ev('tests/test_av_screen_shell_mock.py','file'),ev(e+'tests.log','test',0),ev(e+'demo.log','command',0),ev(e+'final-integrity.log','file'),ev(e+'pipeline.jsonl','file'),ev(e+'sample.jsonl','file'),ev(e+'screen.md','file'),ev('docs/nexus/AV-SCREEN-SHELL-MOCK-R0.md','report')],
'limitations':'SIMULATED ONLY bounded app-agnostic mock: boolean masks are not a real screen-diff API; planted oracle labels are not measured OCR. Oracle fallback optional and source marked oracle_simulated_fallback, confidence .75 fixture; missing OCR with fallback off -> incomplete/unknown. full_region_mask is an explicit fixture claim, not image classification. No real frame capture, input, UIA, Tesseract, performance/reliability/live privacy guarantee; temporal coalescing unimplemented. Existing mirror is same fixture form, not proof of matching real application effects.',
'agent_impact':'no','agent_note':'не влияет: только офлайн-макет/события и тесты; активный GUI, права и системные данные не изменяются.',
'ui_evidence':'No actual GUI evidence: boolean synthetic masks, stub/oracle text, optional decorative Pillow PNG. Demo integrity and 17 executed tests checked.'}
p=r/'lab/tasks/T-617-result.json';p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
for cmd in ([py,'-B','bin/subagent_executor.py','--record-result','T-617','--executor','executor-ui','--result','lab/tasks/T-617-result.json'],[py,'-B','bin/task_protocol.py','worklist','lab/tasks/board.json','--write']):
 rc=subprocess.call(cmd,cwd=r)
 if rc:raise SystemExit(rc)
