//! Общая доска задач host-side (task-14, TASKBOARD.md): data/tasks.json + tasks-log.jsonl +
//! tasks-archive.jsonl. Атомарный claim через lock-файл (2 одновременных claim → ровно один).
//! Битый tasks.json — fail-closed (T-391): файл НЕ перезаписывается и не считается пустой доской.
//! Любая обычная мутация возвращает `recovery_required`; восстановление — только явно
//! владельцем подтверждённое `recover_restore_from_backup` / `recover_reset_empty`.

use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use crate::cells::now_local;
use crate::plan::{BoardPlan, PlanItem};

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct TaskResult {
    #[serde(default)]
    pub verdict: String,
    #[serde(default)]
    pub answer: String,
    #[serde(default)]
    pub run_id: String,
    #[serde(default)]
    pub evidence: String,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct BoardTask {
    pub id: String,
    pub subject: String,
    #[serde(default)]
    pub description: String,
    /// pending | in_progress | completed
    pub status: String,
    #[serde(default)]
    pub owner: Option<String>,
    #[serde(default)]
    pub created_by: String,
    #[serde(default)]
    pub created_at: String,
    #[serde(default)]
    pub claimed_at: Option<String>,
    #[serde(default)]
    pub completed_at: Option<String>,
    #[serde(default)]
    pub blocked_by: Vec<String>,
    #[serde(default)]
    pub result: Option<TaskResult>,
    #[serde(default = "default_priority")]
    pub priority: String,
    #[serde(default)]
    pub tags: Vec<String>,
    /// Сессия ячейки, в которой шёл прогон (для «открыть чат»).
    #[serde(default)]
    pub session_id: Option<String>,
    /// T-128: проект-владелец (главная ячейка). Старые задачи без поля → `main`.
    #[serde(default = "default_main_id")]
    pub main_id: String,
    /// T-152: optional agent checklist for this task (items + revision + updated_at).
    /// Old tasks without `plan` stay readable; UI only displays, never invents items.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub plan: Option<BoardPlan>,
    /// Shared lab/tasks board auto-dispatch flag (true = executor pulse may take it; false = manual only; None legacy).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub auto_dispatch: Option<bool>,
}

fn default_priority() -> String {
    "normal".to_string()
}

pub fn default_main_id() -> String {
    "main".to_string()
}

impl BoardTask {
    pub fn is_pending(&self) -> bool {
        self.status == "pending"
    }
    pub fn is_progress(&self) -> bool {
        self.status == "in_progress"
    }
    pub fn is_completed(&self) -> bool {
        self.status == "completed"
    }
    pub fn status_label(&self) -> &'static str {
        match self.status.as_str() {
            "pending" => "ожидает",
            "in_progress" => "в работе",
            "completed" => "выполнено",
            // T-347 staged acceptance statuses (forward-compatible labels).
            "submitted" => "на проверке",
            "verified" => "проверено",
            "accepted" => "принято",
            "rejected" => "отклонено",
            "needs_revision" => "на доработке",
            _ => "?",
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize, Default)]
pub struct BoardState {
    #[serde(default = "one")]
    pub version: u32,
    #[serde(default)]
    pub seq: u64,
    #[serde(default)]
    pub tasks: Vec<BoardTask>,
}

fn one() -> u32 {
    1
}

#[derive(Clone, Debug, Serialize, Deserialize)]
struct ArchivedTask {
    #[serde(flatten)]
    task: BoardTask,
    archived_at: String,
    archived_by: String,
}

fn now_secs() -> f64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or(0.0)
}

/// T-394 (H-008/F-66): владелец lock-файла — токен, PID и identity процесса; чужой live-процесс
/// или lock без доказуемо мёртвого владельца НЕ снимается по одному лишь mtime > 15 с.
#[derive(Clone)]
struct LockGuard {
    path: PathBuf,
    token: String,
}

impl Drop for LockGuard {
    fn drop(&mut self) {
        // снимаем только свой lock: если файл уже заменён чужой записью, не трогаем его
        if let Ok(text) = fs::read_to_string(&self.path) {
            if let Ok(v) = serde_json::from_str::<serde_json::Value>(&text) {
                if v.get("token").and_then(|t| t.as_str()) == Some(self.token.as_str()) {
                    let _ = fs::remove_file(&self.path);
                }
            }
        }
    }
}

fn lock_token() -> String {
    format!("{}-{}-{}", std::process::id(), now_secs() as i64, crate::room::rand_hex(10))
}

fn lock_body(token: &str) -> String {
    serde_json::json!({
        "pid": std::process::id(),
        "token": token,
        "started_secs": now_secs(),
        "exe": std::env::current_exe().ok().map(|p| p.display().to_string()).unwrap_or_default(),
    }).to_string()
}

#[cfg(windows)]
fn process_is_same_instance(pid: u32, _exe: &str) -> bool {
    // T-394: Windows: живой ли процесс с этим PID. Если PID существует — считаем владельца
    // живым (консервативно: не снимаем lock у работающего писателя даже старше 15 с).
    // Консервативно НЕ проверяем переиспользование PID как повод снять lock: лучше timeout,
    // чем удалить lock активного писателя.
    let mut handle = 0usize;
    const PROCESS_QUERY_LIMITED_INFORMATION: u32 = 0x1000;
    const STILL_ACTIVE: u32 = 259;
    unsafe {
        let h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid);
        handle = h as usize;
        if handle == 0 {
            return false;
        }
        let mut code: u32 = 0;
        let ok = GetExitCodeProcess(handle as *mut core::ffi::c_void, &mut code);
        let _ = GetExitCodeProcess;
        CloseHandle(handle as *mut core::ffi::c_void);
        ok != 0 && code == STILL_ACTIVE
    }
}

#[cfg(windows)]
#[link(name = "kernel32")]
extern "system" {
    fn OpenProcess(dwDesiredAccess: u32, bInheritHandle: i32, dwProcessId: u32) -> *mut core::ffi::c_void;
    fn GetExitCodeProcess(hProcess: *mut core::ffi::c_void, lpExitCode: *mut u32) -> i32;
    fn CloseHandle(hObject: *mut core::ffi::c_void) -> i32;
}

#[cfg(not(windows))]
fn process_is_same_instance(pid: u32, _exe: &str) -> bool {
    // Unix: /proc/<pid> существует → процесс жив (без разбора имени; консервативно)
    std::path::Path::new(&format!("/proc/{pid}")).exists()
}

/// Разбор lock-файла. Поддерживает старый формат (просто число PID) как «без токена»:
/// такой lock не может быть доказан мёртвым по mtime, но живой PID распознаём.
fn parse_lock_pid(text: &str) -> Option<u32> {
    let t = text.trim();
    if let Ok(v) = serde_json::from_str::<serde_json::Value>(t) {
        return v.get("pid").and_then(|p| p.as_u64()).map(|p| p as u32);
    }
    t.parse::<u32>().ok()
}

fn acquire_lock(path: &Path) -> Result<LockGuard, String> {
    let deadline = std::time::Instant::now() + Duration::from_secs(4);
    let token = lock_token();
    loop {
        match fs::OpenOptions::new().write(true).create_new(true).open(path) {
            Ok(mut fh) => {
                let body = lock_body(&token);
                let _ = fh.write_all(body.as_bytes());
                let _ = fh.sync_all();
                return Ok(LockGuard { path: path.to_path_buf(), token });
            }
            Err(err) if err.kind() == std::io::ErrorKind::AlreadyExists => {
                // T-394: снимаем ТОЛЬКО lock с доказанно мёртвым владельцем.
                // - mtime > 15 с больше не повод для удаления сам по себе;
                // - владелец с живым PID (и не мы сами) — не трогаем, ждём до deadline;
                // - lock без токена/PID (старый формат или мусор) — не доказуемо мёртвый,
                //   снимаем лишь если mtime старше гораздо большего порога (orphan grace 10 мин),
                //   иначе «доска занята другим процессом (lock)».
                if let Ok(text) = fs::read_to_string(path) {
                    let pid = parse_lock_pid(&text);
                    let age_secs = fs::metadata(path).ok().and_then(|m| m.modified().ok()).and_then(|t| t.elapsed().ok()).map(|d| d.as_secs_f64()).unwrap_or(0.0);
                    let stale_safe = match pid {
                        Some(p) if p == std::process::id() => {
                            // lock того же PID, но не наш (нет токена в нашем Guard): считаем
                            // его активным только если он не этот же поток; наш acquire держит
                            // один lock на операцию, вложенный not expected. Не снимаем живой PID.
                            false
                        }
                        Some(p) => !process_is_same_instance(p, "") && age_secs > 15.0,
                        None => age_secs > 600.0,
                    };
                    if stale_safe {
                        let _ = fs::remove_file(path);
                        continue;
                    }
                }
                if std::time::Instant::now() >= deadline {
                    return Err(format!("доска задач занята другим процессом (lock {})", path.display()));
                }
                std::thread::sleep(Duration::from_millis(10));
            }
            Err(err) => return Err(format!("не создать lock {}: {err}", path.display())),
        }
    }
}

/// T-394 (H-006/F-67): атомарная запись через уникальный tmp + fsync + rename.
/// Fixed `tasks.json.tmp` больше не используется — параллельные писатели не затирают tmp друга.
pub fn atomic_write_with_sha(path: &Path, bytes: &[u8], tag: &str) -> Result<String, String> {
    let dir = path.parent().unwrap_or_else(|| Path::new("."));
    fs::create_dir_all(dir).map_err(|e| format!("не создать {}: {e}", dir.display()))?;
    let name = path.file_name().and_then(|n| n.to_str()).unwrap_or("file");
    let tmp = dir.join(format!(".{name}.{}.{}.{tag}.tmp", std::process::id(), crate::room::rand_hex(8)));
    let res = (|| -> Result<(), String> {
        let mut f = fs::OpenOptions::new().write(true).create_new(true).open(&tmp)
            .map_err(|e| format!("не создать {}: {e}", tmp.display()))?;
        f.write_all(bytes).map_err(|e| format!("не записать {}: {e}", tmp.display()))?;
        f.sync_all().map_err(|e| format!("fsync {}: {e}", tmp.display()))?;
        drop(f);
        fs::rename(&tmp, path).map_err(|e| format!("не заменить {}: {e}", path.display()))
    })();
    if res.is_err() { let _ = fs::remove_file(&tmp); }
    res?;
    Ok(sha256_hex(bytes))
}

#[derive(Clone)]
pub struct BoardPaths {
    pub dir: PathBuf,
    pub tasks: PathBuf,
    pub log: PathBuf,
    pub archive: PathBuf,
    pub lock: PathBuf,
}

