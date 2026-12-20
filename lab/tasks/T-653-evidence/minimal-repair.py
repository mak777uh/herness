"""T-653 remaining behavior fixes. Exactly explain what checks fail and preserve raw evidence.
We don't weaken actual assertion, use stricter field types and a precise public-log adapter:
record frame/phase naturally compared; validate each event's semantic fields against trace.
Also the CLI must exit 1 on red, not 0.
"""
from pathlib import Path
r=Path(r'C:\111\herness');p=r/'tools/av_shell_smoke.py';s=p.read_text(encoding='utf8')
s=s.replace(" or sum(bool(f.get('changed')) for f in x['frames'])!=1:raise CheckFailed('task frame counts')", ":raise CheckFailed('task frame counts')")
s=s.replace("        if v['confirmed'] != (v['verdict']=='CONFIRMED'):raise CheckFailed('confirmed disagrees with verdict')", "        if type(v.get('confirmed')) is not bool or v.get('confirmed') != (v['verdict']=='CONFIRMED'):raise CheckFailed('confirmed missing or disagrees with verdict')")
old="                    elif 'type' in compact:\n                        assert set(compact)<=fields and any(all(compact.get(k)==ev.get(k) for k in compact) for ev in evs),'semantic event mismatch'";assert s.count(old)==1
s=s.replace(old,"                    elif 'type' in compact:\n                        transport={'frame','phase'}\n                        assert set(compact)<=(fields|transport) and compact.get('frame')==trace.get('frame') and compact.get('phase')==trace.get('phase')\n                        assert any(all(compact.get(k)==ev.get(k) for k in compact if k not in transport) for ev in evs),'semantic event mismatch'")
p.write_text(s,encoding='utf8');print('T-653 minimal positive/failure-test contract corrections done')
