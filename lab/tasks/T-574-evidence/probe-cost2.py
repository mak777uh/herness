from tests.test_agent_view_identity import ent
from core.agent_view_identity import  associate,assoc_cost
old=ent('old','aidB',0)
x=dict(old['sig'],aid='aidOther',rect=[0,0,11,10])
print(x,assoc_cost(old['sig'],x)); print(associate([old],[{'key':0,'sig':x}],1,threshold=.75))
