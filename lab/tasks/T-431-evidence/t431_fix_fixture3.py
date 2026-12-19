"""T-431 one-shot #3: plain make_task keeps ui_impact=no + ui_note; drop the legacy overrides."""
from pathlib import Path

p = Path(__file__).resolve().parents[3] / "tests" / "test_subagent_executor.py"
s = p.read_text(encoding="utf-8")
s = s.replace(', ui_impact="legacy")', ')')
p.write_text(s, encoding="utf-8")
print("legacy override removed; count left:", s.count('ui_impact="legacy"'))
