"""T-431 one-shot #2: drop ui_note= kwarg from legacy-fixture make_task calls."""
from pathlib import Path

p = Path(__file__).resolve().parents[3] / "tests" / "test_subagent_executor.py"
s = p.read_text(encoding="utf-8")
n = s.count(', ui_impact="legacy", ui_note=None)')
s = s.replace(', ui_impact="legacy", ui_note=None)', ', ui_impact="legacy")')
p.write_text(s, encoding="utf-8")
print("replaced", n)
