from pathlib import Path
import re, subprocess, json
R=Path(r'C:\111\herness')
print('bin files',len([p for p in (R/'bin').rglob('*') if p.is_file()]))
rs=list((R/'core-rs').rglob('*.rs')); print('core-rs rs',len(rs),'bytes',sum(p.stat().st_size for p in rs),'loopmod bytes',(R/'core-rs/src/loopmod.rs').stat().st_size)
print('lean',len(list((R/'proofs').rglob('*.lean'))),'bytes',sum(p.stat().st_size for p in (R/'proofs').rglob('*.lean')))
print('audit-report head', '\n'.join((R/'research/outputs/audit-report.txt').read_text(encoding='utf-8').splitlines()[:12]))
for term in ['remaining_open','HSJ2','E-0003','gate_audit','prune_probes','promoter','memfd']:
    hits=[]
    for p in [R/'ARCHITECTURE.md',R/'docs/ARCHITECTURE.md',R/'core-rs/src/loopmod.rs',R/'bin/registry_probe.py',R/'bin/gate_probe.py']:
        if p.exists() and term in p.read_text(encoding='utf-8',errors='ignore'): hits.append(str(p.relative_to(R)))
    print(term,hits)
print('architecture HSJ lines')
p=R/'ARCHITECTURE.md'
if p.exists():
    for i,l in enumerate(p.read_text(encoding='utf-8',errors='ignore').splitlines(),1):
        if 'HSJ' in l: print(i,l[:200])
# git object count idea
for cmd in [['git','-C',str(R),'rev-list','--objects','--all']]:
    out=subprocess.check_output(cmd,text=True,stderr=subprocess.DEVNULL); print('rev-list objects',len(out.splitlines()))
print('tracked files',len(subprocess.check_output(['git','-C',str(R),'ls-files'],text=True).splitlines()))
