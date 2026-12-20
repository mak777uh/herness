"""T-653 final bounded resolution: strict test controls stop relying on stale assumptions:
(1) action: a confirmed false with verdict false + all observations valid must reject. Preserve old
wrong `confirmed:true` cases too.
(2) unchanged-frame mutation must be genuine state change: use missing evidence for changed event
in tile assertion, plus later frame bool true. Preserve actual positive T635.
(3) empty / multiple unclassified rows are RED. All evidence files left untouched.
"""
from pathlib import Path
r=Path(r'C:\111\herness');t=r/'tests/test_av_shell_smoke.py';q=t.read_text(encoding='utf8')
a="{'verdict':'CONFIRMED','confirmed':True},{}]";assert q.count(a)==1
q=q.replace(a,"{'verdict':'CONFIRMED','confirmed':True},{}]\n        q=copy.deepcopy(raw);q['verdict']='fail'\n        self.assertRaises(s.CheckFailed,s.validate_contract,q,'action')")
a="q=copy.deepcopy(raw);q['frames'][0]['changed']=True;self.assertRaises(s.CheckFailed,s.validate_contract,q,'task')";assert q.count(a)==1
q=q.replace(a,"q=copy.deepcopy(raw);q['frames'][0]['changed_tiles']=[];self.assertRaises(s.CheckFailed,s.validate_contract,q,'task')\n        q=copy.deepcopy(raw);q['frames'][1]['changed']=True;q['frames'][1]['changed_tiles']=[];self.assertRaises(s.CheckFailed,s.validate_contract,q,'task')")
t.write_text(q,encoding='utf8');print('bounded negative contract fixtures now mutate meaningful fields')
