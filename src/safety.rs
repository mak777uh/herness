//! T-385 / UI destructive-action safety — shared pure confirmation contract.
//! UI renders one modal for task delete, schedule delete and manual finish;
//! cancel is always the default; only an explicit Confirm click confirms.

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ConfirmKind {
    DeleteTask,
    DeleteSchedule,
    ManualFinish,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PendingConfirm {
    pub kind: ConfirmKind,
    pub id: String,
    pub title: String,
    pub body: String,
    pub confirm_label: String,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ConfirmDecision {
    Cancel,
    Confirm,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ConfirmKey {
    Enter,
    Escape,
}

pub fn default_confirm_decision() -> ConfirmDecision {
    ConfirmDecision::Cancel
}

/// Enter/Escape never confirm a destructive action. Only clicking the explicit
/// confirm button does (the modal focus/default is Cancel).
pub fn confirm_key_decision(_key: ConfirmKey) -> ConfirmDecision {
    ConfirmDecision::Cancel
}

pub fn can_delete_task(in_progress: bool) -> bool {
    !in_progress
}

pub fn save_error_text(area: &str, err: &str) -> String {
    format!("{area}: не сохранено — {err}")
}

impl PendingConfirm {
    pub fn delete_task(id: &str, title: &str, in_progress: bool, archive: bool) -> Result<Self, String> {
        if !can_delete_task(in_progress) {
            return Err("задача в работе — удалить нельзя (сначала завершите или верните её)".to_string());
        }
        let archive_text = if archive {
            "Задача будет убрана с доски; копия сохранится в архиве (tasks-archive.jsonl). После удаления доступна «Отменить»."
        } else {
            "Задача будет убрана с доски; архив недоступен. После удаления доступна «Отменить»."
        };
        Ok(Self {
            kind: ConfirmKind::DeleteTask,
            id: id.to_string(),
            title: format!("Удалить задачу «{title}»?"),
            body: format!("{archive_text} Это удалит задачу из активного списка."),
            confirm_label: "Удалить задачу".to_string(),
        })
    }

    pub fn delete_schedule(id: &str, title: &str, enabled: bool) -> Result<Self, String> {
        let extra = if enabled { " Расписание включено и перестанет запускаться." } else { "" };
        Ok(Self {
            kind: ConfirmKind::DeleteSchedule,
            id: id.to_string(),
            title: format!("Удалить расписание «{title}»?"),
            body: format!("Расписание будет удалено из списка и больше не сработает.{extra} Сохранение покажет ошибку, если запись не удалась; после удаления доступна «Отменить»."),
            confirm_label: "Удалить расписание".to_string(),
        })
    }

    pub fn manual_finish(id: &str, title: &str) -> Result<Self, String> {
        Ok(Self {
            kind: ConfirmKind::ManualFinish,
            id: id.to_string(),
            title: "Завершить вручную без проверки?".to_string(),
            body: format!("Задача «{title}» будет завершена вручную без проверки: verdict и evidence пустые, это не PASS и не проверка T-347. Подтвердите только если понимаете последствия."),
            confirm_label: "Завершить вручную без проверки".to_string(),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn defaults_are_safe() {
        assert_eq!(default_confirm_decision(), ConfirmDecision::Cancel);
        assert_eq!(confirm_key_decision(ConfirmKey::Enter), ConfirmDecision::Cancel);
        assert_eq!(confirm_key_decision(ConfirmKey::Escape), ConfirmDecision::Cancel);
        assert!(!can_delete_task(true));
        assert!(can_delete_task(false));
    }
}
