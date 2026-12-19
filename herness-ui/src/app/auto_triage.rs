//! Владелец 20.12.2026: автоматический разбор входящих сообщений — что в заметки,
//! что в задачи, что незначимо/в игнор. Чистая эвристика (без сети/LLM), детерминированная,
//! тестируемая; результат — предложение (auto_triaged), не скрытое удаление.
//! Реальные действия применяет UI: заметка создаётся в knowledge_store (с тегом auto-triage),
//! для задач/справки/игнора добавляется решение в GTD. Исходное сообщение сохраняется.

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum TriageKind { Note, Task, Ignore }

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct TriageOutcome {
    pub kind: TriageKind,
    pub title: String,
    pub reason: &'static str,
    /// Ключевые слова-маркеры, сработавшие для решения (для прозрачности/отладки).
    pub matched: Vec<String>,
}

fn contains_any(text_lc: &str, words: &[&str]) -> Vec<String> {
    words.iter().filter(|w| text_lc.contains(**w)).map(|w| w.to_string()).collect()
}

/// Классификация одного сообщения владельца.
/// Порядок: явная задача (сделай/надо/задача/исправь/добавь/почини + императив) →
/// заметка (заметка/идея/мысль/наблюдение/принцип/«что если»/гипотеза) → задача по глаголу действия →
/// игнор (спасибо/ок/привет/да/нет/… короткие подтверждения без содержания).
pub fn classify_message(text: &str) -> TriageOutcome {
    let t = text.trim();
    let lc = t.to_lowercase();
    let title = t.chars().take(70).collect::<String>();
    if t.is_empty() {
        return TriageOutcome { kind: TriageKind::Ignore, title: String::new(), reason: "empty", matched: vec![] };
    }
    // 1) Явные маркеры задачи.
    let task_markers = ["сделай", "сделать", "надо ", "нужно ", "задача", "исправь", "исправить", "почини", "добавь функцию", "реализуй", "внедри", "удали", "перепиши", "проверь и ", "заведи задачу", "todo", "to do"];
    let m_task = contains_any(&lc, &task_markers);
    // 2) Явные маркеры заметки.
    let note_markers = ["заметк", "идея", "мысль", "наблюдение", "принцип", "гипотез", "что если", "подумать", "к сведению", "интересно", "идею", "запомни", "концепц", "зафиксируй"];
    let m_note = contains_any(&lc, &note_markers);
    // 3) Игнор/незначимо: короткие подтверждения и вежливость.
    let ignore_exact = ["ок", "окей", "ok", "okay", "да", "нет", "спасибо", "благодарю", "привет", "здравствуй", "хорошо", "понял", "поняла", "ясно", "ладно", "ага", "угу", "👍", "+", "-", "пусто", "норм", "нормально", "супер", "класс", "спс", "thx", "thanks", "hello", "hi"];
    let lc_clean = lc.trim_matches(|c: char| c.is_whitespace() || c.is_ascii_punctuation()).to_string();
    if ignore_exact.contains(&lc_clean.as_str()) || (t.chars().count() <= 3 && ignore_exact.iter().any(|w| lc_clean.starts_with(w))) {
        return TriageOutcome { kind: TriageKind::Ignore, title, reason: "short_ack_or_filler", matched: vec![lc_clean] };
    }
    if !m_task.is_empty() {
        return TriageOutcome { kind: TriageKind::Task, title, reason: "task_marker", matched: m_task };
    }
    if !m_note.is_empty() {
        return TriageOutcome { kind: TriageKind::Note, title, reason: "note_marker", matched: m_note };
    }
    // 4) Вопросы и длинные размышления без императива — заметка (мысль), а не задача.
    if t.ends_with('?') || lc.starts_with("как ") || lc.starts_with("почему ") || lc.starts_with("что ") || lc.starts_with("можно ли ") {
        if t.chars().count() <= 12 {
            return TriageOutcome { kind: TriageKind::Ignore, title, reason: "tiny_question_low_signal", matched: vec![] };
        }
        return TriageOutcome { kind: TriageKind::Note, title, reason: "question_or_reflection", matched: vec![] };
    }
    // 5) Длинное (>120 символов) без явных маркеров — заметка (мысль), короткое без признаков — игнор.
    if t.chars().count() > 120 {
        return TriageOutcome { kind: TriageKind::Note, title, reason: "long_thought", matched: vec![] };
    }
    TriageOutcome { kind: TriageKind::Ignore, title, reason: "low_signal_short", matched: vec![] }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn classify_task_note_ignore() {
        assert_eq!(classify_message("Сделай кнопку экспорта заметок в CSV").kind, TriageKind::Task);
        assert_eq!(classify_message("Надо починить запуск окна").kind, TriageKind::Task);
        assert_eq!(classify_message("Идея: граф заметок должен показывать связи с целями").kind, TriageKind::Note);
        assert_eq!(classify_message("Заметка: масштаб текста 115% читается лучше").kind, TriageKind::Note);
        assert_eq!(classify_message("Спасибо!").kind, TriageKind::Ignore);
        assert_eq!(classify_message("ок").kind, TriageKind::Ignore);
        assert_eq!(classify_message("").kind, TriageKind::Ignore);
        assert_eq!(classify_message("да").kind, TriageKind::Ignore);
        assert_eq!(classify_message("Почему окно открылось свёрнутым?").kind, TriageKind::Note);
    }
    #[test]
    fn long_thought_note_short_low_signal_ignore() {
        let long = "Сегодня размышлял о том, как связаны между собой заметки, цели и задачи и почему важно сохранять исходный текст сообщения неизменным при разборе.";
        assert_eq!(classify_message(long).kind, TriageKind::Note);
        assert_eq!(classify_message("ага").kind, TriageKind::Ignore);
    }
}
