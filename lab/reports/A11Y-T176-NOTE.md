# A11Y-T176 — разбор падения `t176_modal_traps_tab_closes_esc_and_restores_focus`

**Дата:** 2026-12-19 (сессия фонового воркера, область `herness-ui/`)
**Статус:** исправлено, тест-харнес, не баг a11y.

## Симптом

`cargo test --lib a11y` → 1 падение:

```
thread 'a11y::tests::t176_modal_traps_tab_closes_esc_and_restores_focus' panicked at
epaint-0.38.0/src/textures.rs:337:9:
Dropped TexturesDelta with 1 unapplied deltas. Deltas need to be handled.
If you want to drop this intentionally call `clear` before dropping.
```

## Корневая причина

Это `debug_assert!` в `Drop` для `epaint::textures::TexturesDelta`. `ctx.run_pass`
возвращает `FullOutput`, у которого поле `textures_delta` несёт частичные
обновления атласа шрифтов: `ContextImpl::end_pass` (egui-0.38.0/src/context.rs:3190)
кладёт туда `tex_mngr.set(TextureId::default(), font_image_delta)` всякий раз,
когда за кадр растеризовался новый глиф (русский текст оверлея — «Закрыть (Esc)»,
«Клавиатура и фокус» — и фоновой кнопки «Фон»).

В проде дельту забирает painter (`textures_delta.append(...)` в рендер-бэкенде).
В headless-тестах painter'а нет: `FullOutput` просто дропается, и `debug_assert!`
в debug-сборке (`cargo test`) паникует на первом же кадре с новым глифом.
Это чисто проблема тест-харнесса — сам тест a11y-логики (trap Tab, Esc, restore
focus) до падения не доходит только по этой причине; все его ассерты прошли
после фикса.

## Почему не баг приложения

- Все остальные тесты в `herness-ui/src/app.rs` (десятки `ctx.run_ui`/`run_pass`) уже
  следуют конвенции: `out.textures_delta.clear()` или `out.drop_without_applying_deltas()`
  (пример — `src/composer.rs:497` `out.drop_without_applying_deltas()`).
- `modal_frame` в `a11y.rs` был единственным headless-прогоном без этой строки.
- Ассерты теста не ослаблялись: меняется только утилизация `FullOutput`, которую
  никто не читает.

## Изменение

`herness-ui/src/a11y.rs`, функция `modal_frame` (~строки 283–301): после
`ctx.run_pass` добавлено

```rust
out.textures_delta.clear();
```

с комментарием, почему это нужно. `mut` добавлен к `out`. Никакой логики
оверлея, фокуса или клавиш не тронуто.

## Проверка

- `cargo test --lib a11y` → 4 passed, 0 failed.
- `cargo test --lib` (весь herness-ui) → **242 passed, 0 failed**, 0 ignored.

## t170

`cargo test --lib` включает `app::tests::t170_*` (accesskit-аудит имён
ask/plan, tab-фокус) — все проходят, аналогичного epaint-падения нет.
