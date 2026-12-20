import os,glob
for p in glob.glob(r'C:\111\herness\lab\reports\T-553*')+glob.glob(r'C:\111\herness\lab\reports\T-554*')+glob.glob(r'C:\111\herness\docs\nexus\*554*')+glob.glob(r'C:\111\herness\docs\*554*'):
    print('===',p, os.path.getsize(p)); print(open(p,encoding='utf-8',errors='replace').read()[:1200])
print('nexus files after reports:')
for dp,dn,fn in os.walk(r'C:\111\herness\docs\nexus'):
    for f in fn:
        if '554' in f or '553' in f or 'LANE' in f.upper(): print(os.path.join(dp,f))
for dp,dn,fn in os.walk(r'C:\111\herness\lab'):
    for f in fn:
        if '554' in f or '553' in f: print(os.path.join(dp,f).replace('\\','/'))
