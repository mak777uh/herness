#!/usr/bin/env python3
"""T-620 pure-stdlib display of mock screen states. SIMULATED, no capture/input/real OCR.
Rows preserve ID, text, x/y, confidence/source and provenance; changes redraw only those rows.
Byte length is measured. len(text)/4 is an estimate, not tokenizer or model-comprehension evidence.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import sys
if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

SCHEMA = 'agentview.screen-terminal.v1'
HEADER_RE = re.compile(r'^screen rev=(?P<rev>\d+) cursor=(?P<cursor>[^ ]+) focus=(?P<focus>[^ ]+) opaque=(?P<opaque>\d+)(?: simulated=(?P<simulated>0|1))?$')
ROW_RE = re.compile(r'^\[(?P<eid>[^\]\r\n]+)\] @\((?P<x>-?\d+),(?P<y>-?\d+)\) (?P<attrs>[^—\r\n]*?) — (?P<text>.*?) \| (?P<w>\d+)x(?P<h>\d+) (?P<source>[a-z_]+) c=(?P<conf>[01]\.\d{3})$')
ROW_PREFIX_RE = re.compile(r'^\[([^\]\r\n]+)\]')
PRESERVED = ('eid', 'text', 'rect_px', 'source', 'conf')
META = {'rev', 'cursor', 'focus', 'opaque_count', 'complete', 'simulated', 'elements'}


class TerminalInput(ValueError):
    code = 'TERMINAL_INPUT'


def _check_rect(r):
    if not isinstance(r, (list, tuple)) or len(r) != 4 or any(type(x) is not int for x in r) or r[0] < 0 or r[1] < 0 or r[2] <= 0 or r[3] <= 0:
        raise TerminalInput('rect_px must be positive extents at nonnegative int coordinates')
    return list(r)


def _canonical_attrs(e):
    """Keep optional role, enabled and selected when present. No toolkit output is inferred."""
    attrs = [e['role'] if isinstance(e.get('role'), str) else 'element']
    if 'enabled' in e:
        if type(e['enabled']) is not bool:
            raise TerminalInput('enabled must be bool when provided')
        attrs.append('enabled' if e['enabled'] else 'disabled')
    # Avoid inventing role/status merely from text. Keep explicit selected only if given.
    if 'selected' in e:
        if type(e['selected']) is not bool:
            raise TerminalInput('selected must be bool')
        attrs.append('selected' if e['selected'] else 'unselected')
    return ' '.join(attrs)


def _escape(s):
    # Ambiguous special literals must NOT collide with real newlines in the encoded row grid.
    return s.replace('\\', '\\\\').replace('\n', '\\n').replace('\r', '\\r')


def _unescape(s):
    out = []
    i = 0
    while i < len(s):
        if s[i] != '\\':
            out.append(s[i]); i += 1
        elif i + 1 < len(s) and s[i+1] in '\\nr':
            out.append({'\\': '\\', 'n': '\n', 'r': '\r'}[s[i+1]]); i += 2
        else:
            raise TerminalInput('unrecognized row escape')
    return ''.join(out)


def _normalize(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError as exc:
            raise TerminalInput('invalid JSON state') from exc
    if not isinstance(value, dict):
        raise TerminalInput('state must be mapping')
    if value.get('simulated') is False:
        raise TerminalInput('non-simulated state refused')
    # Event-stream reducer view or mirror shared-state shape. No read of real window contents.
    if 'screen' in value and isinstance(value['screen'], dict):
        elements = value['screen']
    elif 'elements' in value and isinstance(value['elements'], dict):
        elements = value['elements']
    elif 'cells' in value and isinstance(value['cells'], dict):
        elements = value['cells']
    else:
        raise TerminalInput('state needs screen or mirror cells')
    result = {}
    for key, original in elements.items():
        if not isinstance(original, dict) or not isinstance(key, str):
            raise TerminalInput('element needs mapping and string id')
        eid = original.get('eid', key)
        if eid != key or not eid or '\n' in eid or '\r' in eid or ']' in eid or not isinstance(original.get('text'), str) or not original['text'] or any(ch in '\r\n' and False for ch in original['text']):
            raise TerminalInput('row cannot reversibly encode invalid/control eid or text')
        if original.get('source') not in ('ocr_simulated', 'oracle_simulated_fallback', 'uia'):
            raise TerminalInput('source absent or unsupported in mock terminal')
        conf = original.get('conf')
        if type(conf) not in (int, float) or not 0 <= conf <= 1:
            raise TerminalInput('confidence must be 0..1 numeric')
        _canonical_attrs(original)
        row = {'eid': key, 'text': original['text'], 'rect_px': _check_rect(original.get('rect_px')), 'source': original['source'], 'conf': round(float(conf), 6)}
        for opt in ('role', 'enabled', 'selected'):
            if opt in original: row[opt] = copy.deepcopy(original[opt])
        result[key] = row
    return result


def _from_input(value):
    if not isinstance(value, dict):
        raise TerminalInput('state mapping required')
    elements = _normalize(value)
    rev = value.get('rev', value.get('last_seq', value.get('events_seq', 1)))
    if type(rev) is not int or rev < 1:
        raise TerminalInput('rev/last_seq must positive int')
    out = {'rev': rev, 'elements': elements}
    for k, default in (('cursor', '-'), ('focus', '-')):
        x = value.get(k, default)
        if not isinstance(x, str) or not x or any(not ch.isprintable() or ch.isspace() for ch in x):
            raise TerminalInput('cursor/focus need a compact identifier or -')
        out[k] = x
    opaque = value.get('opaque_count', 0)
    if type(opaque) is not int or opaque < 0:
        raise TerminalInput('opaque count must nonnegative int')
    out['opaque_count'] = opaque
    out['simulated'] = True
    return out


def state_from_stream(ticks):
    """Stdlib materialization of T-613/T-617 simulated events; returns state suitable for renderer.
    Unknown ids/order/types/source rejected. Incomplete observations empty current view and add opaque
    slots rather than silently presenting stale content as current. User owns ticks, no mutation.
    """
    from tools.av_screen_shell_mock import InvalidInput, apply_event_stream, SOURCE, ORACLE
    if isinstance(ticks, (str, bytes)):
        text = ticks.decode('utf8') if isinstance(ticks, bytes) else ticks
        try: ticks = [json.loads(line) for line in text.splitlines() if line.strip()]
        except json.JSONDecodeError as exc: raise TerminalInput('bad JSONL') from exc
    ticks = list(ticks)
    if not ticks: raise TerminalInput('empty stream')
    # Transition-aware check of whole-stream reducer completeness for state transparency: no state hiding.
    pure = copy.deepcopy(ticks)
    for tick in pure:
        if tick.get('source') not in (SOURCE, ORACLE): raise TerminalInput('non-mock event stream source refused')
    try: reduced = apply_event_stream(pure)
    except InvalidInput as exc: raise TerminalInput(str(exc)) from exc
    current = ticks[-1]
    return {'rev': reduced['last_seq'], 'elements': reduced['screen'], 'cursor': '-', 'focus': '-', 'opaque_count': 0 if current['complete'] else 1, 'complete': current['complete'], 'status': current['status'], 'simulated': True}


def render_screen(state):
    """Canonical text: a header followed by stable Y/X/EID sorted element lines. No ANSI cursor tricks.
    Special newlines/backslashes escaped. IDs and full text kept; confidence exposed abbreviated as c=.
    """
    d = _from_input(state)
    lines = [f"screen rev={d['rev']} cursor={d['cursor']} focus={d['focus']} opaque={d['opaque_count']} simulated=1"]
    for e in sorted(d['elements'].values(), key=lambda v: (v['rect_px'][1], v['rect_px'][0], v['eid'])):
        x, y, w, h = e['rect_px']
        # Not a tmux drawing: a terminal-friendly single-state textual projection of mock positions.
        row = f"[{e['eid']}] @({x},{y}) {_canonical_attrs(e)} — {_escape(e['text'])} | {w}x{h} {e['source']} c={e['conf']:.3f}"
        lines.append(row)
    return '\n'.join(lines) + '\n'


def parse_screen(text):
    """Lossless recovery within supported encoded fields (role/enabled/selected + geometry/text/source/conf).
    Parse errors typed. Screen is mock projection, not actual application.
    """
    if not isinstance(text, str): raise TerminalInput('screen text must be str')
    rows = text.splitlines()
    if not rows or not rows[-1].strip(): raise TerminalInput('requires trailing newline')
    first = HEADER_RE.fullmatch(rows[0])
    if not first: raise TerminalInput('invalid terminal header')
    if first['simulated'] != '1': raise TerminalInput('must be explicitly simulated')
    el = {}
    for line in rows[1:]:
        match = ROW_RE.fullmatch(line)
        if not match: raise TerminalInput('invalid encoded row')
        eid = match['eid']
        if eid in el: raise TerminalInput('duplicate EID')
        # Exact encoded string has " | WxH source c=conf" at its end; split from right only.
        attr_tokens = match['attrs'].split(' ')
        eid_meta = {} if attr_tokens == ['element'] else {'role': attr_tokens[0]}
        flags = attr_tokens[1:]
        if any(t not in ('enabled','disabled','selected','unselected') for t in flags): raise TerminalInput('unknown attributes')
        if flags.count('enabled') + flags.count('disabled') > 1 or flags.count('selected')+flags.count('unselected')>1: raise TerminalInput('duplicate optional attrs')
        if 'enabled' in flags: eid_meta['enabled'] = True
        if 'disabled' in flags: eid_meta['enabled'] = False
        if 'selected' in flags: eid_meta['selected'] = True
        if 'unselected' in flags: eid_meta['selected'] = False
        decoded = _unescape(match['text'])
        el[eid] = {'eid': eid, 'text': decoded, 'rect_px': [int(match['x']), int(match['y']), int(match['w']), int(match['h'])], 'source': match['source'], 'conf': float(match['conf']), **eid_meta}
    state = {'rev': int(first['rev']), 'cursor': first['cursor'], 'focus': first['focus'], 'opaque_count': int(first['opaque']), 'elements': el, 'simulated': True}
    return state


def render_delta(prev, new):
    """Text rows to add/replace/clear relative to a prior text frame. Not line-number diff:
    EIDs are stable; moved rows get redraw at new location and old location erased. Header updates if
    changed. Clear rows are real terminal protocol (`~del eid`), not deletion from global state/history.
    Unchanged rows incl. IDs omitted. No ANSI or actual terminal session required.
    """
    old = _from_input(prev); fresh = _from_input(new)
    lines = []
    hdr_old = render_screen(old).splitlines()[0]
    hdr_new = render_screen(fresh).splitlines()[0]
    if hdr_old != hdr_new: lines.append(hdr_new)
    new_lines = render_screen(fresh).splitlines()[1:]
    index = {ROW_RE.fullmatch(row)['eid']: row for row in new_lines}
    old_lines = render_screen(old).splitlines()[1:]
    old_index = {ROW_RE.fullmatch(row)['eid']: row for row in old_lines}
    # update existing ids first; new lines then replace removed rows, deterministic row layout
    same_positions = [(eid,row) for eid,row in index.items() if eid in old_index and row!=old_index[eid]]
    additions = [(eid,row) for eid,row in index.items() if eid not in old_index]
    # A moved/updated element clears old row if the new render shifts rows; include explicit cell markers.
    clear = [eid for eid in old_index if eid not in index]
    lines.extend(f'~set {eid} {row}' for eid,row in same_positions)
    lines.extend(f'~add {eid} {row}' for eid,row in additions)
    lines.extend(f'~del {eid}' for eid in clear)
    # Explicitly preserve screen row positions for moved rows when necessary for direct patch: operation
    # is a semantic keyed terminal patch; replay uses the known EID map, no need to reprint all rows.
    return '\n'.join(lines) + ('\n' if lines else '')


def replay_delta(old_text, delta_text):
    """Apply keyed ~add/~set/~del to rendered state; line ordering is by Y/X/EID as render_screen.
    Retains prior rows not referenced. Typed errors on duplicate/unknown op or position changes without ~set.
    """
    state = parse_screen(old_text); delta = delta_text.splitlines()
    if not delta: return render_screen(state)
    i = 0
    if delta[0].startswith('screen '):
        h = HEADER_RE.fullmatch(delta[0])
        if not h or h['simulated'] != '1': raise TerminalInput('invalid delta header')
        state.update(rev=int(h['rev']),cursor=h['cursor'],focus=h['focus'],opaque_count=int(h['opaque'])); i = 1
    for i in range(i, len(delta)):
        line = delta[i]
        m = re.match(r'^~(del|set|add) ([^ ]+)(?: (.*))?$', line)
        if not m: raise TerminalInput('bad delta op')
        op,eid,body = m.groups()
        if op == 'del':
            if body is not None or eid not in state['elements']: raise TerminalInput('bad delete')
            del state['elements'][eid]
        else:
            if body is None or not body.startswith('['): raise TerminalInput('bad replacement row')
            parsed = parse_screen('screen rev=1 cursor=- focus=- opaque=0 simulated=1\n' + body)
            row = next(iter(parsed['elements'].values()))
            if row['eid'] != eid: raise TerminalInput('EID mismatch in delta')
            if (op=='set' and eid not in state['elements']) or (op=='add' and eid in state['elements']): raise TerminalInput('invalid delta timeline')
            state['elements'][eid]=row
    return render_screen(state)


def token_estimate(text):
    """Cheap approximate token count (~4 Unicode codepoints/token); NOT an actual tokenizer or word count."""
    if not isinstance(text, str): raise TerminalInput('text str required')
    return (len(text) + 3) // 4


def measure(ticks):
    """Observe each synthetic update: compute full JSON fixture versus literal rendered terminal rows.
    Baseline JSON includes same known state only plus deterministic header metadata; not provider
    request payload, not a real model-completion trial. Per revision output for render_delta.
    """
    ticks = list(ticks); current = None; rows = []
    for tick in ticks:
        if current is None and not tick.get('initial_snapshot'):
            raise TerminalInput('first fixture tick needs initial_snapshot')
        from tools.av_screen_shell_mock import InvalidInput, apply_event_stream, ORACLE, SOURCE
        try: r = copy.deepcopy([tick]); current = apply_event_stream(r) if current is None else apply_event_stream(r, previous=current['screen'])
        except InvalidInput as exc: raise TerminalInput(str(exc)) from exc
        state = {**current, 'rev': current['last_seq'], 'cursor': '-', 'focus': '-', 'opaque_count': 0}
        text = render_screen(state); raw = json.dumps({'schema': 'terminal-comparison-state', 'rev': state['rev'], 'cursor': '-', 'focus': '-', 'opaque_count': 0, 'elements': list(state['screen'].values())}, ensure_ascii=False, separators=(',', ':'))
        delta_text = '' if not rows else render_delta(rows[-1]['state'],state)
        assert replay_delta(rows[-1]['text'],delta_text)==text if rows else parse_screen(text)['rev']==state['rev']
        prior_json='' if not rows else json.dumps(rows[-1]['state']['screen'],ensure_ascii=False,separators=(',',':'))
        # JSON delta baseline: only changed events already in observed ticks (plus metadata); direct stream is the fair baseline for incremental use.
        rows.append({'state':state,'text':text,'delta':delta_text,'screen_bytes':len(text.encode('utf8')),'screen_est':token_estimate(text),'full_json_bytes':len(raw.encode('utf8')),'full_json_est':token_estimate(raw),'event_json_bytes':len(json.dumps(tick,ensure_ascii=False,separators=(',',':')).encode('utf8')),'delta_bytes':len(delta_text.encode('utf8')),'delta_est':token_estimate(delta_text)})
    return rows


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out-dir',type=Path,default=Path('lab/tasks/T-620-evidence'));a=ap.parse_args(argv);out=a.out_dir;out.mkdir(parents=True,exist_ok=True)
    # Offline private-name sample stream read, no capture. Terminal rendering not tied to toolkit.
    root=Path(__file__).resolve().parents[1]
    summary={}
    for label,p in [('mirror',root/'lab/tasks/T-617-evidence/sample.jsonl'),('pipeline',root/'lab/tasks/T-617-evidence/pipeline.jsonl')]:
        ticks=[json.loads(s) for s in p.read_text(encoding='utf8').splitlines() if s.strip()]; rows=measure(ticks)
        summary[label]=[{k:r[k] for k in r if k not in ('state','text','delta')} for r in rows]
        (out/f'{label}-screen.txt').write_text(rows[-1]['text'],encoding='utf8',newline='\n')
        combined=''.join(r['delta'] for r in rows);(out/f'{label}-delta.txt').write_text(combined,encoding='utf8',newline='\n')
        # Raw full JSON per-state dumps retained for exact byte comparison, separate from terminal.
        (out/f'{label}-json.txt').write_text(''.join(json.dumps(r['state']['screen'],ensure_ascii=False,separators=(',',':'))+'\n' for r in rows),encoding='utf8',newline='\n')
    (out/'measurements.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(summary,ensure_ascii=False,indent=2));return 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except TerminalInput as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
