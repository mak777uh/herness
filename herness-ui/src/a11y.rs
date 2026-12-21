//! T-168: first safe accessibility slice — keyboard shortcut contract + hit-target tokens.
//!
//! This is NOT the full Wave-2 M4 UI system: no new modal workflows, no auto-approval,
//! no destructive keyboard actions. Only discoverable shortcuts and target floors.

/// WCAG 2.2 Target Size (Minimum) is 24x24 CSS px. We keep a stricter floor and
/// document the smallest compact surfaces (tabs/close) at 28–30 px; primary
/// buttons use the existing 36 px comfort target.
pub const MIN_TARGET_PX: f32 = 28.0;
pub const COMFORT_TARGET_PX: f32 = 36.0;
pub const PRIMARY_TARGET_PX: f32 = 44.0;

/// Discoverable keyboard contract for the current UI. Every action is safe:
/// focus/navigation/help only; nothing sends/approves/deletes by a global key.
pub const SHORTCUTS: &[(&str, &str)] = &[
    ("Tab / Shift+Tab", "перейти к следующему/предыдущему элементу (видимое focus-ring)"),
    ("Enter / Space", "активировать выбранный элемент (кнопки, опции, поля)"),
    ("Ctrl+K", "фокус в поле сообщения; ничего не отправляет"),
    ("Enter в поле", "отправить сообщение; Shift+Enter — перенос строки"),
    ("F1", "открыть/закрыть эту подсказку по клавиатуре и фокусу"),
    ("Esc", "закрыть подсказку/меню/правую панель; фокус остаётся в окне"),
];

pub fn shortcuts_text() -> String {
    SHORTCUTS
        .iter()
        .map(|(keys, what)| format!("{keys}: {what}"))
        .collect::<Vec<_>>()
        .join("\n")
}

pub fn meets_min_target(px: f32) -> bool {
    px + 0.01 >= MIN_TARGET_PX
}

/// T-170: give icon-only / ambiguous controls a spoken name without changing
/// their visible label. AccessKit receives the explicit name via WidgetInfo.
pub fn name_button(resp: egui::Response, name: impl Into<String>) -> egui::Response {
    let name = name.into();
    resp.widget_info(|| egui::WidgetInfo::labeled(egui::Role::Button, true, name.clone()));
    resp
}

/// T-170: associate an explicit accessible name with a text input.
pub fn name_text_input(resp: egui::Response, name: impl Into<String>) -> egui::Response {
    let name = name.into();
    resp.widget_info(|| egui::WidgetInfo::labeled(egui::Role::TextInput, true, name.clone()));
    resp
}

/// T-176: state for the safe modal shortcuts overlay. It remembers the widget
/// that had focus before opening and restores it on F1/Esc/button close.
#[derive(Debug, Clone, Default)]
pub struct ShortcutsHelpState {
    pub open: bool,
    pub return_focus: Option<egui::Id>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ShortcutsKeyOutcome {
    None,
    Opened,
    ClosedByF1,
    ClosedByEsc,
}

impl ShortcutsHelpState {
    /// Capture the previously focused widget (may be None if nothing had focus).
    pub fn open(&mut self, ctx: &egui::Context) {
        if !self.open {
            self.return_focus = ctx.memory(|m| m.focused());
            self.open = true;
        }
    }

    /// Close and optionally restore focus. Returns the restored/previous id.
    pub fn close(&mut self, ctx: &egui::Context, restore: bool) -> Option<egui::Id> {
        if !self.open {
            return None;
        }
        self.open = false;
        let previous = self.return_focus.take();
        if restore {
            if let Some(id) = previous {
                ctx.memory_mut(|m| m.request_focus(id));
            }
        }
        previous
    }

