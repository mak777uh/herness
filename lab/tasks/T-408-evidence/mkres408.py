import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-408-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
inv=open(r'C:\111\herness\bin\INVENTORY.md',encoding='utf-8').read().splitlines()[2]
report=f'''# T-408 — P1 instruments inventory/apoptosis (slice 1)

**Verdict: PARTIAL** (herness commit `{commit}`, `bin/inventory_gen.py` + generated `bin/INVENTORY.md`). Done: generator inventories all bin/*.py parts with doc, `caught_by` (test refs by stem) and D-114 rent status (rented vs candidate-review; not auto-deleted), syntax-error safe docs; generated real bin/INVENTORY.md. NOT done: apoptosis retirement automation, parts CI/certification levels (R3–R5 pins/coverage), secrets check, flaky quarantine, caught_by for runtime/not just tests, other tools' referenced_by graph.

## Implemented
- `bin/inventory_gen.py` (schema herness.inventory.r0): scans bin/*.py, AST first docstring line (SyntaxError tolerated), scans tests/*.py for stem refs → caught_by; build_inventory table with rent = rented/candidate-review, header counts `{inv}`. CLI --bin/--tests/--out.
- Generated `bin/INVENTORY.md` from real repo (preview copy in evidence).

## Evidence
- `unittest-t408.log` — 2 passed rc0 (synthetic alpha rented/test_a.py, beta candidate-review, broken syntax tolerated, real bin scan >50 parts).
- `INVENTORY-preview.md` — exact copy of generated bin/INVENTORY.md; generation rc0; py_compile rc0.

## Limitations
- Simple text scan for test references; may over-match common stems; no call-graph/coverage-based rent; unreferenced = review candidates only.
- Parts CI (per-part pin/coverage/R-level), secrets check, flaky quarantine and automatic apoptosis NOT done.
'''
rep=r'C:\111\herness\lab\reports\T-408-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-408-evidence/unittest-t408.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t408.log'))},{"kind":"file","ref":"lab/tasks/T-408-evidence/INVENTORY-preview.md","sha256":sha(os.path.join(ev,'INVENTORY-preview.md'))},{"kind":"file","ref":repo+"\\bin\\inventory_gen.py","sha256":sha(repo+"\\bin\\inventory_gen.py")},{"kind":"report","ref":"lab/reports/T-408-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Inventory generator + generated bin/INVENTORY.md with caught_by/rent/candidates; 2/2 tests rc0. Not done: parts CI R-level certification/secrets/flaky quarantine/automatic apoptosis.","evidence":evid,"limitations":"Text-scan caught_by; no call-graph coverage; parts CI/secrets/flaky not implemented.","ui_evidence":"Backend tooling slice (no UI): unittest-t408.log 2/2 rc0 + INVENTORY preview; source C:/111/herness/bin/inventory_gen.py; report lab/reports/T-408-EXECUTOR.md.","commit":commit,"agent_impact":"no","agent_note":"не влияет: новый generator + generated inventory markdown; контракты не изменены"}
open(r'C:\111\herness\lab\tasks\T-408-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)
