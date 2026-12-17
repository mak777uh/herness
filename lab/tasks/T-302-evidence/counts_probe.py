from pathlib import Path
import json, subprocess, re
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab')
print('sha256 sidecars repo',len(list(R.rglob('*.sha256'))))
print('sha256 prereg',len(list((R/'lab/prereg').glob('*.sha256'))))
print('claims',len(re.findall(r'^\|\s*C-\d+',(R/'CLAIMS.md').read_text(encoding='utf-8'),re.M)))
print('experiments',len(json.loads((R/'lab/registry.json').read_text(encoding='utf-8'))['experiments']))
print('prereg json',len(list((R/'lab/prereg').glob('*.json'))))
print('lean',len(list((R/'proofs').rglob('*.lean'))))
print('tests py',len(list((R/'tests').glob('*.py'))))
for rel in ['docs/STATUS.md','docs/WHERE-I-STOPPED.md','docs/PLAN-AUTONOMY.md','AGENT-GUIDE.md','lab/GOAL.md','lab/ROADMAP.md','lab/TASKS.md','TASKS.md']:
    p=R/rel
    print('FILE',rel,'exists',p.exists(),'size',p.stat().st_size if p.exists() else None)
    if p.exists() and rel in ['docs/STATUS.md','docs/WHERE-I-STOPPED.md','docs/PLAN-AUTONOMY.md','AGENT-GUIDE.md']:
        lines=p.read_text(encoding='utf-8',errors='replace').splitlines()
        for l in lines[:18]:
            if any(x in l for x in ['17.12','16.12','15.12','26.11','06.12','6.12','4.12','09:18','T-272','T-285']): print(' ',l[:220])
# board stats
b=json.loads((R/'lab/tasks/board.json').read_text(encoding='utf-8'))
ts=b.get('tasks',[])
print('board tasks',len(ts))
from collections import Counter
print('status',Counter(t.get('status') for t in ts))
print('verdict',Counter(t.get('verdict') for t in ts if t.get('verdict')))
print('questions',sum(1 for t in ts if t.get('question')))
print('active claim/list',[(t['id'],t.get('status'),t.get('owner')) for t in ts if t.get('status') in ('claimed','in_progress')])
# search static strings dates in docs
for f in ['docs/STATUS.md','docs/WHERE-I-STOPPED.md','docs/PLAN-AUTONOMY.md','AGENT-GUIDE.md']:
    p=R/f
    if p.exists():
        txt=p.read_text(encoding='utf-8',errors='replace')
        print('DATES',f,[m.group(0) for m in list(re.finditer(r'(?:17|16|15|14|13|12|11|10|26|06|04)\.(?:1[0-2]|0[1-9])\.2026|\b(?:26\.11|06\.12|4\.12|15\.12)\b',txt))[:8]])
# net session globals / peer pin / head dispatcher strings
net=(R/'bin/net.py').read_text(encoding='utf-8')
print('net state lines',[l.strip() for l in net.splitlines() if l.startswith(('STATE =','SESSION =','JOURNAL ='))])
print('net getpeer', 'getpeername' in net, 'peer' in net.lower())
loop=(R/'core-rs/src/loopmod.rs').read_text(encoding='utf-8')
print('head dispatch match', bool(re.search(r'match name \{.*?"head"\s*=>', loop, re.S)))
# sidecar ls?
print('lab prereg coverage file', (R/'lab/prereg-coverage.json').exists())
