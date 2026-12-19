//! Модель данных клиента: ячейки (главная + сабагенты), сессии, чаты, goal, расписание, настройки.
//!
//! `data/state.json`: cells (main + subagents), sessions (по ячейке; goal хранится в мете сессии),
//! active_sessions, schedules, settings. Чаты: главная default-сессия = `<root>/intake/history.jsonl`
//! (совместимо с room_ui.py), остальные — `data/sessions/<cell>/<sid>.jsonl` / `data/chats/<cell>.jsonl`.
//! Формат чата — append-only JSONL (E-003: чтение 10^4 строк ~20 мс, обрыв строки терпится).

use crate::stream::ActionEntry;
use crate::plan::PlanItem;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashMap};
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};

pub const MAIN_CELL_ID: &str = "main";
pub const MAIN_SESSION_ID: &str = "main-default";
pub const ROOT_HISTORY_MARKER: &str = "@root-history";
pub const DEFAULT_SESSION_TITLE: &str = "Новая сессия";
pub const GOAL_DONE_MARKER: &str = "ЦЕЛЬ ДОСТИГНУТА";

/// T-128: главная ячейка-проект. Старые главные имели role="lead"; новые — "main".
pub fn is_main_role(role: &str) -> bool {
    matches!(role, "lead" | "main")
}

pub fn is_main_cell(cell: &CellMeta) -> bool {
    cell.id == MAIN_CELL_ID || is_main_role(&cell.role)
}

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct ChatRow {
    #[serde(default)]
    pub task: String,
    /// Что показывать в ленте как задачу пользователя (если task — развёрнутый промпт с вложениями).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub display: Option<String>,
    /// Метки вложений (файл/картинка), например «файл: report.md (12 КБ)».
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub files: Vec<String>,
    #[serde(default)]
    pub answer: String,
    #[serde(default)]
    pub verdict: String,
    /// D-91: host может прислать `seconds: null` в pending-строке — терпим null/строку.
    #[serde(default, deserialize_with = "lenient_seconds")]
    pub seconds: f64,
    #[serde(default)]
    pub at: String,
    /// Человеческий ответ от backend (`user-message.json`/done, D-68); raw остаётся в `answer`.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub user_message: Option<String>,
    /// Техническая диагностика прогона — показывается только в «Деталях», не в пузыре.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub diagnostic: Option<String>,
    /// D-81/task-56: трейс «Действия» (из stream/истории backend, если сохранён); в пузыре — свёрнут.
    /// Tolerant: битые/чужие элементы пропускаются, ряд из-за trace не теряется.
    #[serde(
        default,
        skip_serializing_if = "Vec::is_empty",
        deserialize_with = "lenient_actions"
    )]
    pub actions: Vec<ActionEntry>,
    /// T-152: DSH-compatible todo checklist projection (`todo/write`); old rows → empty.
    #[serde(
        default,
        skip_serializing_if = "Vec::is_empty",
        deserialize_with = "lenient_todos"
    )]
    pub todos: Vec<PlanItem>,
    /// D-91/BUG-018: host сохранил сообщение пользователя, но ответа ещё нет (PENDING).
    #[serde(default, skip_serializing_if = "is_false")]
    pub pending: bool,
    /// D-91: id pending/финального ряда от host (имя intake); для сопоставления при замене.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub id: Option<String>,
    /// D-96: неизвестные поля host (telemetry/latency/status) сохраняем для показа в UI.
    #[serde(flatten)]
    pub extra: HashMap<String, serde_json::Value>,
}

fn is_false(value: &bool) -> bool {
    !*value
}

fn lenient_seconds<'de, D>(deserializer: D) -> Result<f64, D::Error>
where
    D: serde::Deserializer<'de>,
{
    let raw = Option::<serde_json::Value>::deserialize(deserializer)?;
    Ok(match raw {
        Some(serde_json::Value::Number(n)) => n.as_f64().unwrap_or(0.0),
        Some(serde_json::Value::String(s)) => s.trim().parse::<f64>().unwrap_or(0.0),
        _ => 0.0,
    })
}

impl ChatRow {
    /// D-91: pending-строка — либо явный флаг host, либо verdict PENDING (терпимо к обоим).
    pub fn is_pending(&self) -> bool {
        self.pending || self.verdict.trim().eq_ignore_ascii_case("PENDING")
    }
}

/// D-81: терпимый разбор `actions` из истории — только валидные ActionEntry; остальное
/// игнорируется, чтобы чужая/будущая схема не теряла весь ряд чата.
fn lenient_actions<'de, D>(deserializer: D) -> Result<Vec<ActionEntry>, D::Error>
where
    D: serde::Deserializer<'de>,
{
    let raw = Option::<serde_json::Value>::deserialize(deserializer)?;
    Ok(raw
        .and_then(|v| v.as_array().cloned())
        .map(|arr| {
            arr.into_iter()
                .filter_map(|item| serde_json::from_value::<ActionEntry>(item).ok())
                .filter(|action| !action.title.trim().is_empty())
                .collect()
        })
        .unwrap_or_default())
}

fn lenient_todos<'de, D>(deserializer: D) -> Result<Vec<PlanItem>, D::Error>
where
    D: serde::Deserializer<'de>,
{
    let raw = Option::<serde_json::Value>::deserialize(deserializer)?;
    let items = raw
        .and_then(|v| v.as_array().cloned())
        .map(|arr| {
            arr.into_iter()
                .filter_map(|item| serde_json::from_value::<PlanItem>(item).ok())
                .collect::<Vec<_>>()
        })
        .unwrap_or_default();
    Ok(crate::plan::clean_items(&items))
}

/// T-392 (H-003): состояние файла истории чата.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum HistoryFileState {
    /// Файла нет (новая сессия) — не ошибка.
    Missing,
    /// Файл есть и пуст (0 байт).
    Empty,
    /// Прочитан; могут быть пропущенные строки/незавершённый хвост — см. поля отчёта.
    Ok,
    /// Файл не прочитан (нет прав/директория/ошибка ввода-вывода).
    Error,
}

/// T-392 (H-003): отчёт чтения JSONL истории — без молчаливого filter_map-выбрасывания строк.
#[derive(Clone, Debug, Default)]
pub struct ReadReport {
    /// Валидные строки, реально показанные пользователю.
    pub rows: Vec<ChatRow>,
    pub file_state: HistoryFileState,
    /// Сколько непустых строк не распарсились (битый JSON / неверная схема / середины файла).
    pub skipped_lines: usize,
    /// Последняя строка не заканчивается переводом строки и не распарсилась (обрыв записи).
    pub trailing_partial: bool,
    /// Текст ошибки чтения (нет прав / I/O), если файл не прочитан.
    pub read_error: Option<String>,
    /// Байтовое смещение после последней завершённой валидной строки (0 — валидных строк нет).
    pub last_valid_offset: u64,
}

impl Default for HistoryFileState {
    fn default() -> Self {
        HistoryFileState::Missing
    }
}

impl ReadReport {
    pub fn is_degraded(&self) -> bool {
        self.file_state == HistoryFileState::Error || self.skipped_lines > 0 || self.trailing_partial
    }

    /// Человеческая сводка для баннера; None — обычное состояние.
    pub fn warning_text(&self) -> Option<String> {
        match self.file_state {
            HistoryFileState::Error => Some(format!(
                "История чата не прочитана: {}. Показано строк: {}. Файл не изменён.",
                self.read_error.clone().unwrap_or_else(|| "ошибка доступа".to_string()),
                self.rows.len()
            )),
            _ if self.skipped_lines > 0 || self.trailing_partial => {
                let mut parts = Vec::new();
                if self.skipped_lines > 0 {
                    parts.push(format!("пропущено строк: {}", self.skipped_lines));
                }
                if self.trailing_partial {
                    parts.push("последняя строка недописана (обрыв записи)".to_string());
                }
                Some(format!(
                    "История чата прочитана частично: {}. Показано валидных строк: {}. Файл не изменён.",
                    parts.join(", "),
                    self.rows.len()
                ))
            }
            _ => None,
        }
    }
}

/// T-392: чтение истории с отчётом. Валидные строки доступны, ошибки/пропуски/обрыв видны.
/// Никогда не перезаписывает и не чинит файл.
pub fn read_rows_report(path: &Path) -> ReadReport {
    let bytes = match fs::read(path) {
        Ok(b) => b,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => {
            // На Windows открытие каталога как файла иногда даёт NotFound: Missing — только
            // когда пути действительно нет; существующий не-файл/каталог — это Error чтения.
            if std::path::Path::new(path).exists() {
                return ReadReport {
                    file_state: HistoryFileState::Error,
                    read_error: Some(format!("{}: не файл или нет доступа ({e})", path.display())),
                    ..Default::default()
                };
            }
            return ReadReport { file_state: HistoryFileState::Missing, ..Default::default() };
        }
        Err(e) => {
            return ReadReport {
                file_state: HistoryFileState::Error,
                read_error: Some(format!("{}: {e}", path.display())),
                ..Default::default()
            };
        }
    };
    if bytes.is_empty() {
        return ReadReport { file_state: HistoryFileState::Empty, ..Default::default() };
    }
    let text = String::from_utf8_lossy(&bytes);
    let mut report = ReadReport { file_state: HistoryFileState::Ok, ..Default::default() };
    // Обходим по байтовым смещениям исходного буфера (lossy-замена могла изменить длину,
    // поэтому считаем по тексту, а разницу UTF-8 учитываем через исходную длину строки).
    let raw = &bytes[..];
    let mut offset = 0usize;
    let total = raw.len();
    while offset < total {
        let (line_bytes, term_len) = match raw[offset..].iter().position(|&b| b == b'\n') {
            Some(i) => (&raw[offset..offset + i], 1usize),
            None => (&raw[offset..], 0usize),
        };
        let next_offset = offset + line_bytes.len() + term_len;
        let line = String::from_utf8_lossy(line_bytes);
        let trimmed = line.trim();
        let is_last = next_offset >= total;
        if !trimmed.is_empty() {
            match serde_json::from_str::<ChatRow>(trimmed) {
                Ok(row) => {
                    report.rows.push(row);
                    report.last_valid_offset = next_offset as u64;
                }
                Err(_) => {
                    if is_last && term_len == 0 {
                        report.trailing_partial = true;
                    } else {
                        report.skipped_lines += 1;
                    }
                }
            }
        }
        offset = next_offset;
    }
    let _ = text;
    report
}

pub fn read_rows(path: &Path) -> Vec<ChatRow> {
    read_rows_report(path).rows
}

pub fn append_row(path: &Path, row: &ChatRow) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("не создать {}: {e}", parent.display()))?;
    }
    let line = serde_json::to_string(row).map_err(|e| e.to_string())?;
    let mut file = fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(path)
        .map_err(|e| format!("не записать {}: {e}", path.display()))?;
    writeln!(file, "{line}").map_err(|e| format!("запись {}: {e}", path.display()))
}

/// D-91: финальный ряд уже есть в истории (совпадает задача/вердикт/ответ/время).
/// Нужен, чтобы после завершения не показать дубль, если host уже заменил pending финалом.
pub fn row_matches_final(a: &ChatRow, b: &ChatRow) -> bool {
    a.task == b.task
        && a.verdict.eq_ignore_ascii_case(&b.verdict)
        && a.answer == b.answer
        && a.at == b.at
        && a.user_message == b.user_message
}

/// D-91: применить финальный ряд поверх прочитанной истории: убрать pending-дубли этой
/// задачи/id и не добавлять финальный ряд второй раз. Остальные строки не теряются.
pub fn merge_final_row(mut rows: Vec<ChatRow>, final_row: &ChatRow) -> Vec<ChatRow> {
    rows.retain(|r| {
        !(r.is_pending()
            && (r.task == final_row.task
                || (r.id.is_some() && r.id == final_row.id)))
    });
    if !rows.iter().any(|r| row_matches_final(r, final_row)) {
        rows.push(final_row.clone());
    }
    rows
}

fn one() -> u32 {
    1
}

pub fn now_local() -> String {
    chrono::Local::now().format("%Y-%m-%dT%H:%M:%S").to_string()
}

pub fn truncate_title(text: &str, max_chars: usize) -> String {
    let cleaned: String = text
        .chars()
        .map(|c| if c == '\n' || c == '\r' || c == '\t' { ' ' } else { c })
        .collect();
    let trimmed = cleaned.trim();
    if trimmed.chars().count() <= max_chars {
        trimmed.to_string()
    } else {
        let mut out: String = trimmed.chars().take(max_chars.saturating_sub(1)).collect();
        out.push('…');
        out
    }
}

/// Цель сессии (E-005): где живёт цикл раундов — в клиенте-оркестраторе.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct GoalState {
    pub text: String,
    #[serde(default = "default_goal_rounds")]
    pub max_rounds: u32,
    #[serde(default)]
    pub round: u32,
    /// active | paused | blocked | complete (DSH-семантика; старые done/failed/stopped нормализуются)
    #[serde(default = "default_goal_status")]
    pub status: String,
    #[serde(default)]
    pub updated_at: String,
    #[serde(default)]
    pub note: String,
    /// Процесс-локальный arm (континуация только active+armed+бюджет), в DSH — отдельно от durable phase.
    #[serde(default = "default_true")]
    pub armed: bool,
    #[serde(default)]
    pub rounds_started: u32,
    #[serde(default = "default_revision")]
    pub revision: u32,
    #[serde(default)]
    pub block_reason: Option<String>,
}

fn default_goal_rounds() -> u32 {
    5
}
fn default_goal_status() -> String {
    "active".to_string()
}
fn default_true() -> bool {
    true
}
fn default_revision() -> u32 {
    1
}

impl GoalState {
    pub fn new(text: &str, max_rounds: u32) -> GoalState {
        GoalState {
            text: text.trim().to_string(),
            max_rounds: max_rounds.max(1),
            round: 1,
            status: "active".to_string(),
            updated_at: now_local(),
            note: String::new(),
            armed: true,
            rounds_started: 1,
            revision: 1,
            block_reason: None,
        }
    }

