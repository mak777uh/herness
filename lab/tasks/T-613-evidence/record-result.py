from pathlib import Path
import hashlib,json,subprocess
r=Path(r'C:\111\herness');py=r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
def ev(p,k,rc=None):
 d={'kind':k,'ref':p,'sha256':hashlib.sha256((r/p).read_bytes()).hexdigest()}
 if rc is not None:d['rc']=rc
 return d
o={'verdict':'PARTIAL','commit':'113b4b25','reason':'T-613 bounded offline mock mirror: shared synthetic state has click agree / type name actions → stable EID deltas and render_agent_view_text; first full snapshot then delta-only and unchanged event payload elided. Actual bounded unittest 12 passing + 2 explicit skips (generic frame-diff/OCR fallback and coalescing incomplete), NOT 14 accepted. Demo outputs JSONL/text/optional decorative Pillow PNG rc0, all links valid. Docs state SIMULATED only, app-agnostic core, not real GUI equivalence or capture/input.',
 'evidence':[ev('tools/av_screen_shell_mock.py','file'),ev('tests/test_av_screen_shell_mock.py','file'),ev('lab/tasks/T-613-evidence/test-bounded.log','test',0),ev('lab/tasks/T-613-evidence/demo.log','command',0),ev('lab/tasks/T-613-evidence/integrity.log','command',0),ev('lab/tasks/T-613-evidence/sample.jsonl','file'),ev('lab/tasks/T-613-evidence/screen.md','file'),ev('docs/nexus/AV-SCREEN-SHELL-MOCK-R0.md','report')],
 'limitations':'Only the bounded mirror example (click checkbox/type input/confirmation text + event reducer) works and is verified. General run_shell_mock change-mask/OCR fallback/coalescing and generic no-coverage tests are deliberately not implemented/skipped, certification of each skipped as pending; 12 not 14 executed green. SIMULATED model semantics not live GUI equivalence, safety, capture or input. No actual screen/UIA/OCR/Tesseract calls or network.',
 'ui_evidence':'No real UI or screen evidence in this slice: synthetic JSONL/text/optional decorative RGB PNG; no pixel source capture; no live UI. Input intentionally unmade; verified_in_model is purely mock state.',
 'agent_impact':'no','agent_note':'не влияет: изолированный модуль, макеты и тесты; реальный runtime/GUI/права не изменялись.'}
p=r/'lab/tasks/T-613-result.json';p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
for c in ([py,'-B','bin/subagent_executor.py','--record-result','T-613','--executor','executor-ui','--result','lab/tasks/T-613-result.json'],[py,'-B','bin/task_protocol.py','worklist','lab/tasks/board.json','--write']):
 print('rc',subprocess.call(c,cwd=r))
