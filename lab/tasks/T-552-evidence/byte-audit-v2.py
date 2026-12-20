"""Audit actual 488-byte child stdout. No desktop/network access."""
import hashlib, json, unicodedata
from pathlib import Path
base = Path(__file__).parent
raw = base.joinpath('child.stdout.bin').read_bytes()
err = base.joinpath('child.stderr.bin').read_bytes()
meta = base.joinpath('child.meta.txt').read_text(encoding='utf-8')
assert len(raw) == 488 and len(err) == 0
assert 'stdout_len=488' in meta and 'stderr_len=0' in meta
# Prefix is not a decodable source stream in isolation; show where the first invalid UTF-8 region appears.
valid = 0
while True:
    try:
        raw[:valid + 1].decode('utf-8', errors='strict')
    except UnicodeDecodeError:
        break
    valid += 1
print('raw size',len(raw),'strict-utf8 bytes',valid)
s = raw.decode('utf-8', errors='replace')
print('full replacement count',s.count('\ufffd'))
print('raw head repr',repr(raw[:120]))
print('replacement locations',[(i,hex(ord(c))) for i,c in enumerate(s[:220]) if c == '\ufffd' or (unicodedata.category(c) == 'Cc' and c not in '\t\n')][:25])
print('utf16le offset81 preview',repr(raw[81:].decode('utf-16le',errors='replace')[:190]))
print('utf16le offset93 preview',repr(raw[93:].decode('utf-16le',errors='replace')[:130]))
print('hex 38..106',raw[38:106].hex(' '))
print('cp encodings',[(e,raw[80:].decode(e,errors='replace')[:52]) for e in ('cp1251','cp866','cp437','gbk')])
print('stderr',repr(err),'meta',meta)
print('sha256 stdout',hashlib.sha256(raw).hexdigest())
