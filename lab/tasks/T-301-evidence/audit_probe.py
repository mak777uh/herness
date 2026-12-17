from pathlib import Path
import json
root=Path(r'C:\111\herness')
s=(root/'core/cell_forge.py').read_text(encoding='utf-8').splitlines()
print('=== run_cell markers')
for i,l in enumerate(s,1):
    if 'def run_cell' in l or 'cell_worker' in l or 'subprocess' in l:
        print(i,l[:240])
start=next((i for i,l in enumerate(s) if 'def run_cell' in l), 0)
print('=== run_cell snippet')
for i in range(max(0,start-3), min(len(s),start+170)):
    print(f'{i+1}: {s[i]}')
print('=== card summary')
for p in sorted((root/'lab/tools/cards').glob('*.json')):
    d=json.loads(p.read_text(encoding='utf-8'))
    print(p.name, 'schema',d.get('schema_version'),'id',d.get('id'),'kind',d.get('kind'),'effects', {k:v for k,v in d.get('effects',{}).items() if v not in (False,[],None)})
print('=== enforcement matrix allow-dirty top')