    pub fn status_label(&self) -> &'static str {
        match self.status.as_str() {
            "active" => "активна",
            "paused" => "пауза",
            "blocked" => "заблокирована",
            "complete" | "done" => "достигнута",
            "failed" => "заблокирована (лимит)",
            "stopped" => "остановлена",
            _ => "?",
        }
    }

    /// Нормализовать старые значения статуса (done/failed/stopped) к фазам DSH.
    pub fn normalize(&mut self) {
        match self.status.as_str() {
            "done" => self.status = "complete".to_string(),
            "failed" => {
                self.status = "blocked".to_string();
                if self.block_reason.is_none() {
                    self.block_reason = Some("лимит раундов".to_string());
                }
            }
            "stopped" => self.status = "paused".to_string(),
            _ => {}
        }
        if self.rounds_started == 0 {
            self.rounds_started = self.round.max(1);
        }
        if self.revision == 0 {
            self.revision = 1;
        }
    }

    pub fn pause(&mut self) {
        if self.status == "active" {
            self.status = "paused".to_string();
            self.armed = false;
            self.revision = self.revision.saturating_add(1);
            self.updated_at = now_local();
        }
    }

    pub fn resume(&mut self) -> Result<(), String> {
        if self.status == "active" {
            return Ok(());
        }
        if self.status == "complete" {
            return Err("цель уже завершена — создайте новую".to_string());
        }
        if self.round >= self.max_rounds {
            return Err("лимит раундов исчерпан — создайте новую цель".to_string());
        }
        self.status = "active".to_string();
        self.armed = true;
        self.block_reason = None;
        self.revision = self.revision.saturating_add(1);
        self.updated_at = now_local();
        Ok(())
    }

    pub fn complete(&mut self, note: &str) {
        self.status = "complete".to_string();
        self.armed = false;
        self.note = note.to_string();
        self.revision = self.revision.saturating_add(1);
        self.updated_at = now_local();
    }

    pub fn block(&mut self, reason: &str) {
        self.status = "blocked".to_string();
        self.armed = false;
        self.block_reason = Some(reason.to_string());
        self.revision = self.revision.saturating_add(1);
        self.updated_at = now_local();
    }

    /// Континуация разрешена только active+armed+round<max (DSH-семантика).
    pub fn continuation_allowed(&self) -> bool {
        self.status == "active" && self.armed && self.round < self.max_rounds
    }
}

#[derive(Clone, Debug, PartialEq)]
pub enum GoalStep {
    /// В ответе есть маркер «ЦЕЛЬ ДОСТИГНУТА» — агент ЗАЯВИЛ о достижении.
    /// T-399/H-026: это НЕ подтверждённое достижение; verification отдельно (GoalCompletion).
    Done,
    /// Продолжать: следующий раунд (номер).
    Continue(u32),
    /// Лимит раундов исчерпан.
    Limit,
}

/// T-399/H-026: разделение «агент заявил» и «подтверждено» (маркер — не доказательство).
/// `agent_declared_complete` = в ответе есть маркер; `verified_complete` = есть отдельная
/// приёмка (T-347 acceptance verdict PASS / verified), а не просто строка-маркер.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct GoalCompletion {
    pub agent_declared_complete: bool,
    pub verified_complete: bool,
}

impl GoalCompletion {
    pub fn label(&self) -> &'static str {
        match (self.agent_declared_complete, self.verified_complete) {
            (true, true) => "подтверждено (agent заявил + verified)",
            (true, false) => "агент заявил о завершении — не проверено",
            (false, true) => "подтверждено приёмкой",
            (false, false) => "в процессе",
        }
    }
}

/// T-399: маркер «ЦЕЛЬ ДОСТИГНУТА» в ответе означает только заявление агента.
pub fn goal_agent_declared(answer: &str) -> bool {
    answer.to_uppercase().contains(GOAL_DONE_MARKER)
}

/// T-399: подтверждённое завершение — только явная проверка (acceptance PASS/verified),
/// маркер сам по себе НЕ подтверждает достижение цели (H-026).
pub fn goal_verified(acceptance_verdict: Option<&str>) -> bool {
    matches!(acceptance_verdict.map(|v| v.trim().to_ascii_uppercase()).as_deref(), Some("PASS") | Some("VERIFIED"))
}

pub fn goal_completion(answer: &str, acceptance_verdict: Option<&str>) -> GoalCompletion {
    GoalCompletion { agent_declared_complete: goal_agent_declared(answer), verified_complete: goal_verified(acceptance_verdict) }
}

/// T-399: строки статуса для UI — показываются оба флага раздельно (агент заявил / подтверждено).
pub fn goal_completion_lines(c: &GoalCompletion) -> Vec<&'static str> {
    vec![
        if c.agent_declared_complete { "Агент заявил о завершении (маркер в ответе)" } else { "Агент не заявлял о завершении" },
        if c.verified_complete { "Подтверждено проверкой (acceptance PASS)" } else { "Проверкой не подтверждено" },
    ]
}

/// Чистое правило раундов: маркер в ответе → Done (агент заявил); иначе round+1, если ≤ max_rounds, иначе Limit.
pub fn goal_step(goal: &GoalState, answer: &str) -> GoalStep {
    if answer.to_uppercase().contains(GOAL_DONE_MARKER) {
        return GoalStep::Done;
    }
    if goal.round < goal.max_rounds {
        GoalStep::Continue(goal.round + 1)
    } else {
        GoalStep::Limit
    }
}

/// Текст задачи для раунда goal: цель + прошлый результат + инструкция про маркер.
pub fn goal_task(goal: &GoalState, previous_answer: Option<&str>) -> String {
    let mut task = format!(
        "Цель сессии (раунд {} из {}): {}\n",
        goal.round, goal.max_rounds, goal.text
    );
    if let Some(prev) = previous_answer {
        let trimmed = truncate_title(prev, 1200);
        task.push_str(&format!("\nПредыдущий результат:\n{trimmed}\n"));
    }
    task.push_str(&format!(
        "\nПродолжай работу над целью. Если цель достигнута, заверши ответ словами {GOAL_DONE_MARKER}.\n"
    ));
    task
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct CellMeta {
    pub id: String,
    pub name: String,
    #[serde(default)]
    pub role: String,
    #[serde(default)]
    pub parent: Option<String>,
    #[serde(default)]
    pub created_at: String,
}

impl CellMeta {
    pub fn is_main(&self) -> bool {
        self.id == MAIN_CELL_ID || is_main_role(&self.role)
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct SessionMeta {
    pub id: String,
    pub cell_id: String,
    #[serde(default)]
    pub title: String,
    #[serde(default)]
    pub created_at: String,
    #[serde(default)]
    pub updated_at: String,
    /// `@root-history` для главной default-сессии; иначе путь относительно `<data>/`.
    #[serde(default)]
    pub file: String,
    #[serde(default)]
    pub goal: Option<GoalState>,
    #[serde(default)]
    pub archived: bool,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Settings {
    #[serde(default)]
    pub root: String,
    #[serde(default)]
    pub model: String,
    #[serde(default)]
    pub reasoning_effort: String,
    #[serde(default)]
    pub bridge_port: u16,
    #[serde(default)]
    pub upstream: String,
    #[serde(default = "default_goal_rounds")]
    pub max_goal_rounds: u32,
    /// Шкала расхода (D-47): compact | detailed.
    #[serde(default = "default_usage_mode")]
    pub usage: String,
    /// Меньше движения (task-38, D-57): спиннеры — статичным значком.
    #[serde(default)]
    pub reduce_motion: bool,
    /// D-98: масштаб всего текста 100/115/130/150% (настройки → «Размер текста»).
    #[serde(default = "default_text_scale")]
    pub text_scale: u32,
    /// D-84/task-60: агент может менять лимит раундов Continuous директивой в ответе.
    /// None/true — можно (default ON), Some(false) — владелец запретил (игнорировать + запись).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub agent_can_set_rounds: Option<bool>,
    /// T-380 / UR-01: auto-minimize on focus loss is opt-in, default OFF.
    #[serde(default)]
    pub auto_minimize: bool,
    /// T-380 / UR-02: opt-in OS completion signal (FlashWindowEx); default OFF.
    #[serde(default)]
    pub completion_notify: bool,
    /// T-381 / UR-07: левый sidebar свёрнут/развёрнут и это запоминается между запусками.
    #[serde(default = "default_true")]
    pub sidebar_open: bool,
    /// T-381/UR-07: узкий overlay-drawer (ниже 1100pt) тоже запоминается; default closed.
    #[serde(default)]
    pub sidebar_drawer_open: bool,
}

impl Default for Settings {
    fn default() -> Self {
        Self {
            root: String::new(),
            model: String::new(),
            reasoning_effort: String::new(),
            bridge_port: 0,
            upstream: String::new(),
            max_goal_rounds: default_goal_rounds(),
            usage: default_usage_mode(),
            reduce_motion: false,
            text_scale: default_text_scale(),
            agent_can_set_rounds: None,
            auto_minimize: false,
            completion_notify: false,
            sidebar_open: true,
            sidebar_drawer_open: false,
        }
    }
}

impl Settings {
    /// D-84: по умолчанию агент может менять только лимит раундов Continuous (ON).
    pub fn agent_can_set_continuous_rounds(&self) -> bool {
        self.agent_can_set_rounds.unwrap_or(true)
    }
}

fn default_usage_mode() -> String {
    "compact".to_string()
}

fn default_text_scale() -> u32 {
    100
}

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct StateFile {
    #[serde(default = "one")]
    pub version: u32,
    #[serde(default)]
    pub settings: Settings,
    #[serde(default)]
    pub cells: Vec<CellMeta>,
    #[serde(default)]
    pub active_cell: String,
    #[serde(default)]
    pub sessions: Vec<SessionMeta>,
    #[serde(default)]
    pub active_sessions: HashMap<String, String>,
    /// Расписание (E-006): разовые/интервальные/ежедневные задачи.
    #[serde(default)]
    pub schedules: Vec<crate::schedule::ScheduleItem>,
    /// Continuous-режим (task-15): персист бюджета/счётчиков (resume только active+бюджет).
    #[serde(default)]
    pub continuous: ContinuousState,
    /// T-380: A/B focus/restore and completion-signal counters (persisted).
    #[serde(default)]
    pub attention: crate::attention::AttentionCounters,
}

fn default_cont_rounds() -> u32 {
    10
}
fn default_cont_wall() -> u64 {
    1800
}
fn default_cont_failures() -> u32 {
    3
}

/// Непрерывный режим: жёсткие лимиты харнесса (BAGEN/L-031), не самооценка модели.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ContinuousState {
    #[serde(default)]
    pub enabled: bool,
    #[serde(default = "default_cont_rounds")]
    pub max_rounds: u32,
    #[serde(default = "default_cont_wall")]
    pub max_wall_time_s: u64,
    #[serde(default = "default_cont_failures")]
    pub max_consecutive_failures: u32,
    #[serde(default)]
    pub rounds: u32,
    #[serde(default)]
    pub failures: u32,
    /// Unix-время старта текущего «бюджетного окна»; 0 — не запущен.
    #[serde(default)]
    pub started_at: f64,
    #[serde(default)]
    pub blocked_reason: Option<String>,
    /// Пауза после ошибок (backoff), Unix-время.
    #[serde(default)]
    pub cooldown_until: f64,
}

impl Default for ContinuousState {
    fn default() -> Self {
        ContinuousState {
            enabled: false,
            max_rounds: default_cont_rounds(),
            max_wall_time_s: default_cont_wall(),
            max_consecutive_failures: default_cont_failures(),
            rounds: 0,
            failures: 0,
            started_at: 0.0,
            blocked_reason: None,
            cooldown_until: 0.0,
        }
    }
}

/// D-84/task-60: диапазоны лимитов Continuous (UI, команда, директива агента).
pub const CONT_ROUNDS_MIN: u32 = 1;
pub const CONT_ROUNDS_MAX: u32 = 1000;
pub const CONT_WALL_MIN: u64 = 60;
pub const CONT_WALL_MAX: u64 = 86400;
pub const CONT_FAILURES_MIN: u32 = 1;
pub const CONT_FAILURES_MAX: u32 = 15;
/// T-411: one visible hint source for Settings → Continuous ranges.
pub const CONTINUOUS_RANGES_HINT: &str =
    "диапазоны: раунды 1..=1000 · время 60..=86400 с · ошибки 1..=15";

/// Результат применения лимитов из UI/команды.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum ContinuousLimitsApply {
    /// Ничего не изменилось.
    Unchanged,
    /// Лимиты применены; `stop_reason` — если Continuous включён и новый лимит раундов уже исчерпан.
    Applied { stop_reason: Option<String> },
}

/// Применить лимиты Continuous (клампы 1..=1000 / 60..=86400 / 1..=15). Если включён и
/// `max_rounds` уменьшен до `rounds` или ниже — вернуть причину остановки (UI/лог).
pub fn apply_continuous_limits(
    c: &mut ContinuousState,
    rounds: u32,
    wall: u64,
    failures: u32,
) -> ContinuousLimitsApply {
    let rounds = rounds.clamp(CONT_ROUNDS_MIN, CONT_ROUNDS_MAX);
    let wall = wall.clamp(CONT_WALL_MIN, CONT_WALL_MAX);
    let failures = failures.clamp(CONT_FAILURES_MIN, CONT_FAILURES_MAX);
    let rounds_changed = c.max_rounds != rounds;
    let changed = rounds_changed || c.max_wall_time_s != wall || c.max_consecutive_failures != failures;
    c.max_rounds = rounds;
    c.max_wall_time_s = wall;
    c.max_consecutive_failures = failures;
    if !changed {
        return ContinuousLimitsApply::Unchanged;
    }
    let stop_reason = if c.enabled && rounds_changed && c.rounds >= c.max_rounds {
        Some(format!(
            "новый лимит раундов ({}) ≤ уже пройдено ({})",
            c.max_rounds, c.rounds
        ))
    } else {
        None
    };
    ContinuousLimitsApply::Applied { stop_reason }
}

/// D-84: разобранная команда `/continuous ...` (алиасы limit/max).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum ContinuousCommand {
    Toggle,
    On,
    Off,
    SetRounds(u32),
}

/// Разобрать аргумент `/continuous` (после команды). Пусто — переключить (как раньше);
/// on|off — как раньше; rounds|limit|max N — лимит раундов 1..=1000 (строгая ошибка вне диапазона).
pub fn parse_continuous_command(arg: &str) -> Result<ContinuousCommand, String> {
    let arg = arg.trim();
    let parts: Vec<&str> = arg.split_whitespace().collect();
    if parts.is_empty() {
        return Ok(ContinuousCommand::Toggle);
    }
    let head = parts[0].to_ascii_lowercase();
    match head.as_str() {
        "on" | "off" => {
            if parts.len() != 1 {
                return Err(format!(
                    "continuous: /continuous {head} не принимает аргументов (для лимита — /continuous rounds N)"
                ));
            }
            Ok(if head == "on" {
                ContinuousCommand::On
            } else {
                ContinuousCommand::Off
            })
        }
        "rounds" | "limit" | "max" => {
            if parts.len() != 2 {
                return Err(format!(
                    "continuous {head}: укажи одно число 1..=1000, например /continuous rounds 20"
                ));
            }
            let raw = parts[1];
            let n: i64 = raw.parse().map_err(|_| {
                format!("continuous {head}: «{raw}» — не число; нужно целое 1..=1000")
            })?;
            if !(CONT_ROUNDS_MIN as i64..=CONT_ROUNDS_MAX as i64).contains(&n) {
                return Err(format!(
                    "continuous {head}: {raw} вне диапазона {CONT_ROUNDS_MIN}..={CONT_ROUNDS_MAX}"
                ));
            }
            Ok(ContinuousCommand::SetRounds(n as u32))
        }
        _ => Err(format!(
            "continuous: ожидается on|off|rounds N (алиасы limit, max), дано «{arg}»"
        )),
    }
}

/// Результат применения директивы агента `[[herness-set: continuous.max_rounds=N]]`.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum AgentLimitApply {
    /// Директив не было.
    None,
    /// Владелец запретил агенту менять лимит (настройка OFF) — state не изменён.
    IgnoredDisabled,
    /// Лимит применён (значение уже с клампом 1..=1000); stop_reason — если исчерпан.
    Applied { value: u32, stop_reason: Option<String> },
}

