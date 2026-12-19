s=open(r'C:\111\herness\triad\variants.py',encoding='utf-8').read().split('\n')
i=[k for k,x in enumerate(s) if x.startswith('def injection_hits')][0]
for j in range(i,i+28): print(j+1, s[j][:170])
i=[k for k,x in enumerate(s) if x.startswith('def w_direct_http_extract')][0]
print('--- direct')
for j in range(i,i+45): print(j+1, s[j][:170])
