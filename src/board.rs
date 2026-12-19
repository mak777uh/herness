//! Общая доска задач host-side (task-14, TASKBOARD.md): data/tasks.json + tasks-log.jsonl +
//! tasks-archive.jsonl. Атомарный claim через lock-файл (2 одновременных claim → ровно один).
//! Битый tasks.json — fail-closed: предупреждение, файл откладывается в .corrupt-<ts>, доска пустая.

use serde::{Deserialize, Serialize};
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use crate::cells::now_local;
use crate::plan::{BoardPlan, PlanItem};

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct TaskResult {
    #[serde(default)]
    pub verdict: String,
    #[serde(default)]
    pub answer: String,
    #[serde(default)]
    pub run_id: String,
    #[serde(default)]
    pub evidence: String,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct BoardTask {
    pub id: String,
    pub subject: String,
    #[serde(default)]
    pub description: String,
    /// pending | in_progress | completed
    pub status: String,
    #[serde(default)]
    pub owner: Option<String>,
    #[serde(default)]
    pub created_by: String,
    #[serde(default)]
    pub created_at: String,
    #[serde(default)]
    pub claimed_at: Option<String>,
    #[serde(default)]
    pub completed_at: Option<String>,
    #[serde(default)]
    pub blocked_by: Vec<String>,
    #[serde(default)]
    pub result: Option<TaskResult>,
    #[serde(default = "default_priority")]
    pub priority: String,
    #[serde(default)]
    pub tags: Vec<String>,
    /// Сессия ячейки, в которой шёл прогон (для «открыть чат»).
    #[serde(default)]
    pub session_id: Option<String>,
    /// T-128: проект-владелец (главная ячейка). Старые задачи без поля → `main`.
    #[serde(default = "default_main_id")]
    pub main_id: String,
    /// T-152: optional agent checklist for this task (items + revision + updated_at).
    /// Old tasks without `plan` stay readable; UI only displays, never invents items.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub plan: Option<BoardPlan>,
}

fn default_priority() -> String {
    "normal".to_string()
}

pub fn default_main_id() -> String {
    "main".to_string()
}

impl BoardTask {
    pub fn is_pending(&self) -> bool {
        self.status == "pending"
    }
    pub fn is_progress(&self) -> bool {
        self.status == "in_progress"
    }
    pub fn is_completed(&self) -> bool {
        self.status == "completed"
    }
    pub fn status_label(&self) -> &'static str {
        match self.status.as_str() {
            "pending" => "ожидает",
            "in_progress" => "в работе",
            "completed" => "выполнено",
            _ => "?",
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct BoardState {
    #[serde(default = "one")]
    pub version: u32,
    #[serde(default)]
    pub seq: u64,
    #[serde(default)]
    pub tasks: Vec<BoardTask>,
}

fn one() -> u32 {
    1
}

#[derive(Clone, Debug, Serialize, Deserialize)]
struct ArchivedTask {
    #[serde(flatten)]
    task: BoardTask,
    archived_at: String,
    archived_by: String,
}

fn now_secs() -> f64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or(0.0)
}

struct LockGuard {
    path: PathBuf,
}

impl Drop for LockGuard {
    fn drop(&mut self) {
        let _ = fs::remove_file(&self.path);
    }
}

fn acquire_lock(path: &Path) -> Result<LockGuard, String> {
    let deadline = std::time::Instant::now() + Duration::from_secs(4);
    loop {
        match fs::OpenOptions::new().write(true).create_new(true).open(path) {
            Ok(mut fh) => {
                let _ = writeln!(fh, "{}", std::process::id());
                return Ok(LockGuard { path: path.to_path_buf() });
            }
            Err(err) if err.kind() == std::io::ErrorKind::AlreadyExists => {
                // протухший lock (упавший процесс) — снимаем через 15 с
                if let Ok(meta) = fs::metadata(path) {
                    if let Ok(modified) = meta.modified() {
                        if modified.elapsed().map(|d| d > Duration::from_secs(15)).unwrap_or(false) {
                            let _ = fs::remove_file(path);
                            continue;
                        }
                    }
                }
                if std::time::Instant::now() >= deadline {
                    return Err("доска задач занята другим процессом (lock)".to_string());
                }
                std::thread::sleep(Duration::from_millis(5));
            }
            Err(err) => return Err(format!("не создать lock {}: {err}", path.display())),
        }
    }
}

#[derive(Clone)]
pub struct BoardPaths {
    pub dir: PathBuf,
    pub tasks: PathBuf,
    pub log: PathBuf,
    pub archive: PathBuf,
    pub lock: PathBuf,
}

impl BoardPaths {
    pub fn new(data_dir: &Path) -> BoardPaths {
        BoardPaths {
            dir: data_dir.to_path_buf(),
            tasks: data_dir.join("tasks.json"),
            log: data_dir.join("tasks-log.jsonl"),
            archive: data_dir.join("tasks-archive.jsonl"),
            lock: data_dir.join("tasks.lock"),
        }
    }
}

/// Прочитать tasks.json; None — файла нет; Err — битый. Fail-closed: файл не перезаписывается.
fn read_state(paths: &BoardPaths) -> Result<Option<BoardState>, String> {
    let text = match fs::read_to_string(&paths.tasks) {
        Ok(text) => text,
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => return Ok(None),
        Err(err) => return Err(format!("не прочитать {}: {err}", paths.tasks.display())),
    };
    if text.trim().is_empty() {
        return Ok(None);
    }
    serde_json::from_str::<BoardState>(&text)
        .map(Some)
        .map_err(|err| format!("tasks.json повреждён: {err}"))
}

fn write_state(paths: &BoardPaths, state: &BoardState) -> Result<(), String> {
    fs::create_dir_all(&paths.dir).map_err(|e| format!("не создать {}: {e}", paths.dir.display()))?;
    // JCS-подобный вид: ключи верхнего уровня отсортированы (seq, tasks, version); задачи — как есть.
    let mut obj = serde_json::Map::new();
    obj.insert("seq".to_string(), serde_json::json!(state.seq));
    obj.insert(
        "tasks".to_string(),
        serde_json::to_value(&state.tasks).map_err(|e| e.to_string())?,
    );
    obj.insert("version".to_string(), serde_json::json!(state.version));
    let value = serde_json::Value::Object(obj);
    let text = serde_json::to_string(&value).map_err(|e| e.to_string())?;
    let tmp = paths.tasks.with_extension("json.tmp");
    fs::write(&tmp, text + "\n").map_err(|e| format!("не записать {}: {e}", tmp.display()))?;
    fs::rename(&tmp, &paths.tasks).map_err(|e| format!("не заменить {}: {e}", paths.tasks.display()))
}

fn append_line(path: &Path, value: &serde_json::Value) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("не создать {}: {e}", parent.display()))?;
    }
    let mut file = fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(path)
        .map_err(|e| format!("не открыть {}: {e}", path.display()))?;
    let line = serde_json::to_string(value).map_err(|e| e.to_string())?;
    writeln!(file, "{line}").map_err(|e| format!("не записать {}: {e}", path.display()))
}

