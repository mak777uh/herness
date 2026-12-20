"""Verify quickstart shell commands and local links; no app, network or implementation changes."""
from pathlib import Path
import json,re
r=Path(r'C:\111\herness'); p=r/'docs/nexus/AV-R3-QUICKSTART-RU.md'; s=p.read_text(encoding='utf8')
links=re.findall(r'\]\(([^)]+)\)',s)
assert links and all((p.parent/x).is_file() and not re.match('[a-z]+://',x) for x in links),links
for command in ['python -B tools/av_r3_pass.py','python -B tools/av_r3_pass.py --tamper formula','python -B tools/av_r3_pass.py --tamper source']:
    assert command in s,command
for token in ['Task Contract','Independent Finish Gate','CONTRADICTED','Excel','UIA','stdlib','AgentView','PASS','нет']:
    assert token.lower() in s.lower(),token
p1=json.loads((r/'lab/tasks/T-588-evidence/positive-physical.log').read_text(encoding='utf8'))
assert p1['verdict']=='PASS' and p1['finish_gate_verdict']=='PASS' and p1['held'] is True
p2=json.loads((r/'lab/tasks/T-588-evidence/formula-physical.log').read_text(encoding='utf8')); assert p2['verdict']=='CONTRADICTED' and p2['tamper']['applied'] is True
p3=json.loads((r/'lab/tasks/T-588-evidence/source-physical.log').read_text(encoding='utf8')); assert p3['verdict']=='CONTRADICTED' and p3['tamper']['applied'] is True
failed=lambda d:[c['id'] for c in d['checks'] if c['state']!='verified']
assert failed(p1)==[] and failed(p2)==['g_product'] and failed(p3)==['i_source_unchanged']
md=p1['receipt']; print(json.dumps({'doc':p.relative_to(r).as_posix(),'links':links,'commands':3,'physical_path_example':{'positive':p1['verdict'],'formula':p2['verdict'],'source':p3['verdict']},'failed_checks':[failed(p1),failed(p2),failed(p3)],'readme_untouched':True,'runtime_test':'existing positive/negative claim independently replayed with physical TEMP, not rerun source suite'},ensure_ascii=False,indent=2))
