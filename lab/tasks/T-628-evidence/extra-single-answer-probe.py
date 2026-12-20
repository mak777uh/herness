"""T-628 follow-up after observing no completed batched record in four minutes.
Not a substitute for a declared 84-call matrix: three actual sequential answers, same model,
same frozen prompts (one per view for Q01), temperature 0, max-new-tokens32. Save raw output even if cut.
"""
from pathlib import Path
import json,time,sys
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-626-evidence';out=r/'lab/tasks/T-628-evidence';sys.path.insert(0,str(r));from tools import av_terminal_llm_eval as t
fix=t.fixtures();q=t.questions(fix)[0];v=t.rendered_views(fix['mirror']['revs'][0],fix['mirror']['ticks'],1)
print('load',flush=True);loaded=t.local_load({'model':str(e/'model-snapshot'),'threads':4});res=[]
for name in ('compact_json','terminal','verbose_jsonl'):
    x,dt=t.generate(loaded,[t.messages(v[name],q)],{'seed':626,'max_new_tokens':32});res.append({'id':'Q01','view':name,'expected':q['answer'],'score':t.correct(x[0]['raw'],q),'output_tokens':x[0]['output_tokens'],'input_tokens':x[0]['input_tokens'],'raw':x[0]['raw'],'seconds':dt});print(res[-1],flush=True);(out/'single-answer-probes.json').write_text(json.dumps({'live_benchmark_workloads_other_agents':'we did not pause other agents; CPU only','max_new_tokens':32,'temperature':0,'results':res},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
