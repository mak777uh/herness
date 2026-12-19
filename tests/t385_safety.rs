//! T-385 red regression tests for the shared destructive-action confirmation contract.
use herness_ui::safety::{
    can_delete_task, confirm_key_decision, default_confirm_decision, save_error_text,
    ConfirmDecision, ConfirmKey, ConfirmKind, PendingConfirm,
};

#[test]
fn t385_delete_task_confirm_names_item_and_archive_consequence() {
    let confirm = PendingConfirm::delete_task("t-1", "Длинное имя задачи", false, true).unwrap();
    assert_eq!(confirm.kind, ConfirmKind::DeleteTask);
    assert!(confirm.title.contains("Длинное имя задачи") || confirm.body.contains("Длинное имя задачи"));
    assert!(confirm.body.contains("архив") || confirm.body.contains("Архив"));
    assert!(confirm.body.contains("Отменить") || confirm.body.contains("отмен"));
}

#[test]
fn t385_running_task_cannot_be_deleted() {
    assert!(!can_delete_task(true));
    assert!(can_delete_task(false));
    let error = PendingConfirm::delete_task("t-running", "В работе", true, true).unwrap_err();
    assert!(error.contains("в работе") || error.contains("нельзя"));
}

#[test]
fn t385_schedule_delete_confirm_names_item_and_consequence() {
    let confirm = PendingConfirm::delete_schedule("s-1", "Утренний обзор", true).unwrap();
    assert_eq!(confirm.kind, ConfirmKind::DeleteSchedule);
    assert!(confirm.title.contains("Утренний обзор") || confirm.body.contains("Утренний обзор"));
    assert!(confirm.title.contains("расписан") || confirm.body.contains("расписан"));
}

#[test]
fn t385_manual_finish_is_explicit_no_check_not_pass() {
    let confirm = PendingConfirm::manual_finish("t-2", "Ручная задача").unwrap();
    assert_eq!(confirm.kind, ConfirmKind::ManualFinish);
    assert!(confirm.title.contains("Завершить вручную без проверки"));
    assert!(confirm.body.contains("без проверки") || confirm.body.contains("не PASS"));
    assert!(confirm.body.contains("T-347") || confirm.body.contains("verdict") || confirm.body.contains("evidence"));
}

#[test]
fn t385_cancel_is_default_and_enter_escape_are_safe() {
    assert_eq!(default_confirm_decision(), ConfirmDecision::Cancel);
    assert_eq!(confirm_key_decision(ConfirmKey::Enter), ConfirmDecision::Cancel);
    assert_eq!(confirm_key_decision(ConfirmKey::Escape), ConfirmDecision::Cancel);
}

#[test]
fn t385_save_failure_is_visible_not_swallowed() {
    let text = save_error_text("Расписание", "диск недоступен");
    assert!(text.contains("не сохранено") && text.contains("диск недоступен"));
}
