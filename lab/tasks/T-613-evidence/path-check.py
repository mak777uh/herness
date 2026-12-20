from pathlib import Path
p=Path(r'C:\111\herness\docs\nexus\AV-SCREEN-SHELL-MOCK-R0.md');s=p.read_text(encoding='utf8');assert s.count('](../tasks/T-613-evidence/')==5;p.write_text(s.replace('](../tasks/T-613-evidence/','](../../lab/tasks/T-613-evidence/'),encoding='utf8');print('five evidence links corrected')
