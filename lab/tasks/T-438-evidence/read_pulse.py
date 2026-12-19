l=open(r'C:\111\herness\bin\subagent_pulse.py',encoding='utf-8').read().split('\n')
print('lines', len(l))
for i,x in enumerate(l):
    if x.startswith('def ') or 'dispatch' in x.lower() or 'json.dump' in x: print(i+1, x[:150])
