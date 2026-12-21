//! T-380 red regression tests: opt-in window autonomy + completion signal + A/B counters.
use herness_ui::attention::{
    record_completion_signal, record_focus_event, record_minimize_action, AttentionCounters,
    AttentionExperiment, CompletionOutcome, FocusCycleEvent,
};
use herness_ui::cells::Settings;
use herness_ui::focus::{auto_minimize_guard, AutoMinimize, FocusAction};

#[test]
fn t380_settings_default_off_and_legacy_json_stays_off() {
    let s = Settings::default();
    assert!(!s.auto_minimize, "auto-minimize must default OFF");
    assert!(!s.completion_notify, "completion OS signal must be opt-in");
    let legacy: Settings = serde_json::from_str("{}").unwrap();
    assert!(!legacy.auto_minimize);
    assert!(!legacy.completion_notify);
}

#[test]
fn t380_ab_focus_cycles_count_separately_and_do_not_auto_minimize_by_default() {
    let mut c = AttentionCounters::default();
    let mut exp = AttentionExperiment::default();
    assert_eq!(exp.observe_focus(Some(true), false), FocusCycleEvent::None);
    assert_eq!(exp.observe_focus(Some(false), false), FocusCycleEvent::FocusLost);
    record_focus_event(&mut c, false, FocusCycleEvent::FocusLost);
    assert_eq!(exp.observe_focus(Some(true), false), FocusCycleEvent::FocusRestored);
    record_focus_event(&mut c, false, FocusCycleEvent::FocusRestored);
    assert_eq!((c.focus_losses_auto_off, c.restore_cycles_auto_off), (1, 1));
    assert_eq!((c.focus_losses_auto_on, c.restore_cycles_auto_on), (0, 0));

    let mut exp2 = AttentionExperiment::default();
    exp2.observe_focus(Some(true), true);
    assert_eq!(exp2.observe_focus(Some(false), true), FocusCycleEvent::FocusLost);
    record_focus_event(&mut c, true, FocusCycleEvent::FocusLost);
    record_minimize_action(&mut c);
    assert_eq!(exp2.observe_focus(Some(true), true), FocusCycleEvent::FocusRestored);
    record_focus_event(&mut c, true, FocusCycleEvent::FocusRestored);
    assert_eq!((c.focus_losses_auto_on, c.restore_cycles_auto_on), (1, 1));
    assert_eq!(c.auto_minimize_actions, 1);
}

#[test]
fn t380_bug017_guard_blocks_auto_minimize_during_run_or_menu() {
    assert!(auto_minimize_guard(false, false, true));
    assert!(auto_minimize_guard(false, true, false));
    assert!(!auto_minimize_guard(false, false, false));
    let mut m = AutoMinimize::new(true);
    m.set_guard(auto_minimize_guard(false, false, true));
    assert_eq!(m.observe(Some(true), false), FocusAction::None);
    assert_eq!(m.observe(Some(false), false), FocusAction::None);
    let mut disabled = AutoMinimize::new(false);
    assert_eq!(disabled.observe(Some(true), false), FocusAction::None);
    assert_eq!(disabled.observe(Some(false), false), FocusAction::None);
}

#[test]
fn t380_completion_signal_is_opt_in_and_counted() {
    let mut c = AttentionCounters::default();
    assert_eq!(record_completion_signal(false, true, &mut c), CompletionOutcome::SkippedOptOut);
    assert_eq!((c.completion_requested, c.completion_delivered, c.completion_skipped_opt_out), (0, 0, 1));
    assert_eq!(record_completion_signal(true, true, &mut c), CompletionOutcome::Delivered);
    assert_eq!(record_completion_signal(true, false, &mut c), CompletionOutcome::Suppressed);
    assert_eq!((c.completion_requested, c.completion_delivered, c.completion_suppressed), (2, 1, 1));
}
