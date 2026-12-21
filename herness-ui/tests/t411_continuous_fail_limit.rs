//! T-411 red regression tests: Continuous consecutive-failure limit max 15, default 3,
//! existing stored >15 clamps on next apply, success resets failures, hint updated.
use herness_ui::cells::{
    apply_continuous_limits, note_continuous_run, ContinuousLimitsApply, ContinuousState,
    CONT_FAILURES_MAX, CONT_FAILURES_MIN, CONTINUOUS_RANGES_HINT,
};

#[test]
fn t411_failure_limit_constant_is_15_min_1_and_default_stays_3() {
    assert_eq!(CONT_FAILURES_MAX, 15);
    assert_eq!(CONT_FAILURES_MIN, 1);
    let c = ContinuousState::default();
    assert_eq!(c.max_consecutive_failures, 3, "default 3 must stay");
    assert!(CONTINUOUS_RANGES_HINT.contains("ошибки 1..=15"), "hint: {CONTINUOUS_RANGES_HINT}");
    assert!(!CONTINUOUS_RANGES_HINT.contains("1..=50"));
}

#[test]
fn t411_apply_clamps_failure_limit_to_1_through_15() {
    let mut c = ContinuousState::default();
    let r = apply_continuous_limits(&mut c, 10, 1800, 999);
    assert_eq!(c.max_consecutive_failures, 15);
    assert_eq!(r, ContinuousLimitsApply::Applied { stop_reason: None });
    let r = apply_continuous_limits(&mut c, 10, 1800, 0);
    assert_eq!(c.max_consecutive_failures, 1);
    assert_eq!(r, ContinuousLimitsApply::Applied { stop_reason: None });
    apply_continuous_limits(&mut c, 10, 1800, 15);
    assert_eq!(c.max_consecutive_failures, 15);
    apply_continuous_limits(&mut c, 10, 1800, 16);
    assert_eq!(c.max_consecutive_failures, 15);
    // other limits unchanged
    assert_eq!((c.max_rounds, c.max_wall_time_s), (10, 1800));
}

#[test]
fn t411_existing_stored_50_is_not_silently_rewritten_on_load_but_clamps_on_apply() {
    let mut c: ContinuousState = serde_json::from_str(
        r#"{"enabled":false,"max_consecutive_failures":50}"#,
    )
    .unwrap();
    assert_eq!(c.max_consecutive_failures, 50, "load keeps stored value until apply");
    let (rounds, wall, failures) = (c.max_rounds, c.max_wall_time_s, c.max_consecutive_failures);
    let r = apply_continuous_limits(&mut c, rounds, wall, failures);
    assert_eq!(c.max_consecutive_failures, 15);
    assert_eq!(r, ContinuousLimitsApply::Applied { stop_reason: None });
}

#[test]
fn t411_fifteen_failures_stops_and_success_resets_failures() {
    let mut c = ContinuousState::default();
    c.enabled = true;
    c.failures = 14;
    let now = 1000.0;
    assert!(note_continuous_run(&mut c, false, now).unwrap_or_default().contains("лимит ошибок"));
    assert_eq!(c.failures, 15);
    assert!(note_continuous_run(&mut c, false, now).unwrap_or_default().contains("лимит ошибок"));
    assert_eq!(c.failures, 16);
    // success resets consecutive failures even above the new max; budget does not stop on failures
    assert_eq!(note_continuous_run(&mut c, true, now + 120.0), None);
    assert_eq!(c.failures, 0, "success must reset failures");
}
