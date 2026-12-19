import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-384-evidence'; repo=r'C:\111\herness-ui-rs'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-384 — UI P3 polish batch (slice 1)

**Verdict: PARTIAL** (herness-ui-rs commit `{commit}`, `src/app.rs`). Done: primary_btn galley-measured width (no clip), hardcoded machine secrets path removed from bridge UI (HERNESS_ENV_DIR/neutral text). NOT done: type-scale px gate (12/12.5 <13), CollapsingHeader placement/width, Copy button + message time, single live animation channel, README/DESIGN sync, accessible name per message (partially T-387), slider presets/log, empty state starter tasks, full census 476→0, live CUA.

## Implemented (app.rs)
- `primary_btn`: width now measured from real fonts via `ui.fonts_mut(|f| f.layout_no_wrap(text, font, color))` → `galley.x + px(28)` (min TARGET_MIN), height `max(38, galley.y+12)` — replaces heuristic chars*8.6 that clipped long labels.
- Bridge details no longer prints `C:\\111\\env\\secrets\\bailian_key.txt` / `bridge-token.txt`; uses `bridge_env_dir_human()` → «HERNESS_ENV_DIR=…» or neutral «переменная окружения HERNESS_ENV_DIR (каталог секретов, не отображается)».
- Tests: `t384_primary_btn_uses_measured_galley_no_clip` (long label width ≥ measured galley + padding, ≥TARGET_MIN); `t384_env_path_privacy_no_hardcoded_machine_path` (source has no hardcoded machine path; helper contains HERNESS_ENV_DIR and no key filenames).

## Evidence
- `bin-t384.log` — `cargo test --bin herness-ui t384`: **2 passed** rc0.
- `bin-t387-reg.log` — t387 regression 2/2 passed.
- `check-bins.log` — `cargo check --bins` rc0.

## Limitations
- Only 2 of the polish bullets; full batch (type scale census, CollapsingHeader, Copy+time, single live channel, docs sync, a11y per message, slider/empty state, census 476→0) not done.
- No live screenshots/CUA (headless only); tests TEMP=target/tmp/t391, RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu.
'''
rep=r'C:\111\herness\lab\reports\T-384-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-384-evidence/bin-t384.log","rc":0,"sha256":sha(os.path.join(ev,'bin-t384.log'))},{"kind":"test","ref":"lab/tasks/T-384-evidence/bin-t387-reg.log","rc":0,"sha256":sha(os.path.join(ev,'bin-t387-reg.log'))},{"kind":"command","ref":"lab/tasks/T-384-evidence/check-bins.log","rc":0,"sha256":sha(os.path.join(ev,'check-bins.log'))},{"kind":"file","ref":repo+"\\src\\app.rs","sha256":sha(repo+"\\src\\app.rs")},{"kind":"report","ref":"lab/reports/T-384-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Slice 1: primary_btn galley-measured width + hardcoded secrets path removed from bridge UI; t384 tests 2/2, t387 reg 2/2, cargo check rc0. Remaining polish bullets (type-scale gate, CollapsingHeader, Copy+time, single live channel, docs sync, slider presets, empty state, census) not done.","evidence":evid,"limitations":"Partial batch; only 2 items; no live CUA/screenshots; gnu toolchain TEMP=target/tmp/t391.","ui_evidence":"Headless egui gate cargo test --bin herness-ui t384 rc0; Visual: not evaluated live (button geometry asserted headless via galley width, no screenshot limitation); Interaction: not run live (headless measurement only); Usability: not run; live CUA not run — limitation. bin-t384.log 2/2 + bin-t387-reg.log 2/2 + check-bins.log rc0. Report lab/reports/T-384-EXECUTOR.md; source C:/111/herness-ui-rs/src/app.rs.","commit":commit,"agent_impact":"no","agent_note":"ui-only visual polish (primary button width, local secrets path text); не влияет на агентские контракты"}
open(r'C:\111\herness\lab\tasks\T-384-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)
