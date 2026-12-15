//! Модель данных клиента: ячейки (главная + сабагенты), сессии, чаты, настройки.
//!
//! Сразу заложено под task-6: `sessions`, `schedules`, `goals`, `settings` (модель/усилие/root/upstream)
//! уже в `state.json`; чат — append-only JSONL. Главная ячейка (`main`) читает/пишет
//! `<root>/intake/history.jsonl` (совместимо с room_ui.py и приёмкой), дочерние — `data/chats/<id>.jsonl`.
//!
//! Структура каталога ячеек (черновик под task-5):
//!   state.json: { version, settings, cells:[{id,name,role,parent,created_at}], active_cell,
//!                 sessions:[{id,cell_id,title,file,...}], active_sessions:{cell_id: session_id},
//!                 schedules:[], goals:[] }
//!   `file = "@root-history"` — главная ячейка = `<root>/intake/history.jsonl`; иначе путь в `data/`.

use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};

pub const MAIN_CELL_ID: &str = "main";
pub const MAIN_SESSION_ID: &str = "main-default";
pub const ROOT_HISTORY_MARKER: &str = "@root-history";

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct ChatRow {
    #[serde(default)]
    pub task: String,
    #[serde(default)]
    pub answer: String,
    #[serde(default)]
    pub verdict: String,
    #[serde(default)]
    pub seconds: f64,
    #[serde(default)]
    pub at: String,
}

pub fn read_rows(path: &Path) -> Vec<ChatRow> {
    let Ok(text) = fs::read_to_string(path) else {
        return Vec::new();
    };
    text.lines()
        .filter_map(|line| {
            let line = line.trim();
            if line.is_empty() {
                None
            } else {
                serde_json::from_str::<ChatRow>(line).ok()
            }
        })
        .collect()
}

pub fn append_row(path: &Path, row: &ChatRow) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("не создать {}: {e}", parent.display()))?;
    }
    let line = serde_json::to_string(row).map_err(|e| e.to_string())?;
    let mut file = fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(path)
        .map_err(|e| format!("не записать {}: {e}", path.display()))?;
    writeln!(file, "{line}").map_err(|e| format!("запись {}: {e}", path.display()))
}

