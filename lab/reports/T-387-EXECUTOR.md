# T-387 — UI P1/P2: message roles (Вы / herness), model chip honesty, accessible names for primary controls, README alignment

**Status: PASS (tested local slice, herness-ui-rs commit `79d4b29`).** No deploy to active prod/GUI/root; no keys/secrets; local commit only, not pushed. Only `herness-ui/src/app.rs` touched.

## Findings (UI static audit 4.5/4.8; H-027)
- README says «Вы» / «herness», but the code had **no visible role labels** at all: owner messages were distinguished only by right alignment/user-bubble color and agent replies by absence of a frame — meaning depended on color/position.
- `primary_btn` is painted with `ui.allocate_exact_size` + `painter.text()` and returned a raw `Response`: **no `widget_info`**, so screen readers/AccessKit saw an unnamed control and no disabled state.
- Plus menu header showed «Модель комнаты (общая для всех ячеек): …» next to the **clickable** effort buttons «low/high/max» although effort is never passed to the room (E-010) — a control that looks wired but is not. Settings panel had the same non-working effort selectors.

## Implemented (app.rs only, minimal)
- **Explicit text role labels**: `user_bubble` paints a compact «Вы» label above the user bubble; `assistant_bubble` paints «herness» above the response. Meaning no longer relies on color/alignment; README statement is now true in UI.
- **`primary_btn` accessible name + state**: after the custom allocation the response gets `widget_info(|| WidgetInfo::labeled(WidgetType::Button, enabled, text))` — screen readers get the visible label; disabled buttons report disabled. Painted visuals/focus ring unchanged; the existing custom focus is untouched.
- **Model chip honesty (H-027)**: plus-menu now says «Комната (только чтение): <BRIDGE_MODEL_LINE> · фактическое усилие <effort>» and explains room model is fixed server-side and not driven by this window; effort row is wrapped in `add_enabled_ui(false, …)` with a hover explanation «Недоступно: значение не передаётся комнате; выбор отключён…». Vision-model list header explains it is a local vision fallback, not the room model.
- **Settings panel honesty**: vision model selection now persists via `store.save()` with `save_error_text` on failure and caption «Vision-модель (локальная настройка) … это НЕ модель комнаты»; reasoning-effort selection is disabled with explanation «не поддерживается комнатой — сохранённое значение не действует».

## Evidence (lab/tasks/T-387-evidence; rc/sha256 in result)
- `bin-t387-ui.log` — `cargo test --bin herness-ui t387`: **2 passed**:
  - `t387_message_roles_are_explicit_text_labels` — real `user_bubble` + `assistant_bubble` painted shapes contain text labels «Вы» and «herness»; user text follows «Вы», answer follows «herness».
  - `t387_primary_btn_has_accessible_name` — AccessKit tree for real `primary_btn("Отправить", true)` and `primary_btn("Недоступно", false)` has labeled Button nodes «Отправить» (disabled=false) and «Недоступно» (disabled=true).
- `bin-t386-reg.log`, `bin-t391-reg.log`, `bin-t392-reg.log`, `bin-t393-reg.log` — prior UI gates pass.
- `build-bins.log` — `cargo build --bins` rc 0.
- `lib-full.log` — **216 passed / 1 failed** (`t176_modal…` pre-existing epaint Dropped TexturesDelta).
- `bin-full.log` — **28 passed / 2 failed** (pre-existing `t170_*` epaint texture-delta tests).

## Limitations
- No live desktop screenshot/CUA; verified by real headless egui shapes + AccessKit tree.
- Long project names/×/+ targets & general tooltip audit partially covered (primary_btn named; other custom-painted controls not re-audited; phase-shortened on time).
- Effort controls disabled rather than removed: still appear as disabled controls with explanation (intentional: no false working control, state remains visible).
- Tests ran with `TEMP/TMP=target	mp	391` (sandbox os error 5 on default temp).
