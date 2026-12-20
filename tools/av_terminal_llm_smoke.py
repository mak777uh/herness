"""Offline model-load / one-answer smoke before T-626 benchmark. No media or physical I/O."""
from pathlib import Path
import argparse,json,sys,time
if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools import av_terminal_llm_eval as ev
ap=argparse.ArgumentParser();ap.add_argument('--model',type=Path,required=True);ap.add_argument('--threads',type=int,default=4);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
out={'stage':'starting','max_new_tokens':32,'model':str(a.model),'threads':a.threads}
a.out.write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
t0=time.monotonic()
try:
    loaded=ev.local_load({'model':str(a.model),'threads':a.threads});out.update(stage='loaded',load_seconds=loaded['load_seconds'],versions=loaded['versions']);print('loaded',out['load_seconds'],flush=True)
    fix=ev.fixtures();q=ev.questions(fix)[1];v=ev.rendered_views(fix['mirror']['revs'][0],fix['mirror']['ticks'],1)['terminal'];rows,dt=ev.generate(loaded,[ev.messages(v,q)],{'seed':626,'max_new_tokens':32});out.update(stage='done',rows=rows,seconds=dt,expected=q['answer'],score=ev.correct(rows[0]['raw'],q));print(out,flush=True)
except Exception as exc:
    out.update(stage='error',error_type=type(exc).__name__,detail=str(exc)[:400]);print(out,flush=True);raise
finally:
    out['elapsed_seconds']=round(time.monotonic()-t0,3);a.out.write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
