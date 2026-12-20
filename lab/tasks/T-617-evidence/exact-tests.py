"""T-617 minimal test API repair: mock action dictionaries have eid key; oracle_text takes list of layouts."""
from pathlib import Path
p=Path(r'C:\111\herness\tests\test_av_screen_shell_mock.py');s=p.read_text(encoding='utf8')
s=s.replace("sorted(e['eid'] for e in view['screen'].values()),sorted(old_by_text)","sorted(e['eid'] for e in view['screen'].values()),sorted(e['eid'] for e in old_by_text.values())")
s=s.replace("oracle_text=[copy.deepcopy(truth),copy.deepcopy(truth)],oracle_fallback=False","oracle_text=[copy.deepcopy(truth),copy.deepcopy(truth)],oracle_fallback=False")
s=s.replace("m.run_shell_mock(frames,change_masks=[empty,mask],oracle_text=[truth,truth[1:]],","m.run_shell_mock(frames,change_masks=[empty,mask],oracle_text=[truth,truth[1:]],")
s=s.replace("oracle_text=[truth],oracle_fallback=False,synthetic_ocr=[{}]","oracle_text=[truth],oracle_fallback=False,synthetic_ocr=[{}]")
# find actual traceback for remaining by simple run after first fixes
p.write_text(s,encoding='utf8')
