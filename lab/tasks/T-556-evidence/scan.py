import os
print('docs/nexus:')
for f in os.listdir(r'C:\111\herness\docs\nexus'):
    print(' ', f, os.path.getsize(os.path.join(r'C:\111\herness\docs\nexus', f)))
p=r'C:\111\herness\docs\nexus\AUDIT-01.md'
s=open(p,encoding='utf-8').read(); print('=== AUDIT-01 len', len(s)); print(s[:1800])
for root in ('docs','lab/reports'):
    for dp,dn,fn in os.walk(os.path.join(r'C:\111\herness', root)):
        for f in fn:
            if ('553' in f or '554' in f or 'NEXUS' in f or 'nexus' in f or 'EVIDENCE' in f.upper()) and f.endswith(('.md','.json','.py')):
                print('ref', os.path.join(root,f).replace('\\','/'))
