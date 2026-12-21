//! D-138 / T-345: shared task queue (`data/taskqueue.json`,
//! `herness.taskqueue.r1`) shown in the third Goal Map tab and as per-goal
//! badges on the tree/map. Separate from goalmap/gtd; no worker launch here.

use crate::goal_map::{self, Author, GoalView};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};
use std::fmt;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::SystemTime;

pub const SCHEMA: &str = "herness.taskqueue.r1";
pub const FILE_NAME: &str = "taskqueue.json";

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
#[serde(rename_all = "snake_case")]
pub enum TaskState {
    Queued,
    Running,
    WaitingOwner,
    Done,
    Blocked,
}

impl TaskState {
    pub fn key(self) -> &'static str {
        match self {
            TaskState::Queued => "queued",
            TaskState::Running => "running",
            TaskState::WaitingOwner => "waiting_owner",
            TaskState::Done => "done",
            TaskState::Blocked => "blocked",
        }
    }

    pub fn label(self) -> &'static str {
        match self {
            TaskState::Queued => "в очереди",
            TaskState::Running => "в работе",
            TaskState::WaitingOwner => "ждёт вас",
            TaskState::Done => "готово",
            TaskState::Blocked => "заблокировано",
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct QueueTask {
    pub id: String,
    pub goal_id: String,
    pub title: String,
    pub state: TaskState,
    #[serde(default)]
    pub worker: Option<String>,
    #[serde(default)]
    pub note: String,
    #[serde(default)]
    pub updated_at: String,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct TaskQueueFile {
    pub schema: String,
    #[serde(default)]
    pub revision: u64,
    #[serde(default)]
    pub updated_at: String,
    pub updated_by: Author,
    pub tasks: Vec<QueueTask>,
}

impl TaskQueueFile {
    pub fn empty() -> Self {
        Self {
            schema: SCHEMA.to_string(),
            revision: 0,
            updated_at: String::new(),
            updated_by: Author::Owner,
            tasks: Vec::new(),
        }
    }
}

/// Strict structural validation. Goal references are checked separately with
/// the current GoalView (`validate_goal_refs`) because the queue is a separate
/// file and may be reloaded independently of goalmap.
pub fn validate_file(file: &TaskQueueFile) -> Result<(), String> {
    if file.schema != SCHEMA {
        return Err(format!(
            "неверная schema: ожидается {SCHEMA}, получено {}",
            file.schema
        ));
    }
    let mut ids: BTreeSet<&str> = BTreeSet::new();
    for task in &file.tasks {
        if task.id.trim().is_empty() {
            return Err("пустой id задачи".to_string());
        }
        if !ids.insert(task.id.as_str()) {
            return Err(format!("повторяется id задачи: {}", task.id));
        }
        if task.goal_id.trim().is_empty() {
            return Err(format!("задача {}: пустой goal_id", task.id));
        }
        if task.title.trim().is_empty() {
            return Err(format!("задача {}: пустой title", task.id));
        }
        if task.state == TaskState::Blocked && task.note.trim().is_empty() {
            return Err(format!("задача {}: blocked требует непустой note", task.id));
        }
    }
    Ok(())
}

pub fn validate_goal_refs(file: &TaskQueueFile, view: &GoalView) -> Result<(), String> {
    for task in &file.tasks {
        if !view.nodes.contains_key(&task.goal_id) {
            return Err(format!(
                "задача {} ссылается на неизвестную цель {}",
                task.id, task.goal_id
            ));
        }
    }
    Ok(())
}

/// Per-goal (or overall) task counts. Queued positions are the 1-based order
/// of queued tasks in the `tasks` array; other states do not consume numbers.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct QueueSummary {
    pub running: usize,
    pub waiting_owner: usize,
    pub queued: usize,
    pub queued_numbers: Vec<usize>,
    pub done: usize,
    pub blocked: usize,
}

impl QueueSummary {
    pub fn total(&self) -> usize {
        self.running + self.waiting_owner + self.queued + self.done + self.blocked
    }

    pub fn is_empty(&self) -> bool {
        self.total() == 0
    }

    pub fn queued_numbers_text(&self) -> String {
        let mut shown: Vec<String> = self
            .queued_numbers
            .iter()
            .take(2)
            .map(|n| format!("№{n}"))
            .collect();
        if self.queued_numbers.len() > 2 {
            shown.push(format!("+{}", self.queued_numbers.len() - 2));
        }
        shown.join(", ")
    }

    /// Tree status strip: full words, compact but readable.
    pub fn tree_text(&self) -> String {
        let mut parts: Vec<String> = Vec::new();
        if self.running > 0 {
            parts.push(format!("● {} в работе", self.running));
        }
        if self.waiting_owner > 0 {
            parts.push(format!("! {} ждёт вас", self.waiting_owner));
        }
        if self.queued > 0 {
            parts.push(self.queued_numbers_text());
        }
        if self.done > 0 {
            parts.push(format!("✓ {}", self.done));
        }
        if self.blocked > 0 {
            parts.push(format!("✕ {} блок", self.blocked));
        }
        parts.join(" · ")
    }

    /// Graph status strip: symbols only, fits one node line.
    pub fn map_text(&self) -> String {
        let mut parts: Vec<String> = Vec::new();
        if self.running > 0 {
            parts.push(format!("● {}", self.running));
        }
        if self.waiting_owner > 0 {
            parts.push(format!("! {}", self.waiting_owner));
        }
        if self.queued > 0 {
            parts.push(self.queued_numbers_text());
        }
        if self.done > 0 {
            parts.push(format!("✓ {}", self.done));
        }
        if self.blocked > 0 {
            parts.push(format!("✕ {}", self.blocked));
        }
        parts.join(" · ")
    }
}

/// Per-goal summaries + overall counts for the whole queue file.
pub fn summaries(file: &TaskQueueFile) -> (BTreeMap<String, QueueSummary>, QueueSummary) {
    let mut by_goal: BTreeMap<String, QueueSummary> = BTreeMap::new();
    let mut overall = QueueSummary::default();
    let mut next_queued = 0usize;
    for task in &file.tasks {
        let goal = by_goal.entry(task.goal_id.clone()).or_default();
        match task.state {
            TaskState::Running => {
                goal.running += 1;
                overall.running += 1;
            }
            TaskState::WaitingOwner => {
                goal.waiting_owner += 1;
                overall.waiting_owner += 1;
            }
            TaskState::Queued => {
                next_queued += 1;
                goal.queued += 1;
                goal.queued_numbers.push(next_queued);
                overall.queued += 1;
                overall.queued_numbers.push(next_queued);
            }
            TaskState::Done => {
                goal.done += 1;
                overall.done += 1;
            }
            TaskState::Blocked => {
                goal.blocked += 1;
                overall.blocked += 1;
            }
        }
    }
    (by_goal, overall)
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ReorderDone {
    /// 1-based queue positions before/after this move.
    pub from: usize,
    pub to: usize,
    pub revision: u64,
    pub changed: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum TaskQueueError {
    InvalidFile(String),
    Io(String),
    NotFound,
    FileChanged,
    BadMove(String),
    BadTask(String),
}

impl fmt::Display for TaskQueueError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            TaskQueueError::InvalidFile(msg) => write!(f, "taskqueue.json не прошёл проверку: {msg}"),
            TaskQueueError::Io(msg) => write!(f, "{msg}"),
            TaskQueueError::NotFound => write!(f, "taskqueue.json не найден"),
            TaskQueueError::FileChanged => write!(f, "taskqueue.json изменён извне во время операции"),
            TaskQueueError::BadMove(msg) => write!(f, "{msg}"),
            TaskQueueError::BadTask(msg) => write!(f, "{msg}"),
        }
    }
}

