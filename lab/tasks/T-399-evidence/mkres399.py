import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-399-evidence'; repo=r'C:\111\herness-ui-rs'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-399 — P2 goal_step declaration vs verified completion (H-026; H-027 settings honesty in T-387)

**Verdict: PARTIAL** (herness-ui-rs commit `{commit}`, `src/cells.rs`+`src/app.rs`). Done: marker «ЦЕЛЬ ДОСТИГНУТА» reclassified as `agent_declared_complete` only; new `GoalCompletion {{agent_declared_complete, verified_complete}}` + `goal_verified(acceptance_verdict PASS/VERIFIED)`; after_success marks goal «агент заявил — ожидает проверки/приёмки» (blocked, not verified done); goal banner shows both flags separately. NOT done: real T-347 acceptance pipeline feed into GoalState (verified only via explicit acceptance argument), pause/resume semantic for declared-awaiting state, live CUA.

## Implemented
- cells.rs: `GoalCompletion` struct + label(); `goal_agent_declared(answer)`; `goal_verified(Option<&str>)` (PASS/VERIFIED only); `goal_completion(answer, verdict)`; `goal_completion_lines()` returns two explicit lines «Агент заявил о завершении (маркер в ответе)»/«Агент не заявлял…» and «Подтверждено проверкой (acceptance PASS)»/«Проверкой не подтверждено». `GoalStep::Done` doc clarified: agent-declared, not verified.
- app.rs `after_success`: on GoalStep::Done goal no longer `.complete("маркер…")`; it is blocked with reason «агент заявил о завершении (маркер ЦЕЛЬ ДОСТИГНУТА) — ожидает проверки/приёмки»; notification «Агент заявил о завершении цели (маркер в ответе) — не подтверждено проверкой»; log «goal: agent_declared».
- app.rs goal banner: shows separate declared/verified lines from GoalCompletion.
- H-027 untouched (settings honesty was T-387); no new powers; no loopmod/accept changes.

## Evidence (lab/tasks/T-399-evidence)
- `bin-t399.log` — `cargo test --bin herness-ui t399`: **1 passed** — marker alone → agent_declared true, verified false, label «не проверено», lines «заявил»/«не подтверждено»; marker+PASS → both true «подтверждено»; FAIL → both false.
- `lib-goal-step-reg.log` — `cargo test --lib cells::tests::goal_step_rules`: **1 passed** (existing rounds/marker rule preserved: marker still ends the round loop as Done, now semantically declared).
- `cargo check --bins` rc 0 earlier.

## Limitations
- verified_complete is not yet wired to real T-347 acceptance records; only API + display + test. Goal waiting verification is status blocked (user can resume); no dedicated pending_verification status.
- Tests run with TEMP=target/tmp/t391 and RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu; no live screenshot/CUA.
'''
rep=r'C:\111\herness\lab\reports\T-399-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-399-evidence/bin-t399.log","rc":0,"sha256":sha(os.path.join(ev,'bin-t399.log'))},{"kind":"test","ref":"lab/tasks/T-399-evidence/lib-goal-step-reg.log","rc":0,"sha256":sha(os.path.join(ev,'lib-goal-step-reg.log'))},{"kind":"file","ref":repo+"\\src\\cells.rs","sha256":sha(repo+"\\src\\cells.rs")},{"kind":"file","ref":repo+"\\src\\app.rs","sha256":sha(repo+"\\src\\app.rs")},{"kind":"report","ref":"lab/reports/T-399-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Marker is agent_declared only; GoalCompletion separates verified (acceptance PASS/VERIFIED); after_success marks goal awaiting verification instead of verified done; goal banner shows both flags. Test t399 1/1 + goal_step rule reg 1/1 pass. Not done: real acceptance record wiring, dedicated pending status, live CUA.","evidence":evid,"limitations":"verified_complete API/display only, not wired to actual T-347 records; goal awaiting verification uses blocked status; gnu toolchain TEMP=target/tmp/t391; no live screenshots.","ui_evidence":"Headless/unit gate: bin-t399.log rc 0 (goal_completion marker vs verified lines asserted); Visual: not evaluated (no screenshot) — headless state only; Interaction: not run; Usability: not run; live CUA not run — limitation. Report lab/reports/T-399-EXECUTOR.md; sources C:/111/herness-ui-rs/src/cells.rs, C:/111/herness-ui-rs/src/app.rs.","commit":commit,"agent_impact":"no","agent_note":"ui-only goal display/state wording in local UI; не влияет на агентские контракты — loopmod/accept/gates не тронуты"}
open(r'C:\111\herness\lab\tasks\T-399-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)
