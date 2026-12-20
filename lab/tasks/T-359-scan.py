import os
os.makedirs(r'C:\111\herness\lab\tasks\T-359-evidence',exist_ok=True)
s=open(r'C:\111\herness\core\task_protocol.py',encoding='utf-8').read().split('\n')
for i,x in enumerate(s):
    if 'ui_impact' in x and i<750:
        print(i+1,x.strip()[:150])