impl std::error::Error for TaskQueueError {}

/// Pure reorder used by the store: queued tasks are reordered among the
/// existing queued slots; every non-queued task keeps its exact array
/// position and relative order. Revision/timestamps are touched by the store.
pub fn reorder_queued(
    file: &mut TaskQueueFile,
    task_id: &str,
    to_queued_index: usize,
) -> Result<(usize, usize, bool), TaskQueueError> {
    let mut queued: Vec<QueueTask> = file
        .tasks
        .iter()
        .filter(|task| task.state == TaskState::Queued)
        .cloned()
        .collect();
    let Some(from) = queued.iter().position(|task| task.id == task_id) else {
        return Err(TaskQueueError::BadMove(format!(
            "задача {task_id} не находится в очереди queued"
        )));
    };
    if queued.is_empty() {
        return Err(TaskQueueError::NotFound);
    }
    let to = to_queued_index.min(queued.len() - 1);
    if from == to {
        return Ok((from + 1, to + 1, false));
    }
    let moved = queued.remove(from);
    queued.insert(to, moved);
    let mut next = queued.into_iter();
    for task in &mut file.tasks {
        if task.state == TaskState::Queued {
            if let Some(replacement) = next.next() {
                // Reorder permutes task identity across the fixed queued
                // slots: per-slot fields stay with the slot (autopool binds
                // worker=slot-N to the queue position, and note/updated_at
                // describe the slot's last touch). Only id/goal_id/title/
                // state move with the task; overwriting the whole object
                // would strip the worker the autopool set on that slot.
                let worker = task.worker.take();
                let note = std::mem::take(&mut task.note);
                let updated_at = std::mem::take(&mut task.updated_at);
                *task = replacement;
                task.worker = worker;
                task.note = note;
                task.updated_at = updated_at;
            }
        }
    }
    Ok((from + 1, to + 1, true))
}