/// Применить валидные директивы агента (берётся последняя; кламп 1..=1000).
/// Меняет ТОЛЬКО `max_rounds`; on/off, время, ошибки агенту недоступны (парсер их не отдаёт).
pub fn apply_agent_round_directives(
    allow: bool,
    values: &[u32],
    c: &mut ContinuousState,
) -> AgentLimitApply {
    if values.is_empty() {
        return AgentLimitApply::None;
    }
    if !allow {
        return AgentLimitApply::IgnoredDisabled;
    }
    let value = (*values.last().unwrap()).clamp(CONT_ROUNDS_MIN, CONT_ROUNDS_MAX);
    c.max_rounds = value;
    let stop_reason = if c.enabled && c.rounds >= c.max_rounds {
        Some(format!(
            "новый лимит раундов ({}) ≤ уже пройдено ({})",
            c.max_rounds, c.rounds
        ))
    } else {
        None
    };
    AgentLimitApply::Applied { value, stop_reason }
}

impl ContinuousState {
    /// Проверить бюджет; Err — причина остановки.
    pub fn check_budget(&self, now: f64) -> Result<(), String> {
        if !self.enabled {
            return Err("выключен".to_string());
        }
        if self.rounds >= self.max_rounds {
            return Err(format!("лимит раундов исчерпан ({}/{})", self.rounds, self.max_rounds));
        }
        if self.started_at > 0.0 && (now - self.started_at) >= self.max_wall_time_s as f64 {
            return Err(format!("лимит времени исчерпан ({} с)", self.max_wall_time_s));
        }
        if self.failures >= self.max_consecutive_failures {
            return Err(format!(
                "лимит ошибок подряд исчерпан ({}/{})",
                self.failures, self.max_consecutive_failures
            ));
        }
        if now < self.cooldown_until {
            return Err("backoff после ошибки".to_string());
        }
        Ok(())
    }
}

/// T-411: testable run accounting for Continuous: increment rounds, reset
/// consecutive failures on success, increment/backoff on failure, check budget.
/// Existing stored limits above the UI maximum remain untouched until apply.
pub fn note_continuous_run(c: &mut ContinuousState, ok: bool, now: f64) -> Option<String> {
    if !c.enabled {
        return None;
    }
    c.rounds = c.rounds.saturating_add(1);
    if ok {
        c.failures = 0;
    } else {
        c.failures = c.failures.saturating_add(1);
        c.cooldown_until = now + (5.0 * c.failures as f64).min(60.0);
    }
    c.check_budget(now).err()
}

/// T-393 (H-004/H-009): откуда реально загружено состояние.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum LoadedFrom {
    /// state.json прочитан и валиден.
    Primary,
    /// основной файл отсутствует — новая установка.
    Fresh,
    /// основной файл не прочитан/битый — поднята предыдущая валидная копия.
    Lkg,
    /// ни основной, ни LKG не читаются — память начала с default-состояния (НЕ сохранять успех!).
    Default,
}

/// T-393 (H-004): отчёт о загрузке Store — откуда, что не так, digest/mtime, что с копией.
#[derive(Clone, Debug, Default)]
pub struct LoadReport {
    pub loaded_from: LoadedFrom,
    /// Ошибка основного файла (битый JSON, нет доступа), если была.
    pub error: Option<String>,
    /// sha256 прочитанных байтов источника.
    pub digest: Option<String>,
    /// mtime источника, «ДД.ММ.ГГГГ ЧЧ:ММ:СС».
    pub mtime: Option<String>,
    /// Путь файла-копии, реально использованной при восстановлении.
    pub backup: Option<PathBuf>,
}

impl Default for LoadedFrom {
    fn default() -> Self {
        LoadedFrom::Fresh
    }
}

/// T-393 (H-004/H-005/H-009): класс долговечности данных.
/// Critical — подтверждение только после успешной записи+fsync и LKG.
/// WorkState — рабочее состояние, ошибка показывается, но не блокирует UI.
/// BestEffort — история/квитанции: ошибка логируется, пользователю не обещается сохранение.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum DurabilityClass {
    Critical,
    WorkState,
    BestEffort,
}

impl DurabilityClass {
    pub fn label(self) -> &'static str {
        match self {
            DurabilityClass::Critical => "critical",
            DurabilityClass::WorkState => "workstate",
            DurabilityClass::BestEffort => "best-effort",
        }
    }
}

/// Класс сохранения для пользовательской операции (T-393): CRUD задач/расписаний/ячеек — critical.
pub fn save_class(action: &str) -> DurabilityClass {
    match action {
        "task" | "schedule" | "cell" | "session" | "settings" | "continuous" | "delete" | "restore"
        | "archive" | "goal" | "rename" | "model" | "effort" | "sidebar" => DurabilityClass::Critical,
        "active_cell" | "attention" => DurabilityClass::WorkState,
        _ => DurabilityClass::WorkState,
    }
}

pub struct Store {
    pub path: PathBuf,
    pub state: StateFile,
    /// T-393: отчёт о загрузке (источник, ошибка, digest/mtime, backup) для видимого degraded-состояния.
    pub report: LoadReport,
}

fn state_sha256(bytes: &[u8]) -> String {
    use sha2::{Digest, Sha256};
    let d = Sha256::digest(bytes);
    d.iter().map(|b| format!("{b:02x}")).collect()
}

fn state_mtime(path: &Path) -> Option<String> {
    use chrono::TimeZone;
    let t = fs::metadata(path).ok()?.modified().ok()?;
    let secs = t.duration_since(std::time::UNIX_EPOCH).ok()?.as_secs();
    chrono::Local.timestamp_opt(secs as i64, 0).single().map(|dt| dt.format("%d.%m.%Y %H:%M:%S").to_string())
}

/// T-393: попытка поднять LKG; если и он не читается — default с честным отчётом.
fn load_lkg_or_default(lkg_path: &Path, primary_err: Option<String>) -> (StateFile, LoadReport) {
    match fs::read(lkg_path) {
        Ok(bytes) => {
            let text = String::from_utf8_lossy(&bytes);
            match serde_json::from_str::<StateFile>(&text) {
                Ok(state) => (
                    state,
                    LoadReport {
                        loaded_from: LoadedFrom::Lkg,
                        error: primary_err,
                        digest: Some(state_sha256(&bytes)),
                        mtime: state_mtime(lkg_path),
                        backup: Some(lkg_path.to_path_buf()),
                    },
                ),
                Err(e) => (
                    StateFile::default(),
                    LoadReport {
                        loaded_from: LoadedFrom::Default,
                        error: Some(format!("{}; LKG тоже повреждён: {e}", primary_err.unwrap_or_default())),
                        digest: None,
                        mtime: None,
                        backup: None,
                    },
                ),
            }
        }
        Err(e) => (
            StateFile::default(),
            LoadReport {
                loaded_from: LoadedFrom::Default,
                error: Some(format!("{}; LKG недоступен: {e}", primary_err.unwrap_or_default())),
                digest: None,
                mtime: None,
                backup: None,
            },
        ),
    }
}

/// T-393/F-13: писать через уникальный tmp + fsync файла + атомарный rename + fsync каталога.
fn write_atomic(dir: &Path, target: &Path, bytes: &[u8]) -> Result<(), String> {
    let tag = std::process::id();
    let tmp = dir.join(format!(
        ".{}.{}.{}.tmp",
        target.file_name().and_then(|n| n.to_str()).unwrap_or("state"),
        tag,
        crate::room::rand_hex(6)
    ));
    let write_res = (|| -> Result<(), String> {
        let mut file = fs::OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(&tmp)
            .map_err(|e| format!("не создать {}: {e}", tmp.display()))?;
        file.write_all(bytes).map_err(|e| format!("не записать {}: {e}", tmp.display()))?;
        file.sync_all().map_err(|e| format!("fsync {}: {e}", tmp.display()))?;
        drop(file);
        fs::rename(&tmp, target).map_err(|e| format!("не заменить {}: {e}", target.display()))?;
        // fsync каталога (best-effort на Windows: каталоги нельзя открыть для записи)
        #[cfg(unix)]
        if let Ok(d) = fs::File::open(dir) {
            let _ = d.sync_all();
        }
        Ok(())
    })();
    if write_res.is_err() {
        let _ = fs::remove_file(&tmp);
    }
    write_res
}


impl Store {
    pub fn load(data_dir: &Path, root: &Path) -> Store {
        Self::load_inner(data_dir, root, true)
    }

    /// T-134: чтение state без записи (UI не пишет state при self-spawn reload).
    pub fn load_readonly(data_dir: &Path, root: &Path) -> Store {
        Self::load_inner(data_dir, root, false)
    }

    fn load_inner(data_dir: &Path, root: &Path, persist_migration: bool) -> Store {
        let path = data_dir.join("state.json");
        // T-393 (H-004): загрузка с явным отчётом — откуда взято, что не так, digest/mtime/backup.
        let lkg_path = path.with_file_name("state.json.lkg");
        let (state, report) = match fs::read(&path) {
            Ok(bytes) => {
                let text = String::from_utf8_lossy(&bytes);
                match serde_json::from_str::<StateFile>(&text) {
                    Ok(state) => {
                        let report = LoadReport {
                            loaded_from: LoadedFrom::Primary,
                            error: None,
                            digest: Some(state_sha256(&bytes)),
                            mtime: state_mtime(&path),
                            backup: None,
                        };
                        (state, report)
                    }
                    Err(parse_err) => {
                        let err = format!("state.json повреждён: {parse_err}");
                        load_lkg_or_default(&lkg_path, Some(err))
                    }
                }
            }
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => {
                // Основного файла нет: возможно, его потеряли, но есть LKG — поднимаем с degraded.
                if lkg_path.is_file() {
                    let (s, mut rep) = load_lkg_or_default(&lkg_path, Some("state.json отсутствует".to_string()));
                    rep.error = Some("state.json отсутствует; поднята резервная копия state.json.lkg".to_string());
                    (s, rep)
                } else {
                    (
                        StateFile::default(),
                        LoadReport { loaded_from: LoadedFrom::Fresh, error: None, digest: None, mtime: None, backup: None },
                    )
                }
            }
            Err(e) => {
                let err = format!("state.json не прочитать: {e}");
                load_lkg_or_default(&lkg_path, Some(err))
            }
        };
        let mut state = state;
        if state.version < 2 {
            state.version = 2;
        }
        if state.settings.root.is_empty() {
            state.settings.root = root.to_string_lossy().to_string();
        }
        if state.settings.model.is_empty() {
            state.settings.model = crate::bridge::VISION_MODEL.to_string();
        }
        if state.settings.reasoning_effort.is_empty() {
            state.settings.reasoning_effort = "high".to_string();
        }
        if state.settings.bridge_port == 0 {
            state.settings.bridge_port = crate::bridge::BRIDGE_PORT;
        }
        if state.settings.upstream.is_empty() {
            state.settings.upstream = crate::bridge::UPSTREAM.to_string();
        }
        if state.settings.max_goal_rounds == 0 {
            state.settings.max_goal_rounds = 5;
        }
        if state.settings.usage != "detailed" {
            state.settings.usage = "compact".to_string();
        }
        if !state.cells.iter().any(|c| c.id == MAIN_CELL_ID) {
            state.cells.insert(
                0,
                CellMeta {
                    id: MAIN_CELL_ID.to_string(),
                    name: "Главная".to_string(),
                    role: "lead".to_string(),
                    parent: None,
                    created_at: now_local(),
                },
            );
        }
        if !state.sessions.iter().any(|s| s.id == MAIN_SESSION_ID) {
            state.sessions.insert(
                0,
                SessionMeta {
                    id: MAIN_SESSION_ID.to_string(),
                    cell_id: MAIN_CELL_ID.to_string(),
                    title: "Главная".to_string(),
                    created_at: now_local(),
                    updated_at: now_local(),
                    file: ROOT_HISTORY_MARKER.to_string(),
                    goal: None,
                    archived: false,
                },
            );
        }
        if !state.cells.iter().any(|c| c.id == state.active_cell) {
            state.active_cell = MAIN_CELL_ID.to_string();
        }
        // T-128: старые сабагенты без валидного parent мигрируют к main без потери данных.
        let main_ids: Vec<String> = state
            .cells
            .iter()
            .filter(|c| c.id == MAIN_CELL_ID || is_main_role(&c.role))
            .map(|c| c.id.clone())
            .collect();
        let mut parent_migrated = false;
        for cell in state.cells.iter_mut().filter(|c| c.role == "subagent") {
            let valid = cell
                .parent
                .as_deref()
                .map(|p| main_ids.iter().any(|m| m == p))
                .unwrap_or(false);
            if !valid {
                cell.parent = Some(MAIN_CELL_ID.to_string());
                parent_migrated = true;
            }
        }
        let cells_snapshot: Vec<CellMeta> = state.cells.clone();
        for cell in &cells_snapshot {
            if !state.sessions.iter().any(|s| s.cell_id == cell.id) {
                let sid = format!("{}-default", cell.id);
                let file = if cell.id == MAIN_CELL_ID {
                    ROOT_HISTORY_MARKER.to_string()
                } else {
                    format!("chats/{}.jsonl", cell.id)
                };
                state.sessions.push(SessionMeta {
                    id: sid,
                    cell_id: cell.id.clone(),
                    title: cell.name.clone(),
                    created_at: now_local(),
                    updated_at: now_local(),
                    file,
                    goal: None,
                    archived: false,
                });
            }
            let fallback = state
                .sessions
                .iter()
                .find(|s| s.cell_id == cell.id)
                .map(|s| s.id.clone())
                .unwrap_or_default();
            let valid = state
                .active_sessions
                .get(&cell.id)
                .map(|sid| state.sessions.iter().any(|s| &s.id == sid && s.cell_id == cell.id))
                .unwrap_or(false);
            if !valid {
                state.active_sessions.insert(cell.id.clone(), fallback);
            }
        }
        for session in &mut state.sessions {
            if let Some(goal) = session.goal.as_mut() {
                goal.normalize();
            }
        }
        let store = Store { path, state, report };
        if parent_migrated && persist_migration {
            let _ = store.save();
        }
        store
    }

