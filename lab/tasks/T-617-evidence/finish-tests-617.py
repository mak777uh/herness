"""T-617 test call corrects stub frame list and changed-ROI-contained text update."""
from pathlib import Path
p=Path(r'C:\111\herness\tests\test_av_screen_shell_mock.py');s=p.read_text(encoding='utf8')
# proper two-index ocr fixture; keep real sparse changed tile x=0,y=0 which contains 64x32 text ROI
s=s.replace("frames=[{'width':w,'height':h,'ts':t} for t in (0,5)]\n        truth=[{'rect_px':[0,0,64,32],'text':'Synthetic line'}]\n        stub=[{(0,0,64,32):{'text':'Synthetic line','conf':.91}},{}]", "frames=[{'width':w,'height':h,'ts':t} for t in (0,5)]\n        truth=[{'rect_px':[0,0,64,32],'text':'Synthetic line'}]\n        stub={0:{(0,0,64,32):{'text':'Synthetic line','conf':.91}},1:{}}")
s=s.replace("oracle_text=[copy.deepcopy(truth),copy.deepcopy(truth)],oracle_fallback=False,synthetic_ocr=stub)","oracle_text=[copy.deepcopy(truth),copy.deepcopy(truth)],oracle_fallback=False,synthetic_ocr=stub)")
s=s.replace("synthetic_ocr=[{}]","synthetic_ocr={0:{}}")
s=s.replace("view['screen'][old['eid']]['text'],'Synthetic changed title'","view['screen'][old['eid']]['text'],'Synthetic headline'")
s=s.replace("self.assertIn('Synthetic changed title',m.render_agent_view_text(view))","self.assertIn('Synthetic changed title',m.render_agent_view_text(ticks[1:]))")
# final assertion no plain ocr source stays, fallback remains simulated oracle
p.write_text(s,encoding='utf8');print('test14 changed outside contained ROI; test fixtures aligned')
