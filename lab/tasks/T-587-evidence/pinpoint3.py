import sys
sys.path.insert(0,r"C:\111\herness");sys.path.insert(0,r"C:\111\herness\tools")
import av_event_model_r0 as d
from tests.test_av_event_r0_controls import make,f,e,recorded,state
p=make();p.ingest(e("e0","fact_observed",fact=f("old","a","r0")))
print("ledger",p.ledger.to_dict()); x=p.ingest(e("e1","fact_observed",fact=f("new","a","r1")));print("x",x)
s,q=recorded(p);c=s["checkpoint"];l=d.TaskLedger.from_dict(s["ledger"]).to_dict();
print("flags",[(k, c.get(k)==v) for k,v in [("ledger",l),("nodes",q.nodes),("dependencies",q.dependencies)]],"dig",c["digest"]==d.digest(d._body(c)),"select",q.last_checkpoint_digest,c["digest"],"reves",c["journal_revision"],l["revision"]);print("last",p.last)