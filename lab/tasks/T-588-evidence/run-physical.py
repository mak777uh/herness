"""Check R3 positive command with no Windows path aliasing in TEMP; no repository mutations."""
from pathlib import Path
import os, subprocess, sys, json
repo=Path(r'C:\111\herness'); ev=repo/'lab/tasks/T-588-evidence'
d=(ev/'temp-physical').resolve(); d.mkdir(exist_ok=True)
env=os.environ.copy(); env['TEMP']=str(d); env['TMP']=str(d)
r=subprocess.run([sys.executable,'-B','tools/av_r3_pass.py'],cwd=repo,env=env,capture_output=True,text=True,encoding='utf-8')
(ev/'positive-physical.log').write_text(r.stdout,encoding='utf-8');(ev/'positive-physical.err').write_text(r.stderr,encoding='utf-8')
print('rc',r.returncode)
try:
    o=json.loads(r.stdout);print('verdict',o['verdict'],'gate',o['finish_gate_verdict'],'receipt',o['verify_goal_verdict'],'held',o['held']);print('gate failed',[(x.get('requirement_id'),x.get('state'),x.get('actual'),x.get('expected')) for x in o['gate_receipt']['checks'] if x.get('state')!='verified']);print('artifact',o['artifact']['path'])
except Exception as e:print(repr(e),r.stderr[:500])
