"""T-595 docs validation: links, readable plain summary, exact captured command results."""
from pathlib import Path
import json,re
r=Path(r'C:\111\herness');ev=r/'lab/tasks/T-595-evidence'; doc=r/'docs/nexus/AV-R3-STATUS-ONEPAGER-RU.md'
s=doc.read_text(encoding='utf8'); links=re.findall(r'\]\(([^)]+)\)',s)
assert links and all(not re.match(r'\w+:',x) and (doc.parent/x).is_file() for x in links),links
commands=re.findall(r'^\| [1-6] \| `([^`]+)` \|',s,re.M); assert len(commands)==6 and len(set(commands))==6,commands
data=json.loads((ev/'green-replay-summary.json').read_text(encoding='utf8')); assert all(x['rc']==0 for x in data.values())
for x in ('identity-14','grid-13','ledger-17','task-23','r3pass-10'): assert 'OK' in data[x]['summary'],x
for phrase in ['PARTIAL','SYNTHETIC_ONLY','OCR_UNAVAILABLE','REGDB_E_CLASSNOTREG','16/16','20 выдуманных','0.5','0.0','3885','3857','100% реалистичности','бенчмарк не запускался']:
 assert phrase in s or ' '.join(phrase.split()) in ' '.join(s.split()),phrase
print(json.dumps({'doc':doc.relative_to(r).as_posix(),'relative_link_targets':links,'exactly_six_commands':commands,'links_exist':True,
 'command_results':{k:v['rc'] for k,v in data.items()},'scope':'docs/link/command output checks and existing-unit replay only, not a live UIA benchmark'},ensure_ascii=False,indent=2))
