"""T-628 memory-time diagnostic while long-run in flight: 1 actual truncated short output, not replacement suite.
Check whether hidden model answers are hit by generation max budget. Keep raw evidence, no score cutout.
"""
from pathlib import Path
import sys,time
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-626-evidence';sys.path.insert(0,str(r));from tools import av_terminal_llm_eval as t
fix=t.fixtures();q=t.questions(fix)[0];v=t.rendered_views(fix['mirror']['revs'][0],fix['mirror']['ticks'],1)['terminal'];load=t.local_load({'model':str(e/'model-snapshot'),'threads':4});rows,dt=t.generate(load,[t.messages(v,q)],{'seed':628,'max_new_tokens':64});print('Q01 terminal diagnostic max64',rows,dt,flush=True);(Path(r'C:\111\herness\lab\tasks\T-628-evidence')/'long-output-diagnostic.json').write_text(__import__('json').dumps({'input_tokens':rows[0]['input_tokens'],'raw':rows[0]['raw'],'output_tokens':rows[0]['output_tokens'],'seconds':dt,'meaning':'Diagnostic only, not included in formal matrix; model may hit 32-token cap; do not hide cap.'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
