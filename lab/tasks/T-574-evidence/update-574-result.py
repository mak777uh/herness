from pathlib import Path
import hashlib,json,subprocess
r=Path(r'C:\111\herness');p=r/'lab/tasks/T-574-result.json'; d=json.loads(p.read_text(encoding='utf-8'))
assert d['commit']=='4f256ec5' and d['verdict']=='PARTIAL'
d['agent_impact']='yes'
d['agent_note']='Затрагивает identity matching Agent-View v2; при неоднозначных twins результат не гарантирован, core 58/58 тестов проходят.'
d['agent_evidence']=['T-574-evidence/unittest-t574.log (before correcting own final test): core/draft 58/58 green, new guards 13/14; own contract pending, not PASS',
 'Positive test: verify sparse Hungarian keeps exact one-to-one nonambiguous assignments test_08 and preserves same-aid objects in rerender core tests',
 'Negative tests: test_04 threshold rejection, test_07 duplicate ids/reject invalid thresholds; test_12 own replacement fixture currently FAILS (shown in identity14-final.log)']
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
raise SystemExit(subprocess.call([r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe','-B','bin/subagent_executor.py','--record-result','T-574','--executor','executor-ui','--result','lab/tasks/T-574-result.json'],cwd=r))
