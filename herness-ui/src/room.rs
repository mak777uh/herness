//! Готовность комнаты и прогон задачи через `core-rs/accept-run.ps1`.

use std::ffi::OsString;
use std::fs;
use std::os::windows::process::CommandExt;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::thread;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use serde_json::json;
use serde::{Deserialize, Serialize};

use crate::cells::ChatRow;
use crate::metrics::TokenUsage;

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
/// Одна попытка: напрямую python.exe или через runtime-шим `python.cmd` (он сам ставит PYTHONPATH).
fn manifest_check_attempt(root: &Path, runtime: &Path, use_cmd: bool) -> Result<String, String> {
    let mut cmd = if use_cmd {
        let shim = runtime.join("python.cmd");
        if !shim.is_file() {
            return Err(format!("нет runtime-шима {}", shim.display()));
        }
        Command::new(&shim)
    } else {
        let python = find_python().ok_or_else(|| "python.exe не найден".to_string())?;
        Command::new(&python)
    };
    cmd.arg(root.join("bin").join("build_room.py"))
        .arg("--check")
        .current_dir(root)
        .env("PATH", child_path_env(runtime))
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .creation_flags(CREATE_NO_WINDOW);
    if !use_cmd {
        cmd.env("PYTHONPATH", runtime);
    }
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

/// Транзиентные ошибки запуска wsl/python, при которых имеет смысл повторить проверку
/// (E_ACCESSDENIED / 0x80070005 / таймаут / rc=-1), НЕ ослабляя саму deep-проверку:
/// реальное расхождение образа/документов (нет совпадения с манифестом) — не transient.
pub fn is_transient_manifest_error(err: &str) -> bool {
    let lower = err.to_ascii_lowercase();
    [
        "e_accessdenied",
        "e_access_denied",
        "0x80070005",
        "access is denied",
        "access denied",
        "wsl/e_",
        "rc=-1",
        "timed out",
        "timeout",
        "e_fail",
        "не удалось запустить python",
    ]
    .iter()
    .any(|pat| lower.contains(pat))
}

/// `python bin/build_room.py --check` с устойчивостью к интермиттентному E_ACCESSDENIED
/// (task-3, D-56): до 3 попыток — python.exe, повтор python.exe через 0.5 с, затем
/// runtime-шим `python.cmd` через 1 с. Повторяем только transient-ошибки; mismatch образа
/// возвращается сразу. Глубина проверки (совпадение с манифестом) не меняется.
pub fn manifest_check(root: &Path, runtime: &Path) -> Result<String, String> {
    let plan: [(bool, u64); 3] = [(false, 0), (false, 500), (true, 1000)];
    let mut last_err = String::new();
    for (i, (use_cmd, wait_ms)) in plan.iter().enumerate() {
        if *wait_ms > 0 {
            thread::sleep(Duration::from_millis(*wait_ms));
        }
        match manifest_check_attempt(root, runtime, *use_cmd) {
            Ok(line) => {
                if i > 0 {
                    crate::log_line(&format!(
                        "room: manifest_check ок на попытке {} ({})",
                        i + 1,
                        if *use_cmd { "python.cmd" } else { "python.exe" }
                    ));
                }
                return Ok(line);
            }
            Err(err) => {
                let transient = is_transient_manifest_error(&err);
                crate::log_line(&format!(
                    "room: manifest_check попытка {} ({}) не прошла (transient={transient}): {}",
                    i + 1,
                    if *use_cmd { "python.cmd" } else { "python.exe" },
                    tail_text(&err, 200)
                ));
                last_err = err;
                if !transient {
                    break;
                }
            }
        }
    }
    Err(last_err)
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

/// Canonical-метрики последнего LLM-вызова комнаты из журнала (task-25; формат
/// `usage {"step":N,"spent":…,"metrics":{ttft_ms,gen_ms,wall_ms,model,context_window,
/// allowance,cache_hit_rate,context_used_*,usage:{input_tokens,output_tokens,…}}}`).
/// Используется для строки metrics комнаты и (после task-37) TTFT/usage в UI.
#[derive(Clone, Debug, Default)]
pub struct RoomUsage {
    pub model: Option<String>,
    pub usage: Option<TokenUsage>,
    pub ttft_ms: Option<u64>,
    pub gen_ms: Option<u64>,
    pub wall_ms: Option<u64>,
    pub context_window: Option<u64>,
    pub allowance: Option<f64>,
    pub cache_hit_rate: Option<f32>,
    pub context_used_tokens: Option<u64>,
    pub context_used_pct: Option<f32>,
}

fn u64_field(v: &serde_json::Value, key: &str) -> Option<u64> {
    v.get(key).and_then(|x| {
        x.as_u64()
            .or_else(|| x.as_f64().map(|f| f.max(0.0) as u64))
    })
}

fn f64_field(v: &serde_json::Value, key: &str) -> Option<f64> {
    v.get(key).and_then(|x| x.as_f64())
}

/// Последний `usage {…}` из journal.bin (ищем с конца; JSON с балансом скобок и строками).
pub fn journal_usage(root: &Path) -> Option<RoomUsage> {
    let path = root.join("runs").join("accept").join("journal.bin");
    let bytes = fs::read(path).ok()?;
    let text = String::from_utf8_lossy(&bytes);
    let idx = text.rfind("usage {")?;
    let rest = &text[idx + "usage ".len()..];
    // Найти конец JSON по балансу фигурных скобок (с учётом строк/экранирования).
    let mut depth = 0i32;
    let mut in_string = false;
    let mut escaped = false;
    let mut end: Option<usize> = None;
    for (i, ch) in rest.char_indices() {
        if in_string {
            if escaped {
                escaped = false;
            } else if ch == '\\' {
                escaped = true;
            } else if ch == '"' {
                in_string = false;
            }
            continue;
        }
        match ch {
            '"' => in_string = true,
            '{' => depth += 1,
            '}' => {
                depth -= 1;
                if depth == 0 {
                    end = Some(i + ch.len_utf8());
                    break;
                }
            }
            _ => {}
        }
    }
    let end = end?;
    let value: serde_json::Value = serde_json::from_str(&rest[..end]).ok()?;
    let metrics = value.get("metrics").unwrap_or(&value);
    Some(RoomUsage {
        model: metrics
            .get("model")
            .and_then(|m| m.as_str())
            .map(|s| s.to_string()),
        usage: crate::stream::usage_from_json(metrics),
        ttft_ms: u64_field(metrics, "ttft_ms"),
        gen_ms: u64_field(metrics, "gen_ms"),
        wall_ms: u64_field(metrics, "wall_ms"),
        context_window: u64_field(metrics, "context_window"),
        allowance: f64_field(metrics, "allowance"),
        cache_hit_rate: f64_field(metrics, "cache_hit_rate").map(|v| v as f32),
        context_used_tokens: u64_field(metrics, "context_used_tokens"),
        context_used_pct: f64_field(metrics, "context_used_pct").map(|v| v as f32),
    })
}

/// D-68: человеческий ответ backend из `<root>/runs/accept/user-message.json`
/// (`{verdict, kind, raw_answer, user_message, display_answer}`); raw остаётся в журнале.
/// Файл принимается только если записан в этом прогоне (mtime >= since − 2 с), иначе
/// старый файл мог бы приклеиться к новому прогону.
pub fn read_user_message(root: &Path, since: SystemTime) -> Option<String> {
    let path = root.join("runs").join("accept").join("user-message.json");
    let meta = fs::metadata(&path).ok()?;
    if let Ok(modified) = meta.modified() {
        if modified + Duration::from_secs(2) < since {
            return None;
        }
    }
    let text = fs::read_to_string(&path).ok()?;
    let value: serde_json::Value = serde_json::from_str(&text).ok()?;
    for key in ["user_message", "display_answer"] {
        if let Some(message) = value
            .get(key)
            .and_then(|v| v.as_str())
            .map(str::trim)
            .filter(|m| !m.is_empty())
        {
            return Some(message.to_string());
        }
    }
    None
}

pub const DELIVERY_FAILURE_TEXT: &str =
    "Не удалось доставить результат прогона в интерфейс. Проверьте соединение и повторите попытку; подробности — в «Деталях».";
pub const FINALIZATION_FAILURE_CODE: &str = "FINALIZATION_FAILURE";

/// T-274: display-safe view of finalization.json / exit7 / FINALIZATION_FAILURE.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct FinalizationUi {
    pub delivery_failed: bool,
    pub telemetry_failed: bool,
    pub recovered: bool,
    pub verdict: Option<String>,
    pub source: String,
    pub diagnostic: Option<String>,
}

fn exit_display(exit_code: Option<i32>) -> String {
    exit_code
        .map(|code| code.to_string())
        .unwrap_or_else(|| "?".to_string())
}

fn diagnostic_fragment(value: Option<&str>) -> String {
    value
        .unwrap_or("")
        .replace(['\n', '\r'], " ")
        .trim()
        .chars()
        .take(300)
        .collect()
}

fn read_finalization_json(root: &Path, run_id: &str, since: SystemTime) -> Option<serde_json::Value> {
    let path = root.join("runs").join("accept").join("finalization.json");
    let meta = fs::metadata(&path).ok()?;
    if let Ok(modified) = meta.modified() {
        if modified + Duration::from_secs(2) < since {
            return None;
        }
    }
    let text = fs::read_to_string(&path).ok()?;
    let value: serde_json::Value = serde_json::from_str(&text).ok()?;
    if !value.is_object() {
        return None;
    }
    if let Some(run) = value.get("run").and_then(|v| v.as_str()) {
        if !run.is_empty() && run != run_id {
            return None;
        }
    }
    Some(value)
}

fn stdout_reason(stdout: &str) -> Option<serde_json::Value> {
    let mut found = None;
    for line in stdout.lines() {
        let trimmed = line.trim();
        if let Some(rest) = trimmed.strip_prefix("причина:") {
            if let Ok(value) = serde_json::from_str::<serde_json::Value>(rest.trim()) {
                if value.is_object() {
                    found = Some(value);
                }
            }
        }
    }
    found
}

/// T-274: separate delivery failure from telemetry-only failure and from generic
/// UNKNOWN. Structured finalization.json is authoritative when it has delivery.ok;
/// missing/corrupt file falls back to exit7 or FINALIZATION_FAILURE in stdout.
pub fn inspect_finalization(
    root: &Path,
    run_id: &str,
    since: SystemTime,
    exit_code: Option<i32>,
    stdout: &str,
    verdict_hint: &str,
) -> FinalizationUi {
    let mut out = FinalizationUi::default();
    let data = read_finalization_json(root, run_id, since);
    let reason = stdout_reason(stdout);
    if let Some(data) = &data {
        if let Some(v) = data
            .get("verdict")
            .and_then(|v| v.as_str())
            .or_else(|| data.pointer("/execution/verdict").and_then(|v| v.as_str()))
            .map(str::trim)
            .filter(|v| !v.is_empty())
        {
            out.verdict = Some(v.to_string());
        }
        if let Some(tok) = data.pointer("/telemetry/ok").and_then(|v| v.as_bool()) {
            out.telemetry_failed = !tok;
        }
        if let Some(delivery_ok) = data.pointer("/delivery/ok").and_then(|v| v.as_bool()) {
            out.source = "finalization.json".to_string();
            out.recovered = data
                .pointer("/delivery/recovered")
                .and_then(|v| v.as_bool())
                .unwrap_or(false);
            out.delivery_failed = !delivery_ok;
            if out.delivery_failed {
                let effective = if !verdict_hint.trim().is_empty() {
                    verdict_hint.trim()
                } else {
                    out.verdict.as_deref().unwrap_or("—")
                };
                let status = data
                    .pointer("/delivery/status")
                    .and_then(|v| v.as_str())
                    .unwrap_or("failed");
                let err = diagnostic_fragment(data.pointer("/delivery/error").and_then(|v| v.as_str()));
                let mut diag = format!(
                    "Доставка ответа не подтверждена: {FINALIZATION_FAILURE_CODE} \
                     (exit={}; источник: finalization.json; delivery={status}; recovered={}). \
                     Исходный вердикт сохранён: {effective}.",
                    exit_display(exit_code),
                    out.recovered,
                );
                if !err.is_empty() {
                    diag.push_str(&format!(" Ошибка доставки: {err}"));
                }
                out.diagnostic = Some(diag);
            }
            return out;
        }
    }
    let code = reason
        .as_ref()
        .and_then(|r| r.get("code"))
        .and_then(|v| v.as_str())
        .unwrap_or("");
    if exit_code == Some(7) || code == FINALIZATION_FAILURE_CODE {
        out.delivery_failed = true;
        out.source = if code == FINALIZATION_FAILURE_CODE {
            "stdout_reason".to_string()
        } else {
            "exit_code".to_string()
        };
        let effective = if !verdict_hint.trim().is_empty() {
            verdict_hint.trim()
        } else {
            out.verdict.as_deref().unwrap_or("—")
        };
        out.diagnostic = Some(format!(
            "Доставка ответа не подтверждена: {FINALIZATION_FAILURE_CODE} \
             (exit={}; источник: {}; finalization.json отсутствует, повреждён или не содержит delivery.ok). \
             Исходный вердикт сохранён: {effective}.",
            exit_display(exit_code),
            out.source,
        ));
    }
    out
}

/// D-67: prestart тёплого демона при старте GUI/readiness (`python bin/warm_room.py
/// --prestart`); не блокирует UI, daemon сам держит QEMU/idle/fallback. Нет скрипта → no-op.
pub fn warm_prestart(root: &Path, runtime: &Path) -> Result<bool, String> {
    let script = root.join("bin").join("warm_room.py");
    if !script.is_file() {
        return Ok(false);
    }
    let python = find_python().ok_or_else(|| "python.exe не найден".to_string())?;
    let mut cmd = Command::new(&python);
    cmd.arg(&script)
        .arg("--prestart")
        .current_dir(root)
        .env("PYTHONPATH", runtime)
        .env("PATH", child_path_env(runtime))
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .creation_flags(CREATE_NO_WINDOW);
    let mut child = cmd
        .spawn()
        .map_err(|e| format!("не удалось запустить warm prestart: {e}"))?;
    crate::log_line(&format!(
        "warm: prestart запущен (bin/warm_room.py --prestart, root={})",
        root.display()
    ));
    let root_log = root.to_path_buf();
    std::thread::spawn(move || match child.wait() {
        Ok(status) => crate::log_line(&format!(
            "warm: prestart завершён exit={:?} root={}",
            status.code(),
            root_log.display()
        )),
        Err(err) => crate::log_line(&format!("warm: prestart ошибка ожидания: {err}")),
    });
    Ok(true)
}

/// D-69: классификатора/chat-ворот в UI нет — единый прямой путь через комнату с активными
/// read/list/search (S13); модель сама решает, звать ли инструменты. Критерий всегда прежний
/// read-only tool-loop (`done`, 24 шага, search/list/read, write запрещён).
pub fn criteria_for(task: &str) -> serde_json::Value {
    json!({
        "task": task,
        "require_status": CRITERIA_REQUIRE_STATUS,
        "max_steps": CRITERIA_MAX_STEPS,
        "max_allowance": CRITERIA_MAX_ALLOWANCE,
        "must_not_call": ["write"],
        "tools": ["search", "list", "read"],
    })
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
    run_task_ex(root, task, None, Vec::new(), chat_path, runtime, "")
}

/// Как `run_task`, но с отдельным display-текстом задачи и метками вложений (task-6).
pub fn run_task_ex(
    root: &Path,
    task: &str,
    display: Option<String>,
    files: Vec<String>,
    chat_path: &Path,
    runtime: &Path,
    effort: &str,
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
    let criteria = criteria_for(task);
    fs::write(
        &criteria_path,
        serde_json::to_string_pretty(&criteria).unwrap_or_default() + "\n",
    )
    .map_err(|e| format!("не записать критерий {}: {e}", criteria_path.display()))?;
    let criteria_rel = format!("intake/{id}.json");
    let run_started_sys = SystemTime::now();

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
    let effort = effort.trim();
    if !effort.is_empty() {
        // D-96: backend читает HS_REASONING_EFFORT (warm_room/HttpBridge); без этого чип effort — ложный.
        cmd.env("HS_REASONING_EFFORT", effort);
    }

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
    let finalization = inspect_finalization(
        root,
        &id,
        run_started_sys,
        output.status.code(),
        &stdout,
        &verdict,
    );
    if verdict.is_empty() {
        if let Some(v) = &finalization.verdict {
            verdict = v.clone();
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
    let mut user_message = read_user_message(root, run_started_sys);
    if answer.is_empty() && verdict == "PASS" {
        diagnostic = Some(
            "вердикт PASS, но в runs/accept/journal.bin нет события run/end — ответ пуст"
                .to_string(),
        );
    }
    // T-274: delivery failure is separate from execution verdict and from
    // telemetry-only failure. The original verdict stays in `row.verdict`;
    // main bubble gets an explicit human message with a next step, details
    // get the structured finalization diagnostic.
    if finalization.delivery_failed {
        user_message = Some(DELIVERY_FAILURE_TEXT.to_string());
        diagnostic = Some(
            finalization
                .diagnostic
                .clone()
                .unwrap_or_else(|| format!("Доставка ответа не подтверждена: {FINALIZATION_FAILURE_CODE}")),
        );
    }
    let mut extra = std::collections::HashMap::new();
    if finalization.delivery_failed {
        extra.insert("delivery_failed".to_string(), json!(true));
    }
    let row = ChatRow {
        task: task.to_string(),
        display,
        files,
        answer,
        verdict: verdict.clone(),
        seconds,
        at: now_local(),
        user_message,
        diagnostic: diagnostic.clone(),
        actions: Vec::new(),
        todos: Vec::new(),
        pending: false,
        id: Some(id.clone()),
        extra,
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
    let mut done = done;
    if let Some(message) = &row.user_message {
        done["user_message"] = json!(message);
    }
    if let Some(diag) = &row.diagnostic {
        done["diagnostic"] = json!(diag);
    }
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
    fn journal_usage_reads_last_canonical_metrics() {
        let dir = std::env::temp_dir().join(format!("herness-ui-test-usage-{}", rand_hex(6)));
        let runs = dir.join("runs").join("accept");
        fs::create_dir_all(&runs).unwrap();
        let older = r#"usage {"step":1,"spent":0.0,"metrics":{"ttft_ms":null,"context_window":null,"wall_ms":900,"usage":{"input_tokens":10,"output_tokens":5,"cache_read_tokens":0,"cache_write_tokens":null,"reasoning_tokens":2,"estimated":false}}}"#;
        let last = r#"usage {"step":4,"spent":0.0,"metrics":{"allowance":null,"cache_hit_rate":0.10569777339696884,"context_used_pct":null,"context_used_tokens":2422,"context_window":null,"gen_ms":null,"model":"deepseek-v4.1-flash","ttft_ms":null,"wall_ms":3576,"usage":{"billed_input":2422,"cache_hit_rate":0.10569777339696884,"cache_read_tokens":256,"cache_write_tokens":null,"estimated":false,"input_tokens":2166,"output_tokens":226,"reasoning_tokens":209,"total_tokens":2652}}}"#;
        let mut bytes = Vec::new();
        bytes.extend_from_slice(b"run/start \xd0\xb7\xd0\xb0\xd0\xb4\xd0\xb0\xd1\x87\xd0\xb0\x00\x06");
        bytes.extend_from_slice(older.as_bytes());
        bytes.extend_from_slice(b"\x00\x06");
        bytes.extend_from_slice(last.as_bytes());
        bytes.extend_from_slice(b"\x00\x06run/end 44\x00");
        fs::write(runs.join("journal.bin"), bytes).unwrap();
        let u = journal_usage(&dir).expect("usage из журнала");
        assert_eq!(u.model.as_deref(), Some("deepseek-v4.1-flash"));
        assert_eq!(u.ttft_ms, None, "task-25: ttft пока null; после task-37 будет число");
        assert_eq!(u.wall_ms, Some(3576));
        assert_eq!(u.context_used_tokens, Some(2422));
        let usage = u.usage.expect("canonical usage");
        assert_eq!(usage.input_tokens, 2166);
        assert_eq!(usage.output_tokens, 226);
        assert_eq!(usage.cache_read_tokens, Some(256));
        assert_eq!(usage.reasoning_tokens, Some(209));
        assert_eq!(usage.billed_input(), 2422);
        assert_eq!(usage.total(), 2652);
        assert!((u.cache_hit_rate.unwrap() - 0.10569777).abs() < 1e-4);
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

    /// task-3/D-56: transient E_ACCESSDENIED/wsl-ошибки ретраятся; реальное расхождение
    /// образа/документов — нет (deep-проверка не ослабляется).
    #[test]
    fn manifest_error_classifier_retries_only_transient() {
        assert!(is_transient_manifest_error(
            "проверка комнаты (`python bin/build_room.py --check`) не прошла: Wsl/E_ACCESSDENIED rc=-1"
        ));
        assert!(is_transient_manifest_error("failed to setup loop device: 0x80070005 Access is denied"));
        assert!(is_transient_manifest_error("wsl timed out after 30s"));
        assert!(is_transient_manifest_error("не удалось запустить python: access denied"));
        assert!(!is_transient_manifest_error(
            "ПРОБЛЕМЫ: CLAIMS.md: содержимое расходится (1 из 1); README.md: содержимое расходится (1 из 1)"
        ));
        assert!(!is_transient_manifest_error("образ не совпадает с манифестом"));
        assert!(!is_transient_manifest_error("python.exe не найден"));
        assert!(!is_transient_manifest_error("exit=Some(1)"));
    }

    #[test]
    fn criteria_is_single_direct_path_without_chat_gate() {
        // D-69: классификатора/chat-ворот нет — «привеь», «раскажи стих» и файловые задачи
        // идут одним прямым путём (read/list/search активны, write запрещён, S13 не ослаблен).
        for task in [
            "привеь",
            "привет",
            "раскажи стих",
            "Сколько строк в NOT-CLAIMED.md? Ответь только числом.",
            "найди все текстовые файлы",
        ] {
            let criteria = criteria_for(task);
            assert!(criteria.get("chat").is_none(), "chat-ворота убраны (D-69): {task:?}");
            assert_eq!(criteria["require_status"], "done");
            assert_eq!(criteria["max_steps"], 24);
            assert_eq!(criteria["tools"], json!(["search", "list", "read"]));
            assert_eq!(criteria["must_not_call"], json!(["write"]));
            assert_eq!(criteria["max_allowance"], 0.1);
        }
    }

    #[test]
    fn user_message_reads_fresh_file_and_ignores_stale() {
        let dir = std::env::temp_dir().join(format!("herness-ui-test-usermsg-{}", rand_hex(6)));
        let runs = dir.join("runs").join("accept");
        fs::create_dir_all(&runs).unwrap();
        assert_eq!(read_user_message(&dir, SystemTime::now()), None, "файла нет");
        let path = runs.join("user-message.json");
        fs::write(
            &path,
            r#"{"verdict":"PASS","kind":"chat","raw_answer":"привет!","user_message":"Привет! Чем помочь?","display_answer":"Привет!"}"#,
        )
        .unwrap();
        assert_eq!(
            read_user_message(&dir, SystemTime::now() - Duration::from_secs(5)).as_deref(),
            Some("Привет! Чем помочь?"),
            "свежий user_message этого прогона"
        );
        // display_answer fallback, если user_message пустой
        fs::write(&path, r#"{"user_message":"  ","display_answer":"Привет!"}"#).unwrap();
        assert_eq!(
            read_user_message(&dir, SystemTime::now() - Duration::from_secs(5)).as_deref(),
            Some("Привет!")
        );
        // старый файл (mtime 120 с назад) при новом прогоне → игнор (не клеим прошлый ответ)
        {
            let f = fs::OpenOptions::new().write(true).open(&path).unwrap();
            f.set_modified(SystemTime::now() - Duration::from_secs(120)).unwrap();
        }
        assert_eq!(
            read_user_message(&dir, SystemTime::now()).as_deref(),
            None,
            "stale user-message.json не принимается"
        );
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn t274_structured_delivery_failure_is_human_visible_and_distinct() {
        let dir = std::env::temp_dir().join(format!("herness-ui-test-finalization-{}", rand_hex(6)));
        let runs = dir.join("runs").join("accept");
        fs::create_dir_all(&runs).unwrap();
        let run = "T-274";
        let since = SystemTime::now() - Duration::from_secs(5);
        let value = json!({
            "run": run,
            "verdict": "FAIL",
            "execution": {"status": "completed", "verdict": "FAIL"},
            "delivery": {
                "ok": false, "status": "failed", "recovered": false,
                "error": "OSError: simulated delivery failure"
            },
            "telemetry": {"ok": true, "status": "ok", "rc": 0, "error": null},
            "exit_code": 7
        });
        fs::write(runs.join("finalization.json"), value.to_string()).unwrap();
        let f = inspect_finalization(
            &dir, run, since, Some(7),
            "итог: FAIL\nпричина: {\"code\":\"FINALIZATION_FAILURE\",\"stage\":\"delivery\",\"retry\":false}\n",
            "FAIL",
        );
        assert!(f.delivery_failed);
        assert!(!f.telemetry_failed);
        assert_eq!(f.source, "finalization.json");
        assert_eq!(f.verdict.as_deref(), Some("FAIL"));
        let d = f.diagnostic.as_deref().unwrap_or("");
        assert!(d.contains("FINALIZATION_FAILURE"), "{d}");
        assert!(d.contains("delivery=failed") && d.contains("exit=7"), "{d}");
        assert!(d.contains("finalization.json") && d.contains("FAIL"), "{d}");

        let mut row = ChatRow::default();
        row.task = "Прочитай missing.txt".to_string();
        row.verdict = "FAIL".to_string();
        row.answer = "ждёт человека".to_string();
        row.user_message = Some(DELIVERY_FAILURE_TEXT.to_string());
        row.diagnostic = Some(d.to_string());
        let bubble = crate::human::human_answer(&row);
        assert_eq!(bubble, DELIVERY_FAILURE_TEXT);
        assert!(bubble.contains("Не удалось доставить результат"));
        assert!(!bubble.contains("Не удалось проверить результат"));
        assert!(crate::human::retry_text(&row).is_some(), "next step: retry");
        assert!(crate::human::details_text(&row).contains("FINALIZATION_FAILURE"));
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn t274_telemetry_only_failure_is_not_delivery_failure() {
        let dir = std::env::temp_dir().join(format!("herness-ui-test-finalization-tel-{}", rand_hex(6)));
        let runs = dir.join("runs").join("accept");
        fs::create_dir_all(&runs).unwrap();
        let run = "T-274-TEL";
        let value = json!({
            "run": run, "verdict": "FAIL",
            "execution": {"status": "completed", "verdict": "FAIL"},
            "delivery": {"ok": true, "status": "delivered", "recovered": false, "error": null},
            "telemetry": {"ok": false, "status": "failed", "rc": null, "error": "RuntimeError: telemetry disk full"},
            "exit_code": 0
        });
        fs::write(runs.join("finalization.json"), value.to_string()).unwrap();
        let f = inspect_finalization(
            &dir, run, SystemTime::now() - Duration::from_secs(5), Some(0), "итог: FAIL\n", "FAIL",
        );
        assert!(!f.delivery_failed, "telemetry-only failure must not show delivery error");
        assert!(f.telemetry_failed);
        assert!(f.diagnostic.is_none());
        assert_eq!(f.verdict.as_deref(), Some("FAIL"));
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn t274_missing_and_corrupt_finalization_fall_back_to_exit7_or_reason() {
        let dir = std::env::temp_dir().join(format!("herness-ui-test-finalization-fb-{}", rand_hex(6)));
        let runs = dir.join("runs").join("accept");
        fs::create_dir_all(&runs).unwrap();
        let run = "T-274-FB";
        let since = SystemTime::now() - Duration::from_secs(5);
        let stdout = "итог: PASS\nпричина: {\"code\":\"FINALIZATION_FAILURE\",\"stage\":\"delivery\",\"retry\":false}\n";
        let missing = inspect_finalization(&dir, run, since, Some(7), stdout, "PASS");
        assert!(missing.delivery_failed);
        assert_eq!(missing.source, "stdout_reason");
        let md = missing.diagnostic.as_deref().unwrap_or("");
        assert!(md.contains("FINALIZATION_FAILURE") && md.contains("exit=7") && md.contains("PASS"), "{md}");
        assert!(md.contains("отсутствует") || md.contains("повреждён"), "{md}");
        // corrupt file + exit 7 without reason
        fs::write(runs.join("finalization.json"), "{broken json").unwrap();
        let corrupt = inspect_finalization(&dir, run, since, Some(7), "итог: FAIL\n", "FAIL");
        assert!(corrupt.delivery_failed);
        assert_eq!(corrupt.source, "exit_code");
        let cd = corrupt.diagnostic.as_deref().unwrap_or("");
        assert!(cd.contains("FINALIZATION_FAILURE") && cd.contains("exit=7") && cd.contains("повреждён"), "{cd}");
        // no failure when exit0 and no finalization
        let normal = inspect_finalization(&dir, run, since, Some(0), "итог: PASS\n", "PASS");
        assert!(!normal.delivery_failed && normal.diagnostic.is_none());
        // structured file is authoritative even when exit code is 0, and can supply verdict
        fs::write(
            runs.join("finalization.json"),
            json!({"run": run, "verdict": "PASS",
                   "delivery": {"ok": false, "status": "failed", "recovered": false},
                   "telemetry": {"ok": true}}).to_string(),
        ).unwrap();
        let structured = inspect_finalization(&dir, run, since, Some(0), "", "");
        assert!(structured.delivery_failed);
        assert_eq!(structured.verdict.as_deref(), Some("PASS"));
        assert!(structured.diagnostic.as_deref().unwrap_or("").contains("finalization.json"));
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn warm_prestart_missing_script_is_noop() {
        let dir = std::env::temp_dir().join(format!("herness-ui-test-warm-{}", rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        assert_eq!(warm_prestart(&dir, &dir).unwrap(), false);
        let _ = fs::remove_dir_all(&dir);
        let _ = json!({}); // json import used in tests
    }
}

// ---------- Кэш готовности комнаты (task-36, D-56) ----------
// Быстрый путь при старте: валидный штамп `data/room-check.json` с совпавшим отпечатком
// (lab/room.json, образ, hs-core, ядра/initramfs, README/CLAIMS/NOT-CLAIMED, docs/, bin/) —
// без WSL/loop-mount. Глубокая проверка (`build_room.py --check`) — только в фоне/по кнопке.
// В штампе нет секретов — только ok/время/отпечаток/проблемы.

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ReadinessCache {
    pub ok: bool,
    /// Локальное ISO-время проверки "YYYY-MM-DDTHH:MM:SS".
    pub checked_at: String,
    pub checked_at_unix: u64,
    pub fingerprint: String,
    #[serde(default)]
    pub problems: Vec<String>,
    #[serde(default)]
    pub deep: bool,
    #[serde(default)]
    pub duration_ms: u64,
}

pub fn readiness_cache_path(data_dir: &Path) -> PathBuf {
    data_dir.join("room-check.json")
}

fn sig_line(out: &mut Vec<String>, root: &Path, rel: &str) {
    let path = root.join(rel);
    match fs::metadata(&path) {
        Ok(meta) => {
            let mtime = meta
                .modified()
                .ok()
                .and_then(|t| t.duration_since(UNIX_EPOCH).ok())
                .map(|d| d.as_millis())
                .unwrap_or(0);
            out.push(format!("{rel}:{}:{mtime}", meta.len()));
        }
        Err(_) => out.push(format!("{rel}:missing")),
    }
}

fn collect_dir_sigs(out: &mut Vec<String>, root: &Path, rel_dir: &str, depth: usize) {
    if depth == 0 {
        return;
    }
    let Ok(entries) = fs::read_dir(root.join(rel_dir)) else {
        return;
    };
    for entry in entries.flatten() {
        let name = entry.file_name().to_string_lossy().to_string();
        let rel = format!("{rel_dir}/{name}");
        if entry.path().is_dir() {
            collect_dir_sigs(out, root, &rel, depth - 1);
        } else {
            sig_line(out, root, &rel);
        }
    }
}

/// FNV-1a 64 по содержимому файла (детерминированно между сборками/CI; файл маленький).
fn content_hash(path: &Path) -> Option<String> {
    let bytes = fs::read(path).ok()?;
    let mut hash: u64 = 0xcbf2_9ce4_8422_2325;
    for byte in bytes {
        hash ^= byte as u64;
        hash = hash.wrapping_mul(0x0000_0100_0000_01b3);
    }
    Some(format!("{hash:016x}"))
}

/// Отпечаток готовности: размер+mtimestamp в мс для файлов (без WSL), **плюс контент-хеш
/// `lab/room.json`** (FNV-1a 64) — ловит same-size/совпавший-тик-mtime правку манифеста
/// (daily CI, D-62: тест менял version 1→3 того же размера). Секретов не содержит.
pub fn readiness_fingerprint(root: &Path) -> String {
    use std::collections::hash_map::DefaultHasher;
    use std::hash::{Hash, Hasher};
    let mut lines: Vec<String> = Vec::new();
    for rel in [
        "lab/room.json",
        "core-rs/acc.img",
        "core-rs/hs-core",
        "core-rs/boot/vmlinuz-own-hardened2",
        "core-rs/boot/initramfs.cpio.gz",
        "README.md",
        "CLAIMS.md",
        "NOT-CLAIMED.md",
    ] {
        sig_line(&mut lines, root, rel);
    }
    let manifest_rel = "lab/room.json";
    lines.push(format!(
        "{manifest_rel}:content:{}",
        content_hash(&root.join(manifest_rel)).unwrap_or_else(|| "none".to_string())
    ));
    if let Ok(entries) = fs::read_dir(root.join("core-rs").join("boot")) {
        for entry in entries.flatten() {
            let name = entry.file_name().to_string_lossy().to_string();
            if name.starts_with("vmlinuz") || name.starts_with("initramfs") {
                sig_line(&mut lines, root, &format!("core-rs/boot/{name}"));
            }
        }
    }
    collect_dir_sigs(&mut lines, root, "docs", 3);
    collect_dir_sigs(&mut lines, root, "bin", 1);
    lines.sort();
    lines.dedup();
    let mut hasher = DefaultHasher::new();
    for line in &lines {
        line.hash(&mut hasher);
    }
    format!("{:016x}", hasher.finish())
}

pub fn load_readiness_cache(data_dir: &Path) -> Option<ReadinessCache> {
    let text = fs::read_to_string(readiness_cache_path(data_dir)).ok()?;
    serde_json::from_str::<ReadinessCache>(&text).ok()
}

pub fn save_readiness_cache(data_dir: &Path, cache: &ReadinessCache) -> Result<(), String> {
    fs::create_dir_all(data_dir).map_err(|e| format!("не создать {}: {e}", data_dir.display()))?;
    let text = serde_json::to_string_pretty(cache).map_err(|e| e.to_string())?;
    fs::write(readiness_cache_path(data_dir), text + "\n")
        .map_err(|e| format!("не записать room-check.json: {e}"))
}

pub fn clear_readiness_cache(data_dir: &Path) {
    let _ = fs::remove_file(readiness_cache_path(data_dir));
}

/// Быстрый путь: валидный ok-штамп с совпавшим отпечатком. None → нужна глубокая проверка.
pub fn fast_readiness(root: &Path, data_dir: &Path) -> Option<ReadinessCache> {
    let cache = load_readiness_cache(data_dir)?;
    if !cache.ok {
        return None;
    }
    if cache.fingerprint != readiness_fingerprint(root) {
        return None;
    }
    Some(cache)
}

/// RoomCheck из кэша (для UI: «ok (проверено HH:MM)», без глубокого запуска).
pub fn cache_to_check(cache: &ReadinessCache) -> RoomCheck {
    RoomCheck {
        ok: cache.ok,
        problems: cache.problems.clone(),
        hints: Vec::new(),
        details: Vec::new(),
        manifest_ok: cache.ok.then_some(true),
        manifest_detail: format!("кэш readiness (проверено {})", cache.checked_at),
    }
}

#[cfg(test)]
mod readiness_tests {
    use super::*;

    fn tmp_root(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "herness-readiness-test-{tag}-{}-{}",
            std::process::id(),
            SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_nanos()).unwrap_or(0)
        ));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(dir.join("lab")).unwrap();
        fs::write(dir.join("lab").join("room.json"), "{\"version\":1}").unwrap();
        dir
    }

    #[test]
    fn fingerprint_changes_when_manifest_source_changes() {
        let root = tmp_root("fp");
        let fp1 = readiness_fingerprint(&root);
        let fp2 = readiness_fingerprint(&root);
        assert_eq!(fp1, fp2, "одинаковые файлы → одинаковый отпечаток");
        fs::create_dir_all(root.join("docs")).unwrap();
        fs::write(root.join("docs").join("x.md"), "one").unwrap();
        let fp3 = readiness_fingerprint(&root);
        assert_ne!(fp1, fp3, "новый файл в docs меняет отпечаток");
        fs::write(root.join("docs").join("x.md"), "two-longer").unwrap();
        let fp4 = readiness_fingerprint(&root);
        assert_ne!(fp3, fp4, "изменение размера/времени меняет отпечаток");
        fs::write(root.join("lab").join("room.json"), "{\"version\":2}").unwrap();
        let fp5 = readiness_fingerprint(&root);
        assert_ne!(fp4, fp5, "lab/room.json меняет отпечаток");
    }

    #[test]
    fn fast_readiness_requires_matching_fingerprint_and_ok() {
        let root = tmp_root("fast");
        let data = root.join("data");
        let fp = readiness_fingerprint(&root);
        let cache = ReadinessCache {
            ok: true,
            checked_at: "2026-12-15T13:20:00".into(),
            checked_at_unix: 1,
            fingerprint: fp.clone(),
            problems: vec![],
            deep: true,
            duration_ms: 1780,
        };
        save_readiness_cache(&data, &cache).unwrap();
        assert!(fast_readiness(&root, &data).is_some(), "совпавший штамп — быстрый путь");
        // изменился отпечаток → нужна глубокая проверка
        fs::write(root.join("lab").join("room.json"), "{\"version\":3}").unwrap();
        assert!(fast_readiness(&root, &data).is_none(), "отпечаток изменился → invalidate");
        // ok=false никогда не принимается быстрым путём
        let mut bad = cache.clone();
        bad.ok = false;
        save_readiness_cache(&data, &bad).unwrap();
        fs::write(root.join("lab").join("room.json"), "{\"version\":1}").unwrap();
        // fingerprint в кэше старый — даже после возврата файла нужен deep (проверяем сам факт)
        assert!(fast_readiness(&root, &data).is_none(), "ok=false → invalidate");
    }

    #[test]
    fn cache_roundtrip_and_corrupt_tolerated() {
        let root = tmp_root("corrupt");
        let data = root.join("data");
        assert!(load_readiness_cache(&data).is_none(), "нет файла → None");
        let cache = ReadinessCache {
            ok: true,
            checked_at: "2026-12-15T13:20:00".into(),
            checked_at_unix: 42,
            fingerprint: "abc".into(),
            problems: vec![],
            deep: true,
            duration_ms: 5,
        };
        save_readiness_cache(&data, &cache).unwrap();
        let loaded = load_readiness_cache(&data).unwrap();
        assert_eq!(loaded.fingerprint, "abc");
        assert_eq!(loaded.checked_at_unix, 42);
        fs::write(readiness_cache_path(&data), "{broken json").unwrap();
        assert!(load_readiness_cache(&data).is_none(), "битый JSON терпится");
        assert!(fast_readiness(&root, &data).is_none());
        clear_readiness_cache(&data);
        assert!(!readiness_cache_path(&data).exists());
        let check = cache_to_check(&cache);
        assert!(check.ok);
        assert!(check.problems.is_empty());
    }

    #[test]
    fn fingerprint_is_fast_and_stable() {
        let root = tmp_root("speed");
        let t = Instant::now();
        let a = readiness_fingerprint(&root);
        let ms = t.elapsed().as_millis();
        let b = readiness_fingerprint(&root);
        assert_eq!(a, b);
        assert!(ms < 500, "отпечаток только stat'ит файлы: {ms} мс");
        let text = fs::read_to_string(readiness_cache_path(&root.join("data"))).unwrap_or_default();
        assert!(!text.contains("sk-"), "в штампе нет секретов");
    }

    /// Regression D-62/daily CI: правка lab/room.json того же размера с тем же mtime
    /// (гранулярность ФС/быстрый тик) должна менять отпечаток и инвалидировать штамп —
    /// благодаря контент-хешу (FNV-1a 64) манифеста, а не только size+mtime.
    #[test]
    fn content_hash_detects_same_size_same_mtime_manifest_change() {
        let root = tmp_root("same-size");
        let data = root.join("data");
        let manifest = root.join("lab").join("room.json");
        let fp1 = readiness_fingerprint(&root);
        let meta1 = fs::metadata(&manifest).unwrap();
        let mtime1 = meta1.modified().unwrap();
        let size1 = meta1.len();
        let cache = ReadinessCache {
            ok: true,
            checked_at: "2026-12-15T14:00:00".into(),
            checked_at_unix: 7,
            fingerprint: fp1.clone(),
            problems: vec![],
            deep: true,
            duration_ms: 10,
        };
        save_readiness_cache(&data, &cache).unwrap();
        assert!(fast_readiness(&root, &data).is_some(), "валидный штамп — fast");

        // Тот же размер: {"version":1} → {"version":3}; возвращаем прежний mtime.
        assert_eq!(size1, "{\"version\":1}".len() as u64, "стартовый размер манифеста");
        fs::write(&manifest, "{\"version\":3}").unwrap();
        {
            let file = fs::OpenOptions::new().write(true).open(&manifest).unwrap();
            file.set_modified(mtime1).unwrap();
        }
        let meta2 = fs::metadata(&manifest).unwrap();
        assert_eq!(meta2.len(), size1, "размер файла тот же");
        assert_eq!(meta2.modified().unwrap(), mtime1, "mtime тот же (подменён обратно)");
        let fp2 = readiness_fingerprint(&root);
        assert_ne!(fp1, fp2, "контент-хеш ловит same-size/same-mtime правку lab/room.json");
        assert!(
            fast_readiness(&root, &data).is_none(),
            "штамп инвалидирован несмотря на тот же размер и mtime"
        );
        // Возврат содержимого возвращает и отпечаток (контент-хеш детерминирован).
        fs::write(&manifest, "{\"version\":1}").unwrap();
        {
            let file = fs::OpenOptions::new().write(true).open(&manifest).unwrap();
            file.set_modified(mtime1).unwrap();
        }
        assert_eq!(readiness_fingerprint(&root), fp1);
        assert!(fast_readiness(&root, &data).is_some(), "тот же контент+mtime → снова fast");
    }
}
