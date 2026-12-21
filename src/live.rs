//! Живые состояния задач (task-38, D-57 / DESIGN-SYSTEM.md §«Живые состояния задач»):
//! логика анимации/иконок/таймера без egui — её проверяют unit-тесты.
//! Спиннер: кольцо 12 px, дуга primary #F9FAFB (НЕ синяя), ~1.1 с/оборот, только
//! active + visible + не reduced-motion; completed — зелёная галочка #4ED17E + «Готово».

use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};

/// Период оборота спиннера, мс (D-57: ~1.1 с).
pub const SPINNER_MS: u64 = 1100;
/// Внешний диаметр спиннера, логические px (D-57: 10–12 px).
pub const SPINNER_SIZE: f32 = 12.0;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum StatusKind {
    Active,
    Done,
    Pending,
    Blocked,
}

/// Статус → вид значка/подписи. Неизвестные значения — нейтральные (pending).
pub fn status_kind(status: &str) -> StatusKind {
    match status {
        "in_progress" | "needs_revision" => StatusKind::Active,
        "completed" | "accepted" => StatusKind::Done,
        "blocked" | "rejected" => StatusKind::Blocked,
        // T-347: submitted/verified — работа сдана, ждёт проверку/приёмку.
        "submitted" | "verified" => StatusKind::Pending,
        _ => StatusKind::Pending,
    }
}

/// Подпись состояния (D-57: не только цвет — и иконка, и текст).
pub fn status_caption(status: &str) -> &'static str {
    match status {
        "in_progress" => "В работе",
        "completed" => "Готово",
        "blocked" => "Заблокировано",
        "pending" => "Ожидает",
        // T-347 staged acceptance statuses.
        "submitted" => "На проверке",
        "verified" => "Проверено",
        "accepted" => "Принято",
        "rejected" => "Отклонено",
        "needs_revision" => "На доработке",
        _ => "Ожидает",
    }
}

/// Крутить ли спиннер: только active И видимо И не reduced-motion.
/// `visible` — группа раскрыта, вкладка «Задачи» активна, окно не свёрнуто.
pub fn should_animate(status: &str, visible: bool, reduce_motion: bool) -> bool {
    status_kind(status) == StatusKind::Active && visible && !reduce_motion
}

/// Угол дуги спиннера, радианы [0, 2π): один оборот за SPINNER_MS (~1.1 с).
pub fn spinner_angle(elapsed_ms: u64) -> f32 {
    let phase = (elapsed_ms % SPINNER_MS) as f32 / SPINNER_MS as f32;
    phase * std::f32::consts::TAU
}

/// Длительность в формате m:ss (или h:mm:ss для ≥1 ч); отрицательное → "0:00".
pub fn format_duration(secs: i64) -> String {
    let s = secs.max(0);
    let (h, m, sec) = (s / 3600, (s % 3600) / 60, s % 60);
    if h > 0 {
        format!("{h}:{m:02}:{sec:02}")
    } else {
        format!("{m}:{sec:02}")
    }
}

/// Таймер работы для in_progress: от claimed_at до now (локальное ISO "YYYY-MM-DDTHH:MM:SS").
/// Нет/битая дата → None (в UI «—», не выдумываем 0:00). Формат m:ss / h:mm:ss.
pub fn work_timer(claimed_at: Option<&str>, now_iso: &str) -> Option<String> {
    let claimed = claimed_at?;
    let start = chrono::NaiveDateTime::parse_from_str(claimed.trim(), "%Y-%m-%dT%H:%M:%S").ok()?;
    let now = chrono::NaiveDateTime::parse_from_str(now_iso.trim(), "%Y-%m-%dT%H:%M:%S")
        .unwrap_or_else(|_| chrono::Local::now().naive_local());
    Some(format_duration((now - start).num_seconds()))
}

