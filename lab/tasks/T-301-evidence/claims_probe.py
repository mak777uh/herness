from pathlib import Path
import json, re, os, subprocess
root=Path(r'C:\111\herness')
# registry / known tools
reg=json.loads((root/'lab/tools/registry.state.json').read_text(encoding='utf-8'))
print('ACTIVE', reg.get('active'), 'len', len(reg.get('active',[])))
print('TOOLS', sorted(reg.get('tools',{})))
loop=(root/'core-rs/src/loopmod.rs').read_text(encoding='utf-8')
m=re.search(r'KNOWN_TOOLS\s*:[^=]*=\s*\[(.*?)\];', loop, re.S)
print('KNOWN_TOOLS', m.group(1).replace('\n',' ') if m else 'not found')
print('CARD TEMPLATES', {p.name: json.loads(p.read_text(encoding='utf-8')).get('template',{}).get('id') for p in sorted((root/'lab/tools/cards').glob('*.json'))})
# search terms
terms=['/v1/net','NC-017','NC-018','NC-019','K9','secret:*','taint','declassif','pre_hash','post_hash','pre_hash','postsha','HSJ3','HSJ2','setrlimit','SSRF-HARDEN-R1','K-03']
files=[]
for r,d,fs in os.walk(root):
    d[:]=[x for x in d if x not in {'.git','node_modules','target','parts','site','__pycache__','.venv','lab/tasks'}]
    for f in fs:
        if f.lower().endswith(('.md','.json','.py','.rs','.txt','.jsonl','.ps1')): files.append(Path(r)/f)
for t in terms:
    hits=[]
    for p in files:
        try: txt=p.read_text(encoding='utf-8',errors='ignore')
        except: continue
        if t in txt:
            hits.append(str(p.relative_to(root)))
            if len(hits)>=12: break
    print('TERM', t, hits)
# selected files snippets
for rel in ['docs/PLAN-AND-PREREGS-2026-12-04.md','docs/PLAN-AUTONOMY.md','docs/AUDIT-PLAN.md','docs/IMPLEMENTATION-STATUS.md']:
    p=root/rel
    if not p.exists(): continue
    txt=p.read_text(encoding='utf-8',errors='ignore').splitlines()
    for i,l in enumerate(txt,1):
        if any(t in l for t in ['K-03','K9','NC-017','NC-018','NC-019','/v1/net','taint','setrlimit']):
            print(rel,i,l[:260])
print('=== run enforcement_matrix --allow-dirty')
proc=subprocess.run([r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe',str(root/'bin/enforcement_matrix.py'),'--allow-dirty'],cwd=root,capture_output=True,text=True,encoding='utf-8',errors='replace')
print('rc',proc.returncode); print(proc.stdout[-3500:]); print('ERR',proc.stderr[-500:])
