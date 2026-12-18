import json, subprocess
from pathlib import Path
R=Path(r'C:\111\herness')
b=json.loads((R/'lab/tasks/board.json').read_text(encoding='utf-8'))
for t in b['tasks']:
    if t['id']=='T-335':
        print(json.dumps(t,ensure_ascii=False,indent=1))
print('--- log')
print(subprocess.check_output(['git','log','-5','--oneline'],cwd=R,text=True))
for p in [R/'lab/tasks/T-295-result.json',R/'lab/reports']:
    pass
for p in sorted((R/'lab/reports').glob('*295*'))+sorted((R/'lab/reports').glob('*T-295*')):
    print('report',p.name)
