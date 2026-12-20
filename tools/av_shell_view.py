#!/usr/bin/env python3
"""T-662/T-649/T-647 retained read-only shell viewer. Text see/brief/delta, act only an inert intent.
No capture, OS input, UIA/OCR engine or LLM. Common text envelope is separate from strict T-620 body.

Delta replay contract (T-662): replay_delta accepts EITHER a bare canonical render_screen body OR
the full see(...) output carrying exactly one BANNER line. The banner is view framing only; it is
stripped explicitly at this boundary and the strict T-620 parser still sees a bare body. Revision
semantics: expected_rev, when given, is the expected revision of the RESULT body (the revision the
delta declares), never of the input snapshot. Without expected_rev the declared delta-header
revision is checked instead; a delta with no header preserves the input revision. Revisions are
observed sequence numbers, so a delta declaring a revision below the input body's revision is
refused as a rewind. The strict terminal parser is unchanged and still rejects the banner itself.
"""
from __future__ import annotations
import argparse,copy,hashlib,json,re
from pathlib import Path
import sys
if __name__=='__main__':sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools import av_screen_terminal as terminal

BANNER='SHELL — retained observation view, not a live desktop\n'
HEADER_LINE=re.compile(r'^screen rev=(\d+) cursor=([^ \r\n]+) focus=([^ \r\n]+) opaque=(\d+) simulated=1$')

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
    # Provenance vocabulary is closed: unknown element sources are refused, not relabelled ocr_simulated.
    known={'ocr','retained','uia','ocr_simulated','oracle_simulated_fallback'}
    if any(e['source'] not in known for e in s['elements']):raise ViewError('unsupported element source provenance')
    return {'rev':s['rev'],'focus':focus[0] if focus else '-','opaque_count':0 if s['complete'] else 1,'complete':s['complete'],'simulated':True,'source':'ocr_simulated','elements':{e['eid']:{**copy.deepcopy(e),'source':'ocr_simulated'} for e in s['elements']}}


def _plain(state):
    s=_snapshot(state)
    try:return terminal.render_screen(_project(s))
    except terminal.TerminalInput as exc:raise ViewError(str(exc)) from exc


def see(state):
    """Annotated projection. simulated source tags are layout metadata, not claims of real capture."""
    return BANNER+_plain(state)


def _body(text,expected_rev=None):
    """Explicit view-envelope adapter. Optional exact viewer banner on first line; then exactly
    one body header, strict T-620 rows, no extra trailing lines. Do NOT silently strip arbitrary lines.
    Last newline is required. Revision in parsed header must match expected_rev when given.
    """
    if not isinstance(text,str) or not text.endswith('\n'):raise ViewError('text must end in newline')
    if text.startswith(BANNER):text=text[len(BANNER):]
    lines=text.splitlines();h=HEADER_LINE.fullmatch(lines[0]) if lines else None
    if not h:raise ViewError('expected optional viewer banner then screen header')
    if expected_rev is not None and int(h[1])!=expected_rev:raise ViewError('body header revision mismatch')
    return text


def _declared_rev(delta_text):
    """Revision claimed by a strict delta screen header, or None when the delta carries no header.
    Malformed headers are left for the strict terminal parser to reject; this is a read-only peek.
    """
    if not isinstance(delta_text,str):return None
    lines=delta_text.splitlines()
    if not lines or not lines[0].startswith('screen '):return None
    h=terminal.HEADER_RE.fullmatch(lines[0])
    return int(h['rev']) if h and h['simulated']=='1' else None


def replay_delta(old,delta_text,expected_rev=None):
    """Accept EITHER a bare canonical render_screen body OR the full see(...) output with the exact
    banner. Verify body header, then delegate strictly to T-620 replay_delta (no arbitrary banner
    peeling there). expected_rev constrains the RESULT body revision (the revision the delta
    declares); without it the delta's own declared header revision is checked, and a headerless
    delta preserves the input revision. Revisions are observed sequence numbers: a delta declaring
    a revision below the input body's revision is refused as a rewind. An absent delta preserves
    state and returns canonical plain render_screen (view banner is framing).
    """
    if not isinstance(delta_text,str):raise ViewError('delta text must be str')
    if expected_rev is not None and type(expected_rev) is not int:raise ViewError('expected revision must be int')
    body=_body(old);old_rev=int(HEADER_LINE.fullmatch(body.splitlines()[0])[1])
    declared=_declared_rev(delta_text)
    if declared is not None and old_rev>declared:raise ViewError('delta would rewind observed revision')
    try:out=terminal.replay_delta(body,delta_text)
    except terminal.TerminalInput as exc:raise ViewError(str(exc)) from exc
    _body(out)
    out_rev=int(HEADER_LINE.fullmatch(out.splitlines()[0])[1])
    want=expected_rev if expected_rev is not None else declared
    if want is not None and out_rev!=want:raise ViewError('body header revision mismatch')
    if declared is not None and out_rev!=declared:raise ViewError('body header revision mismatch')
    return out


def delta(before,after):
    """Keyed ~set/add/del only for content/header differences. Unchanged rows not reprinted.
    Replay with av_shell_view.replay_delta for full-see text, or strict terminal body with T-620.
    """
    a=_snapshot(before);b=_snapshot(after);pa=_project(a);pb=_project(b)
    d=terminal.render_delta(pa,pb)
    # View contract test: full and bare output old, full after replay. Strict shared sender remains.
    assert _body(replay_delta(see(a),d,b['rev']),b['rev'])==_plain(b),'view replay mismatch'
    assert terminal.replay_delta(_plain(a),d)==_plain(b),'terminal body replay mismatch'
    return d


