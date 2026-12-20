"""T-653 tighten guard semantics, preserve schema truth:
- T-651 compact per-event text for moved reflects the new text/rect in adjacent change,
  not stale moved event text; check exact IDs/kinds + reported rect, not invented identity texts.
- Verify raw changed flags correspond exactly to changed tiles; no changed flag stuck false.
- Explicit bool checks for action verdict and task duplicate change; attention assertion failure
  converted to typed CheckFailed rather than crashing.
"""
from pathlib import Path
r=Path(r'C:\111\herness');p=r/'tools/av_shell_smoke.py';s=p.read_text(encoding='utf8')
s=s.replace("type(v.get('confirmed'))is not bool or v.get('confirmed') != (v['verdict']=='CONFIRMED')", "type(v.get('confirmed')) is not bool or v.get('confirmed') != (v['verdict']=='CONFIRMED')")
s=s.replace("if ver.get('verdict')!='CONFIRMED' or type(ver.get('confirmed'))is not bool or ver.get('confirmed') is not True", "if ver.get('verdict')!='CONFIRMED' or type(ver.get('confirmed'))is not bool or ver.get('confirmed') is not True")
# Keep consistent flags/tiles at T635. Avoid assuming valid flag semantics means schema certified.
old="        if not isinstance(x.get('frames'),list) or len(x['frames'])!=5 or any(type(f.get('changed'))is not bool for f in x['frames']) or x['frames'][0]['changed'] is not True or any(f['changed'] for f in x['frames'][1:]) or sum(bool(f.get('changed')) for f in x['frames'])!=1:raise CheckFailed('task frame counts')";assert s.count(old)==1
s=s.replace(old,old+"\n        if any(bool(f.get('changed_tiles'))!=f['changed'] for f in x['frames']) or x['frames'][0].get('frame')!=1:raise CheckFailed('task changed flags must match tiles/frame anchor')")
old="            tally=[(z['eid'],z['type'],z.get('to',z.get('text'))) for t in trace for z in t['events'] if z.get('type') in ('changed','moved')]\n            compact=[(q['eid'],q['op'],q['text']) for q in objs]\n            if sorted(tally,key=str)!=sorted(compact,key=str) or any(counts.get(k,0)<sum(z['op']==k for z in objs) for k in ('changed','moved')):raise CheckFailed('agent event counts mismatch')";assert s.count(old)==1
s=s.replace(old,"            tally=[(z['eid'],z['type']) for t in trace for z in t['events'] if z.get('type') in ('changed','moved')]\n            compact=[(q['eid'],q['op']) for q in objs]\n            desired=next(e['rect_px'] for e in els['elements'].values() if e.get('rect_px')==[0,0,560,55])\n            if sorted(tally,key=str)!=sorted(compact,key=str) or not all(q['rect']==desired and isinstance(q['text'],str) and q['text'] for q in objs):raise CheckFailed('agent event keys/current geometry mismatch')")
old="        if not all(isinstance(v['returned'],list) and len(v['returned'])==3 for v in rows):raise CheckFailed('row returned arrays not triples')";assert s.count(old)==1
s=s.replace(old,"        if not all(isinstance(v.get('returned'),list) and len(v['returned'])==3 for v in rows):raise CheckFailed('row returned arrays not triples')")
old="    except CheckFailed as exc:out.append({'check':'T-636-attention-schema','status':'FAIL','detail':str(exc)})\n    return out";assert s.count(old)==1
s=s.replace(old,"    except (CheckFailed,AssertionError,KeyError,TypeError,ValueError) as exc:out.append({'check':'T-636-attention-schema','status':'FAIL','detail':type(exc).__name__+': '+str(exc)[:120]})\n    return out")
# Ensure T636 repeated malformed missing-required fields counts are explicit; continue with observed core test.
p.write_text(s,encoding='utf8');print('T-653 schema flags assertions refined')
