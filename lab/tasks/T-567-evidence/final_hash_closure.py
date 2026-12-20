"""Finish report digests with exact prefix matching per same-row source, no network."""
import json,re,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; E=ROOT/'lab/tasks/T-567-evidence'
M=json.loads((E/'sources.json').read_text(encoding='utf-8')); by={x['id']:x for x in M}
p=ROOT/'docs/nexus/AUDIT-02-VERIFIED.md'; lines=p.read_text(encoding='utf-8').splitlines()
prefixmap={
 'dsh-api':['4d9519…','4d95190d…'],'dsh-computer-use-doc':['ff60d9c3…'],'dsh-computer-use-mcp-doc':['472211c0…'],
 'deepseek-ocr-arxiv':['cf677659…'],'deepseek-ocr-readme':['aa81ed75…'],'omniparser-arxiv':['468430bf…'],'omniparser-readme':['187c21dd…'],
 'playwright-mcp-readme':['feec4067…'],'windows-use-readme':['13280ec4…'],'appagent-readme':['ac94cca1…'],'skillweaver-readme':['e06dbc9d…'],'osgenesis-readme':['430e495a…'],'osgenesis-arxiv':['2889b04e…'],'agentoccam-readme':['45c085f4…'],'agentoccam-arxiv':['6d6894ea…'],'hcu-readme':['5b99f2a9…'],'osworld2-arxiv':['b386c95d…'],'osworld-readme':['86e63578…'],'waa-arxiv':['a312bc31…'],'waa-readme':['e481abd4…'],'waa-api':['7e811abd…'],'androidworld-readme':['93201de5…'],'webarena-readme':['081c8264…'],'screenspot-pro-arxiv':['a606cd56…'],'llmlingua-arxiv':['499d4621…'],'llmlingua-readme':['c402d1b2…']}
failed=[x for x in M if 'status' not in x]
(E/'transport-notes.json').write_text(json.dumps(failed,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
M[:]=[x for x in M if 'status' in x]
(E/'sources.json').write_text(json.dumps(M,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
by={x['id']:x for x in M}
for k,pfxs in prefixmap.items():
    r=by[k]; assert r['status']==200 and all(r['raw_sha256'].startswith(q[:-1]) for q in pfxs),(k,r.get('status'),r['raw_sha256'][:8])
for i,line in enumerate(lines):
    if line.startswith('| **A'):
        columns=line.split('|'); assert len(columns)==7
        # A19 records no body SHA, it explicitly links a failed candidate identifier only.
        if not columns[1].startswith(' **A19**'):
            for k,pfxs in prefixmap.items():
                for q in pfxs: columns[5]=columns[5].replace(q,by[k]['raw_sha256'])
            assert len(re.findall(r'[0-9a-f]{64}',columns[5]))>=1,columns[1][:22]
        assert not any(q[-1]=='…' for k,pfxs in prefixmap.items() for q in pfxs if q in columns[5])
    if line.startswith('| Claim |'):
        line=line.replace('(short prefix; manifest has full values)','(full saved-body digest; manifest for identity)')
    lines[i]=line
s='\n'.join(lines)+'\n'
s=s.replace('**Short preview hashes** in the claim table may be matched as a prefix of a saved digest.','Hashes in the claim table are full saved-body digests; original abbreviated previews remain in explanatory prose where intended.')
p.write_text(s,encoding='utf-8',newline='\n')
hist=json.loads((E/'source-chain.json').read_text(encoding='utf-8'))
for h in hist:
    if h['file'].startswith('lab/tasks/T-562'):h['sha256_at_T567_fetch']=h['raw_sha256']; del h['sha256_at_T567_fetch']
print('chain records',len(hist),'unpinned entries',sum(h['status']=='SNAPSHOT-UNPINNED' for h in hist),'report',hashlib.sha256(s.encode('utf-8')).hexdigest())
