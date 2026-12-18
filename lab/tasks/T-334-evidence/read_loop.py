from pathlib import Path
s=Path(r'C:\111\herness\core-rs\src\loopmod.rs').read_text(encoding='utf-8').splitlines()
for i in range(2699,2875):
    print(f'{i+1}: {s[i]}')
