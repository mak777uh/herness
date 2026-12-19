//! D-135 / T-340: GTD «Входящие» R1.
//!
//! `data/gtd.json` with schema `herness.gtd.r1` is a separate append-only
//! store from goalmap.json. Owner quick-capture creates an immutable inbox
//! item (`status: "new"`). The main agent triages it outside the UI by
//! appending a decision (`author: "agent"`, `why`, outcome, optional refs).
//! Items and decisions are never rewritten or deleted; the effective state is
//! derived from the latest decision in array order. The UI reloads the file
//! by modified+len stamp and never touches an unsaved capture draft.

use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;
use std::fmt;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::SystemTime;

pub const SCHEMA: &str = "herness.gtd.r1";
pub const FILE_NAME: &str = "gtd.json";

/// UTC timestamp written to new records (RFC3339, seconds, Z).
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
#[serde(rename_all = "snake_case")]
pub enum ItemKind {
    Task,
    Note,
}

impl Default for ItemKind {
    fn default() -> Self {
        ItemKind::Note
    }
}

impl ItemKind {
    pub fn label(self) -> &'static str {
        match self {
            ItemKind::Task => "задача",
            ItemKind::Note => "знание",
        }
    }
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
#[serde(rename_all = "snake_case")]
pub enum ItemSource {
    QuickCapture,
    Chat,
    Audit,
}

impl Default for ItemSource {
    fn default() -> Self {
        ItemSource::QuickCapture
    }
}

impl ItemSource {
    pub fn label(self) -> &'static str {
        match self {
            ItemSource::QuickCapture => "быстрый захват",
            ItemSource::Chat => "сообщение владельца",
            ItemSource::Audit => "аудит владельца",
        }
    }
}

/// The immutable capture state is always `new`. Effective inbox state is
/// derived from decisions (see `InboxState`).
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
#[serde(rename_all = "lowercase")]
pub enum ItemStatus {
    New,
}

impl ItemStatus {
    pub fn label(self) -> &'static str {
        match self {
            ItemStatus::New => "новое",
        }
    }
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Hash)]
#[serde(rename_all = "snake_case")]
pub enum Outcome {
    Task,
    Subgoal,
    Reference,
    Someday,
    Ignored,
    NeedsContext,
}

impl Outcome {
    pub const ALL: [Outcome; 6] = [
        Outcome::Task,
        Outcome::Subgoal,
        Outcome::Reference,
        Outcome::Someday,
        Outcome::Ignored,
        Outcome::NeedsContext,
    ];

    pub fn label(self) -> &'static str {
        match self {
            Outcome::Task => "задача",
            Outcome::Subgoal => "подцель",
            Outcome::Reference => "справка",
            Outcome::Someday => "когда-нибудь",
            Outcome::Ignored => "игнор",
            Outcome::NeedsContext => "нужен контекст",
        }
    }

    pub fn state(self) -> InboxState {
        match self {
            Outcome::Task | Outcome::Subgoal | Outcome::Reference => InboxState::Triaged,
            Outcome::Someday | Outcome::Ignored => InboxState::Deferred,
            Outcome::NeedsContext => InboxState::NeedsContext,
        }
    }
}

/// State shown to the owner. `New` means no decision yet; the other values
/// are derived from the latest appended decision.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum InboxState {
    New,
    Triaged,
    Deferred,
    NeedsContext,
}

