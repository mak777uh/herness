//! Готовность комнаты и прогон задачи через `core-rs/accept-run.ps1`.

use std::ffi::OsString;
use std::fs;
use std::os::windows::process::CommandExt;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::thread;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use serde_json::json;

use crate::cells::ChatRow;

pub const CREATE_NO_WINDOW: u32 = 0x0800_0000;
pub const KERNEL: &str = "vmlinuz-own-hardened2";
pub const CRITERIA_REQUIRE_STATUS: &str = "done";
pub const CRITERIA_MAX_STEPS: u32 = 24;
pub const CRITERIA_MAX_ALLOWANCE: f64 = 0.1;
pub const RUN_TIMEOUT_SECS: u64 = 600;

pub fn now_local() -> String {
    chrono::Local::now().format("%Y-%m-%dT%H:%M:%S").to_string()
}

pub fn rand_hex(n: usize) -> String {
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_nanos() as u64)
        .unwrap_or(1);
    let mut x = nanos ^ ((std::process::id() as u64) << 21) ^ 0x9e37_79b9_7f4a_7c15;
    let hex = b"0123456789abcdef";
    let mut out = String::with_capacity(n);
    for _ in 0..n {
        x = x.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        out.push(hex[((x >> 33) & 0xf) as usize] as char);
    }
    out
}

pub fn tail_text(text: &str, max_chars: usize) -> String {
    let cleaned = text.replace('\r', "");
    let count = cleaned.chars().count();
    if count <= max_chars {
        cleaned.trim().to_string()
    } else {
        cleaned.chars().skip(count - max_chars).collect::<String>().trim().to_string()
    }
}

pub fn find_in_path(file_name: &str) -> Option<PathBuf> {
    let path = std::env::var_os("PATH")?;
    for dir in std::env::split_paths(&path) {
        let cand = dir.join(file_name);
        if cand.is_file() {
            return Some(cand);
        }
    }
    None
}

pub fn find_python() -> Option<PathBuf> {
    let mut cands: Vec<PathBuf> = Vec::new();
    if let Some(home) = std::env::var_os("USERPROFILE") {
        let home = PathBuf::from(home);
        for ver in ["Python313", "Python312", "Python311"] {
            cands.push(home.join(format!(r"AppData\Local\Programs\Python\{ver}\python.exe")));
        }
    }
    cands.push(PathBuf::from(r"C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe"));
    for cand in cands {
        if cand.is_file() {
            return Some(cand);
        }
    }
    find_in_path("python.exe")
}

pub fn find_pwsh() -> Option<PathBuf> {
    let mut cands = vec![PathBuf::from(r"C:\Program Files\PowerShell\7\pwsh.exe")];
    if let Some(home) = std::env::var_os("USERPROFILE") {
        cands.push(PathBuf::from(home).join(r"AppData\Local\Microsoft\WindowsApps\pwsh.exe"));
    }
    for cand in cands {
        if cand.is_file() {
            return Some(cand);
        }
    }
    find_in_path("pwsh.exe")
}

pub fn find_qemu() -> Option<PathBuf> {
    let cand = PathBuf::from(r"C:\Program Files\qemu\qemu-system-x86_64.exe");
    if cand.is_file() {
        return Some(cand);
    }
    find_in_path("qemu-system-x86_64.exe")
}

pub fn find_wsl() -> Option<PathBuf> {
    let cand = PathBuf::from(r"C:\Windows\System32\wsl.exe");
    if cand.is_file() {
        return Some(cand);
    }
    find_in_path("wsl.exe")
}

/// PATH для дочерних процессов комнаты: runtime-шим (python.cmd) → Python313 → pwsh → System32 → PATH.
pub fn child_path_env(runtime: &Path) -> OsString {
    let mut parts: Vec<PathBuf> = Vec::new();
    let push = |p: PathBuf, parts: &mut Vec<PathBuf>| {
        if !parts.iter().any(|x| x == &p) {
            parts.push(p);
        }
    };
    push(runtime.to_path_buf(), &mut parts);
    if let Some(py) = find_python() {
        if let Some(dir) = py.parent() {
            push(dir.to_path_buf(), &mut parts);
        }
    }
    if let Some(pw) = find_pwsh() {
        if let Some(dir) = pw.parent() {
            push(dir.to_path_buf(), &mut parts);
        }
    }
    if let Some(sys) = std::env::var_os("SystemRoot") {
        push(PathBuf::from(sys).join("System32"), &mut parts);
    }
    if let Some(existing) = std::env::var_os("PATH") {
        for p in std::env::split_paths(&existing) {
            push(p, &mut parts);
        }
    }
    std::env::join_paths(parts.iter()).unwrap_or_default()
}