impl BoardPaths {
    pub fn new(data_dir: &Path) -> BoardPaths {
        BoardPaths {
            dir: data_dir.to_path_buf(),
            tasks: data_dir.join("tasks.json"),
            log: data_dir.join("tasks-log.jsonl"),
            archive: data_dir.join("tasks-archive.jsonl"),
            lock: data_dir.join("tasks.lock"),
        }
    }
}

/// T-391: код ошибки восстановления, чтобы UI/мутации отличали битую доску от обычного отказа.
pub const RECOVERY_REQUIRED: &str = "recovery_required";

/// `Err(msg)`: битый/нечитаемый tasks.json (не пустая доска!).
fn describe_corrupt(paths: &BoardPaths, detail: impl std::fmt::Display) -> String {
    format!(
        "{RECOVERY_REQUIRED}: {} ({detail}); доска не изменена — нужно восстановление из резервной копии",
        paths.tasks.display()
    )
}

/// Прочитать tasks.json; None — файла нет; Err — битый/пустой/нечитаемый. Fail-closed.
fn read_state(paths: &BoardPaths) -> Result<Option<BoardState>, String> {
    let text = match fs::read_to_string(&paths.tasks) {
        Ok(text) => text,
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => return Ok(None),
        Err(err) => return Err(describe_corrupt(paths, format!("не прочитать: {err}"))),
    };
    if text.trim().is_empty() {
        // T-391/F-65: пустой файл — не «пустая доска»: признак повреждения/сбоя записи.
        return Err(describe_corrupt(paths, "файл пустой"));
    }
    serde_json::from_str::<BoardState>(&text)
        .map(Some)
        .map_err(|err| describe_corrupt(paths, format!("json повреждён: {err}")))
}

fn write_state(paths: &BoardPaths, state: &BoardState) -> Result<(), String> {
    fs::create_dir_all(&paths.dir).map_err(|e| format!("не создать {}: {e}", paths.dir.display()))?;
    // JCS-подобный вид: ключи верхнего уровня отсортированы (seq, tasks, version); задачи — как есть.
    let mut obj = serde_json::Map::new();
    obj.insert("seq".to_string(), serde_json::json!(state.seq));
    obj.insert(
        "tasks".to_string(),
        serde_json::to_value(&state.tasks).map_err(|e| e.to_string())?,
    );
    obj.insert("version".to_string(), serde_json::json!(state.version));
    let value = serde_json::Value::Object(obj);
    let text = serde_json::to_string(&value).map_err(|e| e.to_string())?;
    let payload = format!("{text}\n");
    atomic_write_with_sha(&paths.tasks, payload.as_bytes(), "state").map(|_| ())
}

fn append_line(path: &Path, value: &serde_json::Value) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("не создать {}: {e}", parent.display()))?;
    }
    let mut file = fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(path)
        .map_err(|e| format!("не открыть {}: {e}", path.display()))?;
    let line = serde_json::to_string(value).map_err(|e| e.to_string())?;
    writeln!(file, "{line}").map_err(|e| format!("не записать {}: {e}", path.display()))?;
    // T-394: строка журнала/архива должна быть durable до продолжения операции
    file.sync_all().map_err(|e| format!("fsync {}: {e}", path.display()))
}

/// T-394 (H-006): идемпотентная допись архива с op_id. Повтор с тем же (op_id, task_id)
/// и payload не пишет дубль; другой payload под тем же id — конфликт (Err).
fn append_archive_once(path: &Path, op_id: &str, task: &serde_json::Value, entry: &serde_json::Value) -> Result<(), String> {
    if path.exists() {
        if let Ok(text) = fs::read_to_string(path) {
            for line in text.lines() {
                let Ok(v) = serde_json::from_str::<serde_json::Value>(line) else { continue };
                if v.get("op_id").and_then(|x| x.as_str()) == Some(op_id) {
                    let tid = task.get("id").and_then(|x| x.as_str()).unwrap_or("");
                    let same_task = v.get("id").and_then(|x| x.as_str()) == Some(tid);
                    return if same_task { Ok(()) } else { Err(format!("archive: op_id {op_id} уже записан для другой задачи")) };
                }
            }
        }
    }
    let _ = entry;
    append_line(path, task)
}

/// T-394: достать (task_id, envelope) из ранее записанной архивной строки для replay.
fn archived_entries_for_op(path: &Path, op_id: &str) -> Vec<serde_json::Value> {
    let mut out = Vec::new();
    if let Ok(text) = fs::read_to_string(path) {
        for line in text.lines() {
            if let Ok(v) = serde_json::from_str::<serde_json::Value>(line) {
                if v.get("op_id").and_then(|x| x.as_str()) == Some(op_id) { out.push(v); }
            }
        }
    }
    out
}

fn log_event(paths: &BoardPaths, action: &str, task_id: &str, actor: &str, detail: &str) -> Result<(), String> {
    append_line(
        &paths.log,
        &serde_json::json!({
            "at": now_local(),
            "ts": now_secs(),
            "action": action,
            "task_id": task_id,
            "actor": actor,
            "detail": detail,
        }),
    )
}

/// T-394: строка журнала с operation_id (для идемпотентного восстановления и проверки дублей).
fn log_event_with_op(paths: &BoardPaths, action: &str, task_id: &str, actor: &str, detail: &str, op_id: &str) -> Result<(), String> {
    append_line(
        &paths.log,
        &serde_json::json!({
            "at": now_local(),
            "ts": now_secs(),
            "action": action,
            "task_id": task_id,
            "actor": actor,
            "detail": detail,
            "op_id": op_id,
        }),
    )
}

/// Выполнить мутацию под локом: перечитать tasks.json, применить f, сохранить, вернуть T.
/// T-394 (H-006): результат мутации с operation_id для идемпотентности и восстановления.
#[derive(Clone, Debug)]
pub struct OpReceipt {
    pub op_id: String,
    /// true, если операция уже была выполнена ранее (повторный вызов ничего не изменил).
    pub replayed: bool,
}

impl Default for OpReceipt {
    fn default() -> Self { OpReceipt { op_id: String::new(), replayed: false } }
}

/// T-394 (H-006/H-008): журнал операций рядом с доской — single-file JSON (атомарная замена),
/// фиксирует начатое/завершённое намерение по operation_id до/после изменения доски и архива.
fn ops_path(paths: &BoardPaths) -> PathBuf { paths.dir.join("board-ops.json") }

fn read_ops(paths: &BoardPaths) -> serde_json::Map<String, serde_json::Value> {
    fs::read_to_string(ops_path(paths)).ok()
        .and_then(|t| serde_json::from_str::<serde_json::Value>(&t).ok())
        .and_then(|v| v.as_object().cloned())
        .unwrap_or_default()
}

fn write_ops(paths: &BoardPaths, ops: &serde_json::Map<String, serde_json::Value>) -> Result<(), String> {
    let text = serde_json::to_string(&serde_json::Value::Object(ops.clone())).map_err(|e| e.to_string())?;
    atomic_write_with_sha(&ops_path(paths), text.as_bytes(), "ops").map(|_| ())
}

/// T-394: id операции (передаётся вызывающим; для старых вызовов генерируется новый).
pub fn new_op_id(kind: &str) -> String {
    format!("{kind}-{}-{}", now_secs() as i64, crate::room::rand_hex(8))
}

fn locked<T>(
    paths: &BoardPaths,
    f: impl FnOnce(&mut BoardState, &BoardPaths) -> Result<T, String>,
) -> Result<T, String> {
    locked_op(paths, None, None, f).map(|(v, _)| v.expect("fresh op returns value"))
}

/// T-394: мутация с operation_id. Если тот же op_id уже завершён с тем же kind — повтор
/// возвращает ранее зафиксированный результат (replayed=true) и НЕ дублирует архивы/журнал.
/// `archive_for` — какие задачи нужно перед изменением доски дописать в tasks-archive.jsonl
/// (идемпотентно по паре (op_id, task_id)); затем атомарно пишется tasks.json, потом
/// журнал фиксирует completed. При сбое между шагами intent остаётся в board-ops.json и
/// операция может быть найдена recovery-пробой (unfinished_operations).
fn locked_op<T>(
    paths: &BoardPaths,
    op_id: Option<&str>,
    kind: Option<&str>,
    f: impl FnOnce(&mut BoardState, &BoardPaths) -> Result<T, String>,
) -> Result<(Option<T>, OpReceipt), String> {
    fs::create_dir_all(&paths.dir).map_err(|e| format!("не создать {}: {e}", paths.dir.display()))?;
    let _guard = acquire_lock(&paths.lock)?;
    let op_id = op_id.map(str::to_string).unwrap_or_else(|| new_op_id(kind.unwrap_or("op")));
    let mut ops = read_ops(paths);
    if let Some(prev) = ops.get(&op_id) {
        if prev.get("state").and_then(|v| v.as_str()) == Some("completed") {
            if let Some(kind_now) = kind {
                if let Some(kind_prev) = prev.get("kind").and_then(|v| v.as_str()) {
                    if kind_prev != kind_now {
                        return Err(format!("operation_id {op_id} уже использован для другой операции ({kind_prev} != {kind_now})"));
                    }
                }
            }
            return Ok((None, OpReceipt { op_id, replayed: true }));
        }
    }
    // T-391: битый tasks.json — только recovery_required; никаких копий-сбросов и записи.
    let mut state = match read_state(paths)? {
        Some(state) => state,
        None => BoardState { version: 1, seq: 0, tasks: Vec::new() },
    };
    state.version = 1;
    let before = state.clone();
    let out = f(&mut state, paths)?;
    // intent: что и какие архивы собираемся зафиксировать
    let entry = serde_json::json!({
        "kind": kind.unwrap_or("op"),
        "state": "intent",
        "at": now_local(),
        "ts": now_secs(),
        "task_count_before": before.tasks.len(),
        "task_count_after": state.tasks.len(),
    });
    ops.insert(op_id.clone(), entry);
    write_ops(paths, &ops)?;
    // архивы и журнал происходят внутри f (append_line); после успешной записи state фиксируем completed.
    write_state(paths, &state)?;
    if let Some(v) = ops.get_mut(&op_id) {
        if let Some(obj) = v.as_object_mut() {
            obj.insert("state".into(), serde_json::json!("completed"));
            obj.insert("completed_at".into(), serde_json::json!(now_local()));
        }
    }
    let _ = write_ops(paths, &ops);
    Ok((Some(out), OpReceipt { op_id, replayed: false }))
}

