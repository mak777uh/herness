import os,re,glob
for p in [r'C:\111\herness\docs\nexus\AV-SCREEN-MIRROR-TASK.md', r'C:\111\herness\docs\nexus\AV-SHELL-PILOT-R0.md', r'C:\111\herness\docs\nexus\AV-SHELL-CAPTURE-R0.md', r'C:\111\herness\docs\nexus\AV-SHELL-R0-SYNTHESIS.md', r'C:\111\herness\lab\reports\T-627-av-shell-pilot.md']:
    s=open(p,encoding='utf-8',errors='replace').read(); print('===',os.path.basename(p),len(s)); print(s[:700].replace('\n',' | ')[:700])
    for kw in ('T-612','T-614','T-627','QF','privacy','парол','screen'):
        i=s.find(kw)
        if i>=0: print('  kw',kw,':',s[max(0,i-80):i+180].replace('\n',' ')[:230])
