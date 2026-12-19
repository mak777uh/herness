import re
s=open(r'C:\111\herness\core\web_search_r0.py',encoding='utf-8').read()
print('len',len(s))
for m in re.finditer(r'^def ([a-zA-Z_][a-zA-Z0-9_]*)\(',s,re.M):
    name=m.group(1)
    if any(k in name.lower() for k in ('inject','rank','extract','strip','clean','untrusted','block','filter','classif')): print(name, s[m.start():m.start()+160].split('\n')[0][:150])
print('injection_rank_extract' in s, 'injection' in s.lower())