    /// T-393: сохранение state.json с уникальным tmp, fsync и атомарной подменой; LKG обновляется
    /// только успешно (ошибки LKG не глотаются, но и не ломают основную запись — отражаются в результате).
    pub fn save(&self) -> Result<(), String> {
        let dir = self.path.parent().map(Path::to_path_buf).unwrap_or_default();
        if !dir.as_os_str().is_empty() {
            fs::create_dir_all(&dir).map_err(|e| format!("не создать {}: {e}", dir.display()))?;
        }
        // LKG: перед заменой state.json сохраняем последнее валидное состояние.
        let lkg = self.path.with_file_name("state.json.lkg");
        let mut lkg_note: Option<String> = None;
        if let Ok(old) = fs::read_to_string(&self.path) {
            if serde_json::from_str::<StateFile>(&old).is_ok() {
                if let Err(e) = write_atomic(&dir, &lkg, old.as_bytes()) {
                    lkg_note = Some(format!("LKG не обновлён: {e}"));
                }
            }
        }
        let text = serde_json::to_string_pretty(&self.state).map_err(|e| e.to_string())?;
        let mut payload = text.into_bytes();
        payload.push(b'\n');
        write_atomic(&dir, &self.path, &payload)?;
        if let Some(note) = lkg_note {
            // Основная запись удалась — LKG-ошибка не должна выглядеть как «сохранено без оговорок».
            return Err(note);
        }
        Ok(())
    }

    pub fn sessions_for(&self, cell_id: &str) -> Vec<&SessionMeta> {
        self.state
            .sessions
            .iter()
            .filter(|s| s.cell_id == cell_id && !s.archived)
            .collect()
    }

    pub fn active_session(&self, cell_id: &str) -> Option<&SessionMeta> {
        let sid = self.state.active_sessions.get(cell_id)?;
        self.state.sessions.iter().find(|s| &s.id == sid && s.cell_id == cell_id)
    }

    pub fn session_by_id(&self, session_id: &str) -> Option<&SessionMeta> {
        self.state.sessions.iter().find(|s| s.id == session_id)
    }

    pub fn active_session_mut(&mut self, cell_id: &str) -> Option<&mut SessionMeta> {
        let sid = self.state.active_sessions.get(cell_id)?.clone();
        self.state.sessions.iter_mut().find(|s| s.id == sid && s.cell_id == cell_id)
    }

    /// Путь файла чата активной сессии ячейки (главная default → `<root>/intake/history.jsonl`).
    pub fn session_path(&self, data_dir: &Path, root: &Path, cell_id: &str) -> PathBuf {
        let session = self.active_session(cell_id);
        self.session_path_of(data_dir, root, cell_id, session)
    }

    pub fn session_path_of(
        &self,
        data_dir: &Path,
        root: &Path,
        cell_id: &str,
        session: Option<&SessionMeta>,
    ) -> PathBuf {
        match session {
            Some(s) if s.file == ROOT_HISTORY_MARKER => root.join("intake").join("history.jsonl"),
            Some(s) if !s.file.is_empty() => data_dir.join(&s.file),
            _ => {
                if cell_id == MAIN_CELL_ID {
                    root.join("intake").join("history.jsonl")
                } else {
                    data_dir.join("chats").join(format!("{cell_id}.jsonl"))
                }
            }
        }
    }

    pub fn session_chat_path(&self, data_dir: &Path, root: &Path, session_id: &str) -> Option<(String, PathBuf)> {
        let session = self.session_by_id(session_id)?;
        let path = self.session_path_of(data_dir, root, &session.cell_id, Some(session));
        Some((session.cell_id.clone(), path))
    }

    /// Новая сессия в ячейке; становится активной.
    pub fn new_session(&mut self, cell_id: &str) -> Result<SessionMeta, String> {
        let n = self.state.sessions.iter().filter(|s| s.cell_id == cell_id).count() + 1;
        let id = format!("s-{}-{}", n, crate::room::rand_hex(4));
        let now = now_local();
        let session = SessionMeta {
            id: id.clone(),
            cell_id: cell_id.to_string(),
            title: DEFAULT_SESSION_TITLE.to_string(),
            created_at: now.clone(),
            updated_at: now,
            file: format!("sessions/{cell_id}/{id}.jsonl"),
            goal: None,
            archived: false,
        };
        self.state.sessions.push(session.clone());
        self.state.active_sessions.insert(cell_id.to_string(), id);
        self.state.active_cell = cell_id.to_string();
        self.save()?;
        Ok(session)
    }

    pub fn switch_session(&mut self, cell_id: &str, session_id: &str) -> Result<(), String> {
        let ok = self
            .state
            .sessions
            .iter()
            .any(|s| s.id == session_id && s.cell_id == cell_id);
        if !ok {
            return Err(format!("сессия {session_id} не найдена в ячейке {cell_id}"));
        }
        self.state.active_sessions.insert(cell_id.to_string(), session_id.to_string());
        self.state.active_cell = cell_id.to_string();
        self.save()
    }

    /// Если у активной сессии дефолтный заголовок — взять его из первой задачи.
    pub fn title_session_from_task(&mut self, cell_id: &str, task: &str) {
        let Some(session) = self.active_session_mut(cell_id) else {
            return;
        };
        let is_default = session.title == DEFAULT_SESSION_TITLE
            || session.title.is_empty()
            || (session.id != MAIN_SESSION_ID && session.title == cell_id);
        if is_default {
            session.title = truncate_title(task, 48);
            session.updated_at = now_local();
        }
    }

    /// Обновить goal активной сессии; `None` — убрать.
    pub fn set_goal(&mut self, cell_id: &str, goal: Option<GoalState>) -> Result<(), String> {
        if let Some(session) = self.active_session_mut(cell_id) {
            session.goal = goal;
            session.updated_at = now_local();
        }
        self.save()
    }

    pub fn set_goal_by_session(&mut self, session_id: &str, goal: Option<GoalState>) -> Result<(), String> {
        if let Some(session) = self.state.sessions.iter_mut().find(|s| s.id == session_id) {
            session.goal = goal;
            session.updated_at = now_local();
        }
        self.save()
    }

    /// T-128: новая главная ячейка-проект (несколько проектов; top-tabs только они).
    pub fn create_main_cell(&mut self) -> Result<CellMeta, String> {
        let n = self
            .state
            .cells
            .iter()
            .filter(|c| c.is_main())
            .count()
            + 1;
        let id = format!("project-{}-{}", n, crate::room::rand_hex(4));
        let name = format!("Проект {n}");
        let meta = CellMeta {
            id: id.clone(),
            name: name.clone(),
            role: "main".to_string(),
            parent: None,
            created_at: now_local(),
        };
        self.state.cells.push(meta.clone());
        let sid = format!("{id}-default");
        let now = now_local();
        self.state.sessions.push(SessionMeta {
            id: sid.clone(),
            cell_id: id.clone(),
            title: name,
            created_at: now.clone(),
            updated_at: now,
            file: format!("chats/{id}.jsonl"),
            goal: None,
            archived: false,
        });
        self.state.active_sessions.insert(id.clone(), sid);
        self.state.active_cell = id;
        self.save()?;
        Ok(meta)
    }

    /// Локальная ячейка-сабагент (вкладка с тем же агентом комнаты; механика task-5 — позже).
    pub fn create_subagent(&mut self) -> Result<CellMeta, String> {
        self.create_subagent_for(MAIN_CELL_ID)
    }

    /// T-128: сабагент выбранного главного проекта (`parent`).
    pub fn create_subagent_for(&mut self, parent_id: &str) -> Result<CellMeta, String> {
        let parent = self
            .state
            .cells
            .iter()
            .find(|c| c.id == parent_id)
            .cloned()
            .ok_or_else(|| format!("главная ячейка {parent_id} не найдена"))?;
        if !parent.is_main() {
            return Err("сабагента можно создать только у главной ячейки-проекта".to_string());
        }
        let n = self
            .state
            .cells
            .iter()
            .filter(|c| c.role == "subagent")
            .count()
            + 1;
        let id = format!("sub-{}-{}", n, crate::room::rand_hex(4));
        let meta = CellMeta {
            id: id.clone(),
            name: format!("Сабагент {n}"),
            role: "subagent".to_string(),
            parent: Some(parent_id.to_string()),
            created_at: now_local(),
        };
        self.state.cells.push(meta.clone());
        let sid = format!("{id}-default");
        let now = now_local();
        self.state.sessions.push(SessionMeta {
            id: sid.clone(),
            cell_id: id.clone(),
            title: meta.name.clone(),
            created_at: now.clone(),
            updated_at: now,
            file: format!("chats/{id}.jsonl"),
            goal: None,
            archived: false,
        });
        self.state.active_sessions.insert(id.clone(), sid);
        self.state.active_cell = id;
        self.save()?;
        Ok(meta)
    }

    /// D-103/task-90: архивировать и удалить локальную ячейку-сабагент.
    ///
    /// Только `role=subagent`, не `main`, не во время выполнения. Сначала копируются все
    /// сессии/чаты в `data/archive/cells/<id>/<UTC>/files/`, пишутся `manifest.json` и
    /// `archive/cells/index.jsonl`, проверяются размеры; затем меняется state (active→main),
    /// и только после успешного сохранения удаляются исходники. При ошибке state/архива
    /// исходники и state не меняются. Root/main history и intake не затрагиваются.
    pub fn archive_subagent(
        &mut self,
        cell_id: &str,
        reason: &str,
        running: bool,
    ) -> Result<Option<CellArchiveInfo>, String> {
        let cell = self
            .state
            .cells
            .iter()
            .find(|c| c.id == cell_id)
            .cloned();
        let Some(cell) = cell else {
            return Ok(None);
        };
        if cell.id == MAIN_CELL_ID || cell.role != "subagent" {
            return Err("главную ячейку нельзя архивировать/удалять (только сабагента)".to_string());
        }
        if cell_id.is_empty()
            || cell_id.contains('/')
            || cell_id.contains('\\')
            || cell_id.contains("..")
        {
            return Err("некорректный id ячейки".to_string());
        }
        if running {
            return Err("ячейка выполняется — дождитесь завершения прогона".to_string());
        }
        let parent_main = cell
            .parent
            .clone()
            .filter(|p| self.state.cells.iter().any(|c| c.id == *p && c.is_main()))
            .unwrap_or_else(|| MAIN_CELL_ID.to_string());
        let data_dir = self
            .path
            .parent()
            .ok_or_else(|| "не найден каталог data".to_string())?
            .to_path_buf();
        let sessions: Vec<SessionMeta> = self
            .state
            .sessions
            .iter()
            .filter(|s| s.cell_id == cell_id)
            .cloned()
            .collect();
        let active_session = self.state.active_sessions.get(cell_id).cloned();
        let mut sources: BTreeMap<String, PathBuf> = BTreeMap::new();
        let mut missing: Vec<String> = Vec::new();
        for session in &sessions {
            if session.file.is_empty() || session.file == ROOT_HISTORY_MARKER {
                return Err("ячейка ссылается на root-историю — архивирование отменено".to_string());
            }
            let rel = session.file.replace('\\', "/");
            if rel.starts_with('/') || rel.split('/').any(|p| p == "..") {
                return Err("некорректный путь сессии — архивирование отменено".to_string());
            }
            collect_archive_file(&data_dir, &rel, &mut sources, &mut missing);
        }
        let default_rel = format!("chats/{cell_id}.jsonl");
        collect_archive_file(&data_dir, &default_rel, &mut sources, &mut missing);
        collect_archive_dir(
            &data_dir,
            &data_dir.join("sessions").join(cell_id),
            &format!("sessions/{cell_id}"),
            &mut sources,
        );

        let now = chrono::Utc::now();
        let stamp = now.format("%Y%m%dT%H%M%SZ").to_string();
        let mut archive_dir = data_dir
            .join("archive")
            .join("cells")
            .join(cell_id)
            .join(&stamp);
        if archive_dir.exists() {
            archive_dir = data_dir
                .join("archive")
                .join("cells")
                .join(cell_id)
                .join(format!("{stamp}-{}", crate::room::rand_hex(4)));
        }
        let archive_files = archive_dir.join("files");
        if let Err(err) = fs::create_dir_all(&archive_files) {
            return Err(format!("не создать архив: {err}"));
        }
        let cleanup_archive = |dir: &Path| {
            let _ = fs::remove_dir_all(dir);
        };
        let mut file_rows = Vec::new();
        let mut total_bytes: u64 = 0;
        for (rel, src) in &sources {
            let dst = archive_files.join(rel);
            if let Some(parent) = dst.parent() {
                if let Err(err) = fs::create_dir_all(parent) {
                    cleanup_archive(&archive_dir);
                    return Err(format!("не создать каталог архива: {err}"));
                }
            }
            let bytes = match fs::copy(src, &dst) {
                Ok(n) => n,
                Err(err) => {
                    cleanup_archive(&archive_dir);
                    return Err(format!("не скопировать {}: {err}", src.display()));
                }
            };
            let src_len = fs::metadata(src).map(|m| m.len()).unwrap_or(0);
            let dst_len = fs::metadata(&dst).map(|m| m.len()).unwrap_or(0);
            if dst_len != src_len || bytes != src_len {
                cleanup_archive(&archive_dir);
                return Err(format!("размер копии не совпал: {}", src.display()));
            }
            total_bytes += bytes;
            file_rows.push(serde_json::json!({
                "source": rel,
                "archive": format!("files/{rel}"),
                "bytes": bytes,
            }));
        }
        let archived_at = now.to_rfc3339_opts(chrono::SecondsFormat::Secs, true);
        let manifest = serde_json::json!({
            "schema": "herness.cell-archive.v1",
            "cell": cell,
            "sessions": sessions,
            "active_session": active_session,
            "files": file_rows,
            "missing_files": missing,
            "bytes": total_bytes,
            "archived_at": archived_at,
            "reason": reason,
            "owner": "herness-ui",
        });
        let manifest_path = archive_dir.join("manifest.json");
        if let Err(err) = fs::write(
            &manifest_path,
            serde_json::to_string_pretty(&manifest).unwrap_or_default() + "\n",
        ) {
            cleanup_archive(&archive_dir);
            return Err(format!("не записать manifest: {err}"));
        }
        let index_dir = data_dir.join("archive").join("cells");
        if let Err(err) = fs::create_dir_all(&index_dir) {
            cleanup_archive(&archive_dir);
            return Err(format!("не создать индекс архива: {err}"));
        }
        let index_line = serde_json::json!({
            "schema": "herness.cell-archive.v1",
            "cell_id": cell_id,
            "archived_at": archived_at,
            "path": format!("archive/cells/{cell_id}/{}", archive_dir.file_name().and_then(|n| n.to_str()).unwrap_or("")),
            "sessions": sessions.len(),
            "files": file_rows.len(),
            "bytes": total_bytes,
            "reason": reason,
        });
        if let Err(err) = fs::OpenOptions::new()
            .create(true)
            .append(true)
            .open(index_dir.join("index.jsonl"))
            .and_then(|mut f| writeln!(f, "{}", serde_json::to_string(&index_line).unwrap_or_default()))
        {
            cleanup_archive(&archive_dir);
            return Err(format!("не записать index.jsonl: {err}"));
        }

        // State меняем только после успешного архива; при ошибке save — откат.
        let old_state = self.state.clone();
        let mut next = old_state.clone();
        next.cells.retain(|c| c.id != cell_id);
        next.sessions.retain(|s| s.cell_id != cell_id);
        next.active_sessions.remove(cell_id);
        next.active_cell = parent_main;
        self.state = next;
        if let Err(err) = self.save() {
            self.state = old_state;
            cleanup_archive(&archive_dir);
            return Err(format!("не сохранить state: {err}"));
        }
        // Только теперь удаляем локальные исходники (никогда не root-историю).
        for rel in sources.keys() {
            let _ = fs::remove_file(data_dir.join(rel));
        }
        let sessions_dir = data_dir.join("sessions").join(cell_id);
        if sessions_dir.exists() {
            let _ = fs::remove_dir_all(&sessions_dir);
        }
        crate::log_line(&format!(
            "cells: архивирована и удалена {} ({} файлов, {} байт, сессий {}) → {}",
            cell_id,
            file_rows.len(),
            total_bytes,
            sessions.len(),
            archive_dir.display()
        ));
        Ok(Some(CellArchiveInfo {
            path: archive_dir,
            files: file_rows.len(),
            bytes: total_bytes,
            sessions: sessions.len(),
        }))
    }

