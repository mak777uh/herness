import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-406-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-406 — P1 canonical byte boundary: JCS+LF on seal boundary replaces per-file CRLF pins; EOL transport does not break digest tests (slice 1)

**Verdict: PARTIAL** (herness commit `{commit}`, `core/canonical_bytes.py`). Done: canonical byte boundary helper — JCS-like JSON (sorted keys, compact separators, UTF-8) + LF normalization; `seal_digest(value)`; `digest_transport_bytes(json_bytes)` normalizes CRLF/CR and re-serializes JSON canonically so transport EOL/whitespace does not change the digest; 4/4 tests incl. CRLF/whitespace transport stability and mutation detection. NOT done: integration into per-file CRLF pins/actual seal sites (.gitattributes 9KB cleanup, cell_forge/admission/bridge seals rewired), telepresence of all historical digests.

## Implemented (core/canonical_bytes.py)
- `normalize_lf(text)` / `normalize_lf_bytes(data)` — CRLF and lone CR → LF.
- `canonical_bytes(value)` / `canonical_text(value)` — `json.dumps(ensure_ascii=False, sort_keys=True, separators=(",", ":"))` with LF.
- `seal_digest(value)` — `sha256:` over canonical bytes.
- `digest_transport_bytes(data)` — normalize LF, `json.loads`, re-serialize canonical via `seal_digest`; fallback to LF-normalized raw bytes for non-JSON; CRLF file and whitespace-varied multiline CRLF yield identical digest; mutated content differs.

## Evidence (lab/tasks/T-406-evidence)
- `unittest-t406.log` — `test_t406_canonical_bytes.py`: **4 passed** rc0 (sorted compact UTF-8 LF canonical bytes; CRLF/whitespace transport digest stable; lone CR normalized; empty/order-independence; mutation detected).
- `py_compile core/canonical_bytes.py` rc0.

## Limitations
- Only the boundary helper module + tests; existing seal sites (cell_forge spec_digest, admission/bridge seals, per-file CRLF pins, .gitattributes) not rewired — explicit per-file CRLF pins remain elsewhere.
- No migration of existing digests; no UI.
'''
rep=r'C:\111\herness\lab\reports\T-406-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-406-evidence/unittest-t406.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t406.log'))},{"kind":"file","ref":"lab/tasks/T-406-evidence/test_t406_canonical_bytes.py","sha256":sha(os.path.join(ev,'test_t406_canonical_bytes.py'))},{"kind":"file","ref":repo+"\\core\\canonical_bytes.py","sha256":sha(repo+"\\core\\canonical_bytes.py")},{"kind":"report","ref":"lab/reports/T-406-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Canonical byte boundary helper implemented: JCS-ish canonical JSON (sorted/compact/UTF-8) + LF normalization; seal_digest + digest_transport_bytes make CRLF/whitespace transport digest-stable; 4/4 tests. Not wired into existing seal sites/per-file CRLF pins/.gitattributes.","evidence":evid,"limitations":"Helper module only; existing seal sites and per-file CRLF pins not migrated; no digest migration; no UI.","ui_evidence":"Backend canonical-bytes slice (no UI): unittest-t406.log 4/4 rc0; source C:/111/herness/core/canonical_bytes.py; report lab/reports/T-406-EXECUTOR.md.","commit":commit,"agent_impact":"no","agent_note":"new helper module for canonical bytes; существующие контракты не изменены"}
open(r'C:\111\herness\lab\tasks\T-406-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)
