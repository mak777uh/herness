s=open(r'C:\111\herness\docs\nexus\NEXUS-LANE-R0.md',encoding='utf-8',errors='replace').read()
print('=== LANE len',len(s)); print(s[:1600])
a=open(r'C:\111\herness\docs\nexus\AUDIT-01.md',encoding='utf-8',errors='replace').read()
import re
for kw in ('наблюдено','выведено','доказано','предсказано','TTL','verification_at','необратим'):
    i=a.find(kw); print('AUDIT kw',kw,i, a[max(0,i-150):i+350].replace('\n',' ') if i>=0 else '')
