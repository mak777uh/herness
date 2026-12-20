"""Check demo imports and one constructor call for an offline helper issue; no actual UI."""
import sys, traceback
sys.path.insert(0, r'C:\111\herness')
sys.path.insert(0, r'C:\111\herness\tools')
from tests.test_av_event_invalidation import model,ev,fact
import av_event_invalidation_demo as d
try:
    p=model()
    print(type(p),p.nodes,p.dependencies)
    print([f for f in p.checkpoint('2026-12-20T10:00:03Z')])
except Exception:
    traceback.print_exc(limit=5)
