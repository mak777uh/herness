#!/usr/bin/env python3
"""T-613 offline synthetic shell mock: one neutral region/delta model and a tiny form mirror.
NOT real screen capture, OCR, input, UIA, or equivalent live GUI semantics; SIMULATED fixtures only.
"""
import argparse, copy, hashlib, json, sys
from pathlib import Path
from typing import Mapping

SCHEMA='agentview.screen-shell-mock.v1'
SOURCE='ocr_simulated'
FIELDS=('eid','text','rect_px','source','conf')

class InvalidInput(ValueError):
    code='INVALID_INPUT'

def _rect(r):
    if not isinstance(r,list) or len(r)!=4 or any(type(n) is not int for n in r) or min(r)<=0: raise InvalidInput('rect_px needs positive ints')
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
    if not complete:return {} # unknown current screen: caller must not pretend prior view persists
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
    """Online event reducer: only appeared/changed/gone events mutate the previous known map.
    No input is real; invalid/out-of-order records are rejected atomically per record. Missing coverage
    invalidates current view. Reports coalesced segment gaps. Delta reduce != re-running a real desktop.
    """
    state=copy.deepcopy(previous) if previous is not None else {}
    if not isinstance(state,dict) or any(not isinstance(k,str) or not isinstance(v,Mapping) or any(f not in v for f in FIELDS) for k,v in state.items()):raise InvalidInput('invalid prior map')
    prev_seq=prev_ts=last=None;gaps=[];n=0
    has_prior={}
    for tick in ticks:
        if tick.get('initial_snapshot'):state=copy.deepcopy(has_prior)
        if not isinstance(tick,Mapping) or tick.get('schema')!=SCHEMA or tick.get('simulated') is not True or tick.get('source')!=SOURCE:raise InvalidInput('not mock schema')
        if type(tick.get('seq')) is bool:raise InvalidInput('boolean seq')
        seq,ts,logical=tick.get('seq'),tick.get('ts'),tick.get('last_observed_seq',tick.get('seq'))
        if any(type(x) is not int for x in (seq,ts,logical)) or seq<1 or ts<0 or logical<1 or (prev_seq is not None and (ts<prev_ts or logical<=prev_seq)):raise InvalidInput('ordering or timestamps invalid')
        if tick.get('seq') is True or tick.get('ts') is True:raise InvalidInput('boolean seq/ts not accepted')
        if prev_seq is not None and logical!=prev_seq+1:gaps.append({'after_seq':prev_seq,'before_seq':logical,'coalesced_count':tick.get('coalesced_count',1)})
        if type(tick.get('complete')) is not bool or not isinstance(tick.get('events'),list):raise InvalidInput('coverage/events invalid')
        checked=set()
        for e in tick['events']:
            if not isinstance(e,Mapping) or e.get('type') not in ('appeared','changed','gone') or e.get('source')!=SOURCE:raise InvalidInput('not mock event')
            if set(e)-{'type','eid','text','rect_px','source','conf'}:raise InvalidInput('unexpected event property')
            if not isinstance(e.get('eid'),str) or not e['eid'] or not isinstance(e.get('text'),str) or not e['text'] or type(e.get('conf')) not in (int,float) or not 0<=e['conf']<=1:raise InvalidInput('invalid event fields')
            _rect(e.get('rect_px'))
            if e['eid'] in checked:raise InvalidInput('duplicate event eid in tick')
            checked.add(e['eid'])
        state=_apply(state,tick['events'],tick['complete']);prev_seq,prev_ts,last=logical,ts,logical;n+=1
    if not n:raise InvalidInput('empty stream')
    return {'schema':SCHEMA,'simulated':True,'last_seq':last,'coverage_last':ticks[-1]['status'],'complete_last':ticks[-1]['complete'],'screen':dict(sorted(state.items())),'gaps':gaps}

def render_agent_view_text(view):
    """Text-only compact view; accepts state or simulated JSONL ticks. Does not claim live UI."""
    if isinstance(view,Mapping) and 'cells' in view:return render_mirror_text(view)
    st=view if isinstance(view,Mapping) and 'coverage_last' in view else apply_event_stream(view)
    if st.get('schema')!=SCHEMA or st.get('simulated') is not True:raise InvalidInput('not simulated view')
    lines=['SIMULATED SCREEN — synthetic stub OCR, NOT live desktop or UIA evidence',f"last seq={st['last_seq']} coverage={st['coverage_last']} complete_last={st['complete_last']}"]
    for e in sorted(st['screen'].values(),key=lambda x:(x['rect_px'][1],x['rect_px'][0],x['eid'])):
        lines.append(f"{e['eid']} | {e['text']} | rect_px {e['rect_px']} | {e['source']} conf {e['conf']:.3f}")
    if not st['screen']:lines.append('(no currently known text)')
    if not st['complete_last']:lines.append('INCOMPLETE: missing tiles are not proven absent.')
    return '\n'.join(lines)+'\n'

