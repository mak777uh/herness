from pathlib import Path
p=Path(__file__).resolve().parents[3]/'tools/av_event_model_r0.py';s=p.read_text(encoding='utf-8')
assert 'digest(canon(' not in s
s=s.replace('digest(_body(cp))','digest(cp)')  # actual body helper below
s=s.replace('digest(canon(value).encode("utf-8"))','digest(canon(value).encode("utf-8"))')
# It calls canon on dict. Rename to avoid conflict with module imported helper? no imported canon.
print([l for l in s.splitlines() if 'digest(' in l or 'def _body' in l])
p.write_text(s,encoding='utf-8',newline='\n')
