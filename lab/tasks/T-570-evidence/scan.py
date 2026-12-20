import os
for p in [r'C:\111\herness\docs\nexus\AGENTVIEW-R3-OUTCOME-FIRST-SPEC.md', r'C:\111\herness\docs\nexus\AGENTVIEW-FABRIC-SPEC-R0.md', r'C:\111\herness\docs\nexus\AUDIT-02-VERIFIED.md', r'C:\111\herness\lab\reports\T-569-PLAIN-RU.md']:
    s=open(p,encoding='utf-8',errors='replace').read(); print('===',os.path.basename(p),len(s)); print(s[:900])
