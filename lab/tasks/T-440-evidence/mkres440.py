import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-440-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-440 — P1 two-phase idempotent side-effect apply (slice 1)

**Verdict: PARTIAL** (herness commit `{commit}`, `core/side_effect_apply.py`). Done: pure local two-phase idempotent side-effect apply helper with intent journal keyed by op_id + canonical input hash (fsync before apply), applied receipt (fsync), replay returns same receipt duplicate=true without second effect, same op_id with changed input hash → typed InputHashMismatch, crash between journal/apply recoverable exactly-once, unread comments/first-check guard before journal/side effect; 5/5 temp-dir tests. NOT done: wiring into real side-effect callers (task outbox/claims/runner), multi-process lock, recovered_receipt reconciliation from external journal, actual T-432/T-437 integration.

## Protocol (op_id/hash documented in module docstring)
1. `_first_checks`: op_id non-empty; if `unread_comments>0` → UnreadCommentsPresent before any journal/side effect; `check_first and first_check_ok is False` → FirstCheckFailed.
2. `canonical_input_hash(value)` = `sha256:` over sorted compact UTF-8 JSON (key-order independent).
3. Journal append-only JSONL records: `{{op_id, input_hash, state:"intent", at}}` fsync → `apply_fn(input)` → `{{op_id, input_hash, state:"applied", receipt, at}}` fsync.
4. Replay: applied record same op_id+hash → return same receipt, duplicate=true, recovered=false, no apply_fn call. Changed hash → InputHashMismatch('input_hash_mismatch'). Intent without receipt → re-run apply_fn once, record receipt recovered_from_intent=true, recovered=true, duplicate=false. Torn partial journal lines ignored.

## Evidence (lab/tasks/T-440-evidence)
- `unittest-t440.log` — `test_t440_side_effect_apply.py`: **5 passed** rc0 — positive apply; duplicate same receipt no second call (key order insensitive); changed input hash typed reject no side effect; crash-intent recovery exactly once then duplicate; unread-comments/first-check/invalid-op guards leave journal absent and zero calls; canonical hash order independent.
- `py_compile core/side_effect_apply.py` rc0.

## Limitations
- Standalone helper only (not wired into runner/outbox/claims); relies on caller passing `apply_fn` idempotent for uncertain intents; single-process file append lock not enforced (append fsync only); `recovered_receipt` external reconciliation not implemented.
'''
rep=r'C:\111\herness\lab\reports\T-440-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-440-evidence/unittest-t440.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t440.log'))},{"kind":"test","ref":"lab/tasks/T-440-evidence/test_t440_side_effect_apply.py","rc":0,"sha256":sha(os.path.join(ev,'test_t440_side_effect_apply.py'))},{"kind":"file","ref":repo+"\\core\\side_effect_apply.py","sha256":sha(repo+"\\core\\side_effect_apply.py")},{"kind":"report","ref":"lab/reports/T-440-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Two-phase idempotent apply helper implemented with intent journal op_id+canonical input hash fsync before apply, applied receipt fsync, duplicate replay same receipt without second effect, typed InputHashMismatch, crash-intent recovery exactly-once, unread/first-check guards before journal; 5/5 temp-dir tests. Not wired into real callers; no multi-process lock.","evidence":evid,"limitations":"Standalone helper; not integrated with runner/outbox/claims; single-process append only; no external receipt reconciliation.","ui_evidence":"Backend idempotency helper (no UI): unittest-t440.log 5/5 rc0; source C:/111/herness/core/side_effect_apply.py; report lab/reports/T-440-EXECUTOR.md.","commit":commit,"agent_impact":"no","agent_note":"не влияет: новый локальный helper, существующие контракты не изменены"}
open(r'C:\111\herness\lab\tasks\T-440-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)
