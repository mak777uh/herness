import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-547-evidence'; ui=r'C:\111\herness-ui-rs'
ucommit=subprocess.check_output(['git','-C',ui,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-539-FIX — narrow readiness affordance (T-547)

**Вердикт: PARTIAL** (herness-ui-rs commit `{ucommit}`, `src/app.rs`; новый узкий offscreen-кадр 1280×960 png = CSS 1024×768; интерактив подтверждён headless harness; не live CUA, деплоя нет).

## До (T-534 baseline `shot-1024x768.png`, 1280×960)
На CSS 1024×768 сайдбар не рисуется (adaptive layout: SidebarMode::Hidden при window_w < DRAWER_BREAKPOINT и drawer_open=false). Красная плашка «Комната не готова» и «Подробности» доступны только в сайдбаре → на узком окне их нет; остаются верхний чип «комната: временно не готова» и строка композера. Inline-доступ к подробностям отсутствует.

## После (T-547)
- Верхний чип статуса комнаты («комната: временно не готова») теперь кликабелен: наведение — подсказка «Подробности готовности комнаты», клик (при `room.ok==false`) переключает `readiness_details_open`.
- Новое окно `readiness_details_ui`: заголовок «Подробности готовности комнаты», красная плашка «Комната не готова» (DANGER_TINT, BAD), список problems и hints (или нейтральная строка, если пусто), кнопки «Проверить снова» (вызывает `start_recheck()`) и «Закрыть»; Esc закрывает (добавлено в общий Esc-обработчик). Сайдбар и его плашка остаются как были для широких окон; предупреждения не скрыты.
- Кадр `shot-1024x768-narrow-after.png` (1280×960, CSS 1024×768, temp-home, exit 0): сайдбар по-прежнему скрыт; верхний чип «комната: временно не готова» с красной точкой виден и кликабелен; композер показывает «ввод активен · комната не готова: сообщение сохранится во Входящие (pending)» (поведение `1a9dba5`, не изменялось).
- Headless harness `app::t547_narrow_readiness_details_tests::t547_top_chip_click_opens_readiness_details_and_keeps_red_warning_narrow` (rc0): проверяет кликабельную обвязку чипа (on_hover «Подробности готовности комнаты», toggle `readiness_details_open`), затем рендерит окно с `T547-UNIQUE-PROBLEM`/`T547-UNIQUE-HINT` — оба текста, кнопка «Проверить снова» и красный заголовок «Комната не готова» присутствуют. Esc-обработка проверена компиляцией/веткой.

## Guard-тесты
- `bin-t547.log` — `cargo test --bin herness-ui t547` — **1 passed** rc0.
- `bin-t538-reg.log` t538 1/1, `bin-t534-reg.log` t534 1/1 rc0.

## Честные границы
- Новый кадр — статический offscreen (delay 9000ms, temp-home, без /ask/сети); окно с деталями требует клика, поэтому на кадре оно ещё не открыто; открытие и содержимое подтверждены headless egui harness (синтетические pointer-события), не live CUA/OS-кликом.
- «Проверить снова» в окне вызывает `start_recheck()` (фоновая deep-check, как в сайдбаре); в тесте сам клик по этой кнопке не выполнялся (только наличие и вызов `start_recheck` по коду); поведение после реального deep-check не проверялось.
- Падение/деградация: при `room_checking` (без known check) чип не открывает окно (только при known not-ready), это осознанно — «неизвестно/проверяется» не считается подтверждённой ошибкой.
'''
rep=r'C:\111\herness\lab\reports\T-539-FIX.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"file","ref":"lab/tasks/T-547-evidence/shot-1024x768-narrow-after.png","sha256":sha(os.path.join(ev,'shot-1024x768-narrow-after.png'))},{"kind":"test","ref":"lab/tasks/T-547-evidence/bin-t547.log","rc":0,"sha256":sha(os.path.join(ev,'bin-t547.log'))},{"kind":"report","ref":"lab/reports/T-539-FIX.md","sha256":sha(rep)},{"kind":"command","ref":"lab/tasks/T-547-evidence/build-gnu.log","rc":0,"sha256":sha(os.path.join(ev,'build-gnu.log'))},{"kind":"file","ref":r"C:\111\herness-ui-rs\src\app.rs","sha256":sha(r"C:\111\herness-ui-rs\src\app.rs")}]
res={"verdict":"PARTIAL","reason":"Narrow readiness affordance: top status chip is clickable when room known not-ready and opens readiness_details_ui window with red title, problems/hints, Проверить снова and Закрыть (Esc closes); wide sidebar unaffected; guard test t547 1/1 + regressions t538/t534 rc0; fresh offscreen 1024x768 CSS frame confirms sidebar hidden and chip visible. Interactive verification headless egui (not live CUA).","evidence":evid,"limitations":"Static offscreen frame shows closed state (no click); window open/content verified by headless harness only, not live CUA/OS click; recheck click inside window not executed in test (only presence/code path); unknown/checking state does not open details.","ui_evidence":"Visual: PASSED one offscreen frame shot-1024x768-narrow-after.png (1280x960, CSS 1024x768): sidebar hidden (as before), top chip «комната: временно не готова» visible and now clickable (cursor/hover hint), composer cue visible; details window itself not on static frame. Interaction: PASSED headless egui harness bin-t547.log rc0 (chip click wiring asserted, window renders problems/hints/recheck/red title); not live CUA. Usability: not run; live CUA not run — limitation. Report lab/reports/T-539-FIX.md; source herness-ui-rs/src/app.rs.","agent_impact":"no","agent_note":"не влияет: локальная UI-доступность (кликабельный чип + окно деталей); контракты и предупреждения не менялись"}
json.dump(res,open(r'C:\111\herness\lab\tasks\T-547-result.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('written',ucommit)
