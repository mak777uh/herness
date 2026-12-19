"""T-431 one-shot: fix ui_note fixture in tests/test_subagent_executor.py (STUCK_GUARD workaround)."""
from pathlib import Path

p = Path(__file__).resolve().parents[3] / "tests" / "test_subagent_executor.py"
s = p.read_text(encoding="utf-8")
a = '        ui_note="no shell UI change (T-431 fixture)" if ui_impact in ("yes", "no") else None,'
b = '        ui_note=("no shell UI change (T-431 fixture)" if ui_impact == "no" else ("visual UI change (T-431 fixture)" if ui_impact == "yes" else None)),'
if a in s:
    p.write_text(s.replace(a, b), encoding="utf-8")
    print("patched fixture")
else:
    print("already patched" if b in s else "PATTERN MISSING")
