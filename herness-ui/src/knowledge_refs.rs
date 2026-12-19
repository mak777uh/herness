//! T-360 / D-143: task/goal ↔ knowledge references — reference-side boundary.
//! T-356 owns the full knowledge base; this module reads its minimal note
//! catalog (knowledge.json) plus our append-only link index
//! (knowledgerefs.json, schema herness.knowledgerefs.r1). Unknown note fields
//! are tolerated so T-356 can extend the catalog without breaking refs.

use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;
use std::fs;
use std::path::{Path, PathBuf};

pub const KNOWLEDGE_FILE: &str = "knowledge.json";
pub const REFS_FILE: &str = "knowledgerefs.json";
pub const REFS_SCHEMA: &str = "herness.knowledgerefs.r1";

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
pub struct KnowledgeNote {
    pub id: String,
    pub title: String,
    #[serde(default)]
    pub summary: String,
    #[serde(default)]
    pub tags: Vec<String>,
    #[serde(default)]
    pub aliases: Vec<String>,
    #[serde(default)]
    pub topic_tags: Vec<String>,
    #[serde(default)]
    pub link: String,
    #[serde(default)]
    pub task_refs: Vec<String>,
    #[serde(default)]
    pub goal_refs: Vec<String>,
}

#[derive(Clone, Debug, Default)]
pub struct KnowledgeCatalog {
    pub notes: Vec<KnowledgeNote>,
    pub warning: Option<String>,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct KnowledgeLink {
    pub id: String,
    pub note_id: String,
    pub object_id: String,
    pub object_type: String,
    pub author: String,
    pub at: String,
    #[serde(default)]
    pub reason: String,
}

#[derive(Clone, Debug)]
pub struct KnowledgeRef {
    pub note_id: String,
    pub title: String,
    pub summary: String,
    pub link: String,
    pub source: String,
    pub reason: String,
    pub object_type: String,
    pub author: String,
    pub at: String,
    pub state: String,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct SuggestionState {
    pub id: String,
    pub note_id: String,
    pub object_id: String,
    pub object_type: String,
    pub state: String,
    pub author: String,
    pub at: String,
    #[serde(default)]
    pub reason: String,
}

#[derive(Clone, Debug, Default)]
pub struct KnowledgeRefsStore {
    pub catalog: KnowledgeCatalog,
    pub links: Vec<KnowledgeLink>,
    pub suggestion_states: Vec<SuggestionState>,
    pub revision: u64,
    pub updated_at: String,
    pub updated_by: String,
    pub warning: Option<String>,
    links_warning: Option<String>,
}

fn norm(text: &str) -> String {
    text.to_lowercase().replace('ё', "е").split_whitespace().collect::<Vec<_>>().join(" ")
}

fn norm_words(text: &str) -> Vec<String> {
    let mut out = Vec::new();
    let mut cur = String::new();
    for ch in norm(text).chars() {
        if ch.is_alphanumeric() { cur.push(ch); }
        else if !cur.is_empty() { out.push(std::mem::take(&mut cur)); }
    }
    if !cur.is_empty() { out.push(cur); }
    out
}

fn valid_note(note: &KnowledgeNote) -> Result<(), String> {
    if note.id.trim().is_empty() || note.title.trim().is_empty() {
        return Err("заметка: пустые id/title".into());
    }
    for item in note.tags.iter().chain(note.aliases.iter()).chain(note.topic_tags.iter())
        .chain(note.task_refs.iter()).chain(note.goal_refs.iter())
    {
        if item.trim().is_empty() { return Err(format!("заметка {}: пустая ссылка/тег", note.id)); }
    }
    Ok(())
}

impl KnowledgeCatalog {
    pub fn from_json_str(raw: &str) -> Result<Self, String> {
        let value: serde_json::Value = serde_json::from_str(raw).map_err(|e| format!("knowledge.json не разобран: {e}"))?;
        let notes = value.get("notes").and_then(|v| v.as_array())
            .ok_or_else(|| "knowledge.json: ожидался объект с notes[]".to_string())?;
        let mut out = Vec::new();
        let mut ids = BTreeSet::new();
        for (i, raw_note) in notes.iter().enumerate() {
            let note: KnowledgeNote = serde_json::from_value(raw_note.clone())
                .map_err(|e| format!("knowledge.json notes[{i}]: {e}"))?;
            valid_note(&note).map_err(|e| format!("knowledge.json notes[{i}]: {e}"))?;
            if !ids.insert(note.id.clone()) { return Err(format!("knowledge.json: дублируется id {}", note.id)); }
            out.push(note);
        }
        Ok(Self { notes: out, warning: None })
    }

