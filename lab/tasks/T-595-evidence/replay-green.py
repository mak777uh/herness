"""T-595 public reproducible six commands. TEMP basename includes Temp to fit existing
T-579 test assertion ('Temp' in output path); physical, resolved location avoids aliases."""
from pathlib import Path
import os,subprocess,sys,json,re
r=Path(r'C:\111\herness');ev=r/'lab/tasks/T-595-evidence';py=sys.executable
env=os.environ.copy();physical=(ev/'Temp595').resolve();physical.mkdir(exist_ok=True);env['TEMP']=str(physical);env['TMP']=str(physical)
cmds=[('identity-14',[py,'-B','-m','unittest','tests.test_agent_view_identity']),('grid-13',[py,'-B','-m','unittest','tests.test_agent_view_grid']),('ledger-17',[py,'-B','-m','unittest','tests.test_agent_view_ledger']),('r3pass',[py,'-B','tools/av_r3_pass.py']),('ledger',[py,'-B','tools/av_ledger_demo.py']),('event',[py,'-B','tools/av_event_invalidation_demo.py']),('task-23',[py,'-B','-m','unittest','tests.test_agentview_task']),('r3pass-10',[py,'-B','-m','unittest','tests.test_av_r3_pass'])]
summary={}
for n,c in cmds:
 x=subprocess.run(c,cwd=r,env=env,capture_output=True,timeout=45)
 out=x.stdout.decode('utf8','replace');err=x.stderr.decode('utf8','replace')
 (ev/(n+'.stdout.log')).write_text(out,encoding='utf8');(ev/(n+'.stderr.log')).write_text(err,encoding='utf8')
 # unittest writes diagnostics to stderr, JSON to stdout.
 lines=(err if 'Ran ' in err else out).splitlines()
 brief=[l for l in lines if l.startswith('Ran ') or l in ('OK','FAILED') or re.match(r'^\d+ tests? in ',l)]
 summary[n]={'cmd':c,'rc':x.returncode,'summary':brief}
 print(n,x.returncode,brief)
(ev/'green-replay-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
