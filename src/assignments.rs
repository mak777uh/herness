//! D-144 / T-361 — subtree assignments S1 (`data/assignments.json`,
//! `herness.assignments.r1`).
//!
//! This is a **permission/queue-shaping record only**: it never launches an
//! agent, never edits taskqueue/goalmap, and never claims a task. Free tasks
//! counted here are `taskqueue.state == queued` in the selected scope. Future
//! claim/lease/acceptance belongs to the T-347/D-140 path and the later
//! owner-approved slice.

use crate::goal_map::{self, Author, GoalView};
use crate::taskqueue::{self, QueueTask, TaskQueueFile, TaskState};
use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;
use std::fmt;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::SystemTime;

pub const SCHEMA: &str = "herness.assignments.r1";
pub const FILE_NAME: &str = "assignments.json";
pub const SLOTS: [&str; 2] = ["slot-1", "slot-2"];

pub fn slot_label(agent: &str) -> &str {
    match agent {
        "slot-1" => "Слот 1",
        "slot-2" => "Слот 2",
        other => other,
    }
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
#[serde(rename_all = "snake_case")]
pub enum ScopeKind {
    Goal,
    Task,
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
#[serde(rename_all = "lowercase")]
pub enum AssignmentState {
    Active,
    Paused,
    Done,
}

impl AssignmentState {
    pub fn label(self) -> &'static str {
        match self {
            AssignmentState::Active => "активно",
            AssignmentState::Paused => "на паузе",
            AssignmentState::Done => "снято",
        }
    }

    pub fn blocks_new_claims(self) -> bool {
        matches!(self, AssignmentState::Active | AssignmentState::Paused)
    }
}

/// One explicit assignment. `include_self == true` is the resolved T-361
/// semantics: the selected goal and all its descendants; a task scope covers
/// only that task id.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Assignment {
    pub id: String,
    pub scope_kind: ScopeKind,
    pub root_goal_id: String,
    #[serde(default)]
    pub task_id: Option<String>,
    pub include_self: bool,
    pub agent: String,
    pub state: AssignmentState,
    pub created_by: Author,
    pub created_at: String,
    pub updated_at: String,
    pub revision: u64,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct AssignmentsFile {
    pub schema: String,
    #[serde(default)]
    pub revision: u64,
    #[serde(default)]
    pub updated_at: String,
    pub updated_by: Author,
    #[serde(default)]
    pub assignments: Vec<Assignment>,
}

impl AssignmentsFile {
    pub fn empty() -> Self {
        Self {
            schema: SCHEMA.to_string(),
            revision: 0,
            updated_at: String::new(),
            updated_by: Author::Owner,
            assignments: Vec::new(),
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct AssignDone {
    pub assignment: Assignment,
    /// false = same-agent idempotent return of an existing covering assignment.
    pub created: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum AssignmentsError {
    InvalidFile(String),
    Io(String),
    InvalidTarget(String),
    UnknownAgent(String),
    Conflict { existing: Box<Assignment>, requested_agent: String },
    NotFound(String),
    InvalidState { id: String, state: AssignmentState, action: &'static str },
    FileChanged,
}

impl fmt::Display for AssignmentsError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            AssignmentsError::InvalidFile(message) => {
                write!(f, "assignments.json не прошёл проверку: {message}")
            }
            AssignmentsError::Io(message) => write!(f, "{message}"),
            AssignmentsError::InvalidTarget(message) => write!(f, "{message}"),
            AssignmentsError::UnknownAgent(agent) => write!(
                f,
                "{agent}: неизвестный слот/агент (доступны slot-1, slot-2)"
            ),
            AssignmentsError::Conflict { existing, requested_agent } => write!(
                f,
                "конфликт области: уже назначен {} ({}) на {}; нельзя назначить {} без явного снятия/замены",
                slot_label(&existing.agent),
                existing.state.label(),
                scope_label(existing),
                slot_label(requested_agent),
            ),
            AssignmentsError::NotFound(id) => write!(f, "{id}: назначение не найдено"),
            AssignmentsError::InvalidState { id, state, action } => write!(
                f,
                "{id}: действие «{action}» недоступно в состоянии «{}»",
                state.label()
            ),
            AssignmentsError::FileChanged => write!(
                f,
                "assignments.json изменён извне во время записи; повторите"
            ),
        }
    }
}

impl std::error::Error for AssignmentsError {}

pub fn scope_label(assignment: &Assignment) -> String {
    match assignment.scope_kind {
        ScopeKind::Task => format!(
            "задача {} (цель {})",
            assignment.task_id.as_deref().unwrap_or("?"),
            assignment.root_goal_id
        ),
        ScopeKind::Goal => format!("цель {} и всё поддерево", assignment.root_goal_id),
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

/// Strict structural validation. Target existence and overlap are checked
/// separately against current GoalView/taskqueue in the mutating methods.
pub fn validate_file(file: &AssignmentsFile) -> Result<(), String> {
    if file.schema != SCHEMA {
        return Err(format!(
            "неверная schema: ожидается {SCHEMA}, получено {}",
            file.schema
        ));
    }
    if !file.updated_at.is_empty() && !valid_at(&file.updated_at) {
        return Err("updated_at: ожидалось UTC YYYY-MM-DDTHH:MM:SSZ".to_string());
    }
    let mut ids: BTreeSet<&str> = BTreeSet::new();
    for assignment in &file.assignments {
        nonempty(&assignment.id, "assignment.id")?;
        if !ids.insert(assignment.id.as_str()) {
            return Err(format!("повторяется id назначения: {}", assignment.id));
        }
        nonempty(&assignment.root_goal_id, "root_goal_id")?;
        if !SLOTS.contains(&assignment.agent.as_str()) {
            return Err(format!(
                "назначение {}: неизвестный agent/slot {}",
                assignment.id, assignment.agent
            ));
        }
        if !assignment.include_self {
            return Err(format!(
                "назначение {}: include_self должен быть true (D-144)",
                assignment.id
            ));
        }
        match assignment.scope_kind {
            ScopeKind::Goal => {
                if assignment.task_id.is_some() {
                    return Err(format!(
                        "назначение {}: goal scope не может иметь task_id",
                        assignment.id
                    ));
                }
            }
            ScopeKind::Task => {
                match assignment.task_id.as_deref() {
                    Some(task_id) if !task_id.trim().is_empty() => {}
                    _ => {
                        return Err(format!(
                            "назначение {}: task scope требует непустой task_id",
                            assignment.id
                        ))
                    }
                }
            }
        }
        if assignment.created_by != Author::Owner {
            return Err(format!(
                "назначение {}: created_by должен быть owner",
                assignment.id
            ));
        }
        if assignment.revision == 0 {
            return Err(format!("назначение {}: revision должен быть >= 1", assignment.id));
        }
        if !valid_at(&assignment.created_at) || !valid_at(&assignment.updated_at) {
            return Err(format!(
                "назначение {}: created_at/updated_at ожидаются UTC YYYY-MM-DDTHH:MM:SSZ",
                assignment.id
            ));
        }
    }
    Ok(())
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

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum AssignmentsSync {
    Unchanged,
    Reloaded { revision: u64, count: usize, active: usize },
    Error(String),
}

/// File-backed assignments with mtime+len reload. A missing file is an honest
/// empty store; malformed files fail closed and are never silently replaced.
pub struct AssignmentsStore {
    pub path: PathBuf,
    pub file: Option<AssignmentsFile>,
    pub warning: Option<String>,
    stamp: Option<FileStamp>,
}

impl AssignmentsStore {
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

    fn reload_from_disk(&mut self) -> Result<(u64, usize, usize), String> {
        let stamp = file_stamp(&self.path);
        match fs::read_to_string(&self.path) {
            Ok(text) => {
                let parsed = match serde_json::from_str::<AssignmentsFile>(&text) {
                    Ok(file) => file,
                    Err(err) => {
                        let message = format!("assignments.json не разобран: {err}");
                        self.file = None;
                        self.warning = Some(message.clone());
                        self.stamp = stamp;
                        return Err(message);
                    }
                };
                if let Err(err) = validate_file(&parsed) {
                    let message = format!("assignments.json не прошёл проверку: {err}");
                    self.file = None;
                    self.warning = Some(message.clone());
                    self.stamp = stamp;
                    return Err(message);
                }
                let revision = parsed.revision;
                let count = parsed.assignments.len();
                let active = parsed
                    .assignments
                    .iter()
                    .filter(|a| a.state == AssignmentState::Active)
                    .count();
                self.file = Some(parsed);
                self.warning = None;
                self.stamp = stamp;
                Ok((revision, count, active))
            }
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
                self.file = Some(AssignmentsFile::empty());
                self.warning = None;
                self.stamp = None;
                Ok((0, 0, 0))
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

    pub fn sync_from_disk(&mut self) -> AssignmentsSync {
        if file_stamp(&self.path) == self.stamp {
            return AssignmentsSync::Unchanged;
        }
        match self.reload_from_disk() {
            Ok((revision, count, active)) => AssignmentsSync::Reloaded { revision, count, active },
            Err(err) => AssignmentsSync::Error(err),
        }
    }

    fn read_fresh(&self) -> Result<AssignmentsFile, AssignmentsError> {
        match fs::read_to_string(&self.path) {
            Ok(text) => {
                let parsed: AssignmentsFile = serde_json::from_str(&text)
                    .map_err(|err| AssignmentsError::InvalidFile(format!("не разобран: {err}")))?;
                validate_file(&parsed).map_err(AssignmentsError::InvalidFile)?;
                Ok(parsed)
            }
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
                Ok(AssignmentsFile::empty())
            }
            Err(err) => Err(AssignmentsError::Io(format!(
                "не прочитать {}: {err}",
                self.path.display()
            ))),
        }
    }

    fn write_atomic(
        &mut self,
        file: AssignmentsFile,
        stamp_before: Option<FileStamp>,
    ) -> Result<(), AssignmentsError> {
        validate_file(&file).map_err(AssignmentsError::InvalidFile)?;
        let serialized = serde_json::to_string_pretty(&file)
            .map_err(|err| AssignmentsError::Io(err.to_string()))?
            + "\n";
        if let Some(parent) = self.path.parent() {
            fs::create_dir_all(parent).map_err(|err| {
                AssignmentsError::Io(format!("не создать {}: {err}", parent.display()))
            })?;
        }
        let tmp = self.path.with_extension("json.tmp");
        fs::write(&tmp, serialized).map_err(|err| {
            AssignmentsError::Io(format!("не записать {}: {err}", tmp.display()))
        })?;
        if file_stamp(&self.path) != stamp_before {
            let _ = fs::remove_file(&tmp);
            return Err(AssignmentsError::FileChanged);
        }
        fs::rename(&tmp, &self.path).map_err(|err| {
            let _ = fs::remove_file(&tmp);
            AssignmentsError::Io(format!("не заменить {}: {err}", self.path.display()))
        })?;
        self.stamp = file_stamp(&self.path);
        self.warning = None;
        self.file = Some(file);
        Ok(())
    }

    pub fn assign_goal(
        &mut self,
        view: &GoalView,
        queue: &TaskQueueFile,
        root_goal_id: &str,
        agent: &str,
    ) -> Result<AssignDone, AssignmentsError> {
        if view.node(root_goal_id).is_none() {
            return Err(AssignmentsError::InvalidTarget(format!(
                "{root_goal_id}: цель не найдена в карте"
            )));
        }
        self.assign_scope(view, queue, ScopeKind::Goal, root_goal_id, None, agent)
    }

    pub fn assign_task(
        &mut self,
        view: &GoalView,
        queue: &TaskQueueFile,
        task_id: &str,
        agent: &str,
    ) -> Result<AssignDone, AssignmentsError> {
        let task = queue
            .tasks
            .iter()
            .find(|t| t.id == task_id)
            .ok_or_else(|| AssignmentsError::InvalidTarget(format!("{task_id}: задача не найдена в очереди")))?;
        self.assign_scope(view, queue, ScopeKind::Task, &task.goal_id, Some(task_id), agent)
    }

    fn assign_scope(
        &mut self,
        view: &GoalView,
        queue: &TaskQueueFile,
        scope_kind: ScopeKind,
        root_goal_id: &str,
        task_id: Option<&str>,
        agent: &str,
    ) -> Result<AssignDone, AssignmentsError> {
        if !SLOTS.contains(&agent) {
            return Err(AssignmentsError::UnknownAgent(agent.to_string()));
        }
        for _ in 0..4 {
            let stamp_before = file_stamp(&self.path);
            let mut file = self.read_fresh()?;
            let requested = Assignment {
                id: String::new(),
                scope_kind,
                root_goal_id: root_goal_id.to_string(),
                task_id: task_id.map(str::to_string),
                include_self: true,
                agent: agent.to_string(),
                state: AssignmentState::Active,
                created_by: Author::Owner,
                created_at: String::new(),
                updated_at: String::new(),
                revision: 1,
            };
            let mut covering_same: Option<Assignment> = None;
            for existing in file
                .assignments
                .iter()
                .filter(|a| a.state.blocks_new_claims())
            {
                if !overlaps(existing, &requested, view, queue) {
                    continue;
                }
                if existing.agent == agent && covers(existing, &requested, view, queue) {
                    covering_same = Some(existing.clone());
                    continue;
                }
                return Err(AssignmentsError::Conflict {
                    existing: Box::new(existing.clone()),
                    requested_agent: agent.to_string(),
                });
            }
            if let Some(existing) = covering_same {
                self.file = Some(file);
                self.warning = None;
                return Ok(AssignDone { assignment: existing, created: false });
            }
            let now = goal_map::now_utc();
            let mut id = format!("as-{}", crate::room::rand_hex(8));
            while file.assignments.iter().any(|a| a.id == id) {
                id = format!("as-{}", crate::room::rand_hex(8));
            }
            let assignment = Assignment {
                id,
                scope_kind,
                root_goal_id: root_goal_id.to_string(),
                task_id: task_id.map(str::to_string),
                include_self: true,
                agent: agent.to_string(),
                state: AssignmentState::Active,
                created_by: Author::Owner,
                created_at: now.clone(),
                updated_at: now.clone(),
                revision: 1,
            };
            file.assignments.push(assignment.clone());
            file.revision = file.revision.saturating_add(1);
            file.updated_at = now;
            file.updated_by = Author::Owner;
            self.write_atomic(file, stamp_before)?;
            return Ok(AssignDone { assignment, created: true });
        }
        Err(AssignmentsError::FileChanged)
    }

    fn change_state(
        &mut self,
        assignment_id: &str,
        action: &'static str,
        wanted_from: &[AssignmentState],
        new_state: AssignmentState,
    ) -> Result<Assignment, AssignmentsError> {
        for _ in 0..4 {
            let stamp_before = file_stamp(&self.path);
            let mut file = self.read_fresh()?;
            let position = file
                .assignments
                .iter()
                .position(|a| a.id == assignment_id)
                .ok_or_else(|| AssignmentsError::NotFound(assignment_id.to_string()))?;
            let current = file.assignments[position].state;
            if !wanted_from.contains(&current) {
                return Err(AssignmentsError::InvalidState {
                    id: assignment_id.to_string(),
                    state: current,
                    action,
                });
            }
            let now = goal_map::now_utc();
            let updated = {
                let assignment = &mut file.assignments[position];
                assignment.state = new_state;
                assignment.updated_at = now.clone();
                assignment.revision = assignment.revision.saturating_add(1);
                assignment.clone()
            };
            file.revision = file.revision.saturating_add(1);
            file.updated_at = now;
            file.updated_by = Author::Owner;
            self.write_atomic(file, stamp_before)?;
            return Ok(updated);
        }
        Err(AssignmentsError::FileChanged)
    }

    pub fn pause(&mut self, assignment_id: &str) -> Result<Assignment, AssignmentsError> {
        self.change_state(
            assignment_id,
            "пауза",
            &[AssignmentState::Active],
            AssignmentState::Paused,
        )
    }

    pub fn resume(&mut self, assignment_id: &str) -> Result<Assignment, AssignmentsError> {
        self.change_state(
            assignment_id,
            "продолжить",
            &[AssignmentState::Paused],
            AssignmentState::Active,
        )
    }

    pub fn cancel(&mut self, assignment_id: &str) -> Result<Assignment, AssignmentsError> {
        self.change_state(
            assignment_id,
            "снять",
            &[AssignmentState::Active, AssignmentState::Paused],
            AssignmentState::Done,
        )
    }
}

/// All current goal ids in the selected goal's subtree, including self.
pub fn goal_subtree_ids(view: &GoalView, root_goal_id: &str) -> BTreeSet<String> {
    let mut out = BTreeSet::new();
    if view.node(root_goal_id).is_none() {
        return out;
    }
    let mut stack = vec![root_goal_id.to_string()];
    while let Some(id) = stack.pop() {
        if !out.insert(id.clone()) {
            continue;
        }
        if let Some(node) = view.node(&id) {
            for child in &node.children {
                stack.push(child.clone());
            }
        }
    }
    out
}

/// Free = queue state `queued` (not running/active lease, waiting_owner,
/// blocked or done/accepted). A task scope covers only the exact task id.
pub fn free_task_ids(
    view: &GoalView,
    queue: &TaskQueueFile,
    root_goal_id: &str,
    task_id: Option<&str>,
) -> Vec<String> {
    let subtree = goal_subtree_ids(view, root_goal_id);
    queue
        .tasks
        .iter()
        .filter(|task| task.state == TaskState::Queued)
        .filter(|task| subtree.contains(&task.goal_id))
        .filter(|task| task_id.map(|wanted| task.id == wanted).unwrap_or(true))
        .map(|task| task.id.clone())
        .collect()
}

pub fn free_task_count(
    view: &GoalView,
    queue: &TaskQueueFile,
    root_goal_id: &str,
    task_id: Option<&str>,
) -> usize {
    free_task_ids(view, queue, root_goal_id, task_id).len()
}

pub fn free_for_assignment(view: &GoalView, queue: &TaskQueueFile, assignment: &Assignment) -> usize {
    free_task_count(
        view,
        queue,
        &assignment.root_goal_id,
        assignment.task_id.as_deref(),
    )
}

fn task_goal_id<'a>(assignment: &'a Assignment, queue: &'a TaskQueueFile) -> &'a str {
    if assignment.scope_kind == ScopeKind::Task {
        if let Some(task_id) = assignment.task_id.as_deref() {
            if let Some(task) = queue.tasks.iter().find(|t| t.id == task_id) {
                return &task.goal_id;
            }
        }
    }
    &assignment.root_goal_id
}

fn covers(
    existing: &Assignment,
    requested: &Assignment,
    view: &GoalView,
    queue: &TaskQueueFile,
) -> bool {
    match existing.scope_kind {
        ScopeKind::Task => {
            requested.scope_kind == ScopeKind::Task
                && existing.task_id == requested.task_id
        }
        ScopeKind::Goal => {
            let subtree = goal_subtree_ids(view, &existing.root_goal_id);
            match requested.scope_kind {
                ScopeKind::Goal => subtree.contains(&requested.root_goal_id),
                ScopeKind::Task => subtree.contains(task_goal_id(requested, queue)),
            }
        }
    }
}

fn overlaps(
    existing: &Assignment,
    requested: &Assignment,
    view: &GoalView,
    queue: &TaskQueueFile,
) -> bool {
    match (existing.scope_kind, requested.scope_kind) {
        (ScopeKind::Task, ScopeKind::Task) => existing.task_id == requested.task_id,
        (ScopeKind::Goal, ScopeKind::Goal) => {
            !goal_subtree_ids(view, &existing.root_goal_id)
                .is_disjoint(&goal_subtree_ids(view, &requested.root_goal_id))
        }
        (ScopeKind::Goal, ScopeKind::Task) => {
            goal_subtree_ids(view, &existing.root_goal_id)
                .contains(task_goal_id(requested, queue))
        }
        (ScopeKind::Task, ScopeKind::Goal) => {
            goal_subtree_ids(view, &requested.root_goal_id)
                .contains(task_goal_id(existing, queue))
        }
    }
}

pub fn assignment_for_goal<'a>(
    file: &'a AssignmentsFile,
    view: &GoalView,
    goal_id: &str,
) -> Option<&'a Assignment> {
    file.assignments.iter().rev().find(|assignment| {
        assignment.state.blocks_new_claims()
            && assignment.scope_kind == ScopeKind::Goal
            && goal_subtree_ids(view, &assignment.root_goal_id).contains(goal_id)
    })
}

pub fn assignment_for_task<'a>(
    file: &'a AssignmentsFile,
    view: &GoalView,
    queue: &TaskQueueFile,
    task_id: &str,
) -> Option<&'a Assignment> {
    let task = queue.tasks.iter().find(|t| t.id == task_id)?;
    file.assignments.iter().rev().find(|assignment| {
        assignment.state.blocks_new_claims()
            && match assignment.scope_kind {
                ScopeKind::Task => assignment.task_id.as_deref() == Some(task_id),
                ScopeKind::Goal => {
                    goal_subtree_ids(view, &assignment.root_goal_id).contains(&task.goal_id)
                }
            }
    })
}

/// Validate target references for all structural records (foreign/orphan
/// targets fail closed; state `done` records remain historical and are checked
/// only for structural validity). UI always calls this view before display.
pub fn unknown_targets(
    file: &AssignmentsFile,
    view: &GoalView,
    queue: &TaskQueueFile,
) -> Vec<String> {
    let mut unknown = Vec::new();
    for assignment in &file.assignments {
        if view.node(&assignment.root_goal_id).is_none() {
            unknown.push(format!("{}: root_goal_id {}", assignment.id, assignment.root_goal_id));
            continue;
        }
        if assignment.scope_kind == ScopeKind::Task {
            let Some(task_id) = assignment.task_id.as_deref() else { continue };
            match queue.tasks.iter().find(|t| t.id == task_id) {
                Some(task) if task.goal_id == assignment.root_goal_id => {}
                Some(_) => unknown.push(format!("{task_id}: задача теперь в другой цели")),
                None => unknown.push(format!("{}: task_id {task_id}", assignment.id)),
            }
        }
    }
    unknown
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::goal_map::{GoalNode, GoalRevision, GoalStatus};
    use crate::taskqueue::{QueueTask, TaskQueueFile};
    use std::collections::BTreeMap;

    fn node(id: &str, parent: Option<&str>, children: &[&str]) -> GoalNode {
        let rev = GoalRevision {
            goal_id: id.to_string(),
            revision: 1,
            parent_id: parent.map(str::to_string),
            statement: format!("goal {id}"),
            done_when: "ok".to_string(),
            next_step: String::new(),
            status: GoalStatus::Active,
            task_refs: vec![],
            evidence_refs: vec![],
            author: Author::Owner,
            at: "2026-12-19T00:00:00Z".to_string(),
            why: "test".to_string(),
        };
        GoalNode {
            current: rev.clone(),
            history: vec![rev],
            children: children.iter().map(|s| s.to_string()).collect(),
        }
    }

    fn view() -> GoalView {
        let mut nodes = BTreeMap::new();
        nodes.insert("g-1".to_string(), node("g-1", None, &["g-2", "g-3"]));
        nodes.insert("g-2".to_string(), node("g-2", Some("g-1"), &["g-4"]));
        nodes.insert("g-3".to_string(), node("g-3", Some("g-1"), &[]));
        nodes.insert("g-4".to_string(), node("g-4", Some("g-2"), &[]));
        GoalView {
            project_id: "p".to_string(),
            title: "P".to_string(),
            root_id: Some("g-1".to_string()),
            nodes,
            order: vec!["g-1".into(), "g-2".into(), "g-4".into(), "g-3".into()],
        }
    }

    fn task(id: &str, goal: &str, state: TaskState) -> QueueTask {
        QueueTask {
            id: id.to_string(),
            goal_id: goal.to_string(),
            title: format!("task {id}"),
            state,
            worker: None,
            note: if state == TaskState::Blocked { "blocked".to_string() } else { String::new() },
            updated_at: "2026-12-19T00:00:00Z".to_string(),
        }
    }

    fn queue() -> TaskQueueFile {
        TaskQueueFile {
            schema: taskqueue::SCHEMA.to_string(),
            revision: 1,
            updated_at: "2026-12-19T00:00:00Z".to_string(),
            updated_by: Author::Owner,
            tasks: vec![
                task("q-1", "g-1", TaskState::Queued),
                task("q-2", "g-2", TaskState::Queued),
                task("q-3", "g-2", TaskState::Queued),
                task("q-4", "g-4", TaskState::Queued),
                task("q-5", "g-3", TaskState::Queued),
                task("q-6", "g-1", TaskState::Running),
                task("q-7", "g-4", TaskState::WaitingOwner),
                task("q-8", "g-2", TaskState::Done),
                task("q-9", "g-3", TaskState::Blocked),
                task("q-10", "g-3", TaskState::Queued),
            ],
        }
    }

    fn temp_path(label: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "herness-assign-test-{label}-{}",
            crate::room::rand_hex(6)
        ));
        fs::create_dir_all(&dir).unwrap();
        dir.join(FILE_NAME)
    }

    #[test]
    fn t361_subtree_counts_include_self_and_only_queued_are_free() {
        let v = view();
        let q = queue();
        assert_eq!(free_task_ids(&v, &q, "g-1", None), vec!["q-1", "q-2", "q-3", "q-4", "q-5", "q-10"]);
        assert_eq!(free_task_ids(&v, &q, "g-2", None), vec!["q-2", "q-3", "q-4"]);
        assert_eq!(free_task_ids(&v, &q, "g-4", None), vec!["q-4"]);
        assert_eq!(free_task_ids(&v, &q, "g-3", None), vec!["q-5", "q-10"]);
        assert_eq!(free_task_count(&v, &q, "g-1", Some("q-2")), 1);
        assert_eq!(free_task_count(&v, &q, "g-1", Some("q-6")), 0, "running is not free");
        assert_eq!(free_task_count(&v, &q, "g-1", Some("q-9")), 0, "blocked is not free");
    }

    #[test]
    fn t361_assign_goal_idempotent_and_conflicts_are_explicit() {
        let v = view();
        let q = queue();
        let path = temp_path("conflict");
        let mut store = AssignmentsStore::load(&path);
        let first = store.assign_goal(&v, &q, "g-1", "slot-1").unwrap();
        assert!(first.created);
        assert_eq!(first.assignment.state, AssignmentState::Active);
        assert_eq!(first.assignment.root_goal_id, "g-1");
        assert!(first.assignment.include_self);
        assert_eq!(free_for_assignment(&v, &q, &first.assignment), 6);

        let again = store.assign_goal(&v, &q, "g-1", "slot-1").unwrap();
        assert!(!again.created);
        assert_eq!(again.assignment.id, first.assignment.id);
        let nested = store.assign_goal(&v, &q, "g-2", "slot-1").unwrap();
        assert!(!nested.created);
        assert_eq!(nested.assignment.id, first.assignment.id, "ancestor covers nested target; no duplicate");

        let before = fs::read_to_string(&path).unwrap();
        let err = store.assign_goal(&v, &q, "g-2", "slot-2").unwrap_err();
        match err {
            AssignmentsError::Conflict { existing, requested_agent } => {
                assert_eq!(existing.agent, "slot-1");
                assert_eq!(requested_agent, "slot-2");
            }
            other => panic!("expected conflict, got {other:?}"),
        }
        assert_eq!(fs::read_to_string(&path).unwrap(), before, "conflict must not write");
        assert_eq!(store.file.as_ref().unwrap().assignments.len(), 1);
        let _ = fs::remove_dir_all(path.parent().unwrap());
    }

    #[test]
    fn t361_task_leaf_scope_only_that_task_and_pause_cancel_conflict() {
        let v = view();
        let q = queue();
        let path = temp_path("leaf");
        let mut store = AssignmentsStore::load(&path);
        let leaf = store.assign_task(&v, &q, "q-4", "slot-2").unwrap();
        assert!(leaf.created);
        assert_eq!(leaf.assignment.scope_kind, ScopeKind::Task);
        assert_eq!(leaf.assignment.task_id.as_deref(), Some("q-4"));
        assert_eq!(leaf.assignment.root_goal_id, "g-4");
        assert_eq!(free_for_assignment(&v, &q, &leaf.assignment), 1);
        assert_eq!(
            store.assign_task(&v, &q, "q-4", "slot-2").unwrap().assignment.id,
            leaf.assignment.id
        );
        assert!(matches!(
            store.assign_task(&v, &q, "q-4", "slot-1").unwrap_err(),
            AssignmentsError::Conflict { .. }
        ));
        assert!(matches!(
            store.assign_goal(&v, &q, "g-4", "slot-1").unwrap_err(),
            AssignmentsError::Conflict { .. }
        ));

        let paused = store.pause(&leaf.assignment.id).unwrap();
        assert_eq!(paused.state, AssignmentState::Paused);
        assert_eq!(paused.revision, 2);
        assert!(matches!(
            store.assign_task(&v, &q, "q-4", "slot-1").unwrap_err(),
            AssignmentsError::Conflict { .. }
        ), "paused assignment still occupies scope; resume/cancel is explicit");
        assert!(matches!(
            store.pause(&leaf.assignment.id).unwrap_err(),
            AssignmentsError::InvalidState { .. }
        ));

        let resumed = store.resume(&leaf.assignment.id).unwrap();
        assert_eq!(resumed.state, AssignmentState::Active);
        let cancelled = store.cancel(&leaf.assignment.id).unwrap();
        assert_eq!(cancelled.state, AssignmentState::Done);
        assert!(assignment_for_task(store.file.as_ref().unwrap(), &v, &q, "q-4").is_none());
        let new = store.assign_task(&v, &q, "q-4", "slot-1").unwrap();
        assert!(new.created);
        assert_eq!(free_for_assignment(&v, &q, &new.assignment), 1);
        assert_eq!(store.file.as_ref().unwrap().assignments.len(), 2);
        let _ = fs::remove_dir_all(path.parent().unwrap());
    }

    #[test]
    fn t361_same_agent_nested_does_not_cover_parent_and_is_conflict() {
        let v = view();
        let q = queue();
        let path = temp_path("nested");
        let mut store = AssignmentsStore::load(&path);
        let child = store.assign_goal(&v, &q, "g-2", "slot-1").unwrap();
        assert!(child.created);
        let err = store.assign_goal(&v, &q, "g-1", "slot-1").unwrap_err();
        assert!(matches!(err, AssignmentsError::Conflict { .. }));
        assert_eq!(store.file.as_ref().unwrap().assignments.len(), 1);
        let _ = fs::remove_dir_all(path.parent().unwrap());
    }

    #[test]
    fn t361_badge_resolution_and_unknown_targets() {
        let v = view();
        let q = queue();
        let path = temp_path("badge");
        let mut store = AssignmentsStore::load(&path);
        assert!(unknown_targets(store.file.as_ref().unwrap(), &v, &q).is_empty());
        store.assign_goal(&v, &q, "g-2", "slot-1").unwrap();
        store.assign_task(&v, &q, "q-5", "slot-2").unwrap();
        let file = store.file.as_ref().unwrap();
        assert_eq!(assignment_for_goal(file, &v, "g-2").unwrap().agent, "slot-1");
        assert_eq!(assignment_for_goal(file, &v, "g-4").unwrap().agent, "slot-1");
        assert!(assignment_for_goal(file, &v, "g-3").is_none());
        assert_eq!(assignment_for_task(file, &v, &q, "q-4").unwrap().agent, "slot-1");
        assert_eq!(assignment_for_task(file, &v, &q, "q-5").unwrap().agent, "slot-2");
        assert!(assignment_for_task(file, &v, &q, "q-10").is_none(), "task leaf scope does not cover siblings");
        let unknown = AssignmentsFile {
            assignments: vec![Assignment {
                id: "as-bad".into(), scope_kind: ScopeKind::Task, root_goal_id: "missing".into(),
                task_id: Some("q-4".into()), include_self: true, agent: "slot-1".into(),
                state: AssignmentState::Done, created_by: Author::Owner,
                created_at: "2026-12-19T00:00:00Z".into(), updated_at: "2026-12-19T00:00:00Z".into(), revision: 1,
            }], ..AssignmentsFile::empty()
        };
        assert_eq!(unknown_targets(&unknown, &v, &q).len(), 1);
        let _ = fs::remove_dir_all(path.parent().unwrap());
    }

    #[test]
    fn t361_strict_file_sync_and_errors() {
        let v = view();
        let q = queue();
        let path = temp_path("sync");
        let mut store = AssignmentsStore::load(&path);
        assert!(store.file.as_ref().unwrap().assignments.is_empty());
        let a = store.assign_goal(&v, &q, "g-2", "slot-1").unwrap();
        let reloaded = AssignmentsStore::load(&path);
        assert_eq!(reloaded.file.as_ref().unwrap().assignments.len(), 1);
        assert_eq!(reloaded.file.as_ref().unwrap().revision, 1);
        assert_eq!(store.sync_from_disk(), AssignmentsSync::Unchanged);

        // Invalid external file fails closed (file becomes None, warning set).
        fs::write(&path, "{bad json").unwrap();
        assert!(matches!(store.sync_from_disk(), AssignmentsSync::Error(_)));
        assert!(store.file.is_none());
        assert!(store.warning.as_ref().unwrap().contains("assignments.json"));
        assert!(matches!(store.assign_goal(&v, &q, "g-2", "slot-1").unwrap_err(), AssignmentsError::InvalidFile(_)));

        // Unknown field under deny_unknown_fields is rejected.
        let bad = r#"{"schema":"herness.assignments.r1","revision":0,"updated_at":"","updated_by":"owner","assignments":[{"id":"a","scope_kind":"goal","root_goal_id":"g-1","include_self":true,"agent":"slot-1","state":"active","created_by":"owner","created_at":"2026-12-19T00:00:00Z","updated_at":"2026-12-19T00:00:00Z","revision":1,"surprise":1}]}"#;
        assert!(serde_json::from_str::<AssignmentsFile>(bad).is_err());
        assert!(matches!(store.assign_goal(&v, &q, "g-x", "slot-1").unwrap_err(), AssignmentsError::InvalidTarget(_)));
        assert!(matches!(store.assign_goal(&v, &q, "g-1", "slot-9").unwrap_err(), AssignmentsError::UnknownAgent(_)));
        let _ = fs::remove_dir_all(path.parent().unwrap());
        let _ = a;
    }
}
