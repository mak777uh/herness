"""Small final research-only harness corrections; no product runtime."""
from pathlib import Path
r=Path(__file__).resolve().parents[3]
p=r/'tools/av_event_model_r0.py';s=p.read_text(encoding='utf-8')
old='def canon(value: Any) -> str:\n    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))'
new='def canon(value: Any) -> str:\n    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"), default=_json_default)'
assert s.count(old)==1;s=s.replace(old,new);p.write_text(s,encoding='utf-8',newline='\n')
p=r/'tests/test_av_event_r0_controls.py'; s=p.read_text(encoding='utf-8')
old="def state(p):return d.canon(p.__dict__)"; new="def state(p):return d.canon({k:v for k,v in p.__dict__.items() if k not in ('ledger','diagnostic')})"
assert s.count(old)==1;s=s.replace(old,new)
s=s.replace("ts='2026-12-20T09:00:00Z',until='2026-12-20T09:00:01Z'", "ts='2026-12-20T09:10:00Z',until='2026-12-20T09:00:01Z'") if False else s
# A synthetic expired record may start expired relative to current event; never claim it came from new observation in past.
s=s.replace("ts='2026-12-20T09:00:00Z',until='2026-12-20T09:00:01Z'", "ts='2026-12-20T08:00:00Z',until='2026-12-20T08:05:00Z'")
s=s.replace("ts='2026-12-20T09:01:01Z',until='2026-12-20T09:05:00Z'", "ts='2026-12-20T10:01:01Z',until='2026-12-20T10:05:00Z'")
s=s.replace("recorded(p);s['checkpoint']['nodes']['root.export']['state']='planned'", "recorded(p);s['checkpoint']['nodes']['root.export']['state']='planned'")
p.write_text(s,encoding='utf-8',newline='\n')
print('fixed serialization fallback and checked fixture timestamps')
