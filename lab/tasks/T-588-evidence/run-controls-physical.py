"""Fresh controls from physical TEMP and documented observed mismatches; docs-only evidence."""
from pathlib import Path
import os,subprocess,sys,json
r=Path(r'C:\111\herness'); ev=r/'lab/tasks/T-588-evidence'; d=(ev/'temp-physical').resolve()
e=os.environ.copy();e['TEMP']=str(d);e['TMP']=str(d)
for name in ['formula','source']:
    res=subprocess.run([sys.executable,'-B','tools/av_r3_pass.py','--tamper',name],cwd=r,env=e,capture_output=True,text=True,encoding='utf-8')
    (ev/f'{name}-physical.log').write_text(res.stdout,encoding='utf-8')
    dct=json.loads(res.stdout)
    print(name,res.returncode,dct['verdict'],dct['verify_goal_verdict'],[x['id'] for x in dct['checks'] if x['state']!='verified'])
