"""Exact structural analysis of captured stdout. No network, desktop, or writes."""
import hashlib
from pathlib import Path
p = Path(__file__).parent
b = p.joinpath('child.stdout.bin').read_bytes()
e = p.joinpath('child.stderr.bin').read_bytes()
assert len(b) == 488 and not e
print('sha256', hashlib.sha256(b).hexdigest())
print('first/last bytes', b[:12].hex(' '), b[-16:].hex(' '))
for end in [44,45,64,80,81,90,91,92,93,95,488]:
    try:
        s = b[:end].decode('utf8'); t = 'valid-utf8'
    except UnicodeError:
        s = b[:end].decode('utf8', errors='replace'); t = 'lossy'
    print(end, t, repr(s[-36:]))
for start in [80,81,90,91,92,93,96,156]:
    s = b[start:].decode('utf-16le', errors='replace')
    print(start, repr(s[:76]))
print('byte map 0..95:')
print(b[:96].hex(' '))
print('NUL count', b.count(0), 'first NUL', b.find(b'\0'))
print('hex end',b[-14:].hex(' '))
try:
    b.decode('utf8'); print('strict utf8 yes')
except UnicodeDecodeError as err:
    print('strict utf8 no',err.start,err.end,err.reason,hex(b[err.start]),repr(b[:err.start].decode('utf8')))
print('utf8 lossy text from 32 to 130:',repr(b.decode('utf8',errors='replace')[32:130]))
print('all NUL positions',[i for i,x in enumerate(b) if x==0])
print('utf16 offset 80 end',repr(b[80:].decode('utf-16le',errors='replace')[-57:]))
print('utf16 offset 94 phrase',repr(b[94:].decode('utf-16le',errors='replace')[:130]))