fn log_event(paths: &BoardPaths, action: &str, task_id: &str, actor: &str, detail: &str) -> Result<(), String> {
    append_line(
        &paths.log,
        &serde_json::json!({
            "at": now_local(),
            "ts": now_secs(),
            "action": action,
            "task_id": task_id,
            "actor": actor,
            "detail": detail,
        }),
    )
}

/// Выполнить мутацию под локом: перечитать tasks.json, применить f, сохранить, вернуть T.
fn locked<T>(
    paths: &BoardPaths,
    f: impl FnOnce(&mut BoardState, &BoardPaths) -> Result<T, String>,
) -> Result<T, String> {
    fs::create_dir_all(&paths.dir).map_err(|e| format!("не создать {}: {e}", paths.dir.display()))?;
    let _guard = acquire_lock(&paths.lock)?;
    let mut state = match read_state(paths) {
        Ok(Some(state)) => state,
        Ok(None) => BoardState { version: 1, seq: 0, tasks: Vec::new() },
        Err(_) => {
            // осознанная мутация при битом файле: откладываем копию и начинаем с пустой доски
            let backup = paths
                .tasks
                .with_extension(format!("json.corrupt-{}", now_secs() as i64));
            let _ = fs::copy(&paths.tasks, &backup);
            BoardState { version: 1, seq: 0, tasks: Vec::new() }
        }
    };
    state.version = 1;
    let out = f(&mut state, paths)?;
    write_state(paths, &state)?;
    Ok(out)
}

pub struct Board {
    pub paths: BoardPaths,
    pub state: BoardState,
    /// fail-closed: битый tasks.json — доска пустая, показываем предупреждение и не перезаписываем.
    pub warning: Option<String>,
}

impl Board {
    pub fn load(data_dir: &Path) -> Board {
        let paths = BoardPaths::new(data_dir);
        match read_state(&paths) {
            Ok(Some(mut state)) => {
                state.version = 1;
                Board { paths, state, warning: None }
            }
            Ok(None) => Board {
                paths,
                state: BoardState { version: 1, seq: 0, tasks: Vec::new() },
                warning: None,
            },
            Err(err) => {
                // fail-closed: не перезаписываем битый файл, откладываем копию и предупреждаем
                let backup = paths
                    .tasks
                    .with_extension(format!("json.corrupt-{}", now_secs() as i64));
                let mut warning = format!("{err}; доска пустая (файл не перезаписан)");
                if fs::copy(&paths.tasks, &backup).is_ok() {
                    warning.push_str(&format!("; копия: {}", backup.display()));
                }
                Board {
                    paths,
                    state: BoardState { version: 1, seq: 0, tasks: Vec::new() },
                    warning: Some(warning),
                }
            }
        }
    }

    pub fn reload(&mut self) {
        match read_state(&self.paths) {
            Ok(Some(mut state)) => {
                state.version = 1;
                self.state = state;
                self.warning = None;
            }
            Ok(None) => {
                self.state = BoardState { version: 1, seq: 0, tasks: Vec::new() };
                self.warning = None;
            }
            Err(err) => {
                self.warning = Some(err);
            }
        }
    }

    /// Создать задачу (pending).
    pub fn create(
        &mut self,
        subject: &str,
        description: &str,
        priority: &str,
        created_by: &str,
    ) -> Result<BoardTask, String> {
        self.create_for(default_main_id().as_str(), subject, description, priority, created_by)
    }

