# T-170 — a11y follow-up после T-168 (audit + точечные фиксы, без deploy)

**Статус:** PASS (follow-up; не полный Wave-2 M4). UI base HEAD `7ceb3e2`
(T-168); active GUI/root/keys/intake и deploy не затронуты.

## Findings (severity) и фиксы

| ID | Severity | Finding | Действие |
|----|----------|---------|----------|
| A-170-1 | P1 | Icon-only кнопки `×` (5 закрытий правых панелей, dismiss уведомления, удаление вложения) и `+` меню имели AccessKit name только из символа; custom-поле ask-user не имело явного accessible name | Исправлено: `a11y::name_button`/`name_text_input` (`WidgetInfo::labeled`, Role::Button/TextInput); 5 закрытий → «Закрыть панель», dismiss → «Скрыть уведомление», вложение → «Убрать вложение», `+` → «Меню действий…», поле → «Свой ответ: <prompt>». |
| A-170-2 | P1 | Два слайдера в «+» (лимит раундов цель/continuous) были `add_sized(..., [140,20])`/`[130,20]` — высота 20 px ниже floor 28 и WCAG 2.2 2.5.8 (24) | Исправлено: высота обоих слайдеров = `a11y::MIN_TARGET_PX` (28). |
| A-170-3 | P2 | Нет полного аудита всех виджетов и screen-reader прогона; overlay подсказки не является modal focus-trap (Tab может уйти под overlay) | Не исправлялось в этом срезе; зафиксировано как граница. |
| A-170-4 | Info | Contrast-пары новых элементов не были отдельно проверены | Добавлен тест `shortcut_overlay_colors_pass_contrast_on_its_surface`: TEXT/TEXT2/ACCENT/FOCUS на S3 ≥4.5; существующие theme WCAG-тесты зелёные. |
| A-170-5 | Info | 115/150% не были сняты; 150% overlay проверен | Сняты 100/115/130/150% temp-скриншоты; 150% подсказка целиком помещается, обрезки/наезда не видно. |

## Измерения и фокус

- AccessKit in-process harness на `ask_cards_block` и `plan_block` (egui
  `enable_accesskit`, production `typography::apply`): все интерактивные
  узлы (Button/CheckBox/TextInput) имеют непустой accessible name; plan
  disclosure имеет видимый summary; measured bounds ask-формы ≥28 px.
- Tab focus test: синтетический `egui::Event::Key(Tab)` в RawInput (не CUA)
  переводит фокус на именованный интерактивный контрол ask-формы.
- Default egui Tab/Shift+Tab идёт по порядку widget tree; в ask-форме порядок
  options → custom → skip → send/skip-card/answer-all. Focus-trap у overlay
  нет (A-170-3), reorder/ручной keyboard-прогон не делались.

## Честные границы

- Ручные CUA-клики и реальный ОС-ввод не выполнялись
  (`APP_APPROVAL_UNAVAILABLE`, approval prompts отключены, без обхода).
  Tab-тест — in-process `egui::RawInput`, не физическая клавиатура.
- Screen-reader/NVDA/Narrator/VoiceOver полноценно не прогонялись;
  AccessKit-аудит — in-process проверка дерева имён/ролей, не замена
  screen-reader-тесту.
- «All hit-target»: статический инвентарь явных размеров + измерение
  интерактивных узлов ask-формы; не все поверхности приложения измерены.
  Компактные табы/крестик 28–30 px; spinner/progress/6px-полосы — hover-only,
  не интерактивные цели. Contrast-тесты проверяют токены, не каждый
  рендер/антиалиасинг.
- 115/150% сняты для shortcuts-overlay; plan/ask 130% — из T-168/T-170,
  100% ask — из T-168/T-170. Не проверялись все масштабы всех панелей.
- Wave-2 M4, полный WCAG-аудит, screen-reader-полный прогон, focus-trap,
  reorder, drag — вне среза.
- Active GUI PID 28424, active `herness-ui.exe` sha256 `532c0f17…`, root/keys/
  intake не менялись; deploy/release/tag не выполнялись. Temp demo показывает
  «комната временно не готова» из-за temp root; live-провайдер не запускался.

## Tests / evidence

- lib **138/138** (137 у T-168 + contrast-тест), bin **4/4** (T-161 2 +
  T-170 AccessKit audit + Tab focus), `cargo check --bin herness-ui` ok.
- Temp screenshots: `C:/111/herness-lab/results/E2E-PERIODIC/T-170-20261216/`
  (a11y-shortcuts-100/115/130/150.png), temp exe
  `C:/Users/Admin/herness-ui-t170-temp/herness-ui-t170.exe` (not active).
- Логи/хэши: lab/tasks/T-170-evidence/; result: lab/tasks/T-170-result.json.