pub struct Board {
    pub paths: BoardPaths,
    pub state: BoardState,
    /// fail-closed: битый tasks.json — доска пустая ТОЛЬКО для показа, предупреждение + recovery_required.
    pub warning: Option<String>,
    /// T-391: снимок битого/пустого tasks.json (оригинал не трогаем).
    pub recovery: Option<CorruptSnapshot>,
}

/// T-391: снимок оригинала tasks.json для экрана восстановления (без записи в каталог данных).
#[derive(Clone, Debug)]
pub struct CorruptSnapshot {
    pub path: PathBuf,
    pub time: String,
    pub size: u64,
    pub sha256: String,
}

/// T-391: один явно выбранный владельцем кандидат на восстановление — копия tasks.json.
#[derive(Clone, Debug)]
pub struct RecoveryBackup {
    pub path: PathBuf,
    pub name: String,
    pub time: String,
    pub size: u64,
    pub sha256: String,
    /// Ошибка разбора этой копии (None = копия читается как BoardState).
    pub invalid: Option<String>,
}

/// T-391: sha256 файла (для сверки показанной копии с выбранной).
pub fn file_sha256(path: &Path) -> Result<String, String> {
    let bytes = fs::read(path).map_err(|e| format!("не прочитать {}: {e}", path.display()))?;
    Ok(sha256_hex(&bytes))
}

fn sha256_hex(bytes: &[u8]) -> String {
    let digest = Sha256::digest(bytes);
    digest.iter().map(|b| format!("{b:02x}")).collect()
}

fn fmt_unix(ts: f64) -> String {
    use chrono::TimeZone;
    match chrono::Local.timestamp_opt(ts as i64, 0).single() {
        Some(dt) => dt.format("%d.%m.%Y %H:%M:%S").to_string(),
        None => format!("{ts:.0}"),
    }
}

fn fmt_system_time(t: SystemTime) -> String {
    t.duration_since(UNIX_EPOCH).map(|d| fmt_unix(d.as_secs_f64())).unwrap_or_else(|_| "?".into())
}

/// Кандидат — имя резервной копии tasks.json (не tasks.json, не lock/tmp/журнал/архив).
fn is_backup_candidate_name(name: &str) -> bool {
    if name == "tasks.json" || name.ends_with(".tmp") || name.contains(".lock") {
        return false;
    }
    (name.starts_with("tasks.json.") && name.len() > "tasks.json.".len())
        || (name.starts_with("tasks.") && name.ends_with(".json") && name.len() > "tasks..json".len())
}

fn snapshot_of(paths: &BoardPaths) -> CorruptSnapshot {
    let meta = fs::metadata(&paths.tasks).ok();
    let modified = meta.as_ref().and_then(|m| m.modified().ok());
    let bytes = fs::read(&paths.tasks).unwrap_or_default();
    CorruptSnapshot {
        path: paths.tasks.clone(),
        time: modified.map(fmt_system_time).unwrap_or_else(|| "?".into()),
        size: meta.as_ref().map(|m| m.len()).unwrap_or(bytes.len() as u64),
        sha256: sha256_hex(&bytes),
    }
}

fn parse_backup(path: &Path) -> Result<BoardState, String> {
    let text = fs::read_to_string(path).map_err(|e| format!("не прочитать: {e}"))?;
    if text.trim().is_empty() {
        return Err("файл пустой".into());
    }
    serde_json::from_str::<BoardState>(&text).map_err(|e| format!("json повреждён: {e}"))
}

impl Board {

    pub fn load(data_dir: &Path) -> Board {
        let paths = BoardPaths::new(data_dir);
        match read_state(&paths) {
            Ok(Some(mut state)) => {
                state.version = 1;
                Board { paths, state, warning: None, recovery: None }
            }
            Ok(None) => Board {
                paths,
                state: BoardState { version: 1, seq: 0, tasks: Vec::new() },
                warning: None,
                recovery: None,
            },
            Err(err) => {
                // T-391: fail-closed — оригинал не трогаем, копии не создаём, показываем recovery_required.
                let snap = snapshot_of(&paths);
                let warning = format!("{err}; время: {}; sha256: {}", snap.time, snap.sha256);
                Board {
                    paths,
                    state: BoardState { version: 1, seq: 0, tasks: Vec::new() },
                    warning: Some(warning),
                    recovery: Some(snap),
                }
            }
        }
    }

    pub fn reload(&mut self) {
        match read_state(&self.paths) {
            Ok(Some(mut state)) => {
                state.version = 1;
                self.state = state;
                self.warning = None;
                self.recovery = None;
            }
            Ok(None) => {
                self.state = BoardState { version: 1, seq: 0, tasks: Vec::new() };
                self.warning = None;
                self.recovery = None;
            }
            Err(err) => {
                let snap = snapshot_of(&self.paths);
                self.warning = Some(format!("{err}; время: {}; sha256: {}", snap.time, snap.sha256));
                self.recovery = Some(snap);
            }
        }
    }

    /// T-391/F-65: нужен ли явный режим восстановления.
    pub fn recovery_required(&self) -> bool {
        self.recovery.is_some()
    }

    /// T-391/F-65: копии-кандидаты для восстановления, свежие первыми; без записи в каталог данных.
    pub fn list_backups(&self) -> Vec<RecoveryBackup> {
        let mut out = Vec::new();
        let Ok(rd) = fs::read_dir(&self.paths.dir) else { return out };
        for entry in rd.filter_map(|e| e.ok()) {
            let path = entry.path();
            let Some(name) = path.file_name().and_then(|n| n.to_str()).map(str::to_string) else { continue };
            if !is_backup_candidate_name(&name) || !path.is_file() {
                continue;
            }
            let Ok(bytes) = fs::read(&path) else { continue };
            let time = entry
                .metadata()
                .ok()
                .and_then(|m| m.modified().ok())
                .map(fmt_system_time)
                .unwrap_or_else(|| "?".into());
            let invalid = parse_backup(&path).err();
            out.push(RecoveryBackup {
                path,
                name,
                time,
                size: bytes.len() as u64,
                sha256: sha256_hex(&bytes),
                invalid,
            });
        }
        out.sort_by(|a, b| a.time.cmp(&b.time).reverse().then_with(|| a.name.cmp(&b.name)));
        out
    }

    fn backup_meta(&self, backup_path: &Path) -> Result<(String, Vec<u8>), String> {
        let name = backup_path
            .file_name()
            .and_then(|n| n.to_str())
            .ok_or_else(|| "недопустимое имя копии".to_string())?
            .to_string();
        if !is_backup_candidate_name(&name) || backup_path.parent() != Some(self.paths.dir.as_path()) {
            return Err("выбранный файл не является резервной копией tasks.json в каталоге доски".to_string());
        }
        let bytes = fs::read(backup_path).map_err(|e| format!("не прочитать {}: {e}", backup_path.display()))?;
        Ok((name, bytes))
    }

    /// T-391/F-65: метаданные восстановления из одной явно выбранной копии (ничего не пишет).
    /// Владелец сверяет имя/время/размер/sha256 с показанным на экране.
    pub fn evaluate_backup(&self, backup_path: &Path) -> Result<RecoveryBackup, String> {
        let (name, bytes) = self.backup_meta(backup_path)?;
        let meta = fs::metadata(backup_path).map_err(|e| format!("нет копии: {e}"))?;
        let time = meta.modified().map(fmt_system_time).unwrap_or_else(|_| "?".into());
        let invalid = parse_backup(backup_path).err();
        Ok(RecoveryBackup {
            path: backup_path.to_path_buf(),
            name,
            time,
            size: bytes.len() as u64,
            sha256: sha256_hex(&bytes),
            invalid,
        })
    }

    /// T-391: явное восстановление (owner-confirmed): под локом повторно убеждаемся, что
    /// tasks.json всё ещё бит/пуст, сверяем sha256 копии с показанным владельцу и атомарно
    /// ставим копию как tasks.json. Возвращает число восстановленных задач.
    pub fn recover_restore_from_backup(
        &mut self,
        backup_path: &Path,
        expected_sha256: &str,
    ) -> Result<usize, String> {
        let restored = self.try_restore_from_backup(backup_path, expected_sha256);
        self.reload();
        restored
    }

    fn try_restore_from_backup(&self, backup_path: &Path, expected_sha256: &str) -> Result<usize, String> {
        fs::create_dir_all(&self.paths.dir).map_err(|e| format!("не создать {}: {e}", self.paths.dir.display()))?;
        let _guard = acquire_lock(&self.paths.lock)?;
        // Владелец мог уже починить доску — не затираем исправный файл.
        if let Ok(Some(_)) = read_state(&self.paths) {
            return Err("tasks.json уже читается — восстановление не требуется".to_string());
        }
        let (_, bytes) = self.backup_meta(backup_path)?;
        let actual = sha256_hex(&bytes);
        if actual != expected_sha256 {
            return Err(format!(
                "копия изменилась после показа: sha256 {actual} != {expected_sha256}; восстановление отклонено"
            ));
        }
        let state: BoardState = parse_backup(backup_path)
            .map_err(|e| format!("копия {} не прошла проверку: {e}", backup_path.display()))?;
        let tmp = self.paths.dir.join(format!("tasks.restore-{}.tmp", now_secs() as i64));
        fs::write(&tmp, &bytes).map_err(|e| format!("не записать {}: {e}", tmp.display()))?;
        if let Err(e) = fs::rename(&tmp, &self.paths.tasks) {
            let _ = fs::remove_file(&tmp);
            return Err(format!("не заменить {}: {e}", self.paths.tasks.display()));
        }
        let _ = log_event(
            &self.paths,
            "recovered_from_backup",
            "",
            "owner",
            &format!("backup={} sha256={actual}", backup_path.display()),
        );
        Ok(state.tasks.len())
    }

    /// T-391/F-65: owner-confirmed reset в пустую доску. Только для битого/пустого tasks.json;
    /// каждая задача, которая могла бы быть потеряна, сначала сохраняется байт-в-байт
    /// рядом как `tasks.pre-reset-<метка>.json`. Требуется точная фраза подтверждения.
    pub fn recover_reset_empty(&mut self, confirm_phrase: &str) -> Result<usize, String> {
        if confirm_phrase.trim() != "СБРОСИТЬ ДОСКУ" {
            return Err("подтвердите пустой сброс фразой «СБРОСИТЬ ДОСКУ»".to_string());
        }
        let preserved = self.try_reset_empty();
        self.reload();
        preserved
    }

