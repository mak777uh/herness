import sys,ast
sys.path.insert(0,r'C:\111\herness')
from tests.test_agent_view_identity import ent
from core import agent_view_identity as ident
old=ent('old','aidB',0)
src=open(r'C:\111\herness\tests\test_agent_view_identity.py',encoding='utf8').read()
f=[n for n in ast.walk(ast.parse(src)) if isinstance(n,ast.FunctionDef) and n.name.startswith('test_12')][0]
lines=src.splitlines()
code='\n'.join(line[8:] for line in lines[103:109])
print(code)
exec(code,globals())
print(near,near2,ident.assoc_cost(old['sig'],near),ident.assoc_cost(old['sig'],near2))
print(ident.associate([old],[{'key':0,'sig':near},{'key':1,'sig':near2}],1,threshold=.75))
