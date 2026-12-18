//! D-131 / T-339: persistent goal map R1.
//!
//! The on-disk truth is an append-only revision log per project:
//! `data/goalmap.json` with schema `herness.goalmap.r1`. A goal is created by
//! its revision 1; every later wording/criterion/status/parent/refs change is
//! another revision. Current goal state is derived from the latest revision,
//! so old formulations are never overwritten. External agents edit the same
//! file (append a revision with `author: "agent"` and `why`); the UI reloads
//! it by file stamp and refuses stale optimistic edits.

use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::fmt;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::SystemTime;

pub const SCHEMA: &str = "herness.goalmap.r1";
pub const FILE_NAME: &str = "goalmap.json";

/// UTC timestamp used in revisions (RFC3339, seconds, Z).
pub fn now_utc() -> String {
    chrono::Utc::now().to_rfc3339_opts(chrono::SecondsFormat::Secs, true)
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
#[serde(rename_all = "lowercase")]
pub enum Author {
    Owner,
    Agent,
}

impl Author {
    pub fn label(self) -> &'static str {
        match self {
            Author::Owner => "владелец",
            Author::Agent => "агент",
        }
    }
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
#[serde(rename_all = "lowercase")]
pub enum GoalStatus {
    Draft,
    Active,
    Waiting,
    Blocked,
    Done,
    Paused,
}

impl GoalStatus {
    pub const ALL: [GoalStatus; 6] = [
        GoalStatus::Draft,
        GoalStatus::Active,
        GoalStatus::Waiting,
        GoalStatus::Blocked,
        GoalStatus::Done,
        GoalStatus::Paused,
    ];

    pub fn label(self) -> &'static str {
        match self {
            GoalStatus::Draft => "черновик",
            GoalStatus::Active => "в работе",
            GoalStatus::Waiting => "ждёт",
            GoalStatus::Blocked => "заблокирована",
            GoalStatus::Done => "готова",
            GoalStatus::Paused => "на паузе",
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct GoalRevision {
    pub goal_id: String,
    pub revision: u32,
    #[serde(default)]
    pub parent_id: Option<String>,
    pub statement: String,
    pub done_when: String,
    #[serde(default)]
    pub next_step: String,
    pub status: GoalStatus,
    #[serde(default)]
    pub task_refs: Vec<String>,
    #[serde(default)]
    pub evidence_refs: Vec<String>,
    pub author: Author,
    pub at: String,
    pub why: String,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct GoalProject {
    #[serde(default)]
    pub title: String,
    #[serde(default)]
    pub revisions: Vec<GoalRevision>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct GoalMapFile {
    pub schema: String,
    #[serde(default)]
    pub projects: BTreeMap<String, GoalProject>,
}

impl Default for GoalMapFile {
    fn default() -> Self {
        Self::empty()
    }
}

impl GoalMapFile {
    pub fn empty() -> Self {
        Self { schema: SCHEMA.to_string(), projects: BTreeMap::new() }
    }

    pub fn view(&self, project_id: &str) -> Result<GoalView, String> {
        match self.projects.get(project_id) {
            Some(project) => build_view(project, project_id),
            None => Ok(GoalView::empty(project_id, project_id)),
        }
    }

    /// Append one revision to the project, creating the project if needed.
    /// The whole resulting file is validated before it is returned.
    pub fn apply_change(
        &mut self,
        project_id: &str,
        project_title: &str,
        change: GoalChange,
        fields: GoalFields,
        author: Author,
        at: &str,
        why: &str,
    ) -> Result<GoalRevision, GoalEditError> {
        validate_file(self).map_err(GoalEditError::InvalidFile)?;
        if project_id.trim().is_empty() {
            return Err(GoalEditError::Validation("пустой id проекта".to_string()));
        }
        let before_len = self.projects.get(project_id).map(|p| p.revisions.len()).unwrap_or(0);
        let project = self.projects.entry(project_id.to_string()).or_default();
        if !project_title.trim().is_empty() {
            project.title = project_title.trim().to_string();
        }
        match apply_change(project, change, fields, author, at, why) {
            Ok(rev) => {
                if let Err(err) = validate_file(self) {
                    if let Some(p) = self.projects.get_mut(project_id) {
                        p.revisions.truncate(before_len);
                    }
                    return Err(GoalEditError::InvalidFile(err));
                }
                Ok(rev)
            }
            Err(err) => Err(err),
        }
    }
}

/// A new revision snapshot supplied by the editor (UI or tests).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct GoalFields {
    pub statement: String,
    pub done_when: String,
    pub next_step: String,
    pub status: GoalStatus,
    pub task_refs: Vec<String>,
    pub evidence_refs: Vec<String>,
}

impl GoalFields {
    pub fn from_revision(rev: &GoalRevision) -> Self {
        Self {
            statement: rev.statement.clone(),
            done_when: rev.done_when.clone(),
            next_step: rev.next_step.clone(),
            status: rev.status,
            task_refs: rev.task_refs.clone(),
            evidence_refs: rev.evidence_refs.clone(),
        }
    }

    pub fn normalized(&self) -> Result<Self, GoalEditError> {
        let statement = self.statement.trim().to_string();
        let done_when = self.done_when.trim().to_string();
        let next_step = self.next_step.trim().to_string();
        if statement.is_empty() {
            return Err(GoalEditError::Validation("формулировка цели не может быть пустой".into()));
        }
        if done_when.is_empty() {
            return Err(GoalEditError::Validation(
                "критерий готовности (done_when) не может быть пустым".into(),
            ));
        }
        let task_refs = normalize_refs(&self.task_refs);
        let evidence_refs = normalize_refs(&self.evidence_refs);
        if self.status == GoalStatus::Done && evidence_refs.is_empty() {
            return Err(GoalEditError::Validation(
                "для статуса «готова» добавьте хотя бы одну ссылку-доказательство".into(),
            ));
        }
        Ok(Self { statement, done_when, next_step, status: self.status, task_refs, evidence_refs })
    }
}

fn normalize_refs(refs: &[String]) -> Vec<String> {
    let mut out: Vec<String> = Vec::new();
    for value in refs {
        let trimmed = value.trim();
        if !trimmed.is_empty() && !out.iter().any(|existing| existing == trimmed) {
            out.push(trimmed.to_string());
        }
    }
    out
}

/// The only structural operations supported by R1. Reparenting/deletion are
/// intentionally absent; wording/criterion/status/tasks/evidence edits use Edit.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum GoalChange {
    Edit { goal_id: String, expected_revision: u32 },
    AddChild { parent_id: String, goal_id: String },
    CreateRoot { goal_id: String },
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum GoalEditError {
    Validation(String),
    Conflict { expected: u32, actual: u32 },
    FileChanged,
    InvalidFile(String),
    Io(String),
}

impl fmt::Display for GoalEditError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            GoalEditError::Validation(msg) => write!(f, "{msg}"),
            GoalEditError::Conflict { expected, actual } => write!(
                f,
                "ревизия устарела: форма ожидала v{expected}, на диске уже v{actual} — перечитайте карту и повторите"
            ),
            GoalEditError::FileChanged => {
                write!(f, "файл карты изменился на диске — перечитайте карту и повторите")
            }
            GoalEditError::InvalidFile(msg) => write!(f, "файл карты не принят: {msg}"),
            GoalEditError::Io(msg) => write!(f, "{msg}"),
        }
    }
}

impl std::error::Error for GoalEditError {}

fn validate_revision_fields(rev: &GoalRevision) -> Result<(), String> {
    if rev.goal_id.trim().is_empty() {
        return Err("пустой goal_id".to_string());
    }
    if rev.revision == 0 {
        return Err(format!("{}: revision должен быть >= 1", rev.goal_id));
    }
    if rev.statement.trim().is_empty() {
        return Err(format!("{}: пустая формулировка", rev.goal_id));
    }
    if rev.done_when.trim().is_empty() {
        return Err(format!("{}: пустой done_when", rev.goal_id));
    }
    if rev.at.trim().is_empty() {
        return Err(format!("{}: пустое время ревизии", rev.goal_id));
    }
    if rev.why.trim().is_empty() {
        return Err(format!("{}: пустой why у ревизии", rev.goal_id));
    }
    if rev.task_refs.iter().any(|r| r.trim().is_empty()) {
        return Err(format!("{}: пустая ссылка в task_refs", rev.goal_id));
    }
    if rev.evidence_refs.iter().any(|r| r.trim().is_empty()) {
        return Err(format!("{}: пустая ссылка в evidence_refs", rev.goal_id));
    }
    if rev.status == GoalStatus::Done && rev.evidence_refs.iter().all(|r| r.trim().is_empty()) {
        return Err(format!(
            "{}: статус done требует хотя бы одну ссылку-доказательство в evidence_refs",
            rev.goal_id
        ));
    }
    Ok(())
}

#[derive(Clone, Debug)]
pub struct GoalNode {
    pub current: GoalRevision,
    /// Ascending by revision number; every version is kept forever.
    pub history: Vec<GoalRevision>,
    pub children: Vec<String>,
}

#[derive(Clone, Debug, Default)]
pub struct GoalView {
    pub project_id: String,
    pub title: String,
    pub root_id: Option<String>,
    pub nodes: BTreeMap<String, GoalNode>,
    /// Preorder from root; only current goal ids.
    pub order: Vec<String>,
}

impl GoalView {
    pub fn empty(project_id: &str, title: &str) -> Self {
        Self {
            project_id: project_id.to_string(),
            title: title.to_string(),
            root_id: None,
            nodes: BTreeMap::new(),
            order: Vec::new(),
        }
    }

    pub fn node(&self, id: &str) -> Option<&GoalNode> {
        self.nodes.get(id)
    }

    /// Direct subgoals: (done, total). Parent is not auto-done because of
    /// this counter; its own status stays derived from its own revisions.
    pub fn progress(&self, id: &str) -> (usize, usize) {
        let Some(node) = self.nodes.get(id) else {
            return (0, 0);
        };
        let total = node.children.len();
        let done = node
            .children
            .iter()
            .filter(|child| self.nodes.get(*child).map(|n| n.current.status == GoalStatus::Done).unwrap_or(false))
            .count();
        (done, total)
    }

    pub fn total_revisions(&self) -> usize {
        self.nodes.values().map(|node| node.history.len()).sum()
    }
}

/// Build and validate the current tree for one project. The current state of
/// each goal is its highest revision; history is kept ascending.
pub fn build_view(project: &GoalProject, project_id: &str) -> Result<GoalView, String> {
    let mut grouped: BTreeMap<String, Vec<GoalRevision>> = BTreeMap::new();
    let mut first_order: Vec<String> = Vec::new();
    for rev in &project.revisions {
        validate_revision_fields(rev)?;
        if !grouped.contains_key(&rev.goal_id) {
            first_order.push(rev.goal_id.clone());
        }
        grouped.entry(rev.goal_id.clone()).or_default().push(rev.clone());
    }
    if grouped.is_empty() {
        return Ok(GoalView::empty(project_id, &project.title));
    }

    let mut current: BTreeMap<String, GoalRevision> = BTreeMap::new();
    let mut history: BTreeMap<String, Vec<GoalRevision>> = BTreeMap::new();
    for (goal_id, mut revisions) in grouped {
        revisions.sort_by_key(|r| r.revision);
        for (index, rev) in revisions.iter().enumerate() {
            let expected = (index + 1) as u32;
            if rev.revision != expected {
                return Err(format!(
                    "{goal_id}: ревизии должны идти 1..N без пропусков и дубликатов (ожидалась v{expected}, есть v{})",
                    rev.revision
                ));
            }
        }
        let latest = revisions.last().expect("non-empty revisions").clone();
        current.insert(goal_id.clone(), latest);
        history.insert(goal_id, revisions);
    }

    let mut roots: Vec<String> = Vec::new();
    for (goal_id, rev) in &current {
        match &rev.parent_id {
            None => roots.push(goal_id.clone()),
            Some(parent) => {
                if parent == goal_id {
                    return Err(format!("{goal_id}: цель не может быть родителем сама себе"));
                }
                if !current.contains_key(parent) {
                    return Err(format!("{goal_id}: родитель {parent} не найден"));
                }
            }
        }
    }
    if roots.len() != 1 {
        return Err(format!(
            "в проекте должна быть ровно одна главная цель без parent_id (сейчас {})",
            roots.len()
        ));
    }
    let root_id = roots[0].clone();

    let mut children: BTreeMap<String, Vec<String>> = BTreeMap::new();
    for goal_id in &first_order {
        if let Some(parent) = current.get(goal_id).and_then(|r| r.parent_id.clone()) {
            children.entry(parent).or_default().push(goal_id.clone());
        }
    }

    let mut order: Vec<String> = Vec::new();
    let mut stack: Vec<String> = vec![root_id.clone()];
    while let Some(goal_id) = stack.pop() {
        order.push(goal_id.clone());
        if let Some(kids) = children.get(&goal_id) {
            for kid in kids.iter().rev() {
                stack.push(kid.clone());
            }
        }
    }
    if order.len() != current.len() {
        return Err("дерево целей содержит цикл или недостижимую от главной цели ветку".to_string());
    }

    let mut nodes: BTreeMap<String, GoalNode> = BTreeMap::new();
    for (goal_id, rev) in current {
        let kids = children.get(&goal_id).cloned().unwrap_or_default();
        nodes.insert(
            goal_id.clone(),
            GoalNode {
                current: rev,
                history: history.remove(&goal_id).unwrap_or_default(),
                children: kids,
            },
        );
    }
    Ok(GoalView { project_id: project_id.to_string(), title: project.title.clone(), root_id: Some(root_id), nodes, order })
}

pub fn validate_file(file: &GoalMapFile) -> Result<(), String> {
    if file.schema != SCHEMA {
        return Err(format!(
            "ожидалась схема {SCHEMA}, в файле {:?}",
            file.schema
        ));
    }
    for (project_id, project) in &file.projects {
        if project_id.trim().is_empty() {
            return Err("пустой id проекта в projects".to_string());
        }
        build_view(project, project_id).map_err(|err| format!("проект {project_id}: {err}"))?;
    }
    Ok(())
}

/// Append a revision to a project. Existing revisions are never edited.
pub fn apply_change(
    project: &mut GoalProject,
    change: GoalChange,
    fields: GoalFields,
    author: Author,
    at: &str,
    why: &str,
) -> Result<GoalRevision, GoalEditError> {
    let fields = fields.normalized()?;
    let why = why.trim().to_string();
    if why.is_empty() {
        return Err(GoalEditError::Validation("заполните «почему изменилось» (why)".into()));
    }
    let at = at.trim().to_string();
    if at.is_empty() {
        return Err(GoalEditError::Validation("пустое время ревизии".into()));
    }
    let before = build_view(project, "_").map_err(GoalEditError::InvalidFile)?;

    let (goal_id, revision, parent_id) = match change {
        GoalChange::Edit { goal_id, expected_revision } => {
            let Some(node) = before.nodes.get(&goal_id) else {
                return Err(GoalEditError::Validation(format!("цель {goal_id} не найдена")));
            };
            let actual = node.current.revision;
            if actual != expected_revision {
                return Err(GoalEditError::Conflict { expected: expected_revision, actual });
            }
            (goal_id, actual + 1, node.current.parent_id.clone())
        }
        GoalChange::AddChild { parent_id, goal_id } => {
            if before.nodes.contains_key(&goal_id) {
                return Err(GoalEditError::Validation(format!("цель {goal_id} уже существует")));
            }
            if !before.nodes.contains_key(&parent_id) {
                return Err(GoalEditError::Validation(format!("родитель {parent_id} не найден")));
            }
            if before.nodes.len() >= 200 {
                return Err(GoalEditError::Validation("в проекте уже слишком много целей (200)".into()));
            }
            (goal_id, 1, Some(parent_id))
        }
        GoalChange::CreateRoot { goal_id } => {
            if before.root_id.is_some() || !before.nodes.is_empty() {
                return Err(GoalEditError::Validation(
                    "главная цель уже существует — откройте её для редактирования".into(),
                ));
            }
            (goal_id, 1, None)
        }
    };
    if goal_id.trim().is_empty() {
        return Err(GoalEditError::Validation("пустой goal_id".into()));
    }

    let rev = GoalRevision {
        goal_id: goal_id.clone(),
        revision,
        parent_id,
        statement: fields.statement,
        done_when: fields.done_when,
        next_step: fields.next_step,
        status: fields.status,
        task_refs: fields.task_refs,
        evidence_refs: fields.evidence_refs,
        author,
        at,
        why,
    };
    project.revisions.push(rev.clone());
    if let Err(err) = build_view(project, "_") {
        project.revisions.pop();
        return Err(GoalEditError::Validation(err));
    }
    Ok(rev)
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct GoalFieldDiff {
    pub field: &'static str,
    pub label: &'static str,
    pub old: String,
    pub new: String,
}

fn refs_text(refs: &[String]) -> String {
    if refs.is_empty() {
        "—".to_string()
    } else {
        refs.join(", ")
    }
}

/// Field-level diff between consecutive revisions for the history view.
pub fn diff_revision(prev: Option<&GoalRevision>, current: &GoalRevision) -> Vec<GoalFieldDiff> {
    let Some(prev) = prev else {
        return Vec::new();
    };
    let mut out = Vec::new();
    if prev.statement != current.statement {
        out.push(GoalFieldDiff { field: "statement", label: "Формулировка", old: prev.statement.clone(), new: current.statement.clone() });
    }
    if prev.done_when != current.done_when {
        out.push(GoalFieldDiff { field: "done_when", label: "Критерий готовности", old: prev.done_when.clone(), new: current.done_when.clone() });
    }
    if prev.next_step != current.next_step {
        out.push(GoalFieldDiff { field: "next_step", label: "Следующий шаг", old: prev.next_step.clone(), new: current.next_step.clone() });
    }
    if prev.status != current.status {
        out.push(GoalFieldDiff { field: "status", label: "Статус", old: prev.status.label().to_string(), new: current.status.label().to_string() });
    }
    if prev.parent_id != current.parent_id {
        out.push(GoalFieldDiff { field: "parent_id", label: "Родитель", old: prev.parent_id.clone().unwrap_or_else(|| "—".into()), new: current.parent_id.clone().unwrap_or_else(|| "—".into()) });
    }
    if prev.task_refs != current.task_refs {
        out.push(GoalFieldDiff { field: "task_refs", label: "Задачи", old: refs_text(&prev.task_refs), new: refs_text(&current.task_refs) });
    }
    if prev.evidence_refs != current.evidence_refs {
        out.push(GoalFieldDiff { field: "evidence_refs", label: "Доказательства", old: refs_text(&prev.evidence_refs), new: refs_text(&current.evidence_refs) });
    }
    out
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct FileStamp {
    modified: Option<SystemTime>,
    len: u64,
}

fn file_stamp(path: &Path) -> Option<FileStamp> {
    let meta = fs::metadata(path).ok()?;
    Some(FileStamp { modified: meta.modified().ok(), len: meta.len() })
}

fn revision_count(file: &GoalMapFile) -> usize {
    file.projects.values().map(|p| p.revisions.len()).sum()
}

fn last_author(file: &GoalMapFile) -> Option<Author> {
    file.projects.values().flat_map(|p| p.revisions.iter()).last().map(|r| r.author)
}

/// Result of checking whether data/goalmap.json changed on disk.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum GoalSync {
    Unchanged,
    Reloaded { added_revisions: usize, last_author: Option<Author> },
    Error(String),
}

/// File-backed goal map with mtime/len reload and fresh-disk revision guard.
pub struct GoalMapStore {
    pub path: PathBuf,
    pub file: Option<GoalMapFile>,
    pub warning: Option<String>,
    stamp: Option<FileStamp>,
}

impl GoalMapStore {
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

    fn reload_from_disk(&mut self) -> Result<(usize, Option<Author>), String> {
        let old_count = self.file.as_ref().map(revision_count).unwrap_or(0);
        let stamp = file_stamp(&self.path);
        match fs::read_to_string(&self.path) {
            Ok(text) => {
                let parsed = match serde_json::from_str::<GoalMapFile>(&text) {
                    Ok(file) => file,
                    Err(err) => {
                        let msg = format!("goalmap.json не разобран: {err}");
                        self.file = None;
                        self.warning = Some(msg.clone());
                        self.stamp = stamp;
                        return Err(msg);
                    }
                };
                if let Err(err) = validate_file(&parsed) {
                    let msg = format!("goalmap.json не прошёл проверку: {err}");
                    self.file = None;
                    self.warning = Some(msg.clone());
                    self.stamp = stamp;
                    return Err(msg);
                }
                let count = revision_count(&parsed);
                let latest_author = last_author(&parsed);
                self.file = Some(parsed);
                self.warning = None;
                self.stamp = stamp;
                Ok((count.saturating_sub(old_count), latest_author))
            }
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
                self.file = Some(GoalMapFile::empty());
                self.warning = None;
                self.stamp = None;
                Ok((0, None))
            }
            Err(err) => {
                let msg = format!("не прочитать {}: {err}", self.path.display());
                self.file = None;
                self.warning = Some(msg.clone());
                self.stamp = stamp;
                Err(msg)
            }
        }
    }

    /// Reload only when the file stamp (mtime + length) changed. Never
    /// silently overwrites anything: this only reads.
    pub fn sync_from_disk(&mut self) -> GoalSync {
        if file_stamp(&self.path) == self.stamp {
            return GoalSync::Unchanged;
        }
        match self.reload_from_disk() {
            Ok((added_revisions, last_author)) => GoalSync::Reloaded { added_revisions, last_author },
            Err(err) => GoalSync::Error(err),
        }
    }

    pub fn view(&self, project_id: &str) -> Result<GoalView, String> {
        match &self.file {
            Some(file) => file.view(project_id),
            None => Err(self.warning.clone().unwrap_or_else(|| "карта целей не прочитана".to_string())),
        }
    }

    /// Append a revision to the freshest disk file, then atomically replace it.
    /// For Edit, expected_revision is checked against the fresh disk state.
    /// The file stamp is checked again just before replace (no lost update
    /// when another writer changed it during this operation).
    pub fn save_change(
        &mut self,
        project_id: &str,
        project_title: &str,
        change: GoalChange,
        fields: GoalFields,
        author: Author,
        at: &str,
        why: &str,
    ) -> Result<GoalRevision, GoalEditError> {
        let stamp_before = file_stamp(&self.path);
        let mut file = match fs::read_to_string(&self.path) {
            Ok(text) => {
                let parsed = serde_json::from_str::<GoalMapFile>(&text).map_err(|err| {
                    GoalEditError::InvalidFile(format!("goalmap.json не разобран: {err}"))
                })?;
                validate_file(&parsed).map_err(GoalEditError::InvalidFile)?;
                parsed
            }
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => GoalMapFile::empty(),
            Err(err) => {
                return Err(GoalEditError::Io(format!("не прочитать {}: {err}", self.path.display())));
            }
        };
        let rev = file.apply_change(project_id, project_title, change, fields, author, at, why)?;
        validate_file(&file).map_err(GoalEditError::InvalidFile)?;
        let text = serde_json::to_string_pretty(&file)
            .map_err(|err| GoalEditError::Io(err.to_string()))?
            + "\n";
        if let Some(parent) = self.path.parent() {
            fs::create_dir_all(parent)
                .map_err(|err| GoalEditError::Io(format!("не создать {}: {err}", parent.display())))?;
        }
        let tmp = self.path.with_extension("json.tmp");
        fs::write(&tmp, text)
            .map_err(|err| GoalEditError::Io(format!("не записать {}: {err}", tmp.display())))?;
        if file_stamp(&self.path) != stamp_before {
            let _ = fs::remove_file(&tmp);
            return Err(GoalEditError::FileChanged);
        }
        fs::rename(&tmp, &self.path).map_err(|err| {
            let _ = fs::remove_file(&tmp);
            GoalEditError::Io(format!("не заменить {}: {err}", self.path.display()))
        })?;
        self.file = Some(file);
        self.warning = None;
        self.stamp = file_stamp(&self.path);
        Ok(rev)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fields(statement: &str, status: GoalStatus) -> GoalFields {
        GoalFields {
            statement: statement.to_string(),
            done_when: "Владелец видит результат и может его открыть.".to_string(),
            next_step: "Показать владельцу.".to_string(),
            status,
            task_refs: vec!["T-339".to_string()],
            evidence_refs: vec!["lab/reports/T-339.md".to_string()],
        }
    }

    fn temp_path(label: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "herness-goalmap-{label}-{}-{}",
            std::process::id(),
            crate::room::rand_hex(6)
        ));
        std::fs::create_dir_all(&dir).unwrap();
        dir.join(FILE_NAME)
    }

    #[test]
    fn root_edit_and_add_child_append_revisions_and_keep_old_ones() {
        let mut project = GoalProject { title: "herness".into(), revisions: Vec::new() };
        let root = apply_change(
            &mut project,
            GoalChange::CreateRoot { goal_id: "g-root".into() },
            fields("Первая формулировка", GoalStatus::Active),
            Author::Owner,
            "2026-12-18T09:00:00Z",
            "первая формулировка",
        )
        .unwrap();
        assert_eq!(root.revision, 1);
        assert!(root.parent_id.is_none());

        let edited = apply_change(
            &mut project,
            GoalChange::Edit { goal_id: "g-root".into(), expected_revision: 1 },
            fields("Вторая формулировка", GoalStatus::Active),
            Author::Owner,
            "2026-12-18T09:05:00Z",
            "уточнили формулировку",
        )
        .unwrap();
        assert_eq!(edited.revision, 2);
        assert_eq!(project.revisions.len(), 2);
        assert_eq!(project.revisions[0].statement, "Первая формулировка");
        assert_eq!(project.revisions[1].statement, "Вторая формулировка");

        let child = apply_change(
            &mut project,
            GoalChange::AddChild { parent_id: "g-root".into(), goal_id: "g-1".into() },
            fields("Подцель", GoalStatus::Active),
            Author::Owner,
            "2026-12-18T09:06:00Z",
            "новая подцель",
        )
        .unwrap();
        assert_eq!(child.revision, 1);
        assert_eq!(child.parent_id.as_deref(), Some("g-root"));
        let view = build_view(&project, "main").unwrap();
        assert_eq!(view.root_id.as_deref(), Some("g-root"));
        assert_eq!(view.nodes["g-root"].current.statement, "Вторая формулировка");
        assert_eq!(view.nodes["g-root"].history.len(), 2);
        assert_eq!(view.nodes["g-root"].children, vec!["g-1".to_string()]);
        assert_eq!(view.nodes["g-1"].history.len(), 1);
        assert_eq!(view.progress("g-root"), (0, 1));
        assert_eq!(project.revisions.len(), 3);
    }

    #[test]
    fn edit_with_stale_expected_revision_conflicts_without_changing_project() {
        let mut project = GoalProject::default();
        apply_change(
            &mut project,
            GoalChange::CreateRoot { goal_id: "g-root".into() },
            fields("Первая", GoalStatus::Active),
            Author::Owner,
            "t1",
            "first",
        )
        .unwrap();
        let before = project.revisions.clone();
        let err = apply_change(
            &mut project,
            GoalChange::Edit { goal_id: "g-root".into(), expected_revision: 9 },
            fields("Чужая", GoalStatus::Active),
            Author::Owner,
            "t2",
            "stale",
        )
        .unwrap_err();
        assert_eq!(err, GoalEditError::Conflict { expected: 9, actual: 1 });
        assert_eq!(project.revisions, before);
    }

    #[test]
    fn done_requires_evidence_refs_and_empty_fields_are_rejected() {
        let mut project = GoalProject::default();
        let mut f = fields("Цель", GoalStatus::Done);
        f.evidence_refs.clear();
        let err = apply_change(
            &mut project,
            GoalChange::CreateRoot { goal_id: "g-root".into() },
            f,
            Author::Owner,
            "t1",
            "why",
        )
        .unwrap_err();
        assert!(matches!(err, GoalEditError::Validation(_)));
        assert!(project.revisions.is_empty());

        let mut empty = fields("   ", GoalStatus::Active);
        empty.done_when.clear();
        assert!(matches!(empty.normalized(), Err(GoalEditError::Validation(_))));
        let mut f = fields("Цель", GoalStatus::Done);
        f.evidence_refs = vec!["  ".into()];
        assert!(matches!(
            apply_change(
                &mut project,
                GoalChange::CreateRoot { goal_id: "g-root".into() },
                f,
                Author::Owner,
                "t1",
                "why"
            )
            .unwrap_err(),
            GoalEditError::Validation(_)
        ));
    }

    #[test]
    fn second_root_and_bad_tree_shapes_are_rejected() {
        let mut project = GoalProject::default();
        apply_change(
            &mut project,
            GoalChange::CreateRoot { goal_id: "g-root".into() },
            fields("root", GoalStatus::Active),
            Author::Owner,
            "t1",
            "first",
        )
        .unwrap();
        let err = apply_change(
            &mut project,
            GoalChange::CreateRoot { goal_id: "g-other".into() },
            fields("second root", GoalStatus::Active),
            Author::Owner,
            "t2",
            "no",
        )
        .unwrap_err();
        assert!(matches!(err, GoalEditError::Validation(_)));
        assert_eq!(project.revisions.len(), 1);

        // A manually corrupted project: self-parent, missing parent, or cycle.
        let mut bad = project.clone();
        let mut child = apply_change(
            &mut bad,
            GoalChange::AddChild { parent_id: "g-root".into(), goal_id: "g-1".into() },
            fields("child", GoalStatus::Active),
            Author::Owner,
            "t3",
            "child",
        )
        .unwrap();
        child.parent_id = Some("g-1".into());
        bad.revisions.pop();
        bad.revisions.push(child);
        assert!(build_view(&bad, "main").is_err());

        let mut gap = project.clone();
        let mut rev = gap.revisions[0].clone();
        rev.revision = 3;
        gap.revisions = vec![rev];
        assert!(build_view(&gap, "main").is_err());
    }

    #[test]
    fn external_agent_revision_is_reloaded_by_stamp_and_keeps_history() {
        let path = temp_path("external");
        let mut store = GoalMapStore::load(&path);
        assert_eq!(store.sync_from_disk(), GoalSync::Unchanged);
        let root = store
            .save_change(
                "main",
                "herness",
                GoalChange::CreateRoot { goal_id: "g-root".into() },
                fields("Формулировка владельца", GoalStatus::Active),
                Author::Owner,
                "2026-12-18T09:00:00Z",
                "первая формулировка",
            )
            .unwrap();
        assert_eq!(root.revision, 1);
        // Simulate an external agent editing the same on-disk JSON contract.
        let text = std::fs::read_to_string(&path).unwrap();
        let mut file: GoalMapFile = serde_json::from_str(&text).unwrap();
        let mut agent = file.projects["main"].revisions[0].clone();
        agent.revision = 2;
        agent.author = Author::Agent;
        agent.at = "2026-12-18T09:10:00Z".into();
        agent.why = "агент уточнил формулировку по свидетельству".into();
        agent.statement = "Формулировка агента".into();
        agent.next_step = "Проверить с владельцем.".into();
        file.projects.get_mut("main").unwrap().revisions.push(agent);
        std::fs::write(&path, serde_json::to_string_pretty(&file).unwrap() + "\n").unwrap();

        let sync = store.sync_from_disk();
        assert_eq!(
            sync,
            GoalSync::Reloaded { added_revisions: 1, last_author: Some(Author::Agent) }
        );
        let view = store.view("main").unwrap();
        let node = view.node("g-root").unwrap();
        assert_eq!(node.current.statement, "Формулировка агента");
        assert_eq!(node.current.author, Author::Agent);
        assert_eq!(node.history.len(), 2);
        assert_eq!(node.history[0].statement, "Формулировка владельца");
        assert_eq!(node.history[1].why, "агент уточнил формулировку по свидетельству");
        let _ = std::fs::remove_dir_all(path.parent().unwrap());
    }

    #[test]
    fn stale_save_after_external_edit_conflicts_and_preserves_disk_revision() {
        let path = temp_path("conflict");
        let mut store = GoalMapStore::load(&path);
        store
            .save_change(
                "main",
                "herness",
                GoalChange::CreateRoot { goal_id: "g-root".into() },
                fields("Владелец v1", GoalStatus::Active),
                Author::Owner,
                "2026-12-18T09:00:00Z",
                "первая",
            )
            .unwrap();
        let mut file: GoalMapFile =
            serde_json::from_str(&std::fs::read_to_string(&path).unwrap()).unwrap();
        let mut agent = file.projects["main"].revisions[0].clone();
        agent.revision = 2;
        agent.author = Author::Agent;
        agent.at = "2026-12-18T09:10:00Z".into();
        agent.why = "агентская правка".into();
        agent.statement = "Агент v2".into();
        file.projects.get_mut("main").unwrap().revisions.push(agent);
        std::fs::write(&path, serde_json::to_string_pretty(&file).unwrap() + "\n").unwrap();

        // UI form still thinks it edits v1. Store re-reads fresh disk file,
        // sees v2, refuses; the agent revision stays in the file.
        let err = store
            .save_change(
                "main",
                "herness",
                GoalChange::Edit { goal_id: "g-root".into(), expected_revision: 1 },
                fields("Владелец v2 (stale)", GoalStatus::Active),
                Author::Owner,
                "2026-12-18T09:20:00Z",
                "устаревшая форма",
            )
            .unwrap_err();
        assert_eq!(err, GoalEditError::Conflict { expected: 1, actual: 2 });
        let after: GoalMapFile =
            serde_json::from_str(&std::fs::read_to_string(&path).unwrap()).unwrap();
        assert_eq!(after.projects["main"].revisions.len(), 2);
        assert_eq!(after.projects["main"].revisions.last().unwrap().statement, "Агент v2");
        assert_eq!(after.projects["main"].revisions.last().unwrap().author, Author::Agent);
        let _ = std::fs::remove_dir_all(path.parent().unwrap());
    }

    #[test]
    fn add_child_after_external_change_keeps_agent_revision_and_appends() {
        let path = temp_path("addchild");
        let mut store = GoalMapStore::load(&path);
        store
            .save_change(
                "main",
                "herness",
                GoalChange::CreateRoot { goal_id: "g-root".into() },
                fields("root", GoalStatus::Active),
                Author::Owner,
                "t1",
                "root",
            )
            .unwrap();
        let mut file: GoalMapFile =
            serde_json::from_str(&std::fs::read_to_string(&path).unwrap()).unwrap();
        let mut agent = file.projects["main"].revisions[0].clone();
        agent.revision = 2;
        agent.author = Author::Agent;
        agent.at = "t2".into();
        agent.why = "external wording".into();
        agent.statement = "root by agent".into();
        file.projects.get_mut("main").unwrap().revisions.push(agent);
        std::fs::write(&path, serde_json::to_string_pretty(&file).unwrap() + "\n").unwrap();

        let child = store
            .save_change(
                "main",
                "herness",
                GoalChange::AddChild { parent_id: "g-root".into(), goal_id: "g-1".into() },
                fields("child", GoalStatus::Active),
                Author::Owner,
                "t3",
                "new child",
            )
            .unwrap();
        assert_eq!(child.revision, 1);
        let after: GoalMapFile =
            serde_json::from_str(&std::fs::read_to_string(&path).unwrap()).unwrap();
        let revisions = &after.projects["main"].revisions;
        assert!(revisions.iter().any(|r| r.why == "external wording"));
        assert_eq!(revisions.iter().filter(|r| r.goal_id == "g-1").count(), 1);
        assert_eq!(store.view("main").unwrap().nodes["g-root"].current.statement, "root by agent");
        let _ = std::fs::remove_dir_all(path.parent().unwrap());
    }

    #[test]
    fn invalid_file_fails_closed_and_save_does_not_overwrite_it() {
        let path = temp_path("invalid");
        std::fs::write(&path, "{ это не json").unwrap();
        let broken = std::fs::read_to_string(&path).unwrap();
        let mut store = GoalMapStore::load(&path);
        assert!(store.warning.is_some());
        assert!(store.view("main").is_err());
        let err = store
            .save_change(
                "main",
                "herness",
                GoalChange::CreateRoot { goal_id: "g-root".into() },
                fields("root", GoalStatus::Active),
                Author::Owner,
                "t1",
                "root",
            )
            .unwrap_err();
        assert!(matches!(err, GoalEditError::InvalidFile(_)));
        assert_eq!(std::fs::read_to_string(&path).unwrap(), broken);
        let _ = std::fs::remove_dir_all(path.parent().unwrap());
    }

    #[test]
    fn diff_reports_statement_status_and_refs_changes() {
        let prev = GoalRevision {
            goal_id: "g".into(), revision: 1, parent_id: None,
            statement: "old".into(), done_when: "d".into(), next_step: "".into(),
            status: GoalStatus::Active, task_refs: vec![], evidence_refs: vec![],
            author: Author::Owner, at: "t1".into(), why: "first".into(),
        };
        let mut cur = prev.clone();
        cur.revision = 2;
        cur.statement = "new".into();
        cur.status = GoalStatus::Done;
        cur.evidence_refs = vec!["report.md".into()];
        cur.task_refs = vec!["T-1".into()];
        let diffs = diff_revision(Some(&prev), &cur);
        let fields: Vec<_> = diffs.iter().map(|d| d.field).collect();
        assert_eq!(fields, vec!["statement", "status", "task_refs", "evidence_refs"]);
        assert_eq!(diffs[0].old, "old");
        assert_eq!(diffs[0].new, "new");
        assert_eq!(diffs[1].new, "готова");
        assert!(diff_revision(None, &prev).is_empty());
    }
}
