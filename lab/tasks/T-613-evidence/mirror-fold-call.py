"""T-613: reducer pure (previous explicit state starts given state), full-history replay is a separate bounded call."""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_screen_shell_mock.py');s=p.read_text(encoding='utf8');s=s.replace('    state={}\n','    state=copy.deepcopy(previous) if previous is not None else {}\n',1);p.write_text(s,encoding='utf8')
t=Path(r'C:\111\herness\tests\test_av_screen_shell_mock.py');s=t.read_text(encoding='utf8');s=s.replace('result=m.apply_event_stream([a,b],previous=None);self.assertEqual','result=m.apply_event_stream([a,b],previous=prior);result2=m.apply_event_stream([a,b],previous=None);self.assertEqual');t.write_text(s,encoding='utf8')
