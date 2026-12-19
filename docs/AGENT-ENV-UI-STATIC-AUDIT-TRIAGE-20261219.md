# AGENT-ENV-UI-STATIC-AUDIT-TRIAGE-20261219 — разбор «Herness UI: статический обзор и план проверки»

**Источник:** `docs/audits/HERNESS-UI-STATIC-REVIEW-AND-TEST-PLAN-20261219.md` (копия из `C:\Users\Admin\Downloads\herness-ui-статический-обзор-и-план-проверки.md`), 229 строк, SHA-256 `361619167A11D90B3C01712C9415AC11876FE95BF5B0A76DF528A766103B9339`. Метод — статический разбор `herness-ui` на `6fdbec3c`, независимый пересчёт контраста, WCAG/NN/g/Fitts; **приложение не запускалось, скриншоты не получены**. Связанные: `docs/AGENT-ENV-UI-CODE-AUDIT-TRIAGE-20261219.md`, `docs/AGENT-ENV-UI-AUDIT-TRIAGE-20261219.md`, `docs/UI-IMPACT-POLICY.md`.

**Правило владельца:** все аудиты сохраняем; ни один пункт не отбрасываем без обоснования; полезное — в задачи/план. Это триаж; подтверждённые в коде факты ≠ подтверждённый UX-эффект.

## 1. Резолюция

Статический обзор **принят** как независимая проверка. Он подтверждает сильную базу (токены/контраст, reduced motion, focus trap F1, 36px target, честные прочерки, изоляция periodic_ui_probe) и добавляет **новый P0: необратимые удаления задачи/расписания без подтверждения/архива/отмены, молчаливый `let _ = save()`** — это первый минимальный фикс. Также принимаем массовую отправку ответов, структурированные ошибки, IA/D-124, роли/чип модели, фокус-контраст, дублирование активности/терминов, доступные имена/узкую шапку/доки.

**Согласование с предыдущим code-review:** его расчёт 0px при 960@150% — это геометрия по чистым функциям; данный аудит справедливо говорит, что без запуска нельзя называть её подтверждённой поломкой. Не противоречие: T-381 сначала воспроизводит матрицу headless, затем runtime. Все замечания сохраняются.

## 2. Посекционный разбор