    pub fn load(path: &Path) -> Self {
        match fs::read_to_string(path) {
            Ok(raw) => match Self::from_json_str(&raw) {
                Ok(cat) => cat,
                Err(err) => Self { notes: Vec::new(), warning: Some(err) },
            },
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => Self::default(),
            Err(err) => Self { notes: Vec::new(), warning: Some(format!("не прочитать {}: {err}", path.display())) },
        }
    }

    pub fn by_id(&self, id: &str) -> Option<&KnowledgeNote> {
        self.notes.iter().find(|n| n.id == id)
    }
}

pub const KNOWLEDGE_SCHEMA: &str = "herness.knowledge.r1";

/// T-356: working note body (long working docs, not only atomic cards) — additive fields for KB R1.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq, Default)]
pub struct WorkingNoteDoc {
    #[serde(default)] pub schema: String,
    #[serde(default)] pub notes: Vec<serde_json::Value>,
}

/// T-356 (D-143): заметка как рабочий документ — заголовок + тело; связи с целями/задачами
/// опциональны (unplaced allowed — min-1-link revoked owner decision 19.12). Управляет
/// data/knowledge-notes.json (append/upsert), не переписывая чужой каталог knowledge.json.
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct WorkingNote {
    pub id: String,
    pub title: String,
    #[serde(default)] pub summary: String,
    #[serde(default)] pub body: String,
    #[serde(default)] pub tags: Vec<String>,
    #[serde(default)] pub goal_refs: Vec<String>,
    #[serde(default)] pub task_refs: Vec<String>,
    /// Владелец 20.12.2026: связи с другими заметками (id заметок) — для графа.
    #[serde(default)] pub linked_notes: Vec<String>,
    /// Владелец 20.12.2026: папки/темы, к которым относится заметка (имена).
    #[serde(default)] pub folders: Vec<String>,
    /// Владелец 20.12.2026: прикреплена ли папка/тема к задаче как база знаний/инструмент.
    #[serde(default)] pub folder_task_refs: Vec<String>,
    pub author: String,
    pub created_at: String,
    #[serde(default)] pub revisions: Vec<NoteRevision>,
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct NoteRevision {
    pub at: String,
    pub title: String,
    pub body: String,
}

pub struct KnowledgeStore {
    pub path: PathBuf,
    pub notes: Vec<WorkingNote>,
    pub warning: Option<String>,
}

impl KnowledgeStore {
    pub fn load(path: impl AsRef<Path>) -> Self {
        let path = path.as_ref().to_path_buf();
        match fs::read_to_string(&path) {
            Ok(text) => match serde_json::from_str::<Vec<WorkingNote>>(&text) {
                Ok(notes) => {
                    let mut seen = BTreeSet::new();
                    for n in &notes {
                        if n.id.trim().is_empty() || n.title.trim().is_empty() {
                            return Self { path, notes: Vec::new(), warning: Some("knowledge-notes.json: пустой id/заголовок".into()) };
                        }
                        if !seen.insert(n.id.clone()) {
                            return Self { path, notes: Vec::new(), warning: Some(format!("knowledge-notes.json: дублируется id {}", n.id)) };
                        }
                    }
                    Self { path, notes, warning: None }
                }
                Err(e) => Self { path, notes: Vec::new(), warning: Some(format!("knowledge-notes.json не разобран: {e}")) },
            },
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => Self { path, notes: Vec::new(), warning: None },
            Err(e) => Self { notes: Vec::new(), warning: Some(format!("не прочитать {}: {e}", path.display())), path },
        }
    }

    fn persist(&self) -> Result<(), String> {
        let text = serde_json::to_string_pretty(&self.notes).map_err(|e| e.to_string())?;
        if let Some(parent) = self.path.parent() { fs::create_dir_all(parent).map_err(|e| e.to_string())?; }
        let tmp = self.path.with_extension(format!("json.{}.tmp", crate::room::rand_hex(6)));
        fs::write(&tmp, text).map_err(|e| e.to_string())?;
        fs::rename(&tmp, &self.path).map_err(|e| { let _ = fs::remove_file(&tmp); e.to_string() })
    }

    /// Новая рабочая заметка: связи с целью/задачей НЕ обязательны (unplaced allowed).
    pub fn add_note(&mut self, title: &str, body: &str, tags: Vec<String>, goal_refs: Vec<String>, task_refs: Vec<String>, author: &str) -> Result<WorkingNote, String> {
        let title = title.trim();
        if title.is_empty() { return Err("заголовок заметки пустой".into()); }
        let id = format!("note-{}", crate::room::rand_hex(6));
        let now = crate::cells::now_local();
        let note = WorkingNote { id, title: title.to_string(), summary: String::new(), body: body.trim().to_string(), tags, goal_refs, task_refs, linked_notes: Vec::new(), folders: Vec::new(), folder_task_refs: Vec::new(), author: if author.trim().is_empty() { "owner".into() } else { author.trim().to_string() }, created_at: now.clone(), revisions: vec![NoteRevision { at: now, title: title.to_string(), body: body.trim().to_string() }] };
        self.notes.push(note.clone());
        self.persist()?;
        Ok(note)
    }

    /// Связать заметку с целью/задачей (добавляет ссылки; пустое допустимо).
    pub fn link_goal(&mut self, note_id: &str, goal_id: &str) -> Result<(), String> {
        let n = self.notes.iter_mut().find(|n| n.id == note_id).ok_or_else(|| format!("заметка {note_id} не найдена"))?;
        if !goal_id.trim().is_empty() && !n.goal_refs.iter().any(|g| g == goal_id) { n.goal_refs.push(goal_id.to_string()); }
        self.persist()
    }
    pub fn link_task(&mut self, note_id: &str, task_id: &str) -> Result<(), String> {
        let n = self.notes.iter_mut().find(|n| n.id == note_id).ok_or_else(|| format!("заметка {note_id} не найдена"))?;
        if !task_id.trim().is_empty() && !n.task_refs.iter().any(|t| t == task_id) { n.task_refs.push(task_id.to_string()); }
        self.persist()
    }

    /// Отвязать заметку от цели (крестик на связи). Сохраняет файл.
    pub fn unlink_goal(&mut self, note_id: &str, goal_id: &str) -> Result<bool, String> {
        let n = self.notes.iter_mut().find(|n| n.id == note_id).ok_or_else(|| format!("заметка {note_id} не найдена"))?;
        let before = n.goal_refs.len();
        n.goal_refs.retain(|g| g != goal_id);
        let changed = n.goal_refs.len() != before;
        if changed { self.persist()?; }
        Ok(changed)
    }
    /// Связать/развязать две заметки (двусторонняя связь, дедуп). link_note is id of other note.
    pub fn link_notes(&mut self, a_id: &str, b_id: &str) -> Result<bool, String> {
        if a_id == b_id || b_id.trim().is_empty() || a_id.trim().is_empty() { return Ok(false); }
        let exists_a = self.notes.iter().any(|n| n.id == a_id);
        let exists_b = self.notes.iter().any(|n| n.id == b_id);
        if !exists_a || !exists_b { return Err("заметка для связи не найдена".into()); }
        let mut changed = false;
        {
            let a = self.notes.iter_mut().find(|n| n.id == a_id).unwrap();
            if !a.linked_notes.iter().any(|x| x == b_id) { a.linked_notes.push(b_id.to_string()); changed = true; }
        }
        {
            let b = self.notes.iter_mut().find(|n| n.id == b_id).unwrap();
            if !b.linked_notes.iter().any(|x| x == a_id) { b.linked_notes.push(a_id.to_string()); changed = true; }
        }
        if changed { self.persist()?; }
        Ok(changed)
    }
    pub fn unlink_notes(&mut self, a_id: &str, b_id: &str) -> Result<bool, String> {
        let mut changed = false;
        for (id, other) in [(a_id, b_id), (b_id, a_id)] {
            if let Some(n) = self.notes.iter_mut().find(|n| n.id == id) {
                let before = n.linked_notes.len(); n.linked_notes.retain(|x| x != other); changed |= before != n.linked_notes.len();
            }
        }
        if changed { self.persist()?; }
        Ok(changed)
    }
    /// Поместить заметку в папку/тему (имя папки — строка). Создаёт папку логически (хранится в заметке), дубли не добавляет.
    pub fn add_to_folder(&mut self, note_id: &str, folder: &str) -> Result<bool, String> {
        let folder = folder.trim();
        if folder.is_empty() { return Err("имя папки пустое".into()); }
        let n = self.notes.iter_mut().find(|n| n.id == note_id).ok_or_else(|| format!("заметка {note_id} не найдена"))?;
        if n.folders.iter().any(|f| f == folder) { return Ok(false); }
        n.folders.push(folder.to_string()); self.persist()?; Ok(true)
    }
    pub fn remove_from_folder(&mut self, note_id: &str, folder: &str) -> Result<bool, String> {
        let n = self.notes.iter_mut().find(|n| n.id == note_id).ok_or_else(|| format!("заметка {note_id} не найдена"))?;
        let before = n.folders.len(); n.folders.retain(|f| f != folder);
        let changed = n.folders.len() != before; if changed { self.persist()?; } Ok(changed)
    }
    /// Все имена папок (уникальные, отсортированы).
    pub fn folders(&self) -> Vec<String> {
        let mut out: Vec<String> = self.notes.iter().flat_map(|n| n.folders.iter().cloned()).collect();
        out.sort(); out.dedup(); out
    }
    /// Прикрепить ВСЮ папку к задаче как базу знаний/инструмент: каждая заметка папки получает task_ref (если ещё нет).
    pub fn attach_folder_to_task(&mut self, folder: &str, task_id: &str) -> Result<usize, String> {
        if task_id.trim().is_empty() { return Err("task_id пустой".into()); }
        let mut count = 0usize;
        for n in self.notes.iter_mut() {
            if n.folders.iter().any(|f| f == folder) && !n.task_refs.iter().any(|t| t == task_id) {
                n.task_refs.push(task_id.to_string()); count += 1;
            }
        }
        if count > 0 { self.persist()?; }
        Ok(count)
    }
    pub fn detach_folder_from_task(&mut self, folder: &str, task_id: &str) -> Result<usize, String> {
        let mut count = 0usize;
        for n in self.notes.iter_mut() {
            if n.folders.iter().any(|f| f == folder) {
                let before = n.task_refs.len(); n.task_refs.retain(|t| t != task_id);
                if n.task_refs.len() != before { count += 1; }
            }
        }
        if count > 0 { self.persist()?; }
        Ok(count)
    }

    pub fn search(&self, query: &str) -> Vec<&WorkingNote> {
        let q = query.trim().to_lowercase();
        if q.is_empty() { return self.notes.iter().collect(); }
        self.notes.iter().filter(|n| n.title.to_lowercase().contains(&q) || n.body.to_lowercase().contains(&q) || n.tags.iter().any(|t| t.to_lowercase().contains(&q))).collect()
    }
}

impl Default for KnowledgeStore { fn default() -> Self { Self { path: PathBuf::new(), notes: Vec::new(), warning: None } } }

impl KnowledgeNote {
    pub fn terms(&self) -> Vec<String> {
        let mut terms = Vec::new();
        for raw in self.tags.iter().chain(self.topic_tags.iter()).chain(self.aliases.iter()) {
            let t = norm(raw);
            if !t.is_empty() && !terms.contains(&t) { terms.push(t); }
        }
        terms.sort();
        terms
    }
}

pub fn auto_matches(note: &KnowledgeNote, object_text: &str) -> Vec<String> {
    let normalized = norm(object_text);
    let words: BTreeSet<String> = norm_words(object_text).into_iter().collect();
    let mut matched = Vec::new();
    for term in note.terms() {
        let term_words = norm_words(&term);
        if term_words.is_empty() { continue; }
        let hit = if term_words.len() == 1 {
            let t = &term_words[0];
            words.contains(t) || words.iter().any(|w| {
                w.starts_with(t.as_str()) || (t.len() >= 5 && w.len() >= 5 && t.starts_with(w.as_str()))
            })
        } else {
            normalized.contains(&term)
        };
        if hit { matched.push(term); }
    }
    matched
}

fn valid_links(links: &[KnowledgeLink]) -> Result<(), String> {
    let mut ids = BTreeSet::new();
    let mut seen = BTreeSet::new();
    for link in links {
        if link.id.trim().is_empty() || link.note_id.trim().is_empty() || link.object_id.trim().is_empty() {
            return Err("ссылка: пустые id/note_id/object_id".into());
        }
        if link.object_type != "task" && link.object_type != "goal" {
            return Err(format!("ссылка {}: object_type должен task|goal", link.id));
        }
        if link.author != "owner" && link.author != "agent" && link.author != "worker" && link.author != "lead" {
            return Err(format!("ссылка {}: неизвестный author", link.id));
        }
        if link.at.trim().is_empty() { return Err(format!("ссылка {}: пустой at", link.id)); }
        if !ids.insert(link.id.clone()) { return Err(format!("ссылка {}: id повторяется", link.id)); }
        let key = (link.note_id.clone(), link.object_id.clone());
        if !seen.insert(key) { return Err(format!("ссылка {}: повторная связь note↔object", link.id)); }
    }
    Ok(())
}

fn valid_states(states: &[SuggestionState]) -> Result<(), String> {
    let mut ids = BTreeSet::new();
    for row in states {
        if row.id.trim().is_empty() || row.note_id.trim().is_empty() || row.object_id.trim().is_empty() {
            return Err("пустые поля suggestion_state".into());
        }
        if row.object_type != "task" && row.object_type != "goal" {
            return Err("object_type должен task|goal".into());
        }
        if !matches!(row.state.as_str(), "suggested" | "confirmed" | "rejected") {
            return Err("state должен suggested|confirmed|rejected".into());
        }
        if row.at.trim().is_empty() { return Err("пустой at".into()); }
        if !ids.insert(row.id.clone()) { return Err("id suggestion_state повторяется".into()); }
    }
    Ok(())
}

impl KnowledgeRefsStore {
    pub fn load(knowledge_path: &Path, refs_path: &Path) -> Self {
        let catalog = KnowledgeCatalog::load(knowledge_path);
        let mut out = Self { catalog, links: Vec::new(), suggestion_states: Vec::new(),
            revision: 0, updated_at: String::new(), updated_by: "owner".into(),
            warning: None, links_warning: None };
        if let Some(w) = out.catalog.warning.take() { out.warning = Some(w); }
        match fs::read_to_string(refs_path) {
            Ok(raw) => {
                match serde_json::from_str::<serde_json::Value>(&raw) {
                    Ok(value) => {
                        let schema_ok = value.get("schema").and_then(|v| v.as_str()) == Some(REFS_SCHEMA);
                        let links_value = value.get("links").cloned().unwrap_or(serde_json::Value::Null);
                        let parsed: Result<Vec<KnowledgeLink>, _> = serde_json::from_value(links_value);
                        let states_parsed: Result<Vec<SuggestionState>, _> = serde_json::from_value(
                            value.get("suggestion_states").cloned().unwrap_or_else(|| serde_json::json!([])));
                        let states_valid: Result<Vec<SuggestionState>, String> = match states_parsed {
                            Ok(s) => valid_states(&s).map(|_| s).map_err(|e| e.to_string()),
                            Err(e) => Err(e.to_string()),
                        };
                        out.revision = value.get("revision").and_then(|v| v.as_u64()).unwrap_or(0);
                        out.updated_at = value.get("updated_at").and_then(|v| v.as_str()).unwrap_or("").to_string();
                        out.updated_by = value.get("updated_by").and_then(|v| v.as_str()).unwrap_or("owner").to_string();
                        match (schema_ok, parsed, states_valid) {
                            (true, Ok(links), Ok(states)) => match valid_links(&links) {
                                Ok(()) => { out.links = links; out.suggestion_states = states; }
                                Err(e) => out.links_warning = Some(format!("knowledgerefs.json не прошёл проверку: {e}")),
                            },
                            (false, _, _) => out.links_warning = Some(format!("knowledgerefs.json: schema должен {REFS_SCHEMA}")),
                            (_, Err(e), _) => out.links_warning = Some(format!("knowledgerefs.json не разобран: {e}")),
                            (_, _, Err(e)) => out.links_warning = Some(format!("knowledgerefs.json suggestion_states: {e}")),
                        }
                    }
                    Err(e) => out.links_warning = Some(format!("knowledgerefs.json не разобран: {e}")),
                }
            }
            Err(err) if err.kind() == std::io::ErrorKind::NotFound => {}
            Err(err) => out.links_warning = Some(format!("не прочитать {}: {err}", refs_path.display())),
        }
        if let Some(w) = out.links_warning.take() {
            out.warning = Some(match out.warning.take() { Some(prev) => format!("{prev}; {w}"), None => w });
        }
        out
    }

    pub fn links_for_object(&self, object_id: &str) -> Vec<&KnowledgeLink> {
        self.links.iter().filter(|l| l.object_id == object_id).collect()
    }

    pub fn links_for_note(&self, note_id: &str) -> Vec<&KnowledgeLink> {
        self.links.iter().filter(|l| l.note_id == note_id).collect()
    }

    pub fn relevant_refs(&self, object_id: &str, object_text: &str, object_type: &str) -> Vec<KnowledgeRef> {
        let mut rows: Vec<KnowledgeRef> = Vec::new();
        let mut seen: BTreeSet<String> = BTreeSet::new();
        for link in self.links_for_object(object_id) {
            seen.insert(link.note_id.clone());
            match self.catalog.by_id(&link.note_id) {
                Some(note) => rows.push(KnowledgeRef {
                    note_id: note.id.clone(), title: note.title.clone(), summary: note.summary.clone(),
                    link: note.link.clone(), source: "explicit".into(),
                    reason: if link.reason.trim().is_empty() { "явная связь".into() } else { link.reason.clone() },
                    object_type: link.object_type.clone(), author: link.author.clone(), at: link.at.clone(),
                    state: "confirmed".into(),
                }),
                None => rows.push(KnowledgeRef {
                    note_id: link.note_id.clone(), title: "(заметка не найдена)".into(), summary: String::new(),
                    link: String::new(), source: "explicit".into(),
                    reason: if link.reason.trim().is_empty() { "явная связь; заметка отсутствует в каталоге".into() } else { link.reason.clone() },
                    object_type: link.object_type.clone(), author: link.author.clone(), at: link.at.clone(),
                    state: "confirmed".into(),
                }),
            }
        }
        for note in &self.catalog.notes {
            let refs = if object_type == "goal" { &note.goal_refs } else { &note.task_refs };
            if refs.iter().any(|r| r == object_id) && seen.insert(note.id.clone()) {
                rows.push(KnowledgeRef {
                    note_id: note.id.clone(), title: note.title.clone(), summary: note.summary.clone(),
                    link: note.link.clone(), source: "note_ref".into(),
                    reason: format!("явная обратная ссылка {object_type}.refs в заметке"),
                    object_type: object_type.into(), author: "note".into(), at: String::new(),
                    state: "confirmed".into(),
                });
            }
        }
        for st in &self.suggestion_states {
            if st.object_id != object_id || st.object_type != object_type { continue; }
            if self.suggestion_state(&st.note_id, object_id) != "confirmed" || seen.contains(&st.note_id) { continue; }
            if let Some(note) = self.catalog.by_id(&st.note_id) {
                seen.insert(note.id.clone());
                rows.push(KnowledgeRef {
                    note_id: note.id.clone(), title: note.title.clone(), summary: note.summary.clone(),
                    link: note.link.clone(), source: "confirmed".into(),
                    reason: if st.reason.trim().is_empty() { "авто-совпадение подтверждено владельцем".into() }
                            else { format!("авто-совпадение подтверждено владельцем: {}", st.reason) },
                    object_type: object_type.into(), author: st.author.clone(), at: st.at.clone(),
                    state: "confirmed".into(),
                });
            }
        }
        for note in &self.catalog.notes {
            if seen.contains(&note.id) { continue; }
            let st = self.suggestion_state(&note.id, object_id);
            if st == "rejected" || st == "confirmed" { continue; }
            let matched = auto_matches(note, object_text);
            if !matched.is_empty() {
                rows.push(KnowledgeRef {
                    note_id: note.id.clone(), title: note.title.clone(), summary: note.summary.clone(),
                    link: note.link.clone(), source: "suggestion".into(),
                    reason: format!("совпадение по теме/тегам/алиасам: {}", matched.join(", ")),
                    object_type: object_type.into(), author: "deterministic".into(), at: String::new(),
                    state: "suggested".into(),
                });
            }
        }
        rows.sort_by(|a, b| {
            let sa = if a.source == "suggestion" { 1 } else { 0 };
            let sb = if b.source == "suggestion" { 1 } else { 0 };
            (sa, norm(&a.title), a.note_id.clone()).cmp(&(sb, norm(&b.title), b.note_id.clone()))
        });
        rows
    }

    pub fn suggestion_state(&self, note_id: &str, object_id: &str) -> String {
        let mut latest = "suggested".to_string();
        for row in &self.suggestion_states {
            if row.note_id == note_id && row.object_id == object_id { latest = row.state.clone(); }
        }
        latest
    }

    fn save_to(&self, path: &Path) -> Result<(), String> {
        let payload = serde_json::json!({
            "schema": REFS_SCHEMA, "revision": self.revision, "updated_at": self.updated_at,
            "updated_by": self.updated_by, "links": self.links, "suggestion_states": self.suggestion_states
        });
        let text = serde_json::to_string_pretty(&payload).map_err(|e| e.to_string())? + "\n";
        if let Some(parent) = path.parent() { fs::create_dir_all(parent).map_err(|e| e.to_string())?; }
        let tmp = path.with_extension("json.tmp");
        fs::write(&tmp, text).map_err(|e| format!("не записать {}: {e}", tmp.display()))?;
        fs::rename(&tmp, path).map_err(|e| { let _ = fs::remove_file(&tmp); format!("не заменить {}: {e}", path.display()) })
    }

    pub fn append_explicit(&mut self, path: &Path, note_id: &str, object_id: &str, object_type: &str,
                           author: &str, reason: &str) -> Result<(), String> {
        if self.catalog.by_id(note_id).is_none() { return Err(format!("{note_id}: заметка не найдена")); }
        if self.links.iter().any(|l| l.note_id == note_id && l.object_id == object_id) {
            return Ok(());
        }
        let now = crate::goal_map::now_utc();
        let id = format!("kr-ui-{}", crate::room::rand_hex(8));
        self.links.push(KnowledgeLink { id, note_id: note_id.into(), object_id: object_id.into(),
            object_type: object_type.into(), author: author.into(), at: now.clone(),
            reason: if reason.trim().is_empty() { "прикреплён владельцем".into() } else { reason.into() } });
        self.revision += 1; self.updated_at = now; self.updated_by = author.into();
        self.save_to(path)
    }

    pub fn confirm_suggestion(&mut self, path: &Path, note_id: &str, object_id: &str,
                              object_type: &str, author: &str, reason: &str) -> Result<(), String> {
        self.append_explicit(path, note_id, object_id, object_type, author,
                             if reason.trim().is_empty() { "авто-совпадение подтверждено владельцем" } else { reason })?;
        self.record_state(path, note_id, object_id, object_type, "confirmed", author, reason)
    }

    pub fn reject_suggestion(&mut self, path: &Path, note_id: &str, object_id: &str,
                             object_type: &str, author: &str, reason: &str) -> Result<(), String> {
        self.record_state(path, note_id, object_id, object_type, "rejected", author, reason)
    }

    fn record_state(&mut self, path: &Path, note_id: &str, object_id: &str, object_type: &str,
                    state: &str, author: &str, reason: &str) -> Result<(), String> {
        let now = crate::goal_map::now_utc();
        let id = format!("ks-ui-{}", crate::room::rand_hex(8));
        self.suggestion_states.push(SuggestionState { id, note_id: note_id.into(), object_id: object_id.into(),
            object_type: object_type.into(), state: state.into(), author: author.into(), at: now.clone(),
            reason: if reason.trim().is_empty() {
                if state == "rejected" { "отклонено владельцем".into() } else { "подтверждено владельцем".into() }
            } else { reason.into() } });
        self.revision += 1; self.updated_at = now; self.updated_by = author.into();
        self.save_to(path)
    }

    pub fn backlinks(&self, note_id: &str) -> Vec<(String, String, String, String)> {
        let mut out = Vec::new();
        for link in self.links_for_note(note_id) {
            out.push((link.object_id.clone(), link.object_type.clone(), "explicit".into(),
                      if link.reason.trim().is_empty() { "явная связь".into() } else { link.reason.clone() }));
        }
        if let Some(note) = self.catalog.by_id(note_id) {
            for obj in &note.task_refs {
                if !out.iter().any(|x| &x.0 == obj) {
                    out.push((obj.clone(), "task".into(), "note_ref".into(), "task_refs в заметке".into()));
                }
            }
            for obj in &note.goal_refs {
                if !out.iter().any(|x| &x.0 == obj) {
                    out.push((obj.clone(), "goal".into(), "note_ref".into(), "goal_refs в заметке".into()));
                }
            }
        }
        out.sort_by(|a, b| (if a.2 == "suggestion" { 1 } else { 0 }, &a.0).cmp(&(if b.2 == "suggestion" { 1 } else { 0 }, &b.0)));
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn catalog() -> KnowledgeCatalog {
        KnowledgeCatalog::from_json_str(r#"{"notes":[
          {"id":"k-harness","title":"Харнесы","summary":"справочник","tags":["harness","интерфейс"],"aliases":["интерфейс harness"],"link":"notes/harness.md","task_refs":["T-360"],"goal_refs":["g-root"]},
          {"id":"k-garden","title":"Садоводство","tags":["сад","полив"],"aliases":["огород"],"link":"notes/garden.md","future_field":1}
        ]}"#).unwrap()
    }

    #[test]
    fn deterministic_tag_alias_match_no_false_positive() {
        let cat = catalog();
        let text = "Harness интерфейс: справочники по теме";
        assert!(auto_matches(&cat.notes[0], text).contains(&"harness".to_string()));
        assert!(auto_matches(&cat.notes[0], text).contains(&"интерфейс".to_string()));
        assert!(auto_matches(&cat.notes[1], text).is_empty());
        assert_eq!(auto_matches(&cat.notes[0], text), auto_matches(&cat.notes[0], text));
    }

    #[test]
    fn explicit_and_note_side_refs_with_reasons() {
        let dir = std::env::temp_dir().join(format!("herness-kr-test-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        let k = dir.join(KNOWLEDGE_FILE); let r = dir.join(REFS_FILE);
        fs::write(&k, r#"{"notes":[{"id":"k-harness","title":"Харнесы","summary":"s","tags":["harness","интерфейс"],"task_refs":["T-2"],"link":"notes/harness.md"}]}"#).unwrap();
        fs::write(&r, r#"{"schema":"herness.knowledgerefs.r1","links":[{"id":"kr-1","note_id":"k-harness","object_id":"T-1","object_type":"task","author":"agent","at":"2026-12-19T01:00:00Z","reason":"явно для интерфейса"}]}"#).unwrap();
        let store = KnowledgeRefsStore::load(&k, &r);
        let refs = store.relevant_refs("T-1", "Harness интерфейс", "task");
        assert_eq!(refs.len(), 1);
        assert_eq!(refs[0].source, "explicit");
        assert!(refs[0].reason.contains("явно"));
        let refs2 = store.relevant_refs("T-2", "Harness интерфейс", "task");
        assert_eq!(refs2[0].source, "note_ref");
        let refs3 = store.relevant_refs("g-root", "интерфейс", "goal");
        assert_eq!(refs3.len(), 1);
        assert_eq!(refs3[0].source, "suggestion");
        assert_eq!(store.backlinks("k-harness").len(), 2);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn bad_catalog_or_links_visible_warning_no_panics() {
        let dir = std::env::temp_dir().join(format!("herness-kr-bad-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        let k = dir.join(KNOWLEDGE_FILE); let r = dir.join(REFS_FILE);
        fs::write(&k, "{bad").unwrap();
        fs::write(&r, "{bad").unwrap();
        let store = KnowledgeRefsStore::load(&k, &r);
        assert!(store.warning.is_some());
        assert!(store.relevant_refs("T-1", "harness", "task").is_empty());
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn owner_confirm_reject_attach_and_state_persist() {
        let dir = std::env::temp_dir().join(format!("herness-kr-owner-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        let k = dir.join(KNOWLEDGE_FILE); let r = dir.join(REFS_FILE);
        fs::write(&k, r#"{"notes":[
          {"id":"k-harness","title":"Харнесы","summary":"s","tags":["harness","интерфейс"],"link":"notes/harness.md"},
          {"id":"k-other","title":"Другое","tags":["other"],"link":"notes/other.md"}
        ]}"#).unwrap();
        let mut store = KnowledgeRefsStore::load(&k, &r);
        let initial = store.relevant_refs("T-1", "Harness интерфейс", "task");
        assert_eq!(initial.len(), 1);
        assert_eq!(initial[0].source, "suggestion");
        assert_eq!(initial[0].state, "suggested");
        store.reject_suggestion(&r, "k-harness", "T-1", "task", "owner", "не по теме").unwrap();
        let after_reject = KnowledgeRefsStore::load(&k, &r);
        assert!(after_reject.relevant_refs("T-1", "Harness интерфейс", "task").is_empty());
        assert_eq!(after_reject.suggestion_state("k-harness", "T-1"), "rejected");
        let mut store = KnowledgeRefsStore::load(&k, &r);
        store.confirm_suggestion(&r, "k-harness", "T-1", "task", "owner", "подтвердил").unwrap();
        let after_confirm = KnowledgeRefsStore::load(&k, &r);
        let refs = after_confirm.relevant_refs("T-1", "Harness интерфейс", "task");
        assert!(refs.iter().any(|x| x.note_id == "k-harness" && x.source == "explicit" && x.state == "confirmed"));
        assert_eq!(after_confirm.suggestion_state("k-harness", "T-1"), "confirmed");
        let mut store = KnowledgeRefsStore::load(&k, &r);
        store.append_explicit(&r, "k-other", "T-1", "task", "owner", "прикреплено владельцем").unwrap();
        let after_attach = KnowledgeRefsStore::load(&k, &r);
        assert!(after_attach.links_for_object("T-1").iter().any(|l| l.note_id == "k-other"));
        let _ = fs::remove_dir_all(&dir);
    }
}

#[cfg(test)]
mod t356_working_notes_tests {
    use super::*;
    #[test]
    fn t356_working_note_unplaced_then_links_and_search() {
        let dir = std::env::temp_dir().join(format!("herness-ui-t356-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join("knowledge-notes.json");
        let mut store = KnowledgeStore::load(&path);
        assert!(store.notes.is_empty());
        // unplaced allowed: no goal/task links required
        let note = store.add_note("Длинный рабочий документ", "тело заметки про harness", vec!["harness".into()], vec![], vec![], "owner").unwrap();
        assert!(note.goal_refs.is_empty() && note.task_refs.is_empty());
        assert_eq!(note.revisions.len(), 1);
        // persisted and reloadable with strict fields
        let re = KnowledgeStore::load(&path);
        assert_eq!(re.notes.len(), 1);
        assert_eq!(re.notes[0].title, "Длинный рабочий документ");
        assert!(re.warning.is_none());
        // links to task and goal are optional additions
        let mut store = re;
        store.link_goal(&note.id, "g-1").unwrap();
        store.link_task(&note.id, "T-1").unwrap();
        store.link_goal(&note.id, "g-1").unwrap(); // idempotent, no dup
        assert_eq!(store.notes[0].goal_refs, vec!["g-1".to_string()]);
        assert_eq!(store.notes[0].task_refs, vec!["T-1".to_string()]);
        // search by title/body/tag
        assert_eq!(store.search("harness").len(), 1);
        assert_eq!(store.search("рабочий").len(), 1);
        assert_eq!(store.search("").len(), 1);
        assert!(store.search("нет такого").is_empty());
        // empty title rejected
        assert!(store.add_note("  ", "x", vec![], vec![], vec![], "owner").is_err());
        // unknown strict field rejected on load
        fs::write(&path, r#"[{"id":"n1","title":"t","body":"b","author":"a","created_at":"now","revisions":[],"bogus":1}]"#).unwrap();
        let bad = KnowledgeStore::load(&path);
        assert!(bad.warning.is_some() && bad.notes.is_empty());
        let _ = fs::remove_dir_all(&dir);
    }
}
