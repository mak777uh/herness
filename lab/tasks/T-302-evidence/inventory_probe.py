from pathlib import Path
import os, re, json, subprocess
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab')
print('HEAD', subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip())
print('git status (filtered)')
st=subprocess.check_output(['git','-C',str(R),'status','--short'],text=True).splitlines()
print('\n'.join(x for x in st if 'intake/' not in x and 'intake\\' not in x)[:3000])
# trees
for base in [R,L]:
    print('=== DIR',base)
    for p in ['lab/prereg','lab/seals','lab/passports','lab/results','lab/tools/cards','proofs/Proofs','proofs','tests','results']:
        x=base/p
        if x.exists():
            fs=[f for f in x.rglob('*') if f.is_file()]
            print(p,len(fs),'sample', [str(f.relative_to(base)) for f in fs[:5]])
# counts from files
claims=(R/'CLAIMS.md').read_text(encoding='utf-8') if (R/'CLAIMS.md').exists() else ''
print('claims rows C-', len(re.findall(r'^\|\s*C-\d+',claims,re.M)), 'all C ids', len(set(re.findall(r'\bC-\d+\b',claims))))
for name in ['lab/registry.json']:
    p=R/name
    if p.exists():
        d=json.loads(p.read_text(encoding='utf-8')); print('registry keys',d.keys()); print({k:len(v) if isinstance(v,(list,dict)) else v for k,v in d.items() if k!='experiments'})
        ex=d.get('experiments'); print('experiments',len(ex) if isinstance(ex,list) else type(ex), str(ex)[:200])
print('prereg json files', len(list((L/'lab').glob('prereg/*.json'))) if (L/'lab').exists() else 'no lab lab')
# lab prereg is at lab/prereg under repo and maybe herness-lab/lab? check
for p in [R/'lab/prereg',R/'lab'/'prereg',L/'lab'/'prereg',L/'prereg']:
    if p.exists(): print('PREDIR',p,len(list(p.glob('*.json'))),len(list(p.glob('*'))))
# find seals/passports names
for root in [R,L]:
    for name in ['seal','seals','passport','passports']:
        hits=[x for x in root.rglob('*') if name.lower() in x.name.lower()]
        print('hits',root,name,len(hits),[str(x.relative_to(root))[:100] for x in hits[:8]])
# search terms
terms=['C-0358','OWNER-KEY-R1','#32','TASKS.md','E-0126','HSJ3','3/8','0/8','44 gате','44 гейта','173','463','300 печат','102 паспорт','22 Lean','4:1','E-0175','E-013']
for t in terms:
    hits=[]
    for r,d,fs in os.walk(R):
        d[:]=[x for x in d if x not in {'.git','node_modules','target','parts','site','__pycache__','.venv'}]
        for f in fs:
            if not f.lower().endswith(('.md','.json','.py','.rs','.txt','.jsonl')): continue
            p=Path(r)/f
            try: tx=p.read_text(encoding='utf-8',errors='ignore')
            except: continue
            if t in tx:
                hits.append(str(p.relative_to(R)))
                if len(hits)>=8: break
        if len(hits)>=8: break
    print('TERM',t,hits)
for p in [R/'TASKS.md', L/'TASKS.md', R/'docs/TASKS.md']:
    print('TASKS?',p,p.exists())
