"""Small T-578 edits to own metrics tool for node added/removed keys."""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_identity_metrics.py');s=p.read_text(encoding='utf8')
old="    tp=switches=0; old_keep=[k for k in sorted(old) if keep(k)]\n    for k in old_keep:\n        c=new[k]; c_old=old[k]; m=mp[c['key']]; eid,confidence,is_new=m"
new="    tp=switches=0; old_keep=[k for k in sorted(old) if keep(k) and k in new]\n    for k in old_keep:\n        c=new[k]; c_old=old[k]; m=mp[c['key']]; eid,confidence,is_new=m"
assert s.count(old)==1;s=s.replace(old,new)
old="    old_of={c['key']:p for p in prev for c in [next(x for x in new.values() if x['key']==c['key'])]} if False else {}\n"
assert s.count(old)==1;s=s.replace(old,'')
old="'old_unique':n,'note':'old-id retention on unrenamed fixture nodes (20); not full MOTA;"
assert s.count(old)==1;s=s.replace(old,"'old_unique':n,'note':'old-id retention on matching non-twin nodes remaining present; not full MOTA;")
p.write_text(s,encoding='utf8');print('file rewritten to common present keys')
