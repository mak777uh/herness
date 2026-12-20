"""T-595 read-only evidence: six bounded commands; temp dir outside shared temp alias."""
from pathlib import Path
import os,subprocess,sys,json,hashlib
r=Path(r'C:\111\herness'); ev=r/'lab/tasks/T-595-evidence'; py=sys.executable
env=os.environ.copy();physical=(ev/'temp-physical').resolve();physical.mkdir(exist_ok=True);env['TEMP']=str(physical);env['TMP']=str(physical)
suite=['tests.test_agentview_task','tests.test_av_r3_pass','tests.test_agent_view_grid','tests.test_agent_view_ledger','tests.test_agent_view_identity']
exe=['tools/av_r3_pass.py','tools/av_ledger_demo.py','tools/av_token_cost.py','tools/av_event_invalidation_demo.py']
cmds=[('core-units', [py,'-B','-m','unittest',*suite]), ('identity-metrics',[py,'-B','-m','unittest','tests.test_agent_view_identity']),('r3-pass',[py,'-B','tools/av_r3_pass.py']),('ledger-demo',[py,'-B','tools/av_ledger_demo.py']),('token-demo',[py,'-B','tools/av_token_cost.py']),('event-demo',[py,'-B','tools/av_event_invalidation_demo.py'])]
summary={}
for name,cmd in cmds:
 x=subprocess.run(cmd,cwd=r,env=env,capture_output=True,timeout=45)
 stdout=x.stdout.decode('utf-8',errors='replace');stderr=x.stderr.decode('utf-8',errors='replace')
 (ev/(name+'.out.log')).write_text(stdout,encoding='utf8');(ev/(name+'.err.log')).write_text(stderr,encoding='utf8')
 summary[name]={'rc':x.returncode,'cmd':cmd,'stderr_bytes':len(x.stderr)}
 print(name,'rc',x.returncode,stdout[-380:] if name.endswith('units') or name=='identity-metrics' else stderr[-250:]);print('err bytes',len(x.stderr))
(ev/'replay-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
