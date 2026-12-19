# AGENT-ENV-UI-REVIEW-ARTIFACT-TRIAGE-20261219 — интеграция UI-Review 19.12 (UR-01..20)

**Источник:** сообщение владельца с артефактами (19.12.2026): реестр `UI-REVIEW-2026-12-19.md`, инструмент `ui_style_check.py`, патчи P1–P3. Сохранено в UI-репо:
- `C:\111\herness-ui-rs\docs\UI-REVIEW-2026-12-19.md`
- `C:\111\herness-ui-rs\tools\ui_style_check.py`
- baseline JSON: `C:\111\herness-ui-rs\docs\ui-review-2026-12-19.json`

Это **статический** артефакт: рантайм-кликов/скриншотов нет; Rust-тесты из патчей — NOT_RUN. Общий источник-копия контекста: `docs/AGENT-ENV-UI-CODE-AUDIT-TRIAGE-20261219.md`, `docs/AGENT-ENV-UI-STATIC-AUDIT-TRIAGE-20261219.md`.

## 1. Что сделано сразу

- Артефакт-реестр и инструмент положены в UI-репо (без переписывания чужих файлов); baseline запущен на текущем UI HEAD `3c943c7` (не ровно `6fdbec3`):
  - **overall FAIL** (ожидаемо, инструмент fail-closed).
  - **census FAIL**: 476 текстовых `px()`, **234 off-token** (полный src всех файлов; в исходном аудите — 242/23 только app.rs; рост ожидаем после T-360/T-361).
  - **contrast PASS**: 26 пар, 0 ниже 4.5.
  - **layout FAIL**: 2 zero/negative, 7 narrow (<200pt) — порт геометрии parity-guard (векторы composer.rs) прошёл.
  - **font FAIL**: avg RU char 8.66px @16, CPL 88@760 / 79@680, clip «ПОДТВЕРДИТЬ ВЫПОЛНЕНИЕ» −31.9px.
  - **`--inject`**: все 4 секции FAIL, exit 1. (fontTools установлен локально в Python-окружение для этого прогона; не добавлен как зависимость проекта.)
- Инструмент — диагностический/ночной до фиксов UR-06/UR-14; не включать блокирующим CI-шагом до устранения ложных/реальных нарушений (инструкция самого артефакта). `--inject` — обязательный контроль.

## 2. Реестр UR → задачи (ни один пункт не потерян)