/// Dev-env `HERNESS_UI_AUTO_ASK` (D-42): один автоматический прогон за запуск для
/// smoke/E2E через UI (main-ячейка, тот же `send_selected()`), по умолчанию выключен.
/// Текст обрезается по краям; пустой/пробельный = выключено; второй `take_once()` → None.
#[derive(Clone, Debug, Default)]
pub struct AutoAsk {
    task: Option<String>,
    used: bool,
}

impl AutoAsk {
    pub fn from_env(raw: Option<&str>) -> Self {
        let task = raw
            .map(|s| s.trim())
            .filter(|s| !s.is_empty())
            .map(|s| s.to_string());
        AutoAsk { task, used: false }
    }

    pub fn pending(&self) -> bool {
        !self.used && self.task.is_some()
    }

    pub fn text(&self) -> Option<&str> {
        self.task.as_deref()
    }

    /// Отдать задачу ровно один раз; повторный вызов (или после cancel) → None.
    pub fn take_once(&mut self) -> Option<String> {
        if self.used {
            return None;
        }
        self.used = true;
        self.task.take()
    }

    /// Отменить (например, комната явно не готова) — больше не пытаемся в этом запуске.
    pub fn cancel(&mut self) {
        self.used = true;
        self.task = None;
    }
}

/// Single-flight lock для `HERNESS_UI_AUTO_ASK`/UI-smoke (D-42/D-55/D-63): защита от гонки
/// двух экземпляров GUI. Lockfile создаётся атомарно (`create_new`) в `<root>\intake\` (если
/// есть intake) или в `data\auto-ask.lock`; содержит pid/время (без секретов). Второй экземпляр
/// с AUTO_ASK видит живой pid → НЕ отправляет (лог/ошибка). Живой владелец удаляет файл при
/// `ask finish`; мёртвый pid или старый (>60 с) битый файл считаются stale и снимаются.
#[derive(Clone, Debug)]
pub struct AutoAskLock {
    path: PathBuf,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum LockError {
    Busy(Option<u32>),
    Io(String),
}

impl AutoAskLock {
    /// Где держать lock: общий для комнаты `<root>\intake\.auto-ask.lock`, иначе data-dir.
    pub fn path_for(root: &Path, data_dir: &Path) -> PathBuf {
        let intake = root.join("intake");
        if intake.is_dir() {
            intake.join(".auto-ask.lock")
        } else {
            data_dir.join("auto-ask.lock")
        }
    }

    /// Атомарно взять lock. Err(Busy(pid)) — другой живой экземпляр держит прогон.
    pub fn acquire(path: &Path) -> Result<AutoAskLock, LockError> {
        if let Some(parent) = path.parent() {
            let _ = fs::create_dir_all(parent);
        }
        let body = serde_json::json!({
            "pid": std::process::id(),
            "at": crate::cells::now_local(),
            "kind": "auto-ask",
        })
        .to_string();
        for attempt in 0..2 {
            match fs::OpenOptions::new()
                .write(true)
                .create_new(true)
                .open(path)
            {
                Ok(mut file) => {
                    let _ = file.write_all(body.as_bytes());
                    let _ = file.sync_all();
                    return Ok(AutoAskLock {
                        path: path.to_path_buf(),
                    });
                }
                Err(err) if err.kind() == std::io::ErrorKind::AlreadyExists => {
                    let stale = lock_is_stale(path);
                    if stale && attempt == 0 {
                        let _ = fs::remove_file(path);
                        continue;
                    }
                    return Err(LockError::Busy(lock_pid(path)));
                }
                Err(err) => return Err(LockError::Io(err.to_string())),
            }
        }
        Err(LockError::Busy(lock_pid(path)))
    }

    pub fn path(&self) -> &Path {
        &self.path
    }

