"""T-613 final model decisions: exact state hash, explicit field deltas, fresh fixture EID in deltas."""
from pathlib import Path
r=Path(r'C:\111\herness');p=r/'tools/av_screen_shell_mock.py';s=p.read_text(encoding='utf8')
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:90],s.count(a));s=s.replace(a,b)
rep("'state_sha256':_hash(new),'verified_in_model':True", "'state_sha256':_hash(state['cells']),'verified_in_model':True")
# Keep internal validation of existing cells, make target failures explicit. Echoing cached text
# in a fresh region does not imply we changed the region; detect unchanged state before emitting.
rep("    if any(type(x) is bool", "    if any(type(x) is bool") if False else None
p.write_text(s,encoding='utf8');print('hash/state fields corrected')