    fn try_reset_empty(&self) -> Result<usize, String> {
        fs::create_dir_all(&self.paths.dir).map_err(|e| format!("не создать {}: {e}", self.paths.dir.display()))?;
        let _guard = acquire_lock(&self.paths.lock)?;
        match read_state(&self.paths) {
            Ok(Some(_)) => return Err("tasks.json читается — сброс не требуется".to_string()),
            _ => {}
        }
        let ts = now_secs() as i64;
        // сохраняем текущий файл (битый или пустой) байт-в-байт, затем ставим пустую доску
        let preserved = self.paths.dir.join(format!("tasks.pre-reset-{ts}.json"));
        fs::copy(&self.paths.tasks, &preserved)
            .map_err(|e| format!("не сохранить оригинал {}: {e}", preserved.display()))?;
        let tmp = self.paths.dir.join(format!("tasks.reset-{ts}.tmp"));
        let empty = BoardState { version: 1, seq: 0, tasks: Vec::new() };
        // write_state пишет во взвешенный tmp рядом с paths.tasks — собираем временный BoardPaths
        let mut view = BoardPaths::new(&self.paths.dir);
        view.tasks = tmp.clone();
        write_state(&view, &empty)?;
        fs::rename(&tmp, &self.paths.tasks)
            .map_err(|e| format!("не заменить {}: {e}", self.paths.tasks.display()))?;
        let _ = log_event(
            &self.paths,
            "recovered_reset_empty",
            "",
            "owner",
            &format!("preserved={}", preserved.display()),
        );
        Ok(0)
    }

    /// Создать задачу (pending).
    pub fn create(
        &mut self,
        subject: &str,
        description: &str,
        priority: &str,
        created_by: &str,
    ) -> Result<BoardTask, String> {
        self.create_for(default_main_id().as_str(), subject, description, priority, created_by)
    }

    /// T-128: создать задачу в проекте `main_id` (главная ячейка).
    pub fn create_for(
        &mut self,
        main_id: &str,
        subject: &str,
        description: &str,
        priority: &str,
        created_by: &str,
    ) -> Result<BoardTask, String> {
        let subject = subject.trim();
        if subject.is_empty() {
            return Err("пустой заголовок задачи".to_string());
        }
        let priority = if priority == "high" { "high" } else { "normal" };
        let subject_owned = subject.to_string();
        let description_owned = description.trim().to_string();
        let created_by_owned = created_by.to_string();
        let main_id_owned = if main_id.trim().is_empty() {
            default_main_id()
        } else {
            main_id.trim().to_string()
        };
        let paths = self.paths.clone();
        let task = locked(&paths, move |state, p| {
            state.seq += 1;
            let id = format!("T-{}-{:03}", chrono::Local::now().format("%Y%m%d"), state.seq);
            let task = BoardTask {
                id: id.clone(),
                subject: subject_owned.clone(),
                description: description_owned.clone(),
                status: "pending".to_string(),
                owner: None,
                created_by: created_by_owned.clone(),
                created_at: now_local(),
                claimed_at: None,
                completed_at: None,
                blocked_by: Vec::new(),
                result: None,
                priority: priority.to_string(),
                tags: Vec::new(),
                session_id: None,
                main_id: main_id_owned.clone(),
                plan: None,
                auto_dispatch: None,
            };
            state.tasks.push(task.clone());
            log_event(
                p,
                "created",
                &id,
                &created_by_owned,
                &format!("{} [{}]", subject_owned, priority),
            )?;
            Ok(task)
        })?;
        self.reload();
        Ok(task)
    }

    /// T-152: set/replace a task's agent plan (whole-list). Empty items clear it.
    /// Validates 3..7 items and <=1 in_progress; bumps revision only when applied.
    pub fn set_plan(&mut self, task_id: &str, items: Vec<PlanItem>) -> Result<BoardTask, String> {
        let items = crate::plan::validate_strict(&items)?;
        let task_id_owned = task_id.to_string();
        let paths = self.paths.clone();
        let task = locked(&paths, move |state, p| {
            let index = state
                .tasks
                .iter()
                .position(|t| t.id == task_id_owned)
                .ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            let task = &mut state.tasks[index];
            let previous = task.plan.as_ref().map(|plan| plan.revision).unwrap_or(0);
            if items.is_empty() {
                task.plan = None;
                log_event(p, "plan", &task_id_owned, task.owner.as_deref().unwrap_or("agent"), "cleared")?;
            } else {
                let total = items.len();
                let completed = items.iter().filter(|item| item.is_completed()).count();
                task.plan = Some(BoardPlan {
                    items,
                    revision: previous.saturating_add(1),
                    updated_at: now_local(),
                });
                log_event(
                    p,
                    "plan",
                    &task_id_owned,
                    task.owner.as_deref().unwrap_or("agent"),
                    &format!("{completed}/{total}"),
                )?;
            }
            Ok(task.clone())
        })?;
        self.reload();
        Ok(task)
    }

    /// Атомарный claim: только pending → in_progress; занятая/выполненная → отказ.
    pub fn claim(&mut self, task_id: &str, owner: &str) -> Result<BoardTask, String> {
        let owner_owned = owner.to_string();
        let task_id_owned = task_id.to_string();
        let paths = self.paths.clone();
        let task = locked(&paths, move |state, p| {
            let index = state
                .tasks
                .iter()
                .position(|t| t.id == task_id_owned)
                .ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            let task_ref = &state.tasks[index];
            if task_ref.is_progress() {
                return Err(format!(
                    "задача {task_id_owned} уже взята ({})",
                    task_ref.owner.as_deref().unwrap_or("?")
                ));
            }
            if task_ref.is_completed() {
                return Err(format!("задача {task_id_owned} уже выполнена"));
            }
            for blocker in &task_ref.blocked_by {
                let done = state
                    .tasks
                    .iter()
                    .find(|t| &t.id == blocker)
                    .map(|t| t.is_completed())
                    .unwrap_or(false);
                if !done {
                    return Err(format!(
                        "задача {task_id_owned} заблокирована: {blocker} не выполнена"
                    ));
                }
            }
            let task = &mut state.tasks[index];
            task.status = "in_progress".to_string();
            task.owner = Some(owner_owned.clone());
            task.claimed_at = Some(now_local());
            let out = task.clone();
            log_event(p, "claimed", &task_id_owned, &owner_owned, "")?;
            Ok(out)
        })?;
        self.reload();
        Ok(task)
    }

    /// Назначить задачу ячейке: pending → in_progress; in_progress → смена owner.
    pub fn assign(&mut self, task_id: &str, owner: &str) -> Result<BoardTask, String> {
        let owner_owned = owner.to_string();
        let task_id_owned = task_id.to_string();
        let paths = self.paths.clone();
        let task = locked(&paths, move |state, p| {
            let index = state
                .tasks
                .iter()
                .position(|t| t.id == task_id_owned)
                .ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            let task_ref = &state.tasks[index];
            if task_ref.is_completed() {
                return Err(format!("задача {task_id_owned} уже выполнена — переоткройте"));
            }
            if task_ref.is_pending() {
                for blocker in &task_ref.blocked_by {
                    let done = state
                        .tasks
                        .iter()
                        .find(|t| &t.id == blocker)
                        .map(|t| t.is_completed())
                        .unwrap_or(false);
                    if !done {
                        return Err(format!(
                            "задача {task_id_owned} заблокирована: {blocker} не выполнена"
                        ));
                    }
                }
            }
            let was_pending = task_ref.is_pending();
            let old_owner = task_ref.owner.clone();
            let task = &mut state.tasks[index];
            task.status = "in_progress".to_string();
            task.owner = Some(owner_owned.clone());
            if was_pending {
                task.claimed_at = Some(now_local());
                log_event(p, "claimed", &task_id_owned, &owner_owned, "назначена")?;
            } else {
                log_event(
                    p,
                    "reassigned",
                    &task_id_owned,
                    &owner_owned,
                    &format!("было: {}", old_owner.unwrap_or_default()),
                )?;
            }
            Ok(task.clone())
        })?;
        self.reload();
        Ok(task)
    }

    /// Завершить задачу (in_progress → completed) с результатом.
    pub fn complete(
        &mut self,
        task_id: &str,
        actor: &str,
        result: Option<TaskResult>,
    ) -> Result<BoardTask, String> {
        let actor_owned = actor.to_string();
        let task_id_owned = task_id.to_string();
        let paths = self.paths.clone();
        let task = locked(&paths, move |state, p| {
            let index = state
                .tasks
                .iter()
                .position(|t| t.id == task_id_owned)
                .ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            let task_ref = &state.tasks[index];
            if task_ref.is_completed() {
                return Err(format!("задача {task_id_owned} уже выполнена"));
            }
            if task_ref.is_pending() {
                return Err(format!(
                    "задача {task_id_owned} не взята — сначала claim/assign"
                ));
            }
            let task = &mut state.tasks[index];
            task.status = "completed".to_string();
            task.completed_at = Some(now_local());
            task.result = result;
            let out = task.clone();
            let detail = out
                .result
                .as_ref()
                .map(|r| format!("verdict={} answer={}", r.verdict, crate::cells::truncate_title(&r.answer, 120)))
                .unwrap_or_default();
            log_event(p, "completed", &task_id_owned, &actor_owned, &detail)?;
            Ok(out)
        })?;
        self.reload();
        Ok(task)
    }

    /// Вернуть задачу в pending (ошибка прогона/отмена); owner сохраняется в detail.
    pub fn release(&mut self, task_id: &str, actor: &str, reason: &str) -> Result<BoardTask, String> {
        let actor_owned = actor.to_string();
        let task_id_owned = task_id.to_string();
        let reason_owned = reason.to_string();
        let paths = self.paths.clone();
        let task = locked(&paths, move |state, p| {
            let index = state
                .tasks
                .iter()
                .position(|t| t.id == task_id_owned)
                .ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            let task = &mut state.tasks[index];
            if task.is_completed() {
                return Err(format!("задача {task_id_owned} уже выполнена"));
            }
            let old_owner = task.owner.clone().unwrap_or_default();
            task.status = "pending".to_string();
            task.owner = None;
            task.claimed_at = None;
            task.session_id = None;
            log_event(p, "failed", &task_id_owned, &actor_owned, &format!("{reason_owned} (owner: {old_owner})"))?;
            Ok(task.clone())
        })?;
        self.reload();
        Ok(task)
    }

