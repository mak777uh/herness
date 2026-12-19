s=open(r'C:\111\herness\triad\variants.py',encoding='utf-8').read().split('\n')
for i,x in enumerate(s):
    if 'class VariantResult' in x or 'class FakeWeb' in x or 'def fetch' in x or 'class FakeResponse' in x:
        for j in range(i,min(i+22,len(s))): print(j+1, s[j][:160])
        print('---')
i=[k for k,x in enumerate(s) if x.startswith('def w_injection_rank_extract')][0]
for j in range(i,i+80): print(j+1, s[j][:170])
