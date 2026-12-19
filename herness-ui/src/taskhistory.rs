//! T-355 / D-142: unified append-only goal/task history (`data/taskhistory.json`,
//! `herness.history.r1`).  Entries: comment/action/revision/link/evidence;
//! receipts are append-only reader records.  Legacy T-350 taskcomments remain
//! readable separately; this store owns the new timeline and owner receipts.

use crate::goal_map::Author;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};
use std::fmt;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::SystemTime;

pub const SCHEMA: &str = "herness.history.r1";
pub const FILE_NAME: &str = "taskhistory.json";
pub const KINDS: &[&str] = &["comment", "action", "revision", "link", "evidence"];
pub const AUTHORS: &[&str] = &["owner", "agent", "worker", "lead"];

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct HistoryEntry {
    pub id: String,
    pub object_id: String,
    pub kind: String,
    pub author: String,
    pub at: String,
    pub text: String,
    #[serde(default)]
    pub r#ref: String,
    #[serde(default)]
    pub source: String,
    /// T-371: provenance refs for bridged Inbox triage (raw envelope + decision).
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub source_refs: Vec<String>,
}

impl HistoryEntry {
    pub fn author_label(&self) -> &str {
        match self.author.as_str() {
            "owner" => "владелец",
            "agent" => "агент",
            "worker" => "worker",
            "lead" => "lead",
            _ => self.author.as_str(),
        }
    }

