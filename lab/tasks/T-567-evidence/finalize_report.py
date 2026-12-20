"""Register the exact saved SHA-256s in the literature table; source files and manifest untouched."""
import json,re,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[3]
ev=root/'lab/tasks/T-567-evidence'
manifest=json.loads((ev/'sources.json').read_text(encoding='utf-8'))
byid={x['id']:x for x in manifest}
p=root/'docs/nexus/AUDIT-02-VERIFIED.md'
s=p.read_text(encoding='utf-8')
for name,row in byid.items():
    if row.get('status') not in (200,'SNAPSHOT-UNPINNED'):continue
    s=s.replace('`'+row['raw_sha256']+'`', row['raw_sha256'])
replace={'SAVED-BLOG-SHA':'omniparser-v2-blog','SAVED-PWPKG-SHA':'playwright-mcp-package-at-release','SAVED-PWCOMMIT-SHA':'playwright-mcp-commit','SAVED-UFO2README-SHA':'ufo2-readme','SAVED-UFO2ARXIV-SHA':'ufo2-arxiv','SAVED-WMCPPROJ-SHA':'windows-mcp-project','SAVED-WMCPREADME-SHA':'windows-mcp-readme','SAVED-HCUARX-SHA':'hcu-arxiv','SAVED-HCUCODE-SHA':'hcu-code-readme','SAVED-DMIARX-SHA':'dmi-arxiv','SAVED-DMIAPI-SHA':'dmi-api','SAVED-DMIREADME-SHA':'dmi-readme','SAVED-STATEACTSHA':'stateact-arxiv','SAVED-OSWORLDSHA':'osworld-arxiv'}
for placeholder,id_ in replace.items():
    row=byid.get(id_)
    assert row and row.get('status')==200,id_
    s=s.replace(placeholder,row['raw_sha256'])
assert 'SAVED-' not in s
s=s.replace('471400…',byid['dsh-api']['raw_sha256'][:6]+'…')
s=s.replace('API full in manifest; short prefixes are not full hashes','full digest in the manifest and equality contract above')
s=s.replace('readme saved below','README saved in manifest')
s=s.replace('appliance/smartphone demonstration knowledge','smartphone exploration/demonstration knowledge')
p.write_text(s,encoding='utf-8',newline='\n')
p.write_text(s,encoding='utf-8',newline='\n')
print('updated hashes')
for f in ('dsh-api','dsh-computer-use-doc','dsh-computer-use-mcp-doc','dsh-master-head','dsh-cua-mcp-package','dsh-license','hcu-license','ufo-license','skillweaver-license','omniparser-license','deepseek-ocr-license','llmlingua-license'):
    r=byid.get(f,{})
    print(f,r.get('raw_sha256'),r.get('status'))
print('hcu first lines', (ev/'excerpts/hcu-license.txt').read_text(encoding='utf-8')[:130])
print('dsh-cua-package', (ev/'excerpts/dsh-cua-mcp-package.txt').read_text(encoding='utf-8')[:260])
