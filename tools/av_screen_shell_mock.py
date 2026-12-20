#!/usr/bin/env python3
"""T-617 synthetic-only screen-shell mock: explicit change masks, ROI coalescing, oracle fallback,
shared state and mirrored synthetic actions. No desktop capture, actual OCR, input or UIA.
"""
from __future__ import annotations
import argparse, copy, hashlib, json, sys
from pathlib import Path
from typing import Mapping

if __name__ in ('__main__', 'av_screen_shell_mock'):
    if str(Path(__file__).resolve().parents[1]) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.av_shell_mock_pipeline import changed_tiles, merge_rois, InvalidInput, OCR as SOURCE, ORACLE, SCHEMA
FIELDS=('eid','text','rect_px','source','conf')


def _rect(r):
    if not isinstance(r,(list,tuple)) or len(r)!=4 or any(type(q)is not int for q in r) or r[0]<0 or r[1]<0 or r[2]<=0 or r[3]<=0:raise InvalidInput('rect_px requires nonnegative origin, positive sizes')
    return r


def _min(e):return {k:copy.deepcopy(e[k]) for k in FIELDS}


def _hash(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def _delta(old,new,ts,seq,ratio):
    events=[]
    for key in sorted(old.keys()|new.keys()):
        if key not in old:events.append({'type':'appeared',**_min(new[key])})
        elif key not in new:events.append({'type':'gone',**_min(old[key])})
        elif _min(old[key])!=_min(new[key]):events.append({'type':'changed',**_min(new[key])})
    return {'schema':SCHEMA,'ts':ts,'seq':seq,'complete':True,'status':'changed' if events else 'unchanged','events':events,'frame_sha':_hash([_min(e) for _,e in sorted(new.items())]),'changed_ratio':round(ratio,8),'source':SOURCE,'simulated':True}


def _apply(state,events,complete):
    if not complete:return {}
    out=copy.deepcopy(state)
    for e in events:
        eid,kind=e['eid'],e['type']
        if kind=='gone':
            if eid not in out:raise InvalidInput('gone_unknown_eid')
            del out[eid]
        else:
            if kind=='changed' and eid not in out:raise InvalidInput('changed_unknown_eid')
            if kind=='appeared' and eid in out:raise InvalidInput('appeared_existing_eid')
            out[eid]=_min(e)
    return out


def apply_event_stream(ticks,*,previous=None):
    """Pure incremental reducer for JSONL-shaped simulated events. A full initial snapshot resets
    baseline; a previous map is used by incremental ticks only. No real operating system actions."""
    state=copy.deepcopy(previous) if previous is not None else {}
    if not isinstance(state,dict) or any(not isinstance(k,str) or not isinstance(v,Mapping) or any(f not in v for f in FIELDS) for k,v in state.items()):raise InvalidInput('invalid prior view')
    prev_seq=prev_ts=last=None;gaps=[];n=0
    for tick in ticks:
        if not isinstance(tick,Mapping) or tick.get('schema')!=SCHEMA or tick.get('simulated') is not True or tick.get('source')!=SOURCE:raise InvalidInput('not mock schema')
        seq,ts,logical=tick.get('seq'),tick.get('ts'),tick.get('last_observed_seq',tick.get('seq'))
        if any(type(x)is not int for x in (seq,ts,logical)) or seq<1 or ts<0 or logical<1 or (prev_seq is not None and (ts<prev_ts or logical<=prev_seq)):raise InvalidInput('invalid timing/order')
        if prev_seq is not None and logical!=prev_seq+1:gaps.append({'after_seq':prev_seq,'before_seq':logical,'coalesced_count':tick.get('coalesced_count',1)})
        if type(tick.get('complete')) is not bool or not isinstance(tick.get('events'),list):raise InvalidInput('invalid coverage/event list')
        checked=set()
        for e in tick['events']:
            if not isinstance(e,Mapping) or e.get('type') not in ('appeared','changed','gone') or e.get('source') not in (SOURCE,ORACLE):raise InvalidInput('invalid event type/source')
            if not isinstance(e.get('eid'),str) or not e['eid'] or not isinstance(e.get('text'),str) or not e['text'] or type(e.get('conf')) not in (int,float) or not 0<=e['conf']<=1:raise InvalidInput('invalid event fields')
            _rect(e.get('rect_px'))
            if e['eid'] in checked:raise InvalidInput('duplicate eid in tick')
            checked.add(e['eid'])
        if tick['initial_snapshot'] if 'initial_snapshot' in tick else False:state={}
        state=_apply(state,tick['events'],tick['complete']);prev_seq,prev_ts,last=logical,ts,logical;n+=1
    if not n:raise InvalidInput('empty stream')
    return {'schema':SCHEMA,'simulated':True,'last_seq':last,'coverage_last':ticks[-1]['status'],'complete_last':ticks[-1]['complete'],'screen':dict(sorted(state.items())),'gaps':gaps}


def render_agent_view_text(view):
    """Same-state text for an agent; only mock events/state accepted, not a real screen."""
    if isinstance(view,Mapping) and 'cells' in view:return render_mirror_text(view)
    st=view if isinstance(view,Mapping) and 'coverage_last' in view else apply_event_stream(view)
    if st.get('schema')!=SCHEMA or st.get('simulated') is not True:raise InvalidInput('not simulated view')
    lines=['SIMULATED SCREEN — synthetic stub/oracle text, NOT live OCR, desktop or UIA evidence',f"last seq={st['last_seq']} coverage={st['coverage_last']} complete_last={st['complete_last']}"]
    for e in sorted(st['screen'].values(),key=lambda q:(q['rect_px'][1],q['rect_px'][0],q['eid'])):
        lines.append(f"{e['eid']} | {e['text']} | rect_px {e['rect_px']} | {e['source']} conf {e['conf']:.3f}")
    if not st['screen']:lines.append('(no currently known simulated text)')
    if not st['complete_last']:lines.append('INCOMPLETE: absent/stale text is unobserved, not proven gone.')
    return '\n'.join(lines)+'\n'


def run_shell_mock(frames, *, capture=None, synthetic_ocr=None, change_masks=None, oracle_text=None, tile_px=32, max_roi=16, oracle_fallback=True, **unused):
    """Pipeline entry used by CLI/tests; synthetic explicit boolean change_masks + oracle layout.
    capture may only synthesize those explicit masks if change_masks wasn't given; no OS API or
    generic image pixel diff is implemented. oracle_text is required fixture truth for fake OCR.
    synthetic_ocr is dict keyed by frame/ROI as for pipeline; None means no OCR readings.
    Fallback means oracle_simulated_fallback, not actual OCR. No real capture, clicks or keystrokes.
    """
    from tools.av_shell_mock_pipeline import pipeline
    if unused:raise InvalidInput('unsupported real capture/OCR options')
    if change_masks is None and callable(capture):change_masks=[capture(i) for i in range(len(frames))]
    if oracle_text is None:raise InvalidInput('planted oracle_text is required; no real OCR inference')
    if synthetic_ocr is None:synthetic_ocr={}
    return pipeline(frames,change_masks=change_masks,ocr_stub=synthetic_ocr,oracle_text=oracle_text,tile_px=tile_px,oracle_fallback=oracle_fallback,max_roi=max_roi)


def initial_mirror_state():
    return {'cells':{
        'agree':{'eid':'agree','text':'Agree: unchecked','rect_px':[16,16,208,32],'source':SOURCE,'conf':1.0,'role':'checkbox','checked':False},
        'name':{'eid':'name','text':'Name: (empty)','rect_px':[16,56,256,32],'source':SOURCE,'conf':1.0,'role':'input','value':''},
        'confirmation':{'eid':'confirmation','text':'Ready for a name and consent','rect_px':[16,96,320,32],'source':SOURCE,'conf':1.0,'role':'text'}},'events_seq':1,'ts':0,'actions':0}


def render_mirror_text(state):
    return 'SIMULATED MIRROR — not real live UI\n'+'\n'.join(f"[{eid}] {e['role']}: {e['text']}" for eid,e in sorted(state['cells'].items()))+'\n'


def _mirror_base(state):
    if not isinstance(state,Mapping) or not isinstance(state.get('cells'),Mapping) or type(state.get('ts')) is not int or type(state.get('events_seq')) is not int:raise InvalidInput('bad mirror counters/state')
    cells={}
    for eid,e in state['cells'].items():
        if not isinstance(e,Mapping) or e.get('eid')!=eid or any(f not in e for f in FIELDS+('role',)) or e['source'] not in (SOURCE,ORACLE):raise InvalidInput('malformed mirror item')
        if not isinstance(e['text'],str) or type(e['conf']) not in (int,float) or not 0<=e['conf']<=1:raise InvalidInput('bad mirror label')
        _rect(e['rect_px']);cells[eid]=copy.deepcopy(e)
    return cells


def apply_action(state,action):
    """Fixture-only action: click agree or type printable text into name; pure input isn't mutated.
    Same shared state feeds delta and text view. `verified_in_model` not an OS or universal
    equivalence claim; this minimal mock's only implemented semantic effect is its form rule.
    """
    if not isinstance(action,Mapping) or action.get('type') not in ('click','type') or not isinstance(action.get('eid'),str):raise InvalidInput('unknown action')
    if any(k not in ('type','eid','text') for k in action):raise InvalidInput('unexpected action property')
    kind,target=action['type'],action['eid'];old=_mirror_base(state)
    if target not in old:raise InvalidInput('unknown eid')
    if kind=='type' and ('text' not in action or not isinstance(action['text'],str) or len(action['text'])>120 or any(not ch.isprintable() for ch in action['text'])):raise InvalidInput('bad typed text')
    if kind=='click' and target!='agree':raise InvalidInput('mock only clicks agree')
    if kind=='type' and target!='name':raise InvalidInput('mock only types into name')
    new=copy.deepcopy(old)
    if kind=='click':new['agree']['checked']=not new['agree']['checked'];new['agree']['text']='Agree: checked' if new['agree']['checked'] else 'Agree: unchecked'
    else:new['name']['value']=action['text'];new['name']['text']='Name: '+action['text']
    accepted=new['agree']['checked'] and bool(new['name']['value'])
    if accepted:new['confirmation']={'eid':'confirmation','text':'Ready: '+new['name']['value'],'rect_px':[16,96,320,32],'source':SOURCE,'conf':.96,'role':'text'}
    else:new['confirmation']={'eid':'confirmation','text':'Waiting for agreement and a name' if (new['agree']['checked'] or new['name']['value']) else 'Ready for a name and consent','rect_px':[16,96,320,32],'source':SOURCE,'conf':.96,'role':'text'}
    events=_delta(old,new,0,0,0)['events'];affected={e['eid'] for e in events};ratio=sum(new[q]['rect_px'][2]*new[q]['rect_px'][3] for q in affected)/76800.0
    ts=state['ts']+1;seq=state['events_seq']+1
    tick=_delta(old,new,ts,seq,ratio);tick.update(origin='mirror_action',last_observed_seq=seq,real_input_emitted=False,action=copy.deepcopy(action))
    nxt=copy.deepcopy(state);nxt.update(cells=new,ts=ts,events_seq=seq,actions=state['actions']+1);tick['receipt']={'action':kind,'target':target,'confirmed_by_mock':'confirmation','expected_text':new['confirmation']['text'],'verified_in_model':True,'state_sha256':_hash(nxt)}
    return nxt,tick


def demo():
    s=initial_mirror_state();first=_delta({},s['cells'],0,1,1.0);first.update(initial_snapshot=True,last_observed_seq=1);ticks=[first]
    for a in ({'type':'click','eid':'agree'},{'type':'type','eid':'name','text':'Ada'}):s,t=apply_action(s,a);ticks.append(t)
    return ticks,s


def pixel_mock_demo():
    """Full bool changed mask on frame 0, then a small region; no true pixels captured/recognized."""
    w,h=128,64
    first=[[False]*w for _ in range(h)]
    for y in range(0,32):
        for x in range(0,32):first[y][x]=True
    masks=[first,[[False]*w for _ in range(h)],[ [False]*w for _ in range(h) ]]
    for y in range(0,32):
        for x in range(32,64):masks[2][y][x]=True
    frames=[{'width':w,'height':h,'ts':t} for t in (0,20,40)]
    truth=[[{'rect_px':[0,0,64,32],'text':'Synthetic first line'},{'rect_px':[64,32,48,24],'text':'Synthetic old status'}],[{'rect_px':[0,0,64,32],'text':'Synthetic first line'},{'rect_px':[64,32,48,24],'text':'Synthetic old status'}],[{'rect_px':[0,0,64,32],'text':'Synthetic updated line'},{'rect_px':[64,32,48,24],'text':'Synthetic old status'}]]
    masks[2]=[[False]*w for _ in range(h)]
    for y in range(0,32):
        for x in range(32,64):masks[1][y][x]=True
    truth[1][0]['text']='Synthetic first line stub'
    truth[2]=[{'rect_px':[0,0,64,32],'text':'Synthetic first line revised'},{'rect_px':[64,32,48,24],'text':'Synthetic old status'}]
    rows=list(run_shell_mock(frames,change_masks=masks,oracle_text=truth,synthetic_ocr={0:{(0,0,64,32):{'text':'Synthetic first line','conf':.93}},1:{(0,0,64,32):{'text':'Synthetic first line stub','conf':.93}}},tile_px=32))
    return rows


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out-dir',type=Path,default=Path('lab/tasks/T-617-evidence'));ap.add_argument('--render',action='store_true',help='optional decorative RGB PNG of mock form via Pillow; not real screenshot/OCR input');a=ap.parse_args(argv)
    out=a.out_dir;out.mkdir(parents=True,exist_ok=True);ticks,state=demo();view=apply_event_stream(ticks);frame_ticks=pixel_mock_demo();tiles_view=apply_event_stream(frame_ticks)
    (out/'sample.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in ticks),encoding='utf8',newline='\n');(out/'screen.md').write_text('# T-617 simulated screen (no live GUI)\n\n'+render_agent_view_text(view),encoding='utf8',newline='\n')
    (out/'pipeline.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in frame_ticks),encoding='utf8',newline='\n');(out/'pipeline-screen.md').write_text('# T-617 synthetic boolean-mask flow (no capture/OCR engine)\n\n'+render_agent_view_text(tiles_view),encoding='utf8',newline='\n')
    if a.render:
        from PIL import Image,ImageDraw
        im=Image.new('RGB',(512,180),(19,43,61));draw=ImageDraw.Draw(im)
        for e in state['cells'].values():
            x,y,w,h=e['rect_px'];draw.rectangle((x,y,x+w-1,y+h-1),fill=(220,234,242),outline=(10,40,70),width=2);draw.rectangle((x+9,y+10,x+min(w-10,9+len(e['text'])*6),y+16),fill=(10,40,70))
        im.save(out/'state.png');(out/'png-note.txt').write_text('Decorative RGB fixture only; not a screenshot or real OCR input.\n',encoding='utf8')
    sys.stdout.reconfigure(encoding='utf8');print(render_agent_view_text(view),end='');return 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except InvalidInput as exc:print('INVALID_INPUT: '+str(exc),file=sys.stderr);raise SystemExit(2)