| Пункт источника | Триаж/решение |
|---|---|
| §1 вопрос: открыть UI, нажимать, скриншоты; динамика недоступна; честно статический разбор | **Confirmed limitations.** T-374/T-381 — live CUA/Windows проверка; не заявлять динамику без неё. |
| §2.1 P0 удаление задачи: `BoardAction::Delete` → `Board::delete` (app.rs 2911–2912, 3010–3018, board.rs 623–643), без подтверждения/архива/отмены; расписание — `retain`, 3917–3932; сохранение `let _ = self.store.save()` — ошибка не видна | **Confirmed by code audit → новый T-385 (P0).** Единый шаблон для задачи и расписания: подтверждение с именем/последствиями, отмена по умолчанию, архив где возможно, заметное «Отменить»; `save()` error surfaced, не маскировать. Task in progress cannot be deleted. |
| §2.2 P1 массовый ответ: кнопка «Ответить все открытые» внутри каждой карточки, нет count/подтверждения; пустые поля = пропуск, пояснение 12px DIM < 13px | **Confirmed by code audit → T-386.** Одно массовое действие над списком «Ответить на N открытых», preview «X ответов, Y пропусков», подтверждение, блокировка во время отправки, результат по каждой; submit основная, пропуск вторичная; текст ≥13px, не цветом. |
| §2.3 P1 ошибки: `human_error` по подстроке «комната/не готова/readiness»; остальное → «сервис недоступен, повтори»; ошибки прав/диска/отсутствующей задачи диагностируются неверно | **Confirmed by code + T-382.** Перейти на structured error type: причина, понятное объяснение, следующее действие; исходная диагностика в «Детали»; автоповтор только для временных; «повторить» не для refusal. |
| §2.4 P1 IA/D-124: plus_menu смешивает файлы, Goal, Continuous, single-shot, команды, справку, модель/effort; TTFT/LLM/tok/s/PASS/FAIL на главных поверхностях; предложены 4 зоны «Мои дела», «Результаты и решения», «Сейчас выполняется», «Детали» | **Confirmed direction → T-383/T-374.** Не редизайн без сравнения с реальными сценариями; human-first default, технические детали в «Детали», внутренний мир агента по запросу. |
| §2.5 P1/P2 роли сообщений: README обещает подписи «Вы»/«herness», в коде владелец справа без подписи, агент plain без карточки/подписи; положение/цвет единственный носитель смысла; добавить явные подписи или исправить docs/комментарий | **Confirmed + новый T-387.** Add accessible role/name to each message; explicit compact labels or documented decision; no color-only. |
| §2.5 чип модели: клик открывает плюс-меню и прокручивает к модели; меню говорит, что модель/усилие пока не пробрасываются в комнату; настройки UI vs модель комнаты неясны | **Confirmed → T-387.** Разделить read-only «Модель комнаты» и локальные настройки; неработающие выборы отключить с объяснением или подключить; никакого ложного единства. |
| §2.6 P2 контраст: основные TEXT/TEXT2/TEXT3 на BG/S1/S2/S3 >4.5; verdict badge текст/фон 4.715–6.3745; TEXT_CAPTION на S3 4.4289 (уже помечен недопустимым); focus рамки композера #48484A/BG 1.9985, focus vs nonfocus 1.5062; FOCUS #9BB1CC/BG 8.2973; focus 1px в app.rs 5634–5639 | **Accepted as measurements → T-388/T-378.** Не глобально осветлять границы; проверить FOCUS 2px/другой индикатор для композера; не использовать TEXT_CAPTION на непроверенных поверхностях; WCAG non-text 3:1 ориентир/исключения; focus appearance — AAA ориентир, не заявлять AA. |
| §2.7 P2 активность и терминология: render_live_run + render_activity_strip для незавершённого прогона — риск дубля спиннера/статуса/времени; тон «Задайте задачу» vs «Напиши/попробуй», `ok/off` в шапке, PASS/FAIL в метаданных; PENDING_TEXT дублирует «ожидает ответа» | **Confirmed direction → T-382/T-384.** Один главный индикатор; details — телеметрия; единый русский регистр; русские verdict labels в ленте, raw PASS/FAIL в деталях; reduced-motion сохранить. |
| §2.8 P2 доступность: primary_btn allocate_exact_size/painter без widget_info/name_button; AccessKit-тесты покрывают ask/plan, не весь UI; project name обрезается до 12, ×/+ зависят от hover-tooltip; WCAG 24×24, name/role/value; header 900–960/130–150% overflow static not proven; DESIGN.md устарел (нет вложений/Goal/таймера), Cargo.toml вне репо; WCAG2ICT рекомендательный для native | **Confirmed risks → T-387/T-388/T-378/T-384.** Accessible names on primary_btn and all custom controls; test with keyboard/screen-reader; target sizes measured; narrow header/zoom in T-381/T-374; docs sync T-384; language «ориентир WCAG», не сертифицирован. |
| §3 что уже хорошо: contrast tokens/tests; reduced motion setting+SPI+env; modal focus trap; 4 text scales; Inter/JetBrains Mono; min target 36px; honest dash; disclosure details; screenshot flags; isolated periodic_ui_probe temp root | **Confirmed; сохранить.** Periodic probe isolates but only screenshot-by-timer, does not click — T-374 adds real interaction. |
| §4 ход анализа/решения D-124; Fitts; error prevention; progressive disclosure; WCAG as measurement not style | **Accepted as direction.** |
| §5 перенос исследований: Fitts not justify endless buttons; error prevention before polite message; progressive disclosure; WCAG measurable not style; heuristics hypotheses not A/B | **Accepted.** |
| §6 Открытые вопросы 1–6 | **См. §2 ниже** — решения/следующие шаги. |
| §7 (8.1) Первое минимальное исправление: только после отдельного одобрения — тесты удаления (cancel no change, confirm exactly one, undo restores, save refusal visible), затем общий confirm/архив/undo/ошибки; переименовать ручное завершение в «Завершить вручную без проверки»; прогнать Windows-тесты и screenshots before/after | **Принято как T-385 (P0).** Сначала падающие regression-тесты, затем мини-fix. «Завершить» сейчас = пустые verdict/evidence — не PASS; переименовать, подтверждение. |
| §8.2 Матрица интерактивной проверки Windows: базовый 1180×780 @100%; узкое 900×600 / 900–960 / 130–150%, длинные имена; удаление; ручное завершение; массовые ответы; ошибки; клавиатура/screen reader; движение и модель | **Accepted → T-374/T-381/T-385/T-386/T-387/T-388.** Все сценарии — в UI audit checklist; live CUA обязателен. |
| §8.3 `herness-ui.exe --screenshot ...` only screenshot by timer; need real interactive with isolated temp root | **Confirmed.** T-374 uses live interaction; screenshot probe remains visual-only. |
| §9 источники/достоверность | **Acknowledged.** Code static facts ≠ UX effect; WCAG2ICT advisory. |
| §2.6 etc. Claim that layout break at 900-960 is unproven | **Accepted nuance:** previous 0px is calculation candidate; repro headless first (T-381), then runtime. |