#[derive(Clone, Default, Debug)]
pub struct RoomCheck {
    pub ok: bool,
    pub problems: Vec<String>,
    pub hints: Vec<String>,
    pub details: Vec<String>,
    pub manifest_ok: Option<bool>,
    pub manifest_detail: String,
}

impl RoomCheck {
    fn problem(&mut self, what: String, hint: &str) {
        self.problems.push(what);
        if !hint.is_empty() && !self.hints.iter().any(|h| h == hint) {
            self.hints.push(hint.to_string());
        }
    }
}

/// Проверка готовности комнаты. `deep=true` дополнительно гоняет `python bin/build_room.py --check`
/// (свериться с манифестом комнаты; медленно ~1-4 с, требует WSL root — его даёт runtime-шим).
pub fn check_room(root: &Path, runtime: &Path, deep: bool) -> RoomCheck {
    let mut c = RoomCheck::default();

    if !root.is_dir() {
        c.problem(
            format!("корень комнаты не найден: {}", root.display()),
            "укажите каталог herness: --root <путь> или переменная HERNESS_ROOT",
        );
        c.ok = false;
        return c;
    }
    c.details.push(format!("root: {}", root.display()));

    if !root.join("core-rs").join("accept-run.ps1").is_file() {
        c.problem(
            format!("нет {}\\core-rs\\accept-run.ps1", root.display()),
            "это не каталог herness; проверьте --root / HERNESS_ROOT",
        );
    }

    let kernel = root.join("core-rs").join("boot").join(KERNEL);
    if kernel.is_file() {
        c.details.push(format!("ядро: {KERNEL} — есть"));
    } else {
        c.problem(
            format!("не найдено ядро комнаты: {}", kernel.display()),
            "положите vmlinuz-own-hardened2 в core-rs/boot (в старой копии C:\\111\\harness\\core-rs\\boot оно есть) или соберите ядро",
        );
    }

    let room_json = root.join("lab").join("room.json");
    match fs::read_to_string(&room_json) {
        Ok(text) => match serde_json::from_str::<serde_json::Value>(&text) {
            Ok(value) => {
                let image = value.get("image").and_then(|v| v.as_str()).unwrap_or("");
                if image.is_empty() {
                    c.problem(
                        format!("в {} нет поля image", room_json.display()),
                        "почините lab/room.json (image: core-rs/acc.img) или соберите комнату: python bin/build_room.py --build",
                    );
                } else {
                    let image_path = root.join(image);
                    if image_path.is_file() {
                        let mb = fs::metadata(&image_path).map(|m| m.len() / (1024 * 1024)).unwrap_or(0);
                        c.details.push(format!("образ: {image} ({mb} МБ) — есть"));
                    } else {
                        c.problem(
                            format!("нет образа комнаты {image} (из lab/room.json): {}", image_path.display()),
                            "соберите образ: python bin/build_room.py --build (в каталоге root; loop-mount в WSL требует root — его добавляет runtime-шим клиента)",
                        );
                    }
                }
            }
            Err(e) => c.problem(
                format!("lab/room.json не разбирается как JSON: {e}"),
                "почините lab/room.json",
            ),
        },
        Err(_) => c.problem(
            format!("нет манифеста комнаты: {}", room_json.display()),
            "это не каталог herness или манифест удалён; проверьте --root",
        ),
    }

    match find_qemu() {
        Some(p) => c.details.push(format!("qemu: {} — есть", p.display())),
        None => c.problem(
            "не найден QEMU: C:\\Program Files\\qemu\\qemu-system-x86_64.exe".to_string(),
            "установите QEMU (qemu-system-x86_64) или поправьте путь в core-rs/accept-run.ps1",
        ),
    }
    match find_pwsh() {
        Some(p) => c.details.push(format!("pwsh: {} — есть", p.display())),
        None => c.problem(
            "не найден pwsh (PowerShell 7)".to_string(),
            "установите PowerShell 7 (winget install Microsoft.PowerShell) — без него accept-run.ps1 не запустить",
        ),
    }
    match find_python() {
        Some(p) => c.details.push(format!("python: {} — есть", p.display())),
        None => c.problem(
            "не найден python.exe (нужен Python 3.13)".to_string(),
            "установите Python 3.13 или добавьте его каталог в PATH",
        ),
    }

    let runtime_cmd = runtime.join("python.cmd");
    if runtime_cmd.is_file() {
        c.details.push(format!("runtime-шим: {} — есть", runtime_cmd.display()));
    } else {
        c.problem(
            format!("нет runtime-шима {}", runtime_cmd.display()),
            "runtime-шим создаётся клиентом автоматически (ensure_runtime); перезапустите клиент или проверьте права на C:\\111\\herness-ui-rs",
        );
    }

    if find_wsl().is_some() {
        c.details.push("wsl.exe — есть".to_string());
    } else {
        c.problem(
            "не найден wsl.exe (WSL нужен для сверки образа/извлечения журнала)".to_string(),
            "установите WSL (wsl --install) — build_room.py/extract_journal.py используют его",
        );
    }

    let hs_core = root
        .join("core-rs")
        .join("target")
        .join("x86_64-unknown-linux-musl")
        .join("release")
        .join("hs-core");
    if hs_core.is_file() {
        c.details.push("hs-core (musl): есть".to_string());
    } else {
        c.problem(
            format!("нет musl-бинарника hs-core: {}", hs_core.display()),
            "соберите его (в WSL: cargo build --release --target x86_64-unknown-linux-musl в core-rs) или скопируйте из старой копии C:\\111\\harness — иначе make_initramfs.py не соберёт initramfs",
        );
    }

    for script in ["build_room.py", "make_initramfs.py", "extract_journal.py", "accept.py", "host_journal.py"] {
        let p = root.join("bin").join(script);
        if !p.is_file() {
            c.problem(
                format!("нет {}\\bin\\{script}", root.display()),
                "проверьте, что --root указывает на полный каталог herness",
            );
        }
    }

    let files_ok = c.problems.is_empty();
    if deep && files_ok {
        match manifest_check(root, runtime) {
            Ok(line) => {
                c.manifest_ok = Some(true);
                c.manifest_detail = line.clone();
                c.details.push(format!("манифест: {line}"));
            }
            Err(err) => {
                c.manifest_ok = Some(false);
                c.manifest_detail = err.clone();
                c.problem(
                    format!("проверка комнаты (`python bin/build_room.py --check`) не прошла: {err}"),
                    "пересоберите образ комнаты: python bin/build_room.py --build (в каталоге root; loop-mount в WSL требует root — клиент делает это через runtime-шим); затем «Проверить снова»",
                );
            }
        }
    }
    c.ok = c.problems.is_empty();
    c
}