    /// Отпустить lock (удалить файл). Идемпотентно; ошибки игнорируются.
    pub fn release(self) {
        let _ = fs::remove_file(&self.path);
    }
}

/// pid из lock-файла (None — файл битый/пустой/без pid).
pub fn lock_pid(path: &Path) -> Option<u32> {
    let text = fs::read_to_string(path).ok()?;
    let value: serde_json::Value = serde_json::from_str(&text).ok()?;
    value
        .get("pid")
        .and_then(|v| v.as_u64())
        .map(|p| p as u32)
}

/// Stale: pid мёртв; либо файл битый и старше 60 с. Живой pid — не stale.
pub fn lock_is_stale(path: &Path) -> bool {
    match lock_pid(path) {
        Some(pid) => !pid_alive(pid),
        None => {
            let age = fs::metadata(path)
                .ok()
                .and_then(|m| m.modified().ok())
                .and_then(|t| t.elapsed().ok());
            age.map(|a| a.as_secs() > 60).unwrap_or(true)
        }
    }
}

/// Жив ли процесс (Windows: OpenProcess + GetExitCodeProcess == STILL_ACTIVE).
#[cfg(target_os = "windows")]
fn pid_alive(pid: u32) -> bool {
    if pid == 0 {
        return false;
    }
    #[link(name = "kernel32")]
    extern "system" {
        fn OpenProcess(access: u32, inherit: i32, pid: u32) -> *mut core::ffi::c_void;
        fn CloseHandle(handle: *mut core::ffi::c_void) -> i32;
        fn GetExitCodeProcess(handle: *mut core::ffi::c_void, code: *mut u32) -> i32;
    }
    const PROCESS_QUERY_LIMITED_INFORMATION: u32 = 0x1000;
    const STILL_ACTIVE: u32 = 259;
    let handle = unsafe { OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid) };
    if handle.is_null() {
        return false;
    }
    let mut code: u32 = 0;
    let ok = unsafe { GetExitCodeProcess(handle, &mut code) };
    unsafe {
        CloseHandle(handle);
    }
    ok != 0 && code == STILL_ACTIVE
}

