#!/usr/bin/env python3
"""T-647 READ-ONLY retained shell view (not live GUI). see/brief/delta text; act only an inert request.
Python stdlib only: no capture, UIA, input, OCR engines, network or model. No claim of general efficacy.
"""
from __future__ import annotations
import argparse,copy,hashlib,json,sys
from pathlib import Path
if __name__=='__main__':sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools import av_screen_terminal as terminal

BANNER='SHELL — retained observation view, not a live desktop\n'

class ViewError(ValueError):
    code='VIEW_INPUT'


def _row(e):
    if not isinstance(e,dict):raise ViewError('element mapping required')
    eid=e.get('eid')
    if not isinstance(eid,str) or not eid or any(c in eid for c in ']\r\n '):raise ViewError('unsafe EID')
    text=e.get('text')
    if not isinstance(text,str) or not text or any(c in text for c in '\r\n\x00'):raise ViewError('text needs one nonempty line')
    r=e.get('rect_px',e.get('rect'))
    if not isinstance(r,(list,tuple)) or len(r)!=4 or any(type(v)is not int for v in r) or r[0]<0 or r[1]<0 or r[2]<=0 or r[3]<=0:raise ViewError('rect needs xy>=0 wh>0 ints')
    conf=e.get('conf',1.0)
    if type(conf) not in (int,float) or not 0<=conf<=1:raise ViewError('confidence invalid')
    source=e.get('source','ocr')
    if not isinstance(source,str) or not source or any(not(v.isalnum() or v in '_-') for v in source):raise ViewError('source token required')
    row={'eid':eid,'text':text,'rect_px':list(r),'source':source,'conf':round(float(conf),6),'role':str(e.get('role') or 'text')}
    for flag in ('enabled','selected','focused'):
        if flag in e:
            if type(e[flag]) is not bool:raise ViewError('flag must be bool')
            row[flag]=e[flag]
    return row


def _snapshot(s):
    if not isinstance(s,dict) or not isinstance(s.get('elements'),(dict,list)):raise ViewError('state needs elements map/list')
    vals=s['elements'].values() if isinstance(s['elements'],dict) else s['elements']
    rows=[_row(e) for e in vals]
    if len({e['eid'] for e in rows})!=len(rows):raise ViewError('duplicate EID')
    rev=s.get('rev',s.get('seq',1))
    if type(rev)is not int or rev<0:raise ViewError('revision must nonnegative int')
    if 'seq' in s and not isinstance(s.get('schema'),str) and not isinstance(s.get('source'),str):raise ViewError('seq-only without provenance refused')
    return {'rev':rev,'elements':rows,'source':s.get('source','retained'),'complete':s.get('complete',s.get('opaque_count',0)==0)}


def _project(s):
    if s['source'] not in ('retained','ocr'):raise ViewError('unsupported source projection')
    focus=[e['eid'] for e in s['elements'] if e.get('focused') is True]
    if len(focus)>1:raise ViewError('more than one focused EID')
    return {'rev':s['rev'],'focus':focus[0] if focus else '-','opaque_count':0 if s['complete'] else 1,'complete':s['complete'],'simulated':True,'source':'ocr_simulated','elements':{e['eid']:{**copy.deepcopy(e),'source':'ocr_simulated'} for e in s['elements']}}


def _plain(state):
    s=_snapshot(state)
    try:return terminal.render_screen(_project(s))
    except terminal.TerminalInput as exc:raise ViewError(str(exc)) from exc


def see(state):
    """Annotated full projection: EID, geometry, role/observed flags, OCR text, stub-source/conf.
    Header is used only for text layout; its `simulated` tag is NOT an actual screenshot/OCR claim.
    """
    return BANNER+_plain(state)


def delta(before,after):
    """Keyed ~set/add/del for changed rows or header. Unchanged observations not repeated.
    No terminal ANSI escape actions, no blind AI-generated patch executed on host; text only.
    """
    a=_snapshot(before);b=_snapshot(after)
    pa=_project(a);pb=_project(b)
    # Shared terminal takes validated dict state with its actual elements key. Save rendered boundaries,
    # not raw OCR model objects (different source vocabulary).
    d=terminal.render_delta(pa,pb)
    assert terminal.replay_delta(BANNER+terminal.render_screen(pa),d)==BANNER+terminal.render_screen(pb)
    return d