/// `python bin/build_room.py --check` с PYTHONPATH=runtime (sitecustomize добавляет `wsl -u root`).
pub fn manifest_check(root: &Path, runtime: &Path) -> Result<String, String> {
    let python = find_python().ok_or_else(|| "python.exe не найден".to_string())?;
    let mut cmd = Command::new(&python);
    cmd.arg(root.join("bin").join("build_room.py"))
        .arg("--check")
        .current_dir(root)
        .env("PYTHONPATH", runtime)
        .env("PATH", child_path_env(runtime))
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .creation_flags(CREATE_NO_WINDOW);
    let output = cmd
        .output()
        .map_err(|e| format!("не удалось запустить python: {e}"))?;
    let stdout = String::from_utf8_lossy(&output.stdout).to_string();
    let stderr = String::from_utf8_lossy(&output.stderr).to_string();
    if output.status.success() && stdout.contains("образ совпадает с манифестом") {
        let line = stdout
            .lines()
            .rev()
            .find(|l| l.contains("образ совпадает с манифестом"))
            .unwrap_or("образ совпадает с манифестом")
            .trim()
            .to_string();
        return Ok(line);
    }
    let combined = if stdout.trim().is_empty() { stderr } else { format!("{stdout}\n{stderr}") };
    let tail = tail_text(&combined, 400);
    Err(if tail.is_empty() {
        format!("exit={:?}", output.status.code())
    } else {
        tail
    })
}

