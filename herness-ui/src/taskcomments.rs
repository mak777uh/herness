//! D-139 / T-350: append-only per-task comments (`data/taskcomments.json`,
//! `herness.taskcomments.r1`). Comments are chat-like, chronological and never
//! rewritten in place. The UI has one ordinary text field; external dictation
//! (e.g. Hex) simply types into it. Legacy `source="voice"` records remain
//! readable for backend/schema compatibility; no STT/audio storage is added.

use crate::goal_map::{self, Author};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};
use std::fmt;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::SystemTime;

pub const SCHEMA: &str = "herness.taskcomments.r1";
pub const FILE_NAME: &str = "taskcomments.json";

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
#[serde(rename_all = "lowercase")]
pub enum CommentSource {
    Typed,
    Voice,
}

impl CommentSource {
    pub fn key(self) -> &'static str {
        match self {
            CommentSource::Typed => "typed",
            CommentSource::Voice => "voice",
        }
    }

    pub fn label(self) -> &'static str {
        match self {
            CommentSource::Typed => "текст",
            CommentSource::Voice => "голос",
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct TaskComment {
    pub id: String,
    pub author: Author,
    pub at: String,
    pub text: String,
    pub source: CommentSource,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct TaskThread {
    pub task_id: String,
    pub comments: Vec<TaskComment>,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct TaskCommentsFile {
    pub schema: String,
    pub revision: u64,
    pub updated_at: String,
    pub updated_by: Author,
    pub tasks: Vec<TaskThread>,
}

impl TaskCommentsFile {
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

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum TaskCommentsError {
    InvalidFile(String),
    Io(String),
    UnknownTask(String),
    FileChanged,
    InvalidAt(String),
}

impl fmt::Display for TaskCommentsError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            TaskCommentsError::InvalidFile(msg) => {
                write!(f, "taskcomments.json не прошёл проверку: {msg}")
            }
            TaskCommentsError::Io(msg) => write!(f, "{msg}"),
            TaskCommentsError::UnknownTask(id) => {
                write!(f, "{id}: неизвестный task_id (нет в taskqueue/board)")
            }
            TaskCommentsError::FileChanged => {
                write!(f, "taskcomments.json изменён извне во время записи; повторите")
            }
            TaskCommentsError::InvalidAt(msg) => write!(f, "at: {msg}"),
        }
    }
}

impl std::error::Error for TaskCommentsError {}

fn valid_at(at: &str) -> bool {
    // Canonical UTC seconds: YYYY-MM-DDTHH:MM:SSZ.
    at.len() == 20
        && at.ends_with('Z')
        && at.as_bytes()[4] == b'-'
        && at.as_bytes()[7] == b'-'
        && at.as_bytes()[10] == b'T'
        && at.as_bytes()[13] == b':'
        && at.as_bytes()[16] == b':'
        && at.bytes().enumerate().all(|(i, b)| {
            matches!(i, 4 | 7 | 10 | 13 | 16 | 19) || b.is_ascii_digit()
        })
}

fn validate_nonempty(value: &str, where_: &str) -> Result<(), String> {
    if value.trim().is_empty() {
        return Err(format!("{where_}: требуется непустая строка"));
    }
    Ok(())
}

/// Strict structural validation (schema, unknown fields are rejected by serde,
/// ids, author/source, chronological order, nonempty text, UTC timestamps).
pub fn validate_file(file: &TaskCommentsFile) -> Result<(), String> {
    if file.schema != SCHEMA {
        return Err(format!(
            "неверная schema: ожидается {SCHEMA}, получено {}",
            file.schema
        ));
    }
    if !file.updated_at.is_empty() && !valid_at(&file.updated_at) {
        return Err("updated_at: ожидалось UTC YYYY-MM-DDTHH:MM:SSZ".to_string());
    }
    let mut task_ids: BTreeSet<&str> = BTreeSet::new();
    let mut comment_ids: BTreeSet<&str> = BTreeSet::new();
    for thread in &file.tasks {
        validate_nonempty(&thread.task_id, "task_id")?;
        if !task_ids.insert(thread.task_id.as_str()) {
            return Err(format!("повторяется task_id: {}", thread.task_id));
        }
        let mut previous_at: Option<&str> = None;
        for comment in &thread.comments {
            validate_nonempty(&comment.id, "comment.id")?;
            if !comment_ids.insert(comment.id.as_str()) {
                return Err(format!("повторяется id комментария: {}", comment.id));
            }
            if comment.text.trim().is_empty() {
                return Err(format!("комментарий {}: пустой text", comment.id));
            }
            if !valid_at(&comment.at) {
                return Err(format!(
                    "комментарий {}: at ожидается UTC YYYY-MM-DDTHH:MM:SSZ",
                    comment.id
                ));
            }
            if let Some(prev) = previous_at {
                if comment.at.as_str() < prev {
                    return Err(format!(
                        "комментарий {}: нарушен порядок времени ({} < {prev})",
                        comment.id, comment.at
                    ));
                }
            }
            previous_at = Some(comment.at.as_str());
        }
    }
    Ok(())
}

pub fn comment_counts(file: &TaskCommentsFile) -> BTreeMap<String, usize> {
    file.tasks
        .iter()
        .map(|thread| (thread.task_id.clone(), thread.comments.len()))
        .collect()
}

pub fn unknown_task_ids(file: &TaskCommentsFile, known: &BTreeSet<String>) -> Vec<String> {
    let mut ids: Vec<String> = file
        .tasks
        .iter()
        .filter(|thread| !known.contains(&thread.task_id))
        .map(|thread| thread.task_id.clone())
        .collect();
    ids.sort();
    ids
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
pub enum TaskCommentsSync {
    Unchanged,
    Reloaded {
        revision: u64,
        last_author: Author,
        comments: usize,
        added: usize,
    },
    Error(String),
}

/// File-backed append-only comments with mtime+len reload. Missing file is an
/// honest empty store; malformed/unknown-field files fail closed and are not
/// overwritten.
pub struct TaskCommentsStore {
    pub path: PathBuf,
    pub file: Option<TaskCommentsFile>,
    pub warning: Option<String>,
    stamp: Option<FileStamp>,
}

impl TaskCommentsStore {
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
                let parsed = match serde_json::from_str::<TaskCommentsFile>(&text) {
                    Ok(file) => file,
                    Err(err) => {
                        let message = format!("taskcomments.json не разобран: {err}");
                        self.file = None;
                        self.warning = Some(message.clone());
                        self.stamp = stamp;
                        return Err(message);
                    }
                };
                if let Err(err) = validate_file(&parsed) {
                    let message = format!("taskcomments.json не прошёл проверку: {err}");
                    self.file = None;
                    self.warning = Some(message.clone());
                    self.stamp = stamp;
                    return Err(message);
                }
                let revision = parsed.revision;
                let author = parsed.updated_by;
                let count = parsed.tasks.iter().map(|t| t.comments.len()).sum();
                self.file = Some(parsed);
                self.warning = None;
                self.stamp = stamp;
                Ok((revision, author, count))
            }
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
                self.file = Some(TaskCommentsFile::empty());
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

    pub fn sync_from_disk(&mut self) -> TaskCommentsSync {
        if file_stamp(&self.path) == self.stamp {
            return TaskCommentsSync::Unchanged;
        }
        let old = self
            .file
            .as_ref()
            .map(|f| f.tasks.iter().map(|t| t.comments.len()).sum::<usize>())
            .unwrap_or(0);
        match self.reload_from_disk() {
            Ok((revision, last_author, comments)) => TaskCommentsSync::Reloaded {
                revision,
                last_author,
                comments,
                added: comments.saturating_sub(old),
            },
            Err(err) => TaskCommentsSync::Error(err),
        }
    }

    pub fn comments_for(&self, task_id: &str) -> &[TaskComment] {
        self.file
            .as_ref()
            .and_then(|f| f.tasks.iter().find(|t| t.task_id == task_id))
            .map(|t| t.comments.as_slice())
            .unwrap_or(&[])
    }

    /// Append an owner comment using a fresh read so an external agent append
    /// is preserved. If the file changes while writing, retry instead of
    /// overwriting (append-only; no existing comment is edited).
    pub fn append_owner(
        &mut self,
        task_id: &str,
        text: &str,
        source: CommentSource,
        known: &BTreeSet<String>,
    ) -> Result<TaskComment, TaskCommentsError> {
        validate_nonempty(task_id, "task_id").map_err(TaskCommentsError::InvalidFile)?;
        if !text.trim().is_empty() {
            // keep going; checked below for consistency with the Python contract
        } else {
            return Err(TaskCommentsError::InvalidFile("text: требуется непустой текст".into()));
        }
        if !known.contains(task_id) {
            return Err(TaskCommentsError::UnknownTask(task_id.to_string()));
        }
        for _ in 0..4 {
            let stamp_before = file_stamp(&self.path);
            let mut file = match fs::read_to_string(&self.path) {
                Ok(raw) => {
                    let parsed = serde_json::from_str::<TaskCommentsFile>(&raw)
                        .map_err(|err| TaskCommentsError::InvalidFile(format!("не разобран: {err}")))?;
                    validate_file(&parsed).map_err(TaskCommentsError::InvalidFile)?;
                    parsed
                }
                Err(err) if err.kind() == std::io::ErrorKind::NotFound => TaskCommentsFile::empty(),
                Err(err) => {
                    return Err(TaskCommentsError::Io(format!(
                        "не прочитать {}: {err}",
                        self.path.display()
                    )))
                }
            };
            let at = goal_map::now_utc();
            let existing: BTreeSet<String> = file
                .tasks
                .iter()
                .flat_map(|t| t.comments.iter().map(|c| c.id.clone()))
                .collect();
            let thread = if let Some(pos) = file.tasks.iter().position(|t| t.task_id == task_id) {
                &mut file.tasks[pos]
            } else {
                file.tasks.push(TaskThread {
                    task_id: task_id.to_string(),
                    comments: Vec::new(),
                });
                file.tasks.last_mut().unwrap()
            };
            if let Some(last) = thread.comments.last() {
                if at.as_str() < last.at.as_str() {
                    return Err(TaskCommentsError::InvalidAt(format!(
                        "новый комментарий раньше последнего ({} < {})",
                        at, last.at
                    )));
                }
            }
            let mut id = format!("tc-ui-{}", crate::room::rand_hex(8));
            while existing.contains(&id) {
                id = format!("tc-ui-{}", crate::room::rand_hex(8));
            }
            let comment = TaskComment {
                id,
                author: Author::Owner,
                at: at.clone(),
                text: text.to_string(),
                source,
            };
            thread.comments.push(comment.clone());
            file.revision = file.revision.saturating_add(1);
            file.updated_at = at;
            file.updated_by = Author::Owner;
            validate_file(&file).map_err(TaskCommentsError::InvalidFile)?;
            let serialized = serde_json::to_string_pretty(&file)
                .map_err(|err| TaskCommentsError::Io(err.to_string()))?
                + "\n";
            if let Some(parent) = self.path.parent() {
                fs::create_dir_all(parent).map_err(|err| {
                    TaskCommentsError::Io(format!("не создать {}: {err}", parent.display()))
                })?;
            }
            let tmp = self.path.with_extension("json.tmp");
            fs::write(&tmp, serialized).map_err(|err| {
                TaskCommentsError::Io(format!("не записать {}: {err}", tmp.display()))
            })?;
            if file_stamp(&self.path) != stamp_before {
                let _ = fs::remove_file(&tmp);
                continue;
            }
            fs::rename(&tmp, &self.path).map_err(|err| {
                let _ = fs::remove_file(&tmp);
                TaskCommentsError::Io(format!("не заменить {}: {err}", self.path.display()))
            })?;
            self.stamp = file_stamp(&self.path);
            self.warning = None;
            self.file = Some(file);
            return Ok(comment);
        }
        Err(TaskCommentsError::FileChanged)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample() -> TaskCommentsFile {
        TaskCommentsFile {
            schema: SCHEMA.to_string(),
            revision: 1,
            updated_at: "2026-12-19T01:00:00Z".to_string(),
            updated_by: Author::Owner,
            tasks: vec![TaskThread {
                task_id: "T-350".to_string(),
                comments: vec![TaskComment {
                    id: "tc-1".to_string(),
                    author: Author::Owner,
                    at: "2026-12-19T01:00:00Z".to_string(),
                    text: "Сделай голосовой ввод".to_string(),
                    source: CommentSource::Voice,
                }],
            }],
        }
    }

    #[test]
    fn strict_schema_unknown_fields_and_order() {
        assert!(validate_file(&sample()).is_ok());
        let mut bad = sample();
        bad.schema = "other".to_string();
        assert!(validate_file(&bad).unwrap_err().contains("schema"));
        let mut dup = sample();
        dup.tasks.push(dup.tasks[0].clone());
        assert!(validate_file(&dup).unwrap_err().contains("task_id"));
        let mut order = sample();
        order.tasks[0].comments.push(TaskComment {
            id: "tc-2".to_string(),
            author: Author::Agent,
            at: "2026-12-19T00:59:00Z".to_string(),
            text: "old".to_string(),
            source: CommentSource::Typed,
        });
        assert!(validate_file(&order).unwrap_err().contains("порядок"));
        let unknown = r#"{"schema":"herness.taskcomments.r1","revision":0,"updated_at":"","updated_by":"owner","tasks":[],"surprise":1}"#;
        assert!(serde_json::from_str::<TaskCommentsFile>(unknown).is_err());
        let unknown_comment = r#"{"schema":"herness.taskcomments.r1","revision":0,"updated_at":"","updated_by":"owner","tasks":[{"task_id":"T-1","comments":[{"id":"c","author":"owner","at":"2026-12-19T01:00:00Z","text":"x","source":"typed","extra":1}]}]}"#;
        assert!(serde_json::from_str::<TaskCommentsFile>(unknown_comment).is_err());
    }

    #[test]
    fn legacy_voice_comments_remain_readable_after_ui_cleanup() {
        let legacy = r#"{"schema":"herness.taskcomments.r1","revision":1,"updated_at":"2026-12-19T01:00:00Z","updated_by":"owner","tasks":[{"task_id":"T-350","comments":[{"id":"tc-1","author":"owner","at":"2026-12-19T01:00:00Z","text":"Старый голосовой комментарий","source":"voice"}]}]}"#;
        let file: TaskCommentsFile = serde_json::from_str(legacy).unwrap();
        assert!(validate_file(&file).is_ok());
        assert_eq!(file.tasks[0].comments[0].source, CommentSource::Voice);
        assert_eq!(file.tasks[0].comments[0].text, "Старый голосовой комментарий");
        let typed = serde_json::to_string(&file).unwrap();
        assert!(typed.contains("\"source\":\"voice\""));
    }

    #[test]
    fn append_owner_preserves_old_and_unknown_task_fails() {
        let dir = std::env::temp_dir().join(format!("herness-tc-test-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join(FILE_NAME);
        let mut store = TaskCommentsStore::load(&path);
        assert_eq!(store.comments_for("T-1").len(), 0);
        let known: BTreeSet<String> = ["T-1".to_string()].into_iter().collect();
        let first = store
            .append_owner("T-1", "Привет", CommentSource::Typed, &known)
            .unwrap();
        assert_eq!(first.author, Author::Owner);
        let second = store
            .append_owner("T-1", "Голосом", CommentSource::Voice, &known)
            .unwrap();
        assert_eq!(second.source, CommentSource::Voice);
        let disk = TaskCommentsStore::load(&path);
        assert_eq!(disk.comments_for("T-1").len(), 2);
        assert_eq!(disk.comments_for("T-1")[0].text, "Привет");
        assert!(store
            .append_owner("T-unknown", "x", CommentSource::Typed, &known)
            .unwrap_err()
            .to_string()
            .contains("неизвестный task_id"));
        assert_eq!(store.sync_from_disk(), TaskCommentsSync::Unchanged);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn sync_reloads_external_append_and_missing_is_empty() {
        let dir = std::env::temp_dir().join(format!("herness-tc-test-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join(FILE_NAME);
        let mut store = TaskCommentsStore::load(&path);
        assert!(store.file.as_ref().unwrap().tasks.is_empty());
        let file = sample();
        fs::write(&path, serde_json::to_string_pretty(&file).unwrap() + "\n").unwrap();
        match store.sync_from_disk() {
            TaskCommentsSync::Reloaded { revision, last_author, comments, added } => {
                assert_eq!((revision, last_author, comments, added), (1, Author::Owner, 1, 1));
            }
            other => panic!("expected reload, got {other:?}"),
        }
        assert_eq!(store.comments_for("T-350")[0].source, CommentSource::Voice);
        let _ = fs::remove_dir_all(&dir);
    }
}