    pub fn reopen(&mut self, task_id: &str, actor: &str) -> Result<BoardTask, String> {
        let actor_owned = actor.to_string();
        let task_id_owned = task_id.to_string();
        let paths = self.paths.clone();
        let task = locked(&paths, move |state, p| {
            let index = state
                .tasks
                .iter()
                .position(|t| t.id == task_id_owned)
                .ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            let task = &mut state.tasks[index];
            if task.is_pending() {
                return Err(format!("задача {task_id_owned} и так ожидает"));
            }
            task.status = "pending".to_string();
            task.owner = None;
            task.claimed_at = None;
            task.completed_at = None;
            task.result = None;
            let out = task.clone();
            log_event(p, "reopened", &task_id_owned, &actor_owned, "")?;
            Ok(out)
        })?;
        self.reload();
        Ok(task)
    }

    pub fn delete(&mut self, task_id: &str, actor: &str) -> Result<(), String> {
        let actor_owned = actor.to_string();
        let task_id_owned = task_id.to_string();
        let paths = self.paths.clone();
        locked(&paths, move |state, p| {
            let index = state
                .tasks
                .iter()
                .position(|t| t.id == task_id_owned)
                .ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            if state.tasks[index].is_progress() {
                return Err(format!(
                    "задача {task_id_owned} в работе — нельзя удалить (завершите/верните)"
                ));
            }
            state.tasks.remove(index);
            log_event(p, "deleted", &task_id_owned, &actor_owned, "")?;
            Ok(())
        })?;
        self.reload();
        Ok(())
    }

    /// T-385: archive a non-running task before removing it from the board.
    /// Returns the removed task so the UI can offer a truthful Undo toast.
    pub fn delete_archived(&mut self, task_id: &str, actor: &str) -> Result<BoardTask, String> {
        self.delete_archived_op(task_id, actor, &new_op_id("delete-archived")).map(|t| t.expect("fresh delete returns task"))
    }

    /// T-394: идемпотентное архивирование+удаление по operation_id (повтор возвращает archived task).
    pub fn delete_archived_op(&mut self, task_id: &str, actor: &str, op_id: &str) -> Result<Option<BoardTask>, String> {
        let task_id_owned = task_id.to_string();
        let actor_owned = actor.to_string();
        let paths = self.paths.clone();
        let out = (|| -> Result<Option<BoardTask>, String> {
            let _guard = acquire_lock(&paths.lock)?;
            let mut ops = read_ops(&paths);
            if let Some(prev) = ops.get(op_id) {
                if prev.get("state").and_then(|v| v.as_str()) == Some("completed") {
                    if prev.get("kind").and_then(|v| v.as_str()) != Some("delete-archived") {
                        return Err(format!("operation_id {op_id} уже использован для другой операции"));
                    }
                    let prev_task = prev.get("task").and_then(|t| serde_json::from_value::<BoardTask>(t.clone()).ok());
                    if let Some(t) = prev_task { return Ok(Some(t)); }
                }
            }
            let mut state = match read_state(&paths)? { Some(s) => s, None => BoardState { version: 1, seq: 0, tasks: Vec::new() } };
            let index = state.tasks.iter().position(|t| t.id == task_id_owned).ok_or_else(|| format!("задача {task_id_owned} не найдена"))?;
            if state.tasks[index].is_progress() { return Err(format!("задача {task_id_owned} в работе — нельзя удалить (завершите/верните)")); }
            let task = state.tasks[index].clone();
            // 1) intent записывается до любых изменений (idempotency + recovery probe)
            ops.insert(op_id.to_string(), serde_json::json!({"kind":"delete-archived","state":"intent","op_id":op_id,"task_id":task_id_owned,"at":now_local(),"task":task}));
            write_ops(&paths, &ops)?;
            // 2) архив один раз на (op_id, задача); повтор после crash не дублирует
            let archive_bytes_present = archived_entries_for_op(&paths.archive, op_id).iter().any(|v| v.get("id").and_then(|x| x.as_str()) == Some(task_id_owned.as_str()));
            if !archive_bytes_present {
                let mut archived = serde_json::to_value(ArchivedTask { task: task.clone(), archived_at: now_local(), archived_by: actor_owned.clone() }).map_err(|e| e.to_string())?;
                if let Some(obj) = archived.as_object_mut() { obj.insert("op_id".into(), serde_json::json!(op_id)); }
                append_line(&paths.archive, &archived)?;
            }
            // 3) журнал: archived/deleted с op_id; повторные строки тоже не дублируем
            let log_done = fs::read_to_string(&paths.log).map(|t| t.lines().any(|l| l.contains(&format!("\"op_id\":\"{op_id}\"")))).unwrap_or(false);
            if !log_done {
                log_event_with_op(&paths, "archived", &task.id, &actor_owned, "delete", op_id)?;
                log_event_with_op(&paths, "deleted", &task.id, &actor_owned, "", op_id)?;
            }
            // 4) состояние, затем completed
            state.tasks.remove(index);
            write_state(&paths, &state)?;
            ops.insert(op_id.to_string(), serde_json::json!({"kind":"delete-archived","state":"completed","op_id":op_id,"task_id":task_id_owned,"at":now_local(),"task":task}));
            let _ = write_ops(&paths, &ops);
            Ok(Some(task))
        })();
        self.reload();
        out
    }

    /// T-385 Undo: restore a task removed by delete_archived(). The archive
    /// line stays (append-only evidence); the active board gets the task back.
    pub fn restore_deleted(&mut self, task: BoardTask, actor: &str) -> Result<(), String> {
        let actor_owned = actor.to_string();
        let paths = self.paths.clone();
        locked(&paths, move |state, p| {
            if state.tasks.iter().any(|t| t.id == task.id) {
                return Err(format!("задача {} уже есть на доске", task.id));
            }
            let task_id = task.id.clone();
            state.tasks.push(task);
            log_event(p, "restored", &task_id, &actor_owned, "undo-delete")?;
            Ok(())
        })?;
        self.reload();
        Ok(())
    }

    /// «Очистить выполненные»: completed → tasks-archive.jsonl, с доски убрать. Возвращает N.
    pub fn clear_completed(&mut self, actor: &str) -> Result<usize, String> {
        self.clear_completed_scope(None, actor)
    }

    /// T-128: «Очистить выполненные» только в проекте `main_id`.
    pub fn clear_completed_for(&mut self, main_id: &str, actor: &str) -> Result<usize, String> {
        self.clear_completed_scope(Some(main_id), actor)
    }

    fn clear_completed_scope(
        &mut self,
        scope: Option<&str>,
        actor: &str,
    ) -> Result<usize, String> {
        self.clear_completed_op(scope, actor, &new_op_id("clear-completed"))
    }

    pub fn clear_completed_for_op(&mut self, main_id: &str, actor: &str, op_id: &str) -> Result<usize, String> {
        self.clear_completed_op(Some(main_id), actor, op_id)
    }

    /// T-394: идемпотентная очистка выполненных по operation_id; повтор возвращает прежнее число без дублей архива.
    fn clear_completed_op(&mut self, scope: Option<&str>, actor: &str, op_id: &str) -> Result<usize, String> {
        let actor_owned = actor.to_string();
        let scope_owned = scope.map(str::to_string);
        let paths = self.paths.clone();
        let count = (|| -> Result<usize, String> {
            let _guard = acquire_lock(&paths.lock)?;
            let mut ops = read_ops(&paths);
            if let Some(prev) = ops.get(op_id) {
                if prev.get("state").and_then(|v| v.as_str()) == Some("completed") {
                    if prev.get("kind").and_then(|v| v.as_str()) != Some("clear-completed") {
                        return Err(format!("operation_id {op_id} уже использован для другой операции"));
                    }
                    return Ok(prev.get("count").and_then(|c| c.as_u64()).unwrap_or(0) as usize);
                }
            }
            let mut state = match read_state(&paths)? { Some(s) => s, None => BoardState { version: 1, seq: 0, tasks: Vec::new() } };
            let (mut done, rest): (Vec<BoardTask>, Vec<BoardTask>) = state.tasks.drain(..).partition(|t| {
                t.is_completed() && scope_owned.as_deref().map(|s| t.main_id == s).unwrap_or(true)
            });
            let count = done.len();
            ops.insert(op_id.to_string(), serde_json::json!({"kind":"clear-completed","state":"intent","op_id":op_id,"count":count,"at":now_local()}));
            write_ops(&paths, &ops)?;
            // восстановление после crash: если часть задач уже в архиве этого op_id, не дублируем
            let already: std::collections::HashSet<String> = archived_entries_for_op(&paths.archive, op_id).iter().filter_map(|v| v.get("id").and_then(|x| x.as_str()).map(str::to_string)).collect();
            for task in &done {
                if already.contains(&task.id) { continue; }
                let mut archived = serde_json::to_value(ArchivedTask { task: task.clone(), archived_at: now_local(), archived_by: actor_owned.clone() }).map_err(|e| e.to_string())?;
                if let Some(obj) = archived.as_object_mut() { obj.insert("op_id".into(), serde_json::json!(op_id)); }
                append_line(&paths.archive, &archived)?;
                log_event_with_op(&paths, "archived", &task.id, &actor_owned, "clear-completed", op_id)?;
            }
            done.clear();
            state.tasks = rest;
            write_state(&paths, &state)?;
            ops.insert(op_id.to_string(), serde_json::json!({"kind":"clear-completed","state":"completed","op_id":op_id,"count":count,"at":now_local()}));
            let _ = write_ops(&paths, &ops);
            Ok(count)
        })();
        self.reload();
        count
    }

    /// «Очистить всё»: запрещено при in_progress; всё уходит в архив + журнал. Возвращает N.
    pub fn clear_all(&mut self, actor: &str) -> Result<usize, String> {
        self.clear_all_scope(None, actor)
    }

    /// T-128: «Очистить всё» только в проекте `main_id`; чужие проекты не трогаются.
    pub fn clear_all_for(&mut self, main_id: &str, actor: &str) -> Result<usize, String> {
        self.clear_all_scope(Some(main_id), actor)
    }

    fn clear_all_scope(&mut self, scope: Option<&str>, actor: &str) -> Result<usize, String> {
        self.clear_all_op(scope, actor, &new_op_id("clear-all"))
    }

    pub fn clear_all_for_op(&mut self, main_id: &str, actor: &str, op_id: &str) -> Result<usize, String> {
        self.clear_all_op(Some(main_id), actor, op_id)
    }

