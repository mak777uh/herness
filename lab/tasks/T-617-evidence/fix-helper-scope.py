"""T-617 type adapters only: _bbox accepts either synthetic entry or tuple rect for coverage check."""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_shell_mock_pipeline.py');s=p.read_text(encoding='utf8');a="    r=_r(txt['rect_px'])\n    return r[0]>=area[0]";assert s.count(a)==1;s=s.replace(a,"    if isinstance(txt,Mapping):txt=_r(txt['rect_px'])\n    r=_r(txt)\n    return r[0]>=area[0]");p.write_text(s,encoding='utf8')
t=Path(r'C:\111\herness\tests\test_av_screen_shell_mock.py');q=t.read_text(encoding='utf8');q=q.replace("self.assertIn('NOT live desktop or UIA evidence',text)","self.assertIn('NOT live OCR, desktop or UIA evidence',text)");t.write_text(q,encoding='utf8');print('synthetic ROI coverage helper corrected')
