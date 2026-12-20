"""Fill only the SHA-256 proof column; no other table cell is changed."""
from pathlib import Path
import json,re,hashlib
root=Path(__file__).resolve().parents[3]; E=root/'lab/tasks/T-567-evidence'
M=json.loads((E/'sources.json').read_text(encoding='utf-8'))
outputs={}
for x in M:
    if x.get('status')==200:outputs[x['raw_sha256'][:6]]=x['raw_sha256']
rows={
 'A01':['dsh-api','dsh-computer-use-doc','dsh-computer-use-mcp-doc'],
 'A02':['dsh-api','dsh-computer-use-doc','dsh-computer-use-mcp-doc'],
 'A03':['deepseek-ocr-arxiv','deepseek-ocr-readme'],
 'A04':['omniparser-arxiv','omniparser-readme'],
 'A05':['omniparser-v2-blog','omniparser-omnitool'],
 'A06':['playwright-mcp-package-at-release','playwright-mcp-readme','playwright-mcp-commit'],
 'A07':['playwright-mcp-readme'],
 'A08':['ufo2-readme','ufo2-arxiv'],
 'A09':['windows-mcp-project','windows-mcp-readme','windows-use-readme'],
 'A10':['appagent-readme','skillweaver-readme','osgenesis-readme','osgenesis-arxiv','agentoccam-readme','agentoccam-arxiv'],
 'A11':['hcu-readme','hcu-arxiv','hcu-code-readme'],
 'A12':['dmi-arxiv','dmi-api','dmi-readme'],
 'A13':['stateact-arxiv'],'A14':['osworld2-arxiv'],'A15':['osworld-arxiv','osworld-readme'],
 'A16':['waa-arxiv','waa-readme','waa-api'],'A17':['androidworld-readme','webarena-readme','androidworld-arxiv','webarena-arxiv'],
 'A18':['screenspot-pro-arxiv'],'A20':['llmlingua-arxiv','llmlingua-readme']}
p=root/'docs/nexus/AUDIT-02-VERIFIED.md'; lines=p.read_text(encoding='utf-8').splitlines()
for i,line in enumerate(lines):
    if not line.startswith('| **A'):continue
    c=line.split('|'); code=c[1].strip().split('**')[1]
    if code=='A19':
        assert len(c)==7 and 'screenspot-arxiv' not in c[5]  # source id is in prose columns, not proof column
        c[5]=' No confirmed primary body for original ScreenSpot; wrong candidate is not proof. '
        lines[i]='|'.join(c)
        continue
    assert len(c)==7,(code,len(c))
    hashes=[]
    for id_ in rows[code]:
        r=next(x for x in M if x['id']==id_); assert r['status']==200
        h=r['raw_sha256']; assert hashlib.sha256((root/r['file']).read_bytes()).hexdigest()==h
        hashes.append(h)
    # canonical proofs after prose cell content; each text body saved on 2026-12-20.
    c[5]=' '+c[5].strip()+' '+ ' '.join('`'+h+'`' for h in hashes)+' '
    lines[i]='|'.join(c)
s='\n'.join(lines)+'\n'; p.write_text(s,encoding='utf-8',newline='\n')
print('table rows with full canonical proof',len(rows),'A19 explicitly not primary-verified with no hash')
print('report sha256',hashlib.sha256(s.encode('utf-8')).hexdigest())
