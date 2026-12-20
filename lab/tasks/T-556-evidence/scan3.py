import os,glob
for p in glob.glob(r'C:\111\herness\lab\tasks\T-554-evidence\*'):
    print(os.path.basename(p), os.path.getsize(p))
r=r'C:\111\herness\lab\tasks\T-554-result.json'
if os.path.exists(r): print(open(r,encoding='utf-8',errors='replace').read()[:800])
for dp,dn,fn in os.walk(r'C:\111\herness\core'):
    for f in fn:
        if 'nexus' in f.lower(): print('core/nexus file', f)
for dp,dn,fn in os.walk(r'C:\111\herness\docs\nexus'):
    for f in fn: print('nexusdoc', f)