    /// T-128: создать задачу в проекте `main_id` (главная ячейка).
    pub fn create_for(
        &mut self,
        main_id: &str,
        subject: &str,
        description: &str,
        priority: &str,
        created_by: &str,
    ) -> Result<BoardTask, String> {
        let subject = subject.trim();
        if subject.is_empty() {
            return Err("пустой заголовок задачи".to_string());
        }
        let priority = if priority == "high" { "high" } else { "normal" };
        let subject_owned = subject.to_string();
        let description_owned = description.trim().to_string();
        let created_by_owned = created_by.to_string();
        let main_id_owned = if main_id.trim().is_empty() {
            default_main_id()
        } else {
            main_id.trim().to_string()
        };
        let paths = self.paths.clone();
        let task = locked(&paths, move |state, p| {
            state.seq += 1;
            let id = format!("T-{}-{:03}", chrono::Local::now().format("%Y%m%d"), state.seq);
            let task = BoardTask {
                id: id.clone(),
                subject: subject_owned.clone(),
                description: description_owned.clone(),
                status: "pending".to_string(),
                owner: None,
                created_by: created_by_owned.clone(),
                created_at: now_local(),
                claimed_at: None,
                completed_at: None,
                blocked_by: Vec::new(),
                result: None,
                priority: priority.to_string(),
                tags: Vec::new(),
                session_id: None,
                main_id: main_id_owned.clone(),
                plan: None,
            };
            state.tasks.push(task.clone());
            log_event(
                p,
                "created",
                &id,
                &created_by_owned,
                &format!("{} [{}]", subject_owned, priority),
            )?;
            Ok(task)
        })?;
        self.reload();
        Ok(task)
    }

    /// T-152: set/replace a task's agent plan (whole-list). Empty items clear it.
    /// Validates 3..7 items and <=1 in_progress; bumps revision only when applied.
    pub fn set_plan(&mut self, task_id: &str, items: Vec<PlanItem>) -> Result<BoardTask, String> {
        let items = crate::plan::validate_strict(&items)?;
        let task_id_owned = task_id.to_string();
        let paths = self.paths.clone();
        let task = locked(&paths, move |state, p| {
            let index = state
                .tasks
                .iter()
                .position(|t| t.id == task_id_owned)
                .ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            let task = &mut state.tasks[index];
            let previous = task.plan.as_ref().map(|plan| plan.revision).unwrap_or(0);
            if items.is_empty() {
                task.plan = None;
                log_event(p, "plan", &task_id_owned, task.owner.as_deref().unwrap_or("agent"), "cleared")?;
            } else {
                let total = items.len();
                let completed = items.iter().filter(|item| item.is_completed()).count();
                task.plan = Some(BoardPlan {
                    items,
                    revision: previous.saturating_add(1),
                    updated_at: now_local(),
                });
                log_event(
                    p,
                    "plan",
                    &task_id_owned,
                    task.owner.as_deref().unwrap_or("agent"),
                    &format!("{completed}/{total}"),
                )?;
            }
            Ok(task.clone())
        })?;
        self.reload();
        Ok(task)
    }

    /// Атомарный claim: только pending → in_progress; занятая/выполненная → отказ.
    pub fn claim(&mut self, task_id: &str, owner: &str) -> Result<BoardTask, String> {
        let owner_owned = owner.to_string();
        let task_id_owned = task_id.to_string();
        let paths = self.paths.clone();
        let task = locked(&paths, move |state, p| {
            let index = state
                .tasks
                .iter()
                .position(|t| t.id == task_id_owned)
                .ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            let task_ref = &state.tasks[index];
            if task_ref.is_progress() {
                return Err(format!(
                    "задача {task_id_owned} уже взята ({})",
                    task_ref.owner.as_deref().unwrap_or("?")
                ));
            }
            if task_ref.is_completed() {
                return Err(format!("задача {task_id_owned} уже выполнена"));
            }
            for blocker in &task_ref.blocked_by {
                let done = state
                    .tasks
                    .iter()
                    .find(|t| &t.id == blocker)
                    .map(|t| t.is_completed())
                    .unwrap_or(false);
                if !done {
                    return Err(format!(
                        "задача {task_id_owned} заблокирована: {blocker} не выполнена"
                    ));
                }
            }
            let task = &mut state.tasks[index];
            task.status = "in_progress".to_string();
            task.owner = Some(owner_owned.clone());
            task.claimed_at = Some(now_local());
            let out = task.clone();
            log_event(p, "claimed", &task_id_owned, &owner_owned, "")?;
            Ok(out)
        })?;
        self.reload();
        Ok(task)
    }

