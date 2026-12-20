"""Set table proof column (5) only to canonical SHA full bodies; keep all authentic row prose columns unchanged."""
from pathlib import Path
import re,json
root=Path(__file__).resolve().parents[3]; e=root/'lab/tasks/T-567-evidence'; m=json.loads((e/'sources.json').read_text(encoding='utf-8'))
full={x['raw_sha256'] for x in m if x.get('status')==200}
pref={f[:6]:f for f in full}; pref8={f[:8]:f for f in full}
p=root/'docs/nexus/AUDIT-02-VERIFIED.md'; out=[]
for l in p.read_text(encoding='utf-8').splitlines():
    if l.startswith('| **A') and len(cc:=l.split('|'))==7:
        orig=cc[5]; new=orig
        for a,b in list(pref8.items() | pref.items()):
            new=new.replace(a+'…',b)
        cc[5]=' '+new+' '
        l='|'.join(cc)
    out.append(l)
s='\n'.join(out)+'\n'; p.write_text(s,encoding='utf-8',newline='\n')
print('hashes',[(x[4].strip()[:9],len(re.findall('[0-9a-f]{64}',x[5])),len(re.findall('[0-9a-f]{6,8}…',x[5]))) for l in out if l.startswith('| **A') and len(x:=l.split('|'))==7]); print('sha',__import__('hashlib').sha256(s.encode()).hexdigest())
