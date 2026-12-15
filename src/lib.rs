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
pub mod attach;
pub mod board;
pub mod bridge;
pub mod cells;
pub mod metrics;
pub mod room;
pub mod schedule;
pub mod theme;
pub mod worker;

use std::io::Write;
use std::path::PathBuf;

pub const APP_HOME_FALLBACK: &str = r"C:\111\herness-ui-rs";
pub const RUNTIME_PYTHON_CMD: &str = include_str!("../runtime/python.cmd");
pub const RUNTIME_SITECUSTOMIZE: &str = include_str!("../runtime/sitecustomize.py");
pub const RUNTIME_VISION_PROBE: &str = include_str!("../runtime/vision_probe.py");

pub fn app_home() -> PathBuf {
    std::env::var_os("HERNESS_UI_HOME")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from(APP_HOME_FALLBACK))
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
    std::env::var_os("HERNESS_ROOT")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from(r"C:\111\herness"))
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
