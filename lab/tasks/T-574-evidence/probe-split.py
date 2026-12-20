from tests.test_agent_view_identity import ent
from core.agent_view_identity import assoc_cost,associate
old=ent('old','aidB',0)
new={'nm':'DIFFERENT','rect':[0,0,11,10],'aid':'aidB','cls':'Button','ct':50000,'pkey':'root'}
print(old['sig']);print(new);print('cost',assoc_cost(old['sig'],new));print(associate([old],[{'key':0,'sig':new}],1,threshold=.75))
