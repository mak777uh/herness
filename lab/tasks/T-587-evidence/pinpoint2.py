import sys,traceback,json
sys.path.insert(0,r'C:\111\herness')
sys.path.insert(0,r'C:\111\herness\tools')
import av_event_invalidation_demo as d
from tests.test_av_event_invalidation import model,fact,ev,changed,snapshot
p=model()
print('nodes init',p.nodes)
print('down',p.downstream('artifact.sha256'))
try:
    changed(p);print('changed nodes',p.nodes,'last',p.last,'ledger',p.ledger.to_dict())
    s=snapshot(p);print('cp',s['checkpoint']['journal_revision'],s['checkpoint']['ledger']['revision'],s['checkpoint']['nodes']==p.nodes)
    print('ledger restore',d.TaskLedger.from_dict(s['checkpoint']['ledger']).to_dict()==s['checkpoint']['ledger'])
except Exception as ex:traceback.print_exc()
