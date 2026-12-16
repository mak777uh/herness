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
}
