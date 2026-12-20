# UI readiness warnings R0 (T-524)

Observation (read-only offscreen screenshot `ui-home-side-round40.png`): status «комната временно не готова» is shown three times at once: red notice block in the left sidebar, top-right chip «комната: временно не готова», and the orange line next to the composer. The placeholder «Напиши сообщение…» also looks darker than body text.

## Proposed presentation (one primary banner + compact chip)

1. **Primary banner (one place):** the left sidebar notice stays the single detailed place — red tint (`DANGER_TINT`/`DANGER_BORDER`), short title «Комната не готова», collapsible «Подробности» with problems/hints and the «Проверить снова» button. Red state is never hidden or weakened; input remains disabled while room is not ready.
2. **Compact chip:** the top-right status chip carries the full wording once («комната: временно не готова», red dot + neutral text per D-105). No second full sentence elsewhere.
3. **Composer:** instead of repeating the readiness sentence, a short cue «ввод недоступен» (WARN color) stays next to the disabled field. When the room is busy (another run), the composer keeps its specific reason verbatim — that is a different condition and is not deduplicated. Input/send gating logic (`room_ready()`/`blocked_reason`) is unchanged.

## Placeholder contrast (measured, not changed palette)

- Composer hint «Напиши сообщение…» is painted by egui's `hint_text` with the theme hint/text token `TEXT3` (#ADB2B8 on BG #151517). Measured WCAG 2.1 contrast: `placeholder_hint_contrast(BG)` = `contrast_ratio(TEXT3, BG)` ≥ 4.5 (AA normal text), also ≥4.5 on S1 and S3. Unit test `t524_placeholder_contrast_tests::placeholder_contrast_over_bg_meets_4_5` in `herness-ui/src/theme.rs` (uses existing `blend_over`/`contrast_ratio` tokens); it guards against a palette regression that would make the hint look too dark. «Тёмный вид» is therefore a palette/rendering appearance observation, not a failing numeric contrast for TEXT3; no token redecorating done in R0.

## Narrow layout (T-539; successor to T-524-VISUAL-R2)

- At **1024×768 CSS** the inline sidebar disappears. The diagnostic red block, its **«Подробности»** and **«Проверить снова»** are not visible on an offscreen first-open frame. They are drawer content, not an always-visible banner. The drawer is closed on first open.
- Evidence `lab/tasks/T-539-evidence/shot-1024x768.png` (1280×960 physical, 1.25× scale) was captured by the unchanged built `target-t435/release/herness-ui.exe` with an isolated `HERNESS_UI_HOME` and absent temp room. The top chip shows **«комната: временно не готова»** with its red dot at the right edge; it is still fully inside the frame. Readiness is not conveyed by color alone: this is visible text.
- The composer's always-on input is not a successful send. In the `1a9dba5` baseline screenshot the bottom orange line reads **«ввод активен · комната не готова: сообщение сохранится во Входящие (pending)»**. It replaces the older R0 line «ввод недоступен»; the status remains visible beneath the placeholder. This is a *conditional consequence*: nothing is saved while typing. A send/Enter with non-empty text invokes the pending capture; an empty composer cannot submit (`can_send_now`). It does not prove that an item has been saved. Code still refers to the left-hand sidebar for the cause/control; that phrase is not rendered by this screenshot.
- **Gap / not fixed:** message text still refers to the inline sidebar in code, and the first-open narrow frame has no visible inline cause list, explicit Details action, or reset action. Hover diagnosis and settings access are **not yet implemented/verified** for this task. Wide-frame T-534 evidence is not evidence of a narrow-window interaction. Do not claim an accessible Details button/ARIA or a tested keyboard label for T-539.

## Scope / honesty

- Additive slice only: helper + tests in theme.rs, guard test + compact wording in app.rs, this document. No deployment, no active GUI touch, no input-enable logic change, no warning hidden.
- Tests require Cargo with GNU target (host MSVC lacks link.exe); evidence logs in lab/tasks/T-524-evidence; the T-539 slice records only the actual offscreen baseline/static-review evidence, not a new green test run.
- WCAG measurement here is a token-level calculation (not a live screenshot/CUA certification).

## Текущее состояние простыми словами (обновлено T-559)

Если комната не готова, приложение больше не повторяет одну и ту же фразу три раза подряд. Что вы увидите:

- **Широкое окно (сайдбар виден).** Слева — красная плашка с коротким текстом **«Комната не готова»**. Под ней можно раскрыть **«Подробности»** (что именно не так и что сделать) и нажать **«Проверить снова»**. Красное предупреждение не скрывается — оно просто стало короче и одно.
- **Узкое окно (сайдбар скрыт).** Вверху справа остаётся чип **«комната: временно не готова»** с красной точкой. Теперь по нему можно **нажать** — откроется окно **«Подробности готовности комнаты»**: заголовок «Комната не готова», список проблем и подсказок, кнопки **«Проверить снова»** и **«Закрыть»**; закрыть можно и клавишей Esc.
- **Строка у поля ввода.** Вместо длинного повтора показывается короткая подсказка **«ввод активен · комната не готова: сообщение сохранится во Входящие (pending)»** (или «ввод недоступен», если комната занята/проверяется). Это отдельное состояние работы с полем, а не дубль предупреждения.
- **Подсказка в поле ввода («Напиши сообщение…»)** была тёмной: реальный контраст букв на фоне составлял около **2.65:1**. Теперь используется непрозрачный цвет TEXT3 — измеренный контраст **8.54:1** (норма AA для обычного текста — 4.5:1). Цвета остальной палитры не менялись.

### Что пока не исправлено (честно)

- В тексте подробностей ошибка WSL иногда приходит **смешанными байтами**: начало — обычный UTF-8 от Python, а хвост сообщения WSL — UTF-16LE. Из-за этого часть текста выглядит нечитаемо («кракозябры»). Это открытый дефект; проверенного исправления пока нет (см. отчёты ниже). Само окно, кнопки и предупреждение работают.
- Все проверки выше — это **один-два статических offscreen-кадра** и headless-тесты, а не live-CUA-сертификация; активный GUI не деплоился.

### Откуда это известно (отчёты)

- [T-524-VISUAL-R2.md](../lab/reports/T-524-VISUAL-R2.md) — первые кадры 1024×768 и 1280×720, пиксельный замер контраста 2.65:1.
- [T-539-FIX.md](../lab/reports/T-539-FIX.md) — на деле отчёт T-547 «narrow readiness affordance» (headless pointer harness, кликабельный чип и окно подробностей); не визуальный финал T-548.
- [T-539-VISUAL-FINAL.md](../lab/reports/T-539-VISUAL-FINAL.md) — на деле отчёт T-548 (offscreen-кадры с открытым окном «Подробности готовности комнаты»); это не T-539-кадр.
- [T-548-MOJIBAKE-FIX.md](../lab/reports/T-548-MOJIBAKE-FIX.md) — на деле отчёт T-549: попытка CP866-декодирования; кадр не подтвердил фикс.
- [T-549-ENCODING-DIAGNOSIS.md](../lab/reports/T-549-ENCODING-DIAGNOSIS.md) — диагностика реальной кодировки (смешанный UTF-8 + UTF-16LE stdout WSL, stderr пуст); исправление не сертифицировано.
