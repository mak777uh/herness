//! herness-ui — десктоп-клиент и оркестратор herness-агента (комната QEMU + мост Alibaba).
//!
//! Крейт вне herness-репо. Библиотека держит логику (без GUI), бинарники:
//!   * `herness-ui`  — окно (eframe/egui);
//!   * `herness-cli` — headless диагностика (--check / --ask / --bridge).
//!
//! Данные клиента: `%HERNESS_UI_HOME%\data\state.json` (сессии/ячейки/настройки, заготовка
//! под goal/расписание/вложения), чаты дочерних ячеек — `data\chats\<cell>.jsonl`,
//! главная ячейка читает/пишет `<root>\intake\history.jsonl` (совместимо с room_ui.py).

pub mod actions;
pub mod a11y;
pub mod ask_user;
pub mod attach;
pub mod board;
pub mod bridge;
pub mod cells;
pub mod composer;
pub mod dense_tasks;
pub mod live;
pub mod metrics;
pub mod plan;
pub mod focus;
pub mod goal_graph;
pub mod gtd;
pub mod goal_map;
pub mod human;
pub mod human_errors;
pub mod room;
pub mod safe_mode;
pub mod schedule;
pub mod self_spawn;
pub mod stream;
pub mod taskqueue;
pub mod taskcomments;
pub mod taskhistory;
pub mod knowledge_refs;
pub mod safety;
pub mod attention;
pub mod assignments;
pub mod autopool;
pub mod taskpassports;
pub mod away;
pub mod theme;
pub mod typography;
pub mod ui_modules;
pub mod worker;

use std::io::Write;
use std::path::PathBuf;

/// Домашний каталог-наследие (локальная сборка до task-33): только для одноразовой миграции.
pub const APP_HOME_FALLBACK: &str = r"C:\111\herness-ui-rs";
/// Имя каталога в `%LOCALAPPDATA%` (портативный дефолт релиза, task-33).
pub const APP_HOME_DIRNAME: &str = "herness-ui";
pub const RUNTIME_PYTHON_CMD: &str = include_str!("../runtime/python.cmd");
pub const RUNTIME_SITECUSTOMIZE: &str = include_str!("../runtime/sitecustomize.py");
pub const RUNTIME_VISION_PROBE: &str = include_str!("../runtime/vision_probe.py");

/// Домашний каталог клиента: `HERNESS_UI_HOME` → `%LOCALAPPDATA%\herness-ui` → `<папка exe>\herness-ui-home`.
/// Если новый дом пуст, а старая локальная сборка (`C:\111\herness-ui-rs`) есть — один раз
/// переносим `data/` и `runtime/` (state, сессии, доска, настройки), чтобы не потерять данные.
pub fn app_home() -> PathBuf {
    if let Some(value) = std::env::var_os("HERNESS_UI_HOME") {
        return PathBuf::from(value);
    }
    let home = if let Some(local) = std::env::var_os("LOCALAPPDATA") {
        PathBuf::from(local).join(APP_HOME_DIRNAME)
    } else {
        std::env::current_exe()
            .ok()
            .and_then(|exe| exe.parent().map(|dir| dir.join("herness-ui-home")))
            .unwrap_or_else(|| PathBuf::from("herness-ui-home"))
    };
    migrate_legacy_home(&home);
    home
}

fn copy_dir_files(from: &std::path::Path, to: &std::path::Path) -> usize {
    let mut copied = 0usize;
    let Ok(entries) = std::fs::read_dir(from) else {
        return 0;
    };
    for entry in entries.flatten() {
        let src = entry.path();
        let dst = to.join(entry.file_name());
        if src.is_dir() {
            if std::fs::create_dir_all(&dst).is_ok() {
                copied += copy_dir_files(&src, &dst);
            }
        } else if std::fs::copy(&src, &dst).is_ok() {
            copied += 1;
        }
    }
    copied
}

