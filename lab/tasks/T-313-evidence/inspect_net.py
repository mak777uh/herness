from pathlib import Path
import json
s=Path(r'C:\111\herness\core-rs\src\loopmod.rs').read_text(encoding='utf-8').splitlines()
print('--- tool_authority')
for i,l in enumerate(s,1):
    if 'fn tool_authority' in l:
        print('\n'.join(f'{j+1}: {s[j]}' for j in range(i-1, min(i+45,len(s)))))
print('--- policy net')
p=json.loads(Path(r'C:\111\herness\lab\tools\policy.json').read_text(encoding='utf-8'))
print(json.dumps(p,ensure_ascii=False)[:4000])
