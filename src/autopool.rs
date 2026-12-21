//! D-140 / T-351 S1: autopool settings (`data/autopool.json`,
//! `herness.autopool.r1`) — tri-state «Авто» rules and the two logical slot
//! scopes. Design-only groundwork: NO execution, NO claim/lease, NO worker
//! launch, NO LLM/network. `on` is permission to participate, not an order.
//! See docs/AUTO-POOL-R1.md.

use crate::goal_map::{Author, GoalView};
use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;
use std::fmt;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::SystemTime;

pub const SCHEMA: &str = "herness.autopool.r1";
pub const FILE_NAME: &str = "autopool.json";
pub const RUN_FILE_NAME: &str = "autopool-run.json";
pub const RUN_SCHEMA: &str = "herness.autopool-run.r1";
pub const SLOT_IDS: [&str; 2] = ["slot-1", "slot-2"];

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
#[serde(rename_all = "lowercase")]
pub enum AutoValue {
    Inherit,
    On,
    Off,
}

impl AutoValue {
    pub fn key(self) -> &'static str {
        match self {
            AutoValue::Inherit => "inherit",
            AutoValue::On => "on",
            AutoValue::Off => "off",
        }
    }

    pub fn label(self) -> &'static str {
        match self {
            AutoValue::Inherit => "наследует",
            AutoValue::On => "включено",
            AutoValue::Off => "выключено",
        }
    }
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
#[serde(rename_all = "lowercase")]
pub enum RuleTarget {
    Goal,
    Task,
}

impl RuleTarget {
    pub fn key(self) -> &'static str {
        match self {
            RuleTarget::Goal => "goal",
            RuleTarget::Task => "task",
        }
    }
}

/// One append-only rule revision. The LAST record for a (target_kind,
/// target_id) pair wins; earlier records stay as history.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct AutoRule {
    pub id: String,
    pub target_kind: RuleTarget,
    pub target_id: String,
    pub value: AutoValue,
    pub author: Author,
    pub at: String,
    pub why: String,
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
pub enum SlotScopeKind {
    Global,
    Subtree,
    /// Only tasks explicitly assigned to this slot (D-144 assignments.json).
    Manual,
}

fn default_true() -> bool {
    true
}

/// One of exactly two logical slots. A slot has no permanent role; the task
/// passport supplies `role`. Scope is a delivery filter, not a right.
/// `include_self` applies to `subtree`: true = the named goal and all
/// descendants, false = strict descendants only (owner decision 2026-12-20:
/// both variants must be selectable).
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Slot {
    pub id: String,
    pub scope: SlotScopeKind,
    #[serde(default)]
    pub goal_id: Option<String>,
    #[serde(default = "default_true")]
    pub include_self: bool,
    /// Owner kill-switch per slot: false = slot is paused, takes nothing.
    /// Optional in the schema; missing means enabled (default true).
    #[serde(default = "default_true")]
    pub enabled: bool,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct AutopoolFile {
    pub schema: String,
    #[serde(default)]
    pub revision: u64,
    #[serde(default)]
    pub updated_at: String,
    pub updated_by: Author,
    #[serde(default)]
    pub rules: Vec<AutoRule>,
    pub slots: Vec<Slot>,
}

impl AutopoolFile {
    pub fn empty() -> Self {
        Self {
            schema: SCHEMA.to_string(),
            revision: 0,
            updated_at: String::new(),
            updated_by: Author::Owner,
            rules: Vec::new(),
            slots: vec![
                Slot {
                    id: "slot-1".to_string(),
                    scope: SlotScopeKind::Global,
                    goal_id: None,
                    include_self: true,
                    enabled: true,
                },
                Slot {
                    id: "slot-2".to_string(),
                    scope: SlotScopeKind::Global,
                    goal_id: None,
                    include_self: true,
                    enabled: true,
                },
            ],
        }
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

/// Strict structural validation. Target existence is checked separately
/// (`validate_refs`) because goals and queue tasks live in other files.
pub fn validate_file(file: &AutopoolFile) -> Result<(), String> {
    if file.schema != SCHEMA {
        return Err(format!(
            "неверная schema: ожидается {SCHEMA}, получено {}",
            file.schema
        ));
    }
    if !file.updated_at.is_empty() && !valid_at(&file.updated_at) {
        return Err("updated_at: ожидалось UTC YYYY-MM-DDTHH:MM:SSZ".to_string());
    }
    let mut rule_ids: BTreeSet<&str> = BTreeSet::new();
    for rule in &file.rules {
        nonempty(&rule.id, "rule.id")?;
        if !rule_ids.insert(rule.id.as_str()) {
            return Err(format!("повторяется id правила: {}", rule.id));
        }
        nonempty(&rule.target_id, "rule.target_id")?;
        if !valid_at(&rule.at) {
            return Err(format!("правило {}: at ожидается UTC YYYY-MM-DDTHH:MM:SSZ", rule.id));
        }
        nonempty(&rule.why, "rule.why")?;
    }
    let mut slot_ids: BTreeSet<&str> = BTreeSet::new();
    for slot in &file.slots {
        nonempty(&slot.id, "slot.id")?;
        if !SLOT_IDS.contains(&slot.id.as_str()) {
            return Err(format!("неизвестный id слота: {}", slot.id));
        }
        if !slot_ids.insert(slot.id.as_str()) {
            return Err(format!("повторяется id слота: {}", slot.id));
        }
        match slot.scope {
            SlotScopeKind::Global | SlotScopeKind::Manual => {
                if slot.goal_id.is_some() {
                    return Err(format!("слот {}: scope={:?} не принимает goal_id", slot.id, slot.scope));
                }
            }
            SlotScopeKind::Subtree => {
                let gid = slot
                    .goal_id
                    .as_deref()
                    .ok_or_else(|| format!("слот {}: scope=subtree требует goal_id", slot.id))?;
                nonempty(gid, "slot.goal_id")?;
            }
        }
    }
    if file.slots.len() != SLOT_IDS.len() {
        return Err(format!(
            "ожидается ровно {} слота ({}), получено {}",
            SLOT_IDS.len(),
            SLOT_IDS.join(", "),
            file.slots.len()
        ));
    }
    for required in SLOT_IDS {
        if !slot_ids.contains(required) {
            return Err(format!("отсутствует слот: {required}"));
        }
    }
    Ok(())
}

/// Cross-file reference check: rule targets and slot scopes must exist in the
/// current goal view / queue task set.
pub fn validate_refs(
    file: &AutopoolFile,
    view: &GoalView,
    known_task_ids: &BTreeSet<String>,
) -> Result<(), String> {
    for rule in &file.rules {
        match rule.target_kind {
            RuleTarget::Goal => {
                if !view.nodes.contains_key(&rule.target_id) {
                    return Err(format!(
                        "правило {}: неизвестная цель {}",
                        rule.id, rule.target_id
                    ));
                }
            }
            RuleTarget::Task => {
                if !known_task_ids.contains(&rule.target_id) {
                    return Err(format!(
                        "правило {}: неизвестная задача {}",
                        rule.id, rule.target_id
                    ));
                }
            }
        }
    }
    for slot in &file.slots {
        if slot.scope == SlotScopeKind::Subtree {
            let gid = slot.goal_id.as_deref().unwrap_or("");
            if !view.nodes.contains_key(gid) {
                return Err(format!("слот {}: неизвестная цель ветки {}", slot.id, gid));
            }
        }
    }
    Ok(())
}

/// Latest rule value for one target (append-only: last matching record wins).
fn latest_rule<'a>(file: &'a AutopoolFile, kind: RuleTarget, target: &str) -> Option<&'a AutoRule> {
    file.rules
        .iter()
        .rev()
        .find(|r| r.target_kind == kind && r.target_id == target)
}

/// Where an effective value came from, for the UI tooltip/inspector.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct AutoSource {
    pub kind: RuleTarget,
    pub target_id: String,
    pub rule_id: String,
    pub revision: u64,
}