    /// Назначить задачу ячейке: pending → in_progress; in_progress → смена owner.
    pub fn assign(&mut self, task_id: &str, owner: &str) -> Result<BoardTask, String> {
        let owner_owned = owner.to_string();
        let task_id_owned = task_id.to_string();
        let paths = self.paths.clone();
        let task = locked(&paths, move |state, p| {
            let index = state
                .tasks
                .iter()
                .position(|t| t.id == task_id_owned)
                .ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            let task_ref = &state.tasks[index];
            if task_ref.is_completed() {
                return Err(format!("задача {task_id_owned} уже выполнена — переоткройте"));
            }
            if task_ref.is_pending() {
                for blocker in &task_ref.blocked_by {
                    let done = state
                        .tasks
                        .iter()
                        .find(|t| &t.id == blocker)
                        .map(|t| t.is_completed())
                        .unwrap_or(false);
                    if !done {
                        return Err(format!(
                            "задача {task_id_owned} заблокирована: {blocker} не выполнена"
                        ));
                    }
                }
            }
            let was_pending = task_ref.is_pending();
            let old_owner = task_ref.owner.clone();
            let task = &mut state.tasks[index];
            task.status = "in_progress".to_string();
            task.owner = Some(owner_owned.clone());
            if was_pending {
                task.claimed_at = Some(now_local());
                log_event(p, "claimed", &task_id_owned, &owner_owned, "назначена")?;
            } else {
                log_event(
                    p,
                    "reassigned",
                    &task_id_owned,
                    &owner_owned,
                    &format!("было: {}", old_owner.unwrap_or_default()),
                )?;
            }
            Ok(task.clone())
        })?;
        self.reload();
        Ok(task)
    }

    /// Завершить задачу (in_progress → completed) с результатом.
    pub fn complete(
        &mut self,
        task_id: &str,
        actor: &str,
        result: Option<TaskResult>,
    ) -> Result<BoardTask, String> {
        let actor_owned = actor.to_string();
        let task_id_owned = task_id.to_string();
        let paths = self.paths.clone();
        let task = locked(&paths, move |state, p| {
            let index = state
                .tasks
                .iter()
                .position(|t| t.id == task_id_owned)
                .ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            let task_ref = &state.tasks[index];
            if task_ref.is_completed() {
                return Err(format!("задача {task_id_owned} уже выполнена"));
            }
            if task_ref.is_pending() {
                return Err(format!(
                    "задача {task_id_owned} не взята — сначала claim/assign"
                ));
            }
            let task = &mut state.tasks[index];
            task.status = "completed".to_string();
            task.completed_at = Some(now_local());
            task.result = result;
            let out = task.clone();
            let detail = out
                .result
                .as_ref()
                .map(|r| format!("verdict={} answer={}", r.verdict, crate::cells::truncate_title(&r.answer, 120)))
                .unwrap_or_default();
            log_event(p, "completed", &task_id_owned, &actor_owned, &detail)?;
            Ok(out)
        })?;
        self.reload();
        Ok(task)
    }

    /// Вернуть задачу в pending (ошибка прогона/отмена); owner сохраняется в detail.
    pub fn release(&mut self, task_id: &str, actor: &str, reason: &str) -> Result<BoardTask, String> {
        let actor_owned = actor.to_string();
        let task_id_owned = task_id.to_string();
        let reason_owned = reason.to_string();
        let paths = self.paths.clone();
        let task = locked(&paths, move |state, p| {
            let index = state
                .tasks
                .iter()
                .position(|t| t.id == task_id_owned)
                .ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            let task = &mut state.tasks[index];
            if task.is_completed() {
                return Err(format!("задача {task_id_owned} уже выполнена"));
            }
            let old_owner = task.owner.clone().unwrap_or_default();
            task.status = "pending".to_string();
            task.owner = None;
            task.claimed_at = None;
            task.session_id = None;
            log_event(p, "failed", &task_id_owned, &actor_owned, &format!("{reason_owned} (owner: {old_owner})"))?;
            Ok(task.clone())
        })?;
        self.reload();
        Ok(task)
    }

    pub fn reopen(&mut self, task_id: &str, actor: &str) -> Result<BoardTask, String> {
        let actor_owned = actor.to_string();
        let task_id_owned = task_id.to_string();
        let paths = self.paths.clone();
        let task = locked(&paths, move |state, p| {
            let index = state
                .tasks
                .iter()
                .position(|t| t.id == task_id_owned)
                .ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            let task = &mut state.tasks[index];
            if task.is_pending() {
                return Err(format!("задача {task_id_owned} и так ожидает"));
            }
            task.status = "pending".to_string();
            task.owner = None;
            task.claimed_at = None;
            task.completed_at = None;
            task.result = None;
            let out = task.clone();
            log_event(p, "reopened", &task_id_owned, &actor_owned, "")?;
            Ok(out)
        })?;
        self.reload();
        Ok(task)
    }

    pub fn delete(&mut self, task_id: &str, actor: &str) -> Result<(), String> {
        let actor_owned = actor.to_string();
        let task_id_owned = task_id.to_string();
        let paths = self.paths.clone();
        locked(&paths, move |state, p| {
            let index = state
                .tasks
                .iter()
                .position(|t| t.id == task_id_owned)
                .ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            if state.tasks[index].is_progress() {
                return Err(format!(
                    "задача {task_id_owned} в работе — нельзя удалить (завершите/верните)"
                ));
            }
            state.tasks.remove(index);
            log_event(p, "deleted", &task_id_owned, &actor_owned, "")?;
            Ok(())
        })?;
        self.reload();
        Ok(())
    }

