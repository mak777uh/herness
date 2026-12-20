"""Offline report validation; source bodies and report are already captured."""
from pathlib import Path
import json,re,hashlib
root=Path(__file__).resolve().parents[3]; e=root/'lab/tasks/T-567-evidence'
manifest=json.loads((e/'sources.json').read_text(encoding='utf-8'))
manifest2=json.loads((e/'sources.json').read_text(encoding='utf-8'))
print('manifest structure',type(manifest).__name__,len(manifest))
md=(root/'docs/nexus/AUDIT-02-VERIFIED.md').read_text(encoding='utf-8')
lines=[l for l in md.splitlines() if l.startswith('| **A')]
print('row lens',[(l[:5],l.count('|')) for l in lines[:3]])
print('whole table',len(lines),'ids',len({l.split('|')[1].strip().split('**')[1] for l in lines}))
print('required line', [l[:32] for l in md.splitlines() if 'Claim |' in l])
print('body errors',[(r.get('id'),r.get('status')) for r in manifest if r['status']!=200])
print('captured',len(manifest),'snapshot',sum(r['status']=='SNAPSHOT-UNPINNED' for r in manifest))
# raw bytes remain pinned > preserve original manifest values from current reconstruction
print('sample:',[(r['id'],r['raw_sha256'][:12]) for r in manifest[:5]])
print('guard statuses',[(r['id'],r['status']) for r in manifest if r['status'] not in (200,'SNAPSHOT-UNPINNED')])
