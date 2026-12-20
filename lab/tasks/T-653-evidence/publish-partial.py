"""T-653 honest partial publication: preserve seven real green subprocess logs; own smoke red.
Do not touch existing artifacts, no live work. Only whitelist source/docs/evidence commit.
"""
from pathlib import Path
import hashlib,json,re,subprocess
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-653-evidence';py=r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
log=(e/'smoke.log').read_text(encoding='utf8');helper=(e/'helper-tests.log').read_text(encoding='utf8');assert 'TOTAL 5/15 checks PASS' in log and 'FAILED (failures=2, errors=2)' in helper
a=json.loads((e/'final-audit.json').read_text(encoding='utf8'));assert all(v['ok_line'] and not v['failed_line'] for v in a['modules_log_summary'].values());assert sum(v['ran_declared'] for v in a['modules_log_summary'].values())==98
for d in (r/'docs/nexus/AV-SHELL-SMOKE-R0.md',r/'lab/reports/T-653-shell-smoke.md'):
    broken=[x for x in re.findall(r'\]\(([^)]+)\)',d.read_text(encoding='utf8')) if not (d.parent/x).is_file()];assert not broken,(d,broken)
files=['tools/av_shell_smoke.py','tests/test_av_shell_smoke.py','docs/nexus/AV-SHELL-SMOKE-R0.md','lab/reports/T-653-shell-smoke.md']+[str(p.relative_to(r)).replace('\\','/') for p in [e/'smoke.log',e/'smoke-results.json',e/'smoke-table.txt',e/'helper-tests.log',e/'final-audit.json',*sorted(e.glob('test_*.log'))]];assert len(files)==16,len(files)
g=['git','-C',str(r)];subprocess.check_call(g+['add','--',*files]);subprocess.check_call(g+['commit','-m','WIP T-653 PARTIAL offline smoke prototype: 7 real unittest modules 98 tests OK (rc0); runner final5/15 and helper6pass/2fail/2error; own parser/evidence checks pending, no green console claim','--',*files]);subprocess.check_call(g+['push','origin','HEAD']);commit=subprocess.check_output(g+['rev-parse','--short','HEAD'],text=True).strip();print('commit',commit)
def ev(p,k,rc=None):
 o={'kind':k,'ref':p,'sha256':hashlib.sha256((r/p).read_bytes()).hexdigest()}
 if rc is not None:o['rc']=rc
 return o
res={'verdict':'PARTIAL','commit':commit,'reason':'T-653 bounded read-only smoke prototype delivered, not accepted green console. Actual selected offline unittests in seven modules:13+10+17+16+11+15+16=98 executed OK with rc0,subprocess no skips. Runner aggregates final rc1 5/15; helper tests6 OK2 FAIL2ERROR. Own parse_unittest wrongly rejects OK(skipped=0), evidence T-635 frame range assumed0-based instead original1..5, T-636 checks/count-validation inadequately resolved. Source modules 7 green does not equal smoke acceptance. No live capture/steps, original tests/evidence unchanged.','evidence':[ev('tools/av_shell_smoke.py','file'),ev('lab/tasks/T-653-evidence/smoke.log','command',1),ev('lab/tasks/T-653-evidence/helper-tests.log','test',1),ev('lab/tasks/T-653-evidence/final-audit.json','file'),ev('docs/nexus/AV-SHELL-SMOKE-R0.md','report'),ev('lab/reports/T-653-shell-smoke.md','report')],'limitations':'PARTIAL. Real green tests 98 in seven modules, but smoke table5/15 and helper tests red; no PASS for aggregate runner. Own validator/parsing must be fixed and tested without loosening. Existing artifacts read-only, some original evidence is PARTIAL. Static artifact checks prove no real capture or universal shell correctness; T-649 viewer delta not covered.','agent_impact':'no','agent_note':'не влияет: только офлайн smoke и чтение существующего evidence; GUI, права и системные настройки не изменялись.','ui_evidence':'No live GUI evidence. Seven selected offline test modules and saved evidence schema checks; whole runner not accepted as green.'}
(r/'lab/tasks/T-653-result.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
for cmd in ([py,'-B','bin/subagent_executor.py','--record-result','T-653','--executor','executor-ui','--result','lab/tasks/T-653-result.json'],[py,'-B','bin/task_protocol.py','worklist','lab/tasks/board.json','--write']):
 rc=subprocess.call(cmd,cwd=r)
 if rc:raise SystemExit(rc)