    /// T-385: archive a non-running task before removing it from the board.
    /// Returns the removed task so the UI can offer a truthful Undo toast.
    pub fn delete_archived(&mut self, task_id: &str, actor: &str) -> Result<BoardTask, String> {
        let actor_owned = actor.to_string();
        let task_id_owned = task_id.to_string();
        let paths = self.paths.clone();
        let removed = locked(&paths, move |state, p| {
            let index = state.tasks.iter().position(|t| t.id == task_id_owned)
                .ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            if state.tasks[index].is_progress() {
                return Err(format!("задача {task_id_owned} в работе — нельзя удалить (завершите/верните)"));
            }
            let task = state.tasks.remove(index);
            append_line(
                &p.archive,
                &serde_json::to_value(ArchivedTask {
                    task: task.clone(),
                    archived_at: now_local(),
                    archived_by: actor_owned.clone(),
                }).map_err(|e| e.to_string())?,
            )?;
            log_event(p, "archived", &task.id, &actor_owned, "delete")?;
            log_event(p, "deleted", &task.id, &actor_owned, "")?;
            Ok(task)
        })?;
        self.reload();
        Ok(removed)
    }

    /// T-385 Undo: restore a task removed by delete_archived(). The archive
    /// line stays (append-only evidence); the active board gets the task back.
    pub fn restore_deleted(&mut self, task: BoardTask, actor: &str) -> Result<(), String> {
        let actor_owned = actor.to_string();
        let paths = self.paths.clone();
        locked(&paths, move |state, p| {
            if state.tasks.iter().any(|t| t.id == task.id) {
                return Err(format!("задача {} уже есть на доске", task.id));
            }
            let task_id = task.id.clone();
            state.tasks.push(task);
            log_event(p, "restored", &task_id, &actor_owned, "undo-delete")?;
            Ok(())
        })?;
        self.reload();
        Ok(())
    }

    /// «Очистить выполненные»: completed → tasks-archive.jsonl, с доски убрать. Возвращает N.
    pub fn clear_completed(&mut self, actor: &str) -> Result<usize, String> {
        self.clear_completed_scope(None, actor)
    }

    /// T-128: «Очистить выполненные» только в проекте `main_id`.
    pub fn clear_completed_for(&mut self, main_id: &str, actor: &str) -> Result<usize, String> {
        self.clear_completed_scope(Some(main_id), actor)
    }

    fn clear_completed_scope(
        &mut self,
        scope: Option<&str>,
        actor: &str,
    ) -> Result<usize, String> {
        let actor_owned = actor.to_string();
        let scope_owned = scope.map(str::to_string);
        let paths = self.paths.clone();
        let count = locked(&paths, move |state, p| {
            let (done, rest): (Vec<BoardTask>, Vec<BoardTask>) =
                state.tasks.drain(..).partition(|t| {
                    t.is_completed()
                        && scope_owned
                            .as_deref()
                            .map(|s| t.main_id == s)
                            .unwrap_or(true)
                });
            let count = done.len();
            for task in &done {
                append_line(
                    &p.archive,
                    &serde_json::to_value(ArchivedTask {
                        task: task.clone(),
                        archived_at: now_local(),
                        archived_by: actor_owned.clone(),
                    })
                    .map_err(|e| e.to_string())?,
                )?;
                log_event(p, "archived", &task.id, &actor_owned, "clear-completed")?;
            }
            state.tasks = rest;
            Ok(count)
        })?;
        self.reload();
        Ok(count)
    }

    /// «Очистить всё»: запрещено при in_progress; всё уходит в архив + журнал. Возвращает N.
    pub fn clear_all(&mut self, actor: &str) -> Result<usize, String> {
        self.clear_all_scope(None, actor)
    }

    /// T-128: «Очистить всё» только в проекте `main_id`; чужие проекты не трогаются.
    pub fn clear_all_for(&mut self, main_id: &str, actor: &str) -> Result<usize, String> {
        self.clear_all_scope(Some(main_id), actor)
    }

    fn clear_all_scope(&mut self, scope: Option<&str>, actor: &str) -> Result<usize, String> {
        let actor_owned = actor.to_string();
        let scope_owned = scope.map(str::to_string);
        let paths = self.paths.clone();
        let count = locked(&paths, move |state, p| {
            let in_scope = |t: &BoardTask| {
                scope_owned
                    .as_deref()
                    .map(|s| t.main_id == s)
                    .unwrap_or(true)
            };
            if state.tasks.iter().any(|t| t.is_progress() && in_scope(t)) {
                return Err("нельзя очистить всё: есть задачи в работе".to_string());
            }
            let (all, rest): (Vec<BoardTask>, Vec<BoardTask>) =
                state.tasks.drain(..).partition(|t| in_scope(t));
            let count = all.len();
            for task in &all {
                append_line(
                    &p.archive,
                    &serde_json::to_value(ArchivedTask {
                        task: task.clone(),
                        archived_at: now_local(),
                        archived_by: actor_owned.clone(),
                    })
                    .map_err(|e| e.to_string())?,
                )?;
                log_event(p, "archived", &task.id, &actor_owned, "clear-all")?;
            }
            state.tasks = rest;
            Ok(count)
        })?;
        self.reload();
        Ok(count)
    }