def initial_mirror_state():
    """Synthetic form fixture; role is a semantic mock attribute, not a toolkit."""
    return {'cells':{
        'agree':{'eid':'agree','text':'Agree: unchecked','rect_px':[16,16,208,32],'source':SOURCE,'conf':1.0,'role':'checkbox','checked':False},
        'name':{'eid':'name','text':'Name: (empty)','rect_px':[16,56,256,32],'source':SOURCE,'conf':1.0,'role':'input','value':''},
        'confirmation':{'eid':'confirmation','text':'Ready for a name and consent','rect_px':[16,96,320,32],'source':SOURCE,'conf':1.0,'role':'text'}},'events_seq':1,'ts':0,'actions':0}

def render_mirror_text(state):
    """Agent text view uses the SAME state identifiers as actions; simulated only."""
    return 'SIMULATED MIRROR — not live UI\n'+'\n'.join(f"[{eid}] {e['role']}: {e['text']}" for eid,e in sorted(state['cells'].items()))+'\n'

def _mirror_base(state):
    if not isinstance(state,Mapping) or not isinstance(state.get('cells'),Mapping) or type(state.get('ts')) is not int or type(state.get('events_seq')) is not int:raise InvalidInput('bad mirror or event counters')
    cells={}
    for eid,e in state['cells'].items():
        if not isinstance(e,Mapping) or e.get('eid')!=eid or any(f not in e for f in FIELDS+('role',)) or e['source']!=SOURCE:raise InvalidInput('malformed mirror element')
        if not isinstance(e['text'],str) or type(e['conf']) not in (int,float) or not 0<=e['conf']<=1:_rect([1,1,1,1])
        _rect(e['rect_px']);cells[eid]=copy.deepcopy(e)
    return cells

def apply_action(state,action):
    """Fixture-only click agree or type into name; no OS input. Uses same state/eid used for text.
    Both control flags and confirmation.update share one semantic rule, rendered as delta or text.
    A matching fixture model can prove only its own postconditions, not exact semantics of real GUIs.
    """
    if not isinstance(action,Mapping) or action.get('type') not in ('click','type') or not isinstance(action.get('eid'),str):raise InvalidInput('unknown action form')
    if any(k not in ('type','eid','text') for k in action):raise InvalidInput('unknown action property')
    kind,target=action['type'],action['eid'];old=_mirror_base(state)
    if target not in old:raise InvalidInput('unknown eid');cell=old[target]
    if kind=='type' and ('text' not in action or not isinstance(action['text'],str) or len(action['text'])>200 or any(not ch.isprintable() for ch in action['text'])):raise InvalidInput('bad typed text')
    if kind=='click' and target!='agree':raise InvalidInput('mock only clicks agree checkbox')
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
    for a in ({'type':'click','eid':'agree'},{'type':'type','eid':'name','text':'Ada'}):
        s,t=apply_action(s,a);ticks.append(t)
    return ticks,s

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out-dir',type=Path,default=Path('lab/tasks/T-613-evidence'));ap.add_argument('--render',action='store_true',help='decorative RGB PNG only via Pillow; not actual capture or OCR input');args=ap.parse_args(argv)
    out=args.out_dir;out.mkdir(parents=True,exist_ok=True);ticks,state=demo();view=apply_event_stream(ticks)
    (out/'sample.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in ticks),encoding='utf8',newline='\n')
    (out/'screen.md').write_text('# T-613 simulated screen (not live GUI)\n\n'+render_agent_view_text(view),encoding='utf8',newline='\n')
    if args.render:
        from PIL import Image,ImageDraw
        im=Image.new('RGB',(512,150),(19,43,61));draw=ImageDraw.Draw(im)
        for e in state['cells'].values():
            x,y,w,h=e['rect_px'];draw.rectangle((x,y,x+w-1,y+h-1),fill=(220,234,242),outline=(10,40,70),width=2);draw.rectangle((x+9,y+10,x+min(w-10,9+len(e['text'])*6),y+16),fill=(10,40,70))
        im.save(out/'state.png');(out/'png-note.txt').write_text('Decorative RGB fixture only; not a real screenshot or OCR input.\n',encoding='utf8')
    sys.stdout.reconfigure(encoding='utf8');print(render_agent_view_text(view),end='');return 0

if __name__=='__main__':
    try:raise SystemExit(main())
    except InvalidInput as exc:print('INVALID_INPUT: '+str(exc),file=sys.stderr);raise SystemExit(2)
