"""T-613 replay starts fresh on initial snapshot; explicit previous only used for live deltas."""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_screen_shell_mock.py');s=p.read_text(encoding='utf8')
a="    state=copy.deepcopy(previous) if previous is not None else {}\n";assert s.count(a)==1
s=s.replace(a,"    replay_baseline=copy.deepcopy(previous) if previous is not None else {}\n")
a="        state=_apply(state,tick['events'],tick['complete'])";assert s.count(a)==1
s=s.replace(a,"        if tick.get('initial_snapshot'):replay_baseline={}\n        replay_baseline=_apply(replay_baseline,tick['events'],tick['complete'])")
a="'screen':dict(sorted(state.items()))";assert s.count(a)==1;s=s.replace(a,"'screen':dict(sorted(replay_baseline.items()))")
p.write_text(s,encoding='utf8');print('fold/replay finalized')
