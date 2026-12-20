"""T-620 final bounded test corrections: disabled flag explicit; role retained verbatim incl spaces."""
from pathlib import Path
p=Path(r'C:\111\herness\tests\test_av_screen_terminal.py');s=p.read_text(encoding='utf8')
s=s.replace("item('y','[] dup',role='button enabled')", "item('y','[] dup',role='button enabled',enabled=False)")
s=s.replace("self.assertIn('[name] @(16,56) input — Name: Ada',txt)", "self.assertIn('[name] @(16,56) input enabled — Name: Ada',txt)")
p.write_text(s,encoding='utf8')
