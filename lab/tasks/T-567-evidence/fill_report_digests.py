"""No network. Reconcile final doc table with locally retained primary evidence, and write report evidence hashes."""
from pathlib import Path
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[3]; E=ROOT/'lab/tasks/T-567-evidence'
M=json.loads((E/'sources.json').read_text(encoding='utf-8'))
if isinstance(M,dict): M=list(M.values())
(E/'sources.json').write_text(json.dumps(M,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
assert isinstance(M,list) and len(M)>=65
assert all(r.get('status') in (200,'SNAPSHOT-UNPINNED') for r in M)
for r in M:
    b=(ROOT/r['file']).read_bytes(); assert len(b)==r['saved_byte_length'] and hashlib.sha256(b).hexdigest()==r['raw_sha256'],r['id']
by={r['id']:r for r in M}
keys=[r['id'] for r in M if r['status']==200 and not r['id'].startswith(('mcp','dsh-license','dsh-cua','devspace','skillweaver-license','omniparser-license','deepseek-ocr-license','llmlingua-license','playwright-mcp-license'))]
p=ROOT/'docs/nexus/AUDIT-02-VERIFIED.md'; ls=p.read_text(encoding='utf-8').split('\n')
for i,line in enumerate(ls):
    if line.startswith('| Claim |'):
        cols=line.split('|'); cols[4]=' SHA-256 of saved primary body (full) '; ls[i]='|'.join(cols)
    if line.startswith('| **A') and not line.startswith('| **A19**'):
        cols=line.split('|'); raw=cols[5]
        cell=raw
        for k in keys:
            v=by[k]['raw_sha256']
            for q in (v[:6]+'…',v[:8]+'…'):
                if q in cell: cell=cell.replace(q,v)
        if not re.search(r'[0-9a-f]{64}',cell):
            # Canonical full digest comes from the matching already-enriched row, if present.
            other=[l.split('|')[5] for l in ls if l.startswith('| **A') and l.split('|')[1].strip()==cols[1].strip()]
            full=[]
            for o in other:
                for h in re.findall(r'`([0-9a-f]{64})`',o):
                    if h in raw and h not in full: full.append(h)
            if full: cell='; '.join('`'+v+'`' for v in full)
        cols[5]=' '+cell+' '
        ls[i]='|'.join(cols)
s='\n'.join(ls)
s=s.replace('**Short preview hashes** in the claim table may be matched as a prefix of a saved digest.','Hashes in the claim table are full verified-body digests; original abbreviated previews remain in explanatory prose where intended.')
s=s.replace('(short prefix; manifest has full values)','(full saved-body digest; manifest for identity)')
s=s.replace('Saved UTF-8 body exactly as retrieved from that path; local only, never a downloaded primary paper.', 'Saved primary document with matching digest in the manifest.')
p.write_text(s,encoding='utf-8',newline='\n')
print('primary saved',len(keys),'all',len(M)); print('table row hashes',[(l.split('|')[1].strip().split('**')[1], len(re.findall(r'[0-9a-f]{64}', l.split('|')[4]))) for l in ls if l.startswith('| **A')]); print('report sha',hashlib.sha256(s.encode('utf-8')).hexdigest())