def brief(state,max_bytes=499):
    text=_brief(state,max_bytes)
    assert len(text.encode('utf8'))<=max_bytes
    return text


def _brief(state,max_bytes):
    s=_snapshot(state)
    if s['rev']==0:raise ViewError('revision 0 has no observed layout')
    if type(max_bytes)is not int or max_bytes<90:raise ViewError('budget must be integer >=90')
    els=sorted(s['elements'],key=lambda e:(e['rect_px'][1],e['rect_px'][0],e['eid']));take=len(els)
    while take>=0:
        shown=els[:take];omit=len(els)-take;body=' ; '.join(str(e['eid'])+'='+e['text'] for e in shown)
        out=f"view r{s['rev']} {len(els)} bands"+((': '+body) if body else '')+(f' (+{omit} omitted)' if omit else '')+' | not an action receipt\n'
        if len(out.encode('utf8'))<=max_bytes:return out
        take-=1
    raise ViewError('cannot fit honest brief')


def act_request(rev,eid,verb):
    """Chosen intent only, emitted with observed revision/id; not executed and not authorized."""
    if type(rev)is not int or rev<0 or not isinstance(eid,str) or not eid or verb not in ('click','type'):raise ViewError('act needs revision,EID,click/type')
    return f'act {rev} {eid} {verb} | intent only; not an authorization or execution receipt\n'


def derive_order(trace):
    """Apply recorded stable-EID events to reconstruct view snapshots; does not guess identity.
    Empty observation windows rejected rather than hidden. Simulated-independent replayer for evidence.
    """
    els={};snaps=[];last=-1
    for idx,tr in enumerate(trace):
        if not isinstance(tr,dict) or not isinstance(tr.get('events'),list) or not tr['events'] or type(tr.get('frame'))is not int:raise ViewError('retained trace needs observed event frames')
        if tr['frame']<=last:raise ViewError('frame order must strictly increase')
        if idx==0 and tr.get('phase')!='initial':raise ViewError('first frame must be initial')
        last=tr['frame'];types={}
        for ev in tr['events']:
            if not isinstance(ev,dict) or not isinstance(ev.get('eid'),str) or not ev['eid']:raise ViewError('malformed event')
            eid=ev['eid'];typ=ev.get('type')
            if typ in types.get(eid,()):raise ViewError('repeated same-kind operation for one EID')
            types.setdefault(eid,set()).add(typ)
            if typ=='appeared':
                if eid in els:raise ViewError('appeared duplicate EID')
                els[eid]=_row({'eid':eid,'text':ev.get('text'),'rect_px':ev.get('rect_px',ev.get('rect')),'role':ev.get('role','text'),**{k:ev[k] for k in ('enabled','selected','focused') if k in ev}})
            elif typ=='changed':
                if eid not in els or not isinstance(ev.get('to'),str) or not ev['to']:raise ViewError('changed unknown EID/missing text')
                els[eid]=dict(els[eid],text=_row({'eid':eid,'text':ev['to'],'rect_px':els[eid]['rect_px']})['text'])
            elif typ=='moved':
                if eid not in els:raise ViewError('moved unknown EID')
                els[eid]=dict(els[eid],rect_px=_row({'eid':eid,'text':els[eid]['text'],'rect_px':ev.get('to')})['rect_px'])
            elif typ=='gone':
                if eid not in els:raise ViewError('gone unknown EID')
                del els[eid]
            else:raise ViewError('unsupported event operation')
        snaps.append({'rev':idx+1,'elements':copy.deepcopy(list(els.values())),'source':'ocr','frame':tr['frame'],'complete':True,'trace_phase':tr.get('phase','')})
    if not snaps:raise ViewError('no retained trace')
    return snaps


