"""T-653 faithfully record final failed-smoke output and real seven-module green logs.
No implementation edits, no fake table. T-653 runner not accepted as PASS.
"""
from pathlib import Path
import json,hashlib,re
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-653-evidence';full=(e/'smoke.log').read_text(encoding='utf8');assert 'TOTAL 5/15 checks PASS' in full
rows={p.name.replace('.log',''):p for p in e.glob('test_*.log')};tests={}
for k,p in sorted(rows.items()):
    s=p.read_text(encoding='utf8');m=re.search(r'Ran (\d+) tests? in [0-9.]+s',s);tests[k]={'ran_declared':int(m[1]) if m else None,'ok_line':bool(re.search(r'(?m)^OK \(skipped=0\)$',s)) or bool(re.search(r'(?m)^OK$',s)),'failed_line':bool(re.search(r'(?m)^FAILED',s))}
# unittest OK (skipped=0) is valid "no skipped" with OK suffix; distinguish failure patterns.
helper=(e/'helper-tests.log').read_text(encoding='utf8');out={'verdict':'PARTIAL','runner_acceptance':False,'actual_table_tail':'TOTAL 5/15 checks PASS (7 test modules, evidence+keys); NO LIVE RUN','raw_table_sha256':hashlib.sha256(full.encode('utf8')).hexdigest(),'modules_log_summary':tests,'helper_log_has_failures':'FAILED' in helper,'known_bugs_of_own_smoke':['parse_unittest treats OK (skipped=0) as failure; required zero-skip OK accepted','T-635 original frame range is 1..5, not0..4; canonical negative cases in contract checks','contract mismatch between assertion-free test helpers and final checker'],'no_evidence_modified':True,'prior_development_check_14_of_15_is_not_final':True}
# save fact for audit and original raw test smokes as evidence copy (7 logs exist).
(e/'final-audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(tests)