def brief(state,max_bytes=499):
    """Bounded terse projection, never a receipt: IDs+OCR text only as room permits. Count omitted."""
    s=_snapshot(state)
    if s['rev']==0:raise ViewError('revision 0 has no observed layout')
    if type(max_bytes)is not int or max_bytes<90:raise ViewError('budget must be integer >=90')
    els=sorted(s['elements'],key=lambda e:(e['rect_px'][1],e['rect_px'][0],e['eid']))
    for take in range(len(els),-1,-1):
        shown=els[:take];omit=len(els)-take;body=' ; '.join(str(e['eid'])+'='+e['text'] for e in shown)
        out=f"view r{s['rev']} {len(els)} bands"+((': '+body) if body else '')+(f' (+{omit} omitted)' if omit else '')+' | not an action receipt\n'
        if len(out.encode('utf8'))<=max_bytes:return out
    raise ViewError('cannot fit honest brief')


def act_request(rev,eid,verb):
    """Intent only: no OS input/authorization/receipt. A separate policy must authorize and verify."""
    if type(rev)is not int or rev<0 or not isinstance(eid,str) or not eid or verb not in ('click','type'):raise ViewError('act needs revision,EID,click/type')
    return f'act {rev} {eid} {verb} | intent only; not an authorization or execution receipt\n'


def derive_order(trace):
    """Replay recorded stable-EID operations; output observed snapshots rev 1..N, not Tk frame IDs.
    Unknown or empty-event updates are rejected rather than guessed. Moved and changed can co-occur.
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
    """T-635 own-window event projection. Optional report validation against original final_state."""
    raw=path.read_bytes();ticks=[json.loads(x) for x in raw.decode('utf8').splitlines() if x.strip()];snaps=derive_order(ticks);recorded=False
    if trace is not None:
        try:obj=json.loads(trace.read_text(encoding='utf8'))
        except json.JSONDecodeError as exc:raise ViewError('report is not valid JSON') from exc
        # Report trace frames carry a volatile derived 'delta' text field that events.jsonl ticks
        # do not; compare the public envelope {phase,frame,events,rois} after dropping only that key.
        tr=obj.get('trace')
        public=[{k:val for k,val in f.items() if k!='delta'} if isinstance(f,dict) else f for f in tr] if isinstance(tr,list) else tr
        recorded=public==ticks
        final=obj.get('final_state')
        if recorded and isinstance(final,dict) and isinstance(final.get('elements'),(dict,list)):
            raw_els=final['elements'];source_dict=raw_els if isinstance(raw_els,dict) else {e['eid']:e for e in raw_els}
            norm={k:_row({'eid':k,'text':v['text'],'rect_px':v.get('rect_px'),'role':v.get('role','text'),'source':v.get('source','ocr'),'conf':v.get('conf',1.0),**{f:v[f] for f in ('enabled','selected') if f in v}}) for k,v in source_dict.items()}
            if {e['eid']:e for e in snaps[-1]['elements']}!=norm:raise ViewError('journal and final_state disagree')
        elif recorded:recorded=False
    for s in snaps:s['evidence']={'journal_sha256':hashlib.sha256(raw).hexdigest(),'reported_final_checked':recorded,'scope':'T-635 OCR text bands and recorded state events'}
    return snaps


def command(line,history):
    """Value protocol: 'see r' | 'delta r1 r2' | 'brief [r]' | 'act r eid click|type'.
    No ANSI commands, no arbitrary OS shell text; history maps retained integer revisions.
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
    vals=parts[1:3] if parts[0]=='delta' else parts[1:2]
    if not all(c.isdigit() for c in vals):raise ViewError('revision must nonnegative int')
    nums=list(map(int,vals))
    if any(n not in history for n in nums):raise ViewError('revision not in retained observations')
    if parts[0]=='see':return see(history[nums[0]])
    return delta(history[nums[0]],history[nums[1]]) if parts[0]=='delta' else brief(history[nums[0]])


def load_history(state_file=None,events_file=None,report=None):
    h={}
    if state_file:
        try:q=json.loads(Path(state_file).read_text(encoding='utf8'))
        except json.JSONDecodeError as exc:raise ViewError('state file is not valid JSON') from exc
        vals=q.values() if isinstance(q,dict) and q and all(k.isdigit() for k in q) else [q]
        for v in vals:
            st=_snapshot(v)
            if not isinstance(v.get('source'),str) or not v['source'] or v['source'] not in ('ocr','retained'):raise ViewError('native snapshot requires recorded source')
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
        if not h:raise ViewError('no retained observations')
        out=command(' '.join(a.command) or 'brief',h)
        if a.out_dir:
            a.out_dir.mkdir(parents=True,exist_ok=True);(a.out_dir/'view-output.txt').write_text(out,encoding='utf8',newline='\n')
        print(out,end='');return 0
    except (ViewError,terminal.TerminalInput,KeyError,FileNotFoundError,ValueError,json.JSONDecodeError) as exc:print(type(exc).__name__+': '+str(exc)[:200],file=sys.stderr);return 2


if __name__=='__main__':raise SystemExit(main())
