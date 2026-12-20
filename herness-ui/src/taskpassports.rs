//! D-140 / T-351 S2: per-task passports (`data/taskpassports.json`,
//! `herness.taskpassport.r1`). A passport is the full brief an autopool slot
//! needs before it may claim a task. Revisions are append-only: old versions
//! are never rewritten. Fail-closed: any missing/stale field means the task
//! is NOT autopool-eligible. Design-only groundwork — no execution here.
//! See docs/AUTO-POOL-R1.md §5.

use crate::goal_map::{Author, GoalView};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};
use std::fmt;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::SystemTime;

pub const SCHEMA: &str = "herness.taskpassport.r1";
pub const FILE_NAME: &str = "taskpassports.json";

/// One passport revision. `revision` grows per task; the highest revision is
/// current. All fields are kept so history stays auditable.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct PassportRecord {
    pub revision: u64,
    pub task_id: String,
    pub goal_id: String,
    pub goal_revision: u32,
    #[serde(default)]
    pub board_task_id: String,
    #[serde(default)]
    pub role: String,
    #[serde(default)]
    pub title: String,
    #[serde(default)]
    pub summary: String,
    #[serde(default)]
    pub why: String,
    #[serde(default)]
    pub context: Vec<String>,
    #[serde(default)]
    pub deliverable: String,
    #[serde(default)]
    pub done_when: Vec<String>,
    #[serde(default)]
    pub constraints: Vec<String>,
    #[serde(default)]
    pub evidence_required: Vec<String>,
    #[serde(default)]
    pub inputs: Vec<String>,
    #[serde(default)]
    pub out_of_scope: Vec<String>,
    #[serde(default)]
    pub open_questions: Vec<String>,
    #[serde(default)]
    pub decision_scope: String,
    #[serde(default)]
    pub links: Vec<String>,
    pub updated_by: Author,
    pub updated_at: String,
    #[serde(default)]
    pub why_changed: String,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct PassportThread {
    pub task_id: String,
    pub revisions: Vec<PassportRecord>,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct TaskPassportsFile {
    pub schema: String,
    #[serde(default)]
    pub revision: u64,
    #[serde(default)]
    pub updated_at: String,
    pub updated_by: Author,
    #[serde(default)]
    pub tasks: Vec<PassportThread>,
}

impl TaskPassportsFile {
    pub fn empty() -> Self {
        Self {
            schema: SCHEMA.to_string(),
            revision: 0,
            updated_at: String::new(),
            updated_by: Author::Owner,
            tasks: Vec::new(),
        }
    }

    /// Current (highest-revision) passport per task.
    pub fn current(&self, task_id: &str) -> Option<&PassportRecord> {
        self.tasks
            .iter()
            .find(|t| t.task_id == task_id)
            .and_then(|t| t.revisions.iter().max_by_key(|r| r.revision))
    }
}

fn valid_at(at: &str) -> bool {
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

fn nonempty(value: &str, where_: &str) -> Result<(), String> {
    if value.trim().is_empty() {
        return Err(format!("{where_}: требуется непустая строка"));
    }
    Ok(())
}

/// Strict structural validation: schema, unique task ids, per-task revision
/// numbers strictly increasing and consistent, UTC timestamps, nonempty
/// required identity fields. Content completeness is checked separately by
/// `passport_readiness` (a structurally valid passport may still be partial).
pub fn validate_file(file: &TaskPassportsFile) -> Result<(), String> {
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
    for thread in &file.tasks {
        nonempty(&thread.task_id, "task_id")?;
        if !task_ids.insert(thread.task_id.as_str()) {
            return Err(format!("повторяется task_id: {}", thread.task_id));
        }
        if thread.revisions.is_empty() {
            return Err(format!("задача {}: пустая история ревизий", thread.task_id));
        }
        let mut prev_rev: Option<u64> = None;
        for rec in &thread.revisions {
            if rec.task_id != thread.task_id {
                return Err(format!(
                    "ревизия {} ссылается на чужую задачу {}",
                    rec.revision, rec.task_id
                ));
            }
            nonempty(&rec.goal_id, "passport.goal_id")?;
            if let Some(prev) = prev_rev {
                if rec.revision <= prev {
                    return Err(format!(
                        "задача {}: ревизии паспорта должны расти ({} после {})",
                        thread.task_id, rec.revision, prev
                    ));
                }
            }
            prev_rev = Some(rec.revision);
            if !valid_at(&rec.updated_at) {
                return Err(format!(
                    "задача {} рев. {}: updated_at ожидается UTC YYYY-MM-DDTHH:MM:SSZ",
                    thread.task_id, rec.revision
                ));
            }
        }
    }
    Ok(())
}

/// Why a passport is not autopool-ready. Surfaced to the owner verbatim.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum PassportGap {
    /// No passport record exists for the task at all.
    Missing,
    /// Passport exists but required ● fields are empty/missing.
    Incomplete(&'static str),
    /// Passport.goal_id does not match the queue task's goal.
    GoalMismatch,
    /// Passport.goal_revision is behind the goal's current revision.
    StaleGoalRevision { passport: u32, current: u32 },
    /// board_task_id empty → no T-347 bridge (spec §10.3 requires the link).
    NoBoardLink,
}

impl fmt::Display for PassportGap {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            PassportGap::Missing => write!(f, "нет паспорта"),
            PassportGap::Incomplete(field) => write!(f, "неполный паспорт: {field}"),
            PassportGap::GoalMismatch => write!(f, "паспорт: goal_id не совпадает с задачей"),
            PassportGap::StaleGoalRevision { passport, current } => write!(
                f,
                "устаревший паспорт: ревизия цели {passport} < текущей {current}"
            ),
            PassportGap::NoBoardLink => write!(f, "нет board_task_id (связь с T-347)"),
        }
    }
}