    /// T-135: архивировать задачи закрываемого проекта (main_id) в tasks-archive.jsonl.
    /// Основной main и задачи других проектов не трогаются; in_progress в проекте блокирует.
    pub fn archive_project_tasks(&mut self, main_id: &str, actor: &str) -> Result<usize, String> {
        if main_id == default_main_id() {
            return Err("основной проект main не закрывается и его задачи не архивируются".to_string());
        }
        let actor_owned = actor.to_string();
        let main_owned = main_id.to_string();
        let paths = self.paths.clone();
        let count = locked(&paths, move |state, p| {
            if state
                .tasks
                .iter()
                .any(|t| t.main_id == main_owned && t.is_progress())
            {
                return Err("в проекте есть задачи в работе — сначала завершите/верните их".to_string());
            }
            let (archived, rest): (Vec<BoardTask>, Vec<BoardTask>) = state
                .tasks
                .drain(..)
                .partition(|t| t.main_id == main_owned);
            let count = archived.len();
            for task in &archived {
                append_line(
                    &p.archive,
                    &serde_json::to_value(ArchivedTask {
                        task: task.clone(),
                        archived_at: now_local(),
                        archived_by: actor_owned.clone(),
                    })
                    .map_err(|e| e.to_string())?,
                )?;
                log_event(p, "archived", &task.id, &actor_owned, "project-archive")?;
            }
            state.tasks = rest;
            Ok(count)
        })?;
        self.reload();
        Ok(count)
    }

    /// Следующая pending-задача для авто-разбора: high раньше normal, затем FIFO (по id).
    pub fn next_pending(&self) -> Option<BoardTask> {
        self.next_pending_for(default_main_id().as_str())
    }

    /// T-128: следующая pending-задача только указанного проекта (main_id).
    pub fn next_pending_for(&self, main_id: &str) -> Option<BoardTask> {
        let mut candidates: Vec<&BoardTask> = self
            .state
            .tasks
            .iter()
            .filter(|t| t.is_pending())
            .filter(|t| t.main_id == main_id)
            .filter(|t| {
                t.blocked_by.iter().all(|blocker| {
                    self.state
                        .tasks
                        .iter()
                        .find(|b| &b.id == blocker)
                        .map(|b| b.is_completed())
                        .unwrap_or(false)
                })
            })
            .collect();
        candidates.sort_by(|a, b| {
            let pa = if a.priority == "high" { 0 } else { 1 };
            let pb = if b.priority == "high" { 0 } else { 1 };
            pa.cmp(&pb).then_with(|| a.id.cmp(&b.id))
        });
        candidates.first().cloned().cloned()
    }