    /// T-135: закрыть не-основной проект: архивировать главную + её сабагентов,
    /// сессии/чаты (manifest + index), затем удалить их из state. main защищён;
    /// чужие проекты не затрагиваются; активной становится main.
    pub fn archive_project(
        &mut self,
        project_id: &str,
        reason: &str,
        running: bool,
    ) -> Result<Option<ProjectArchiveInfo>, String> {
        let project = self
            .state
            .cells
            .iter()
            .find(|c| c.id == project_id)
            .cloned();
        let Some(project) = project else {
            return Ok(None);
        };
        if project_id == MAIN_CELL_ID || !project.is_main() || project.role != "main" {
            return Err("основной проект main не закрывается (только не-основной проект)".to_string());
        }
        if project_id.is_empty()
            || project_id.contains('/')
            || project_id.contains('\\')
            || project_id.contains("..")
        {
            return Err("некорректный id проекта".to_string());
        }
        if running {
            return Err("в проекте идёт прогон — дождитесь завершения".to_string());
        }
        let project_cells: Vec<CellMeta> = self
            .state
            .cells
            .iter()
            .filter(|c| {
                c.id == project_id
                    || (c.role == "subagent" && c.parent.as_deref() == Some(project_id))
            })
            .cloned()
            .collect();
        let cell_ids: Vec<String> = project_cells.iter().map(|c| c.id.clone()).collect();
        let subagents = project_cells
            .iter()
            .filter(|c| c.role == "subagent")
            .count();
        let sessions: Vec<SessionMeta> = self
            .state
            .sessions
            .iter()
            .filter(|s| cell_ids.iter().any(|id| id == &s.cell_id))
            .cloned()
            .collect();
        let mut active_sessions: BTreeMap<String, String> = BTreeMap::new();
        for id in &cell_ids {
            if let Some(sid) = self.state.active_sessions.get(id) {
                active_sessions.insert(id.clone(), sid.clone());
            }
        }
        let data_dir = self
            .path
            .parent()
            .ok_or_else(|| "не найден каталог data".to_string())?
            .to_path_buf();
        let mut sources: BTreeMap<String, PathBuf> = BTreeMap::new();
        let mut missing: Vec<String> = Vec::new();
        for session in &sessions {
            if session.file == ROOT_HISTORY_MARKER {
                return Err("проект ссылается на root-историю — архивирование отменено".to_string());
            }
            if session.file.is_empty() {
                continue;
            }
            let rel = session.file.replace('\\', "/");
            if rel.starts_with('/') || rel.split('/').any(|p| p == "..") {
                return Err("некорректный путь сессии — архивирование отменено".to_string());
            }
            collect_archive_file(&data_dir, &rel, &mut sources, &mut missing);
        }
        for id in &cell_ids {
            let default_rel = format!("chats/{id}.jsonl");
            collect_archive_file(&data_dir, &default_rel, &mut sources, &mut missing);
            collect_archive_dir(
                &data_dir,
                &data_dir.join("sessions").join(id),
                &format!("sessions/{id}"),
                &mut sources,
            );
        }

        let now = chrono::Utc::now();
        let stamp = now.format("%Y%m%dT%H%M%SZ").to_string();
        let mut archive_dir = data_dir
            .join("archive")
            .join("projects")
            .join(project_id)
            .join(&stamp);
        if archive_dir.exists() {
            archive_dir = data_dir
                .join("archive")
                .join("projects")
                .join(project_id)
                .join(format!("{stamp}-{}", crate::room::rand_hex(4)));
        }
        let archive_files = archive_dir.join("files");
        if let Err(err) = fs::create_dir_all(&archive_files) {
            return Err(format!("не создать архив проекта: {err}"));
        }
        let cleanup_archive = |dir: &Path| {
            let _ = fs::remove_dir_all(dir);
        };
        let mut file_rows = Vec::new();
        let mut total_bytes: u64 = 0;
        for (rel, src) in &sources {
            let dst = archive_files.join(rel);
            if let Some(parent) = dst.parent() {
                if let Err(err) = fs::create_dir_all(parent) {
                    cleanup_archive(&archive_dir);
                    return Err(format!("не создать каталог архива проекта: {err}"));
                }
            }
            let bytes = match fs::copy(src, &dst) {
                Ok(n) => n,
                Err(err) => {
                    cleanup_archive(&archive_dir);
                    return Err(format!("не скопировать {}: {err}", src.display()));
                }
            };
            let src_len = fs::metadata(src).map(|m| m.len()).unwrap_or(0);
            let dst_len = fs::metadata(&dst).map(|m| m.len()).unwrap_or(0);
            if dst_len != src_len || bytes != src_len {
                cleanup_archive(&archive_dir);
                return Err(format!("размер копии не совпал: {}", src.display()));
            }
            total_bytes += bytes;
            file_rows.push(serde_json::json!({
                "source": rel,
                "archive": format!("files/{rel}"),
                "bytes": bytes,
            }));
        }
        let archived_at = now.to_rfc3339_opts(chrono::SecondsFormat::Secs, true);
        let manifest = serde_json::json!({
            "schema": "herness.project-archive.v1",
            "project": project,
            "cells": project_cells,
            "sessions": sessions,
            "active_sessions": active_sessions,
            "files": file_rows,
            "missing_files": missing,
            "bytes": total_bytes,
            "archived_at": archived_at,
            "reason": reason,
            "owner": "herness-ui",
        });
        let manifest_path = archive_dir.join("manifest.json");
        if let Err(err) = fs::write(
            &manifest_path,
            serde_json::to_string_pretty(&manifest).unwrap_or_default() + "\n",
        ) {
            cleanup_archive(&archive_dir);
            return Err(format!("не записать manifest проекта: {err}"));
        }
        let index_dir = data_dir.join("archive").join("projects");
        if let Err(err) = fs::create_dir_all(&index_dir) {
            cleanup_archive(&archive_dir);
            return Err(format!("не создать индекс архива проектов: {err}"));
        }
        let index_line = serde_json::json!({
            "schema": "herness.project-archive.v1",
            "project_id": project_id,
            "name": project.name,
            "archived_at": archived_at,
            "path": format!("archive/projects/{project_id}/{}", archive_dir.file_name().and_then(|n| n.to_str()).unwrap_or("")),
            "cells": cell_ids.len(),
            "subagents": subagents,
            "sessions": sessions.len(),
            "files": file_rows.len(),
            "bytes": total_bytes,
            "reason": reason,
        });
        if let Err(err) = fs::OpenOptions::new()
            .create(true)
            .append(true)
            .open(index_dir.join("index.jsonl"))
            .and_then(|mut f| writeln!(f, "{}", serde_json::to_string(&index_line).unwrap_or_default()))
        {
            cleanup_archive(&archive_dir);
            return Err(format!("не записать index.jsonl проектов: {err}"));
        }

        // State меняем только после успешного архива; при ошибке save — откат.
        let old_state = self.state.clone();
        let mut next = old_state.clone();
        next.cells.retain(|c| !cell_ids.iter().any(|id| id == &c.id));
        next.sessions
            .retain(|s| !cell_ids.iter().any(|id| id == &s.cell_id));
        for id in &cell_ids {
            next.active_sessions.remove(id);
        }
        next.active_cell = MAIN_CELL_ID.to_string();
        self.state = next;
        if let Err(err) = self.save() {
            self.state = old_state;
            cleanup_archive(&archive_dir);
            return Err(format!("не сохранить state: {err}"));
        }

        // Только теперь удаляем локальные исходники (не root/intake и не чужие проекты).
        for rel in sources.keys() {
            let _ = fs::remove_file(data_dir.join(rel));
        }
        for id in &cell_ids {
            let sessions_dir = data_dir.join("sessions").join(id);
            if sessions_dir.exists() {
                let _ = fs::remove_dir_all(&sessions_dir);
            }
        }
        crate::log_line(&format!(
            "cells: архивирован и удалён проект {} (ячеек {}, сабагентов {}, файлов {}, байт {}, сессий {}) → {}",
            project_id,
            cell_ids.len(),
            subagents,
            file_rows.len(),
            total_bytes,
            sessions.len(),
            archive_dir.display()
        ));
        Ok(Some(ProjectArchiveInfo {
            path: archive_dir,
            cells: cell_ids.len(),
            subagents,
            files: file_rows.len(),
            bytes: total_bytes,
            sessions: sessions.len(),
        }))
    }
}

/// D-103: результат архивирования ячейки (для UI/логов).
#[derive(Clone, Debug)]
pub struct CellArchiveInfo {
    pub path: PathBuf,
    pub files: usize,
    pub bytes: u64,
    pub sessions: usize,
}

/// T-135: результат архивирования проекта (закрытие не-основной главной).
#[derive(Clone, Debug)]
pub struct ProjectArchiveInfo {
    pub path: PathBuf,
    pub cells: usize,
    pub subagents: usize,
    pub files: usize,
    pub bytes: u64,
    pub sessions: usize,
}

fn collect_archive_file(
    data_dir: &Path,
    rel: &str,
    sources: &mut BTreeMap<String, PathBuf>,
    missing: &mut Vec<String>,
) {
    if rel.is_empty() || rel == ROOT_HISTORY_MARKER || rel.contains("..") || rel.starts_with('/') {
        return;
    }
    let src = data_dir.join(rel);
    if src.is_file() {
        sources.entry(rel.to_string()).or_insert(src);
    } else if !missing.iter().any(|m| m == rel) {
        missing.push(rel.to_string());
    }
}

