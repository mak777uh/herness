from pathlib import Path
R=Path(r'C:\111\herness')
for line in (R/'CLAIMS.md').read_text(encoding='utf-8').splitlines():
    for cid in ('C-0358','C-0391'):
        if cid in line:
            print('===',cid); print(line[:2500])
# search OWNER-KEY-R1 / #32 in all text
import os
for term in ['OWNER-KEY-R1','OWNER-KEY','TASKS.md']:
    hits=[]
    for root,dirs,files in os.walk(R):
        dirs[:]=[d for d in dirs if d not in {'.git','node_modules','target','parts','site','__pycache__','.venv','runs'}]
        for f in files:
            if not f.lower().endswith(('.md','.json','.py','.txt','.jsonl')): continue
            p=Path(root)/f
            try: tx=p.read_text(encoding='utf-8',errors='ignore')
            except: continue
            if term in tx:
                hits.append(str(p.relative_to(R)))
                if len(hits)>=8: break
        if len(hits)>=8: break
    print('TERM',term,hits)