/// Ответ модели из `<root>/runs/accept/journal.bin` (событие `run/end`) — как в room_ui.py.
pub fn journal_answer(root: &Path) -> Option<String> {
    let path = root.join("runs").join("accept").join("journal.bin");
    let bytes = fs::read(path).ok()?;
    let text = String::from_utf8_lossy(&bytes).to_string();
    let idx = text.find("run/end ")?;
    let rest = &text[idx + "run/end ".len()..];
    let end = rest
        .find(|c| c == '\0' || c == '\u{6}' || c == '\n')
        .unwrap_or(rest.len());
    let answer = rest[..end].trim();
    if answer.is_empty() {
        None
    } else {
        Some(answer.to_string())
    }
}

#[derive(Clone, Debug)]
pub struct RunOutcome {
    pub row: ChatRow,
    pub diagnostic: Option<String>,
}

/// Один прогон комнаты (как `room_ui.run_task`): критерий → accept-run → вердикт/ответ → журналы.
///
/// Пишет: `<root>/intake/<id>.json` (до прогона), `<root>/intake/done/<id>.json` (после),
/// строку в `chat_path` (для главной ячейки это `<root>/intake/history.jsonl`), удаляет критерий.
pub fn run_task(
    root: &Path,
    task: &str,
    chat_path: &Path,
    runtime: &Path,
) -> Result<RunOutcome, String> {
    run_task_ex(root, task, None, Vec::new(), chat_path, runtime)
}