/// Одноразовая миграция из локального `C:\111\herness-ui-rs` в новый дом (не перезаписывает
/// существующие данные; ничего не удаляет в старом месте).
fn migrate_legacy_home(home: &std::path::Path) {
    if home.join("data").join("state.json").exists() {
        return;
    }
    let legacy = std::path::Path::new(APP_HOME_FALLBACK);
    if !legacy.join("data").join("state.json").exists() {
        return;
    }
    let _ = std::fs::create_dir_all(home);
    let mut copied = 0usize;
    for sub in ["data", "runtime"] {
        let src = legacy.join(sub);
        if src.is_dir() {
            let dst = home.join(sub);
            let _ = std::fs::create_dir_all(&dst);
            copied += copy_dir_files(&src, &dst);
        }
    }
    let marker = home.join(".migrated-from-legacy");
    let _ = std::fs::write(
        &marker,
        format!(
            "{} legacy={} files={}\n",
            chrono::Local::now().format("%Y-%m-%dT%H:%M:%S"),
            APP_HOME_FALLBACK,
            copied
        ),
    );
}

pub fn runtime_dir() -> PathBuf {
    app_home().join("runtime")
}

pub fn data_dir() -> PathBuf {
    app_home().join("data")
}

pub fn logs_dir() -> PathBuf {
    app_home().join("logs")
}

pub fn default_root() -> PathBuf {
    if let Some(value) = std::env::var_os("HERNESS_ROOT") {
        return PathBuf::from(value);
    }
    // Наследие локальной сборки, если присутствует; иначе — портативный root в домашнем каталоге.
    let legacy = PathBuf::from(r"C:\111\herness");
    if legacy.exists() {
        return legacy;
    }
    app_home().join("herness")
}

/// Написать строку в `logs/client.log` (без секретов).
pub fn log_line(message: &str) {
    let dir = logs_dir();
    let _ = std::fs::create_dir_all(&dir);
    if let Ok(mut file) = std::fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(dir.join("client.log"))
    {
        let _ = writeln!(
            file,
            "{} {}",
            chrono::Local::now().format("%Y-%m-%d %H:%M:%S"),
            message
        );
    }
}

/// Гарантировать runtime-шим (python.cmd + sitecustomize.py) в `runtime_dir()`.
///
/// Шим нужен только потому, что WSL default user mak777uh без CAP_SYS_ADMIN не может
/// `mount -o loop` в build_room.py/extract_journal.py; tracked-файлы herness не меняются.
pub fn ensure_runtime(runtime: &std::path::Path) -> Result<(), String> {
    std::fs::create_dir_all(runtime).map_err(|e| format!("не создать {}: {e}", runtime.display()))?;
    let cmd_path = runtime.join("python.cmd");
    let need_cmd = std::fs::read_to_string(&cmd_path)
        .map(|t| t.replace("\r\n", "\n") != RUNTIME_PYTHON_CMD.replace("\r\n", "\n"))
        .unwrap_or(true);
    if need_cmd {
        let text = RUNTIME_PYTHON_CMD.replace("\r\n", "\n").replace('\n', "\r\n");
        std::fs::write(&cmd_path, text).map_err(|e| format!("не записать {}: {e}", cmd_path.display()))?;
    }
    let site_path = runtime.join("sitecustomize.py");
    let need_site = std::fs::read_to_string(&site_path)
        .map(|t| t != RUNTIME_SITECUSTOMIZE)
        .unwrap_or(true);
    if need_site {
        std::fs::write(&site_path, RUNTIME_SITECUSTOMIZE)
            .map_err(|e| format!("не записать {}: {e}", site_path.display()))?;
    }
    let vision_path = runtime.join("vision_probe.py");
    let need_vision = std::fs::read_to_string(&vision_path)
        .map(|t| t != RUNTIME_VISION_PROBE)
        .unwrap_or(true);
    if need_vision {
        std::fs::write(&vision_path, RUNTIME_VISION_PROBE)
            .map_err(|e| format!("не записать {}: {e}", vision_path.display()))?;
    }
    Ok(())
}
