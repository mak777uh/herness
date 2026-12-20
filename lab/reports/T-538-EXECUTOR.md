# T-538 — P1 UI contrast fix: placeholder hint contrast (slice 1)

**Verdict: PARTIAL** (herness-ui-rs commit `64c403d`, `herness-ui/src/app.rs`; один offscreen-кадр, пиксельный замер; не live CUA, деплоя нет).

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
