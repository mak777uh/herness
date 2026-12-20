"""T-617 final docs validation (links + saved outputs + allowed imports), then scoped commit."""
from pathlib import Path
import ast,hashlib,json,re,subprocess,sys
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-617-evidence';p=r/'docs/nexus/AV-SCREEN-SHELL-MOCK-R0.md';s=p.read_text(encoding='utf8')
links=re.findall(r'\]\(([^)]+)\)',s);assert links and all((p.parent/x).resolve().is_file() for x in links),links
allowed={'argparse','copy','hashlib','json','sys','pathlib','typing','PIL','__future__','tools.av_shell_mock_pipeline'};src={f:ast.parse((r/f).read_text(encoding='utf8')) for f in ['tools/av_shell_mock_pipeline.py','tools/av_screen_shell_mock.py']}
for f,tree in src.items():
 for n in ast.walk(tree):
  if isinstance(n,ast.Import):
   for a in n.names:assert a.name in allowed,(f,a.name)
  if isinstance(n,ast.ImportFrom) and n.module:assert n.module in allowed,(f,n.module)
assert not any('@unittest.skip' in (r/'tests/test_av_screen_shell_mock.py').read_text(encoding='utf8') for _ in [0]);log=(e/'tests.log').read_text(encoding='utf8');assert 'Ran 17 tests' in log and '\nOK\n' in log and 'skipped=' not in log
checks=[];bad=[r'https?://',r'skimage',r'tkinter',r'win32',r'pytesseract'];content='\n'.join((r/f).read_text(encoding='utf8') for f in ['tools/av_shell_mock_pipeline.py','tools/av_screen_shell_mock.py']);assert all(not re.search(x,content) for x in bad)
for f in [e/'sample.jsonl',e/'pipeline.jsonl']:
 rows=[json.loads(z) for z in f.read_text(encoding='utf8').splitlines()];assert all(t['simulated'] is True for t in rows);assert rows[0]['events'] and len(rows[1]['events'])<len(rows[0]['events']);checks.append((f.name,len(rows),rows[1]['events']))
out={'links':len(links),'links_exist':True,'tests_17_rc0_no_skips':True,'pipeline_incremental_rows':str(checks),'real_capture':False}
(e/'final-integrity.log').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(out)
files=['tools/av_shell_mock_pipeline.py','tools/av_screen_shell_mock.py','tests/test_av_screen_shell_mock.py','docs/nexus/AV-SCREEN-SHELL-MOCK-R0.md','lab/reports/T-617-SCREEN-SHELL-MOCK-B.md']+[str(z.relative_to(r)).replace('\\','/') for z in e.iterdir() if z.is_file() and z.name in ['tests.log','tests-draft.log','demo.log','pipeline.jsonl','pipeline-screen.md','sample.jsonl','screen.md','state.png','png-note.txt','final-evidence.log','final-integrity.log']]
status=subprocess.check_output(['git','-C',str(r),'status','--short'],text=True);assert 'lab/tasks/board.json' not in status;assert len(status)<10000
subprocess.check_call(['git','-C',str(r),'add','--',*files]);subprocess.check_call(['git','-C',str(r),'commit','-m','T-617 PASS bounded synthetic: explicit masks -> adjacent ROI coalescing -> stub/oracle fallback -> incremental deltas, mirror preserved; 17 executed no skip; no real capture']);subprocess.check_call(['git','-C',str(r),'push','origin','HEAD']);print('commit',subprocess.check_output(['git','-C',str(r),'rev-parse','--short','HEAD'],text=True).strip())