    /// Запомнить сессию ячейки, в которой идёт прогон по задаче (для «открыть чат»).
    pub fn record_session(&mut self, task_id: &str, session_id: &str) {
        let id = task_id.to_string();
        let sid = session_id.to_string();
        let paths = self.paths.clone();
        let _ = locked(&paths, move |state, _p| {
            if let Some(task) = state.tasks.iter_mut().find(|t| t.id == id) {
                task.session_id = Some(sid);
            }
            Ok(())
        });
        self.reload();
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_data(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "herness-ui-board-{tag}-{}",
            crate::room::rand_hex(6)
        ));
        let _ = fs::create_dir_all(&dir);
        dir
    }

    #[test]
    fn parallel_claim_has_exactly_one_winner() {
        let data = temp_data("claim");
        let mut board = Board::load(&data);
        let task = board.create("одна задача", "описание", "normal", "owner").unwrap();
        let id = task.id.clone();
        let mut results = std::thread::scope(|scope| {
            let handles: Vec<_> = (0..2)
                .map(|i| {
                    let data = data.clone();
                    let id = id.clone();
                    scope.spawn(move || {
                        let mut b = Board::load(&data);
                        b.claim(&id, &format!("cell-{i}"))
                    })
                })
                .collect();
            handles
                .into_iter()
                .map(|h| h.join().unwrap())
                .collect::<Vec<_>>()
        });
        let wins = results.iter().filter(|r| r.is_ok()).count();
        let losses = results.iter().filter(|r| r.is_err()).count();
        assert_eq!(wins, 1, "ровно один claim должен выиграть: {results:?}");
        assert_eq!(losses, 1);
        board.reload();
        let saved = board.state.tasks.iter().find(|t| t.id == id).unwrap();
        assert_eq!(saved.status, "in_progress");
        assert!(saved.owner.is_some());
        let log = fs::read_to_string(&board.paths.log).unwrap();
        assert_eq!(log.lines().filter(|l| l.contains("\"claimed\"")).count(), 1);
        let _ = results.drain(..);
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn lifecycle_create_claim_complete_reopen_persist() {
        let data = temp_data("life");
        let mut board = Board::load(&data);
        let task = board.create("Собрать отчёт", "подробно", "high", "owner").unwrap();
        assert!(task.is_pending());
        assert!(board.complete(&task.id, "owner", None).is_err(), "pending нельзя завершить");
        let claimed = board.claim(&task.id, "main").unwrap();
        assert!(claimed.is_progress());
        assert_eq!(claimed.owner.as_deref(), Some("main"));
        assert!(board.claim(&task.id, "sub-1").is_err(), "повторный claim — отказ");
        let done = board
            .complete(
                &task.id,
                "main",
                Some(TaskResult {
                    verdict: "PASS".into(),
                    answer: "35".into(),
                    run_id: "run-1".into(),
                    evidence: "chat".into(),
                }),
            )
            .unwrap();
        assert!(done.is_completed());
        assert_eq!(done.result.as_ref().unwrap().verdict, "PASS");
        let reloaded = Board::load(&data);
        assert_eq!(reloaded.state.tasks.len(), 1);
        assert!(reloaded.state.tasks[0].is_completed());
        let mut board2 = Board::load(&data);
        let reopened = board2.reopen(&task.id, "owner").unwrap();
        assert!(reopened.is_pending());
        assert!(reopened.result.is_none());
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn clear_completed_archives_and_clear_all_respects_in_progress() {
        let data = temp_data("clear");
        let mut board = Board::load(&data);
        let a = board.create("A", "", "normal", "owner").unwrap();
        let b = board.create("B", "", "normal", "owner").unwrap();
        let c = board.create("C", "", "normal", "owner").unwrap();
        board.claim(&a.id, "main").unwrap();
        board.complete(&a.id, "main", None).unwrap();
        board.claim(&b.id, "main").unwrap();
        let n = board.clear_completed("owner").unwrap();
        assert_eq!(n, 1);
        assert_eq!(board.state.tasks.len(), 2);
        assert!(board.state.tasks.iter().all(|t| !t.is_completed()));
        let archive = fs::read_to_string(&board.paths.archive).unwrap();
        assert!(archive.lines().any(|l| l.contains(&a.id)));
        assert!(board.clear_all("owner").is_err(), "in_progress запрещает очистить всё");
        board.complete(&b.id, "main", None).unwrap();
        let n = board.clear_all("owner").unwrap();
        assert_eq!(n, 2);
        assert!(board.state.tasks.is_empty());
        assert_eq!(c.id.starts_with("T-"), true);
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn next_pending_prefers_high_then_fifo_and_skips_blocked() {
        let data = temp_data("queue");
        let mut board = Board::load(&data);
        let first = board.create("первая", "", "normal", "owner").unwrap();
        let second = board.create("вторая", "", "normal", "owner").unwrap();
        let high = board.create("важная", "", "high", "owner").unwrap();
        assert_eq!(board.next_pending().unwrap().id, high.id);
        board.claim(&high.id, "main").unwrap();
        board.complete(&high.id, "main", None).unwrap();
        assert_eq!(board.next_pending().unwrap().id, first.id);
        board.claim(&first.id, "main").unwrap();
        assert_eq!(board.next_pending().unwrap().id, second.id);
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn corrupt_tasks_json_fails_closed_with_warning_and_backup() {
        let data = temp_data("corrupt");
        fs::create_dir_all(&data).unwrap();
        let tasks = data.join("tasks.json");
        fs::write(&tasks, "{ не json").unwrap();
        let mut board = Board::load(&data);
        assert!(board.state.tasks.is_empty());
        assert!(board.warning.is_some());
        assert_eq!(fs::read_to_string(&tasks).unwrap(), "{ не json", "битый файл не перезаписан");
        let backups: Vec<_> = fs::read_dir(&data)
            .unwrap()
            .filter_map(|e| e.ok())
            .filter(|e| e.file_name().to_string_lossy().contains("corrupt"))
            .collect();
        assert_eq!(backups.len(), 1);
        // создание задачи после предупреждения перезапишет файл — осознанное действие
        let t = board.create("новая", "", "normal", "owner").unwrap();
        assert!(t.id.starts_with("T-"));
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn tasks_are_scoped_by_project_and_old_tasks_default_to_main() {
        let data = temp_data("project-scope");
        let mut board = Board::load(&data);
        let old_main = board.create("старая main", "", "normal", "owner").unwrap();
        let other = board
            .create_for("project-2", "задача проекта 2", "", "normal", "owner")
            .unwrap();
        assert_eq!(old_main.main_id, "main");
        assert_eq!(other.main_id, "project-2");
        assert_eq!(board.next_pending().unwrap().id, old_main.id);
        assert_eq!(
            board.next_pending_for("main").unwrap().id,
            old_main.id,
            "next_pending_for main не берёт чужой проект"
        );
        assert_eq!(
            board.next_pending_for("project-2").unwrap().id,
            other.id
        );
        assert!(board.next_pending_for("project-3").is_none());
        // Backward compatibility: старый tasks.json без main_id читается как main.
        let path = board.paths.tasks.clone();
        let mut value: serde_json::Value =
            serde_json::from_str(&fs::read_to_string(&path).unwrap()).unwrap();
        for task in value["tasks"].as_array_mut().unwrap() {
            if task["id"] == old_main.id.as_str() {
                task.as_object_mut().unwrap().remove("main_id");
            }
        }
        fs::write(&path, serde_json::to_string_pretty(&value).unwrap()).unwrap();
        let reloaded = Board::load(&data);
        let parsed_old = reloaded
            .state
            .tasks
            .iter()
            .find(|t| t.id == old_main.id)
            .unwrap();
        assert_eq!(parsed_old.main_id, "main");
        assert_eq!(
            reloaded.next_pending_for("project-2").map(|t| t.id),
            Some(other.id)
        );
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn clearing_completed_is_scoped_to_one_project() {
        let data = temp_data("project-clear");
        let mut board = Board::load(&data);
        let p1 = board
            .create_for("project-1", "p1 done", "", "normal", "owner")
            .unwrap();
        let p2 = board
            .create_for("project-2", "p2 done", "", "normal", "owner")
            .unwrap();
        board.claim(&p1.id, "main").unwrap();
        board.complete(&p1.id, "main", None).unwrap();
        board.claim(&p2.id, "main").unwrap();
        board.complete(&p2.id, "main", None).unwrap();
        assert_eq!(board.clear_completed_for("project-1", "owner").unwrap(), 1);
        board.reload();
        assert!(board.state.tasks.iter().any(|t| t.id == p2.id), "чужой проект не очищен");
        assert!(!board.state.tasks.iter().any(|t| t.id == p1.id));
        assert_eq!(board.clear_all_for("project-2", "owner").unwrap(), 1);
        assert!(board.state.tasks.is_empty());
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn archive_project_tasks_moves_only_project_and_blocks_main_or_progress() {
        let data = temp_data("project-archive-tasks");
        let mut board = Board::load(&data);
        let main_task = board.create("main", "", "normal", "owner").unwrap();
        let project_task = board
            .create_for("project-2", "project task", "", "normal", "owner")
            .unwrap();
        let foreign_task = board
            .create_for("project-3", "foreign", "", "normal", "owner")
            .unwrap();
        assert!(board.archive_project_tasks("main", "owner").is_err());
        board.claim(&project_task.id, "main").unwrap();
        assert!(board.archive_project_tasks("project-2", "owner").is_err());
        board.release(&project_task.id, "main", "test").unwrap();
        assert_eq!(board.archive_project_tasks("project-2", "owner").unwrap(), 1);
        board.reload();
        assert!(!board.state.tasks.iter().any(|t| t.id == project_task.id));
        assert!(board.state.tasks.iter().any(|t| t.id == main_task.id));
        assert!(board.state.tasks.iter().any(|t| t.id == foreign_task.id));
        let archive = fs::read_to_string(&board.paths.archive).unwrap();
        assert!(archive.contains(&project_task.id));
        assert!(!archive.contains(&foreign_task.id));
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn task_plan_is_optional_revisioned_validated_and_persisted() {
        let data = temp_data("task-plan");
        let mut board = Board::load(&data);
        let task = board.create("big task", "desc", "normal", "owner").unwrap();
        assert!(task.plan.is_none(), "old task has no plan");
        let items = vec![
            PlanItem { content: "изучить".into(), status: "completed".into() },
            PlanItem { content: "сделать".into(), status: "in_progress".into() },
            PlanItem { content: "проверить".into(), status: "pending".into() },
        ];
        let updated = board.set_plan(&task.id, items.clone()).unwrap();
        let plan = updated.plan.unwrap();
        assert_eq!(plan.revision, 1);
        assert_eq!(plan.summary(), "1/3");
        assert_eq!(plan.current().unwrap().content, "сделать");
        assert!(!plan.updated_at.is_empty());
        let reloaded = Board::load(&data);
        let persisted = reloaded.state.tasks.iter().find(|t| t.id == task.id).unwrap().plan.clone().unwrap();
        assert_eq!(persisted, plan, "plan survives tasks.json reload");
        let mut next = items.clone();
        next[1].status = "completed".into();
        next[2].status = "in_progress".into();
        let updated2 = board.set_plan(&task.id, next).unwrap();
        assert_eq!(updated2.plan.as_ref().unwrap().revision, 2, "whole-list replace bumps revision");
        assert_eq!(updated2.plan.as_ref().unwrap().summary(), "2/3");
        let before = board.state.tasks.iter().find(|t| t.id == task.id).unwrap().plan.as_ref().unwrap().revision;
        let bad = vec![PlanItem { content: "one".into(), status: "pending".into() }];
        assert!(board.set_plan(&task.id, bad).is_err());
        assert_eq!(board.state.tasks.iter().find(|t| t.id == task.id).unwrap().plan.as_ref().unwrap().revision, before,
            "invalid plan must not change state/revision");
        let cleared = board.set_plan(&task.id, Vec::new()).unwrap();
        assert!(cleared.plan.is_none(), "empty list clears the optional plan");
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn t385_delete_archived_keeps_archive_and_restore_puts_task_back() {
        let data = temp_data("t385-delete-archive");
        let mut board = Board::load(&data);
        let task = board.create("Удалить с архивом", "", "normal", "owner").unwrap();
        let id = task.id.clone();
        let removed = board.delete_archived(&id, "owner").unwrap();
        assert_eq!(removed.id, id);
        assert!(board.state.tasks.iter().all(|t| t.id != id));
        let archive_path = data.join("tasks-archive.jsonl");
        let archive = fs::read_to_string(&archive_path).unwrap();
        assert!(archive.contains(&id), "archive must keep deleted task");
        board.restore_deleted(removed, "owner").unwrap();
        board.reload();
        assert!(board.state.tasks.iter().any(|t| t.id == id), "undo restores task");
        assert!(fs::read_to_string(&archive_path).unwrap().contains(&id), "archive remains append-only");
    }
}