    pub fn kind_label(&self) -> &'static str {
        match self.kind.as_str() {
            "comment" => "комментарий",
            "action" => "действие",
            "revision" => "ревизия",
            "link" => "ссылка",
            "evidence" => "доказательство",
            _ => "запись",
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct HistoryReceipt {
    pub id: String,
    pub entry_id: String,
    pub reader: String,
    pub at: String,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct TaskHistoryFile {
    pub schema: String,
    pub revision: u64,
    pub updated_at: String,
    pub updated_by: String,
    pub entries: Vec<HistoryEntry>,
    pub receipts: Vec<HistoryReceipt>,
}

impl TaskHistoryFile {
    pub fn empty() -> Self {
        Self {
            schema: SCHEMA.to_string(),
            revision: 0,
            updated_at: String::new(),
            updated_by: "owner".to_string(),
            entries: Vec::new(),
            receipts: Vec::new(),
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum TaskHistoryError {
    InvalidFile(String),
    Io(String),
    UnknownObject(String),
    UnknownEntry(String),
}

impl fmt::Display for TaskHistoryError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            TaskHistoryError::InvalidFile(msg) => write!(f, "taskhistory.json не прошёл проверку: {msg}"),
            TaskHistoryError::Io(msg) => write!(f, "{msg}"),
            TaskHistoryError::UnknownObject(id) => write!(f, "{id}: неизвестный объект истории"),
            TaskHistoryError::UnknownEntry(id) => write!(f, "{id}: запись истории не найдена"),
        }
    }
}

impl std::error::Error for TaskHistoryError {}

fn valid_at(at: &str) -> bool {
    at.len() == 20 && at.ends_with('Z')
        && at.as_bytes()[4] == b'-' && at.as_bytes()[7] == b'-'
        && at.as_bytes()[10] == b'T' && at.as_bytes()[13] == b':'
        && at.as_bytes()[16] == b':'
        && at.bytes().enumerate().all(|(i, b)| matches!(i, 4 | 7 | 10 | 13 | 16 | 19) || b.is_ascii_digit())
}

pub fn validate_file(file: &TaskHistoryFile) -> Result<(), String> {
    if file.schema != SCHEMA {
        return Err(format!("неверная schema: ожидается {SCHEMA}"));
    }
    if !file.updated_at.is_empty() && !valid_at(&file.updated_at) {
        return Err("updated_at: ожидалось UTC YYYY-MM-DDTHH:MM:SSZ".to_string());
    }
    if file.updated_by.trim().is_empty() {
        return Err("updated_by: требуется непустая строка".to_string());
    }
    let mut ids: BTreeSet<&str> = BTreeSet::new();
    for e in &file.entries {
        if e.id.trim().is_empty() || e.object_id.trim().is_empty() || e.text.trim().is_empty() {
            return Err(format!("запись {}: пустые id/object_id/text", e.id));
        }
        if !ids.insert(e.id.as_str()) {
            return Err(format!("повторяется id записи: {}", e.id));
        }
        if !KINDS.contains(&e.kind.as_str()) {
            return Err(format!("запись {}: неизвестный kind", e.id));
        }
        if !AUTHORS.contains(&e.author.as_str()) {
            return Err(format!("запись {}: неизвестный author", e.id));
        }
        if !valid_at(&e.at) {
            return Err(format!("запись {}: at ожидается UTC YYYY-MM-DDTHH:MM:SSZ", e.id));
        }
        if !e.r#ref.is_empty() && e.r#ref.trim().is_empty() {
            return Err(format!("запись {}: пустой ref", e.id));
        }
        if e.kind == "comment" {
            if e.source != "typed" && e.source != "voice" {
                return Err(format!("комментарий {}: source должен быть typed|voice", e.id));
            }
        } else if !e.source.is_empty() {
            return Err(format!("запись {}: source допустим только для comment", e.id));
        }
        if e.source_refs.iter().any(|r| r.trim().is_empty()) {
            return Err(format!("запись {}: пустой source_refs", e.id));
        }
        let mut seen_refs = BTreeSet::new();
        for source_ref in &e.source_refs {
            if !seen_refs.insert(source_ref.as_str()) {
                return Err(format!("запись {}: повторяется source_refs", e.id));
            }
        }
    }
    let mut rids: BTreeSet<&str> = BTreeSet::new();
    let mut seen: BTreeSet<(&str, &str)> = BTreeSet::new();
    for r in &file.receipts {
        if r.id.trim().is_empty() || r.entry_id.trim().is_empty() || r.reader.trim().is_empty() {
            return Err("receipt: пустые поля".to_string());
        }
        if !rids.insert(r.id.as_str()) {
            return Err(format!("повторяется id receipt: {}", r.id));
        }
        if !ids.contains(r.entry_id.as_str()) {
            return Err(format!("receipt {}: ссылается на неизвестную запись", r.id));
        }
        if !seen.insert((r.entry_id.as_str(), r.reader.as_str())) {
            return Err(format!("receipt {}: повторный receipt для читателя", r.id));
        }
        if !valid_at(&r.at) {
            return Err(format!("receipt {}: at ожидается UTC", r.id));
        }
    }
    Ok(())
}

pub fn author_from_str(author: &str) -> Author {
    match author {
        "owner" => Author::Owner,
        _ => Author::Agent,
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum TaskHistorySync {
    Unchanged,
    Reloaded { revision: u64, entries: usize, receipts: usize, added: usize },
    Error(String),
}

fn file_stamp(path: &Path) -> Option<FileStamp> {
    let meta = fs::metadata(path).ok()?;
    Some(FileStamp { modified: meta.modified().ok(), len: meta.len() })
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct FileStamp {
    modified: Option<SystemTime>,
    len: u64,
}

pub struct TaskHistoryStore {
    pub path: PathBuf,
    pub file: Option<TaskHistoryFile>,
    pub warning: Option<String>,
    stamp: Option<FileStamp>,
}

impl TaskHistoryStore {
    pub fn load(path: impl AsRef<Path>) -> Self {
        let mut store = Self {
            path: path.as_ref().to_path_buf(), file: None, warning: None, stamp: None,
        };
        let _ = store.reload_from_disk();
        store
    }

    fn reload_from_disk(&mut self) -> Result<(u64, usize, usize), String> {
        let stamp = file_stamp(&self.path);
        match fs::read_to_string(&self.path) {
            Ok(text) => {
                let parsed = match serde_json::from_str::<TaskHistoryFile>(&text) {
                    Ok(file) => file,
                    Err(err) => {
                        let message = format!("taskhistory.json не разобран: {err}");
                        self.file = None; self.warning = Some(message.clone()); self.stamp = stamp;
                        return Err(message);
                    }
                };
                if let Err(err) = validate_file(&parsed) {
                    let message = format!("taskhistory.json не прошёл проверку: {err}");
                    self.file = None; self.warning = Some(message.clone()); self.stamp = stamp;
                    return Err(message);
                }
                let rev = parsed.revision; let e = parsed.entries.len(); let r = parsed.receipts.len();
                self.file = Some(parsed); self.warning = None; self.stamp = stamp;
                Ok((rev, e, r))
            }
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
                self.file = Some(TaskHistoryFile::empty()); self.warning = None; self.stamp = None;
                Ok((0, 0, 0))
            }
            Err(err) => {
                let message = format!("не прочитать {}: {err}", self.path.display());
                self.file = None; self.warning = Some(message.clone()); self.stamp = stamp;
                Err(message)
            }
        }
    }

    pub fn sync_from_disk(&mut self) -> TaskHistorySync {
        if file_stamp(&self.path) == self.stamp {
            return TaskHistorySync::Unchanged;
        }
        let old = self.file.as_ref().map(|f| f.entries.len()).unwrap_or(0);
        match self.reload_from_disk() {
            Ok((revision, entries, receipts)) => TaskHistorySync::Reloaded {
                revision, entries, receipts, added: entries.saturating_sub(old),
            },
            Err(err) => TaskHistorySync::Error(err),
        }
    }

    pub fn entries_for(&self, object_id: &str) -> Vec<HistoryEntry> {
        let mut rows: Vec<HistoryEntry> = self.file.as_ref()
            .map(|f| f.entries.iter().filter(|e| e.object_id == object_id).cloned().collect())
            .unwrap_or_default();
        rows.sort_by(|a, b| a.at.cmp(&b.at).then(a.id.cmp(&b.id)));
        rows
    }

    pub fn comments_for(&self, object_id: &str) -> Vec<HistoryEntry> {
        self.entries_for(object_id).into_iter().filter(|e| e.kind == "comment").collect()
    }

    pub fn is_read(&self, entry_id: &str, reader: &str) -> bool {
        self.file.as_ref().map(|f| f.receipts.iter().any(|r| r.entry_id == entry_id && r.reader == reader))
            .unwrap_or(false)
    }

    pub fn unread_for_owner(&self, object_id: &str) -> Vec<HistoryEntry> {
        self.comments_for(object_id).into_iter()
            .filter(|e| e.author != "owner" && !self.is_read(&e.id, "owner"))
            .collect()
    }

    pub fn unread_counts(&self) -> BTreeMap<String, usize> {
        let mut out: BTreeMap<String, usize> = BTreeMap::new();
        if let Some(f) = &self.file {
            for e in &f.entries {
                if e.kind == "comment" && e.author != "owner" && !self.is_read(&e.id, "owner") {
                    *out.entry(e.object_id.clone()).or_default() += 1;
                }
            }
        }
        out
    }

    pub fn comment_counts(&self) -> BTreeMap<String, usize> {
        let mut out: BTreeMap<String, usize> = BTreeMap::new();
        if let Some(f) = &self.file {
            for e in &f.entries {
                if e.kind == "comment" {
                    *out.entry(e.object_id.clone()).or_default() += 1;
                }
            }
        }
        out
    }

    fn append_line(&self, mut file: TaskHistoryFile) -> Result<TaskHistoryFile, TaskHistoryError> {
        validate_file(&file).map_err(TaskHistoryError::InvalidFile)?;
        let serialized = serde_json::to_string_pretty(&file).map_err(|e| TaskHistoryError::Io(e.to_string()))? + "\n";
        if let Some(parent) = self.path.parent() {
            fs::create_dir_all(parent).map_err(|e| TaskHistoryError::Io(format!("не создать {}: {e}", parent.display())))?;
        }
        let tmp = self.path.with_extension("json.tmp");
        fs::write(&tmp, serialized).map_err(|e| TaskHistoryError::Io(format!("не записать {}: {e}", tmp.display())))?;
        fs::rename(&tmp, &self.path).map_err(|e| {
            let _ = fs::remove_file(&tmp);
            TaskHistoryError::Io(format!("не заменить {}: {e}", self.path.display()))
        })?;
        file.revision = file.revision.saturating_add(1);
        Ok(file)
    }

    pub fn append_owner_comment(&mut self, object_id: &str, text: &str) -> Result<HistoryEntry, TaskHistoryError> {
        if object_id.trim().is_empty() || text.trim().is_empty() {
            return Err(TaskHistoryError::InvalidFile("object_id/text непустые".into()));
        }
        for _ in 0..4 {
            let stamp_before = file_stamp(&self.path);
            let mut file = match fs::read_to_string(&self.path) {
                Ok(raw) => {
                    let parsed = serde_json::from_str::<TaskHistoryFile>(&raw)
                        .map_err(|e| TaskHistoryError::InvalidFile(format!("не разобран: {e}")))?;
                    validate_file(&parsed).map_err(TaskHistoryError::InvalidFile)?;
                    parsed
                }
                Err(e) if e.kind() == std::io::ErrorKind::NotFound => TaskHistoryFile::empty(),
                Err(e) => return Err(TaskHistoryError::Io(format!("не прочитать {}: {e}", self.path.display()))),
            };
            let existing: BTreeSet<String> = file.entries.iter().map(|e| e.id.clone()).collect();
            let mut id = format!("he-ui-{}", crate::room::rand_hex(8));
            while existing.contains(&id) { id = format!("he-ui-{}", crate::room::rand_hex(8)); }
            let at = crate::goal_map::now_utc();
        let entry = HistoryEntry {
            id, object_id: object_id.to_string(), kind: "comment".into(),
            author: "owner".into(), at: at.clone(), text: text.to_string(),
            r#ref: String::new(), source: "typed".into(), source_refs: Vec::new(),
            };
            file.entries.push(entry.clone());
            file.updated_at = at; file.updated_by = "owner".into();
            file.revision = file.revision.saturating_add(1);
            validate_file(&file).map_err(TaskHistoryError::InvalidFile)?;
            let serialized = serde_json::to_string_pretty(&file)
                .map_err(|e| TaskHistoryError::Io(e.to_string()))? + "\n";
            if let Some(parent) = self.path.parent() { fs::create_dir_all(parent).ok(); }
            let tmp = self.path.with_extension("json.tmp");
            fs::write(&tmp, serialized).map_err(|e| TaskHistoryError::Io(format!("не записать: {e}")))?;
            if file_stamp(&self.path) != stamp_before {
                let _ = fs::remove_file(&tmp);
                continue;
            }
            fs::rename(&tmp, &self.path).map_err(|e| {
                let _ = fs::remove_file(&tmp); TaskHistoryError::Io(format!("не заменить: {e}"))
            })?;
            self.stamp = file_stamp(&self.path); self.file = Some(file); self.warning = None;
            return Ok(entry);
        }
        Err(TaskHistoryError::Io("taskhistory.json изменён извне; повторите".into()))
    }

    pub fn mark_owner_read(&mut self, entry_ids: &[String]) -> Result<usize, TaskHistoryError> {
        for _ in 0..4 {
            let stamp_before = file_stamp(&self.path);
            let mut file = match fs::read_to_string(&self.path) {
                Ok(raw) => {
                    let parsed = serde_json::from_str::<TaskHistoryFile>(&raw)
                        .map_err(|e| TaskHistoryError::InvalidFile(format!("не разобран: {e}")))?;
                    validate_file(&parsed).map_err(TaskHistoryError::InvalidFile)?;
                    parsed
                }
                Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(0),
                Err(e) => return Err(TaskHistoryError::Io(format!("не прочитать: {e}"))),
            };
            let existing: BTreeSet<String> = file.receipts.iter().map(|r| r.id.clone()).collect();
            let mut added = 0usize;
            for eid in entry_ids {
                if !file.entries.iter().any(|e| &e.id == eid) {
                    return Err(TaskHistoryError::UnknownEntry(eid.clone()));
                }
                if file.receipts.iter().any(|r| &r.entry_id == eid && r.reader == "owner") {
                    continue;
                }
                let mut rid = format!("hr-ui-{}", crate::room::rand_hex(8));
                while existing.contains(&rid) { rid = format!("hr-ui-{}", crate::room::rand_hex(8)); }
                file.receipts.push(HistoryReceipt {
                    id: rid, entry_id: eid.clone(), reader: "owner".into(),
                    at: crate::goal_map::now_utc(),
                });
                added += 1;
            }
            if added == 0 { self.file = Some(file); return Ok(0); }
            file.updated_at = crate::goal_map::now_utc(); file.updated_by = "owner".into();
            file.revision = file.revision.saturating_add(1);
            validate_file(&file).map_err(TaskHistoryError::InvalidFile)?;
            let serialized = serde_json::to_string_pretty(&file).map_err(|e| TaskHistoryError::Io(e.to_string()))? + "\n";
            let tmp = self.path.with_extension("json.tmp");
            fs::write(&tmp, serialized).map_err(|e| TaskHistoryError::Io(format!("не записать: {e}")))?;
            if file_stamp(&self.path) != stamp_before {
                let _ = fs::remove_file(&tmp); continue;
            }
            fs::rename(&tmp, &self.path).map_err(|e| {
                let _ = fs::remove_file(&tmp); TaskHistoryError::Io(format!("не заменить: {e}"))
            })?;
            self.stamp = file_stamp(&self.path); self.file = Some(file); self.warning = None;
            return Ok(added);
        }
        Err(TaskHistoryError::Io("taskhistory.json изменён извне; повторите".into()))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample() -> TaskHistoryFile {
        TaskHistoryFile {
            schema: SCHEMA.into(), revision: 1, updated_at: "2026-12-19T03:20:00Z".into(),
            updated_by: "owner".into(),
    entries: vec![HistoryEntry {
        id: "he-1".into(), object_id: "g-1".into(), kind: "comment".into(),
        author: "agent".into(), at: "2026-12-19T03:20:00Z".into(),
        text: "Комментарий".into(), r#ref: String::new(), source: "typed".into(),
        source_refs: vec![],
            }],
            receipts: vec![],
        }
    }

    #[test]
    fn strict_validation_and_unread() {
        let f = sample();
        assert!(validate_file(&f).is_ok());
        let store = TaskHistoryStore {
            path: PathBuf::from("x"), file: Some(f), warning: None, stamp: None,
        };
        assert_eq!(store.unread_for_owner("g-1").len(), 1);
        let mut bad = sample(); bad.entries[0].source = "voice".into(); bad.entries[0].kind = "action".into();
        assert!(validate_file(&bad).is_err());
        let unknown = r#"{"schema":"herness.history.r1","revision":0,"updated_at":"","updated_by":"owner","entries":[],"receipts":[],"extra":1}"#;
        assert!(serde_json::from_str::<TaskHistoryFile>(unknown).is_err());
    }

    #[test]
    fn owner_comment_and_receipt_round_trip() {
        let dir = std::env::temp_dir().join(format!("herness-th-test-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join(FILE_NAME);
        let mut store = TaskHistoryStore::load(&path);
        let e = store.append_owner_comment("g-1", "Комментарий к цели").unwrap();
        let mut store2 = TaskHistoryStore::load(&path);
        assert_eq!(store2.entries_for("g-1").len(), 1);
        assert_eq!(store2.unread_for_owner("g-1").len(), 0);
        let agent_comment = store2.append_owner_comment("g-2", "x").unwrap();
        assert_eq!(store2.unread_for_owner("g-2").len(), 0);
        let mut s3 = TaskHistoryStore::load(&path);
    s3.file.as_mut().unwrap().entries.push(HistoryEntry {
        id: "he-agent".into(), object_id: "g-1".into(), kind: "comment".into(),
        author: "agent".into(), at: "2026-12-19T03:21:00Z".into(), text: "agg".into(),
        r#ref: String::new(), source: "typed".into(), source_refs: vec![],
        });
        s3.file.as_mut().unwrap().revision += 1;
        validate_file(s3.file.as_ref().unwrap()).unwrap();
        fs::write(&path, serde_json::to_string_pretty(s3.file.as_ref().unwrap()).unwrap() + "\n").unwrap();
        let mut s4 = TaskHistoryStore::load(&path);
        assert_eq!(s4.unread_for_owner("g-1").len(), 1);
        assert_eq!(s4.mark_owner_read(&["he-agent".to_string()]).unwrap(), 1);
        assert_eq!(s4.unread_for_owner("g-1").len(), 0);
        let _ = (e, agent_comment);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn t371_source_refs_are_optional_validated_and_preserved() {
        let mut f = sample();
        f.entries[0].source_refs = vec![
            "gtd:raw:raw-1".into(),
            "gtd:decision:0123456789abcdef".into(),
        ];
        assert!(validate_file(&f).is_ok());
        let json = serde_json::to_string(&f).unwrap();
        let back: TaskHistoryFile = serde_json::from_str(&json).unwrap();
        assert_eq!(back.entries[0].source_refs, f.entries[0].source_refs);
        let mut empty = f.clone();
        empty.entries[0].source_refs = vec!["".into()];
        assert!(validate_file(&empty).is_err());
        let mut dup = f.clone();
        dup.entries[0].source_refs.push("gtd:raw:raw-1".into());
        assert!(validate_file(&dup).is_err());
        // Old history files without source_refs remain valid and read as empty.
        let old = r#"{"schema":"herness.history.r1","revision":1,"updated_at":"2026-12-19T03:20:00Z","updated_by":"agent","entries":[{"id":"he-old","object_id":"g-1","kind":"comment","author":"agent","at":"2026-12-19T03:20:00Z","text":"old","source":"typed"}],"receipts":[]}"#;
        let parsed: TaskHistoryFile = serde_json::from_str(old).unwrap();
        assert!(validate_file(&parsed).is_ok());
        assert!(parsed.entries[0].source_refs.is_empty());
    }
}