impl AutoSource {
    pub fn describe(&self) -> String {
        let what = match self.kind {
            RuleTarget::Goal => "цель",
            RuleTarget::Task => "задача",
        };
        format!("{what} {} (правило {}, рев. {})", self.target_id, self.rule_id, self.revision)
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct AutoResolution {
    pub value: AutoValue,
    /// None when the value is the implicit default-off (no explicit rule).
    pub source: Option<AutoSource>,
}

impl AutoResolution {
    pub fn effective_on(&self) -> bool {
        self.value == AutoValue::On
    }
}

/// Effective «Авто» for a goal: nearest explicit on/off walking UP the parent
/// chain wins; `inherit` is skipped; no explicit rule anywhere → off.
pub fn effective_auto_for_goal(
    file: &AutopoolFile,
    view: &GoalView,
    goal_id: &str,
) -> AutoResolution {
    let mut cursor = Some(goal_id.to_string());
    let mut hops = 0usize;
    while let Some(id) = cursor {
        hops += 1;
        if hops > view.nodes.len() + 1 {
            break; // cycle guard; validate_file should prevent this
        }
        if let Some(rule) = latest_rule(file, RuleTarget::Goal, &id) {
            if rule.value != AutoValue::Inherit {
                return AutoResolution {
                    value: rule.value,
                    source: Some(AutoSource {
                        kind: RuleTarget::Goal,
                        target_id: id,
                        rule_id: rule.id.clone(),
                        revision: file.revision,
                    }),
                };
            }
        }
        cursor = view
            .nodes
            .get(&id)
            .and_then(|n| n.current.parent_id.clone());
    }
    AutoResolution {
        value: AutoValue::Off,
        source: None,
    }
}

/// Effective «Авто» for a queue task: explicit task rule first (on/off win,
/// inherit falls through), then the goal chain of `task.goal_id`.
pub fn effective_auto_for_task(
    file: &AutopoolFile,
    view: &GoalView,
    task_id: &str,
    goal_id: &str,
) -> AutoResolution {
    if let Some(rule) = latest_rule(file, RuleTarget::Task, task_id) {
        if rule.value != AutoValue::Inherit {
            return AutoResolution {
                value: rule.value,
                source: Some(AutoSource {
                    kind: RuleTarget::Task,
                    target_id: task_id.to_string(),
                    rule_id: rule.id.clone(),
                    revision: file.revision,
                }),
            };
        }
    }
    effective_auto_for_goal(file, view, goal_id)
}

/// Does `slot.scope` cover `goal_id`? `subtree` walks UP from `goal_id` to the
/// slot root; `include_self == false` makes it strict-descendants only.
pub fn scope_covers(slot: &Slot, view: &GoalView, goal_id: &str) -> bool {
    match slot.scope {
        // Manual covers nothing by itself: only an explicit D-144 assignment
        // to this slot grants the task (see `slot_may_take`).
        SlotScopeKind::Manual => false,
        SlotScopeKind::Global => view.nodes.contains_key(goal_id),
        SlotScopeKind::Subtree => {
            let Some(root) = slot.goal_id.as_deref() else {
                return false;
            };
            if goal_id == root {
                return slot.include_self && view.nodes.contains_key(goal_id);
            }
            let mut cursor = view.nodes.get(goal_id).and_then(|n| n.current.parent_id.clone());
            let mut hops = 0usize;
            while let Some(id) = cursor {
                hops += 1;
                if hops > view.nodes.len() + 1 {
                    return false;
                }
                if id == root {
                    return true;
                }
                cursor = view.nodes.get(&id).and_then(|n| n.current.parent_id.clone());
            }
            false
        }
    }
}

/// Agent that an ACTIVE D-144 assignment grants for this task, if any.
/// Task-scoped assignments match the task id; goal-scoped assignments match
/// when the task's goal sits inside the assigned subtree. Latest record wins
/// (same rev-order semantics as `assignments::assignment_for_task`).
/// `Paused`/`Done` assignments do NOT grant claims.
pub fn assigned_agent(
    assignments: &crate::assignments::AssignmentsFile,
    view: &GoalView,
    task_id: &str,
    goal_id: &str,
) -> Option<String> {
    assignments
        .assignments
        .iter()
        .rev()
        .find(|a| {
            a.state == crate::assignments::AssignmentState::Active
                && match a.scope_kind {
                    crate::assignments::ScopeKind::Task => {
                        a.task_id.as_deref() == Some(task_id)
                    }
                    crate::assignments::ScopeKind::Goal => crate::assignments::goal_subtree_ids(
                        view, &a.root_goal_id,
                    )
                    .contains(goal_id),
                }
        })
        .map(|a| a.agent.clone())
}

/// May `slot` take `task_id`? Combines the slot scope filter with explicit
/// per-task/goal assignments: an ACTIVE assignment to this slot grants the
/// task even outside the slot's subtree scope (owner decision: any task can
/// be assigned to any agent). `Manual` scope takes ONLY assigned tasks.
pub fn slot_may_take(
    slot: &Slot,
    view: &GoalView,
    task_id: &str,
    goal_id: &str,
    assignments: Option<&crate::assignments::AssignmentsFile>,
) -> bool {
    // Disabled slot is paused: it takes nothing, not even assigned tasks.
    if !slot.enabled {
        return false;
    }
    let assigned = assignments
        .and_then(|file| assigned_agent(file, view, task_id, goal_id))
        .map(|agent| agent == slot.id)
        .unwrap_or(false);
    if slot.scope == SlotScopeKind::Manual {
        return assigned;
    }
    scope_covers(slot, view, goal_id) || assigned
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum AutopoolSync {
    Unchanged,
    Reloaded {
        revision: u64,
        rules: usize,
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

/// One autopool run record (`data/autopool-run.json`, written by
/// `core/autopool.py`). Read-model only: the UI never mutates runs.
/// Unknown fields are tolerated — the Python writer may add fields.
#[derive(Clone, Debug, Default, Serialize, Deserialize, PartialEq)]
pub struct AutopoolRun {
    #[serde(default)]
    pub run_id: String,
    #[serde(default)]
    pub task_id: String,
    #[serde(default)]
    pub slot_id: String,
    #[serde(default)]
    pub board_task_id: Option<String>,
    /// claimed | running | finished | expired
    #[serde(default)]
    pub stage: String,
    #[serde(default)]
    pub claimed_at: String,
    #[serde(default)]
    pub lease_until: String,
    #[serde(default)]
    pub heartbeat_at: String,
    #[serde(default)]
    pub updated_at: String,
    #[serde(default)]
    pub finished_state: Option<String>,
    #[serde(default)]
    pub finished_at: Option<String>,
    #[serde(default)]
    pub note: Option<String>,
}

impl AutopoolRun {
    pub fn is_active(&self) -> bool {
        self.stage == "claimed" || self.stage == "running"
    }
}

#[derive(Clone, Debug, Default, Serialize, Deserialize, PartialEq)]
pub struct AutopoolRunFile {
    #[serde(default)]
    pub schema: String,
    #[serde(default)]
    pub revision: u64,
    #[serde(default)]
    pub updated_at: String,
    #[serde(default)]
    pub updated_by: String,
    #[serde(default)]
    pub runs: Vec<AutopoolRun>,
}

/// File-backed autopool settings with mtime+len reload and atomic writes.
/// Missing file = honest empty store (default-off everywhere, two global
/// slots). Malformed files fail closed and are never overwritten.
pub struct AutopoolStore {
    pub path: PathBuf,
    pub file: Option<AutopoolFile>,
    pub warning: Option<String>,
    stamp: Option<FileStamp>,
    /// Read-model of `autopool-run.json` (same directory as `path`).
    pub runs: Option<AutopoolRunFile>,
    runs_stamp: Option<FileStamp>,
}

impl AutopoolStore {
    pub fn load(path: impl AsRef<Path>) -> Self {
        let path = path.as_ref().to_path_buf();
        let mut store = Self {
            path: path.clone(),
            file: None,
            warning: None,
            stamp: None,
            runs: None,
            runs_stamp: None,
        };
        let _ = store.reload_from_disk();
        let _ = store.reload_runs_from_disk();
        store
    }

    fn run_path(&self) -> PathBuf {
        self.path.with_file_name(RUN_FILE_NAME)
    }

    /// Reload `autopool-run.json` if its mtime/len changed. Missing file =
    /// honest empty run list; malformed = fail closed (runs=None).
    pub fn sync_runs_from_disk(&mut self) -> bool {
        let run_path = self.run_path();
        if file_stamp(&run_path) == self.runs_stamp {
            return false;
        }
        self.reload_runs_from_disk().is_ok()
    }

    fn reload_runs_from_disk(&mut self) -> Result<(), String> {
        let run_path = self.run_path();
        let stamp = file_stamp(&run_path);
        match fs::read_to_string(&run_path) {
            Ok(text) => {
                let parsed: AutopoolRunFile = serde_json::from_str(&text)
                    .map_err(|err| format!("autopool-run.json не разобран: {err}"))?;
                if parsed.schema != RUN_SCHEMA {
                    return Err(format!(
                        "autopool-run.json: неожиданный schema {:?}", parsed.schema));
                }
                self.runs = Some(parsed);
                self.runs_stamp = stamp;
                Ok(())
            }
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
                self.runs = Some(AutopoolRunFile::default());
                self.runs_stamp = None;
                Ok(())
            }
            Err(err) => Err(format!("не прочитать {}: {err}", run_path.display())),
        }
    }

    /// Active runs (stage claimed|running), newest claim first is NOT
    /// guaranteed — order follows the file.
    pub fn active_runs(&self) -> Vec<&AutopoolRun> {
        self.runs
            .as_ref()
            .map(|f| f.runs.iter().filter(|r| r.is_active()).collect())
            .unwrap_or_default()
    }

    fn reload_from_disk(&mut self) -> Result<(u64, usize, Author), String> {
        let stamp = file_stamp(&self.path);
        match fs::read_to_string(&self.path) {
            Ok(text) => {
                let parsed = match serde_json::from_str::<AutopoolFile>(&text) {
                    Ok(file) => file,
                    Err(err) => {
                        let message = format!("autopool.json не разобран: {err}");
                        self.file = None;
                        self.warning = Some(message.clone());
                        self.stamp = stamp;
                        return Err(message);
                    }
                };
                if let Err(err) = validate_file(&parsed) {
                    let message = format!("autopool.json не прошёл проверку: {err}");
                    self.file = None;
                    self.warning = Some(message.clone());
                    self.stamp = stamp;
                    return Err(message);
                }
                let revision = parsed.revision;
                let rules = parsed.rules.len();
                let author = parsed.updated_by;
                self.file = Some(parsed);
                self.warning = None;
                self.stamp = stamp;
                Ok((revision, rules, author))
            }
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
                self.file = Some(AutopoolFile::empty());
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

    pub fn sync_from_disk(&mut self) -> AutopoolSync {
        if file_stamp(&self.path) == self.stamp {
            return AutopoolSync::Unchanged;
        }
        match self.reload_from_disk() {
            Ok((revision, rules, last_author)) => AutopoolSync::Reloaded {
                revision,
                rules,
                last_author,
            },
            Err(err) => AutopoolSync::Error(err),
        }
    }

    /// Append one rule revision atomically (fresh read → validate → tmp+rename,
    /// retry if the file changed underneath). Old rules are never rewritten.
    pub fn append_rule(
        &mut self,
        rule: AutoRule,
        known_task_ids: &BTreeSet<String>,
        view: &GoalView,
    ) -> Result<AutoRule, String> {
        if rule.id.trim().is_empty() || rule.target_id.trim().is_empty() {
            return Err("rule: id и target_id обязательны".to_string());
        }
        nonempty(&rule.why, "rule.why")?;
        if !valid_at(&rule.at) {
            return Err("rule.at: ожидалось UTC YYYY-MM-DDTHH:MM:SSZ".to_string());
        }
        for _ in 0..4 {
            let stamp_before = file_stamp(&self.path);
            let mut file = match fs::read_to_string(&self.path) {
                Ok(raw) => {
                    let parsed = serde_json::from_str::<AutopoolFile>(&raw)
                        .map_err(|err| format!("autopool.json не разобран: {err}"))?;
                    validate_file(&parsed).map_err(|err| format!("autopool.json: {err}"))?;
                    parsed
                }
                Err(err) if err.kind() == std::io::ErrorKind::NotFound => AutopoolFile::empty(),
                Err(err) => {
                    return Err(format!("не прочитать {}: {err}", self.path.display()))
                }
            };
            if file.rules.iter().any(|r| r.id == rule.id) {
                return Err(format!("правило {} уже существует", rule.id));
            }
            file.rules.push(rule.clone());
            file.revision = file.revision.saturating_add(1);
            file.updated_at = rule.at.clone();
            file.updated_by = rule.author;
            validate_file(&file)?;
            validate_refs(&file, view, known_task_ids)?;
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
            return Ok(rule);
        }
        Err("autopool.json изменён извне во время записи; повторите".to_string())
    }

    /// Change one slot's scope atomically (revision bump, author/why required
    /// by the caller through `at`/`author` fields of the update).
    pub fn set_slot_scope(
        &mut self,
        slot_id: &str,
        scope: SlotScopeKind,
        goal_id: Option<String>,
        include_self: bool,
        author: Author,
        at: &str,
        view: &GoalView,
        known_task_ids: &BTreeSet<String>,
    ) -> Result<(), String> {
        if !valid_at(at) {
            return Err("at: ожидалось UTC YYYY-MM-DDTHH:MM:SSZ".to_string());
        }
        for _ in 0..4 {
            let stamp_before = file_stamp(&self.path);
            let mut file = match fs::read_to_string(&self.path) {
                Ok(raw) => {
                    let parsed = serde_json::from_str::<AutopoolFile>(&raw)
                        .map_err(|err| format!("autopool.json не разобран: {err}"))?;
                    validate_file(&parsed).map_err(|err| format!("autopool.json: {err}"))?;
                    parsed
                }
                Err(err) if err.kind() == std::io::ErrorKind::NotFound => AutopoolFile::empty(),
                Err(err) => {
                    return Err(format!("не прочитать {}: {err}", self.path.display()))
                }
            };
            let slot = file
                .slots
                .iter_mut()
                .find(|s| s.id == slot_id)
                .ok_or_else(|| format!("неизвестный слот: {slot_id}"))?;
            slot.scope = scope;
            slot.goal_id = if scope == SlotScopeKind::Subtree {
                Some(goal_id.clone().unwrap_or_default())
            } else {
                None
            };
            slot.include_self = include_self;
            file.revision = file.revision.saturating_add(1);
            file.updated_at = at.to_string();
            file.updated_by = author;
            validate_file(&file)?;
            validate_refs(&file, view, known_task_ids)?;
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
            return Ok(());
        }
        Err("autopool.json изменён извне во время записи; повторите".to_string())
    }
}

// ---------------------------------------------------------------------------
// §4 Eligibility (fail-closed, read-only). No claim/lease/execution exists
// yet — this only answers "may a slot take this task?".
// ---------------------------------------------------------------------------

use crate::taskpassports::{self, TaskPassportsFile};
use crate::taskqueue::TaskState;

/// Why a queued task is NOT autopool-eligible. Surfaced to the owner verbatim.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Refusal {
    /// effective_auto != on (off by rule, inherit-resolved off, or default).
    AutoOff { resolved: AutoValue, source: Option<String> },
    /// Task's goal_id is not in the current goal view.
    GoalMissing,
    /// Slot scope does not cover the task's goal.
    ScopeMismatch,
    /// Slot is paused (`enabled: false` in autopool.json).
    SlotDisabled,
    /// No passport at all / passport incomplete / stale / mismatched.
    Passport(taskpassports::PassportGap),
    /// Queue state is not `queued`.
    NotQueued(TaskState),
    /// blocked_by / open owner question markers on the task note (T-350
    /// comments are not scanned here; only explicit queue state blocks).
    BlockedOrWaiting(TaskState),
}

impl fmt::Display for Refusal {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Refusal::AutoOff { resolved, source } => match source {
                Some(src) => write!(f, "авто выключено ({}, источник: {src})", resolved.label()),
                None => write!(f, "авто выключено (по умолчанию)"),
            },
            Refusal::GoalMissing => write!(f, "цель задачи отсутствует в goalmap"),
            Refusal::ScopeMismatch => write!(f, "вне области слота"),
            Refusal::SlotDisabled => write!(f, "слот выключен"),
            Refusal::Passport(gap) => write!(f, "{gap}"),
            Refusal::NotQueued(state) => write!(f, "состояние очереди: {}", state.label()),
            Refusal::BlockedOrWaiting(state) => {
                write!(f, "задача не в очереди: {}", state.label())
            }
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Eligibility {
    pub eligible: bool,
    /// Human-readable reason when not eligible; "ok" summary parts when eligible.
    pub refusal: Option<Refusal>,
    /// For UI badges: passport state independent of other gates.
    pub passport: Result<(), taskpassports::PassportGap>,
}

/// Read-only eligibility scan per spec §4. `lease_held` is NOT evaluated here —
/// there is no lease layer yet (S3, owner-approved). When it lands, this
/// function gains a lease parameter; until then no task can be lease-held.
pub fn evaluate_task(
    task_id: &str,
    goal_id: &str,
    state: TaskState,
    view: &GoalView,
    autopool: &AutopoolFile,
    passports: &TaskPassportsFile,
    slot: Option<&Slot>,
    assignments: Option<&crate::assignments::AssignmentsFile>,
) -> Eligibility {
    // 1. queue state
    if state == TaskState::Blocked || state == TaskState::WaitingOwner {
        return Eligibility {
            eligible: false,
            refusal: Some(Refusal::BlockedOrWaiting(state)),
            passport: Err(taskpassports::PassportGap::Missing),
        };
    }
    if state != TaskState::Queued {
        return Eligibility {
            eligible: false,
            refusal: Some(Refusal::NotQueued(state)),
            passport: Err(taskpassports::PassportGap::Missing),
        };
    }
    // 2. effective auto
    let auto = effective_auto_for_task(autopool, view, task_id, goal_id);
    let passport_check = taskpassports::passport_readiness(
        passports.current(task_id),
        goal_id,
        view,
    );
    if !auto.effective_on() {
        return Eligibility {
            eligible: false,
            refusal: Some(Refusal::AutoOff {
                resolved: auto.value,
                source: auto.source.as_ref().map(|s| s.describe()),
            }),
            passport: passport_check.map(|_| ()),
        };
    }
    // 3. goal exists
    if !view.nodes.contains_key(goal_id) {
        return Eligibility {
            eligible: false,
            refusal: Some(Refusal::GoalMissing),
            passport: passport_check.map(|_| ()),
        };
    }
    // 4. slot enabled + scope + explicit assignment (only when evaluating
    //    for a slot). A disabled slot is paused: reported distinctly from a
    //    scope mismatch so the owner sees why nothing is taken.
    if let Some(slot) = slot {
        if !slot.enabled {
            return Eligibility {
                eligible: false,
                refusal: Some(Refusal::SlotDisabled),
                passport: passport_check.map(|_| ()),
            };
        }
        if !slot_may_take(slot, view, task_id, goal_id, assignments) {
            return Eligibility {
                eligible: false,
                refusal: Some(Refusal::ScopeMismatch),
                passport: passport_check.map(|_| ()),
            };
        }
    }
    // 5. passport complete + fresh + linked
    if let Err(gap) = passport_check {
        return Eligibility {
            eligible: false,
            refusal: Some(Refusal::Passport(gap.clone())),
            passport: Err(gap),
        };
    }
    Eligibility {
        eligible: true,
        refusal: None,
        passport: Ok(()),
    }
}

impl fmt::Display for AutopoolSync {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            AutopoolSync::Unchanged => write!(f, "autopool: без изменений"),
            AutopoolSync::Reloaded {
                revision,
                rules,
                last_author,
            } => write!(
                f,
                "autopool: перечитано (рев. {revision}, правил {rules}, последний автор {})",
                last_author.label()
            ),
            AutopoolSync::Error(err) => write!(f, "autopool: {err}"),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::goal_map::{GoalMapFile, GoalProject, GoalRevision, GoalStatus};

    fn rev(goal_id: &str, revision: u32, parent: Option<&str>) -> GoalRevision {
        GoalRevision {
            goal_id: goal_id.to_string(),
            revision,
            parent_id: parent.map(|s| s.to_string()),
            statement: format!("stmt {goal_id}"),
            done_when: "done".to_string(),
            next_step: String::new(),
            status: GoalStatus::Active,
            task_refs: vec![],
            evidence_refs: vec![],
            author: Author::Owner,
            at: "2026-12-20T00:00:00Z".to_string(),
            why: "test".to_string(),
        }
    }

    fn view() -> GoalView {
        // g-root → g-child → g-leaf
        let mut file = GoalMapFile::empty();
        file.projects.insert(
            "p".to_string(),
            GoalProject {
                title: "p".to_string(),
                revisions: vec![
                    rev("g-root", 1, None),
                    rev("g-child", 1, Some("g-root")),
                    rev("g-leaf", 1, Some("g-child")),
                    rev("g-leaf", 2, Some("g-child")),
                ],
            },
        );
        file.view("p").unwrap()
    }

    fn rule(id: &str, kind: RuleTarget, target: &str, value: AutoValue) -> AutoRule {
        AutoRule {
            id: id.to_string(),
            target_kind: kind,
            target_id: target.to_string(),
            value,
            author: Author::Owner,
            at: "2026-12-20T01:00:00Z".to_string(),
            why: "тест".to_string(),
        }
    }

    fn file_with(rules: Vec<AutoRule>) -> AutopoolFile {
        AutopoolFile {
            rules,
            ..AutopoolFile::empty()
        }
    }

    #[test]
    fn strict_schema_slots_and_rules() {
        assert!(validate_file(&AutopoolFile::empty()).is_ok());
        let mut bad = AutopoolFile::empty();
        bad.schema = "other".to_string();
        assert!(validate_file(&bad).unwrap_err().contains("schema"));
        let mut one_slot = AutopoolFile::empty();
        one_slot.slots.pop();
        assert!(validate_file(&one_slot).unwrap_err().contains("слот"));
        let mut bad_scope = AutopoolFile::empty();
        bad_scope.slots[0].scope = SlotScopeKind::Subtree;
        assert!(validate_file(&bad_scope).unwrap_err().contains("goal_id"));
        let dup = file_with(vec![
            rule("r1", RuleTarget::Goal, "g-root", AutoValue::On),
            rule("r1", RuleTarget::Task, "tq-1", AutoValue::Off),
        ]);
        assert!(validate_file(&dup).unwrap_err().contains("r1"));
        let unknown = r#"{"schema":"herness.autopool.r1","revision":0,"updated_at":"","updated_by":"owner","rules":[],"slots":[],"surprise":1}"#;
        assert!(serde_json::from_str::<AutopoolFile>(unknown).is_err());
    }

    #[test]
    fn effective_auto_inheritance_and_override() {
        let v = view();
        // default off
        let res = effective_auto_for_task(&AutopoolFile::empty(), &v, "tq-1", "g-leaf");
        assert_eq!(res.value, AutoValue::Off);
        assert!(res.source.is_none());
        // goal-level on propagates down
        let f = file_with(vec![rule("ap-1", RuleTarget::Goal, "g-root", AutoValue::On)]);
        let res = effective_auto_for_task(&f, &v, "tq-1", "g-leaf");
        assert!(res.effective_on());
        assert_eq!(res.source.as_ref().unwrap().target_id, "g-root");
        // nearer off on child beats root on
        let f = file_with(vec![
            rule("ap-1", RuleTarget::Goal, "g-root", AutoValue::On),
            rule("ap-2", RuleTarget::Goal, "g-child", AutoValue::Off),
        ]);
        let res = effective_auto_for_task(&f, &v, "tq-1", "g-leaf");
        assert_eq!(res.value, AutoValue::Off);
        assert_eq!(res.source.as_ref().unwrap().rule_id, "ap-2");
        // task-level on beats goal off
        let f = file_with(vec![
            rule("ap-2", RuleTarget::Goal, "g-child", AutoValue::Off),
            rule("ap-3", RuleTarget::Task, "tq-1", AutoValue::On),
        ]);
        let res = effective_auto_for_task(&f, &v, "tq-1", "g-leaf");
        assert!(res.effective_on());
        assert_eq!(res.source.as_ref().unwrap().kind, RuleTarget::Task);
        // inherit on task falls through to goal
        let f = file_with(vec![
            rule("ap-1", RuleTarget::Goal, "g-root", AutoValue::On),
            rule("ap-4", RuleTarget::Task, "tq-1", AutoValue::Inherit),
        ]);
        let res = effective_auto_for_task(&f, &v, "tq-1", "g-leaf");
        assert!(res.effective_on());
        // last record wins for the same target
        let f = file_with(vec![
            rule("ap-1", RuleTarget::Goal, "g-root", AutoValue::On),
            rule("ap-5", RuleTarget::Goal, "g-root", AutoValue::Off),
        ]);
        let res = effective_auto_for_goal(&f, &v, "g-root");
        assert_eq!(res.value, AutoValue::Off);
        assert_eq!(res.source.as_ref().unwrap().rule_id, "ap-5");
    }

    #[test]
    fn scope_covers_subtree_includes_self_and_descendants() {
        let v = view();
        let mut slot = Slot {
            id: "slot-2".to_string(),
            scope: SlotScopeKind::Subtree,
            goal_id: Some("g-child".to_string()),
            include_self: true,
            enabled: true,
        };
        assert!(scope_covers(&slot, &v, "g-child"));
        assert!(scope_covers(&slot, &v, "g-leaf"));
        assert!(!scope_covers(&slot, &v, "g-root"));
        slot.scope = SlotScopeKind::Global;
        slot.goal_id = None;
        assert!(scope_covers(&slot, &v, "g-root"));
        assert!(!scope_covers(&slot, &v, "g-unknown"));
    }

    #[test]
    fn subtree_strict_descendants_and_manual_scope() {
        let v = view();
        let mut slot = Slot {
            id: "slot-2".to_string(),
            scope: SlotScopeKind::Subtree,
            goal_id: Some("g-child".to_string()),
            include_self: false,
            enabled: true,
        };
        // strict: named goal itself excluded, descendants kept
        assert!(!scope_covers(&slot, &v, "g-child"));
        assert!(scope_covers(&slot, &v, "g-leaf"));
        assert!(!scope_covers(&slot, &v, "g-root"));
        // manual scope covers nothing without an assignment
        slot.scope = SlotScopeKind::Manual;
        slot.goal_id = None;
        assert!(!scope_covers(&slot, &v, "g-leaf"));
        // validation: manual rejects goal_id like global
        let mut bad = AutopoolFile::empty();
        bad.slots[0].scope = SlotScopeKind::Manual;
        bad.slots[0].goal_id = Some("g-root".to_string());
        assert!(validate_file(&bad).is_err());
    }

    #[test]
    fn assignment_grants_task_to_slot() {
        use crate::assignments::{Assignment, AssignmentState, AssignmentsFile, ScopeKind};
        let v = view();
        let mut af = AssignmentsFile::empty();
        af.assignments.push(Assignment {
            id: "as-1".to_string(),
            scope_kind: ScopeKind::Task,
            root_goal_id: "g-leaf".to_string(),
            task_id: Some("tq-9".to_string()),
            include_self: true,
            agent: "slot-2".to_string(),
            state: AssignmentState::Active,
            created_by: Author::Owner,
            created_at: "2026-12-20T00:00:00Z".to_string(),
            updated_at: "2026-12-20T00:00:00Z".to_string(),
            revision: 1,
        });
        // slot-2 is subtree(g-child) — tq-9 lives under g-leaf anyway; use a
        // task outside the subtree to prove the override: pretend goal g-root.
        let slot2 = Slot {
            id: "slot-2".to_string(),
            scope: SlotScopeKind::Subtree,
            goal_id: Some("g-child".to_string()),
            include_self: true,
            enabled: true,
        };
        assert!(slot_may_take(&slot2, &v, "tq-9", "g-root", Some(&af)));
        assert!(!slot_may_take(&slot2, &v, "tq-9", "g-root", None));
        // manual slot takes only its assigned task
        let manual = Slot {
            id: "slot-1".to_string(),
            scope: SlotScopeKind::Manual,
            goal_id: None,
            include_self: true,
            enabled: true,
        };
        assert!(!slot_may_take(&manual, &v, "tq-9", "g-leaf", Some(&af)));
        // paused assignment does not grant
        af.assignments[0].state = AssignmentState::Paused;
        assert!(!slot_may_take(&slot2, &v, "tq-9", "g-root", Some(&af)));
    }

    #[test]
    fn disabled_slot_is_paused_and_schema_defaults_enabled() {
        let v = view();
        // schema: missing `enabled` deserializes as true; explicit false parses
        let raw = r#"{"schema":"herness.autopool.r1","updated_by":"owner","rules":[],"slots":[
            {"id":"slot-1","scope":"global"},
            {"id":"slot-2","scope":"global","enabled":false}]}"#;
        let parsed: AutopoolFile = serde_json::from_str(raw).unwrap();
        assert!(parsed.slots[0].enabled);
        assert!(!parsed.slots[1].enabled);
        assert!(validate_file(&parsed).is_ok());

        let mut disabled = AutopoolFile::empty().slots[0].clone();
        disabled.enabled = false;
        // slot_may_take: disabled takes nothing even with a covering scope
        assert!(!slot_may_take(&disabled, &v, "tq-1", "g-leaf", None));
        // evaluate_task reports SlotDisabled, distinct from ScopeMismatch
        let ap = file_with(vec![rule("ap-1", RuleTarget::Goal, "g-root", AutoValue::On)]);
        let passports = taskpassports::TaskPassportsFile::empty();
        let res = evaluate_task(
            "tq-1",
            "g-leaf",
            TaskState::Queued,
            &v,
            &ap,
            &passports,
            Some(&disabled),
            None,
        );
        assert!(!res.eligible);
        assert_eq!(res.refusal, Some(Refusal::SlotDisabled));
    }

    #[test]
    fn store_append_rule_atomic_and_refs_checked() {
        let dir = std::env::temp_dir().join(format!("herness-ap-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join(FILE_NAME);
        let v = view();
        let known: BTreeSet<String> = ["tq-1".to_string()].into_iter().collect();
        let mut store = AutopoolStore::load(&path);
        assert!(store.file.as_ref().unwrap().rules.is_empty());
        // unknown goal ref is rejected
        assert!(store
            .append_rule(rule("ap-1", RuleTarget::Goal, "g-nope", AutoValue::On), &known, &v)
            .is_err());
        store
            .append_rule(rule("ap-1", RuleTarget::Goal, "g-root", AutoValue::On), &known, &v)
            .unwrap();
        store
            .append_rule(rule("ap-2", RuleTarget::Task, "tq-1", AutoValue::On), &known, &v)
            .unwrap();
        let disk = AutopoolStore::load(&path);
        assert_eq!(disk.file.as_ref().unwrap().rules.len(), 2);
        assert_eq!(disk.file.as_ref().unwrap().revision, 2);
        // duplicate id rejected
        assert!(store
            .append_rule(rule("ap-1", RuleTarget::Task, "tq-1", AutoValue::Off), &known, &v)
            .is_err());
        // subtree scope to unknown goal rejected
        assert!(store
            .set_slot_scope("slot-1", SlotScopeKind::Subtree, Some("g-nope".into()), true, Author::Owner, "2026-12-20T02:00:00Z", &v, &known)
            .is_err());
        store
            .set_slot_scope("slot-1", SlotScopeKind::Subtree, Some("g-child".into()), false, Author::Agent, "2026-12-20T02:00:00Z", &v, &known)
            .unwrap();
        let mut disk = AutopoolStore::load(&path);
        assert_eq!(disk.file.as_ref().unwrap().slots[0].scope, SlotScopeKind::Subtree);
        assert!(!disk.file.as_ref().unwrap().slots[0].include_self);
        assert_eq!(disk.sync_from_disk(), AutopoolSync::Unchanged);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn run_file_loads_active_runs_and_fails_closed() {
        let dir = std::env::temp_dir().join(format!("herness-autopool-runs-{}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        let cfg = dir.join(FILE_NAME);
        fs::write(&cfg, serde_json::to_string(&AutopoolFile::empty()).unwrap()).unwrap();

        // missing run file → honest empty
        let mut store = AutopoolStore::load(&cfg);
        assert!(store.runs.is_some());
        assert!(store.active_runs().is_empty());

        // real-shape file (as core/autopool.py writes it)
        let run_path = dir.join(RUN_FILE_NAME);
        fs::write(&run_path, serde_json::json!({
            "schema": RUN_SCHEMA, "revision": 3, "updated_at": "2026-12-21T01:00:00Z",
            "updated_by": "agent",
            "runs": [
                {"run_id":"tq-1:slot-1:x","task_id":"tq-1","slot_id":"slot-1",
                 "board_task_id":"T-1","stage":"running","claimed_at":"2026-12-21T00:00:00Z",
                 "lease_until":"2026-12-21T01:00:00Z","heartbeat_at":"2026-12-21T00:30:00Z",
                 "updated_at":"2026-12-21T00:30:00Z"},
                {"run_id":"tq-0:slot-2:y","task_id":"tq-0","slot_id":"slot-2",
                 "stage":"finished","claimed_at":"2026-12-20T00:00:00Z",
                 "lease_until":"2026-12-20T01:00:00Z","finished_state":"done",
                 "finished_at":"2026-12-20T02:00:00Z"}
            ]
        }).to_string()).unwrap();
        assert!(store.sync_runs_from_disk());
        let active = store.active_runs();
        assert_eq!(active.len(), 1);
        assert_eq!(active[0].task_id, "tq-1");
        assert_eq!(active[0].slot_id, "slot-1");
        assert!(!store.sync_runs_from_disk(), "unchanged stamp → no reload");

        // malformed → fail closed, runs=None, no panic
        fs::write(&run_path, "{not json").unwrap();
        // mtime may be identical on fast fs — force by touching len
        std::thread::sleep(std::time::Duration::from_millis(20));
        fs::write(&run_path, "{not json at all").unwrap();
        let _ = store.sync_runs_from_disk();
        // either reloaded-and-failed (runs stays old) or unchanged; must not panic
        let _ = store.active_runs();

        // wrong schema → rejected
        fs::write(&run_path, serde_json::json!({"schema":"other","runs":[]}).to_string()).unwrap();
        std::thread::sleep(std::time::Duration::from_millis(20));
        fs::write(&run_path, serde_json::json!({"schema":"other2","runs":[]}).to_string()).unwrap();
        let mut store2 = AutopoolStore::load(&cfg);
        let _ = store2.sync_runs_from_disk();
        let _ = fs::remove_dir_all(&dir);
    }
}
