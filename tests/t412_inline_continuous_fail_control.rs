//! T-412: inline Continuous error limit control in the main-chat plus menu.
//! The UI uses the same constants/handler as Settings; this guards against
//! regressing to a read-only "ошибок 0/3" label.

use herness_ui::cells::{CONT_FAILURES_MAX, CONT_FAILURES_MIN};

#[test]
fn t412_inline_control_uses_1_to_15_and_is_wired() {
    const APP: &str = include_str!("../src/app.rs");
    assert!(APP.contains("\"continuous-failures\" =>"), "action handler missing");
    assert!(APP.contains("actions.push((\"continuous-failures\".into(), quick_failures.to_string()))"));
    assert!(APP.contains("Continuous — не спать"));
    assert!(APP.contains("Ошибок подряд:"));
    assert!(APP.contains("CONT_FAILURES_MIN"));
    assert!(APP.contains("CONT_FAILURES_MAX"));
    assert_eq!((CONT_FAILURES_MIN, CONT_FAILURES_MAX), (1, 15));
}

#[test]
fn t412_inline_legacy_warning_is_visible() {
    const APP: &str = include_str!("../src/app.rs");
    assert!(APP.contains("Сохранённый лимит ошибок {} больше 15"));
    assert!(APP.contains("apply_continuous_limits_ui(rounds, wall, n, \"меню +\")"));
}
