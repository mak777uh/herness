import hashlib, json, os
ev=r'C:\111\herness\lab\tasks\T-532-evidence'
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
png=os.path.join(ev,'not-ready-t532.png')
size=os.path.getsize(png)
report=f'''# T-524-VISUAL — live offscreen render check после T-524 (T-532)

**Вердикт: PARTIAL** (один offscreen-кадр, не live CUA; деплоя/смены активного GUI нет).
Снимок: `lab/tasks/T-532-evidence/not-ready-t532.png` ({size} байт, PNG 1844×1080). Снят свежим **gnu-бинарём** herness-ui после T-524 (`cargo build --bin herness-ui`, rc0, `build-gnu.log`), запуск: `herness-ui.exe --screenshot not-ready-t532.png --screen chat --size 1475x975 --screenshot-delay-ms 9000` с временным `HERNESS_UI_HOME=target\\tmp\\t391\\ui-home-t532` (чистый temp-home; без /ask, без сети, процесс завершился exit 0, stdout/stderr — в evidence).

## Что видно на кадре (read-only просмотр через read_image)
1. **Сайдбар (слева)**: компактная красная плашка «Комната не готова» (DANGER_TINT, красный текст) — одна короткая строка без «временно»; под ней сворачиваемый «▸ Подробности» и кнопка «Проверить снова». Красная правда на месте, ничего не скрыто; полных «временно не готова» в сайдбаре больше нет.
2. **Верхний чип (справа вверху)**: «комната: временно не готова» с красной точкой — полная формулировка ровно один раз; рядом «мост: ok».
3. **Композер**: поле ввода с тёмным фоном и hint «Напиши сообщение…» (виден, средне-серый, читаемый на тёмном BG, не сливается), кнопка «Отправить» серая (disabled), под полем компактная оранжевая строка «ввод недоступен» (WARN) — без повторения полного предложения «комната не готова».
4. Дублирования полного текста «временно не готова» трижды нет: сайдбар (короткий красный заголовок) + верхний чип (полный) + композер (короткий cue) — как задумано в `docs/UI-READINESS-WARNINGS-R0.md`.

## Guard-тесты (gnu, TEMP=target/tmp/t391)
- `bin-t524-reg.log`: `cargo test --bin herness-ui t524` — **1 passed** rc0 (`t524_readiness_warning_not_word_duplicated_but_kept`).
- `lib-t524-reg.log`: `cargo test --lib t524_placeholder_contrast_tests` — **1 passed** rc0 (TEXT3/BG ≥4.5).
- Ранее (T-524): blend_over 2/2, cargo check --bins rc0.

## Честные границы
- Это **один статический offscreen-кадр** после 9-секундной задержки; не live CUA, не реальные клики/ввод/скролл, не проверка динамического исчезновения предупреждения после восстановления комнаты; НЕ деплой и НЕ трогал активный GUI/root.
- Кадр снят с temp-home без комнаты (не-готова комната реально детектится fast path: room-check.json отсутствует/не ok → deep check в фоне; к моменту кадра статус «не готова»).
- Измеренный «placeholder» контраст — визуальная оценка + токен-тест TEXT3 на BG ≥4.5; точный pixel-замер цвета рендера в этом кадре не выполнялся (рендер egui/фон). Палитра не менялась.
- 1844×1080 — физический размер изображения из egui (screen 1475×975 @ DPI 1.25); это не 1280×720/1536×864 из T-377 full-live требования.
- Замеченные обрезанные края: внизу мелкий красный пеленг-полоска над композером и верхняя строка чипа у правого края «…ток.» — обрезано по ширине; не относится к readiness-предупреждениям (существующий layout).
'''
open(r'C:\111\herness\lab\reports\T-524-VISUAL.md','w',encoding='utf-8').write(report)
evid=[{"kind":"file","ref":"lab/tasks/T-532-evidence/not-ready-t532.png","sha256":sha(png)},{"kind":"file","ref":"lab/reports/T-524-VISUAL.md","sha256":sha(r'C:\111\herness\lab\reports\T-524-VISUAL.md')},{"kind":"test","ref":"lab/tasks/T-532-evidence/bin-t524-reg.log","rc":0,"sha256":sha(os.path.join(ev,'bin-t524-reg.log'))},{"kind":"test","ref":"lab/tasks/T-532-evidence/lib-t524-reg.log","rc":0,"sha256":sha(os.path.join(ev,'lib-t524-reg.log'))},{"kind":"command","ref":"lab/tasks/T-532-evidence/build-gnu.log","rc":0,"sha256":sha(os.path.join(ev,'build-gnu.log'))}]
res={"verdict":"PARTIAL","reason":"Fresh offscreen screenshot rendered by gnu herness-ui post-T-524 shows compact red sidebar «Комната не готова» + Подробности/Проверить снова, full top chip «комната: временно не готова», composer cue «ввод недоступен», visible readable placeholder; no triple full wording; gnu guard tests t524 bin 1/1 + lib 1/1 rc0. One static frame, not live CUA; no deploy.","evidence":evid,"limitations":"One offscreen frame after 9s delay in temp-home; not live CUA (no interactions); image 1844x1080 at DPI 1.25; no pixel-level color measurement of rendered hint; active GUI untouched; no deploy.","ui_evidence":"Visual: PASSED on one offscreen frame not-ready-t532.png (sidebar compact red + Подробности + Проверить снова, top chip full, composer cue, placeholder visible) — not live screenshots at 1280x720 etc; Interaction: not run (no live CUA, static frame only); Usability: not run; live CUA not run — limitation. Evidence: lab/tasks/T-532-evidence/not-ready-t532.png sha256 "+sha(png)+"; report lab/reports/T-524-VISUAL.md; tests bin-t524-reg.log 1/1 + lib-t524-reg.log 1/1 rc0; source herness-ui-rs/src/app.rs, src/theme.rs.","agent_impact":"no","agent_note":"не влияет: только отчёт-визуальная проверка, код не менялся"}
json.dump(res,open(r'C:\111\herness\lab\tasks\T-532-result.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('written')
