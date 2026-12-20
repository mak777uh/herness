l=open(r'C:\111\herness\README.md',encoding='utf-8').read().split('\n')
print('lines', len(l))
for i in range(195,len(l)): print(i+1,l[i][:400])