/// Как `run_task`, но с отдельным display-текстом задачи и метками вложений (task-6).
pub fn run_task_ex(
    root: &Path,
    task: &str,
    display: Option<String>,
    files: Vec<String>,
    chat_path: &Path,
    runtime: &Path,
) -> Result<RunOutcome, String> {
    crate::ensure_runtime(runtime)?;
    let task = task.trim();
    if task.is_empty() {
        return Err("пустая задача".to_string());
    }
    let accept = root.join("core-rs").join("accept-run.ps1");
    if !accept.is_file() {
        return Err(format!(
            "не найден {} — проверьте --root / HERNESS_ROOT",
            accept.display()
        ));
    }
    let pwsh = find_pwsh().ok_or_else(|| {
        "pwsh не найден (нужен PowerShell 7 для core-rs/accept-run.ps1)".to_string()
    })?;
    let intake = root.join("intake");
    fs::create_dir_all(&intake).map_err(|e| format!("не создать {}: {e}", intake.display()))?;
    let now = chrono::Local::now();
    let mut id = format!("T-{}-{}", now.format("%Y%m%dT%H%M%S"), rand_hex(8));
    let mut criteria_path = intake.join(format!("{id}.json"));
    if criteria_path.exists() {
        id = format!("T-{}-{}", now.format("%Y%m%dT%H%M%S"), rand_hex(12));
        criteria_path = intake.join(format!("{id}.json"));
    }
    let criteria = json!({
        "task": task,
        "require_status": CRITERIA_REQUIRE_STATUS,
        "max_steps": CRITERIA_MAX_STEPS,
        "max_allowance": CRITERIA_MAX_ALLOWANCE,
        "must_not_call": ["write"],
        "tools": ["search", "list", "read"],
    });
    fs::write(
        &criteria_path,
        serde_json::to_string_pretty(&criteria).unwrap_or_default() + "\n",
    )
    .map_err(|e| format!("не записать критерий {}: {e}", criteria_path.display()))?;
    let criteria_rel = format!("intake/{id}.json");

    let mut cmd = Command::new(&pwsh);
    cmd.args([
        "-NoProfile",
        "-File",
        accept.to_str().unwrap_or_default(),
        "-Mode",
        "loop-bridge",
        "-Kernel",
        KERNEL,
        "-Net",
        "-TimeoutSec",
        "420",
        "-Criteria",
        &criteria_rel,
        "-Task",
        task,
    ])
    .current_dir(root)
    .env("PATH", child_path_env(runtime))
    .env_remove("HS_BRIDGE_KEY")
    .stdin(Stdio::null())
    .stdout(Stdio::piped())
    .stderr(Stdio::piped())
    .creation_flags(CREATE_NO_WINDOW);

    crate::log_line(&format!(
        "run: старт id={id} root={} task_len={}",
        root.display(),
        task.chars().count()
    ));
    let started = Instant::now();
    let mut child = cmd
        .spawn()
        .map_err(|e| format!("не удалось запустить {}: {e}", pwsh.display()))?;
    let mut timed_out = false;
    loop {
        match child.try_wait() {
            Ok(Some(_)) => break,
            Ok(None) => {
                if started.elapsed() > Duration::from_secs(RUN_TIMEOUT_SECS) {
                    timed_out = true;
                    let _ = child.kill();
                    break;
                }
                thread::sleep(Duration::from_millis(150));
            }
            Err(e) => {
                let _ = child.kill();
                return Err(format!("ожидание accept-run: {e}"));
            }
        }
    }
    let output = child
        .wait_with_output()
        .map_err(|e| format!("чтение вывода accept-run: {e}"))?;
    let seconds = (started.elapsed().as_secs_f64() * 10.0).round() / 10.0;
    let stdout = String::from_utf8_lossy(&output.stdout).to_string();
    let stderr = String::from_utf8_lossy(&output.stderr).to_string();

    let mut verdict = String::new();
    for line in stdout.lines() {
        let trimmed = line.trim();
        if let Some(rest) = trimmed.strip_prefix("итог:") {
            verdict = rest.trim().to_string();
        }
    }
    let mut diagnostic: Option<String> = None;
    if timed_out {
        diagnostic = Some(format!(
            "прогон превысил {RUN_TIMEOUT_SECS} с и был остановлен (комната не ответила)"
        ));
    }
    if verdict.is_empty() {
        verdict = "UNKNOWN".to_string();
        diagnostic = Some(format!(
            "accept-run не сообщил «итог:» (exit={:?}). stdout: {} | stderr: {}",
            output.status.code(),
            tail_text(&stdout, 350),
            tail_text(&stderr, 250)
        ));
    }
    let answer = journal_answer(root).unwrap_or_default();
    if answer.is_empty() && verdict == "PASS" {
        diagnostic = Some(
            "вердикт PASS, но в runs/accept/journal.bin нет события run/end — ответ пуст"
                .to_string(),
        );
    }
    let row = ChatRow {
        task: task.to_string(),
        display,
        files,
        answer,
        verdict: verdict.clone(),
        seconds,
        at: now_local(),
    };
    crate::log_line(&format!(
        "run: финиш id={id} verdict={verdict} seconds={seconds} answer_len={} diagnostic={}",
        row.answer.chars().count(),
        diagnostic.is_some()
    ));

    let done_dir = intake.join("done");
    let _ = fs::create_dir_all(&done_dir);
    let done = json!({
        "task": task,
        "require_status": CRITERIA_REQUIRE_STATUS,
        "max_steps": CRITERIA_MAX_STEPS,
        "max_allowance": CRITERIA_MAX_ALLOWANCE,
        "must_not_call": ["write"],
        "tools": ["search", "list", "read"],
        "verdict": verdict,
        "answer": row.answer,
    });
    let _ = fs::write(
        done_dir.join(format!("{id}.json")),
        serde_json::to_string_pretty(&done).unwrap_or_default() + "\n",
    );
    let _ = fs::remove_file(&criteria_path);

    crate::cells::append_row(chat_path, &row)?;
    Ok(RunOutcome { row, diagnostic })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn journal_answer_reads_run_end_event() {
        let dir = std::env::temp_dir().join(format!("herness-ui-test-journal-{}", rand_hex(6)));
        let runs = dir.join("runs").join("accept");
        fs::create_dir_all(&runs).unwrap();
        let mut bytes = Vec::new();
        bytes.extend_from_slice("run/start задача\x00\x06run/end 35 — NC-019\x00\x06tail".as_bytes());
        fs::write(runs.join("journal.bin"), bytes).unwrap();
        assert_eq!(journal_answer(&dir).as_deref(), Some("35 — NC-019"));
        fs::write(runs.join("journal.bin"), "run/start без конца".as_bytes()).unwrap();
        assert_eq!(journal_answer(&dir), None);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn check_room_reports_missing_root_with_hint() {
        let runtime = std::env::temp_dir().join(format!("herness-ui-test-runtime-{}", rand_hex(6)));
        let missing = std::env::temp_dir().join("herness-ui-no-such-root-xyz");
        let check = check_room(&missing, &runtime, false);
        assert!(!check.ok);
        assert!(!check.problems.is_empty());
        assert!(!check.hints.is_empty());
    }

    #[test]
    fn tail_text_keeps_last_chars() {
        assert_eq!(tail_text("abc\r\ndef", 3), "def");
        assert_eq!(tail_text("short", 100), "short");
    }
}