#[cfg(not(target_os = "windows"))]
fn pid_alive(_pid: u32) -> bool {
    false
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn spinner_only_active_visible_not_reduced() {
        assert!(should_animate("in_progress", true, false));
        assert!(!should_animate("in_progress", true, true), "reduced-motion → статичный значок");
        assert!(!should_animate("in_progress", false, false), "не видимо → не крутим");
        assert!(!should_animate("completed", true, false), "completed не крутится");
        assert!(!should_animate("pending", true, false));
        assert!(!should_animate("blocked", true, false));
        assert!(!should_animate("", true, false));
    }

    #[test]
    fn spinner_period_is_about_one_second_one_turn() {
        assert_eq!(SPINNER_MS, 1100);
        assert!((10.0..=12.0).contains(&SPINNER_SIZE));
        assert!((spinner_angle(0) - 0.0).abs() < 1e-6);
        let half = spinner_angle(550);
        assert!((half - std::f32::consts::PI).abs() < 1e-4, "половина периода = π");
        let full = spinner_angle(1100);
        assert!(full < 1e-4 || (std::f32::consts::TAU - full) < 1e-4, "полный период = 2π (mod)");
        let q = spinner_angle(275);
        assert!((q - std::f32::consts::FRAC_PI_2).abs() < 1e-4);
        assert!(spinner_angle(10) < spinner_angle(300), "монотонно в пределах оборота");
        assert!((spinner_angle(1100 + 275) - q).abs() < 1e-4, "периодичность");
    }

    #[test]
    fn timer_formats_and_handles_missing() {
        assert_eq!(format_duration(0), "0:00");
        assert_eq!(format_duration(137), "2:17");
        assert_eq!(format_duration(59), "0:59");
        assert_eq!(format_duration(3661), "1:01:01");
        assert_eq!(format_duration(-5), "0:00");
        assert_eq!(
            work_timer(None, "2026-12-15T13:30:00"),
            None,
            "нет claimed_at → «—», не 0:00"
        );
        assert_eq!(work_timer(Some("bad-date"), "2026-12-15T13:30:00"), None);
        assert_eq!(
            work_timer(Some("2026-12-15T13:27:43"), "2026-12-15T13:30:00"),
            Some("2:17".to_string())
        );
        assert_eq!(
            work_timer(Some("2026-12-15T12:30:00"), "2026-12-15T13:30:00"),
            Some("1:00:00".to_string())
        );
    }

    #[test]
    fn captions_carry_status_without_color() {
        assert_eq!(status_kind("in_progress"), StatusKind::Active);
        assert_eq!(status_kind("completed"), StatusKind::Done);
        assert_eq!(status_kind("pending"), StatusKind::Pending);
        assert_eq!(status_kind("blocked"), StatusKind::Blocked);
        assert_eq!(status_kind("что-то"), StatusKind::Pending);
        assert_eq!(status_caption("in_progress"), "В работе");
        assert_eq!(status_caption("completed"), "Готово");
        assert_eq!(status_caption("pending"), "Ожидает");
        assert_eq!(status_caption("blocked"), "Заблокировано");
    }

    #[test]
    fn auto_ask_off_by_default_and_once_per_launch() {
        let mut off = AutoAsk::from_env(None);
        assert!(!off.pending());
        assert_eq!(off.text(), None);
        assert_eq!(off.take_once(), None);
        let mut blank = AutoAsk::from_env(Some("   \t\n "));
        assert!(!blank.pending(), "пустой/пробельный текст = выключено");
        assert_eq!(blank.take_once(), None);
        let mut one = AutoAsk::from_env(Some("  Сколько строк в NOT-CLAIMED.md?  "));
        assert!(one.pending());
        assert_eq!(one.text(), Some("Сколько строк в NOT-CLAIMED.md?"));
        assert_eq!(
            one.take_once(),
            Some("Сколько строк в NOT-CLAIMED.md?".to_string())
        );
        assert!(!one.pending(), "один прогон за запуск");
        assert_eq!(one.take_once(), None, "второй раз не отправляем");
        let mut cancelled = AutoAsk::from_env(Some("задача"));
        cancelled.cancel();
        assert!(!cancelled.pending());
        assert_eq!(cancelled.take_once(), None);
    }

    #[test]
    fn auto_ask_lock_is_single_flight_and_recovers_stale() {
        let dir = std::env::temp_dir().join(format!(
            "herness-autoask-lock-test-{}-{}",
            std::process::id(),
            chrono::Local::now().timestamp_millis()
        ));
        let _ = fs::remove_dir_all(&dir);
        let root = dir.join("root");
        fs::create_dir_all(root.join("intake")).unwrap();
        let path = AutoAskLock::path_for(&root, &dir);
        assert_eq!(path, root.join("intake").join(".auto-ask.lock"));
        let lock = AutoAskLock::acquire(&path).expect("первый экземпляр берёт lock");
        assert_eq!(lock_pid(&path), Some(std::process::id()));
        let second = AutoAskLock::acquire(&path);
        match second {
            Err(LockError::Busy(Some(pid))) => assert_eq!(pid, std::process::id()),
            other => panic!("второй экземпляр должен получить Busy(живой pid), а не {other:?}"),
        }
        lock.release();
        assert!(!path.exists(), "release удаляет lock");
        // мёртвый pid → stale, lock перехватывается
        fs::write(&path, r#"{"pid": 4294967290, "kind": "auto-ask"}"#).unwrap();
        let lock2 = AutoAskLock::acquire(&path).expect("мёртвый pid = stale, можно взять");
        assert_eq!(lock_pid(&path), Some(std::process::id()));
        lock2.release();
        // битый свежий файл → Busy(None), не перехватываем (гонка на создание)
        fs::write(&path, "not-json").unwrap();
        match AutoAskLock::acquire(&path) {
            Err(LockError::Busy(None)) => {}
            other => panic!("битый свежий lock должен быть Busy(None), а не {other:?}"),
        }
        let _ = fs::remove_file(&path);
        // без intake → lock в data-dir
        let root2 = dir.join("root2");
        fs::create_dir_all(&root2).unwrap();
        let p2 = AutoAskLock::path_for(&root2, &dir);
        assert_eq!(p2, dir.join("auto-ask.lock"));
        let _ = fs::remove_dir_all(&dir);
    }
}
