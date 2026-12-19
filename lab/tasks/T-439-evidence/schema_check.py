import sys,json
sys.path.insert(0, r'C:\111\herness')
import core.task_protocol as tp
print('SCHEMA', tp.SCHEMA)
print([x for x in dir(tp) if 'SCHEMA' in x.upper()][:6])
b=json.load(open(r'C:\111\herness\lab\tasks\board.json',encoding='utf-8'))
print('board schema', b.get('schema'))
print('sample claimed keys:', [t.get('id') for t in b['tasks'] if t.get('status')=='open'][:5])
t=[x for x in b['tasks'] if x.get('status')=='open'][0]
print('open keys', list(t.keys()))
