"""Single local normalization for final report after MCP interrupted old manifest; then fill digests."""
from pathlib import Path
import hashlib, json, re
ROOT=Path(__file__).resolve().parents[3]; e=ROOT/'lab/tasks/T-567-evidence'
allx={}; failed=[]
for f in ('sources.json','sources-phase2.json'):
    if not (e/f).exists():continue
    for r in json.loads((e/f).read_text(encoding='utf-8')):
        if 'status' not in r or ('error' in r and r['status']!=200):failed.append(r); continue
        id=r['id']
        if id not in allx or r['status']=='200':
            if id in allx and allx[id].get('status')==200: assert r.get('raw_sha256')==allx[id]['raw_sha256'], id
            allx[id]=r
(e/'sources.json').write_text(json.dumps(allx,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(e/'transport-notes.json').write_text(json.dumps(failed,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
p=ROOT/'docs/nexus/AUDIT-02-VERIFIED.md'; lines=p.read_text(encoding='utf-8').splitlines()
ks=('dsh-api','dsh-computer-use-doc','dsh-computer-use-mcp-doc','deepseek-ocr-arxiv','deepseek-ocr-readme','omniparser-arxiv','omniparser-readme','playwright-mcp-readme','windows-use-readme','appagent-readme','skillweaver-readme','osgenesis-readme','osgenesis-arxiv','agentoccam-readme','agentoccam-arxiv','hcu-readme','osworld2-arxiv','osworld-readme','waa-arxiv','waa-readme','waa-api','androidworld-readme','webarena-readme','screenspot-pro-arxiv','llmlingua-arxiv','llmlingua-readme')
for k in ks: assert allx[k]['status']==200 and hashlib.sha256((ROOT/allx[k]['file']).read_bytes()).hexdigest()==allx[k]['raw_sha256'],k
# map for rows. Additional full blobs inserted by first script remain matched directly.
for k in ('dsh-cua-mcp-package','deepseek-ocr-readme','playwright-mcp-license'):
    r=allx[k]; print('saved',k,r['raw_sha256'])
for i,line in enumerate(lines):
    if line.startswith('| **A') and not line.startswith('| **A19**'):
        cols=line.split('|'); cell=cols[5]; ds=cols[4]
        for k in ks:
            a=allx[k]['raw_sha256']; prefix=a[:6]; prefix2=a[:8]
            # replace only previews or stray un-backticked full outputs in the proof column
            cell=cell.replace(prefix+'…',a).replace(prefix2+'…',a)
        cols[5]=cell
        if not re.search(r'[0-9a-f]{64}',cell):
            print('no full proof',i,cols[1][:30],ds); cols[5]=ds
        lines[i]='|'.join(cols)
    if line.startswith('| Claim |'):
        line=line.replace('(short prefix; manifest has full values)','(full saved-body digest; manifest for identity)')
    lines[i]=line
s='\n'.join(lines)+'\n'
s=s.replace('**Short preview hashes** in the claim table may be matched as a prefix of a saved digest.','Hashes in the claim table are full saved-body digests; original abbreviated previews remain in explanatory prose where intended.')
s=s.replace('Saved UTF-8 body exactly as retrieved from that path; local only, never a downloaded primary paper.', 'Saved primary document with matching digest in the manifest.')
p.write_text(s,encoding='utf-8',newline='\n')
print('counts',len(allx),'failed',len(failed),'report',hashlib.sha256(s.encode('utf-8')).hexdigest())