def evidence_history(path,trace=None):
    """T-635 own-window event projection, optional validation against the original full final_state."""
    raw=path.read_bytes();ticks=[json.loads(x) for x in raw.decode('utf8').splitlines() if x.strip()];snaps=derive_order(ticks)
    if trace is not None:
        obj=json.loads(trace.read_text(encoding='utf8'));recorded=obj.get('trace')==ticks;final=obj.get('final_state')
        if recorded and isinstance(final,dict) and isinstance(final.get('elements'),(dict,list)):
            raw_els=final['elements'];source_dict=raw_els if isinstance(raw_els,dict) else {e['eid']:e for e in raw_els}
            normalized={k:_row({'eid':k,'text':v['text'],'rect_px':v.get('rect_px'),'role':v.get('role','text'),'source':v.get('source','ocr'),'conf':v.get('conf',1.0),**{f:v[f] for f in ('enabled','selected') if f in v}}) for k,v in source_dict.items()}
            current={e['eid']:e for e in snaps[-1]['elements']}
            if current!=normalized:raise ViewError('recorded journal and final_state disagree')
    for s in snaps:s['evidence']={'journal_sha256':hashlib.sha256(raw).hexdigest(),'reported_final_checked':bool(recorded) if trace else False,'scope':'T-635 OCR text bands and recorded state events'}
    return snaps


def command(line,history):
    """Value protocol, not an ANSI shell: 'see r', 'delta r1 r2', 'brief [r]', 'act r eid click|type'.
    Histories map integer rev to retained state. No command feeds arbitrary text into an OS shell.
    """
    if not isinstance(line,str) or not line.strip() or '\n' in line or '\r' in line:raise ViewError('one command per line required')
    parts=line.strip().split();argc={'see':(1,),'delta':(2,),'brief':(0,1),'act':(3,)}
    if parts[0] not in argc or len(parts)-1 not in argc[parts[0]]:raise ViewError('usage: see r | delta r1 r2 | brief [r] | act r eid click|type')
    if parts[0]=='act':
        if not parts[1].isdigit():raise ViewError('revision must nonnegative int')
        return act_request(int(parts[1]),parts[2],parts[3])
    if parts[0]=='brief' and len(parts)==1:
        if not history:raise ViewError('no retained observations')
        return brief(history[max(history)])
    if not all(c.isdigit() for c in parts[1:ic+2] if False) if False else False:pass
    vals=parts[1:3] if parts[0]=='delta' else parts[1:2]
    if not all(c.isdigit() for c in vals):raise ViewError('revision must nonnegative int')
    nums=list(map(int,vals))
    if any(n not in history for n in nums):raise ViewError('revision not in retained observations')
    if parts[0]=='see':return see(history[nums[0]])
    return delta(history[nums[0]],history[nums[1]]) if parts[0]=='delta' else brief(history[nums[0]])


def load_history(state_file=None,events_file=None,report=None):
    h={}
    if state_file:
        q=json.loads(Path(state_file).read_text(encoding='utf8'));vals=q.values() if isinstance(q,dict) and q and all(k.isdigit() for k in q) else [q]
        for v in vals:
            st=_snapshot(v)
            if not isinstance(v.get('source'),str) or not v['source']:raise ViewError('native snapshot requires recorded source')
            if st['rev'] in h:raise ViewError('duplicate observed revision')
            h[st['rev']]=st
    if events_file:
        for v in evidence_history(Path(events_file),Path(report) if report else None):
            if v['rev'] in h:raise ViewError('revision present in both sources; pick one')
            h[v['rev']]=v
    return h


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--events',type=Path);ap.add_argument('--report',type=Path);ap.add_argument('--state',type=Path);ap.add_argument('--out-dir',type=Path);ap.add_argument('command',nargs='*');a=ap.parse_args(argv)
    try:
        if not a.events and not a.state:raise ViewError('--events or --state required')
        h=load_history(a.state,a.events,a.report)
        # Optional --state is for exported native T-635 snapshot collections. T-636 is attention
        # evidence, not a state journal; do not synthesize elements/IDs from its metrics.
        if not h:raise ViewError('no retained observations')
        out=command(' '.join(a.command) or 'brief',h)
        if a.out_dir:
            a.out_dir.mkdir(parents=True,exist_ok=True)
            (a.out_dir/'view-output.txt').write_text(out,encoding='utf8',newline='\n')
        print(out,end='');return 0
    except (ViewError,terminal.TerminalInput,KeyError,FileNotFoundError,ValueError,json.JSONDecodeError) as exc:print(type(exc).__name__+': '+str(exc)[:200],file=sys.stderr);return 2


if __name__=='__main__':raise SystemExit(main())
