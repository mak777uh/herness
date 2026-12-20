import sys
sys.path.insert(0, r'C:\111\herness')
from core.agent_view_identity import assoc_cost, associate
from tests.test_agent_view_identity import ent
old=ent('old','aidB',0)
for x in [{'aid':'aidOther','cls':'Button','ct':50000,'nm':'OK','rect':[0,0,11,10],'pkey':'root'}, {'aid':'aidOther','cls':'Button','ct':50000,'nm':'ok','rect':[0,0,11,10],'pkey':'root'}]:
 print(x,assoc_cost(old['sig'],x),associate([old],[{'key':0,'sig':x}],1,threshold=.55))
