# T-176 — modal focus-trap overlay «Клавиатура и фокус» (P2 T-170)

**Статус:** PASS (targeted safe fix; без deploy и без active-изменений).
UI base `6d1b6a1`; T-173 candidate остаётся отдельным и готовым к
owner-approved deploy.

## Что изменено

- `ShortcutsHelpState` (в `herness_ui::a11y`): хранит `open` и
  `return_focus = ctx.memory(focused)` на момент открытия. Закрытие
  `close(ctx, true)` возвращает фокус на сохранённый widget; `close(ctx, false)`
  используется только для Ctrl+K (фокус уходит в composer).
- `handle_keys`: F1 по-прежнему открывает/закрывает; Esc закрывает только
  пока overlay открыт и восстанавливает фокус. Обычный Esc вне overlay
  продолжает закрывать right panel/plus-menu как раньше. Ctrl+K в app:
  `shortcuts_help.close(ctx, false)` + `request_focus=true` — composer, не
  старый widget.
- `render_shortcuts_overlay` — тот же read-only overlay (стиль/текст/кнопка
  «Закрыть (Esc)») теперь:
  * consumes `Tab`/`Shift+Tab` пока открыт;
  * просит фокус на кнопке закрытия каждый кадр, поэтому даже если
    egui begin-pass успел переместить фокус, итоговый focus остаётся на
    overlay-кнопке; фоновая кнопка «Фон» не получает фокус;
  * возвращает `close_clicked`; app закрывает с restore.
- Открытие через F1 и пункт «+» → Команды → «Клавиатура и фокус» использует
  один и тот же `ShortcutsHelpState`; пункт меню захватывает focus до закрытия
  меню. `render_shortcuts_overlay_with_id` добавлен для теста (возвращает Id
  кнопки закрытия; egui Areas могут не попадать в корневой AccessKit delta).

## Тесты (egui synthetic, in-process)

- `t176_modal_traps_tab_closes_esc_and_restores_focus` (lib):
  фоновая кнопка получает focus → `open()` запоминает Id → overlay-кнопка
  получает focus → 5× Tab/Shift+Tab (RawInput Key events) не выводят фокус
  из overlay → Esc закрывает и возвращает ровно прежний Id → F1 открывает/
  закрывает с возвратом → Ctrl+K-путь `close(false)` не восстанавливает
  старый focus (app затем ставит composer focus). Проверки идут по egui
  memory focus Id (это точный in-process focus state), не по CUA.
- Все прежние T-170 AccessKit tests (ask/plan names, measured bounds, Tab
  focus) остаются зелёными; T-161 ask/refresh и T-152 plan tests тоже.
- lib: **139/139** (было 138 + T-176 test); bin: **4/4**;
  `cargo check --bin herness-ui`: ok.

## Temp evidence

- Скриншоты (temp exe `C:/Users/Admin/herness-ui-t176-temp/herness-ui-t176.exe`,
  не active): `C:/111/herness-lab/results/E2E-PERIODIC/T-176-20261217/` —
  `a11y-focus-trap-100.png`, `a11y-focus-trap-130.png`,
  `a11y-focus-trap-150.png`. Overlay показан через demo-hook
  `HERNESS_UI_DEMO_SHORTCUTS=1`; это не ручной F1.
- Логи/хэши: lab/tasks/T-176-evidence/; result: lab/tasks/T-176-result.json.

## Честные границы

- Ручные CUA-клики и реальный ОС-ввод не выполнялись
  (`APP_APPROVAL_UNAVAILABLE`, approval отключены, обход не применялся).
  Tab/Esc/F1 synthetic `egui::RawInput` — не физическая клавиатура.
- Focus-trap покрывает keyboard Tab/Shift+Tab и удержание фокуса на
  единственном контроле overlay; это не полный modal-контракт для мыши/
  screen-reader и не блокирует pointer-события фона за пределами overlay.
- Нет screen-reader/NVDA/Narrator/VoiceOver, нет полного WCAG-аудита;
  AccessKit для overlay Area не использован в этом тесте (memory focus
  проверен точно; T-170 AccessKit имена ask/plan сохранены).
- Если до открытия фокус не был ни на одном widget, возвращать нечего:
  restore — no-op (обычный запуск ставит фокус в composer/плюс-меню).
- Ctrl+K намеренно НЕ возвращает старый фокус, а фокусирует composer —
  это сохранённый контракт T-168. F1/обычная навигация не менялись.
- Active GUI PID 28424, active `herness-ui.exe` sha256 `532c0f17…`, root/keys/
  intake не менялись; deploy/release/tag нет; T-173 candidate не заменялся.
