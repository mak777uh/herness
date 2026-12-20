"""T-613 explicit initial snapshot reset for replay, explicit previous for incremental folds."""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_screen_shell_mock.py');s=p.read_text(encoding='utf8')
a="    state={}\n";assert s.count(a)==1;s=s.replace(a,"    state=copy.deepcopy(previous) if previous is not None else {}\n")
a="    has_prior=copy.deepcopy(state)\n";assert s.count(a)==1;s=s.replace(a,"    has_prior={}\n")
p.write_text(s,encoding='utf8');print('replay seed reset, live prior kept')
