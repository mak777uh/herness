import json
from pathlib import Path

p = Path(__file__).with_name('mock-bridge.log')
out = []
for line in p.read_text(encoding='utf-8', errors='replace').splitlines():
    try:
        r = json.loads(line)
        r['token'] = '<redacted>'
        out.append(json.dumps(r, ensure_ascii=False))
    except Exception:
        out.append(line.replace('"token": "', '"token": "<redacted>"'))
Path(__file__).with_name('mock-bridge-sanitized.log').write_text('\n'.join(out) + '\n', encoding='utf-8')
print('sanitized', len(out))
