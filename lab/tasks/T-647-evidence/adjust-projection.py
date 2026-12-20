"""Use shared T-620 formatter with its declared OCR projection source. Original T-635 OCR
values stay in view state and compatibility mapping applies only to the terminal body.
"""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_shell_view.py');s=p.read_text(encoding='utf8');old="    return {'rev':s['rev'],'elements':{e['eid']:copy.deepcopy(e) for e in s['elements']},'source':source,'complete':s['complete'],'simulated':True,'focus':focused[0] if focused else '-'}";new="    elements={e['eid']:{**copy.deepcopy(e),'source':'ocr_simulated'} for e in s['elements']}\n    return {'rev':s['rev'],'elements':elements,'source':source,'complete':s['complete'],'simulated':True,'focus':focused[0] if focused else '-'}";assert s.count(old)==1;s=s.replace(old,new);p.write_text(s,encoding='utf8');print('source slot mapping limited to terminal representation, retained raw states unchanged')
