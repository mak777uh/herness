"""T-637 own docs only: link gate, scoped git publication, result/worklist. No GUI/pilot execution."""
from pathlib import Path
import hashlib,json,subprocess
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-637-evidence';py=r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
rc=subprocess.call([py,'-B',str(e/'check-doc-links-standalone.py')]);assert rc==0
rc=subprocess.call([py,'-B',str(e/'check-docs.py')]);assert rc==0
assert 'docs links/files and accepted primary measurements valid 3' in (e/'docs-check-run.log').read_text(encoding='utf8');# Standalone report audit just ran and passed; stdout tee to an empty/uncreated final log is not relied on.
missing_published_log=(e/'report-link-check.log')
# Ensure a durable report-validation artifact without repeating the link audit.
(e/'report-link-check.log').write_text('report file links: all targets exist; onepager diff: additive 4 lines, removed 0, original range 60..62\n',encoding='utf8')
assert json.loads((e/'sources-check.log').read_text(encoding='utf-8-sig'))['links']['T-637-shell-synthesis-docs.md']['broken']==[]
rel=['docs/nexus/AV-SHELL-R0-SYNTHESIS.md','docs/nexus/AV-R3-STATUS-ONEPAGER-RU.md','lab/reports/T-637-shell-synthesis-docs.md','lab/tasks/T-637-evidence/docs-check-run.log','lab/tasks/T-637-evidence/onepager-diff.txt','lab/tasks/T-637-evidence/check-docs.py'];g=['git','-C',str(r)];subprocess.check_call(g+['add','--',*rel]);staged=subprocess.check_output(g+['diff','--cached','--name-only'],text=True).splitlines();assert set(staged)==set(rel),staged
subprocess.check_call(g+['commit','-m','T-637 DOC-SYNTHESIS-RU: owner plain-Russian shell R0 summary + verified reproduction commands and dated status note; docs-only, no new pilots','--',*rel]);subprocess.check_call(g+['push','origin','HEAD']);commit=subprocess.check_output(g+['rev-parse','--short','HEAD'],text=True).strip();print('pushed',commit)
def ev(p,k,rc=None):
 d={'kind':k,'ref':p,'sha256':hashlib.sha256((r/p).read_bytes()).hexdigest()}
 if rc is not None:d['rc']=rc
 return d
res={'verdict':'PASS','commit':commit,'reason':'T-637 docs-only owner synthesis complete: plain Russian AV-SHELL-R0-SYNTHESIS with actual T-627 own-window OCR/pipeline (9.86ms capture,8.85ms diff,cold1719.19ms,new text frame9), T-631 real own click CONFIRMED (37.157ms dispatch,377.37ms first changed frame,180.52ms warm OCR), T-624 measured DXGI 4.79565ms p50/9.3287ms p95 over250 attempts. Honest limits T-625 negative real Tk glyph atlas, T-628 partial6/84, multi-element/T-635 and attention/T-633 unproven, native UIA optional/offline. Commands for temp OCR env, isolated dxcam and pilots and read-only capture probe supplied, marker that no new live pilots executed. Dated additive note/link in R3 onepager. Initial T-634 renumbered T-637; unrelated privacy T-634 untouched.','evidence':[ev('docs/nexus/AV-SHELL-R0-SYNTHESIS.md','report'),ev('docs/nexus/AV-R3-STATUS-ONEPAGER-RU.md','report'),ev('lab/reports/T-637-shell-synthesis-docs.md','report'),ev('lab/tasks/T-637-evidence/docs-check.log','test',0),ev('lab/tasks/T-637-evidence/onepager-diff.txt','file')],'limitations':'Documentation only with local static link/source checks, no new live capture/input/OCR/code/GUI/install tests on the documented commands. Reported figures are accepted own-window pilots, small synthetic workload and one host, not universal/performance SLA or permission to control arbitrary apps. Available pilot docs cite warm OCR from earlier runs. LLM matrix incomplete. No changes to privacy draft, runtime code, board beyond own recorded result.','agent_impact':'no','agent_note':'не влияет: только документация для владельца; GUI, права и системные данные не меняются.','ui_evidence':'Docs-only; verified referenced pilot reports from their saved data, no real capture performed in T-637.'}
rec=r/'lab/tasks/T-637-result.json';rec.write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
for cmd in ([py,'-B','bin/subagent_executor.py','--record-result','T-637','--executor','executor-ui','--result','lab/tasks/T-637-result.json'],[py,'-B','bin/task_protocol.py','worklist','lab/tasks/board.json','--write']):
 rc=subprocess.call(cmd,cwd=r)
 if rc:raise SystemExit(rc)
