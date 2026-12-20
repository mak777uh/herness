//! D-128/T-326: read-only projection of the real task board for the dense
//! «Мои задачи» slice. No new task fields, no mutations and no synthetic
//! production data: rows only reflect what is present in `tasks.json`.

use crate::board::BoardTask;
use crate::cells::truncate_title;
use crate::human;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum DenseFilter {
    All,
    Pending,
    InProgress,
    Completed,
}

impl DenseFilter {
    pub const ALL: [DenseFilter; 4] = [
        DenseFilter::All,
        DenseFilter::Pending,
        DenseFilter::InProgress,
        DenseFilter::Completed,
    ];

    /// Only real BoardTask statuses are offered; "ждёт вас"/"на приёмке" do
    /// not exist in tasks.json yet and are deliberately not invented here.
    pub fn label(self) -> &'static str {
        match self {
            DenseFilter::All => "Все",
            DenseFilter::Pending => "Ожидают",
            DenseFilter::InProgress => "В работе",
            DenseFilter::Completed => "Выполнено",
        }
    }

    pub fn matches(self, status: &str) -> bool {
        match self {
            DenseFilter::All => true,
            DenseFilter::Pending => status == "pending",
            DenseFilter::InProgress => status == "in_progress",
            DenseFilter::Completed => status == "completed",
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum DenseStatusKind {
    Pending,
    InProgress,
    Completed,
    Blocked,
    Other,
}

pub fn status_kind(status: &str) -> DenseStatusKind {
    match status {
        "pending" => DenseStatusKind::Pending,
        "in_progress" => DenseStatusKind::InProgress,
        "completed" | "accepted" => DenseStatusKind::Completed,
        "blocked" | "rejected" => DenseStatusKind::Blocked,
        // T-347 staged: submitted/verified/needs_revision — открытая работа
        // на контуре приёмки, не завершена и не заблокирована.
        "submitted" | "verified" | "needs_revision" => DenseStatusKind::InProgress,
        _ => DenseStatusKind::Other,
    }
}

/// Short, honest status labels for the existing three-state board. `pending`
/// is not renamed to "ждёт вас": that would imply an owner-decision flow that
/// the current data does not have.
pub fn status_label(status: &str) -> &'static str {
    match status {
        "pending" => "ожидает",
        "in_progress" => "выполняется",
        "completed" => "выполнена",
        "blocked" => "заблокирована",
        // T-347 staged acceptance statuses.
        "submitted" => "на проверке",
        "verified" => "проверено",
        "accepted" => "принято",
        "rejected" => "отклонено",
        "needs_revision" => "на доработке",
        _ => "?",
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct DenseRow {
    pub id: String,
    pub title: String,
    pub summary: String,
    pub status_label: &'static str,
    pub status_kind: DenseStatusKind,
    pub high_priority: bool,
    /// Auto-dispatch marker from the shared board (`auto: true` opt-in; false manual-only).
    pub auto_dispatch: Option<bool>,
}

fn collapse_ws(text: &str) -> String {
    text.split_whitespace().collect::<Vec<_>>().join(" ")
}

/// Plain-language full answer from the existing TaskResult.answer only.
/// Empty/missing answer is not replaced with evidence here: the result
/// screen must fall back to the task description or an honest em dash.
pub fn full_answer(task: &BoardTask) -> Option<String> {
    let result = task.result.as_ref()?;
    if result.answer.trim().is_empty() {
        return None;
    }
    let text = collapse_ws(&human::human_from_raw(&result.answer, &result.verdict));
    if text.is_empty() {
        None
    } else {
        Some(text)
    }
}

/// Short answer for the in-modal result screen: TaskResult.answer when it
/// exists, otherwise description, otherwise an honest em dash. Evidence is
/// shown separately in the collapsed «Доказательства» section.
pub fn short_answer(task: &BoardTask, max_chars: usize) -> String {
    if let Some(answer) = full_answer(task) {
        return truncate_title(&answer, max_chars);
    }
    let description = collapse_ws(&task.description);
    if !description.is_empty() {
        return truncate_title(&description, max_chars);
    }
    "—".to_string()
}

/// One-line result preview from existing data only: humanized TaskResult.answer
/// (falling back to evidence), else the task description, else an em dash.
/// It does not invent a "готово" prefix for tasks without a result.
pub fn summary(task: &BoardTask, max_chars: usize) -> String {
    if let Some(result) = &task.result {
        if let Some(human_answer) = full_answer(task) {
            return truncate_title(&human_answer, max_chars);
        }
        let evidence = collapse_ws(&result.evidence);
        if !evidence.is_empty() {
            return truncate_title(&evidence, max_chars);
        }
    }
    let description = collapse_ws(&task.description);
    if !description.is_empty() {
        return truncate_title(&description, max_chars);
    }
    "—".to_string()
}

fn status_rank(status: &str) -> u8 {
    match status {
        "blocked" => 0,
        "pending" => 0,
        "in_progress" => 1,
        "completed" => 2,
        _ => 3,
    }
}

/// Read-only rows for the modal: filter by the real status, pending/blocked
/// first, then in-progress, then completed; inside each status high priority
/// first. No due-date or "requires decision" ordering is claimed because
/// tasks.json has neither field; see the T-326 data-gap report.
pub fn build_rows(tasks: &[BoardTask], filter: DenseFilter) -> Vec<DenseRow> {
    let mut selected: Vec<&BoardTask> = tasks
        .iter()
        .filter(|task| filter.matches(&task.status))
        .collect();
    selected.sort_by_key(|task| {
        (
            status_rank(&task.status),
            if task.priority == "high" { 0u8 } else { 1u8 },
        )
    });
    selected
        .into_iter()
        .map(|task| DenseRow {
            id: task.id.clone(),
            title: task.subject.clone(),
            summary: summary(task, 120),
            status_label: status_label(&task.status),
            status_kind: status_kind(&task.status),
            high_priority: task.priority == "high",
            auto_dispatch: task.auto_dispatch,
        })
        .collect()
}

pub fn count(tasks: &[BoardTask], filter: DenseFilter) -> usize {
    tasks.iter().filter(|task| filter.matches(&task.status)).count()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::board::TaskResult;

    fn task(id: &str, status: &str, priority: &str) -> BoardTask {
        BoardTask {
            id: id.to_string(),
            subject: format!("Задача {id}"),
            description: String::new(),
            status: status.to_string(),
            owner: None,
            created_by: "owner".to_string(),
            created_at: "2026-12-18T00:00:00".to_string(),
            claimed_at: None,
            completed_at: None,
            blocked_by: Vec::new(),
            result: None,
            priority: priority.to_string(),
            tags: Vec::new(),
            session_id: None,
            main_id: "main".to_string(),
            plan: None,
            auto_dispatch: None,
        }
    }

    #[test]
    fn statuses_are_honest_and_not_invented() {
        assert_eq!(status_label("pending"), "ожидает");
        assert_eq!(status_label("in_progress"), "выполняется");
        assert_eq!(status_label("completed"), "выполнена");
        assert_eq!(status_label("unknown"), "?");
        assert_ne!(status_label("pending"), "ждёт вас");
    }

    #[test]
    fn rows_filter_real_statuses_and_keep_all() {
        let tasks = vec![
            task("1", "pending", "normal"),
            task("2", "in_progress", "normal"),
            task("3", "completed", "normal"),
            task("4", "pending", "high"),
        ];
        assert_eq!(build_rows(&tasks, DenseFilter::All).len(), 4);
        assert_eq!(build_rows(&tasks, DenseFilter::Pending).len(), 2);
        assert_eq!(build_rows(&tasks, DenseFilter::InProgress).len(), 1);
        assert_eq!(build_rows(&tasks, DenseFilter::Completed).len(), 1);
        assert_eq!(count(&tasks, DenseFilter::Pending), 2);
    }

    #[test]
    fn pending_then_progress_then_completed_and_high_priority_within_status() {
        let tasks = vec![
            task("done", "completed", "normal"),
            task("pending", "pending", "normal"),
            task("progress", "in_progress", "normal"),
            task("high", "pending", "high"),
        ];
        let ids: Vec<_> = build_rows(&tasks, DenseFilter::All)
            .into_iter()
            .map(|row| row.id)
            .collect();
        assert_eq!(ids, vec!["high", "pending", "progress", "done"]);
    }

    #[test]
    fn summary_uses_real_result_then_description_never_panics() {
        let mut with_result = task("1", "completed", "normal");
        with_result.result = Some(TaskResult {
            verdict: "PASS".to_string(),
            answer: "Готово: сводка на одну страницу.\nВторая строка".to_string(),
            run_id: "r1".to_string(),
            evidence: "3 источника".to_string(),
        });
        assert_eq!(summary(&with_result, 120), "Готово: сводка на одну страницу. Вторая строка");

        let mut with_desc = task("2", "pending", "normal");
        with_desc.description = "Собрать 4 условия и 2 риска".to_string();
        assert_eq!(summary(&with_desc, 120), "Собрать 4 условия и 2 риска");

        assert_eq!(summary(&task("3", "pending", "normal"), 120), "—");
    }

    #[test]
    fn short_answer_uses_answer_then_description_never_evidence_or_fake_text() {
        let mut with_result = task("1", "completed", "normal");
        with_result.result = Some(TaskResult {
            verdict: "PASS".to_string(),
            answer: "Короткий ответ.\nВторая строка.".to_string(),
            run_id: "r1".to_string(),
            evidence: "evidence-only".to_string(),
        });
        assert_eq!(short_answer(&with_result, 120), "Короткий ответ. Вторая строка.");
        assert_eq!(full_answer(&with_result), Some("Короткий ответ. Вторая строка.".to_string()));

        let mut with_evidence_only = task("2", "completed", "normal");
        with_evidence_only.result = Some(TaskResult {
            verdict: "PASS".to_string(),
            answer: String::new(),
            run_id: "r2".to_string(),
            evidence: "evidence-only".to_string(),
        });
        with_evidence_only.description = "Описание задачи".to_string();
        assert_eq!(short_answer(&with_evidence_only, 120), "Описание задачи");
        assert_eq!(full_answer(&with_evidence_only), None);

        assert_eq!(short_answer(&task("3", "pending", "normal"), 120), "—");
        assert_eq!(full_answer(&task("3", "pending", "normal")), None);
    }

    #[test]
    fn dense_rows_keep_all_100_real_rows() {
        let tasks: Vec<_> = (0..100)
            .map(|i| {
                let status = if i < 7 {
                    "pending"
                } else if i < 12 {
                    "in_progress"
                } else {
                    "completed"
                };
                task(&formatted_id(i), status, if i % 9 == 0 { "high" } else { "normal" })
            })
            .collect();
        let rows = build_rows(&tasks, DenseFilter::All);
        assert_eq!(rows.len(), 100);
        assert_eq!(rows.iter().filter(|r| r.high_priority).count(), 12);
        assert!(rows.iter().all(|r| !r.title.contains('∞')));
    }

    fn formatted_id(i: usize) -> String {
        format!("task-{i}")
    }
}
