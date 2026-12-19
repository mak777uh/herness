import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-398-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-398 — P2 current boot packet (slice 1)

**Verdict: PARTIAL** (herness commit `{commit}`, `core/current_boot.py`). Done: generator of one short CURRENT/BOOT doc derived from board.json (schema herness.current-boot.r0, source_revision + generated_at, head counts, queue open/claimed, blockers pages, canonical specs pointers, claims index table by ID/domain/status/verdict/updated/statement + range-retrieval hint, not_claimed honesty, document taxonomy normative/decision/status/evidence/proposal); 3/3 tests; preview generated to evidence/CURRENT-preview.md. NOT done: replacing AGENTS reading order, AGENT-GUIDE build digest check vs acc.img, CLAIMS.md generated index/range search tool, age-gate README metrics, writing canonical lab/tasks/CURRENT.md in repo root docs (only preview in evidence; generator CLI ready), historical doc cleanup/status propagation.

## Implemented
- `core/current_boot.py`: `build_current(board, max_blocked=12, max_claims=40, generated_at=None)` → text; `write_current(board_path, out_path)` writes LF UTF-8; CLI `--board`/`--out`; BOOT_SCHEMA herness.current-boot.r0.
- Honesty: header states derived view / board.json single source of truth; footer states not evidence, history docs not deleted/rewritten.
- Tests `test_t398_current_boot.py`: header/revision/sections; counts open=1 claimed=1 blocked=1 total=5; claims table rows incl. accepted; length <200 lines; limits «ещё N»; LF output without CRLF on real board.

## Evidence (lab/tasks/T-398-evidence)
- `unittest-t398.log` — 3 passed rc0.
- `CURRENT-preview.md` — generated from real lab/tasks/board.json rc0 (preview only).
- `py_compile core/current_boot.py` rc0.

## Limitations
- Not wired into AGENTS.md reading order; AGENT-GUIDE digest gate vs acc.img not implemented; CLAIMS.md generated index/search not implemented (only index in CURRENT preview); README age-gate not done; canonical CURRENT/BOOT location not adopted in repo docs (only generator + preview evidence).
'''
rep=r'C:\111\herness\lab\reports\T-398-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-398-evidence/unittest-t398.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t398.log'))},{"kind":"file","ref":"lab/tasks/T-398-evidence/CURRENT-preview.md","sha256":sha(os.path.join(ev,'CURRENT-preview.md'))},{"kind":"file","ref":repo+"\\core\\current_boot.py","sha256":sha(repo+"\\core\\current_boot.py")},{"kind":"report","ref":"lab/reports/T-398-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Generator of short CURRENT/BOOT derived view (head/queue/blockers/canonical specs/claims index/document taxonomy, source_revision+generated_at) + LF write; 3/3 tests and real-board preview. Not done: AGENTS reading order replacement, AGENT-GUIDE digest gate, CLAIMS.md index/search, README age-gate.","evidence":evid,"limitations":"Generator + preview only; no docs entrypoint integration; no digest gate; no CLAIMS index.","ui_evidence":"Backend docs-projection slice (no UI): unittest-t398.log 3/3 rc0 + CURRENT-preview.md; source C:/111/herness/core/current_boot.py; report lab/reports/T-398-EXECUTOR.md.","commit":commit,"agent_impact":"no","agent_note":"не влияет: новый генератор производного CURRENT/BOOT; board.json контракт не изменён"}
open(r'C:\111\herness\lab\tasks\T-398-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)
