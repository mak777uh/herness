"""Replace abbreviated hash previews in the verification table by full saved hashes; also normalize local proof provenance."""
import json,re
from pathlib import Path
import hashlib,subprocess
ROOT=Path(__file__).resolve().parents[3]
E=ROOT/'lab/tasks/T-567-evidence'; M=json.loads((E/'sources.json').read_text(encoding='utf-8')); by={r['id']:r for r in M}
# Append non-evidence chain snapshots in their own namespace; never attribute them to external primary claims.
chain=ROOT/'lab/tasks/T-567-evidence'; hist=json.loads((chain/'source-chain.json').read_text(encoding='utf-8')) if (chain/'source-chain.json').exists() else []
seen_ids={x['id'] for x in hist}
for d in ('lab/tasks/T-567-evidence', 'docs/nexus'):
    files=subprocess.run(['git','ls-files','-z','--',d],cwd=ROOT,capture_output=True,check=True).stdout.decode().split('\0')
    for file in sorted(f for f in files if f):
        if file.endswith(('result.json','sources.json','source-chain.json','summary.json','PREREG-MANIFEST.json','.log')) or '/excerpts/' in file or '/evidence/' in file or '__pycache__' in file or not file.endswith(('.json','.md')):continue
        if any(x.get('file')==file for x in hist):continue
        r=subprocess.run(['git','show',f'HEAD:{file}'],cwd=ROOT,capture_output=True)
        if r.returncode:continue
        b=r.stdout; hist.append({'file':file,'git_HEAD':subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip(),'status':'SNAPSHOT-UNPINNED','saved_byte_length':len(b),'raw_sha256':hashlib.sha256(b).hexdigest(),'date':'2026-12-20','basis':'local HEAD text, not fetched primary proof; auxiliary only'})
(chain/'source-chain.json').write_text(json.dumps(hist,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
for name,md in [('av-client-dsh-readme','AGENT-VIEW-SPEC-0.2-DIGEST.md'),('av-client-fabric','AGENTVIEW-FABRIC-SPEC-R0.md'),('av-client-r3','AGENTVIEW-R3-OUTCOME-FIRST-SPEC.md')]:
    if name in by: continue
    f=ROOT/'docs/nexus'/md; b=f.read_bytes(); r={'id':name,'url':str(f),'status':'SNAPSHOT-UNPINNED','date':'2026-12-20','file':str(f.relative_to(ROOT)).replace('\\','/'),'raw_sha256':__import__('hashlib').sha256(b).hexdigest(),'saved_byte_length':len(b),'transformed':False}; by[name]=r; M.insert(0,r)
(E/'sources.json').write_text(json.dumps(M,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
p=ROOT/'docs/nexus/AUDIT-02-VERIFIED.md'; lines=p.read_text(encoding='utf-8').splitlines()
def expand(s):
    for val in sorted({r['raw_sha256'] for r in M if r.get('status')=='200'},key=lambda x:-len(x)):
        import re
        s=re.sub(r'[`]*('+re.escape(val[:6])+r'|'+re.escape(val[:8])+r')…',lambda m: val,s,flags=re.I)
    return s
lines=[expand(x) for x in lines]
# Keep claim/source/date intact, full proof in digest column; retain short human previews elsewhere in explanatory prose.
for idx,line in enumerate(lines):
    if not line.startswith('| **A'):continue
    cols=line.split('|')
    assert len(cols)==7,(line[:20],len(cols))
    hh=re.findall(r'[0-9a-f]{64}',cols[5]); assert hh,(cols[1][:12],); cols[5]=' '+', '.join('`'+v+'`' for v in dict.fromkeys(hh))+' '
    lines[idx]='|'.join(cols)
p.write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
print('full SHA written; total unique records',len(M))
