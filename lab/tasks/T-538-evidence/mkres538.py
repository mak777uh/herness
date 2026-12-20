import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-538-evidence'; ui=r'C:\111\herness-ui-rs'
ucommit=subprocess.check_output(['git','-C',ui,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-538 — P1 UI contrast fix: placeholder hint contrast (slice 1)

**Verdict: PARTIAL** (herness-ui-rs commit `{ucommit}`, `src/app.rs`; один offscreen-кадр, пиксельный замер; не live CUA, деплоя нет).

## Причина
egui 0.38 `TextEditStyle.hint_text_color = style.visuals.weak_text_color()` = `text_color().gamma_multiply(weak_text_alpha)`; `setup_style` задавал `override_text_color=TEXT` и не задавал `weak_text_color`, поэтому placeholder рисовался полупрозрачным weak-цветом → на кадре самый яркий пиксель (90,90,93) на BG (21,21,23) = **2.65:1** при токене TEXT3 8.54:1.

## Фикс
- `setup_style`: `visuals.weak_text_color = Some(herness_ui::theme::TEXT3)` (opaque #ADB2B8). Палитра/семантические токены не менялись (`TEXT3` уже токен темы).
- Guard-тест `t538_hint_contrast_guard_tests::t538_weak_text_color_is_opaque_text3_and_meets_aa_on_bg`: `weak_text_color()==TEXT3`, alpha==255, contrast(TEXT3,BG)≥4.5.

## Доказательства
- gnu-сборка `cargo build --bin herness-ui` rc0 (`build-gnu.log`).
- Свежий кадр `shot-1280x720-after.png` (png 1600×900, CSS 1280×720, temp-home, exit 0): placeholder «Напиши сообщение…» визуально ярче; **пиксельный замер** в зоне поля: фон (21,21,23), самый яркий пиксель буквы (173,178,184)=#ADB2B8 → **8.543:1** (≥4.5 AA). До фикса: (90,90,93) на (21,21,23)=2.653:1 (T-534 кадры).
- Тесты: `bin-t538-guard.log` 1/1 rc0; регрессии `bin-t524-reg.log` 1/1, `bin-t534-reg.log` 1/1, `lib-t524-reg.log` 1/1 rc0.
- Примечание: в новом кадре композер показывает «ввод активен · комната не готова: сообщение сохранится во Входящие (pending)» — это поведение из коммита `1a9dba5` (не мой), не относится к contrast-фиксу.

## Ограничения
- Один кадр 1280×720 CSS @1.25 DPI в temp-home; не live CUA; пиксельный контраст измерен по самому яркому пикселю глифа (антиалиасинг краёв ниже). Weak-цвет также влияет на другие hint/placeholder — проверены тесты и кадр композера; полный аудит всех слабых текстов не выполнен; узкое окно (sidebar скрыт) — T-534-гэп, не исправлялся здесь.
'''
rep=r'C:\111\herness\lab\reports\T-538-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"file","ref":"lab/tasks/T-538-evidence/shot-1280x720-after.png","sha256":sha(os.path.join(ev,'shot-1280x720-after.png'))},{"kind":"test","ref":"lab/tasks/T-538-evidence/bin-t538-guard.log","rc":0,"sha256":sha(os.path.join(ev,'bin-t538-guard.log'))},{"kind":"file","ref":"lab/tasks/T-538-evidence/measure538.py","sha256":sha(os.path.join(ev,'measure538.py'))},{"kind":"report","ref":"lab/reports/T-538-EXECUTOR.md","sha256":sha(rep)},{"kind":"command","ref":"lab/tasks/T-538-evidence/build-gnu.log","rc":0,"sha256":sha(os.path.join(ev,'build-gnu.log'))}]
res={"verdict":"PARTIAL","reason":"Root cause fixed: egui hint color uses gamma-multiplied weak text; setup_style now sets weak_text_color=Some(TEXT3 opaque) giving pixel-measured placeholder contrast 8.543:1 on BG (was 2.65:1). Guard test 1/1 + regressions green; one offscreen frame, not live CUA.","evidence":evid,"limitations":"One offscreen 1600x900 frame @1.25 DPI (CSS 1280x720), temp-home; not live CUA; brightest glyph pixel measured; narrow-window sidebar gap not addressed.","ui_evidence":"Visual: PASSED one offscreen frame shot-1280x720-after.png (1600x900, CSS 1280x720): composer placeholder «Напиши сообщение…» rendered brighter; pixel-measured contrast 8.543:1 (brightest glyph pixel 173,178,184 on BG 21,21,23; before fix 2.653:1 with 90,90,93). Token TEXT3/BG 8.54:1. Interaction: not run; Usability: not run; live CUA not run — limitation. Report lab/reports/T-538-EXECUTOR.md; tests bin-t538-guard.log 1/1 + bin-t524-reg.log 1/1 + bin-t534-reg.log 1/1 rc0; source herness-ui-rs/src/app.rs.","agent_impact":"no","agent_note":"не влияет: локальный цвет weak/hint в UI-стиле; семантика темы и контракты не менялись"}
json.dump(res,open(r'C:\111\herness\lab\tasks\T-538-result.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('written',ucommit)