## 2. Ответы/решения по открытым вопросам

1. **Какие три действия владелец делает чаще всего.** Нужно наблюдение/владелец; пока T-374 собирает сценарии и метрики. Не выдумывать. Top likely ответить/принять/изменить задачу — проверить.
2. **Удаление: подтверждение или архив+отмена?** Принимаем более безопасный: подтверждение + архив/отмена (где осуществимо) + заметный undo; для расписания тот же уровень обратной отмены. T-385.
3. **Ручное завершение — отдельный статус «Без проверки»?** Принять: явная подпись «Завершить вручную без проверки» + подтверждение; не считать PASS. Отдельное поле/статус — по согласованию с T-347, не придумывать новый `done` shortcut. T-385/T-362.
4. **Настройки модели/усилия — комната vs UI.** Разделить: read-only «Модель комнаты», локальные настройки UI; неработающие выборы отключить с объяснением. T-387.
5. **Поддерживаемые Windows/DPI/screen reader.** Не заявлять; T-374/T-378 сначала измерить, затем зафиксировать supported matrix; WCAG2ICT advisory.
6. **Формальный внутренний стандарт WCAG 2.2 AA + AAA-ориентиры?** Принять как ориентир/цель с оговоркой native и без сертификации; T-378. Не обещать AAA.

## 3. Задачи

**Новые:**
- **T-385 — P0 destructive actions / manual completion safety.** Удаление задачи/расписания: подтверждение, имя+последствия, отмена/архив, undo, видимый save-error; тесты; «Завершить вручную без проверки».
- **T-386 — P1 mass reply to open cards safety.** Один global bar с count/preview, confirm, block double-submit, per-card results, 13px warning, action weights.
- **T-387 — P1/P2 message roles + model chip honesty + accessible names/controls.** Явные подписи/accessible name сообщений; разделить модель комнаты/локальные настройки; отключить нерабочие; проверить keyboard/screen reader; long project names/×/+.
- **T-388 — P2 composer focus/borders contrast + blended token tests.** FOCUS 2px etc; TEXT_CAPTION on S3; focus vs nonfocus; contrast tokens; tests.

**Обновить:**
- T-382 — добавить structured error, role labels, activity duplicates/terminology.
- T-383 — add proposed four-zone IA, plus menu, telemetry, model chip? (model chip in T-387).
- T-384 — docs drift DESIGN.md/Cargo.toml, roles in README, focus/visual misc.
- T-378 — add composer focus contrast, TEXT_CAPTION on S3, focus/nonfocus 1.5; native WCAG2ICT language.
- T-374 — add Windows interactive matrix from §8.2; note periodic screenshot doesn't click.
- T-381 — add 900×600, 900–960, 130/150%, long project names, header overflow; first headless repro.
- T-379 — board archive still pending; unaffected.

**Не делаем сейчас:** глобальный редизайн, новые агенты/права, авто-ретраи refusal; не считать статический аудит доказанным runtime UX.

**Ни один пункт 229-строчного обзора не отброшен.** Все замечания/вопросы/матрица сохранены; реализации не заявляются.