    /// T-176 global keyboard contract for the overlay: F1 toggles, Esc closes
    /// only while open and restores focus. Ctrl+K stays in the app handler and
    /// deliberately focuses the composer instead of restoring.
    pub fn handle_keys(&mut self, ctx: &egui::Context) -> ShortcutsKeyOutcome {
        if ctx.input(|i| i.key_pressed(egui::Key::F1)) {
            if self.open {
                self.close(ctx, true);
                return ShortcutsKeyOutcome::ClosedByF1;
            }
            self.open(ctx);
            return ShortcutsKeyOutcome::Opened;
        }
        if self.open && ctx.input(|i| i.key_pressed(egui::Key::Escape)) {
            self.close(ctx, true);
            return ShortcutsKeyOutcome::ClosedByEsc;
        }
        ShortcutsKeyOutcome::None
    }
}

/// T-176: render the read-only keyboard/focus overlay and keep focus on its
/// close control. Tab/Shift+Tab are consumed while open so app widgets behind
/// the overlay cannot receive them; requesting the close button's focus every
/// frame also wins if egui's begin-pass navigation already moved focus.
/// Returns true only when the close button was clicked.
pub fn render_shortcuts_overlay(ctx: &egui::Context) -> bool {
    render_shortcuts_overlay_with_id(ctx).0
}

/// Same render as `render_shortcuts_overlay`, also returning the close button
/// Id so in-process tests can assert the trapped focus target without relying
/// on AccessKit's layer delta (egui Areas may not be in the root delta).
pub fn render_shortcuts_overlay_with_id(
    ctx: &egui::Context,
) -> (bool, Option<egui::Id>) {
    let shift = ctx.input(|i| i.modifiers.shift);
    ctx.input_mut(|i| {
        if shift {
            i.consume_key(egui::Modifiers::SHIFT, egui::Key::Tab);
        }
        i.consume_key(egui::Modifiers::NONE, egui::Key::Tab);
    });
    let mut close = false;
    let mut close_id = None;
    let help_area = egui::Area::new(egui::Id::new("herness-shortcuts-help"))
        .order(egui::Order::Foreground)
        .anchor(egui::Align2::CENTER_CENTER, [0.0, 0.0])
        .show(ctx, |ui| {
            egui::Frame::new()
                .fill(crate::theme::S3)
                .stroke(egui::Stroke::new(1.0, crate::theme::FOCUS))
                .corner_radius(egui::CornerRadius::same(12))
                .inner_margin(egui::Margin::symmetric(16, 14))
                .show(ui, |ui| {
                    ui.set_width(620.0);
                    ui.label(
                        egui::RichText::new("Клавиатура и фокус")
                            .color(crate::theme::TEXT)
                            .strong()
                            .size(crate::typography::px(
                                crate::typography::TypeRole::Title.base_px(),
                            )),
                    );
                    ui.label(
                        egui::RichText::new("T-168/T-176: безопасный срез — навигация, фокус и подсказка. Глобальные клавиши ничего не подтверждают, не удаляют и не отправляют.")
                            .color(crate::theme::TEXT2)
                            .size(crate::typography::px(
                                crate::typography::TypeRole::Meta.base_px(),
                            )),
                    );
                    ui.add_space(6.0);
                    for (keys, what) in SHORTCUTS {
                        ui.horizontal_wrapped(|ui| {
                            ui.label(
                                egui::RichText::new(*keys)
                                    .color(crate::theme::ACCENT)
                                    .monospace()
                                    .size(crate::typography::px(
                                        crate::typography::TypeRole::Meta.base_px(),
                                    )),
                            );
                            ui.add(
                                egui::Label::new(
                                    egui::RichText::new(*what)
                                        .color(crate::theme::TEXT)
                                        .size(crate::typography::px(
                                            crate::typography::TypeRole::Meta.base_px(),
                                        )),
                                )
                                .wrap(),
                            );
                        });
                    }
                    ui.add_space(6.0);
                    ui.label(
                        egui::RichText::new("Фокус-кольцо 2 px (theme::FOCUS); обычные цели ≥36 px, компактные табы/крестик 28–30 px (WCAG 2.2 2.5.8: 24 px). Масштаб текста 100/115/130/150% — в «Настройки».")
                            .color(crate::theme::TEXT2)
                            .size(crate::typography::px(
                                crate::typography::TypeRole::Small.base_px(),
                            )),
                    );
                    ui.add_space(8.0);
                    let close_resp = ui.button("Закрыть (Esc)");
                    close_id = Some(close_resp.id);
                    if close_resp.clicked() {
                        close = true;
                    }
                    // T-176 trap: only one focusable control is in the modal.
                    // If Tab moved focus behind it, bring focus back here.
                    if !close_resp.has_focus() {
                        close_resp.request_focus();
                    }
                });
        });
    // Владелец 20.12.2026: клик по пустому месту вне окна закрывает подсказку клавиш.
    if ctx.input(|i| i.pointer.any_click() && i.pointer.interact_pos().map(|pos| !help_area.response.rect.contains(pos)).unwrap_or(false)) {
        close = true;
    }
    (close, close_id)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn hit_target_floor_is_explicit_and_above_wcag_minimum() {
        assert!(MIN_TARGET_PX >= 24.0, "WCAG 2.2 2.5.8 minimum is 24 CSS px");
        assert!(COMFORT_TARGET_PX >= MIN_TARGET_PX);
        assert!(PRIMARY_TARGET_PX >= COMFORT_TARGET_PX);
        assert!(crate::theme::TARGET_MIN + 0.01 >= COMFORT_TARGET_PX);
        assert!(meets_min_target(28.0));
        assert!(!meets_min_target(24.0), "24 is WCAG minimum, our floor is stricter");
    }

    #[test]
    fn shortcut_help_is_discoverable_and_safe() {
        let text = shortcuts_text();
        for needle in ["Tab", "Shift+Tab", "Enter", "Space", "Ctrl+K", "F1", "Esc"] {
            assert!(text.contains(needle), "missing shortcut {needle}");
        }
        assert!(text.contains("ничего не отправляет"));
        assert!(SHORTCUTS.len() >= 6);
        // No global shortcut promises approval/deletion/sending.
        let lowered = text.to_lowercase();
        for forbidden in ["approve", "одобр", "удал", "отправляет запрос"] {
            assert!(!lowered.contains(forbidden), "unsafe promise: {forbidden}");
        }
    }

    #[test]
    fn shortcut_overlay_colors_pass_contrast_on_its_surface() {
        // Actual pairs used by shortcuts_help_ui (PANEL_HI = S3): text, secondary,
        // accent shortcut keys, focus border and disabled-ish hint.
        for (name, color) in [
            ("TEXT", crate::theme::TEXT),
            ("TEXT2", crate::theme::TEXT2),
            ("ACCENT", crate::theme::ACCENT),
            ("FOCUS", crate::theme::FOCUS),
        ] {
            let r = crate::theme::contrast_ratio(color, crate::theme::S3);
            assert!(r >= 4.5, "{name} on PANEL_HI contrast {r:.2} < 4.5");
        }
    }

    fn raw_input() -> egui::RawInput {
        let mut raw = egui::RawInput::default();
        raw.screen_rect = Some(egui::Rect::from_min_size(
            egui::pos2(0.0, 0.0),
            egui::vec2(1100.0, 900.0),
        ));
        raw
    }

    fn key_event(key: egui::Key, modifiers: egui::Modifiers) -> egui::Event {
        egui::Event::Key {
            key,
            physical_key: Some(key),
            pressed: true,
            repeat: false,
            modifiers,
        }
    }

    fn modal_frame(
        ctx: &egui::Context,
        raw: egui::RawInput,
        state: &mut ShortcutsHelpState,
        focus_background: bool,
    ) -> (egui::FullOutput, ShortcutsKeyOutcome, Option<egui::Id>) {
        let mut outcome = ShortcutsKeyOutcome::None;
        let mut close_id = None;
        let mut out = ctx.run_pass(raw, |ctx| {
            ctx.root_ui(|ui| {
                egui::CentralPanel::default().show(ui, |ui| {
                    let r = ui.button("Фон");
                    if focus_background && !r.has_focus() {
                        r.request_focus();
                    }
                });
            });
            outcome = state.handle_keys(ctx);
            if state.open {
                let (_, id) = render_shortcuts_overlay_with_id(ctx);
                close_id = id;
            }
        });
        // No painter consumes texture deltas in these headless passes; egui
        // debug-asserts if a FullOutput carrying unapplied font-atlas deltas is
        // dropped. Same convention as the app.rs test suite.
        out.textures_delta.clear();
        (out, outcome, close_id)
    }

    #[test]
    fn t176_modal_traps_tab_closes_esc_and_restores_focus() {
        let ctx = egui::Context::default();
        ctx.enable_accesskit();
        crate::typography::set_scale_percent(100);
        crate::typography::apply(&ctx);
        let mut state = ShortcutsHelpState::default();

        // Frame 1: focus a background widget, then capture it as return target.
        let _ = modal_frame(&ctx, raw_input(), &mut state, true);
        let prev = ctx.memory(|m| m.focused()).expect("background widget focused");
        state.open(&ctx);
        assert!(state.open);
        assert_eq!(state.return_focus, Some(prev));

        // Frame 2: modal visible — focus must be on its only control.
        let (_out, _, close_id) = modal_frame(&ctx, raw_input(), &mut state, false);
        let close_id = close_id.expect("overlay close button rendered");
        assert_ne!(close_id, prev);
        assert_eq!(ctx.memory(|m| m.focused()), Some(close_id));

        // Tab and Shift+Tab must not move focus to the background button.
        for shift in [false, false, true, false, true] {
            let mods = if shift { egui::Modifiers::SHIFT } else { egui::Modifiers::NONE };
            let mut raw = raw_input();
            raw.events.push(key_event(egui::Key::Tab, mods));
            let (_out, _, tab_close_id) = modal_frame(&ctx, raw, &mut state, false);
            assert_eq!(
                ctx.memory(|m| m.focused()),
                Some(tab_close_id.expect("close button")),
                "Tab/Shift+Tab escaped the modal (shift={shift}), mem_focus={:?}",
                ctx.memory(|m| m.focused())
            );
            assert_ne!(ctx.memory(|m| m.focused()), Some(prev));
        }

        // Esc closes while open and returns focus to the captured background widget.
        let mut raw = raw_input();
        raw.events.push(key_event(egui::Key::Escape, egui::Modifiers::NONE));
        let (_, outcome, _) = modal_frame(&ctx, raw, &mut state, false);
        assert_eq!(outcome, ShortcutsKeyOutcome::ClosedByEsc);
        assert!(!state.open);
        assert_eq!(ctx.memory(|m| m.focused()), Some(prev));

        // F1 still toggles: open, then close with focus restore.
        let mut raw = raw_input();
        raw.events.push(key_event(egui::Key::F1, egui::Modifiers::NONE));
        let (_out, outcome, close_id) = modal_frame(&ctx, raw, &mut state, false);
        assert_eq!(outcome, ShortcutsKeyOutcome::Opened);
        assert!(state.open);
        assert_eq!(ctx.memory(|m| m.focused()), close_id);
        let mut raw = raw_input();
        raw.events.push(key_event(egui::Key::F1, egui::Modifiers::NONE));
        let (_, outcome, _) = modal_frame(&ctx, raw, &mut state, false);
        assert_eq!(outcome, ShortcutsKeyOutcome::ClosedByF1);
        assert!(!state.open);
        assert_eq!(ctx.memory(|m| m.focused()), Some(prev));

        // Ctrl+K path closes the modal without restoring the old widget;
        // the app then sets request_focus=true for the composer.
        state.open(&ctx);
        state.close(&ctx, false);
        assert!(!state.open);
    }
}
