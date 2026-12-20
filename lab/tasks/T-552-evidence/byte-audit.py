"""Analyze the real child stdout bytes; offline, no network or GUI."""
import hashlib, json, struct
from pathlib import Path
base = Path(__file__).parent
raw = (base / 'child.stdout.bin').read_bytes()
err = (base / 'child.stderr.bin').read_bytes()
assert len(raw) == 488 and len(err) == 0
meta = (base / 'child.meta.txt').read_text(encoding='utf-8')
assert 'stdout_len=488' in meta and 'stderr_len=0' in meta
prefix = raw[:80].decode('utf-8', errors='strict')
assert prefix.endswith('не снялись: ')
assert raw.count(0) > 0 and raw[0:2] != bytes.fromhex('fffe') and raw[0:2] != bytes.fromhex('feff')
next_cp = raw[93:].decode('utf-16le', errors='replace')
assert next_cp.startswith(' \r\n\r\nКод ошибки: Wsl/E_ACCESSDENIED')
assert '\ufffd' not in next_cp and next_cp.count('\r\n') == 4
# A unit start aligned at 80 recovers U+043E at start but has a damaged initial word: its next codepoints
# are о, с, т, у, п, е, .; a full 'Доступ' would require a recovered 'Д' which the input does not contain.
u80 = raw[80:].decode('utf16le',errors='strict')
assert u80[:6] == 'оступе' and u80[6] == '.'
assert u80.count('\u0a0d') == 4 and u80.count('\u0d00') == 4
unfounded = []
for name in ['utf-8', 'cp1251', 'cp866', 'cp437', 'gbk']:
    s = raw[80:].decode(name, errors='replace')
    unfounded.append({'encoding': name, 'replacement_chars': s.count('\ufffd'),
      'cyrillic_letters': sum(0x410 <= ord(ch) <= 0x44F or ch in 'Ёё' for ch in s)})
tail90 = raw[90:].decode('utf16le', errors='replace')
assert '\ufffd' not in tail90 and 'Код ошибки: Wsl/E_ACCESSDENIED' in tail90
assert tail90.count('\u0a0d') == 4
assert 'е. ' in tail90
out = {
 'raw_file_sha256': hashlib.sha256(raw).hexdigest(), 'stderr_sha256': hashlib.sha256(err).hexdigest(),
 'stdout_bytes': len(raw), 'stderr_bytes': len(err), 'meta': meta.strip().splitlines(),
 'known_valid_utf8_prefix': {'offset': 0, 'length': 80, 'text': prefix},
 'transition_header_hex': raw[80:94].hex(' '),
 'naive_parity_probes': {'utf16le_offset_80_start': u80[:18],
     'utf16le_offset_90_start': tail90[:72], 'U_0A0D_count': tail90.count('\u0a0d')},
 'at_offset_93_utf16le': {'prefix_hex': raw[93:99].hex(' '),
     'text_prefix': next_cp[:125], 'U_FFFD': next_cp.count('\ufffd')},
 'non_utf16_probe_scores': unfounded,
 'findings': ['Raw stream is invalid as strict UTF-8; stdout carries both content; stderr is empty.',
     'After the UTF-8 prefix the alignment changes: byte 80 is low byte 0x043E; byte 91 is high 0x04.',
     'A UTF-16LE phrase cannot be safely recovered from the damaged start without inventing characters.',
     'Replacement keeps the UTF-8 prefix and flags the WSL excerpt as undecodable; no offset/encoding guess claims recovery.'],
}
(base/'byte-audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('len',len(raw),'valid utf8 prefix 80 bytes:',prefix)
print('U+043E/next bytes:',raw[80:94].hex(' '))
print('from byte 93 text prefix:',repr(next_cp[:125]))
print('offset 80 repaired sequence:',repr(u80[:11]),'from 90:',repr(tail90[:34]))
for r in unfounded: print(r)
