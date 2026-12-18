import json
from pathlib import Path
R=Path(r'C:\111\herness'); LAB=Path(r'C:\111\herness-lab')
for p in sorted((LAB/'reports').glob('*070739*')):
    print('===',p.name); print(p.read_text(encoding='utf-8')[:3500])
base=LAB/'results/E2E-PERIODIC/20261218-070739'
print('=== result rows')
d=json.loads((base/'result.json').read_text(encoding='utf-8'))
for r in d.get('rows',[]):
    print(r.get('index'), r.get('question_id'), r.get('verdict'), r.get('kind'), r.get('calls'), repr(r.get('user_message'))[:220], 'raw=',repr(r.get('answer'))[:60])
print('=== user-message.json'); print((base/'user-message.json').read_text(encoding='utf-8')[:1500])
print('=== room_ui lines 820-910')
s=(R/'bin/room_ui.py').read_text(encoding='utf-8').splitlines()
for i in range(819,min(910,len(s))): print(f'{i+1}: {s[i]}')
