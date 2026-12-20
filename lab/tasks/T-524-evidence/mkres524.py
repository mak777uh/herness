import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-524-evidence'; ui=r'C:\111\herness-ui-rs'; repo=r'C:\111\herness'
ucommit=subprocess.check_output(['git','-C',ui,'rev-parse','--short','HEAD']).decode().strip()
hcommit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-524 — P2 UI follow-up: readiness warning consolidation + placeholder contrast check

**Verdict: PARTIAL** (herness-ui-rs commit `{ucommit}`, herness docs commit `{hcommit}`). Done: placeholder contrast helper + unit test on existing theme tokens; docs/UI-READINESS-WARNINGS-R0.md proposal; additive small wording de-duplication keeping red truth and unchanged gating + guard test. NOT done: live screenshot/CUA verification (offscreen screenshot only read-only), no deploy/active GUI touch; palette unchanged by design (placeholder measured >=4.5 for TEXT3; «dark look» is appearance, not failing numeric contrast for TEXT3); no full call-site layout remake (one primary banner + compact chip described; sidebar + chip remain).

## Implemented
- `herness-ui-rs/src/theme.rs`: `placeholder_hint_contrast(bg)` = `contrast_ratio(TEXT3, bg)`; test `t524_placeholder_contrast_tests::placeholder_contrast_over_bg_meets_4_5` — TEXT3 on BG, S1, S3 ≥4.5 and equals generic contrast_ratio (uses existing blend_over/contrast_ratio tokens).
- `herness-ui-rs/src/app.rs`: sidebar notice title compact «Комната не готова» (red DANGER_TINT block + details + «Проверить снова» kept); composer blocked cue compact «ввод недоступен» when `reason.starts_with("комната не готова")` (busy-room reason kept verbatim); `blocked_reason`/`input_enabled` gating untouched; top chip full «временно не готова» retained; guard test `t524_readiness_dedupe_tests::t524_readiness_warning_not_word_duplicated_but_kept`.
- `herness/docs/UI-READINESS-WARNINGS-R0.md`: observation, one primary banner (sidebar red notice) + compact chip (top-right full) + compact composer cue, placeholder measurement, scope honesty (token-level WCAG calculation not live certification; GNU toolchain note).

## Evidence (lab/tasks/T-524-evidence)
- `lib-t524-placeholder.log` — 1 passed rc0; `lib-t378-reg.log` — 2 passed (blend_over regressions); `bin-t524-dedupe.log` — 1 passed rc0; `check-bins.log` — cargo check --bins rc0.
- Tests run with TEMP=target/tmp/t391, RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu (MSVC link.exe unavailable on host).

## Limitations
- No live CUA/screenshot verification of new rendering; only unit/headless tests. Active GUI untouched, nothing deployed.
- Placeholder «Напиши сообщение…» hint_text uses egui default hint style; our measured TEXT3 token shows ≥4.5; if actual rendered hint uses a dimmer token in live GUI that needs screenshot measurement — not changed/no palette redecorated.
'''
rep=r'C:\111\herness\lab\reports\T-524-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-524-evidence/lib-t524-placeholder.log","rc":0,"sha256":sha(os.path.join(ev,'lib-t524-placeholder.log'))},{"kind":"test","ref":"lab/tasks/T-524-evidence/lib-t378-reg.log","rc":0,"sha256":sha(os.path.join(ev,'lib-t378-reg.log'))},{"kind":"test","ref":"lab/tasks/T-524-evidence/bin-t524-dedupe.log","rc":0,"sha256":sha(os.path.join(ev,'bin-t524-dedupe.log'))},{"kind":"report","ref":"lab/reports/T-524-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Additive slice: placeholder contrast helper+test (TEXT3 vs BG/S1/S3 >=4.5), docs UI-READINESS-WARNINGS-R0, sidebar title compact + composer readiness cue compact with red warning kept and gating unchanged, guard test. Tests lib 1/1 + t378 2/2 + bin 1/1 + cargo check rc0. No live CUA verification, no deploy.","evidence":evid,"limitations":"No live screenshot/CUA confirmation of new rendering; TEXT3 measured >=4.5 but rendered hint token in live egui not verified; palette unchanged; active GUI untouched.","ui_evidence":"Headless egui gate cargo test --lib t524_placeholder_contrast_tests rc0 + cargo test --bin herness-ui t524 rc0; Visual: not evaluated live (no screenshot; actual rendered placeholder pixel color not measured) — limitation; Interaction: not run; Usability: not run; live CUA not run — limitation. Report lab/reports/T-524-EXECUTOR.md; docs/UI-READINESS-WARNINGS-R0.md; source C:/111/herness-ui-rs/src/theme.rs, C:/111/herness-ui-rs/src/app.rs.","commit":ucommit,"agent_impact":"no","agent_note":"не влияет: только локальная правка текста предупреждения в UI и unit-тест контраста; контракты не менялись"}
open(r'C:\111\herness\lab\tasks\T-524-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',ucommit,hcommit)