fn file_stamp(path: &Path) -> Option<FileStamp> {
    let meta = fs::metadata(path).ok()?;
    Some(FileStamp {
        modified: meta.modified().ok(),
        len: meta.len(),
    })
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct FileStamp {
    modified: Option<SystemTime>,
    len: u64,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum TaskQueueSync {
    Unchanged,
    Reloaded {
        revision: u64,
        updated_by: Author,
        tasks: usize,
    },
    Error(String),
}

/// File-backed task queue with mtime+len reload and fresh-disk owner reorder.
pub struct TaskQueueStore {
    pub path: PathBuf,
    pub file: Option<TaskQueueFile>,
    pub warning: Option<String>,
    stamp: Option<FileStamp>,
}

impl TaskQueueStore {
    pub fn load(path: impl AsRef<Path>) -> Self {
        let mut store = Self {
            path: path.as_ref().to_path_buf(),
            file: None,
            warning: None,
            stamp: None,
        };
        let _ = store.reload_from_disk();
        store
    }

    fn reload_from_disk(&mut self) -> Result<(u64, Author, usize), String> {
        let stamp = file_stamp(&self.path);
        match fs::read_to_string(&self.path) {
            Ok(text) => {
                let parsed = match serde_json::from_str::<TaskQueueFile>(&text) {
                    Ok(file) => file,
                    Err(err) => {
                        let message = format!("taskqueue.json не разобран: {err}");
                        self.file = None;
                        self.warning = Some(message.clone());
                        self.stamp = stamp;
                        return Err(message);
                    }
                };
                if let Err(err) = validate_file(&parsed) {
                    let message = format!("taskqueue.json не прошёл проверку: {err}");
                    self.file = None;
                    self.warning = Some(message.clone());
                    self.stamp = stamp;
                    return Err(message);
                }
                let revision = parsed.revision;
                let author = parsed.updated_by;
                let count = parsed.tasks.len();
                self.file = Some(parsed);
                self.warning = None;
                self.stamp = stamp;
                Ok((revision, author, count))
            }
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
                self.file = Some(TaskQueueFile::empty());
                self.warning = None;
                self.stamp = None;
                Ok((0, Author::Owner, 0))
            }
            Err(err) => {
                let message = format!("не прочитать {}: {err}", self.path.display());
                self.file = None;
                self.warning = Some(message.clone());
                self.stamp = stamp;
                Err(message)
            }
        }
    }

    /// Read-only reload by mtime+len. Callers must not call this mid-drag if
    /// they want the drag-conflict check against the pre-drag snapshot.
    pub fn sync_from_disk(&mut self) -> TaskQueueSync {
        if file_stamp(&self.path) == self.stamp {
            return TaskQueueSync::Unchanged;
        }
        match self.reload_from_disk() {
            Ok((revision, updated_by, tasks)) => TaskQueueSync::Reloaded {
                revision,
                updated_by,
                tasks,
            },
            Err(err) => TaskQueueSync::Error(err),
        }
    }

    /// Move one queued task to a new 0-based queued position. The fresh disk
    /// file is read first; if it differs from our last stamp, FileChanged is
    /// returned without writing (the caller reloads and tells the owner).
    /// On success the store writes temp+rename, revision++, updated_by=owner.
    pub fn move_queued(
        &mut self,
        task_id: &str,
        to_queued_index: usize,
    ) -> Result<ReorderDone, TaskQueueError> {
        let stamp_before = file_stamp(&self.path);
        if stamp_before != self.stamp {
            return Err(TaskQueueError::FileChanged);
        }
        let text = match fs::read_to_string(&self.path) {
            Ok(text) => text,
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
                return Err(TaskQueueError::NotFound)
            }
            Err(err) => {
                return Err(TaskQueueError::Io(format!(
                    "не прочитать {}: {err}",
                    self.path.display()
                )))
            }
        };
        let mut file = serde_json::from_str::<TaskQueueFile>(&text)
            .map_err(|err| TaskQueueError::InvalidFile(format!("не разобран: {err}")))?;
        validate_file(&file).map_err(TaskQueueError::InvalidFile)?;
        let (from, to, changed) = reorder_queued(&mut file, task_id, to_queued_index)?;
        if !changed {
            return Ok(ReorderDone {
                from,
                to,
                revision: file.revision,
                changed: false,
            });
        }
        file.revision = file.revision.saturating_add(1);
        file.updated_at = goal_map::now_utc();
        file.updated_by = Author::Owner;
        let revision = self.commit_file(file, stamp_before)?;
        Ok(ReorderDone {
            from,
            to,
            revision,
            changed: true,
        })
    }

    /// Owner task creation from the queue tab. Same guarantees as
    /// `move_queued`: fresh disk stamp check, temp+rename, revision++,
    /// updated_by=owner. Id follows `bin/task_add.py`: `tq-YYYYMMDD-NNN`
    /// numbered within today's prefix only. A missing file starts empty.
    /// The caller picks `goal_id` — `validate_goal_refs` still applies on
    /// the next render, so an unknown goal is rejected there, not here.
    pub fn add_task(&mut self, goal_id: &str, title: &str) -> Result<String, TaskQueueError> {
        let goal_id = goal_id.trim();
        let title = title.trim();
        if goal_id.is_empty() {
            return Err(TaskQueueError::BadTask("задача не добавлена: пустой goal_id".to_string()));
        }
        if title.is_empty() {
            return Err(TaskQueueError::BadTask("задача не добавлена: пустой title".to_string()));
        }
        let stamp_before = file_stamp(&self.path);
        if stamp_before != self.stamp {
            return Err(TaskQueueError::FileChanged);
        }
        let mut file = match fs::read_to_string(&self.path) {
            Ok(text) => serde_json::from_str::<TaskQueueFile>(&text)
                .map_err(|err| TaskQueueError::InvalidFile(format!("не разобран: {err}")))?,
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => TaskQueueFile::empty(),
            Err(err) => {
                return Err(TaskQueueError::Io(format!(
                    "не прочитать {}: {err}",
                    self.path.display()
                )))
            }
        };
        validate_file(&file).map_err(TaskQueueError::InvalidFile)?;
        let now = goal_map::now_utc();
        let prefix = format!("tq-{}-", now[..10].replace('-', ""));
        let mut max_num = 0u32;
        for task in &file.tasks {
            if let Some(tail) = task.id.strip_prefix(prefix.as_str()) {
                if let Ok(num) = tail.parse::<u32>() {
                    max_num = max_num.max(num);
                }
            }
        }
        let task_id = format!("{prefix}{:03}", max_num + 1);
        file.tasks.push(QueueTask {
            id: task_id.clone(),
            goal_id: goal_id.to_string(),
            title: title.to_string(),
            state: TaskState::Queued,
            worker: None,
            note: String::new(),
            updated_at: now.clone(),
        });
        file.revision = file.revision.saturating_add(1);
        file.updated_at = now;
        file.updated_by = Author::Owner;
        self.commit_file(file, stamp_before)?;
        Ok(task_id)
    }

    /// Shared tail of `move_queued`/`add_task`: validate, serialize,
    /// temp+rename with a fresh-disk stamp recheck, then adopt in memory.
    /// Returns the new revision.
    fn commit_file(
        &mut self,
        file: TaskQueueFile,
        stamp_before: Option<FileStamp>,
    ) -> Result<u64, TaskQueueError> {
        validate_file(&file).map_err(TaskQueueError::InvalidFile)?;
        let serialized = serde_json::to_string_pretty(&file)
            .map_err(|err| TaskQueueError::Io(err.to_string()))?
            + "\n";
        if let Some(parent) = self.path.parent() {
            fs::create_dir_all(parent).map_err(|err| {
                TaskQueueError::Io(format!("не создать {}: {err}", parent.display()))
            })?;
        }
        let tmp = self.path.with_extension("json.tmp");
        fs::write(&tmp, serialized).map_err(|err| {
            TaskQueueError::Io(format!("не записать {}: {err}", tmp.display()))
        })?;
        if file_stamp(&self.path) != stamp_before {
            let _ = fs::remove_file(&tmp);
            return Err(TaskQueueError::FileChanged);
        }
        fs::rename(&tmp, &self.path).map_err(|err| {
            let _ = fs::remove_file(&tmp);
            TaskQueueError::Io(format!("не заменить {}: {err}", self.path.display()))
        })?;
        self.stamp = file_stamp(&self.path);
        self.warning = None;
        let revision = file.revision;
        self.file = Some(file);
        Ok(revision)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::goal_map::{GoalNode, GoalRevision, GoalStatus};
    use std::time::Duration;

    fn task(id: &str, goal: &str, state: TaskState) -> QueueTask {
        QueueTask {
            id: id.to_string(),
            goal_id: goal.to_string(),
            title: format!("Task {id}"),
            state,
            worker: if state == TaskState::Running {
                Some("agent-1".to_string())
            } else {
                None
            },
            note: if state == TaskState::Blocked {
                "blocked reason".to_string()
            } else {
                String::new()
            },
            updated_at: "2026-12-18T18:00:00Z".to_string(),
        }
    }

    fn file(tasks: Vec<QueueTask>) -> TaskQueueFile {
        TaskQueueFile {
            schema: SCHEMA.to_string(),
            revision: 3,
            updated_at: "2026-12-18T18:00:00Z".to_string(),
            updated_by: Author::Agent,
            tasks,
        }
    }

    fn view() -> GoalView {
        let rev = GoalRevision {
            goal_id: "g-root".to_string(),
            revision: 1,
            parent_id: None,
            statement: "Root".to_string(),
            done_when: "done".to_string(),
            next_step: "next".to_string(),
            status: GoalStatus::Active,
            task_refs: vec![],
            evidence_refs: vec![],
            author: Author::Owner,
            at: "2026-12-18T18:00:00Z".to_string(),
            why: "test".to_string(),
        };
        let node = GoalNode {
            history: vec![rev.clone()],
            current: rev,
            children: vec![],
        };
        GoalView {
            project_id: "main".to_string(),
            title: "Test".to_string(),
            root_id: Some("g-root".to_string()),
            nodes: BTreeMap::from([("g-root".to_string(), node)]),
            order: vec!["g-root".to_string()],
        }
    }

    #[test]
    fn validates_strict_schema_ids_blocked_note_and_goal_refs() {
        assert!(validate_file(&file(vec![
            task("tq-1", "g-root", TaskState::Queued),
            task("tq-2", "g-root", TaskState::Blocked),
        ]))
        .is_ok());
        assert!(validate_file(&file(vec![
            task("tq-1", "g-root", TaskState::Queued),
            task("tq-1", "g-root", TaskState::Done),
        ]))
        .unwrap_err()
        .contains("повторяется id"));
        let mut bad_blocked = task("tq-2", "g-root", TaskState::Blocked);
        bad_blocked.note = "  ".to_string();
        assert!(validate_file(&file(vec![bad_blocked]))
            .unwrap_err()
            .contains("blocked требует"));
        let mut bad_schema = file(vec![task("tq-1", "g-root", TaskState::Queued)]);
        bad_schema.schema = "other".to_string();
        assert!(validate_file(&bad_schema).unwrap_err().contains("schema"));
        let v = view();
        let bad_goal = file(vec![task("tq-1", "g-missing", TaskState::Queued)]);
        assert!(validate_goal_refs(&bad_goal, &v)
            .unwrap_err()
            .contains("неизвестную цель"));
        let unknown = r#"{"schema":"herness.taskqueue.r1","updated_by":"agent","tasks":[],"surprise":1}"#;
        assert!(serde_json::from_str::<TaskQueueFile>(unknown).is_err());
        let unknown_task = r#"{"schema":"herness.taskqueue.r1","updated_by":"agent","tasks":[{"id":"tq-1","goal_id":"g-root","title":"x","state":"queued","extra":1}]}"#;
        assert!(serde_json::from_str::<TaskQueueFile>(unknown_task).is_err());
    }

    #[test]
    fn queue_numbers_and_goal_summaries_ignore_nonqueued_states() {
        let f = file(vec![
            task("tq-1", "g-root", TaskState::Running),
            task("tq-2", "g-root", TaskState::Queued),
            task("tq-3", "g-root", TaskState::WaitingOwner),
            task("tq-4", "g-root", TaskState::Queued),
            task("tq-5", "g-root", TaskState::Done),
            task("tq-6", "g-root", TaskState::Blocked),
        ]);
        let (by, overall) = summaries(&f);
        let s = &by["g-root"];
        assert_eq!(s.running, 1);
        assert_eq!(s.waiting_owner, 1);
        assert_eq!(s.queued, 2);
        assert_eq!(s.queued_numbers, vec![1, 2]);
        assert_eq!(s.done, 1);
        assert_eq!(s.blocked, 1);
        assert_eq!(overall.queued_numbers, vec![1, 2]);
        assert_eq!(s.tree_text(), "● 1 в работе · ! 1 ждёт вас · №1, №2 · ✓ 1 · ✕ 1 блок");
        assert_eq!(s.map_text(), "● 1 · ! 1 · №1, №2 · ✓ 1 · ✕ 1");
    }

    #[test]
    fn reorder_only_queued_slots_preserves_other_states_and_order() {
        let mut f = file(vec![
            task("run", "g-root", TaskState::Running),
            task("q1", "g-root", TaskState::Queued),
            task("wait", "g-root", TaskState::WaitingOwner),
            task("q2", "g-root", TaskState::Queued),
            task("done", "g-root", TaskState::Done),
            task("q3", "g-root", TaskState::Queued),
            task("block", "g-root", TaskState::Blocked),
        ]);
        let (from, to, changed) = reorder_queued(&mut f, "q3", 0).unwrap();
        assert_eq!((from, to, changed), (3, 1, true));
        let ids: Vec<&str> = f.tasks.iter().map(|t| t.id.as_str()).collect();
        assert_eq!(ids, vec!["run", "q3", "wait", "q1", "done", "q2", "block"]);
        assert!(reorder_queued(&mut f, "run", 0).is_err());
        assert_eq!(reorder_queued(&mut f, "q3", 0).unwrap().2, false);
    }

    #[test]
    fn reorder_keeps_slot_worker_note_and_updated_at() {
        // Autopool/external writers bind worker=slot-N (and slot note /
        // updated_at) to the queued POSITION, not to the task id. Reorder
        // must permute task identity only — the slot fields survive.
        let mut f = file(vec![
            task("q1", "g-root", TaskState::Queued),
            task("q2", "g-root", TaskState::Queued),
            task("q3", "g-root", TaskState::Queued),
        ]);
        f.tasks[1].worker = Some("slot-1".to_string());
        f.tasks[1].note = "slot note".to_string();
        f.tasks[1].updated_at = "2026-12-20T01:02:03Z".to_string();
        f.tasks[2].worker = Some("slot-2".to_string());
        reorder_queued(&mut f, "q3", 0).unwrap();
        let ids: Vec<&str> = f.tasks.iter().map(|t| t.id.as_str()).collect();
        assert_eq!(ids, vec!["q3", "q1", "q2"]);
        // slot 0 now holds q3 with slot 0's original (empty) fields
        assert_eq!(f.tasks[0].id, "q3");
        assert_eq!(f.tasks[0].worker, None);
        // middle slot kept its worker/note/updated_at under the new id q1
        assert_eq!(f.tasks[1].id, "q1");
        assert_eq!(f.tasks[1].worker.as_deref(), Some("slot-1"));
        assert_eq!(f.tasks[1].note, "slot note");
        assert_eq!(f.tasks[1].updated_at, "2026-12-20T01:02:03Z");
        // last slot kept slot-2 worker under the new id q2
        assert_eq!(f.tasks[2].id, "q2");
        assert_eq!(f.tasks[2].worker.as_deref(), Some("slot-2"));
    }

    #[test]
    fn owner_reorder_is_atomic_revisioned_and_preserves_fields() {
        let dir = std::env::temp_dir().join(format!("herness-tq-test-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join(FILE_NAME);
        let f = file(vec![
            task("q1", "g-root", TaskState::Queued),
            task("q2", "g-root", TaskState::Queued),
            task("q3", "g-root", TaskState::Queued),
        ]);
        fs::write(&path, serde_json::to_string_pretty(&f).unwrap() + "\n").unwrap();
        let mut store = TaskQueueStore::load(&path);
        let done = store.move_queued("q3", 0).unwrap();
        assert_eq!((done.from, done.to, done.changed), (3, 1, true));
        assert_eq!(done.revision, 4);
        let raw = fs::read_to_string(&path).unwrap();
        let disk: TaskQueueFile = serde_json::from_str(&raw).unwrap();
        assert_eq!(disk.revision, 4);
        assert_eq!(disk.updated_by, Author::Owner);
        assert_eq!(disk.tasks.iter().map(|t| t.id.as_str()).collect::<Vec<_>>(), vec!["q3", "q1", "q2"]);
        assert!(!dir.join("taskqueue.json.tmp").exists());
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn external_change_during_drag_returns_file_changed_and_sync_reloads() {
        let dir = std::env::temp_dir().join(format!("herness-tq-test-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join(FILE_NAME);
        let mut f = file(vec![
            task("q1", "g-root", TaskState::Queued),
            task("q2", "g-root", TaskState::Queued),
        ]);
        fs::write(&path, serde_json::to_string_pretty(&f).unwrap() + "\n").unwrap();
        let mut store = TaskQueueStore::load(&path);
        // External agent rewrites the file while the owner drags.
        f.revision += 1;
        f.updated_by = Author::Agent;
        f.tasks.reverse();
        fs::write(&path, serde_json::to_string_pretty(&f).unwrap() + "\n").unwrap();
        std::thread::sleep(Duration::from_millis(15));
        assert_eq!(store.move_queued("q1", 0), Err(TaskQueueError::FileChanged));
        // conflict must not write; sync reloads the external state.
        match store.sync_from_disk() {
            TaskQueueSync::Reloaded { revision, updated_by, tasks } => {
                assert_eq!(revision, 4);
                assert_eq!(updated_by, Author::Agent);
                assert_eq!(tasks, 2);
            }
            other => panic!("expected reload, got {other:?}"),
        }
        assert_eq!(store.file.as_ref().unwrap().tasks[0].id, "q2");
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn missing_file_is_honest_empty_and_sync_tracks_creation() {
        let dir = std::env::temp_dir().join(format!("herness-tq-test-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join(FILE_NAME);
        let mut store = TaskQueueStore::load(&path);
        assert_eq!(store.file.as_ref().unwrap().tasks.len(), 0);
        assert!(store.warning.is_none());
        let f = file(vec![task("q1", "g-root", TaskState::Queued)]);
        fs::write(&path, serde_json::to_string_pretty(&f).unwrap() + "\n").unwrap();
        assert_eq!(
            store.sync_from_disk(),
            TaskQueueSync::Reloaded { revision: 3, updated_by: Author::Agent, tasks: 1 }
        );
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn owner_add_task_is_atomic_ids_unique_and_revisioned() {
        let dir = std::env::temp_dir().join(format!("herness-tq-test-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join(FILE_NAME);
        let mut store = TaskQueueStore::load(&path);
        assert!(store.file.as_ref().unwrap().tasks.is_empty());
        // Empty inputs are rejected before any write.
        assert!(store.add_task("", "x").is_err());
        assert!(store.add_task("g-root", "  ").is_err());
        assert!(!path.exists());
        let first = store.add_task("g-root", "  Первая задача  ").unwrap();
        let second = store.add_task("g-root", "Вторая").unwrap();
        assert_ne!(first, second);
        assert!(first.starts_with("tq-"));
        let file = store.file.as_ref().unwrap();
        assert_eq!(file.revision, 2);
        assert_eq!(file.updated_by, Author::Owner);
        assert_eq!(file.tasks.len(), 2);
        assert_eq!(file.tasks[0].state, TaskState::Queued);
        assert_eq!(file.tasks[0].goal_id, "g-root");
        assert_eq!(file.tasks[0].title, "Первая задача");
        assert_eq!(file.tasks[0].worker, None);
        assert!(validate_file(file).is_ok());
        // Disk matches memory; tmp file is gone.
        let disk: TaskQueueFile =
            serde_json::from_str(&fs::read_to_string(&path).unwrap()).unwrap();
        assert_eq!(disk.revision, 2);
        assert_eq!(disk.updated_by, Author::Owner);
        assert_eq!(disk.tasks.iter().map(|t| t.id.as_str()).collect::<Vec<_>>(), vec![first.as_str(), second.as_str()]);
        assert!(!dir.join("taskqueue.json.tmp").exists());
        let _ = fs::remove_dir_all(&dir);
    }
}