/// Required ● fields per spec §5. Returns the first gap found (fail-closed,
/// one honest reason at a time).
pub fn passport_readiness<'a>(
    rec: Option<&'a PassportRecord>,
    task_goal_id: &str,
    view: &GoalView,
) -> Result<&'a PassportRecord, PassportGap> {
    let Some(rec) = rec else {
        return Err(PassportGap::Missing);
    };
    if rec.goal_id != task_goal_id {
        return Err(PassportGap::GoalMismatch);
    }
    let current_rev = view
        .nodes
        .get(&rec.goal_id)
        .map(|n| n.current.revision)
        .ok_or(PassportGap::GoalMismatch)?;
    if rec.goal_revision != current_rev {
        return Err(PassportGap::StaleGoalRevision {
            passport: rec.goal_revision,
            current: current_rev,
        });
    }
    macro_rules! req_str {
        ($field:literal, $value:expr) => {
            if $value.trim().is_empty() {
                return Err(PassportGap::Incomplete($field));
            }
        };
    }
    req_str!("title", rec.title);
    req_str!("summary", rec.summary);
    req_str!("why", rec.why);
    req_str!("role", rec.role);
    req_str!("deliverable", rec.deliverable);
    if rec.context.is_empty() || rec.context.iter().all(|c| c.trim().is_empty()) {
        return Err(PassportGap::Incomplete("context"));
    }
    if rec.done_when.is_empty() || rec.done_when.iter().all(|c| c.trim().is_empty()) {
        return Err(PassportGap::Incomplete("done_when"));
    }
    if rec.constraints.is_empty() || rec.constraints.iter().all(|c| c.trim().is_empty()) {
        return Err(PassportGap::Incomplete("constraints"));
    }
    if rec.evidence_required.is_empty()
        || rec.evidence_required.iter().all(|c| c.trim().is_empty())
    {
        return Err(PassportGap::Incomplete("evidence_required"));
    }
    if rec.board_task_id.trim().is_empty() {
        return Err(PassportGap::NoBoardLink);
    }
    Ok(rec)
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum PassportSync {
    Unchanged,
    Reloaded {
        revision: u64,
        passports: usize,
        last_author: Author,
    },
    Error(String),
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

/// File-backed passport store: append-only revisions, atomic writes, mtime
/// reload. Missing file = honest empty store.
pub struct TaskPassportsStore {
    pub path: PathBuf,
    pub file: Option<TaskPassportsFile>,
    pub warning: Option<String>,
    stamp: Option<FileStamp>,
}

impl TaskPassportsStore {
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

    fn reload_from_disk(&mut self) -> Result<(u64, usize, Author), String> {
        let stamp = file_stamp(&self.path);
        match fs::read_to_string(&self.path) {
            Ok(text) => {
                let parsed = match serde_json::from_str::<TaskPassportsFile>(&text) {
                    Ok(file) => file,
                    Err(err) => {
                        let message = format!("taskpassports.json не разобран: {err}");
                        self.file = None;
                        self.warning = Some(message.clone());
                        self.stamp = stamp;
                        return Err(message);
                    }
                };
                if let Err(err) = validate_file(&parsed) {
                    let message = format!("taskpassports.json не прошёл проверку: {err}");
                    self.file = None;
                    self.warning = Some(message.clone());
                    self.stamp = stamp;
                    return Err(message);
                }
                let revision = parsed.revision;
                let passports = parsed.tasks.len();
                let author = parsed.updated_by;
                self.file = Some(parsed);
                self.warning = None;
                self.stamp = stamp;
                Ok((revision, passports, author))
            }
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
                self.file = Some(TaskPassportsFile::empty());
                self.warning = None;
                self.stamp = None;
                Ok((0, 0, Author::Owner))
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

    pub fn sync_from_disk(&mut self) -> PassportSync {
        if file_stamp(&self.path) == self.stamp {
            return PassportSync::Unchanged;
        }
        match self.reload_from_disk() {
            Ok((revision, passports, last_author)) => PassportSync::Reloaded {
                revision,
                passports,
                last_author,
            },
            Err(err) => PassportSync::Error(err),
        }
    }

    /// Append a new passport revision for a task atomically. The record's
    /// `revision` must be exactly current+1; old revisions are preserved.
    pub fn append_revision(
        &mut self,
        rec: PassportRecord,
        known_task_ids: &BTreeSet<String>,
    ) -> Result<PassportRecord, String> {
        nonempty(&rec.task_id, "task_id")?;
        nonempty(&rec.goal_id, "goal_id")?;
        if !valid_at(&rec.updated_at) {
            return Err("updated_at: ожидалось UTC YYYY-MM-DDTHH:MM:SSZ".to_string());
        }
        if !known_task_ids.contains(&rec.task_id) {
            return Err(format!("{}: неизвестный task_id", rec.task_id));
        }
        for _ in 0..4 {
            let stamp_before = file_stamp(&self.path);
            let mut file = match fs::read_to_string(&self.path) {
                Ok(raw) => {
                    let parsed = serde_json::from_str::<TaskPassportsFile>(&raw)
                        .map_err(|err| format!("taskpassports.json не разобран: {err}"))?;
                    validate_file(&parsed).map_err(|err| format!("taskpassports.json: {err}"))?;
                    parsed
                }
                Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
                    TaskPassportsFile::empty()
                }
                Err(err) => {
                    return Err(format!(
                        "не прочитать {}: {err}",
                        self.path.display()
                    ))
                }
            };
            let pos = match file.tasks.iter().position(|t| t.task_id == rec.task_id) {
                Some(pos) => pos,
                None => {
                    file.tasks.push(PassportThread {
                        task_id: rec.task_id.clone(),
                        revisions: Vec::new(),
                    });
                    file.tasks.len() - 1
                }
            };
            let next = file.tasks[pos]
                .revisions
                .iter()
                .map(|r| r.revision)
                .max()
                .unwrap_or(0)
                + 1;
            if rec.revision != next {
                return Err(format!(
                    "задача {}: ревизия паспорта должна быть {next}, получено {}",
                    rec.task_id, rec.revision
                ));
            }
            file.tasks[pos].revisions.push(rec.clone());
            file.revision = file.revision.saturating_add(1);
            file.updated_at = rec.updated_at.clone();
            file.updated_by = rec.updated_by;
            validate_file(&file)?;
            let serialized =
                serde_json::to_string_pretty(&file).map_err(|err| err.to_string())? + "\n";
            if let Some(parent) = self.path.parent() {
                fs::create_dir_all(parent)
                    .map_err(|err| format!("не создать {}: {err}", parent.display()))?;
            }
            let tmp = self.path.with_extension("json.tmp");
            fs::write(&tmp, &serialized)
                .map_err(|err| format!("не записать {}: {err}", tmp.display()))?;
            if file_stamp(&self.path) != stamp_before {
                let _ = fs::remove_file(&tmp);
                continue;
            }
            fs::rename(&tmp, &self.path)
                .map_err(|err| format!("не заменить {}: {err}", self.path.display()))?;
            self.stamp = file_stamp(&self.path);
            self.warning = None;
            self.file = Some(file);
            return Ok(rec);
        }
        Err("taskpassports.json изменён извне во время записи; повторите".to_string())
    }
}

/// Convenience map of current passports by task id (for eligibility scans).
pub fn current_passports(file: &TaskPassportsFile) -> BTreeMap<String, &PassportRecord> {
    file.tasks
        .iter()
        .filter_map(|t| {
            t.revisions
                .iter()
                .max_by_key(|r| r.revision)
                .map(|r| (t.task_id.clone(), r))
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::goal_map::{GoalMapFile, GoalProject, GoalRevision, GoalStatus};

    fn rev(goal_id: &str, revision: u32) -> GoalRevision {
        GoalRevision {
            goal_id: goal_id.to_string(),
            revision,
            parent_id: None,
            statement: "s".to_string(),
            done_when: "d".to_string(),
            next_step: String::new(),
            status: GoalStatus::Active,
            task_refs: vec![],
            evidence_refs: vec![],
            author: Author::Owner,
            at: "2026-12-20T00:00:00Z".to_string(),
            why: "t".to_string(),
        }
    }

    fn view() -> GoalView {
        let mut file = GoalMapFile::empty();
        file.projects.insert(
            "p".to_string(),
            GoalProject {
                title: "p".to_string(),
                revisions: vec![rev("g-1", 1), rev("g-1", 2), rev("g-1", 3)],
            },
        );
        file.view("p").unwrap()
    }

    fn full_record(rev_num: u64, goal_rev: u32) -> PassportRecord {
        PassportRecord {
            revision: rev_num,
            task_id: "tq-1".to_string(),
            goal_id: "g-1".to_string(),
            goal_revision: goal_rev,
            board_task_id: "T-351".to_string(),
            role: "исследователь".to_string(),
            title: "t".to_string(),
            summary: "s".to_string(),
            why: "w".to_string(),
            context: vec!["c1".to_string(), "c2".to_string(), "c3".to_string()],
            deliverable: "d".to_string(),
            done_when: vec!["k1".to_string()],
            constraints: vec!["no network".to_string()],
            evidence_required: vec!["cmd → rc".to_string()],
            inputs: vec![],
            out_of_scope: vec![],
            open_questions: vec![],
            decision_scope: String::new(),
            links: vec![],
            updated_by: Author::Agent,
            updated_at: "2026-12-20T03:00:00Z".to_string(),
            why_changed: "init".to_string(),
        }
    }

    #[test]
    fn readiness_fail_closed_gaps() {
        let v = view();
        // missing
        assert_eq!(
            passport_readiness(None, "g-1", &v).unwrap_err(),
            PassportGap::Missing
        );
        // full passport ready
        let rec = full_record(1, 3);
        assert!(passport_readiness(Some(&rec), "g-1", &v).is_ok());
        // stale goal revision
        let stale = full_record(1, 2);
        assert_eq!(
            passport_readiness(Some(&stale), "g-1", &v).unwrap_err(),
            PassportGap::StaleGoalRevision { passport: 2, current: 3 }
        );
        // goal mismatch
        let mut mm = full_record(1, 3);
        mm.goal_id = "g-other".to_string();
        assert_eq!(
            passport_readiness(Some(&mm), "g-1", &v).unwrap_err(),
            PassportGap::GoalMismatch
        );
        // incomplete field
        let mut inc = full_record(1, 3);
        inc.constraints = vec![];
        assert_eq!(
            passport_readiness(Some(&inc), "g-1", &v).unwrap_err(),
            PassportGap::Incomplete("constraints")
        );
        // no board link
        let mut nb = full_record(1, 3);
        nb.board_task_id = String::new();
        assert_eq!(
            passport_readiness(Some(&nb), "g-1", &v).unwrap_err(),
            PassportGap::NoBoardLink
        );
    }

    #[test]
    fn store_append_revisions_and_validation() {
        let dir = std::env::temp_dir().join(format!("herness-tp-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join(FILE_NAME);
        let known: BTreeSet<String> = ["tq-1".to_string()].into_iter().collect();
        let mut store = TaskPassportsStore::load(&path);
        assert!(store.file.as_ref().unwrap().tasks.is_empty());
        // unknown task rejected
        let mut bad = full_record(1, 3);
        bad.task_id = "tq-unknown".to_string();
        assert!(store.append_revision(bad, &known).is_err());
        // wrong revision number rejected
        let mut wrong = full_record(5, 3);
        assert!(store.append_revision(wrong.clone(), &known).is_err());
        wrong.revision = 1;
        store.append_revision(wrong, &known).unwrap();
        // second revision must be 2
        let mut second = full_record(2, 3);
        second.summary = "updated".to_string();
        store.append_revision(second, &known).unwrap();
        let mut disk = TaskPassportsStore::load(&path);
        let thread = &disk.file.as_ref().unwrap().tasks[0];
        assert_eq!(thread.revisions.len(), 2);
        assert_eq!(disk.file.as_ref().unwrap().current("tq-1").unwrap().summary, "updated");
        assert_eq!(disk.sync_from_disk(), PassportSync::Unchanged);
        // structurally invalid file fails closed
        fs::write(&path, r#"{"schema":"herness.taskpassport.r1","revision":0,"updated_at":"","updated_by":"owner","tasks":[],"x":1}"#).unwrap();
        let store2 = TaskPassportsStore::load(&path);
        assert!(store2.file.is_none());
        assert!(store2.warning.is_some());
        let _ = fs::remove_dir_all(&dir);
    }
}
