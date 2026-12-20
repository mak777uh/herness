"""No network. Repair only the proof column for the saved-body hash report and rebuild its bibliographic proof index."""
from pathlib import Path
import hashlib,json,re
root=Path(__file__).resolve().parents[3]; E=root/'lab/tasks/T-567-evidence'; M=json.loads((E/'sources.json').read_text(encoding='utf-8')); by={x['id']:x for x in M}
proof={}
for x in M:
    if x['status']==200: proof[x['raw_sha256'][:6]]=x['raw_sha256']
p=root/'docs/nexus/AUDIT-02-VERIFIED.md'; text=p.read_text(encoding='utf-8')
new=[]
for line in text.splitlines():
    if line.startswith('| **A') and len(c:=line.split('|'))==7:
        # Actual proof column is index 5 because every Markdown row starts with a delimiter.
        if not c[1].strip().startswith('**A19**'):
            for a,b in proof.items():c[5]=c[5].replace(a+'…',b)
        new.append('|'.join(c))
    else:new.append(line)
s='\n'.join(new)+'\n'
# State material standard: the primary documentation does not prove bench/our runtime.
s=s.replace('**The bounded coverage below does not certify every AUDIT-02 §A claim.**','**The bounded coverage below does not certify every AUDIT-02 §A claim.** Primary public documentation is **not an implementation or benchmark result on our machine**.')
s=s.replace('Not a theoretical theorem, no guarantee of full AVA.','') if False else s
p.write_text(s,encoding='utf-8',newline='\n')
print('raw hashes in proof cells',[(x[0],len(re.findall('[0-9a-f]{64}',x[5]))) for l in new if l.startswith('| **A') and len(x:=l.split('|'))==7]); print('sha256',hashlib.sha256(s.encode()).hexdigest())
