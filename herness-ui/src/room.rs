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

#[cfg(test)]
mod t363_ingress_tests {
    use super::*;

    #[test]
    fn t363_room_row_carries_raw_capture_identity() {
        let extra = capture_extra_fields(Some("chat-msg-1"), Some("raw-abc"));
        assert_eq!(extra.get("source_message_id").and_then(|v| v.as_str()), Some("chat-msg-1"));
        assert_eq!(extra.get("raw_id").and_then(|v| v.as_str()), Some("raw-abc"));
        // No capture identity for auto/board jobs; old behavior unchanged.
        assert!(capture_extra_fields(None, None).is_empty());
        assert!(capture_extra_fields(Some(" "), Some("")).is_empty());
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

/// T-549/T-552: decode child-process output.
///
/// Policy (deterministic best effort — the stream is already corrupt, exact recovery is not possible):
/// 1. Valid UTF-8 is returned verbatim, including embedded NUL: `"abc\0def"` stays `"abc\0def"`.
///    A NUL byte is never a reason to treat well-formed UTF-8 as UTF-16LE (T-603).
/// 2. Otherwise (NOT valid UTF-8, e.g. a Russian UTF-8 header followed by a UTF-16LE WSL error tail):
///    try a hybrid split at a byte offset `start`. The prefix bytes[..start] must be valid UTF-8
///    and contain no C0 control bytes (a trailing newline/tab is allowed), so the kept prefix is
///    clean text. The tail must be an even-length UTF-16LE sequence that decodes strictly (no
///    unpaired surrogates) with at least two UTF-16LE line breaks and >=8 NUL high bytes. Among
///    clean candidates the LONGEST prefix wins (latest start; ties keep the earliest), so the
///    complete readable header stays and the UTF-16LE tail starts where the readable run begins.
///    The boundary is heuristic: the first bytes of the tail may come from the corrupt interchange
///    (">оступ?е.") and are decoded as-is (no guessing, no invented text).
/// 3. Sanitisation of the decoded tail: CRLF/CR become LF, LF stays LF, TAB stays TAB; every other
///    C0 control is dropped; the two byte-mix artefacts U+0A0D and U+0D00 are dropped. Everything
///    else is kept verbatim — no U+FFFD is inserted for the tail. The prefix is the strict UTF-8
///    bytes before the split, right-trimmed; it is never reinterpreted or rewritten.
/// 4. If no hybrid split exists, the raw bytes are interpreted as CP866 (Windows OEM Russian), the
///    T-549 rule: strict UTF-8 was already rejected in step 1, so these are OEM bytes.
pub fn decode_output_bytes(bytes: &[u8]) -> String {
    // T-603: a NUL alone is never a reason to switch to UTF-16LE. A hybrid split is considered only when
    // the stream is NOT valid UTF-8, or when it is valid UTF-8 yet carries the characteristic NUL-dense
    // pattern of a mixed UTF-8+UTF-16LE capture (>= 8 NUL bytes: every ASCII UTF-16LE unit has a high NUL).
    let utf8_ok = std::str::from_utf8(bytes).is_ok();
    let nuls = bytes.iter().filter(|&&b| b == 0).count();
    if utf8_ok && nuls < 8 {
        // fast path: valid UTF-8 ("abc\0def" included) stays verbatim, never CP866 or UTF-16LE
        return std::str::from_utf8(bytes).unwrap().to_string();
    }
    // T-552 hybrid: invalid UTF-8 stream that still contains a clean UTF-16LE tail with line breaks.
    // Candidate split points: tail is even-length, decodes strictly as UTF-16LE from its start, and
    // carries at least one UTF-16LE line break (0D 00 / 0A 00) and a real tail shape (NUL high bytes).
    // Among candidates the LONGEST strict-UTF-8 prefix wins (tail start latest); the boundary is
    // heuristic, so the first bytes of the UTF-16LE tail may come from an interleaved ASCII fragment
    // and are decoded as-is. Nothing is invented; no U+FFFD is inserted for the tail.
    let mut best: Option<usize> = None;
    if bytes.len() >= 8 {
        for start in 4..=(bytes.len() - 4) {
            let tail = &bytes[start..];
            if tail.len() % 2 != 0 {
                continue;
            }
            let prefix = match std::str::from_utf8(&bytes[..start]) {
                Ok(p) => p,
                Err(_) => continue,
            };
            // T-603: the prefix is kept verbatim, so a real split point must be TEXT: no C0 controls
            // other than a trailing line break / tab (the corrupt byte-mix between the UTF-8 header and
            // the UTF-16LE tail has NUL/control bytes and must stay on the tail side of the split).
            if prefix.chars().any(|c| (c as u32) < 0x20 && c != '\n' && c != '\r' && c != '\t') {
                continue;
            }
            let raw_units: Vec<u16> = tail.chunks_exact(2).map(|c| u16::from_le_bytes([c[0], c[1]])).collect();
            let eol_pairs = raw_units.iter().filter(|u| **u == 0x000D || **u == 0x000A).count();
            let nul_high = tail.chunks_exact(2).filter(|c| c[1] == 0).count();
            if eol_pairs < 2 || nul_high < 8 {
                continue;
            }
            if String::from_utf16(&raw_units).is_err() {
                continue;
            }
            // among clean-prefix candidates prefer the LONGEST prefix (latest start); ties keep the earliest
            if best.map(|b| start > b).unwrap_or(true) {
                best = Some(start);
            }
        }
    }
    if best.is_none() && utf8_ok {
        // valid UTF-8 with plenty of NULs but no real UTF-16LE tail: keep verbatim
        return std::str::from_utf8(bytes).unwrap().to_string();
    }
    if let Some(start) = best {
        let units: Vec<u16> = bytes[start..].chunks_exact(2).map(|c| u16::from_le_bytes([c[0], c[1]])).collect();
        let tail_s = String::from_utf16_lossy(&units);
        let prefix = std::str::from_utf8(&bytes[..start]).unwrap_or("");
        let mut out = String::with_capacity(prefix.trim_end().len() + tail_s.len());
        out.push_str(prefix.trim_end());
        let mut prev_cr = false;
        for c in tail_s.chars() {
            match c {
                '\r' => {
                    if !prev_cr {
                        out.push('\n');
                    }
                    prev_cr = true;
                }
                '\n' => {
                    if !prev_cr {
                        out.push('\n');
                    }
                    prev_cr = false;
                }
                '\t' => {
                    out.push('\t');
                    prev_cr = false;
                }
                // T-552 byte-mix artefacts: an U+0A0D (a CR swallowed into a wide char) and U+0D00.
                '\u{0A0D}' | '\u{0D00}' => {
                    prev_cr = false;
                }
                c if (c as u32) < 0x20 => {
                    // other C0 controls: drop
                    prev_cr = false;
                }
                c => {
                    out.push(c);
                    prev_cr = false;
                }
            }
        }
        return out;
    }
    // IBM CP866 high half (0x80..0xFF): A-Z 0x80..0x9F, a-z 0xA0..0xAF, box drawing etc 0xB0..0xDF, more 0xE0..0xEF, ё/Ё.
    fn cp866_hi(b: u8) -> char {
        match b {
            0x80..=0x9F => char::from_u32(0x0410 + (b as u32 - 0x80)).unwrap(), // А..Я (32 letters)
            0xA0..=0xAF => char::from_u32(0x0430 + (b as u32 - 0xA0)).unwrap(), // а..п (16)
            0xE0..=0xEF => char::from_u32(0x0440 + (b as u32 - 0xE0)).unwrap(), // р..я (16)
            0xF0 => 'Ё', 0xF1 => 'ё',
            0xB0 => '░', 0xB1 => '▒', 0xB2 => '▓', 0xB3 => '│', 0xB4 => '┤', 0xB5 => '╡', 0xB6 => '╢', 0xB7 => '╖',
            0xB8 => '╕', 0xB9 => '╣', 0xBA => '║', 0xBB => '╗', 0xBC => '╝', 0xBD => '╜', 0xBE => '╛', 0xBF => '┐',
            0xC0 => '└', 0xC1 => '┴', 0xC2 => '┬', 0xC3 => '├', 0xC4 => '─', 0xC5 => '┼', 0xC6 => '╞', 0xC7 => '╟',
            0xC8 => '╚', 0xC9 => '╔', 0xCA => '╩', 0xCB => '╦', 0xCC => '╠', 0xCD => '═', 0xCE => '╬', 0xCF => '╧',
            0xD0 => '╨', 0xD1 => '╤', 0xD2 => '╥', 0xD3 => '╙', 0xD4 => '╘', 0xD5 => '╒', 0xD6 => '╓', 0xD7 => '╫',
            0xD8 => '╪', 0xD9 => '┘', 0xDA => '┌', 0xDB => '█', 0xDC => '▄', 0xDD => '▌', 0xDE => '▐', 0xDF => '▀',
            0xF2 => 'Є', 0xF3 => 'є', 0xF4 => 'Ї', 0xF5 => 'ї', 0xF6 => 'Ў', 0xF7 => 'ў', 0xF8 => '°', 0xF9 => '∙', 0xFA => '·', 0xFB => '√', 0xFC => '№', 0xFD => '¤', 0xFE => '■',
            _ => char::from_u32(b as u32).unwrap_or('?'),
        }
    }
    bytes.iter().map(|&b| if b < 0x80 { b as char } else { cp866_hi(b) }).collect()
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
    // T-549: WSL/PowerShell may emit stderr in OEM cp866; ask Python to write UTF-8 and use decoding fallback.
    cmd.env("PYTHONIOENCODING", "utf-8").env("PYTHONUTF8", "1");
    let output = cmd
        .output()
        .map_err(|e| format!("не удалось запустить python: {e}"))?;
    // T-552 dev-only diagnostics: dump raw child bytes to files when env is set (temp-home only).
    if let Ok(dbg) = std::env::var("HERNESS_UI_DEBUG_STDERR") {
        if !dbg.trim().is_empty() {
            let _ = std::fs::write(format!("{}.stdout.bin", dbg.trim()), &output.stdout);
            let _ = std::fs::write(format!("{}.stderr.bin", dbg.trim()), &output.stderr);
            let _ = std::fs::write(format!("{}.meta.txt", dbg.trim()), format!("status={:?}\nuse_cmd={}\nstdout_len={}\nstderr_len={}\n", output.status, use_cmd, output.stdout.len(), output.stderr.len()));
        }
    }
    let stdout = decode_output_bytes(&output.stdout);
    let stderr = decode_output_bytes(&output.stderr);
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
    run_task_ex_with_capture(root, task, display, files, chat_path, runtime, effort, None, None)
}

/// T-363: same room run, carrying the durable raw-capture identity into the
/// outcome row and done JSON. No LLM/provider/tool changes.
pub fn capture_extra_fields(
    source_message_id: Option<&str>,
    raw_id: Option<&str>,
) -> std::collections::HashMap<String, serde_json::Value> {
    let mut extra = std::collections::HashMap::new();
    if let Some(value) = source_message_id.filter(|v| !v.trim().is_empty()) {
        extra.insert("source_message_id".to_string(), json!(value));
    }
    if let Some(value) = raw_id.filter(|v| !v.trim().is_empty()) {
        extra.insert("raw_id".to_string(), json!(value));
    }
    extra
}

pub fn run_task_ex_with_capture(
    root: &Path,
    task: &str,
    display: Option<String>,
    files: Vec<String>,
    chat_path: &Path,
    runtime: &Path,
    effort: &str,
    source_message_id: Option<&str>,
    raw_id: Option<&str>,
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
    if let Some(value) = source_message_id.filter(|v| !v.trim().is_empty()) {
        cmd.env("HS_SOURCE_MESSAGE_ID", value);
    }
    if let Some(value) = raw_id.filter(|v| !v.trim().is_empty()) {
        cmd.env("HS_RAW_MESSAGE_ID", value);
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
    let stdout = decode_output_bytes(&output.stdout);
    let stderr = decode_output_bytes(&output.stderr);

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
    let user_message = read_user_message(root, run_started_sys);
    if answer.is_empty() && verdict == "PASS" {
        diagnostic = Some(
            "вердикт PASS, но в runs/accept/journal.bin нет события run/end — ответ пуст"
                .to_string(),
        );
    }
    let capture_extra = capture_extra_fields(source_message_id, raw_id);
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
        extra: capture_extra,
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
    if let Some(value) = source_message_id.filter(|v| !v.trim().is_empty()) {
        done["source_message_id"] = json!(value);
    }
    if let Some(value) = raw_id.filter(|v| !v.trim().is_empty()) {
        done["raw_id"] = json!(value);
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

#[cfg(test)]
mod t549_decode_output_bytes_tests {
    use super::*;
    #[test]
    fn t549_cp866_russian_error_decodes_readable_without_fffd() {
        let text = "Ошибка: комната не готова";
        let mut cp866 = Vec::new();
        for c in text.chars() {
            let code = c as u32;
            if (0x410..=0x42F).contains(&code) { cp866.push((0x80 + (code - 0x410)) as u8); }
            else if (0x430..=0x43F).contains(&code) { cp866.push((0xA0 + (code - 0x430)) as u8); }
            else if (0x440..=0x44F).contains(&code) { cp866.push((0xE0 + (code - 0x440)) as u8); }
            else if code == 0x401 { cp866.push(0xF0); } else if code == 0x451 { cp866.push(0xF1); }
            else { cp866.push(c as u8); }
        }
        let decoded = decode_output_bytes(&cp866);
        assert_eq!(decoded, text);
        assert!(!decoded.contains('\u{FFFD}'));
        assert!(decoded.contains("Ошибка"));
        assert!(decoded.contains("комната не готова"));
    }
    #[test]
    fn t552_real_fixture_bytes_decode_best_effort() {
        // T-603: THE REAL 488-byte captured stream (UTF-8 header + UTF-16LE WSL error tail, with the
        // corrupt interleaved bytes at the boundary). The artifact is pinned by its FNV-1a-64
        // (out-of-band sha256 fd3e18f851adcc4cd857e8d1da81003e39109a1e7474d66515d0dfa137b55a66).
        let bytes: &[u8] = include_bytes!("../tests/room-t552-child.stdout.bin");
        assert_eq!(bytes.len(), 488);
        assert_eq!(t552_fixture_fnv1a64(), "b962c4b151e04b3c", "fixture bytes changed (sha fd3e18f8… expected)");
        // The fixture is (surprisingly) valid UTF-8 — NUL and C0 bytes are legal UTF-8 — but it is a
        // corrupt hybrid: 86 NUL bytes and UTF-16LE line-break pairs; valid-UTF-8-with-NUL alone ("abc\0def")
        // does not enter the hybrid path (see t603_valid_utf8_with_nul_is_not_utf16).
        assert!(bytes.iter().filter(|&&b| b == 0).count() >= 8);
        eprintln!("DBG utf8_ok={} nuls={}", std::str::from_utf8(bytes).is_ok(), bytes.iter().filter(|&&b| b == 0).count());
        let d = decode_output_bytes(bytes);
        eprintln!("DBG decoded starts: {:?}", &d.chars().take(60).collect::<String>());
        // Best-effort policy for this fixture (longest strict-UTF-8 prefix whose UTF-16LE tail is strict):
        // prefix is the whole readable UTF-8 header; tail starts where a clean UTF-16LE run begins
        // (the interleaved fragment ">оступ?е." is decoded as-is), CRLF normalised, U+0A0D/U+0D00 dropped.
        assert!(d.starts_with("образ не смонтировался или хеши не снялись:"), "{d}");
        assert!(d.contains("оступе."), "{d}");
        assert!(!d.contains('\u{0A0D}') && !d.contains('\u{0D00}') && !d.contains('\u{FFFD}'), "{d}");
        // readable tail lines with real newlines
        assert!(d.contains("\nКод ошибки: Wsl/E_ACCESSDENIED\n"), "{d}");
        assert!(d.contains("Если эта ошибка была непредвиденной, попробуйте найти существующие проблемы или сообщить о новой проблеме по адресу https://github.com/microsoft/WSL/issues."), "{d}");
        // no C0 controls left except the real line breaks
        assert_eq!(d.chars().filter(|c| c.is_control() && *c != '\n' && *c != '\t').count(), 0, "{d}");
        // exact deterministic best-effort output for this fixture (boundary bytes kept as decoded)
        let expected = "образ не смонтировался или хеши не снялись:оступе. \nКод ошибки: Wsl/E_ACCESSDENIED\nЕсли эта ошибка была непредвиденной, попробуйте найти существующие проблемы или сообщить о новой проблеме по адресу https://github.com/microsoft/WSL/issues.\n";
        assert_eq!(d, expected);
        assert_eq!(decode_output_bytes(bytes), d);
    }

    #[test]
    fn t603_valid_utf8_with_nul_is_not_utf16() {
        // valid UTF-8 containing NUL must stay verbatim (regression: NUL-triggered hybrid branch)
        assert_eq!(decode_output_bytes(b"abc\0def"), "abc\u{0}def");
        let s = "Проверка комнаты: abc\0def";
        assert_eq!(decode_output_bytes(s.as_bytes()), s);
        // NUL + Cyrillic UTF-8 with many NUL bytes still stays UTF-8, not mojibake
        let mut v = Vec::new();
        for _ in 0..30 { v.extend_from_slice("Ошибка: комната не готова\0".as_bytes()); }
        let expect = String::from_utf8(v.clone()).unwrap();
        assert_eq!(decode_output_bytes(&v), expect);
        // invalid UTF-8 (OEM CP866 for "Ошибка") without a UTF-16LE tail -> CP866 fallback, readable, no U+FFFD
        let cp866 = b"\x8e\xe8\xe1\xea\xe0: \xaa\xae\xac\xad\xa0\xe2\xa0 \xad\xa5 \xa3\xae\xe2\xae\xa2\xa0";
        let cp = decode_output_bytes(cp866);
        assert!(cp.contains("комната не готова"), "{cp}");
        assert!(!cp.contains('\u{FFFD}'));
    }

    /// FNV-1a 64 of the pinned fixture (SHA-256 is checked out-of-band; see the T-603 evidence log for fd3e18f8…).
    fn t552_fixture_fnv1a64() -> String {
        let bytes: &[u8] = include_bytes!("../tests/room-t552-child.stdout.bin");
        let mut h: u64 = 0xcbf29ce484222325;
        for b in bytes { h ^= *b as u64; h = h.wrapping_mul(0x100000001b3); }
        format!("{:016x}", h)
    }

    #[test]
    fn t549_valid_utf8_remains_utf8() {
        let text = "Проверка комнаты: образ не совпадает с манифестом";
        assert_eq!(decode_output_bytes(text.as_bytes()), text);
    }
    #[test]
    fn t549_python_children_and_stderr_use_utf8_env_and_decoder() {
        let src = include_str!("room.rs");
        assert!(src.contains(".env(\"PYTHONIOENCODING\", \"utf-8\")"));
        assert!(src.contains(".env(\"PYTHONUTF8\", \"1\")"));
        assert!(src.matches("decode_output_bytes(&output.stderr)").count() >= 2);
    }
}
