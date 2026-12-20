"""T-620: store bounded PASS evidence and refresh worklist (no live UI operations)."""
from pathlib import Path
import hashlib,json,subprocess
r=Path(r'C:\111\herness');py=r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
def ev(p,k,rc=None):
 o={'kind':k,'ref':p,'sha256':hashlib.sha256((r/p).read_bytes()).hexdigest()}
 if rc is not None:o['rc']=rc
 return o
e='lab/tasks/T-620-evidence/'
out={'verdict':'PASS','commit':'c653d5f1','reason':'T-620 PASS bounded synthetic experiment. render_screen header/EID role flags coords text source confidence and opaque; render_delta changes only affected keyed rows or header, typed add/set/del patch replayed to exact canonical text. 15 pure-stdlib tests OK rc0, demo rc0 on T-613 mirror and T-617 mask streams. Equal-field full JSON baseline: mirror terminal 869 bytes vs 1435 (39.44% smaller), pipeline 709 vs 1195 (40.67% smaller); estimates ceil(codepoints/4) 214 vs 360 and 176 vs 299. Deltas 481 and 208 bytes. No LLM/capture/OCR/input performed; compaction not proof of natural comprehension or speed.',
 'evidence':[ev('tools/av_screen_terminal.py','file'),ev('tests/test_av_screen_terminal.py','file'),ev(e+'tests.log','test',0),ev(e+'demo.log','command',0),ev(e+'normalized-measurements.json','file'),ev(e+'integrity.json','file'),ev(e+'mirror-screen.txt','file'),ev(e+'pipeline-screen.txt','file'),ev('docs/nexus/AV-SCREEN-TERMINAL-R0.md','report')],
 'limitations':'Offline virtual text delta over pre-existing synthetic reference fixtures; no actual terminal/tmux/ANSI, pixel capture or UI map. Keyed ~set/~del patch contains full replaced row, requires previous state and is not same-information delta JSON benchmark. Actual tokenizer counts are not measured; division by 4 is rough estimate. No LLM comprehension experiment, real GUI, OCR/UIA/network or input. Opaque count flags incomplete modeled coverage, not count real unseen objects. Raw first JSON baseline was replaced by normalized same-field comparison; details/old drafts are retained and disambiguated.',
 'agent_impact':'no','agent_note':'не влияет: офлайн-эксперимент читает сохранённые моки, реальный GUI/права не изменяются.',
 'ui_evidence':'No real GUI screenshots. Offline encoded text rows and keyed deltas of synthetic T-613/T-617 events; replay and byte comparisons verified, no LLM or OS verdict.'}
p=r/'lab/tasks/T-620-result.json';p.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
for cmd in ([py,'-B','bin/subagent_executor.py','--record-result','T-620','--executor','executor-ui','--result','lab/tasks/T-620-result.json'],[py,'-B','bin/task_protocol.py','worklist','lab/tasks/board.json','--write']):
 rc=subprocess.call(cmd,cwd=r)
 if rc:raise SystemExit(rc)
