import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-534-evidence'; ui=r'C:\111\herness-ui-rs'
ucommit=subprocess.check_output(['git','-C',ui,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-524-VISUAL-R2 — interactive evidence (T-534)

**Вердикт: PARTIAL** (offscreen-кадры 1600×900/1280×960 + headless egui harness с настоящими pointer press/release; не live CUA/OS-клики, деплоя нет). UI-код не менялся, добавлен только тест-харнесс (`herness-ui-rs` commit `{ucommit}`).

## 1. Найти кнопку «Подробности» у readiness-блока и убедиться, что текст раскрывается
- Offscreen-скриншоты (gnu-сборка `target/debug/herness-ui.exe` того же дня): `shot-1280x720.png` (1600×900 @1.25 DPI, 1280×720 CSS), `shot-1024x768.png` (1280×960, 1024×768 CSS). Снят `--screenshot ... --screen chat --size ...` с temp `HERNESS_UI_HOME=target/tmp/t391/ui-home-t532`, delay 9000ms, exit 0, без /ask/сети. На обоих: сайдбар компактная красная «Комната не готова» + «▸ Подробности» (свёрнуто) + «Проверить снова»; верхний чип «комната: временно не готова» один раз; композер «ввод недоступен»; поле с placeholder видно.
- Клик «Подробности» проверен **headless egui harness** (реальный pointer move+button down/up на координату отрисованной надписи): `t534_readiness_interaction_harness_tests::t534_details_button_click_expands_problem_text_and_recheck_does_not_crash` — тест ставит `RoomCheck{{ok:false, problems:[T534-UNIQUE-PROBLEM…], hints:[T534-UNIQUE-HINT…]}}`; frame 0: «Подробности» отрисовано, текст проблемы скрыт; после press/release на надпись — на следующем кадре `T534-UNIQUE-PROBLEM` появляется (раскрыто). **PASS (headless)**; в native-window click automation нет (только единичный кадр), поэтому этот пункт — harness-тест, не OS-клик.

## 2. «Проверить снова» с тем же/stub-статусом не крашит
- Тот же harness: press/release по координате «Проверить снова» (stub not-ready, room_checking=false — фон-проверка не поднимается) → следующий кадр без паники, красная плашка «Комната не готова» остаётся, `app.room.ok==false` сохранён. **PASS (headless)**. Live-process клик по кнопке не выполнялся (native window не автоматизируется имеющимися хуками).

## 3. Числовой контраст placeholder на фоне
- Токен: TEXT3 #ADB2B8 на BG #151517 = **8,54:1** (WCAG 2.1, ≥4.5 AA); на S1 #232324 = 7,36:1; на S3 #353638 = 5,67:1; TEXT_CAPTION #979DA6 на BG = 6,68:1. Расчёт совпадает с unit-тестом `t524_placeholder_contrast_tests` (1/1 rc0).
- **Пиксельный замер по кадру**: в зоне placeholder (обрезка по полю ввода) фон (21,21,23)=BG, самый яркий пиксель буквы (90,90,93) → контраст **2,65:1** при полном глифе (антиалиасинг + тонкий шрифт + DPI-скейл). Значит измеренная на кадре отрисовка hint **не дотягивает до 4.5** (даже 3:1), хотя цвет токена TEXT3 даёт 8,54:1 — egui рисует hint с альфа/ослаблением. Это подтверждает исходное наблюдение «placeholder выглядит темноватым»; честно фиксируем: **контраст реального рендера placeholder ~2.65:1 — ниже AA** (изменение палитры/цвета hint в этот заход не вносилось; это follow-up).

## 4. Кадры 1280×720 / узкое окно
- `shot-1280x720.png`: CSS 1280×720 (png 1600×900) — сайдбар/чип/композер читаемы; внизу композера видна строка «ввод недоступен».
- `shot-1024x768.png` (узкое окно, png 1280×960): **сайдбар полностью скрыт** (HERNESS_UI_SIDEBAR? ширина < порога — сайдбар не отрисован), поэтому красная плашка «Комната не готова» в этом кадре НЕ видна; верхний чип «комната: временно не готова» виден, композер «ввод недоступен» виден. Это гэп: на узком окне предупреждение в сайдбаре пропадает (чип остаётся). Не исправлялось (вне slice).

## Guard-тесты (gnu, TEMP=target/tmp/t391)
- `bin-t534-harness.log`: `cargo test --bin herness-ui t534` — **1 passed** rc0.
- `bin-t524-reg.log`: t524 guard — **1 passed** rc0.
- build-gnu.log (T-532) rc0.

## Честные границы
- Нет live CUA/OS-интеракции с native-окном: harness — headless egui Context с синтетическими pointer-событиями (реальные press/release на координаты отрисовки), не системный ввод; не проверялось поведение после реального фонового deep check.
- Пиксельный контраст 2.65:1 измерен по двум кадрам (одинаков); не заменяет полноценный WCAG-аудит всех состояний/DPI.
- Узкое окно 1024×768: сайдбар скрыт → readiness-плашка не видна (только чип); документировано как гэп.
'''
rep=r'C:\111\herness\lab\reports\T-524-VISUAL-R2.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"file","ref":"lab/tasks/T-534-evidence/shot-1280x720.png","sha256":sha(os.path.join(ev,'shot-1280x720.png'))},{"kind":"file","ref":"lab/tasks/T-534-evidence/shot-1024x768.png","sha256":sha(os.path.join(ev,'shot-1024x768.png'))},{"kind":"test","ref":"lab/tasks/T-534-evidence/bin-t534-harness.log","rc":0,"sha256":sha(os.path.join(ev,'bin-t534-harness.log'))},{"kind":"report","ref":"lab/reports/T-524-VISUAL-R2.md","sha256":sha(rep)},{"kind":"file","ref":"lab/tasks/T-534-evidence/measure534b.py","sha256":sha(os.path.join(ev,'measure534b.py'))}]
res={"verdict":"PARTIAL","reason":"Interactive headless egui harness: real pointer press/release on «Подробности» expands problem text; «Проверить снова» with stub not-ready does not crash and keeps red notice; offscreen frames 1280x720 CSS and 1024x768 (sidebar hidden, chip still visible); numeric: token TEXT3/BG 8.54:1, but pixel-measured rendered hint ~2.65:1 (below AA — darkness confirmed). Not live CUA/OS clicks; narrow window loses sidebar warning.","evidence":evid,"limitations":"Headless egui pointer events, not live CUA; one offscreen frame per size; rendered hint pixel contrast 2.65:1 below AA (palette/hint style not changed); narrow 1024x768 hides sidebar notice (chip remains); no background deep check interaction.","ui_evidence":"Visual: PASSED one static frame per size — shot-1280x720.png (1600x900) sidebar compact red «Комната не готова» + Подробности + Проверить снова, top chip full, composer cue, placeholder visible; shot-1024x768.png sidebar hidden (gap) chip+cue visible; pixel placeholder contrast 2.65:1 < AA (honest gap), token TEXT3 8.54:1. Interaction: PASSED headless egui harness bin-t534-harness.log rc0 — pointer press/release on Подробности expands problem text, Проверить снова no crash/red kept; not live CUA. Usability: not run; live CUA not run — limitation. Report lab/reports/T-524-VISUAL-R2.md; source herness-ui-rs/src/app.rs.","agent_impact":"no","agent_note":"не влияет: только тест-харнесс и отчёт визуальной проверки; поведение не менялось"}
json.dump(res,open(r'C:\111\herness\lab\tasks\T-534-result.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('report+result written',ucommit)