fn one() -> u32 {
    1
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct CellMeta {
    pub id: String,
    pub name: String,
    #[serde(default)]
    pub role: String,
    #[serde(default)]
    pub parent: Option<String>,
    #[serde(default)]
    pub created_at: String,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct SessionMeta {
    pub id: String,
    pub cell_id: String,
    #[serde(default)]
    pub title: String,
    #[serde(default)]
    pub created_at: String,
    #[serde(default)]
    pub updated_at: String,
    /// `@root-history` для главной ячейки; иначе путь относительно `<data>/`.
    #[serde(default)]
    pub file: String,
}

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct Settings {
    #[serde(default)]
    pub root: String,
    #[serde(default)]
    pub model: String,
    #[serde(default)]
    pub reasoning_effort: String,
    #[serde(default)]
    pub bridge_port: u16,
    #[serde(default)]
    pub upstream: String,
}

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct StateFile {
    #[serde(default = "one")]
    pub version: u32,
    #[serde(default)]
    pub settings: Settings,
    #[serde(default)]
    pub cells: Vec<CellMeta>,
    #[serde(default)]
    pub active_cell: String,
    #[serde(default)]
    pub sessions: Vec<SessionMeta>,
    #[serde(default)]
    pub active_sessions: HashMap<String, String>,
    /// Заготовка task-6: расписание/цели (пока пусто; правки — датированными блоками).
    #[serde(default)]
    pub schedules: Vec<serde_json::Value>,
    #[serde(default)]
    pub goals: Vec<serde_json::Value>,
}

pub struct Store {
    pub path: PathBuf,
    pub state: StateFile,
}

impl Store {
    pub fn load(data_dir: &Path, root: &Path) -> Store {
        let path = data_dir.join("state.json");
        let mut state: StateFile = fs::read_to_string(&path)
            .ok()
            .and_then(|text| serde_json::from_str(&text).ok())
            .unwrap_or_default();
        if state.version == 0 {
            state.version = 1;
        }
        if state.settings.root.is_empty() {
            state.settings.root = root.to_string_lossy().to_string();
        }
        if state.settings.model.is_empty() {
            state.settings.model = crate::bridge::MODEL.to_string();
        }
        if state.settings.reasoning_effort.is_empty() {
            state.settings.reasoning_effort = "high".to_string();
        }
        if state.settings.bridge_port == 0 {
            state.settings.bridge_port = crate::bridge::BRIDGE_PORT;
        }
        if state.settings.upstream.is_empty() {
            state.settings.upstream = crate::bridge::UPSTREAM.to_string();
        }
        if !state.cells.iter().any(|c| c.id == MAIN_CELL_ID) {
            state.cells.insert(
                0,
                CellMeta {
                    id: MAIN_CELL_ID.to_string(),
                    name: "Главная".to_string(),
                    role: "lead".to_string(),
                    parent: None,
                    created_at: crate::room::now_local(),
                },
            );
        }
        if !state.sessions.iter().any(|s| s.id == MAIN_SESSION_ID) {
            state.sessions.insert(
                0,
                SessionMeta {
                    id: MAIN_SESSION_ID.to_string(),
                    cell_id: MAIN_CELL_ID.to_string(),
                    title: "Главная".to_string(),
                    created_at: crate::room::now_local(),
                    updated_at: crate::room::now_local(),
                    file: ROOT_HISTORY_MARKER.to_string(),
                },
            );
        }
        if !state.cells.iter().any(|c| c.id == state.active_cell) {
            state.active_cell = MAIN_CELL_ID.to_string();
        }
        // каждая ячейка обязана иметь сессию; active_sessions указывает на существующую сессию ячейки
        let cells_snapshot: Vec<CellMeta> = state.cells.clone();
        for cell in &cells_snapshot {
            if !state.sessions.iter().any(|s| s.cell_id == cell.id) {
                let sid = format!("{}-default", cell.id);
                let file = if cell.id == MAIN_CELL_ID {
                    ROOT_HISTORY_MARKER.to_string()
                } else {
                    format!("chats/{}.jsonl", cell.id)
                };
                state.sessions.push(SessionMeta {
                    id: sid.clone(),
                    cell_id: cell.id.clone(),
                    title: cell.name.clone(),
                    created_at: crate::room::now_local(),
                    updated_at: crate::room::now_local(),
                    file,
                });
            }
            let fallback = state
                .sessions
                .iter()
                .find(|s| s.cell_id == cell.id)
                .map(|s| s.id.clone())
                .unwrap_or_default();
            let valid = state
                .active_sessions
                .get(&cell.id)
                .map(|sid| state.sessions.iter().any(|s| &s.id == sid && s.cell_id == cell.id))
                .unwrap_or(false);
            if !valid {
                state.active_sessions.insert(cell.id.clone(), fallback);
            }
        }
        Store { path, state }
    }

    pub fn save(&self) -> Result<(), String> {
        if let Some(parent) = self.path.parent() {
            fs::create_dir_all(parent).map_err(|e| format!("не создать {}: {e}", parent.display()))?;
        }
        let text = serde_json::to_string_pretty(&self.state).map_err(|e| e.to_string())?;
        fs::write(&self.path, text + "\n").map_err(|e| format!("не записать {}: {e}", self.path.display()))
    }

    pub fn active_session(&self, cell_id: &str) -> Option<&SessionMeta> {
        let sid = self.state.active_sessions.get(cell_id)?;
        self.state.sessions.iter().find(|s| &s.id == sid && s.cell_id == cell_id)
    }

    /// Файл чата активной сессии ячейки (для главной — `<root>/intake/history.jsonl`).
    pub fn session_path(&self, data_dir: &Path, root: &Path, cell_id: &str) -> PathBuf {
        match self.active_session(cell_id) {
            Some(session) if session.file == ROOT_HISTORY_MARKER => {
                root.join("intake").join("history.jsonl")
            }
            Some(session) if !session.file.is_empty() => data_dir.join(&session.file),
            _ => {
                if cell_id == MAIN_CELL_ID {
                    root.join("intake").join("history.jsonl")
                } else {
                    data_dir.join("chats").join(format!("{cell_id}.jsonl"))
                }
            }
        }
    }

    /// Локальная ячейка-сабагент (вкладка с тем же агентом комнаты; механика task-5 — позже).
    pub fn create_subagent(&mut self) -> Result<CellMeta, String> {
        let n = self
            .state
            .cells
            .iter()
            .filter(|c| c.role == "subagent")
            .count()
            + 1;
        let id = format!("sub-{}-{}", n, crate::room::rand_hex(4));
        let meta = CellMeta {
            id: id.clone(),
            name: format!("Сабагент {n}"),
            role: "subagent".to_string(),
            parent: Some(MAIN_CELL_ID.to_string()),
            created_at: crate::room::now_local(),
        };
        self.state.cells.push(meta.clone());
        let sid = format!("{id}-default");
        let now = crate::room::now_local();
        self.state.sessions.push(SessionMeta {
            id: sid.clone(),
            cell_id: id.clone(),
            title: meta.name.clone(),
            created_at: now.clone(),
            updated_at: now,
            file: format!("chats/{id}.jsonl"),
        });
        self.state.active_sessions.insert(id.clone(), sid);
        self.state.active_cell = id;
        self.save()?;
        Ok(meta)
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum CellStatus {
    Idle,
    Running,
    Ready,
    Error,
}

impl CellStatus {
    pub fn label(self) -> &'static str {
        match self {
            CellStatus::Idle => "idle",
            CellStatus::Running => "работает",
            CellStatus::Ready => "готов",
            CellStatus::Error => "ошибка",
        }
    }
}

#[derive(Clone, Debug)]
pub struct Cell {
    pub id: String,
    pub name: String,
    pub role: String,
    pub parent: Option<String>,
    pub chat_path: PathBuf,
    pub rows: Vec<ChatRow>,
    pub running: bool,
    pub last_error: Option<String>,
    pub notice: Option<String>,
    pub input: String,
}

impl Cell {
    pub fn from_meta(meta: &CellMeta, chat_path: PathBuf) -> Cell {
        let rows = read_rows(&chat_path);
        Cell {
            id: meta.id.clone(),
            name: meta.name.clone(),
            role: meta.role.clone(),
            parent: meta.parent.clone(),
            chat_path,
            rows,
            running: false,
            last_error: None,
            notice: None,
            input: String::new(),
        }
    }

    pub fn status(&self) -> CellStatus {
        if self.running {
            CellStatus::Running
        } else if self.last_error.is_some() {
            CellStatus::Error
        } else if self.rows.is_empty() {
            CellStatus::Idle
        } else {
            CellStatus::Ready
        }
    }

    pub fn is_main(&self) -> bool {
        self.id == MAIN_CELL_ID
    }

    pub fn last_row(&self) -> Option<&ChatRow> {
        self.rows.last()
    }
}

pub fn load_cells(store: &Store, root: &Path, data_dir: &Path) -> Vec<Cell> {
    store
        .state
        .cells
        .iter()
        .map(|meta| {
            let path = store.session_path(data_dir, root, &meta.id);
            Cell::from_meta(meta, path)
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("herness-ui-test-{tag}-{}", crate::room::rand_hex(6)));
        let _ = fs::create_dir_all(&dir);
        dir
    }

    #[test]
    fn append_and_read_rows_tolerates_corrupt_tail() {
        let dir = temp_dir("rows");
        let path = dir.join("chat.jsonl");
        let row = ChatRow {
            task: "Сколько строк в NOT-CLAIMED.md?".to_string(),
            answer: "35 — NC-019".to_string(),
            verdict: "PASS".to_string(),
            seconds: 20.2,
            at: "2026-12-15T11:00:00".to_string(),
        };
        append_row(&path, &row).expect("append");
        let mut file = fs::OpenOptions::new().append(true).open(&path).unwrap();
        writeln!(file, "{{\"task\": \"обрыв").unwrap();
        let rows = read_rows(&path);
        assert_eq!(rows.len(), 1);
        assert_eq!(rows[0].answer, "35 — NC-019");
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn store_loads_main_cell_and_creates_subagent_session() {
        let data = temp_dir("store-data");
        let root = temp_dir("store-root");
        let mut store = Store::load(&data, &root);
        assert_eq!(store.state.cells[0].id, MAIN_CELL_ID);
        assert_eq!(
            store.session_path(&data, &root, MAIN_CELL_ID),
            root.join("intake").join("history.jsonl")
        );
        let meta = store.create_subagent().expect("create subagent");
        assert_eq!(meta.role, "subagent");
        assert_eq!(meta.parent.as_deref(), Some(MAIN_CELL_ID));
        let child_path = store.session_path(&data, &root, &meta.id);
        assert!(child_path.starts_with(&data));
        // состояние должно пережить перезагрузку
        let reloaded = Store::load(&data, &root);
        assert!(reloaded.state.cells.iter().any(|c| c.id == meta.id));
        assert_eq!(reloaded.state.active_cell, meta.id);
        let _ = fs::remove_dir_all(&data);
        let _ = fs::remove_dir_all(&root);
    }
}
