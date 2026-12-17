from pathlib import Path
s=Path(r'C:\111\herness\core-rs\src\loopmod.rs').read_text(encoding='utf-8').splitlines()
print('--- read handler 1114-1250')
print('\n'.join(f'{i+1}: {s[i]}' for i in range(1114,1250)))
print('--- constants / caps')
for i,l in enumerate(s,1):
    if any(k in l for k in ['MAX_FILE','MAX_MATCHES','MAX_LINES','OUTPUT_BYTES','MAX_DEPTH','MAX_FILES','MAX_OPEN','SCAN_MAX','SCAN_','MAX_BYTES','MAX_BYTES_READ','LIST_LIMIT']):
        print(i,l[:200])
