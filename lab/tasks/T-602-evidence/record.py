from pathlib import Path
import hashlib,json,subprocess
r=Path(r'C:\111\herness'); py=r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
def item(p,k,rc=None):
 d={'kind':k,'ref':p,'sha256':hashlib.sha256((r/p).read_bytes()).hexdigest()}
 if rc is not None:d['rc']=rc
 return d
e='lab/tasks/T-602-evidence/'
out={'verdict':'PARTIAL','commit':'d4a80120','reason':'T-602 WIP UI validation: full GNU release library tests 239/239 rc0, WIP release bin build rc0. Existing actual 488-byte T-552 fixture decoded by verbatim WIP function contains 4 U+0A0D/U+D00/U+01A/U+004 controls (hybrid sanitization branch skipped), while unit test substitutes synthetic UTF16 tail and cannot certify this output. No reliable discrimination spec for ambiguous UTF16 vs valid UTF8 with NUL; no deployment or WIP source commit. UI gate remains STALE. Evidence/report committed and pushed in herness.',
 'evidence':[item('lab/reports/T-602-UI-CERT.md','report'),item(e+'cert-facts.json','file'),item(e+'cargo-test-release-lib.out.log','test',0),item(e+'cargo-build-wip.log','command',0),item(e+'repro-decode-final.log','command',0),item('C:/111/herness-ui-rs/tests/room-t552-child.stdout.bin','file')],
 'limitations':'239 cargo tests and build success are WIP-only; captured actual fixture read produces printable URL but non-newline U/D controls and replacement prefix; not certified, no deploy/restart/backup/replacement of canonical exe. Encoding heuristic needs correction and honest tests; UIA/live UI not tested.',
 'agent_impact':'no','agent_note':'не влияет: изменения в продуктовый код/GUI не закоммичены и не установлены; только отчёт и доказательства.',
 'ui_evidence':'UI deployment held, no new live GUI/UIA screenshots. Canonical exe SHA-256 unchanged 095293e8a065688ef9165869d7583724d72c4bfcbebe27397c781d9b651fcc8c; WIP target-t435 executable hash 8c1d84a7124fa29f038636fc8656f34e49f1ec034cf90a3e01f611250d49f916 not deployed.'}
p=r/'lab/tasks/T-602-result.json'
if p.exists(): assert json.loads(p.read_text(encoding='utf-8'))==out
else:p.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for cmd in ([py,'-B','bin/subagent_executor.py','--record-result','T-602','--executor','executor-ui','--result','lab/tasks/T-602-result.json'],[py,'-B','bin/task_protocol.py','worklist','lab/tasks/board.json','--write']):
 rc=subprocess.call(cmd,cwd=r)
 if rc:raise SystemExit(rc)
