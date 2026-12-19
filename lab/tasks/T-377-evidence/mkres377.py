import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-377-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-377 — UI acceptance levels policy→gate (Visual / Interaction / Usability)

**Verdict: PARTIAL** (herness commit `{commit}`, `core/task_protocol.py` + evidence gate). Done: enforceable gate in task_protocol: `ui_impact=yes` PASS requires explicit Visual/Interaction/Usability levels with evidence and live CUA claim; screenshot or unit-test alone cannot PASS; PARTIAL/FAIL/VOID and non-UI PASS unaffected; standalone level classifier + tests. NOT done: interactive owner checklist/schema extension in docs (UI-IMPACT-POLICY already has the 3 levels text), T-389 merged review-tool artifact, bilingual docs update, CI wiring.

## Implemented
- `core/task_protocol.py`: `ui_acceptance_levels_missing(ui_evidence)` + check in Task.validate() after hashed ui_evidence ref check: for `ui_impact == "yes"` and `verdict == "PASS"` (status done/submitted/verified/accepted…) raises TaskProtocolError «ui_evidence PASS неполный: …» listing missing levels (visual/interaction/usability regex with state/evidence words) and/or missing live CUA claim; unit-test alone flagged «unit-тест не закрывает Visual». PARTIAL with explicit limitation text passes; FAIL/VOID and ui_impact=no PASS unaffected.
- `lab/tasks/T-377-evidence/ui_acceptance_gate.py`: standalone stdlib classifier/CLI `classify_ui_evidence` / `gate_ok` returning levels_mentioned, levels_present, missing_levels, live_cua_claimed, pass_allowed, issues; exit 0/1.
- Note: docs/UI-IMPACT-POLICY.md already contained «Три уровня UI-приёмки (UI-аудит 19.12.2026)» text (owner added 19.12); gate makes it enforceable in the task protocol. Existing PARTIAL results with honest limitations remain closable; new PASS without live CUA now rejected — existing already-recorded PASS tasks unaffected.

## Evidence (lab/tasks/T-377-evidence; rc/sha256 in result)
- `unittest-t377-levels.log` — `test_t377_levels.py`: **5 passed** (shipped PARTIAL accepted / PASS without levels rejected; screenshot-only or unit-only not PASS; full PASS needs all 3 levels + live CUA; missing usability detected; FAIL/VOID allowed; full-live-claim without CUA denied).
- `unittest-t377-protocol.log` — `test_t377_protocol.py`: **4 passed** (PASS without levels rejected «ui_evidence PASS неполный»; PARTIAL with limitation levels ok; PASS with 3 levels + live CUA ok; FAIL/VOID ok; non-UI PASS unaffected).
- `contracts-regression.log` — tests.test_contracts is not a unittest module (custom runner; `unittest` reports 0 tests) — regression not run there; `py_compile core/task_protocol.py` rc 0.
- gate CLI usage: `python ui_acceptance_gate.py PASS evidence.txt` → exit 0/1 with JSON.

## Limitations
- Level detection is lexical (requires explicit `Visual:`/`Interaction:`/`Usability:` with state words and `live CUA`); does not verify screenshots exist or CUA really happened — policy gate only, honest evidence remains author responsibility.
- Merged T-389 UI-Review artifact (theme.blend_over contrast, composer ur06 tests, primary_btn galley width, tools/ui_style_check parity, --inject) NOT implemented in this slice.
- Docs checklist/schema JSON not extended beyond existing policy section; no CI workflow integration; no binary/screenshot tests (non-UI policy gate).
'''
rep=r'C:\111\herness\lab\reports\T-377-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-377-evidence/unittest-t377-levels.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t377-levels.log'))},{"kind":"test","ref":"lab/tasks/T-377-evidence/unittest-t377-protocol.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t377-protocol.log'))},{"kind":"file","ref":"lab/tasks/T-377-evidence/ui_acceptance_gate.py","sha256":sha(os.path.join(ev,'ui_acceptance_gate.py'))},{"kind":"file","ref":repo+"\\core\\task_protocol.py","sha256":sha(repo+"\\core\\task_protocol.py")},{"kind":"report","ref":"lab/reports/T-377-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Implemented enforceable UI acceptance level gate in core.task_protocol: ui_impact=yes PASS requires explicit Visual/Interaction/Usability levels with evidence plus live CUA claim; screenshot/unit-only PASS rejected; PARTIAL/FAIL/VOID and non-UI unaffected. Standalone classifier + unittests 5/5 and protocol 4/4 pass. Not done: merged T-389 UI-review tool artifact, docs schema checklist extension, CI wiring.","evidence":evid,"limitations":"Lexical gate only (does not verify actual screenshots/CUA); T-389 review-tool integration, docs schema checklist and CI not done; contracts custom runner not executed via unittest.","ui_evidence":"Policy/gate slice (no UI rendering change): Visual: gate requirement checked in unittest (missing visual rejected); Interaction: unit-only PASS rejected (headless not accepted as full); Usability: full PASS requires scenario level — unittest-t377-levels.log 5/5 + unittest-t377-protocol.log 4/4; live CUA not applicable/not run (policy code) limitation. Report lab/reports/T-377-EXECUTOR.md; source C:/111/herness/core/task_protocol.py.","commit":commit}
open(r'C:\111\herness\lab\tasks\T-377-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)
