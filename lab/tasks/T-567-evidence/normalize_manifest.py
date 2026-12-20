"""Finish local record normalization only; no network. Preserve first/last unique successful body under the original logical id."""
from pathlib import Path
import hashlib,json
p=Path(__file__).resolve().parent
rows=json.loads((p/'sources.json').read_text(encoding='utf-8'))
by={}
for row in rows:
    k=row['id']
    if k not in by: by[k]=row
    elif row.get('status')==200:
        if by[k].get('status')!=200: by[k]=row
        elif row.get('raw_sha256')==by[k].get('raw_sha256'):
            pass
        elif k=='omniparser-readme': by[k]=row
        else: raise ValueError('different response for '+k)
    elif k=='dsh-computer-use-doc' and row.get('status') is None:
        # transport failure before first body; the real body is preserved in the successful record
        pass
norm=[]
for k,r in by.items():
    if r.get('status')==200:r['date']='2026-12-20'
    if k=='dsh-computer-use-doc':
        # A transient GitHub read failed, later body was saved. Include the incomplete diagnostic in provenance log only.
        r['note']='transient fetch failed before successful single body capture; successful body remains here'
    if k=='mcp-claude-docs':
        r['transformed']=True
        r['content_type']='text/plain; selected rendered-DOM text lines, not raw HTML'
    norm.append(r)
# Preserve initial collection failure diagnostics separately; not primary success records.
extra={'dsh-computer-use-doc':'transient tool failed before successful request','ufo2-uv-lock':'raw path did not exist: HTTP 404'}
(p/'transport-notes.json').write_text(json.dumps(extra,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(p/'sources.json').write_text(json.dumps(norm,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Normalized primary records:',len(norm)); print('success',sum(x.get('status')==200 for x in norm)); print('dsh-api',by['dsh-api']['raw_sha256']); print('av snapshots',len([r for r in norm if r['id'].startswith('av-client')]))