fn collect_archive_dir(
    data_dir: &Path,
    dir: &Path,
    rel_prefix: &str,
    sources: &mut BTreeMap<String, PathBuf>,
) {
    let Ok(entries) = fs::read_dir(dir) else {
        return;
    };
    for entry in entries.flatten() {
        let path = entry.path();
        let name = entry.file_name().to_string_lossy().to_string();
        let rel = format!("{rel_prefix}/{name}");
        if path.is_dir() {
            collect_archive_dir(data_dir, &path, &rel, sources);
        } else if path.is_file() {
            // rel уже относительно data_dir (sessions/<cell>/...).
            let _ = data_dir;
            sources.entry(rel).or_insert(path);
        }
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum CellStatus {
    Idle,
    Running,
    Ready,
    Error,
}

impl CellStatus {
    pub fn label(self) -> &'static str {
        match self {
            CellStatus::Idle => "idle",
            CellStatus::Running => "работает",
            CellStatus::Ready => "готов",
            CellStatus::Error => "ошибка",
        }
    }
}

#[derive(Clone, Debug)]
pub struct Attachment {
    pub path: PathBuf,
    pub name: String,
    pub kind: AttachmentKind,
    pub size: u64,
    /// Для текстовых: содержимое (обрезано до лимита) и флаг обрезки.
    pub text: Option<String>,
    pub truncated: bool,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum AttachmentKind {
    Text,
    Image,
}

impl Attachment {
    pub fn label(&self) -> String {
        match self.kind {
            AttachmentKind::Text => {
                let kb = self.size as f64 / 1024.0;
                if self.truncated {
                    format!("файл: {} ({:.1} КБ, обрезан)", self.name, kb)
                } else {
                    format!("файл: {} ({:.1} КБ)", self.name, kb)
                }
            }
            AttachmentKind::Image => format!("картинка: {} → vision-проба Alibaba", self.name),
        }
    }
}

#[derive(Clone, Debug)]
pub struct Cell {
    pub id: String,
    pub name: String,
    pub role: String,
    pub parent: Option<String>,
    pub chat_path: PathBuf,
    pub rows: Vec<ChatRow>,
    /// T-392: отчёт последнего чтения истории (пропуски/обрыв/ошибка чтения для баннера).
    pub history_report: ReadReport,
    pub running: bool,
    pub last_error: Option<String>,
    pub notice: Option<String>,
    pub input: String,
    pub attachments: Vec<Attachment>,
}

impl Cell {
    pub fn from_meta(meta: &CellMeta, chat_path: PathBuf) -> Cell {
        let report = read_rows_report(&chat_path);
        let rows = report.rows.clone();
        Cell {
            id: meta.id.clone(),
            name: meta.name.clone(),
            role: meta.role.clone(),
            parent: meta.parent.clone(),
            chat_path,
            rows,
            history_report: report,
            running: false,
            last_error: None,
            notice: None,
            input: String::new(),
            attachments: Vec::new(),
        }
    }

    pub fn status(&self) -> CellStatus {
        if self.running {
            CellStatus::Running
        } else if self.last_error.is_some() {
            CellStatus::Error
        } else if self.rows.is_empty() {
            CellStatus::Idle
        } else {
            CellStatus::Ready
        }
    }

    pub fn is_main(&self) -> bool {
        self.id == MAIN_CELL_ID || is_main_role(&self.role)
    }

    pub fn last_row(&self) -> Option<&ChatRow> {
        self.rows.last()
    }

    /// Счётчики сессии для UI: прогонов, секунд, вердикты, оценка токенов (по длине, ≈).
    pub fn stats(&self) -> (usize, f64, usize, usize, usize, usize) {
        let mut pass = 0;
        let mut fail = 0;
        let mut other = 0;
        let mut secs = 0.0;
        let mut chars = 0usize;
        for row in &self.rows {
            secs += row.seconds;
            match row.verdict.trim() {
                "PASS" => pass += 1,
                "FAIL" => fail += 1,
                _ => other += 1,
            }
            chars += row.task.chars().count() + row.answer.chars().count();
        }
        (self.rows.len(), secs, pass, fail, other, chars / 4)
    }
}

pub fn load_cells(store: &Store, root: &Path, data_dir: &Path) -> Vec<Cell> {
    store
        .state
        .cells
        .iter()
        .map(|meta| {
            let path = store.session_path(data_dir, root, &meta.id);
            Cell::from_meta(meta, path)
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("herness-ui-test-{tag}-{}", crate::room::rand_hex(6)));
        let _ = fs::create_dir_all(&dir);
        dir
    }

    #[test]
    fn actions_trace_is_lenient_in_history() {
        let dir = temp_dir("actions-lenient");
        let path = dir.join("chat.jsonl");
        let text = r#"{"task":"44","answer":"44 — NC-019","verdict":"PASS","seconds":12.4,"at":"2026-12-15T18:10:00","actions":[{"kind":"Model","title":"Запрос к модели","args":"deepseek-v4.1-flash","status":"Done","call":1},{"kind":"Tool","title":"read","args":"/mnt/README.md","status":"Done"},{"bogus":true},{"kind":"Tool","title":"search","args":"x","status":"Failed"}]}"#;
        fs::write(&path, text).unwrap();
        let rows = read_rows(&path);
        assert_eq!(rows.len(), 1, "ряд не теряется из-за trace");
        assert_eq!(rows[0].actions.len(), 3, "валидные элементы сохранены, битый пропущен");
        assert_eq!(rows[0].actions[0].title, "Запрос к модели");
        assert_eq!(rows[0].actions[1].label(), "read /mnt/README.md");
        assert_eq!(
            rows[0].actions[2].status,
            crate::stream::ActionStatus::Failed
        );
        // старые записи без actions — пустой трейс
        fs::write(&path, r#"{"task":"привет","answer":"Привет","verdict":"PASS","seconds":1.0,"at":"2026-12-15T18:00:00"}"#).unwrap();
        let old = read_rows(&path);
        assert_eq!(old.len(), 1);
        assert!(old[0].actions.is_empty());
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn append_and_read_rows_tolerates_corrupt_tail() {
        let dir = temp_dir("rows");
        let path = dir.join("chat.jsonl");
        let row = ChatRow {
            task: "Сколько строк в NOT-CLAIMED.md?".to_string(),
            display: None,
            files: vec!["файл: note.txt (1.0 КБ)".to_string()],
            answer: "35 — NC-019".to_string(),
            verdict: "PASS".to_string(),
            seconds: 20.2,
            at: "2026-12-15T11:00:00".to_string(),
            user_message: None,
            diagnostic: None,
            actions: Vec::new(),
            todos: Vec::new(),
            pending: false,
            id: None,
            extra: std::collections::HashMap::new(),
        };
        append_row(&path, &row).expect("append");
        let mut file = fs::OpenOptions::new().append(true).open(&path).unwrap();
        writeln!(file, "{{\"task\": \"обрыв").unwrap();
        let rows = read_rows(&path);
        assert_eq!(rows.len(), 1);
        assert_eq!(rows[0].answer, "35 — NC-019");
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn store_loads_main_cell_and_creates_subagent_session() {
        let data = temp_dir("store-data");
        let root = temp_dir("store-root");
        let mut store = Store::load(&data, &root);
        assert_eq!(store.state.cells[0].id, MAIN_CELL_ID);
        assert_eq!(
            store.session_path(&data, &root, MAIN_CELL_ID),
            root.join("intake").join("history.jsonl")
        );
        let meta = store.create_subagent().expect("create subagent");
        assert_eq!(meta.role, "subagent");
        assert_eq!(meta.parent.as_deref(), Some(MAIN_CELL_ID));
        let child_path = store.session_path(&data, &root, &meta.id);
        assert!(child_path.starts_with(&data));
        let reloaded = Store::load(&data, &root);
        assert!(reloaded.state.cells.iter().any(|c| c.id == meta.id));
        assert_eq!(reloaded.state.active_cell, meta.id);
        let _ = fs::remove_dir_all(&data);
        let _ = fs::remove_dir_all(&root);
    }

    #[test]
    fn sessions_new_switch_title_goal_persist() {
        let data = temp_dir("sess-data");
        let root = temp_dir("sess-root");
        let mut store = Store::load(&data, &root);
        let s1 = store.new_session(MAIN_CELL_ID).expect("new session");
        assert_eq!(store.active_session(MAIN_CELL_ID).unwrap().id, s1.id);
        store.title_session_from_task(MAIN_CELL_ID, "Сколько строк в NOT-CLAIMED.md? Ответь только числом.");
        let active = store.active_session(MAIN_CELL_ID).unwrap();
        assert!(active.title.starts_with("Сколько строк"));
        let goal = GoalState::new("Собрать отчёт", 3);
        store.set_goal(MAIN_CELL_ID, Some(goal.clone())).unwrap();
        let reloaded = Store::load(&data, &root);
        assert_eq!(reloaded.active_session(MAIN_CELL_ID).unwrap().id, s1.id);
        assert_eq!(reloaded.active_session(MAIN_CELL_ID).unwrap().goal.as_ref().unwrap().round, 1);
        reloaded.session_chat_path(&data, &root, &s1.id).unwrap();
        assert!(reloaded
            .session_path_of(&data, &root, MAIN_CELL_ID, reloaded.active_session(MAIN_CELL_ID))
            .starts_with(&data));
        let _ = fs::remove_dir_all(&data);
        let _ = fs::remove_dir_all(&root);
    }

    #[test]
    fn goal_step_rules() {
        let mut goal = GoalState::new("цель", 2);
        assert_eq!(goal_step(&goal, "работаю"), GoalStep::Continue(2));
        assert_eq!(goal_step(&goal, "всё готово, ЦЕЛЬ ДОСТИГНУТА"), GoalStep::Done);
        goal.round = 2;
        assert_eq!(goal_step(&goal, "ещё работаю"), GoalStep::Limit);
        let task = goal_task(&goal, Some("прошлый ответ"));
        assert!(task.contains("Цель сессии (раунд 2 из 2)"));
        assert!(task.contains("прошлый ответ"));
        assert!(task.contains(GOAL_DONE_MARKER));
    }

    #[test]
    fn schedule_persists_in_store() {
        let data = temp_dir("sched-data");
        let root = temp_dir("sched-root");
        let mut store = Store::load(&data, &root);
        let item = crate::schedule::ScheduleItem {
            id: "t-test".to_string(),
            title: "тест".to_string(),
            task: "проверить журнал".to_string(),
            cell_id: MAIN_CELL_ID.to_string(),
            session_id: Some(MAIN_SESSION_ID.to_string()),
            repeat: crate::schedule::Repeat::EveryMinutes(15),
            next_run_at: 1_800_000_900.0,
            enabled: true,
            created_at: now_local(),
            last_run_at: None,
            runs: 0,
        };
        store.state.schedules.push(item);
        store.save().expect("save");
        let reloaded = Store::load(&data, &root);
        assert_eq!(reloaded.state.schedules.len(), 1);
        assert_eq!(reloaded.state.schedules[0].id, "t-test");
        assert_eq!(reloaded.state.schedules[0].repeat, crate::schedule::Repeat::EveryMinutes(15));
        assert_eq!(reloaded.state.schedules[0].next_run_at, 1_800_000_900.0);
        let _ = fs::remove_dir_all(&data);
        let _ = fs::remove_dir_all(&root);
    }

    #[test]
    fn goal_phases_pause_resume_block_complete() {
        let mut goal = GoalState::new("цель", 3);
        assert_eq!(goal.status, "active");
        assert!(goal.armed);
        assert!(goal.continuation_allowed());
        goal.pause();
        assert_eq!(goal.status, "paused");
        assert!(!goal.armed);
        assert!(!goal.continuation_allowed());
        assert!(goal.resume().is_ok());
        assert_eq!(goal.status, "active");
        assert!(goal.armed);
        goal.round = 3;
        assert!(goal.resume().is_ok(), "already active — ok");
        goal.pause();
        assert!(goal.resume().is_err(), "лимит раундов не даёт resume");
        goal.block("ждёт решения владельца");
        assert_eq!(goal.status, "blocked");
        assert_eq!(goal.block_reason.as_deref(), Some("ждёт решения владельца"));
        goal.complete("маркер ЦЕЛЬ ДОСТИГНУТА");
        assert_eq!(goal.status, "complete");
        assert!(!goal.continuation_allowed());
        assert!(goal.resume().is_err(), "завершённую не продолжить");
        // нормализация старых значений
        let mut old = GoalState::new("старая", 2);
        old.status = "failed".to_string();
        old.normalize();
        assert_eq!(old.status, "blocked");
        assert!(old.block_reason.is_some());
        old.status = "done".to_string();
        old.normalize();
        assert_eq!(old.status, "complete");
        old.status = "stopped".to_string();
        old.normalize();
        assert_eq!(old.status, "paused");
    }

    #[test]
    fn continuous_budget_stops_and_resume_rules() {
        let mut c = ContinuousState::default();
        assert!(c.check_budget(100.0).is_err(), "выключен");
        c.enabled = true;
        c.started_at = 100.0;
        assert!(c.check_budget(110.0).is_ok());
        c.rounds = c.max_rounds;
        assert!(c.check_budget(110.0).unwrap_err().contains("лимит раундов"));
        c.rounds = 1;
        c.failures = c.max_consecutive_failures;
        assert!(c.check_budget(110.0).unwrap_err().contains("лимит ошибок"));
        c.failures = 0;
        c.cooldown_until = 200.0;
        assert!(c.check_budget(150.0).unwrap_err().contains("backoff"));
        assert!(c.check_budget(250.0).is_ok());
        c.cooldown_until = 0.0;
        assert!(c.check_budget(100.0 + c.max_wall_time_s as f64 + 1.0).unwrap_err().contains("лимит времени"));
    }

    #[test]
    fn continuous_limits_clamp_and_stop_on_lower() {
        let mut c = ContinuousState::default();
        assert_eq!((c.max_rounds, c.max_wall_time_s, c.max_consecutive_failures), (10, 1800, 3));
        let r = apply_continuous_limits(&mut c, 5000, 1, 999);
        assert_eq!((c.max_rounds, c.max_wall_time_s, c.max_consecutive_failures), (1000, 60, 15));
        assert_eq!(r, ContinuousLimitsApply::Applied { stop_reason: None }, "выключен — без остановки");
        assert_eq!(apply_continuous_limits(&mut c, 5000, 1, 999), ContinuousLimitsApply::Unchanged);
        // включён: уменьшение лимита до/ниже уже пройденного → причина остановки
        c.enabled = true;
        c.rounds = 7;
        c.max_rounds = 10;
        let r = apply_continuous_limits(&mut c, 5, 1800, 3);
        assert_eq!(c.max_rounds, 5);
        match r {
            ContinuousLimitsApply::Applied { stop_reason } => {
                let reason = stop_reason.expect("должна быть причина остановки");
                assert!(reason.contains("лимит раундов"), "{reason}");
                assert!(reason.contains("7"), "{reason}");
            }
            other => panic!("ожидалось Applied, получено {other:?}"),
        }
        // равенство (5 == rounds) тоже останавливает
        c.rounds = 5;
        c.max_rounds = 10;
        match apply_continuous_limits(&mut c, 5, 1800, 3) {
            ContinuousLimitsApply::Applied { stop_reason } => assert!(stop_reason.is_some()),
            other => panic!("ожидалось Applied, получено {other:?}"),
        }
        // увеличение лимита при включённом — без остановки
        c.rounds = 5;
        c.max_rounds = 5;
        c.enabled = true;
        match apply_continuous_limits(&mut c, 20, 1800, 3) {
            ContinuousLimitsApply::Applied { stop_reason } => assert!(stop_reason.is_none()),
            other => panic!("ожидалось Applied, получено {other:?}"),
        }
        // смена только времени/ошибок не останавливает по раундам
        c.rounds = 0;
        c.max_rounds = 10;
        match apply_continuous_limits(&mut c, 10, 3600, 5) {
            ContinuousLimitsApply::Applied { stop_reason } => assert!(stop_reason.is_none()),
            other => panic!("ожидалось Applied, получено {other:?}"),
        }
        assert_eq!(parse_continuous_command("  "), Ok(ContinuousCommand::Toggle));
    }

    #[test]
    fn continuous_command_parses_on_off_rounds_aliases_and_errors() {
        assert_eq!(parse_continuous_command(""), Ok(ContinuousCommand::Toggle));
        assert_eq!(parse_continuous_command("on"), Ok(ContinuousCommand::On));
        assert_eq!(parse_continuous_command("OFF"), Ok(ContinuousCommand::Off));
        assert_eq!(parse_continuous_command("rounds 20"), Ok(ContinuousCommand::SetRounds(20)));
        assert_eq!(parse_continuous_command("  limit   5 "), Ok(ContinuousCommand::SetRounds(5)));
        assert_eq!(parse_continuous_command("max 1000"), Ok(ContinuousCommand::SetRounds(1000)));
        for (arg, needle) in [
            ("rounds 0", "вне диапазона"),
            ("rounds 1001", "вне диапазона"),
            ("rounds -5", "вне диапазона"),
            ("rounds abc", "не число"),
            ("rounds", "укажи одно число"),
            ("rounds 10 20", "укажи одно число"),
            ("limit", "укажи одно число"),
            ("on 5", "не принимает аргументов"),
            ("blink 5", "ожидается on|off|rounds"),
        ] {
            let err = parse_continuous_command(arg).expect_err(arg);
            assert!(err.contains(needle), "{arg}: {err}");
        }
    }

    #[test]
    fn agent_round_directive_respects_toggle_clamp_and_stop() {
        let mut c = ContinuousState::default();
        assert_eq!(apply_agent_round_directives(true, &[], &mut c), AgentLimitApply::None);
        assert_eq!(apply_agent_round_directives(false, &[20], &mut c), AgentLimitApply::IgnoredDisabled);
        assert_eq!(c.max_rounds, 10, "OFF — state не меняется");
        assert_eq!(
            apply_agent_round_directives(true, &[20], &mut c),
            AgentLimitApply::Applied { value: 20, stop_reason: None }
        );
        assert_eq!(c.max_rounds, 20);
        // кламп 1..=1000
        match apply_agent_round_directives(true, &[9999], &mut c) {
            AgentLimitApply::Applied { value, .. } => assert_eq!(value, 1000),
            other => panic!("ожидалось Applied, получено {other:?}"),
        }
        // включён + новый лимит ≤ пройдено → stop_reason; on/off/время/ошибки не меняются
        c.enabled = true;
        c.rounds = 7;
        c.max_wall_time_s = 1800;
        c.max_consecutive_failures = 3;
        match apply_agent_round_directives(true, &[5], &mut c) {
            AgentLimitApply::Applied { value, stop_reason } => {
                assert_eq!(value, 5);
                assert!(stop_reason.unwrap().contains("лимит раундов"));
            }
            other => panic!("ожидалось Applied, получено {other:?}"),
        }
        assert_eq!(c.max_wall_time_s, 1800);
        assert_eq!(c.max_consecutive_failures, 3);
        assert!(c.enabled, "применение директивы не меняет on/off само");
    }

    #[test]
    fn agent_can_set_rounds_setting_defaults_on_and_old_state_is_on() {
        assert!(Settings::default().agent_can_set_continuous_rounds(), "default ON");
        // T-381/UR-07: sidebar open by default and remembered across state JSON.
        assert!(Settings::default().sidebar_open, "sidebar default open");
        let old_sidebar: Settings = serde_json::from_str("{}").unwrap();
        assert!(old_sidebar.sidebar_open, "legacy state without sidebar_open → open");
        let closed_sidebar: Settings =
            serde_json::from_str(r#"{"sidebar_open":false}"#).unwrap();
        assert!(!closed_sidebar.sidebar_open);
        let roundtrip: Settings = serde_json::from_str(
            &serde_json::to_string(&closed_sidebar).unwrap(),
        ).unwrap();
        assert!(!roundtrip.sidebar_open, "collapsed state persists");
        assert!(!Settings::default().sidebar_drawer_open, "narrow drawer default closed");
        let drawer_open: Settings =
            serde_json::from_str(r#"{"sidebar_drawer_open":true}"#).unwrap();
        assert!(drawer_open.sidebar_drawer_open, "narrow drawer state persists");
        let old: Settings = serde_json::from_str("{}").unwrap();
        assert!(old.agent_can_set_continuous_rounds(), "старый state без поля → ON");
        let off: Settings = serde_json::from_str(r#"{"agent_can_set_rounds":false}"#).unwrap();
        assert!(!off.agent_can_set_continuous_rounds());
        let on: Settings = serde_json::from_str(r#"{"agent_can_set_rounds":true}"#).unwrap();
        assert!(on.agent_can_set_continuous_rounds());
    }

    #[test]
    fn pending_history_row_roundtrips_and_final_replacement_removes_it() {
        let dir = temp_dir("pending-history");
        let path = dir.join("history.jsonl");
        let pending = ChatRow {
            task: "шалом".to_string(),
            display: Some("шалом".to_string()),
            files: Vec::new(),
            answer: String::new(),
            verdict: "PENDING".to_string(),
            seconds: 0.0,
            at: "2026-12-15T20:50:00".to_string(),
            user_message: None,
            diagnostic: None,
            actions: Vec::new(),
            todos: Vec::new(),
            pending: true,
            id: Some("T-20261215T173846-aa9b010f".to_string()),
            extra: std::collections::HashMap::new(),
        };
        fs::write(
            &path,
            r#"{"task":"шалом","display":"шалом","answer":"","verdict":"PENDING","pending":true,"id":"T-20261215T173846-aa9b010f","at":"2026-12-15T20:50:00"}"#,
        )
        .unwrap();
        let rows = read_rows(&path);
        assert_eq!(rows.len(), 1);
        assert!(rows[0].is_pending());
        assert_eq!(rows[0].id.as_deref(), Some("T-20261215T173846-aa9b010f"));
        assert_eq!(rows[0].verdict, "PENDING");

        // host атомарно заменяет pending финальным рядом
        let mut final_row = pending.clone();
        final_row.answer = "Привет! Чем помочь?".to_string();
        final_row.verdict = "PASS".to_string();
        final_row.seconds = 4.2;
        final_row.pending = false;
        final_row.user_message = Some("Привет! Чем помочь?".to_string());
        append_row(&path, &final_row).expect("append final");
        let merged = merge_final_row(read_rows(&path), &final_row);
        assert_eq!(merged.len(), 1, "pending заменён финалом без дубля");
        assert_eq!(merged[0].verdict, "PASS");
        assert!(!merged[0].is_pending());
        assert_eq!(merged[0].answer, "Привет! Чем помочь?");
        // повторный merge не добавляет дубль финала
        let again = merge_final_row(merged, &final_row);
        assert_eq!(again.len(), 1);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn pending_row_with_legacy_answer_is_still_pending() {
        let r = ChatRow {
            task: "старое".to_string(),
            verdict: "PENDING".to_string(),
            pending: true,
            answer: "остановлен: застой".to_string(),
            ..Default::default()
        };
        assert!(r.is_pending());
        let bare = ChatRow {
            task: "pending без флага".to_string(),
            verdict: "PENDING".to_string(),
            ..Default::default()
        };
        assert!(bare.is_pending());
    }

    #[test]
    fn pending_row_with_null_seconds_parses() {
        // Точный формат pending-строки host (task-74), включая seconds:null и лишние поля.
        let raw = r#"{"id":"T-20261215T173846-aa9b010f","task":"шалом","display":"шалом","answer":"","verdict":"PENDING","pending":true,"at":"2026-12-15T17:38:46","asked_at":"2026-12-15T17:38:46","kind":"pending","seconds":null,"recovered":true}"#;
        let row: ChatRow = serde_json::from_str(raw).expect("pending-строка не должна теряться");
        assert!(row.is_pending());
        assert_eq!(row.id.as_deref(), Some("T-20261215T173846-aa9b010f"));
        assert_eq!(row.task, "шалом");
        assert_eq!(row.seconds, 0.0);
        assert_eq!(row.answer, "");
        // обычные строки читаются как раньше
        let normal: ChatRow = serde_json::from_str(r#"{"task":"x","answer":"y","verdict":"PASS","seconds":4.2,"at":"2026-12-15T20:00:00"}"#).unwrap();
        assert_eq!(normal.seconds, 4.2);
    }

    #[test]
    fn archive_subagent_keeps_history_and_removes_local_sources() {
        let data = temp_dir("archive-data");
        let root = temp_dir("archive-root");
        let root_hist = root.join("intake").join("history.jsonl");
        fs::create_dir_all(root_hist.parent().unwrap()).unwrap();
        fs::write(&root_hist, "{\"task\":\"main\",\"answer\":\"ok\",\"verdict\":\"PASS\"}\n").unwrap();
        let mut store = Store::load(&data, &root);
        let meta = store.create_subagent().unwrap();
        let id = meta.id.clone();
        let chat = data.join("chats").join(format!("{id}.jsonl"));
        fs::create_dir_all(chat.parent().unwrap()).unwrap();
        fs::write(&chat, "{\"task\":\"привет\",\"answer\":\"Привет\",\"verdict\":\"PASS\"}\n").unwrap();
        let sess = store.new_session(&id).unwrap();
        let sess_path = data.join(&sess.file);
        fs::create_dir_all(sess_path.parent().unwrap()).unwrap();
        fs::write(&sess_path, "{\"task\":\"вторая\",\"answer\":\"ok\",\"verdict\":\"PASS\"}\n").unwrap();
        let before_main = fs::read(&root_hist).unwrap();

        let info = store
            .archive_subagent(&id, "test", false)
            .expect("архив")
            .expect("ячейка найдена");
        assert!(info.path.is_dir());
        assert!(info.files >= 2);
        assert!(info.bytes > 0);
        assert!(info.sessions >= 2);
        let manifest: serde_json::Value = serde_json::from_str(
            &fs::read_to_string(info.path.join("manifest.json")).unwrap(),
        )
        .unwrap();
        assert_eq!(manifest["schema"], "herness.cell-archive.v1");
        assert_eq!(manifest["cell"]["id"], id);
        assert_eq!(manifest["reason"], "test");
        assert!(manifest["bytes"].as_u64().unwrap() > 0);
        let index = fs::read_to_string(data.join("archive").join("cells").join("index.jsonl")).unwrap();
        assert!(index.contains(&id), "index.jsonl содержит id");
        assert!(info.path.join("files").join("chats").join(format!("{id}.jsonl")).is_file());
        // state: ячейка/сессии/active удалены, active → main
        assert!(!store.state.cells.iter().any(|c| c.id == id));
        assert!(!store.state.sessions.iter().any(|s| s.cell_id == id));
        assert!(!store.state.active_sessions.contains_key(&id));
        assert_eq!(store.state.active_cell, MAIN_CELL_ID);
        // исходники удалены, root/main history не тронуты
        assert!(!chat.exists());
        assert!(!sess_path.exists());
        assert_eq!(fs::read(&root_hist).unwrap(), before_main);
        // повторный вызов идемпотентен (ячейки уже нет)
        assert!(store.archive_subagent(&id, "test", false).unwrap().is_none());
        let _ = fs::remove_dir_all(&data);
        let _ = fs::remove_dir_all(&root);
    }

    #[test]
    fn archive_subagent_protects_main_and_blocks_running() {
        let data = temp_dir("archive-protect");
        let root = temp_dir("archive-protect-root");
        let mut store = Store::load(&data, &root);
        assert!(store.archive_subagent(MAIN_CELL_ID, "test", false).is_err());
        assert!(store.state.cells.iter().any(|c| c.id == MAIN_CELL_ID));
        let meta = store.create_subagent().unwrap();
        let id = meta.id.clone();
        let chat = data.join("chats").join(format!("{id}.jsonl"));
        fs::create_dir_all(chat.parent().unwrap()).unwrap();
        fs::write(&chat, "{}\n").unwrap();
        let err = store.archive_subagent(&id, "test", true).unwrap_err();
        assert!(err.contains("выполняется"));
        assert!(store.state.cells.iter().any(|c| c.id == id), "running не удалён");
        assert!(chat.exists(), "файл running не тронут");
        assert!(!data.join("archive").exists(), "архив не создан при отказе");
        // несуществующая ячейка — Ok(None)
        assert!(store.archive_subagent("sub-missing", "test", false).unwrap().is_none());
        let _ = fs::remove_dir_all(&data);
        let _ = fs::remove_dir_all(&root);
    }

    #[test]
    fn state_lkg_falls_back_when_state_is_corrupt() {
        let data = temp_dir("state-lkg");
        let root = temp_dir("state-lkg-root");
        let mut store = Store::load(&data, &root);
        let meta = store.create_subagent().unwrap();
        let id = meta.id.clone();
        store.save().unwrap();
        store.save().unwrap();
        let lkg = data.join("state.json.lkg");
        assert!(lkg.is_file(), "LKG создаётся перед заменой state.json");
        let before = fs::read_to_string(&lkg).unwrap();
        assert!(before.contains(&id));
        // битый основной state не должен откатывать Store к пустому main
        fs::write(data.join("state.json"), "{ broken").unwrap();
        let loaded = Store::load(&data, &root);
        assert!(loaded.state.cells.iter().any(|c| c.id == id));
        assert_eq!(loaded.state.active_cell, id);
        let _ = fs::remove_dir_all(&data);
        let _ = fs::remove_dir_all(&root);
    }

    #[test]
    fn projects_have_multiple_mains_and_subagents_belong_to_parent() {
        let data = temp_dir("projects");
        let root = temp_dir("projects-root");
        let mut store = Store::load(&data, &root);
        let project = store.create_main_cell().unwrap();
        assert_eq!(project.role, "main");
        assert!(project.is_main());
        let sub = store.create_subagent_for(&project.id).unwrap();
        assert_eq!(sub.parent.as_deref(), Some(project.id.as_str()));
        assert_eq!(store.state.active_cell, sub.id);
        let err = store.create_subagent_for("missing").unwrap_err();
        assert!(err.contains("не найдена"), "{err}");
        let default_sub = store.create_subagent().unwrap();
        assert_eq!(default_sub.parent.as_deref(), Some(MAIN_CELL_ID));
        let reloaded = Store::load(&data, &root);
        assert!(reloaded.state.cells.iter().filter(|c| c.is_main()).count() >= 2);
        assert_eq!(
            reloaded
                .state
                .cells
                .iter()
                .find(|c| c.id == sub.id)
                .unwrap()
                .parent
                .as_deref(),
            Some(project.id.as_str())
        );
        let _ = fs::remove_dir_all(&data);
        let _ = fs::remove_dir_all(&root);
    }

    #[test]
    fn legacy_subagent_without_parent_migrates_to_main() {
        let data = temp_dir("legacy-parent");
        let root = temp_dir("legacy-parent-root");
        let mut store = Store::load(&data, &root);
        let sub = store.create_subagent().unwrap();
        // Имитируем старый state: parent отсутствует/невалиден.
        let state_path = data.join("state.json");
        let mut value: serde_json::Value =
            serde_json::from_str(&fs::read_to_string(&state_path).unwrap()).unwrap();
        for cell in value["cells"].as_array_mut().unwrap() {
            if cell["id"] == sub.id.as_str() {
                cell["parent"] = serde_json::Value::Null;
            }
        }
        fs::write(&state_path, serde_json::to_string_pretty(&value).unwrap()).unwrap();
        let loaded = Store::load(&data, &root);
        let migrated = loaded.state.cells.iter().find(|c| c.id == sub.id).unwrap();
        assert_eq!(migrated.parent.as_deref(), Some(MAIN_CELL_ID));
        assert_eq!(loaded.state.cells.len(), 2, "старые данные не потеряны");
        let persisted: serde_json::Value =
            serde_json::from_str(&fs::read_to_string(&state_path).unwrap()).unwrap();
        let persisted_sub = persisted["cells"]
            .as_array()
            .unwrap()
            .iter()
            .find(|c| c["id"] == sub.id.as_str())
            .unwrap();
        assert_eq!(persisted_sub["parent"], MAIN_CELL_ID);
        let _ = fs::remove_dir_all(&data);
        let _ = fs::remove_dir_all(&root);
    }

    #[test]
    fn load_readonly_does_not_write_state_but_migrates_in_memory() {
        let data = temp_dir("readonly-parent");
        let root = temp_dir("readonly-parent-root");
        let mut store = Store::load(&data, &root);
        let sub = store.create_subagent().unwrap();
        let state_path = data.join("state.json");
        let mut value: serde_json::Value =
            serde_json::from_str(&fs::read_to_string(&state_path).unwrap()).unwrap();
        for cell in value["cells"].as_array_mut().unwrap() {
            if cell["id"] == sub.id.as_str() {
                cell["parent"] = serde_json::Value::Null;
            }
        }
        fs::write(&state_path, serde_json::to_string_pretty(&value).unwrap()).unwrap();
        let before = fs::read(&state_path).unwrap();
        let loaded = Store::load_readonly(&data, &root);
        assert_eq!(fs::read(&state_path).unwrap(), before, "read-only reload не пишет state");
        let migrated = loaded.state.cells.iter().find(|c| c.id == sub.id).unwrap();
        assert_eq!(migrated.parent.as_deref(), Some(MAIN_CELL_ID));
        let _ = Store::load(&data, &root);
        assert_ne!(fs::read(&state_path).unwrap(), before, "обычный load сохраняет миграцию");
        let _ = fs::remove_dir_all(&data);
        let _ = fs::remove_dir_all(&root);
    }

    #[test]
    fn archive_project_archives_main_and_subagents_without_touching_foreign() {
        let data = temp_dir("project-archive");
        let root = temp_dir("project-archive-root");
        let mut store = Store::load(&data, &root);
        let project = store.create_main_cell().unwrap();
        let sub = store.create_subagent_for(&project.id).unwrap();
        let foreign = store.create_main_cell().unwrap();
        let foreign_sub = store.create_subagent_for(&foreign.id).unwrap();
        fs::create_dir_all(data.join("chats")).unwrap();
        fs::write(data.join("chats").join(format!("{}.jsonl", project.id)), "{\"task\":\"p\"}\n").unwrap();
        fs::write(data.join("chats").join(format!("{}.jsonl", sub.id)), "{\"task\":\"s\"}\n").unwrap();
        fs::write(data.join("chats").join(format!("{}.jsonl", foreign.id)), "{\"task\":\"f\"}\n").unwrap();
        assert!(store.archive_project("main", "user", false).is_err(), "main защищён");
        assert!(store.archive_project(&project.id, "user", true).is_err(), "running-guard");
        let info = store.archive_project(&project.id, "user", false).unwrap().unwrap();
        assert_eq!(info.cells, 2, "главная проекта + сабагент");
        assert_eq!(info.subagents, 1);
        assert!(info.path.join("manifest.json").is_file());
        assert!(data.join("archive/projects/index.jsonl").is_file());
        let manifest: serde_json::Value =
            serde_json::from_str(&fs::read_to_string(info.path.join("manifest.json")).unwrap()).unwrap();
        assert_eq!(manifest["schema"], "herness.project-archive.v1");
        assert_eq!(manifest["cells"].as_array().unwrap().len(), 2);
        assert!(!store.state.cells.iter().any(|c| c.id == project.id || c.id == sub.id));
        assert!(store.state.cells.iter().any(|c| c.id == MAIN_CELL_ID));
        assert!(store.state.cells.iter().any(|c| c.id == foreign.id), "чужой проект цел");
        assert!(store
            .state
            .cells
            .iter()
            .any(|c| c.id == foreign_sub.id && c.parent.as_deref() == Some(foreign.id.as_str())));
        assert!(!store.state.sessions.iter().any(|s| s.cell_id == project.id || s.cell_id == sub.id));
        assert!(store.state.sessions.iter().any(|s| s.cell_id == foreign.id));
        assert_eq!(store.state.active_cell, MAIN_CELL_ID);
        assert!(!data.join("chats").join(format!("{}.jsonl", project.id)).exists());
        assert!(data.join("chats").join(format!("{}.jsonl", foreign.id)).exists());
        assert!(store.archive_project("missing", "user", false).unwrap().is_none());
        let _ = fs::remove_dir_all(&data);
        let _ = fs::remove_dir_all(&root);
    }

}


#[cfg(test)]
mod t393_store_tests {
    use super::*;

    fn local_temp(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("herness-ui-test-{tag}-{}", crate::room::rand_hex(6)));
        let _ = fs::create_dir_all(&dir);
        dir
    }

    fn dirs(tag: &str) -> (PathBuf, PathBuf) {
        let d = local_temp(&format!("t393-{tag}"));
        let r = local_temp(&format!("t393-{tag}-root"));
        (d, r)
    }

    /// H-004: valid primary → report Primary + digest/mtime; corrupt primary with LKG → Lkg with
    /// backup path; both corrupt → Default with honest error (never invisible fallback).
    #[test]
    fn t393_load_report_primary_lkg_default() {
        // Primary
        let (data, root) = dirs("primary");
        let mut store = Store::load(&data, &root);
        store.create_subagent().unwrap();
        store.save().unwrap();
        let re = Store::load(&data, &root);
        assert_eq!(re.report.loaded_from, LoadedFrom::Primary);
        assert!(re.report.error.is_none());
        assert_eq!(re.report.digest.as_ref().unwrap().len(), 64);
        assert_eq!(re.report.digest.as_ref().unwrap(), &state_sha256(&fs::read(data.join("state.json")).unwrap()));
        assert!(re.report.mtime.as_deref().map(|m| m.contains("2026") || m.contains("20")).unwrap_or(false), "{:?}", re.report.mtime);
        assert!(re.report.backup.is_none());
        // LKG fallback (invisible before)
        let lkg_name = store.state.cells.iter().find(|c| c.role == "subagent").unwrap().id.clone();
        store.save().unwrap(); // LKG now contains lkg_name
        fs::write(data.join("state.json"), "{ broken").unwrap();
        let re = Store::load(&data, &root);
        assert_eq!(re.report.loaded_from, LoadedFrom::Lkg);
        assert!(re.report.error.as_deref().unwrap().contains("повреждён"));
        assert_eq!(re.report.backup.as_ref().unwrap(), &data.join("state.json.lkg"));
        assert_eq!(re.report.digest.as_ref().unwrap(), &state_sha256(&fs::read(data.join("state.json.lkg")).unwrap()));
        assert!(re.report.mtime.is_some());
        assert!(re.state.cells.iter().any(|c| c.id == lkg_name), "LKG actually restored");
        // Default: both corrupt
        fs::write(data.join("state.json.lkg"), "[not json").unwrap();
        let re = Store::load(&data, &root);
        assert_eq!(re.report.loaded_from, LoadedFrom::Default);
        assert!(re.report.error.as_deref().unwrap().contains("LKG"));
        assert!(re.report.backup.is_none());
        assert!(re.report.digest.is_none());
        let _ = fs::remove_dir_all(&data);
        let _ = fs::remove_dir_all(&root);
    }

    /// Fresh install (no state.json, no LKG) stays Fresh with no error; missing primary with LKG recovers.
    #[test]
    fn t393_fresh_and_missing_primary_with_lkg() {
        let (data, root) = dirs("fresh");
        let st = Store::load(&data, &root);
        assert_eq!(st.report.loaded_from, LoadedFrom::Fresh);
        assert!(st.report.error.is_none());
        let mut st = st;
        st.create_subagent().unwrap();
        st.save().unwrap();
        st.save().unwrap();
        fs::remove_file(data.join("state.json")).unwrap();
        let re = Store::load(&data, &root);
        assert_eq!(re.report.loaded_from, LoadedFrom::Lkg);
        assert!(re.report.error.as_deref().unwrap().contains("отсутствует"));
        let _ = fs::remove_dir_all(&data);
        let _ = fs::remove_dir_all(&root);
    }

    /// F-13: save uses unique tmp (no fixed collision name), writes fsync'd payload and leaves no tmp;
    /// failed save (state.json replaced by a directory) returns Err and does not claim success.
    #[test]
    fn t393_save_unique_tmp_fsync_and_failure_is_reported() {
        let (data, root) = dirs("savefail");
        let mut store = Store::load(&data, &root);
        assert_eq!(store.report.loaded_from, LoadedFrom::Fresh);
        // unique tmp names: two dirs/two saves must not leave fixed state.json.tmp behind
        for i in 0..3 {
            store.create_subagent().unwrap();
            store.save().unwrap();
            assert!(!data.join("state.json.tmp").exists(), "fixed tmp name must not be used");
            let names: Vec<String> = fs::read_dir(&data).unwrap().filter_map(|e| e.ok()).map(|e| e.file_name().to_string_lossy().to_string()).collect();
            assert!(names.iter().all(|n| !n.ends_with(".tmp")), "leftover tmp after save {i}: {names:?}");
        }
        // the main file is valid JSON after saves; LKG valid too
        let st: StateFile = serde_json::from_str(&fs::read_to_string(data.join("state.json")).unwrap()).unwrap();
        assert!(st.cells.len() >= 4);
        assert!(data.join("state.json.lkg").is_file());
        // fault injection: target blocked by directory → Err, no success
        let target_dir = dirs("blocked");
        fs::create_dir_all(target_dir.0.join("state.json")).unwrap();
        let blocked = Store::load(&target_dir.0, &target_dir.1);
        let e = blocked.save().unwrap_err();
        assert!(e.contains("не заменить") || e.contains("не записать"), "{e}");
        let leftover: Vec<String> = fs::read_dir(&target_dir.0).unwrap().filter_map(|e| e.ok()).map(|e| e.file_name().to_string_lossy().to_string()).filter(|n| n.ends_with(".tmp")).collect();
        assert!(leftover.is_empty(), "failed save must clean its unique tmp: {leftover:?}");
        // save_error_text surfaces "не сохранено" visibly
        assert!(crate::safety::save_error_text("Задача", &e).contains("не сохранено"));
        let _ = fs::remove_dir_all(&data);
        let _ = fs::remove_dir_all(&root);
        let _ = fs::remove_dir_all(&target_dir.0);
        let _ = fs::remove_dir_all(&target_dir.1);
    }

    #[test]
    fn t393_durability_classes_are_explicit() {
        assert_eq!(save_class("task"), DurabilityClass::Critical);
        assert_eq!(save_class("schedule"), DurabilityClass::Critical);
        assert_eq!(save_class("settings"), DurabilityClass::Critical);
        assert_eq!(save_class("active_cell"), DurabilityClass::WorkState);
        assert_eq!(DurabilityClass::Critical.label(), "critical");
    }
}


#[cfg(test)]
mod t392_history_report_tests {
    use super::*;

    fn d(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("herness-ui-test-t392-{tag}-{}", crate::room::rand_hex(6)));
        let _ = fs::create_dir_all(&dir);
        dir
    }
    fn good(task: &str, answer: &str) -> String {
        format!(r#"{{"task":"{task}","answer":"{answer}","verdict":"PASS","seconds":1.0,"at":"2026-12-15T11:00:00"}}"#)
    }

    /// H-003: absent ≠ empty ≠ error; valid rows with bad middle lines are shown with skipped label;
    /// trailing partial line is flagged separately; read is never rewritten.
    #[test]
    fn t392_missing_empty_valid_and_errors() {
        // missing
        let dir = d("missing");
        let p = dir.join("nope.jsonl");
        let r = read_rows_report(&p);
        assert_eq!(r.file_state, HistoryFileState::Missing);
        assert!(!r.is_degraded());
        assert!(r.warning_text().is_none());
        assert_eq!(r.last_valid_offset, 0);
        // empty 0-byte → Empty, not Missing, not error
        fs::write(&p, "").unwrap();
        let r = read_rows_report(&p);
        assert_eq!(r.file_state, HistoryFileState::Empty);
        assert!(!r.is_degraded());
        assert!(r.warning_text().is_none());
        // valid only
        let text = format!("{}\n{}\n", good("a", "1"), good("b", "2"));
        fs::write(&p, &text).unwrap();
        let r = read_rows_report(&p);
        assert_eq!(r.file_state, HistoryFileState::Ok);
        assert_eq!(r.rows.len(), 2);
        assert_eq!(r.skipped_lines, 0);
        assert!(!r.trailing_partial);
        assert_eq!(r.last_valid_offset as usize, text.len());
        assert!(r.warning_text().is_none());
        // error: path is a directory → Error with text, not empty
        let r = read_rows_report(&dir);
        assert_eq!(r.file_state, HistoryFileState::Error);
        assert!(r.read_error.is_some());
        assert!(r.warning_text().unwrap().contains("не прочитана"));
        let _ = fs::remove_dir_all(&dir);
        // error: permission denied (file locked with deny sharing on Windows; read-only dir on Unix)
        let dir2 = d("denied");
        let p2 = dir2.join("chat.jsonl");
        fs::write(&p2, format!("{}\n", good("ok", "yes"))).unwrap();
        #[cfg(windows)]
        {
            use std::os::windows::fs::OpenOptionsExt;
            let locked = fs::OpenOptions::new().read(true).write(true).share_mode(0).open(&p2);
            if let Ok(_h) = locked {
                let r = read_rows_report(&p2);
                assert_eq!(r.file_state, HistoryFileState::Error, "{:?}", r.read_error);
                assert!(r.read_error.is_some());
            }
        }
        let _ = fs::remove_dir_all(&dir2);
    }

    #[test]
    fn t392_mid_corrupt_and_trailing_partial_are_reported_without_rewrite() {
        let dir = d("mid");
        let p = dir.join("chat.jsonl");
        let text = format!(
            "{}\n{{ broken middle line\n[]\n{}\n{{\"task\": \"обрыв",
            good("a", "1"), good("c", "3")
        );
        fs::write(&p, &text).unwrap();
        let r = read_rows_report(&p);
        assert_eq!(r.file_state, HistoryFileState::Ok);
        assert_eq!(r.rows.len(), 2, "валидные строки вокруг битых видны");
        assert_eq!(r.rows[0].task, "a");
        assert_eq!(r.rows[1].task, "c");
        assert_eq!(r.skipped_lines, 2, "битая середина и не-объект считаются пропуском");
        assert!(r.trailing_partial, "незавершённый хвост — отдельный флаг");
        assert!(r.is_degraded());
        let w = r.warning_text().unwrap();
        assert!(w.contains("частично") && w.contains("2") && w.contains("недописана"), "{w}");
        let expected_off = text.find("{\"task\": \"обрыв").unwrap() as u64;
        assert_eq!(r.last_valid_offset, expected_off);
        assert_eq!(fs::read_to_string(&p).unwrap(), text, "файл не переписан");
        // convenience wrapper still returns valid rows only
        assert_eq!(read_rows(&p).len(), 2);
        let _ = fs::remove_dir_all(&dir);
    }
}
