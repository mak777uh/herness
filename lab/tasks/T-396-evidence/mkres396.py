import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-396-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-396 — Security P1: head candidate dispatch branch + HSJ3 authenticity wording (slice 1)

**Verdict: PARTIAL** (herness commit `{commit}`, `bin/hsj2.py`). Done: HSJ3 honesty wording fixed — CRC-chain explicitly documented as corruption/integrity detection, NOT adversarial authenticity proof; authenticity is host anchor T-309; test asserting wording + CRC frame behavior (2/2). NOT done: `head` candidate dispatch branch in loopmod.py KNOWN_TOOLS/run_tool_g (`no dispatch branch` — sealed loopmod not touched per instruction, candidate status preserved); no activation.

## Implemented
- `bin/hsj2.py` module docstring extended: «HSJ3 CRC-chain — обнаружение порчи/случайных расхождений (integrity/corruption detection), а НЕ криптографическая защита от злонамеренной подделки (adversarial authenticity); CRC/SHA-256-префикс не является подписью; аутентичность хоста — отдельно T-309 (host anchor). Не заявлять HSJ3 как proof of authenticity.»
- Added `INTEGRITY_ONLY = True` constant documenting scope; frame/journal code unchanged.
- Tests `lab/tasks/T-396-evidence/test_t396_hsj3_honesty.py` — docstring contains T-309, «не», «обнаружение порчи», adversarial/злонамер; CRC frame corruption differs and format length = 20 bytes.

## Evidence (lab/tasks/T-396-evidence)
- `unittest-t396.log` — 2 passed rc0.
- `py_compile bin/hsj2.py` rc0.

## Limitations
- `head` candidate dispatch branch NOT implemented (loopmod sealed/not touched; KNOWN_TOOLS includes head but run_tool_g lacks branch — remains candidate, no activation, no new powers).
- No policy parity evidence for head dispatch.
'''
rep=r'C:\111\herness\lab\reports\T-396-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-396-evidence/unittest-t396.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t396.log'))},{"kind":"file","ref":"lab/tasks/T-396-evidence/test_t396_hsj3_honesty.py","sha256":sha(os.path.join(ev,'test_t396_hsj3_honesty.py'))},{"kind":"file","ref":repo+"\\bin\\hsj2.py","sha256":sha(repo+"\\bin\\hsj2.py")},{"kind":"report","ref":"lab/reports/T-396-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"HSJ3 authenticity honesty wording fixed (docstring + INTEGRITY_ONLY + 2/2 tests: corruption detection not proof of authenticity; T-309 host anchor separate). Head candidate dispatch branch NOT implemented (sealed loopmod untouched, candidate status preserved, no activation).","evidence":evid,"limitations":"Only HSJ3 wording; head KNOWN_TOOLS without dispatch branch remains candidate; no loopmod/run_tool_g changes, no activation.","ui_evidence":"Backend security wording slice (no UI): unittest-t396.log 2/2 rc0; source C:/111/herness/bin/hsj2.py; report lab/reports/T-396-EXECUTOR.md.","commit":commit,"agent_impact":"no","agent_note":"documentation/test wording for HSJ3 integrity format; не влияет на агентские контракты"}
open(r'C:\111\herness\lab\tasks\T-396-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)