    fn clear_all_op(&mut self, scope: Option<&str>, actor: &str, op_id: &str) -> Result<usize, String> {
        let actor_owned = actor.to_string();
        let scope_owned = scope.map(str::to_string);
        let paths = self.paths.clone();
        let count = (|| -> Result<usize, String> {
            let _guard = acquire_lock(&paths.lock)?;
            let mut ops = read_ops(&paths);
            if let Some(prev) = ops.get(op_id) {
                if prev.get("state").and_then(|v| v.as_str()) == Some("completed") {
                    if prev.get("kind").and_then(|v| v.as_str()) != Some("clear-all") {
                        return Err(format!("operation_id {op_id} уже использован для другой операции"));
                    }
                    return Ok(prev.get("count").and_then(|c| c.as_u64()).unwrap_or(0) as usize);
                }
            }
            let mut state = match read_state(&paths)? { Some(s) => s, None => BoardState { version: 1, seq: 0, tasks: Vec::new() } };
            let in_scope = |t: &BoardTask| scope_owned.as_deref().map(|s| t.main_id == s).unwrap_or(true);
            if state.tasks.iter().any(|t| t.is_progress() && in_scope(t)) {
                return Err("нельзя очистить всё: есть задачи в работе".to_string());
            }
            let (all, rest): (Vec<BoardTask>, Vec<BoardTask>) = state.tasks.drain(..).partition(|t| in_scope(t));
            let count = all.len();
            ops.insert(op_id.to_string(), serde_json::json!({"kind":"clear-all","state":"intent","op_id":op_id,"count":count,"at":now_local()}));
            write_ops(&paths, &ops)?;
            let already: std::collections::HashSet<String> = archived_entries_for_op(&paths.archive, op_id).iter().filter_map(|v| v.get("id").and_then(|x| x.as_str()).map(str::to_string)).collect();
            for task in &all {
                if already.contains(&task.id) { continue; }
                let mut archived = serde_json::to_value(ArchivedTask { task: task.clone(), archived_at: now_local(), archived_by: actor_owned.clone() }).map_err(|e| e.to_string())?;
                if let Some(obj) = archived.as_object_mut() { obj.insert("op_id".into(), serde_json::json!(op_id)); }
                append_line(&paths.archive, &archived)?;
                log_event_with_op(&paths, "archived", &task.id, &actor_owned, "clear-all", op_id)?;
            }
            state.tasks = rest;
            write_state(&paths, &state)?;
            ops.insert(op_id.to_string(), serde_json::json!({"kind":"clear-all","state":"completed","op_id":op_id,"count":count,"at":now_local()}));
            let _ = write_ops(&paths, &ops);
            Ok(count)
        })();
        self.reload();
        count
    }

    /// T-135: архивировать задачи закрываемого проекта (main_id) в tasks-archive.jsonl.
    /// Основной main и задачи других проектов не трогаются; in_progress в проекте блокирует.
    pub fn archive_project_tasks(&mut self, main_id: &str, actor: &str) -> Result<usize, String> {
        if main_id == default_main_id() {
            return Err("основной проект main не закрывается и его задачи не архивируются".to_string());
        }
        let actor_owned = actor.to_string();
        let main_owned = main_id.to_string();
        let paths = self.paths.clone();
        let count = locked(&paths, move |state, p| {
            if state
                .tasks
                .iter()
                .any(|t| t.main_id == main_owned && t.is_progress())
            {
                return Err("в проекте есть задачи в работе — сначала завершите/верните их".to_string());
            }
            let (archived, rest): (Vec<BoardTask>, Vec<BoardTask>) = state
                .tasks
                .drain(..)
                .partition(|t| t.main_id == main_owned);
            let count = archived.len();
            for task in &archived {
                append_line(
                    &p.archive,
                    &serde_json::to_value(ArchivedTask {
                        task: task.clone(),
                        archived_at: now_local(),
                        archived_by: actor_owned.clone(),
                    })
                    .map_err(|e| e.to_string())?,
                )?;
                log_event(p, "archived", &task.id, &actor_owned, "project-archive")?;
            }
            state.tasks = rest;
            Ok(count)
        })?;
        self.reload();
        Ok(count)
    }

    /// Следующая pending-задача для авто-разбора: high раньше normal, затем FIFO (по id).
    pub fn next_pending(&self) -> Option<BoardTask> {
        self.next_pending_for(default_main_id().as_str())
    }

    /// T-128: следующая pending-задача только указанного проекта (main_id).
    pub fn next_pending_for(&self, main_id: &str) -> Option<BoardTask> {
        let mut candidates: Vec<&BoardTask> = self
            .state
            .tasks
            .iter()
            .filter(|t| t.is_pending())
            .filter(|t| t.main_id == main_id)
            .filter(|t| {
                t.blocked_by.iter().all(|blocker| {
                    self.state
                        .tasks
                        .iter()
                        .find(|b| &b.id == blocker)
                        .map(|b| b.is_completed())
                        .unwrap_or(false)
                })
            })
            .collect();
        candidates.sort_by(|a, b| {
            let pa = if a.priority == "high" { 0 } else { 1 };
            let pb = if b.priority == "high" { 0 } else { 1 };
            pa.cmp(&pb).then_with(|| a.id.cmp(&b.id))
        });
        candidates.first().cloned().cloned()
    }

    /// Запомнить сессию ячейки, в которой идёт прогон по задаче (для «открыть чат»).
    pub fn record_session(&mut self, task_id: &str, session_id: &str) {
        let id = task_id.to_string();
        let sid = session_id.to_string();
        let paths = self.paths.clone();
        let _ = locked(&paths, move |state, _p| {
            if let Some(task) = state.tasks.iter_mut().find(|t| t.id == id) {
                task.session_id = Some(sid);
            }
            Ok(())
        });
        self.reload();
    }
}

