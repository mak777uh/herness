import hashlib, json, shutil
from pathlib import Path
R=Path(r'C:\111\herness'); EV=R/'lab/tasks/T-313-evidence'; L=Path(r'C:\111\herness-lab')
h=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
# keep lab copy consistent
for n in ('T-313-ACTIVE-ENFORCEMENT-COVERAGE.md','T-313-ACTIVE-ENFORCEMENT-COVERAGE.json'):
    shutil.copy2(R/'lab/reports'/n, L/'reports'/n)
# Update summary with post-fix bridge gate evidence
sp=EV/'summary.json'; s=json.loads(sp.read_text(encoding='utf-8'))
s['bridge_gate_fix']='T-313 CI bridge gate flagged raw bridge IP in build_coverage.py; literal removed across T-313 evidence/report; bin/bridge_policy.py PASS; tests/test_bridge_profile_r1.py 12/12 rc0; no product code change.'
s['checks']['bridge_policy']='PASS'; s['checks']['bridge_profile_r1']='12/12 rc0'
sp.write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
# Recompute result hashes and add bridge log file
rp=R/'lab/tasks/T-313-result.json'; r=json.loads(rp.read_text(encoding='utf-8'))
new=[]; seen=set()
for e in r.get('evidence',[]):
    if e.get('kind')=='file':
        p=R/e['ref']
        if p.exists():
            e['sha256']=h(p); new.append(e); seen.add(e['ref'])
    else: new.append(e)
for n in ['bridge-profile-r1.log','sanitize_bridge_ip.py']:
    pass
p=EV/'bridge-profile-r1.log'
if p.exists() and 'lab/tasks/T-313-evidence/bridge-profile-r1.log' not in seen:
    new.append({'kind':'file','ref':str(p.relative_to(R)).replace('\\','/'),'sha256':h(p)})
r['evidence']=new
r['limitations']=r.get('limitations','')+' Bridge gate fix: raw bridge literal removed from T-313 evidence/report; bridge_policy PASS; test_bridge_profile_r1 12/12; no product code.'
rp.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('refreshed',len(new))
