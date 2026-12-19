//! T-397 (H-019/H-020): extracted boundary for human error taxonomy + recovery verbs.
//! Public API preserved via `crate::human::{ErrorKind, classify_error, human_error, error_retryable}`.

/// T-382 (findings 9–13): тип ошибки с правильным глаголом восстановления — повтор («Повторить»)
/// предлагается только для временных сбоев, не для отказа/валидации.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ErrorKind {
    /// Отказ политики/прав (нельзя повторять — повтор не поможет).
    Refusal,
    /// Неверные входные данные / формат.
    Validation,
    /// Нет сети/соединения/сервис не отвечает.
    Connectivity,
    /// Комната/готовность/readiness.
    Readiness,
    /// Внутренняя ошибка.
    Internal,
}

pub fn classify_error(err: &str) -> ErrorKind {
    let low = err.to_lowercase();
    if low.contains("отказ") || low.contains("запрещ") || low.contains("refus") || low.contains("не разреш") || low.contains("denied") || low.contains("policy") || low.contains("owner-gated") || low.contains("недопустим") {
        return ErrorKind::Refusal;
    }
    if low.contains("невалид") || low.contains("пуст") || low.contains("формат") || low.contains("validation") || low.contains("не из списка") || low.contains("invalid") || low.contains("поврежд") || low.contains("recovery_required") || low.contains("не найден") {
        return ErrorKind::Validation;
    }
    if low.contains("не готова") || low.contains("readiness") || low.contains("комната") {
        return ErrorKind::Readiness;
    }
    if low.contains("connect") || low.contains("недоступ") || low.contains("timeout") || low.contains("таймаут") || low.contains("сет") || low.contains("http") || low.contains("api ") || low.contains("provider") || low.contains("мост") {
        return ErrorKind::Connectivity;
    }
    ErrorKind::Internal
}

/// Человеческий текст с правильным действием (не «попробуй ещё раз» для отказа/валидации).
pub fn human_error(err: &str) -> &'static str {
    match classify_error(err) {
        ErrorKind::Refusal => "Действие отклонено политикой — повторить не поможет; измените запрос или обратитесь к владельцу",
        ErrorKind::Validation => "Данные не прошли проверку — исправьте ввод и попробуйте снова",
        ErrorKind::Readiness => "Комната временно не готова, проверяю ещё раз…",
        ErrorKind::Connectivity => "Сервис временно недоступен — повторите чуть позже",
        ErrorKind::Internal => "Внутренняя ошибка — подробности ниже",
    }
}

/// Можно ли предлагать «Повторить» для данной ошибки.
pub fn error_retryable(err: &str) -> bool {
    matches!(classify_error(err), ErrorKind::Readiness | ErrorKind::Connectivity | ErrorKind::Internal)
}

#[cfg(test)]
mod t382_error_taxonomy_tests {
    use super::*;
    #[test]
    fn t382_error_kinds_have_correct_recovery_verbs() {
        assert_eq!(classify_error("отказ политики: запрещено"), ErrorKind::Refusal);
        assert!(!error_retryable("отказ политики: запрещено"));
        assert!(human_error("отказ политики").contains("повторить не поможет"));
        assert_eq!(classify_error("невалидный ввод: пустой текст"), ErrorKind::Validation);
        assert!(!error_retryable("невалидный ввод"));
        assert!(human_error("невалидный ввод").contains("исправьте ввод"));
        assert_eq!(classify_error("комната не готова"), ErrorKind::Readiness);
        assert!(error_retryable("комната не готова"));
        assert_eq!(classify_error("connect timeout к сервису"), ErrorKind::Connectivity);
        assert!(error_retryable("connect timeout"));
        assert!(human_error("connect timeout").contains("повторите"));
        assert_eq!(classify_error("неизвестная беда"), ErrorKind::Internal);
        assert!(human_error("неизвестная беда").contains("Внутренняя ошибка"));
    }
}
