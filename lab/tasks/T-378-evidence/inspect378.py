import json,sys
b=json.load(open(r'C:\111\herness\lab\tasks\board.json',encoding='utf-8'))
t=[x for x in b['tasks'] if x.get('id')=='T-378'][0]
print('agent_impact:', t.get('agent_impact'), 'created:', t.get('created_at'))
l=open(r'C:\111\herness\core\task_protocol.py',encoding='utf-8').read().split('\n')
for i in range(990,1010): print(i+1,l[i][:140])