| UR | Что | Задача/решение |
|---|---|---|
| UR-01 | авто-сворачивание при потере фокуса; нет тумблера | **T-380**. Lead-решение по умолчанию: не сворачивать (setting visible), A/B счётчик restore-циклов. Ранее D-124/аудит приоритет — согласовано. |
| UR-02 | нет системного сигнала завершения; opt-in FlashWindowEx/toast | **T-380**. |
| UR-03 | первый план занят TTFT/LLM/usage/dev-чипами; D-124; home «мои дела↔результат» | **T-383**, **T-374**. Направление human-first; не менять на редизайн без прототипа/замера. |
| UR-04 | god-menu (файлы/форма/Continuous+slider/команды/модель) | **T-383**. |
| UR-05 | клик по «Истории» молча заполняет композер | **T-383**. |
| UR-06 | узкое окно + правая панель → 0pt; relief <200; headless-гейт | **T-381**. Prereg/kill: если screenshot 900×600@150% после фикса не показывает ленту ≥200pt — откат. Порт допускает zoom→logical; подтвердить runtime. |
| UR-07 | панели фиксированы, не сворачиваются; Ctrl+B drawer / память | **T-381**. |
| UR-08 | 88 CPL @760 vs 45–75; 680→79 | **T-381/T-384**. Lead-решение: измерять CPL и проверить 680 для прозы; окончательно — A/B, не декларировать. |
| UR-09 | вкладки проектов статус только цветом; активная теряет статус | **T-382**, **T-378** (shape+color, CVD). |
| UR-10 | human_error 2 строки; refusal → «сервис недоступен/повторить» | **T-382**. structured ErrorKind. |
| UR-11 | мета `PASS` vs сайдбар «Проверено»; FAIL тихий | **T-382**. один verdict_label + badge. |
| UR-12 | notifications ~28 без cap/TTL/× | **T-382**. |
| UR-13 | confirm: destructive primary, Esc нет, trap нет, DANGER_FILL не используется | **T-382**, **T-385** (удаление/расписание). |
| UR-14 | 23 (полный текущий src 234) off-token размеров; 8.0 Dot | **T-384**. Гейт census → 0 после исправлений. |
| UR-15 | primary_btn ширина по буквам; клип −31.9; galley | **T-384**. Патч P3. |
| UR-16 | «Детали» внутри horizontal_wrapped → узкое тело | **T-384**. |
| UR-17 | хардкод `C:\111\env\secrets\...` в баннере | **T-384**. env path + privacy. |
| UR-18 | нет «Копировать»/времени; автор не объявляется AccessKit | **T-384/T-378**. |
| UR-19 | README «Вы/herness», вход/выход vs ↑/↓ | **T-384/T-378**. |
| UR-20 | пустое состояние только текст | **T-384**. |
| Патч P1 | theme.rs blend_over + blended contrast test | **T-378/T-384**; apply as candidate, NOT_RUN. |
| Патч P2 | composer.rs central_width/feed_needs_relief + ur06_tests | **T-381**; apply, NOT_RUN. |
| Патч P3 | primary_btn galley + width regression | **T-384**. |
| Интеграция гейта | `ui_style_check.py` nightly → CI after UR-06/14 | **T-389** (new) + `--inject`. |
| Три owner-decisions | авто-сворачивание (UR-01), 760→680 (UR-08), home-направление (UR-03) | Принимаю как lead direction: default not auto-minimize; 680 проверить/A-B; human-first — T-383/T-374; окончательные числа — по замеру. Владелец может отменить. |

## 3. Новые/обновлённые задачи

- **T-389 — UI style gate integration + patches.** Add/keep tool (already placed), baseline JSON, apply P1/P2/P3 patches (theme blend contrast, composer relief contract, primary_btn galley) with tests; first run nightly/non-blocking until UR-06/UR-14 fixes, then CI step; --inject mandatory; parity vectors guard drift; docs.
- **T-381** updated: apply P2 relief contract; kill criterion (screenshot 900×600@150% feed ≥200pt else rollback); 900/960/1152/1280/1440/1600 × zoom 1/1.15/1.3/1.5 × right on/off; header wrap; tool baseline.
- **T-384** updated: census currently 476/234 full src (not 23); apply UR-14/15/16/17/18/19/20; P1/P3 patches; after fixes census→0; tool.
- **T-378** updated: P1 blended lock; all 26 pairs currently PASS; do not claim full WCAG.
- **T-382** updated: UR-09..13.
- **T-383** updated: UR-03..05.
- **T-380** updated: UR-01/02.
- **T-381/T-374** updated: dynamic claims remain unproven until headless/screenshot/live.
- **T-389** `ui_impact=yes` (patches change visuals); P1. (If UI code changes only after tests.)

## 4. Честные ограничения

- Исходный аудит измерял app.rs → 242/23; наш full-src baseline 476/234 — не противоречие, а более широкий scope; не выдавать число 23 как текущее.
- Порт geometry: parity vectors passed; zoom→logical — assumption; runtime screenshot required.
- FontTools now installed only in local Python (not repo dependency).
- Rust-тесты из патчей NOT_RUN в этом сеансе; T-389/T-384/T-381/T-378/T-382 делают.
- Do not make UI style check blocking until fixes: current baseline fails; audit itself says nightly first.
- T-379 board>1MiB remains open; T-362 T-361 statuses from separate reports (T-362 PASS from herness-dev; T-361 claimed pending lead live).
