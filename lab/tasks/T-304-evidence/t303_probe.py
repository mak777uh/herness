import json
from pathlib import Path
p=Path(r'C:\111\herness\lab\reports\AUDIT-3-ARCHITECTURE-20261217.json')
d=json.loads(p.read_text(encoding='utf-8'))
from collections import Counter
for k in ['ideas_register','h_register','prescriptions','d109_ideas','d109_prescriptions','d110_ideas','d111_ideas','d112_ideas','d113_ideas','contradictions','overlaps','claims_to_verify','owner_decisions','preregs']:
    v=d.get(k,[])
    print('===',k,len(v), Counter(str(x.get('disposition','')) for x in v if isinstance(x,dict)))
    if k in ('contradictions','claims_to_verify','owner_decisions','recommended_order','preregs'):
        for x in v[:40]: print(str(x)[:500])
print('verdict',json.dumps(d.get('verdict'),ensure_ascii=False)[:1200])
print('d113_sections',json.dumps(d.get('d113_sections'),ensure_ascii=False)[:1500])
print('d112_sections',json.dumps(d.get('d112_sections'),ensure_ascii=False)[:1200])