impl Board {
    /// T-394: незавершённые операции (intent без completed) — recovery-проба после crash-окна.
    pub fn unfinished_operations(&self) -> Vec<serde_json::Value> {
        read_ops(&self.paths).into_iter().filter(|(_, v)| v.get("state").and_then(|s| s.as_str()) != Some("completed")).map(|(_, v)| v).collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_data(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "herness-ui-board-{tag}-{}",
            crate::room::rand_hex(6)
        ));
        let _ = fs::create_dir_all(&dir);
        dir
    }

    #[test]
    fn parallel_claim_has_exactly_one_winner() {
        let data = temp_data("claim");
        let mut board = Board::load(&data);
        let task = board.create("одна задача", "описание", "normal", "owner").unwrap();
        let id = task.id.clone();
        let mut results = std::thread::scope(|scope| {
            let handles: Vec<_> = (0..2)
                .map(|i| {
                    let data = data.clone();
                    let id = id.clone();
                    scope.spawn(move || {
                        let mut b = Board::load(&data);
                        b.claim(&id, &format!("cell-{i}"))
                    })
                })
                .collect();
            handles
                .into_iter()
                .map(|h| h.join().unwrap())
                .collect::<Vec<_>>()
        });
        let wins = results.iter().filter(|r| r.is_ok()).count();
        let losses = results.iter().filter(|r| r.is_err()).count();
        assert_eq!(wins, 1, "ровно один claim должен выиграть: {results:?}");
        assert_eq!(losses, 1);
        board.reload();
        let saved = board.state.tasks.iter().find(|t| t.id == id).unwrap();
        assert_eq!(saved.status, "in_progress");
        assert!(saved.owner.is_some());
        let log = fs::read_to_string(&board.paths.log).unwrap();
        assert_eq!(log.lines().filter(|l| l.contains("\"claimed\"")).count(), 1);
        let _ = results.drain(..);
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn lifecycle_create_claim_complete_reopen_persist() {
        let data = temp_data("life");
        let mut board = Board::load(&data);
        let task = board.create("Собрать отчёт", "подробно", "high", "owner").unwrap();
        assert!(task.is_pending());
        assert!(board.complete(&task.id, "owner", None).is_err(), "pending нельзя завершить");
        let claimed = board.claim(&task.id, "main").unwrap();
        assert!(claimed.is_progress());
        assert_eq!(claimed.owner.as_deref(), Some("main"));
        assert!(board.claim(&task.id, "sub-1").is_err(), "повторный claim — отказ");
        let done = board
            .complete(
                &task.id,
                "main",
                Some(TaskResult {
                    verdict: "PASS".into(),
                    answer: "35".into(),
                    run_id: "run-1".into(),
                    evidence: "chat".into(),
                }),
            )
            .unwrap();
        assert!(done.is_completed());
        assert_eq!(done.result.as_ref().unwrap().verdict, "PASS");
        let reloaded = Board::load(&data);
        assert_eq!(reloaded.state.tasks.len(), 1);
        assert!(reloaded.state.tasks[0].is_completed());
        let mut board2 = Board::load(&data);
        let reopened = board2.reopen(&task.id, "owner").unwrap();
        assert!(reopened.is_pending());
        assert!(reopened.result.is_none());
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn clear_completed_archives_and_clear_all_respects_in_progress() {
        let data = temp_data("clear");
        let mut board = Board::load(&data);
        let a = board.create("A", "", "normal", "owner").unwrap();
        let b = board.create("B", "", "normal", "owner").unwrap();
        let c = board.create("C", "", "normal", "owner").unwrap();
        board.claim(&a.id, "main").unwrap();
        board.complete(&a.id, "main", None).unwrap();
        board.claim(&b.id, "main").unwrap();
        let n = board.clear_completed("owner").unwrap();
        assert_eq!(n, 1);
        assert_eq!(board.state.tasks.len(), 2);
        assert!(board.state.tasks.iter().all(|t| !t.is_completed()));
        let archive = fs::read_to_string(&board.paths.archive).unwrap();
        assert!(archive.lines().any(|l| l.contains(&a.id)));
        assert!(board.clear_all("owner").is_err(), "in_progress запрещает очистить всё");
        board.complete(&b.id, "main", None).unwrap();
        let n = board.clear_all("owner").unwrap();
        assert_eq!(n, 2);
        assert!(board.state.tasks.is_empty());
        assert_eq!(c.id.starts_with("T-"), true);
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn next_pending_prefers_high_then_fifo_and_skips_blocked() {
        let data = temp_data("queue");
        let mut board = Board::load(&data);
        let first = board.create("первая", "", "normal", "owner").unwrap();
        let second = board.create("вторая", "", "normal", "owner").unwrap();
        let high = board.create("важная", "", "high", "owner").unwrap();
        assert_eq!(board.next_pending().unwrap().id, high.id);
        board.claim(&high.id, "main").unwrap();
        board.complete(&high.id, "main", None).unwrap();
        assert_eq!(board.next_pending().unwrap().id, first.id);
        board.claim(&first.id, "main").unwrap();
        assert_eq!(board.next_pending().unwrap().id, second.id);
        let _ = fs::remove_dir_all(&data);
    }

    fn corrupt_backups(data: &Path) -> Vec<String> {
        fs::read_dir(data)
            .unwrap()
            .filter_map(|e| e.ok())
            .map(|e| e.file_name().to_string_lossy().to_string())
            .filter(|n| n.contains("corrupt") || n.contains("pre-reset") || n.contains("bak"))
            .collect()
    }

    #[test]
    fn corrupt_tasks_json_fails_closed_with_warning_and_backup() {
        let data = temp_data("corrupt");
        fs::create_dir_all(&data).unwrap();
        let tasks = data.join("tasks.json");
        let original = "{ не json";
        fs::write(&tasks, original).unwrap();
        let mut board = Board::load(&data);
        assert!(board.state.tasks.is_empty());
        assert!(board.warning.as_ref().unwrap().contains(RECOVERY_REQUIRED));
        assert!(board.recovery_required());
        let snap = board.recovery.clone().unwrap();
        assert_eq!(snap.sha256, sha256_hex(original.as_bytes()));
        assert_ne!(snap.time, "?");
        assert_eq!(fs::read_to_string(&tasks).unwrap(), original, "битый файл не перезаписан");
        assert!(corrupt_backups(&data).is_empty(), "load не создаёт копий-сбросов");
        // T-391: обычная мутация после предупреждения — recovery_required, не перезапись.
        let err = board.create("новая", "", "normal", "owner").unwrap_err();
        assert!(err.contains(RECOVERY_REQUIRED), "{err}");
        let err = board.claim("T-1", "owner").unwrap_err();
        assert!(err.contains(RECOVERY_REQUIRED), "{err}");
        let err = board.delete("T-1", "owner").unwrap_err();
        assert!(err.contains(RECOVERY_REQUIRED), "{err}");
        let err = board.clear_completed("owner").unwrap_err();
        assert!(err.contains(RECOVERY_REQUIRED), "{err}");
        let err = board.clear_all("owner").unwrap_err();
        assert!(err.contains(RECOVERY_REQUIRED), "{err}");
        assert_eq!(fs::read_to_string(&tasks).unwrap(), original, "оригинал не тронут");
        assert!(corrupt_backups(&data).is_empty(), "мутации не создают копий-сбросов");
        assert!(!data.join("tasks-log.jsonl").exists(), "журнал не тронут");
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn empty_tasks_json_is_recovery_required_not_empty_board() {
        let data = temp_data("empty");
        fs::create_dir_all(&data).unwrap();
        let tasks = data.join("tasks.json");
        fs::write(&tasks, "  \n").unwrap();
        let mut board = Board::load(&data);
        assert!(board.recovery_required());
        assert!(board.warning.as_ref().unwrap().contains("файл пустой"));
        assert_eq!(board.recovery.as_ref().unwrap().sha256, sha256_hex(b"  \n"));
        let err = board.create("новая", "", "normal", "owner").unwrap_err();
        assert!(err.contains(RECOVERY_REQUIRED), "{err}");
        assert_eq!(fs::read_to_string(&tasks).unwrap(), "  \n");
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn explicit_restore_from_backup_shows_meta_and_requires_owner_confirm() {
        let data = temp_data("restore");
        fs::create_dir_all(&data).unwrap();
        let tasks = data.join("tasks.json");
        // prepare valid backup through a real board, then corrupt the live file
        let mut seed = Board::load(&data);
        let t = seed.create("сохранить меня", "desc", "high", "owner").unwrap();
        let backup = data.join("tasks.json.corrupt-1");
        fs::copy(&tasks, &backup).unwrap();
        let backup_bytes = fs::read(&backup).unwrap();
        let corrupt = "{broken";
        fs::write(&tasks, corrupt).unwrap();
        let mut board = Board::load(&data);
        let backups = board.list_backups();
        assert_eq!(backups.len(), 1);
        let b = &backups[0];
        assert_eq!(b.name, "tasks.json.corrupt-1");
        assert_eq!(b.sha256, sha256_hex(&backup_bytes));
        assert_ne!(b.time, "?");
        assert!(b.invalid.is_none());
        // mutation/tamper: wrong digest, wrong file, bad confirmation — all rejected, original intact
        let err = board.recover_restore_from_backup(&backup, "deadbeef").unwrap_err();
        assert!(err.contains("sha256"), "{err}");
        let err = board.recover_restore_from_backup(&tasks, &sha256_hex(corrupt.as_bytes())).unwrap_err();
        assert!(err.contains("не является резервной копией"), "{err}");
        let err = board.recover_reset_empty("да").unwrap_err();
        assert!(err.contains("СБРОСИТЬ ДОСКУ"), "{err}");
        assert_eq!(fs::read_to_string(&tasks).unwrap(), corrupt);
        // explicit owner restore
        let n = board.recover_restore_from_backup(&backup, &b.sha256).unwrap();
        assert_eq!(n, 1);
        assert!(!board.recovery_required());
        assert_eq!(board.state.tasks.len(), 1);
        assert_eq!(board.state.tasks[0].id, t.id);
        assert_eq!(fs::read(&tasks).unwrap(), backup_bytes);
        assert_eq!(fs::read(&backup).unwrap(), backup_bytes, "backup remains");
        // after restore ordinary mutation works
        board.create("после восстановления", "", "normal", "owner").unwrap();
        assert_eq!(board.state.tasks.len(), 2);
        // log records the restore
        let log = fs::read_to_string(&data.join("tasks-log.jsonl")).unwrap();
        assert!(log.lines().any(|l| l.contains("recovered_from_backup")));
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn explicit_reset_empty_preserves_original_and_requires_phrase() {
        let data = temp_data("reset");
        fs::create_dir_all(&data).unwrap();
        let tasks = data.join("tasks.json");
        let corrupt = "[1,2,3]";
        fs::write(&tasks, corrupt).unwrap();
        let mut board = Board::load(&data);
        let err = board.recover_reset_empty("").unwrap_err();
        assert!(err.contains("СБРОСИТЬ ДОСКУ"), "{err}");
        assert_eq!(fs::read_to_string(&tasks).unwrap(), corrupt);
        board.recover_reset_empty("СБРОСИТЬ ДОСКУ").unwrap();
        assert!(!board.recovery_required());
        assert!(board.state.tasks.is_empty());
        let preserved = corrupt_backups(&data);
        assert_eq!(preserved.len(), 1, "{preserved:?}");
        assert_eq!(fs::read(data.join(&preserved[0])).unwrap(), corrupt.as_bytes(), "original preserved byte-for-byte");
        // reset on a readable non-empty board is refused
        board.create("x", "", "normal", "owner").unwrap();
        let err = board.recover_reset_empty("СБРОСИТЬ ДОСКУ").unwrap_err();
        assert!(err.contains("не требуется"), "{err}");
        assert_eq!(board.state.tasks.len(), 1);
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn tasks_are_scoped_by_project_and_old_tasks_default_to_main() {
        let data = temp_data("project-scope");
        let mut board = Board::load(&data);
        let old_main = board.create("старая main", "", "normal", "owner").unwrap();
        let other = board
            .create_for("project-2", "задача проекта 2", "", "normal", "owner")
            .unwrap();
        assert_eq!(old_main.main_id, "main");
        assert_eq!(other.main_id, "project-2");
        assert_eq!(board.next_pending().unwrap().id, old_main.id);
        assert_eq!(
            board.next_pending_for("main").unwrap().id,
            old_main.id,
            "next_pending_for main не берёт чужой проект"
        );
        assert_eq!(
            board.next_pending_for("project-2").unwrap().id,
            other.id
        );
        assert!(board.next_pending_for("project-3").is_none());
        // Backward compatibility: старый tasks.json без main_id читается как main.
        let path = board.paths.tasks.clone();
        let mut value: serde_json::Value =
            serde_json::from_str(&fs::read_to_string(&path).unwrap()).unwrap();
        for task in value["tasks"].as_array_mut().unwrap() {
            if task["id"] == old_main.id.as_str() {
                task.as_object_mut().unwrap().remove("main_id");
            }
        }
        fs::write(&path, serde_json::to_string_pretty(&value).unwrap()).unwrap();
        let reloaded = Board::load(&data);
        let parsed_old = reloaded
            .state
            .tasks
            .iter()
            .find(|t| t.id == old_main.id)
            .unwrap();
        assert_eq!(parsed_old.main_id, "main");
        assert_eq!(
            reloaded.next_pending_for("project-2").map(|t| t.id),
            Some(other.id)
        );
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn clearing_completed_is_scoped_to_one_project() {
        let data = temp_data("project-clear");
        let mut board = Board::load(&data);
        let p1 = board
            .create_for("project-1", "p1 done", "", "normal", "owner")
            .unwrap();
        let p2 = board
            .create_for("project-2", "p2 done", "", "normal", "owner")
            .unwrap();
        board.claim(&p1.id, "main").unwrap();
        board.complete(&p1.id, "main", None).unwrap();
        board.claim(&p2.id, "main").unwrap();
        board.complete(&p2.id, "main", None).unwrap();
        assert_eq!(board.clear_completed_for("project-1", "owner").unwrap(), 1);
        board.reload();
        assert!(board.state.tasks.iter().any(|t| t.id == p2.id), "чужой проект не очищен");
        assert!(!board.state.tasks.iter().any(|t| t.id == p1.id));
        assert_eq!(board.clear_all_for("project-2", "owner").unwrap(), 1);
        assert!(board.state.tasks.is_empty());
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn archive_project_tasks_moves_only_project_and_blocks_main_or_progress() {
        let data = temp_data("project-archive-tasks");
        let mut board = Board::load(&data);
        let main_task = board.create("main", "", "normal", "owner").unwrap();
        let project_task = board
            .create_for("project-2", "project task", "", "normal", "owner")
            .unwrap();
        let foreign_task = board
            .create_for("project-3", "foreign", "", "normal", "owner")
            .unwrap();
        assert!(board.archive_project_tasks("main", "owner").is_err());
        board.claim(&project_task.id, "main").unwrap();
        assert!(board.archive_project_tasks("project-2", "owner").is_err());
        board.release(&project_task.id, "main", "test").unwrap();
        assert_eq!(board.archive_project_tasks("project-2", "owner").unwrap(), 1);
        board.reload();
        assert!(!board.state.tasks.iter().any(|t| t.id == project_task.id));
        assert!(board.state.tasks.iter().any(|t| t.id == main_task.id));
        assert!(board.state.tasks.iter().any(|t| t.id == foreign_task.id));
        let archive = fs::read_to_string(&board.paths.archive).unwrap();
        assert!(archive.contains(&project_task.id));
        assert!(!archive.contains(&foreign_task.id));
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn task_plan_is_optional_revisioned_validated_and_persisted() {
        let data = temp_data("task-plan");
        let mut board = Board::load(&data);
        let task = board.create("big task", "desc", "normal", "owner").unwrap();
        assert!(task.plan.is_none(), "old task has no plan");
        let items = vec![
            PlanItem { content: "изучить".into(), status: "completed".into() },
            PlanItem { content: "сделать".into(), status: "in_progress".into() },
            PlanItem { content: "проверить".into(), status: "pending".into() },
        ];
        let updated = board.set_plan(&task.id, items.clone()).unwrap();
        let plan = updated.plan.unwrap();
        assert_eq!(plan.revision, 1);
        assert_eq!(plan.summary(), "1/3");
        assert_eq!(plan.current().unwrap().content, "сделать");
        assert!(!plan.updated_at.is_empty());
        let reloaded = Board::load(&data);
        let persisted = reloaded.state.tasks.iter().find(|t| t.id == task.id).unwrap().plan.clone().unwrap();
        assert_eq!(persisted, plan, "plan survives tasks.json reload");
        let mut next = items.clone();
        next[1].status = "completed".into();
        next[2].status = "in_progress".into();
        let updated2 = board.set_plan(&task.id, next).unwrap();
        assert_eq!(updated2.plan.as_ref().unwrap().revision, 2, "whole-list replace bumps revision");
        assert_eq!(updated2.plan.as_ref().unwrap().summary(), "2/3");
        let before = board.state.tasks.iter().find(|t| t.id == task.id).unwrap().plan.as_ref().unwrap().revision;
        let bad = vec![PlanItem { content: "one".into(), status: "pending".into() }];
        assert!(board.set_plan(&task.id, bad).is_err());
        assert_eq!(board.state.tasks.iter().find(|t| t.id == task.id).unwrap().plan.as_ref().unwrap().revision, before,
            "invalid plan must not change state/revision");
        let cleared = board.set_plan(&task.id, Vec::new()).unwrap();
        assert!(cleared.plan.is_none(), "empty list clears the optional plan");
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn t385_delete_archived_keeps_archive_and_restore_puts_task_back() {
        let data = temp_data("t385-delete-archive");
        let mut board = Board::load(&data);
        let task = board.create("Удалить с архивом", "", "normal", "owner").unwrap();
        let id = task.id.clone();
        let removed = board.delete_archived(&id, "owner").unwrap();
        assert_eq!(removed.id, id);
        assert!(board.state.tasks.iter().all(|t| t.id != id));
        let archive_path = data.join("tasks-archive.jsonl");
        let archive = fs::read_to_string(&archive_path).unwrap();
        assert!(archive.contains(&id), "archive must keep deleted task");
        board.restore_deleted(removed, "owner").unwrap();
        board.reload();
        assert!(board.state.tasks.iter().any(|t| t.id == id), "undo restores task");
        assert!(fs::read_to_string(&archive_path).unwrap().contains(&id), "archive remains append-only");
    }
}


#[cfg(test)]
mod t394_op_and_lock_tests {
    use super::*;

    fn tmp(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("herness-ui-t394-{tag}-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    /// T-394 (H-006): clear_completed with the same operation_id twice returns the same count
    /// and writes the archive/log only once (no duplicates); a different op_id for remaining
    /// tasks gets a new op_id and archives only what is left.
    #[test]
    fn t394_idempotent_clear_completed_and_op_id() {
        let data = tmp("clear-idem");
        let mut b = Board::load(&data);
        let t1 = b.create("one", "", "normal", "owner").unwrap();
        let t2 = b.create("two", "", "normal", "owner").unwrap();
        let t3 = b.create("three", "", "normal", "owner").unwrap();
        b.claim(&t1.id, "o").unwrap(); b.complete(&t1.id, "o", None).unwrap();
        b.claim(&t2.id, "o").unwrap(); b.complete(&t2.id, "o", None).unwrap();
        let op = new_op_id("clear-completed");
        let n1 = b.clear_completed_for_op("main", "owner", &op).unwrap();
        assert_eq!(n1, 2);
        let archive_after_1 = fs::read_to_string(&data.join("tasks-archive.jsonl")).unwrap();
        assert_eq!(archive_after_1.lines().filter(|l| l.contains(&t1.id)).count(), 1);
        assert_eq!(archive_after_1.lines().filter(|l| l.contains(&t2.id)).count(), 1);
        let log_after_1 = fs::read_to_string(&data.join("tasks-log.jsonl")).unwrap();
        let archived_log_1 = log_after_1.lines().filter(|l| l.contains("\"archived\"") && l.contains("clear-completed")).count();
        // replay same op_id: same count, no new archive/log lines
        let n2 = b.clear_completed_for_op("main", "owner", &op).unwrap();
        assert_eq!(n2, 2, "replay reports the same count");
        assert_eq!(fs::read_to_string(&data.join("tasks-archive.jsonl")).unwrap(), archive_after_1, "archive unchanged on replay");
        assert_eq!(fs::read_to_string(&data.join("tasks-log.jsonl")).unwrap(), log_after_1, "log unchanged on replay");
        assert_eq!(log_after_1.lines().filter(|l| l.contains("\"archived\"") && l.contains("clear-completed")).count(), archived_log_1);
        // a new op_id with nothing completed clears 0 (not re-archiving anything)
        let n3 = b.clear_completed_for_op("main", "owner", &new_op_id("clear-completed")).unwrap();
        assert_eq!(n3, 0);
        assert_eq!(fs::read_to_string(&data.join("tasks-archive.jsonl")).unwrap(), archive_after_1);
        // t3 still on the board; same op_id reused for another operation kind is rejected
        assert!(b.state.tasks.iter().any(|t| t.id == t3.id));
        let e = b.delete_archived_op(&t3.id, "owner", &op).unwrap_err();
        assert!(e.contains("уже использован"), "{e}");
        // ops file records completed operation
        let ops = fs::read_to_string(data.join("board-ops.json")).unwrap();
        assert!(ops.contains("\"completed\"") && ops.contains(&op));
        let _ = fs::remove_dir_all(&data);
    }

    /// T-394: delete_archived with the same operation_id twice does not duplicate archive lines.
    #[test]
    fn t394_idempotent_delete_archived() {
        let data = tmp("del-idem");
        let mut b = Board::load(&data);
        let t = b.create("del me", "", "normal", "owner").unwrap();
        let op = new_op_id("delete-archived");
        let a = b.delete_archived_op(&t.id, "owner", &op).unwrap().unwrap();
        assert_eq!(a.id, t.id);
        let archive1 = fs::read_to_string(data.join("tasks-archive.jsonl")).unwrap();
        let log1 = fs::read_to_string(data.join("tasks-log.jsonl")).unwrap();
        let again = b.delete_archived_op(&t.id, "owner", &op).unwrap().unwrap();
        assert_eq!(again.id, t.id);
        assert_eq!(fs::read_to_string(data.join("tasks-archive.jsonl")).unwrap(), archive1, "no duplicate archive line");
        assert_eq!(fs::read_to_string(data.join("tasks-log.jsonl")).unwrap(), log1, "no duplicate log lines");
        assert_eq!(archive1.lines().filter(|l| l.contains(&t.id) && l.contains(&op)).count(), 1);
        assert!(archive1.lines().any(|l| l.contains("\"op_id\"")), "archive entry carries op_id");
        let _ = fs::remove_dir_all(&data);
    }

    /// T-394 (H-008/F-66): lock held by THIS live process for >15s is never removed by age;
    /// second acquirer fails with the busy error instead of stealing the lock.
    #[test]
    fn t394_live_lock_older_than_15s_is_not_stolen() {
        let data = tmp("lock-live");
        let paths = BoardPaths::new(&data);
        let guard = acquire_lock(&paths.lock).unwrap();
        // make the lock look old (>15s)
        let old = SystemTime::now() - Duration::from_secs(40);
        fs::File::options().write(true).open(&paths.lock).unwrap().set_modified(old).unwrap();
        let err = match acquire_lock(&paths.lock) { Ok(_g) => panic!("lock must not be stolen"), Err(e) => e };
        assert!(err.contains("занята другим процессом"), "{err}");
        // lock file must be still ours (same token) after failed steal attempt
        let text = fs::read_to_string(&paths.lock).unwrap();
        assert!(text.contains("\"pid\""), "lock is JSON with pid/token: {text}");
        assert!(text.contains(&std::process::id().to_string()));
        drop(guard);
        assert!(!paths.lock.exists(), "guard drop removes own lock");
        // after drop it can be acquired again
        let g2 = acquire_lock(&paths.lock).unwrap();
        drop(g2);
        let _ = fs::remove_dir_all(&data);
    }

    /// T-394: a lock whose PID is dead and older than 15s MAY be reclaimed; a fresh dead-PID
    /// lock is NOT reclaimed before 15s (conservative grace).
    #[test]
    fn t394_dead_pid_old_lock_reclaimed_fresh_dead_not() {
        let data = tmp("lock-dead");
        let paths = BoardPaths::new(&data);
        fs::write(&paths.lock, "{\"pid\":4294967290,\"token\":\"dead\"}").unwrap(); // unlikely PID
        // fresh dead lock (age 0) → not stolen within 4s wait → busy
        let err = match acquire_lock(&paths.lock) { Ok(_g) => panic!("lock must not be stolen"), Err(e) => e };
        assert!(err.contains("занята другим процессом"), "{err}");
        // old dead lock >15s → reclaimed
        let old = SystemTime::now() - Duration::from_secs(60);
        fs::File::options().write(true).open(&paths.lock).unwrap().set_modified(old).unwrap();
        let g = acquire_lock(&paths.lock).unwrap();
        drop(g);
        let _ = fs::remove_dir_all(&data);
    }

    /// T-394: lock written in the old plain-PID format with fresh mtime is not trusted as dead;
    /// very old (>600s) unknown owner is reclaimed.
    #[test]
    fn t394_legacy_lock_without_token_not_removed_by_mere_age() {
        let data = tmp("lock-legacy");
        let paths = BoardPaths::new(&data);
        fs::write(&paths.lock, "999999").unwrap();
        let old = SystemTime::now() - Duration::from_secs(40);
        fs::File::options().write(true).open(&paths.lock).unwrap().set_modified(old).unwrap();
        let err = match acquire_lock(&paths.lock) { Ok(_g) => panic!("lock must not be stolen"), Err(e) => e };
        assert!(err.contains("занята другим процессом"), "{e}", e = err);
        let older = SystemTime::now() - Duration::from_secs(900);
        fs::File::options().write(true).open(&paths.lock).unwrap().set_modified(older).unwrap();
        let g = acquire_lock(&paths.lock).unwrap();
        drop(g);
        let _ = fs::remove_dir_all(&data);
    }
}
