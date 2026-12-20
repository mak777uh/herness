"""T-653 concise diagnostics: which negative helper assertion did not raise and exception trace.
No changes to implementations or evidence; pure helper import/tests only.
"""
from pathlib import Path
import sys,unittest,io,copy,json
r=Path(r'C:\111\herness');sys.path.insert(0,str(r));from tools import av_shell_smoke as s
raw=json.loads((r/'lab/tasks/T-631-evidence/run/action-report.json').read_text(encoding='utf8'))
for i,q in enumerate([{'verdict':'UNKNOWN','confirmed':True},{'verdict':'CONFIRMED','confirmed':False},{'verdict':'CONFIRMED','confirmed':True},{}]):
    a=copy.deepcopy(raw)
    if q:a['verdict']['verdict']=q['verdict'];a['verdict']['confirmed']=q['confirmed']
    else:del a['verdict']['verdict']
    try:print('action mutation',i,s.validate_contract(a,'action'))
    except Exception as ex:print('action rejected',i,type(ex).__name__,str(ex))
suite=unittest.defaultTestLoader.loadTestsFromName('tests.test_av_shell_smoke');buf=io.StringIO();unittest.TextTestRunner(stream=buf,verbosity=1).run(suite);print('total run ok?',buf.getvalue().splitlines()[-4:])
b=json.loads((r/'lab/tasks/T-635-evidence/run/task-report.json').read_text(encoding='utf8'))
for change,where in [('first',lambda w: w.__setitem__('changed',True)),('second',lambda w: w.__setitem__('changed',True))]:
    k=copy.deepcopy(b);func=where;k['frames'][0 if change=='first' else 1]['changed']=True
    try:print('t635',change,s.validate_contract(k,'task'))
    except Exception as ex:print('t635',change,'FAIL',type(ex).__name__,str(ex))
print('result lines',unittest.TextTestRunner(verbosity=2).run(suite).testsRun)
print('confirmed outer field',raw['verdict'])
