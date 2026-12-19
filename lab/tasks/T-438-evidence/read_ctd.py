l=open(r'C:\111\herness\core\task_dispatch.py',encoding='utf-8').read().split('\n')
print('lines', len(l))
for i,x in enumerate(l):
    if 'dispatch.json' in x or x.startswith('def ') or 'remaining_open' in x or 'generated_at' in x: print(i+1, x[:150])
