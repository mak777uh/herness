from pathlib import Path
s=Path(r'C:\111\herness\core-rs\src\loopmod.rs').read_text(encoding='utf-8').splitlines()
print('--- 520-620')
print('\n'.join(f'{i+1}: {s[i]}' for i in range(519,620)))
print('--- READ_OUTPUT/MAX_* occurrences')
for i,l in enumerate(s,1):
    if any(k in l for k in ['READ_OUTPUT','MAX_FILE','MAX_MATCHES','MAX_FILES','MAX_DEPTH','LIST_LIMIT']):
        print(i,l[:200])