impl InboxState {
    pub fn label(self) -> &'static str {
        match self {
            InboxState::New => "новое",
            InboxState::Triaged => "разобрано",
            InboxState::Deferred => "отложено",
            InboxState::NeedsContext => "нужен контекст",
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct GtdItem {
    pub id: String,
    pub text: String,
    pub author: Author,
    pub at: String,
    pub status: ItemStatus,
    /// T-357 / D-142: atomic inbox card kind task|note.
    #[serde(default)]
    pub kind: ItemKind,
    /// Full original owner message (never lost when one message splits into atoms).
    #[serde(default)]
    pub raw: String,
    /// Raw-message envelope id (`raw-*`) or parent item id; empty for plain quick capture.
    #[serde(default)]
    pub parent_id: String,
    #[serde(default)]
    pub source: ItemSource,
    #[serde(default)]
    pub why: String,
    #[serde(default)]
    pub links: Vec<String>,
    #[serde(default)]
    pub linked_goal: String,
    #[serde(default)]
    pub linked_note: String,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct RawMessage {
    pub id: String,
    pub text: String,
    pub author: Author,
    pub at: String,
    #[serde(default)]
    pub source: ItemSource,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct InboxAtom {
    pub kind: ItemKind,
    pub text: String,
    pub why: String,
    pub links: Vec<String>,
    pub linked_goal: String,
    pub linked_note: String,
}

impl InboxAtom {
    pub fn task(text: impl Into<String>) -> Self {
        Self { kind: ItemKind::Task, text: text.into(), why: String::new(),
               links: Vec::new(), linked_goal: String::new(), linked_note: String::new() }
    }

    pub fn note(text: impl Into<String>) -> Self {
        Self { kind: ItemKind::Note, text: text.into(), why: String::new(),
               links: Vec::new(), linked_goal: String::new(), linked_note: String::new() }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct GtdDecision {
    pub item_id: String,
    pub outcome: Outcome,
    pub why: String,
    #[serde(default)]
    pub goal_refs: Vec<String>,
    #[serde(default)]
    pub task_refs: Vec<String>,
    #[serde(default)]
    pub note_refs: Vec<String>,
    pub author: Author,
    pub at: String,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct GtdFile {
    pub schema: String,
    #[serde(default)]
    pub items: Vec<GtdItem>,
    #[serde(default)]
    pub decisions: Vec<GtdDecision>,
    #[serde(default)]
    pub raw_messages: Vec<RawMessage>,
}

impl Default for GtdFile {
    fn default() -> Self {
        Self::empty()
    }
}

impl GtdFile {
    pub fn empty() -> Self {
        Self {
            schema: SCHEMA.to_string(),
            items: Vec::new(),
            decisions: Vec::new(),
            raw_messages: Vec::new(),
        }
    }

    pub fn item(&self, id: &str) -> Option<&GtdItem> {
        self.items.iter().find(|item| item.id == id)
    }

    /// Latest triage decision for an item = last appended decision in the
    /// file. Earlier decisions remain in the immutable log.
    pub fn latest_decision(&self, item_id: &str) -> Option<&GtdDecision> {
        self.decisions.iter().rev().find(|decision| decision.item_id == item_id)
    }

    pub fn decision_history(&self, item_id: &str) -> Vec<&GtdDecision> {
        self.decisions
            .iter()
            .filter(|decision| decision.item_id == item_id)
            .collect()
    }

    pub fn state(&self, item_id: &str) -> Option<InboxState> {
        self.item(item_id)?;
        Some(
            self.latest_decision(item_id)
                .map(|decision| decision.outcome.state())
                .unwrap_or(InboxState::New),
        )
    }

    /// Items that still wait for a useful triage: captured but undecided, or
    /// triaged with `needs_context`. This is the sidebar badge count.
    pub fn open_count(&self) -> usize {
        self.items
            .iter()
            .filter(|item| {
                matches!(
                    self.state(&item.id),
                    Some(InboxState::New) | Some(InboxState::NeedsContext)
                )
            })
            .count()
    }

    /// Append a new immutable owner item. Never edits an existing item or a
    /// decision. Used by `GtdStore::capture` after it re-reads the fresh disk
    /// file.
    pub fn append_capture(&mut self, text: &str, at: &str, id: &str) -> Result<GtdItem, GtdError> {
        let text = text.trim();
        if text.is_empty() {
            return Err(GtdError::Validation(
                "входящее пустое: напишите мысль или идею".to_string(),
            ));
        }
        if id.trim().is_empty() {
            return Err(GtdError::Validation("id входящего пустой".to_string()));
        }
        if at.trim().is_empty() {
            return Err(GtdError::Validation("at входящего пустой".to_string()));
        }
        if self.items.iter().any(|item| item.id == id) {
            return Err(GtdError::Validation(format!(
                "входящее с id {id} уже существует"
            )));
        }
        let item = GtdItem {
            id: id.to_string(),
            text: text.to_string(),
            author: Author::Owner,
            at: at.to_string(),
            status: ItemStatus::New,
            kind: ItemKind::Note,
            raw: text.to_string(),
            parent_id: String::new(),
            source: ItemSource::QuickCapture,
            why: String::new(),
            links: Vec::new(),
            linked_goal: String::new(),
            linked_note: String::new(),
        };
        self.items.push(item.clone());
        validate_file(self).map_err(GtdError::Validation)?;
        Ok(item)
    }

    /// T-357: append one raw owner message envelope plus its atomic task/note
    /// cards. Raw text is duplicated into every card (`raw`) and retained once
    /// in `raw_messages` (parent_id=raw-id), so a split can never lose it.
    pub fn append_split(
        &mut self,
        raw_text: &str,
        atoms: &[InboxAtom],
        source: ItemSource,
        at: &str,
        raw_id: &str,
    ) -> Result<(RawMessage, Vec<GtdItem>), GtdError> {
        let raw_text = raw_text.trim();
        if raw_text.is_empty() {
            return Err(GtdError::Validation("сырое сообщение пустое".to_string()));
        }
        if raw_id.trim().is_empty() {
            return Err(GtdError::Validation("id сырого сообщения пустой".to_string()));
        }
        if at.trim().is_empty() {
            return Err(GtdError::Validation("at сообщения пустой".to_string()));
        }
        if self.raw_messages.iter().any(|m| m.id == raw_id)
            || self.items.iter().any(|i| i.id == raw_id)
        {
            return Err(GtdError::Validation(format!("id {raw_id} уже существует")));
        }
        let mut fallback_atom = InboxAtom::note(raw_text);
        fallback_atom.why = "fallback: автосплит не дал атомов — сообщение сохранено как заметка".into();
        let fallback = [fallback_atom];
        let atoms: &[InboxAtom] = if atoms.is_empty() { &fallback } else { atoms };
        for (index, atom) in atoms.iter().enumerate() {
            if atom.text.trim().is_empty() {
                return Err(GtdError::Validation(format!("атом #{index}: пустой текст")));
            }
        }
        let raw_message = RawMessage {
            id: raw_id.to_string(),
            text: raw_text.to_string(),
            author: Author::Owner,
            at: at.to_string(),
            source,
        };
        self.raw_messages.push(raw_message.clone());
        let mut items = Vec::new();
        for atom in atoms {
            let id = new_item_id(self);
            let item = GtdItem {
                id,
                text: atom.text.trim().to_string(),
                author: Author::Owner,
                at: at.to_string(),
                status: ItemStatus::New,
                kind: atom.kind,
                raw: raw_text.to_string(),
                parent_id: raw_message.id.clone(),
                source,
                why: atom.why.trim().to_string(),
                links: atom.links.iter().map(|s| s.trim().to_string()).filter(|s| !s.is_empty()).collect(),
                linked_goal: atom.linked_goal.trim().to_string(),
                linked_note: atom.linked_note.trim().to_string(),
            };
            self.items.push(item.clone());
            items.push(item);
        }
        validate_file(self).map_err(GtdError::Validation)?;
        Ok((raw_message, items))
    }
}

/// Validate all R1 invariants. Unknown fields are already rejected by serde
/// `deny_unknown_fields`; this function covers semantic invariants too.
pub fn validate_file(file: &GtdFile) -> Result<(), String> {
    if file.schema != SCHEMA {
        return Err(format!(
            "schema должен быть {SCHEMA}, получено {:?}",
            file.schema
        ));
    }
    let mut ids = BTreeSet::new();
    for (index, item) in file.items.iter().enumerate() {
        if item.id.trim().is_empty() {
            return Err(format!("входящее #{index}: пустой id"));
        }
        if !ids.insert(item.id.as_str()) {
            return Err(format!("входящее {}: id повторяется", item.id));
        }
        if item.text.trim().is_empty() {
            return Err(format!("входящее {}: пустой текст", item.id));
        }
        if item.at.trim().is_empty() {
            return Err(format!("входящее {}: пустой at", item.id));
        }
        if item.raw.trim().is_empty() {
            return Err(format!("входящее {}: пустой raw (сырое сообщение не должно теряться)", item.id));
        }
        if !item.why.is_empty() && item.why.trim().is_empty() {
            return Err(format!("входящее {}: пустой why", item.id));
        }
        for link in &item.links {
            if link.trim().is_empty() {
                return Err(format!("входящее {}: пустая ссылка в links", item.id));
            }
        }
        if !item.linked_goal.is_empty() && item.linked_goal.trim().is_empty() {
            return Err(format!("входящее {}: пустой linked_goal", item.id));
        }
        if !item.linked_note.is_empty() && item.linked_note.trim().is_empty() {
            return Err(format!("входящее {}: пустой linked_note", item.id));
        }
    }
    let mut raw_ids = BTreeSet::new();
    for (index, raw) in file.raw_messages.iter().enumerate() {
        if raw.id.trim().is_empty() {
            return Err(format!("сырое сообщение #{index}: пустой id"));
        }
        if !raw_ids.insert(raw.id.as_str()) {
            return Err(format!("сырое сообщение {}: id повторяется", raw.id));
        }
        if raw.text.trim().is_empty() || raw.at.trim().is_empty() {
            return Err(format!("сырое сообщение {}: пустой текст/at", raw.id));
        }
    }
    for (index, item) in file.items.iter().enumerate() {
        if !item.parent_id.trim().is_empty()
            && !raw_ids.contains(item.parent_id.as_str())
            && !ids.contains(item.parent_id.as_str())
        {
            return Err(format!(
                "входящее {}: parent_id {} не найден среди raw_messages/items",
                item.id, item.parent_id
            ));
        }
    }
    for (index, decision) in file.decisions.iter().enumerate() {
        if !ids.contains(decision.item_id.as_str()) {
            return Err(format!(
                "решение #{index}: неизвестное входящее {}",
                decision.item_id
            ));
        }
        if decision.author != Author::Agent {
            return Err(format!(
                "решение #{index}: в R1 решения разбора добавляет только главный агент (author=agent)"
            ));
        }
        if decision.why.trim().is_empty() {
            return Err(format!(
                "решение #{index}: why не может быть пустым — решение должно объяснять причину"
            ));
        }
        if decision.at.trim().is_empty() {
            return Err(format!("решение #{index}: пустой at"));
        }
        for reference in decision.goal_refs.iter().chain(decision.task_refs.iter())
            .chain(decision.note_refs.iter())
        {
            if reference.trim().is_empty() {
                return Err(format!(
                    "решение #{index}: пустая ссылка в goal_refs/task_refs/note_refs"
                ));
            }
        }
    }
    Ok(())
}

/// T-340 files had no provenance fields. They stay readable: a legacy item's
/// raw message is its own text, source quick_capture, kind note (serde defaults).
pub fn normalize_legacy(file: &mut GtdFile) {
    for item in &mut file.items {
        if item.raw.trim().is_empty() {
            item.raw = item.text.clone();
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum GtdError {
    Validation(String),
    InvalidFile(String),
    Io(String),
    FileChanged,
}

impl fmt::Display for GtdError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            GtdError::Validation(message) => write!(f, "{message}"),
            GtdError::InvalidFile(message) => write!(f, "{message}"),
            GtdError::Io(message) => write!(f, "{message}"),
            GtdError::FileChanged => write!(
                f,
                "gtd.json изменился во время сохранения — ваша заметка осталась в поле, попробуйте ещё раз"
            ),
        }
    }
}

impl std::error::Error for GtdError {}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct FileStamp {
    modified: Option<SystemTime>,
    len: u64,
}

fn file_stamp(path: &Path) -> Option<FileStamp> {
    let meta = fs::metadata(path).ok()?;
    Some(FileStamp {
        modified: meta.modified().ok(),
        len: meta.len(),
    })
}

fn new_item_id(file: &GtdFile) -> String {
    for _ in 0..50 {
        let id = format!("in-{}", crate::room::rand_hex(5));
        if file.items.iter().all(|item| item.id != id) {
            return id;
        }
    }
    format!("in-{}", chrono::Utc::now().timestamp_micros())
}

/// Result of checking data/gtd.json for external changes (mtime + length).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum GtdSync {
    Unchanged,
    Reloaded {
        added_items: usize,
        added_decisions: usize,
        last_author: Option<Author>,
    },
    Error(String),
}

/// File-backed GTD inbox with reload by modified+len. Owner capture always
/// re-reads the fresh file, appends one item and atomically replaces it.
pub struct GtdStore {
    pub path: PathBuf,
    pub file: Option<GtdFile>,
    pub warning: Option<String>,
    stamp: Option<FileStamp>,
}

impl GtdStore {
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

    fn reload_from_disk(&mut self) -> Result<(usize, usize, Option<Author>), String> {
        let old_items = self.file.as_ref().map(|file| file.items.len()).unwrap_or(0);
        let old_decisions = self
            .file
            .as_ref()
            .map(|file| file.decisions.len())
            .unwrap_or(0);
        let stamp = file_stamp(&self.path);
        match fs::read_to_string(&self.path) {
            Ok(text) => {
                let mut parsed = match serde_json::from_str::<GtdFile>(&text) {
                    Ok(file) => file,
                    Err(err) => {
                        let message = format!("gtd.json не разобран: {err}");
                        self.file = None;
                        self.warning = Some(message.clone());
                        self.stamp = stamp;
                        return Err(message);
                    }
                };
                normalize_legacy(&mut parsed);
                if let Err(err) = validate_file(&parsed) {
                    let message = format!("gtd.json не прошёл проверку: {err}");
                    self.file = None;
                    self.warning = Some(message.clone());
                    self.stamp = stamp;
                    return Err(message);
                }
                let added_items = parsed.items.len().saturating_sub(old_items);
                let added_decisions = parsed.decisions.len().saturating_sub(old_decisions);
                let last_author = if added_decisions > 0 {
                    parsed.decisions.last().map(|decision| decision.author)
                } else if added_items > 0 {
                    parsed.items.last().map(|item| item.author)
                } else {
                    None
                };
                self.file = Some(parsed);
                self.warning = None;
                self.stamp = stamp;
                Ok((added_items, added_decisions, last_author))
            }
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => {
                self.file = Some(GtdFile::empty());
                self.warning = None;
                self.stamp = None;
                Ok((0, 0, None))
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

    /// Read-only sync. Never clears or replaces any UI input: the caller keeps
    /// its capture draft in app state and only shows the returned notice.
    pub fn sync_from_disk(&mut self) -> GtdSync {
        if file_stamp(&self.path) == self.stamp {
            return GtdSync::Unchanged;
        }
        match self.reload_from_disk() {
            Ok((added_items, added_decisions, last_author)) => GtdSync::Reloaded {
                added_items,
                added_decisions,
                last_author,
            },
            Err(err) => GtdSync::Error(err),
        }
    }

    /// Append one immutable owner item to the freshest disk file. Existing
    /// items/decisions are copied untouched. If the file changes during the
    /// short write, the temp file is removed and FileChanged is returned; the
    /// caller keeps the owner's unsaved text.
    pub fn capture(&mut self, text: &str) -> Result<GtdItem, GtdError> {
        let stamp_before = file_stamp(&self.path);
        let mut file = match fs::read_to_string(&self.path) {
            Ok(text_on_disk) => {
                let mut parsed = serde_json::from_str::<GtdFile>(&text_on_disk).map_err(|err| {
                    GtdError::InvalidFile(format!("gtd.json не разобран: {err}"))
                })?;
                normalize_legacy(&mut parsed);
                validate_file(&parsed).map_err(GtdError::InvalidFile)?;
                parsed
            }
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => GtdFile::empty(),
            Err(err) => {
                return Err(GtdError::Io(format!(
                    "не прочитать {}: {err}",
                    self.path.display()
                )));
            }
        };
        let id = new_item_id(&file);
        let item = file.append_capture(text, &now_utc(), &id)?;
        validate_file(&file).map_err(GtdError::InvalidFile)?;
        let serialized = serde_json::to_string_pretty(&file)
            .map_err(|err| GtdError::Io(err.to_string()))?
            + "\n";
        if let Some(parent) = self.path.parent() {
            fs::create_dir_all(parent)
                .map_err(|err| GtdError::Io(format!("не создать {}: {err}", parent.display())))?;
        }
        let tmp = self.path.with_extension("json.tmp");
        fs::write(&tmp, serialized)
            .map_err(|err| GtdError::Io(format!("не записать {}: {err}", tmp.display())))?;
        if file_stamp(&self.path) != stamp_before {
            let _ = fs::remove_file(&tmp);
            return Err(GtdError::FileChanged);
        }
        fs::rename(&tmp, &self.path).map_err(|err| {
            let _ = fs::remove_file(&tmp);
            GtdError::Io(format!("не заменить {}: {err}", self.path.display()))
        })?;
        self.file = Some(file);
        self.warning = None;
        self.stamp = file_stamp(&self.path);
        Ok(item)
    }

    /// T-357: atomically append one raw owner message + its atomic cards.
    /// Re-reads fresh disk, fails FileChanged on concurrent edit; caller keeps
    /// the original text. Never changes existing items/decisions/raw messages.
    pub fn split_message(
        &mut self,
        raw_text: &str,
        atoms: &[InboxAtom],
        source: ItemSource,
    ) -> Result<(RawMessage, Vec<GtdItem>), GtdError> {
        for _ in 0..4 {
            let stamp_before = file_stamp(&self.path);
            let mut file = match fs::read_to_string(&self.path) {
                Ok(text_on_disk) => {
                    let mut parsed = serde_json::from_str::<GtdFile>(&text_on_disk).map_err(|err| {
                        GtdError::InvalidFile(format!("gtd.json не разобран: {err}"))
                    })?;
                    normalize_legacy(&mut parsed);
                    validate_file(&parsed).map_err(GtdError::InvalidFile)?;
                    parsed
                }
                Err(err) if err.kind() == std::io::ErrorKind::NotFound => GtdFile::empty(),
                Err(err) => return Err(GtdError::Io(format!("не прочитать {}: {err}", self.path.display()))),
            };
            let mut raw_id = format!("raw-{}", crate::room::rand_hex(6));
            while file.raw_messages.iter().any(|m| m.id == raw_id)
                || file.items.iter().any(|i| i.id == raw_id)
            {
                raw_id = format!("raw-{}", crate::room::rand_hex(6));
            }
            let at = now_utc();
            let (raw, items) = file.append_split(raw_text, atoms, source, &at, &raw_id)?;
            validate_file(&file).map_err(GtdError::InvalidFile)?;
            let serialized = serde_json::to_string_pretty(&file)
                .map_err(|err| GtdError::Io(err.to_string()))? + "\n";
            if let Some(parent) = self.path.parent() {
                fs::create_dir_all(parent)
                    .map_err(|err| GtdError::Io(format!("не создать {}: {err}", parent.display())))?;
            }
            let tmp = self.path.with_extension("json.tmp");
            fs::write(&tmp, serialized)
                .map_err(|err| GtdError::Io(format!("не записать {}: {err}", tmp.display())))?;
            if file_stamp(&self.path) != stamp_before {
                let _ = fs::remove_file(&tmp);
                continue;
            }
            fs::rename(&tmp, &self.path).map_err(|err| {
                let _ = fs::remove_file(&tmp);
                GtdError::Io(format!("не заменить {}: {err}", self.path.display()))
            })?;
            self.file = Some(file);
            self.warning = None;
            self.stamp = file_stamp(&self.path);
            return Ok((raw, items));
        }
        Err(GtdError::FileChanged)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_path(label: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "herness-gtd-{label}-{}-{}",
            std::process::id(),
            crate::room::rand_hex(6)
        ));
        fs::create_dir_all(&dir).unwrap();
        dir.join(FILE_NAME)
    }

    fn write_file(path: &Path, file: &GtdFile) {
        fs::write(path, serde_json::to_string_pretty(file).unwrap() + "\n").unwrap();
    }

    fn decision(item_id: &str, outcome: Outcome, why: &str) -> GtdDecision {
        GtdDecision {
            item_id: item_id.to_string(),
            outcome,
            why: why.to_string(),
            goal_refs: vec!["g-root".to_string()],
            task_refs: vec!["T-340".to_string()],
            note_refs: vec![],
            author: Author::Agent,
            at: "2026-12-18T15:05:00Z".to_string(),
        }
    }

    #[test]
    fn capture_appends_immutable_item_and_persists() {
        let path = temp_path("capture");
        let mut store = GtdStore::load(&path);
        assert_eq!(store.file, Some(GtdFile::empty()));
        let first = store.capture("  Первая идея для входящих  ").unwrap();
        assert_eq!(first.text, "Первая идея для входящих");
        assert_eq!(first.author, Author::Owner);
        assert_eq!(first.status, ItemStatus::New);
        assert!(!first.id.trim().is_empty());
        assert!(!first.at.trim().is_empty());
        let second = store.capture("Вторая мысль").unwrap();
        let file = store.file.as_ref().unwrap();
        assert_eq!(file.items.len(), 2);
        assert_eq!(file.items[0], first);
        assert_eq!(file.items[1], second);
        assert_eq!(file.decisions.len(), 0);
        assert_eq!(file.open_count(), 2);
        assert_eq!(file.state(&first.id), Some(InboxState::New));

        let reloaded = GtdStore::load(&path);
        assert_eq!(reloaded.file.as_ref().unwrap().items.len(), 2);
    }

    #[test]
    fn capture_preserves_decisions_appended_externally_while_store_was_stale() {
        let path = temp_path("preserve");
        let mut store = GtdStore::load(&path);
        let item = store.capture("Идея").unwrap();
        // External main-agent append while this store did not sync yet.
        let mut external = store.file.clone().unwrap();
        external.decisions.push(decision(&item.id, Outcome::Task, "это одно действие"));
        write_file(&path, &external);
        store.capture("Ещё идея").unwrap();
        let on_disk: GtdFile = serde_json::from_str(&fs::read_to_string(&path).unwrap()).unwrap();
        assert_eq!(on_disk.items.len(), 2);
        assert_eq!(on_disk.items[0], item);
        assert_eq!(on_disk.decisions, external.decisions);
    }

    #[test]
    fn external_decision_reloads_by_stamp_and_derives_state() {
        let path = temp_path("reload");
        let mut store = GtdStore::load(&path);
        let item = store.capture("Позвонить мастеру").unwrap();
        assert_eq!(store.sync_from_disk(), GtdSync::Unchanged);
        assert_eq!(store.file.as_ref().unwrap().state(&item.id), Some(InboxState::New));

        let mut external = store.file.clone().unwrap();
        external.decisions.push(decision(&item.id, Outcome::Task, "одно конкретное действие"));
        write_file(&path, &external);
        match store.sync_from_disk() {
            GtdSync::Reloaded { added_items, added_decisions, last_author } => {
                assert_eq!(added_items, 0);
                assert_eq!(added_decisions, 1);
                assert_eq!(last_author, Some(Author::Agent));
            }
            other => panic!("expected Reloaded, got {other:?}"),
        }
        let file = store.file.as_ref().unwrap();
        assert_eq!(file.items[0], item);
        assert_eq!(file.state(&item.id), Some(InboxState::Triaged));
        assert_eq!(file.open_count(), 0);
        assert_eq!(file.latest_decision(&item.id).unwrap().outcome, Outcome::Task);
        assert_eq!(store.sync_from_disk(), GtdSync::Unchanged);
    }

    #[test]
    fn latest_decision_is_last_appended_and_history_stays_intact() {
        let mut file = GtdFile::empty();
        let item = file
            .append_capture("Идея", "2026-12-18T15:00:00Z", "in-1")
            .unwrap();
        file.decisions.push(decision(&item.id, Outcome::Someday, "пока неактуально"));
        file.decisions.push(decision(&item.id, Outcome::Task, "владелец попросил вернуть"));
        validate_file(&file).unwrap();
        assert_eq!(file.decision_history(&item.id).len(), 2);
        assert_eq!(file.latest_decision(&item.id).unwrap().outcome, Outcome::Task);
        assert_eq!(file.state(&item.id), Some(InboxState::Triaged));
        assert_eq!(file.items[0], item);
        assert_eq!(file.decisions[0].outcome, Outcome::Someday);
        assert_eq!(file.decisions[1].outcome, Outcome::Task);
    }

    #[test]
    fn outcomes_map_to_owner_visible_states() {
        assert_eq!(Outcome::Task.state(), InboxState::Triaged);
        assert_eq!(Outcome::Subgoal.state(), InboxState::Triaged);
        assert_eq!(Outcome::Reference.state(), InboxState::Triaged);
        assert_eq!(Outcome::Someday.state(), InboxState::Deferred);
        assert_eq!(Outcome::Ignored.state(), InboxState::Deferred);
        assert_eq!(Outcome::NeedsContext.state(), InboxState::NeedsContext);
        let mut file = GtdFile::empty();
        let item = file.append_capture("неясно", "at", "in-1").unwrap();
        file.decisions.push(decision(&item.id, Outcome::NeedsContext, "нужен вопрос владельцу"));
        assert_eq!(file.open_count(), 1);
        file.decisions.push(decision(&item.id, Outcome::Ignored, "решено не делать"));
        assert_eq!(file.open_count(), 0);
    }

    #[test]
    fn validation_rejects_bad_items_decisions_and_schema() {
        let mut file = GtdFile::empty();
        let item = file.append_capture("Идея", "at", "in-1").unwrap();
        let mut bad = file.clone();
        bad.schema = "herness.gtd.r2".to_string();
        assert!(validate_file(&bad).is_err());

        let mut bad = file.clone();
        bad.items[0].text = "   ".to_string();
        assert!(validate_file(&bad).is_err());

        let mut bad = file.clone();
        bad.items.push(item.clone());
        assert!(validate_file(&bad).is_err());

        let mut bad = file.clone();
        bad.decisions.push(decision("in-unknown", Outcome::Task, "why"));
        assert!(validate_file(&bad).is_err());

        let mut bad = file.clone();
        let mut owner_decision = decision("in-1", Outcome::Task, "why");
        owner_decision.author = Author::Owner;
        bad.decisions.push(owner_decision);
        assert!(validate_file(&bad).is_err());

        let mut bad = file.clone();
        bad.decisions.push(decision("in-1", Outcome::Task, "  "));
        assert!(validate_file(&bad).is_err());

        let mut bad = file.clone();
        let mut empty_ref = decision("in-1", Outcome::Task, "why");
        empty_ref.goal_refs = vec!["".to_string()];
        bad.decisions.push(empty_ref);
        assert!(validate_file(&bad).is_err());

        assert!(file.append_capture("  ", "at", "in-2").is_err());
        assert!(file.append_capture("x", "at", "in-1").is_err());
    }

    #[test]
    fn unknown_fields_and_enum_values_are_rejected() {
        let unknown_field = r#"{
          "schema": "herness.gtd.r1",
          "items": [{"id":"in-1","text":"x","author":"owner","at":"t","status":"new","extra":1}],
          "decisions": []
        }"#;
        assert!(serde_json::from_str::<GtdFile>(unknown_field).is_err());
        let bad_status = r#"{
          "schema": "herness.gtd.r1",
          "items": [{"id":"in-1","text":"x","author":"owner","at":"t","status":"done"}],
          "decisions": []
        }"#;
        assert!(serde_json::from_str::<GtdFile>(bad_status).is_err());
        let bad_outcome = r#"{
          "schema": "herness.gtd.r1",
          "items": [],
          "decisions": [{"item_id":"in-1","outcome":"archive","why":"x","author":"agent","at":"t"}]
        }"#;
        assert!(serde_json::from_str::<GtdFile>(bad_outcome).is_err());
        let unknown_decision_field = r#"{
          "schema": "herness.gtd.r1",
          "items": [{"id":"in-1","text":"x","author":"owner","at":"t","status":"new"}],
          "decisions": [{"item_id":"in-1","outcome":"task","why":"x","author":"agent","at":"t","extra":true}]
        }"#;
        assert!(serde_json::from_str::<GtdFile>(unknown_decision_field).is_err());
    }

    #[test]
    fn corrupt_file_fails_closed_and_capture_never_overwrites_it() {
        let path = temp_path("corrupt");
        fs::write(&path, "{ not json").unwrap();
        let before = fs::read(&path).unwrap();
        let mut store = GtdStore::load(&path);
        assert!(store.file.is_none());
        assert!(store.warning.is_some());
        let error = store.capture("не потеряется").unwrap_err();
        assert!(matches!(error, GtdError::InvalidFile(_)));
        assert_eq!(fs::read(&path).unwrap(), before);

        // valid file then a corrupt external rewrite: sync reports error, fail closed
        let path2 = temp_path("corrupt-after");
        let mut store2 = GtdStore::load(&path2);
        let item = store2.capture("живая заметка").unwrap();
        fs::write(&path2, "{ broken").unwrap();
        assert!(matches!(store2.sync_from_disk(), GtdSync::Error(_)));
        assert!(store2.file.is_none());
        let error = store2.capture("ещё текст").unwrap_err();
        assert!(matches!(error, GtdError::InvalidFile(_)));
        assert!(serde_json::from_str::<GtdFile>(&fs::read_to_string(&path2).unwrap()).is_err());
        // sanity: the original item id was a normal capture id
        assert!(item.id.starts_with("in-"));
    }

    #[test]
    fn file_removal_becomes_honest_empty_notice() {
        let path = temp_path("removed");
        let mut store = GtdStore::load(&path);
        store.capture("временная заметка").unwrap();
        fs::remove_file(&path).unwrap();
        match store.sync_from_disk() {
            GtdSync::Reloaded { added_items, added_decisions, last_author } => {
                assert_eq!((added_items, added_decisions, last_author), (0, 0, None));
            }
            other => panic!("expected Reloaded empty, got {other:?}"),
        }
        assert_eq!(store.file, Some(GtdFile::empty()));
        assert_eq!(store.file.as_ref().unwrap().open_count(), 0);
    }

    #[test]
    fn t357_split_message_creates_atomic_task_and_note_with_full_raw_provenance() {
        let path = temp_path("t357-split");
        let mut store = GtdStore::load(&path);
        let raw = "Сделать обзор до вечера. Заметка: владелец любит короткие отчёты.";
        let mut task = InboxAtom::task("Сделать обзор до вечера");
        task.why = "владелец просит результат сегодня".into();
        task.links = vec!["docs/report.md".into()];
        let note = InboxAtom::note("Владелец любит короткие отчёты");
        let (message, items) = store
            .split_message(raw, &[task, note], ItemSource::Chat)
            .unwrap();
        assert_eq!(message.text, raw);
        assert_eq!(message.source, ItemSource::Chat);
        assert_eq!(message.author, Author::Owner);
        assert_eq!(items.len(), 2);
        assert_eq!(items[0].kind, ItemKind::Task);
        assert_eq!(items[1].kind, ItemKind::Note);
        assert_eq!(items[0].raw, raw);
        assert_eq!(items[1].raw, raw);
        assert_eq!(items[0].parent_id, message.id);
        assert_eq!(items[1].parent_id, message.id);
        assert_eq!(items[0].source, ItemSource::Chat);
        assert_eq!(items[0].why, "владелец просит результат сегодня");
        assert_eq!(items[0].links, vec!["docs/report.md".to_string()]);
        let file = store.file.as_ref().unwrap();
        assert_eq!(file.raw_messages, vec![message]);
        assert_eq!(file.items.len(), 2);
        assert_eq!(file.open_count(), 2);
        let reloaded = GtdStore::load(&path);
        assert_eq!(reloaded.file.as_ref().unwrap().items.len(), 2);
        assert_eq!(reloaded.file.as_ref().unwrap().raw_messages[0].text, raw);
    }

    #[test]
    fn t357_split_without_atoms_never_loses_raw_input() {
        let path = temp_path("t357-fallback");
        let mut store = GtdStore::load(&path);
        let raw = "Одно сырое сообщение без готовых атомов";
        let (message, items) = store
            .split_message(raw, &[], ItemSource::Audit)
            .unwrap();
        assert_eq!(message.source, ItemSource::Audit);
        assert_eq!(items.len(), 1);
        assert_eq!(items[0].kind, ItemKind::Note);
        assert_eq!(items[0].text, raw);
        assert_eq!(items[0].raw, raw);
        assert_eq!(items[0].parent_id, message.id);
        assert!(items[0].why.contains("fallback"));
        assert_eq!(store.file.as_ref().unwrap().raw_messages.len(), 1);
    }

    #[test]
    fn t357_parent_provenance_and_note_refs_are_validated() {
        let mut file = GtdFile::empty();
        file.append_split(
            "Сырое", &[InboxAtom::task("Задача")], ItemSource::Chat,
            "2026-12-18T15:00:00Z", "raw-1",
        ).unwrap();
        validate_file(&file).unwrap();
        file.items[0].parent_id = "raw-missing".into();
        assert!(validate_file(&file).is_err());
        file.items[0].parent_id = "raw-1".into();
        let mut d = decision("in-unknown", Outcome::Task, "почему");
        d.note_refs = vec!["".into()];
        file.decisions.push(d);
        assert!(validate_file(&file).is_err());
        assert!(file.raw_messages.iter().all(|m| !m.id.is_empty()));
        // add_decision literals in existing tests compile via helper; note_refs defaults empty.
    }

    #[test]
    fn t357_legacy_r1_items_without_provenance_stay_readable() {
        let path = temp_path("t357-legacy");
        let legacy = r#"{
          "schema":"herness.gtd.r1",
          "items":[{"id":"in-old","text":"Старая мысль","author":"owner","at":"2026-12-18T15:00:00Z","status":"new"}],
          "decisions":[{"item_id":"in-old","outcome":"reference","why":"старое решение","author":"agent","at":"2026-12-18T15:01:00Z"}]
        }"#;
        fs::write(&path, legacy).unwrap();
        let store = GtdStore::load(&path);
        let file = store.file.as_ref().expect("legacy r1 loads");
        let item = file.item("in-old").unwrap();
        assert_eq!(item.kind, ItemKind::Note);
        assert_eq!(item.raw, "Старая мысль");
        assert_eq!(item.source, ItemSource::QuickCapture);
        assert_eq!(item.parent_id, "");
        assert_eq!(file.raw_messages.len(), 0);
        assert_eq!(file.state("in-old"), Some(InboxState::Triaged));
    }
}
