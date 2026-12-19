//! Мост herness на 127.0.0.1:8790: проверка, ключ Alibaba, автоподъём `bin/bridge.py`.

use std::fs;
use std::io::{Read, Write};
use std::net::TcpStream;
use std::os::windows::process::CommandExt;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::Mutex;
use std::thread;
use std::time::{Duration, Instant};

use crate::room::{find_python, CREATE_NO_WINDOW};

pub const BRIDGE_ADDR: &str = "127.0.0.1:8790";
pub const BRIDGE_PORT: u16 = 8790;
pub const UPSTREAM: &str =
    "https://ap-southeast-1.maas.qwencloudapi.com/compatible-mode/v1/chat/completions";
pub const MODEL: &str = "deepseek-v4.1-flash";
pub const BRIDGE_MODEL_LINE: &str = "deepseek-v4.1-flash · Alibaba";
/// Модель для vision-фоллбэка (прямая проба Alibaba; список vision-моделей — 1214/1017/4.1-flash/qwen…).
pub const VISION_MODEL: &str = "deepseek-v4.1-flash-1214";
/// Простой провайдер-конфиг (D-39/task-15): data/providers.json, без секретов (только ссылка на файл ключа).
pub fn ensure_providers_file(data_dir: &std::path::Path) -> Result<(), String> {
    let path = data_dir.join("providers.json");
    if path.exists() {
        return Ok(());
    }
    let _ = std::fs::create_dir_all(data_dir);
    let env = env_dir();
    let doc = serde_json::json!({
        "version": 1,
        "env_dir": env.to_string_lossy(),
        "providers": [{
            "id": "alibaba-token-plan",
            "title": "Alibaba token-plan (DeepSeek/Qwen)",
            "base_url": UPSTREAM,
            "api_key_ref": "secrets/bailian_key.txt",
            "token_ref": "bridge-token.txt",
            "models": VISION_MODELS,
            "efforts": ["low", "high", "max"],
            "default_model": VISION_MODEL,
            "note": "пути ключа/токена — относительно env_dir (HERNESS_ENV_DIR → env_dir из providers.json → C:\\111\\env по умолчанию); ключ не показывается в UI/логах; модель комнаты пока из accept-run.ps1 (E-010/task-7)"
        }]
    });
    let text = serde_json::to_string_pretty(&doc).map_err(|e| e.to_string())?;
    std::fs::write(&path, text + "\n").map_err(|e| format!("не записать {}: {e}", path.display()))
}

pub const VISION_MODELS: &[&str] = &[
    "deepseek-v4.1-flash-1214",
    "deepseek-v4.1-flash-1017",
    "deepseek-v4.1-flash",
    "qwen3.8-max",
    "qwen3.8-flash",
    "qwen3.7-plus",
    "qwen3.6-flash",
    "qwen4-max",
];

static BRIDGE_LOCK: Mutex<()> = Mutex::new(());

/// Каталог env/секретов: `HERNESS_ENV_DIR` → поле `env_dir` в `data/providers.json` →
/// локальное наследие `C:\111\env`. Ключи не печатаются; архивы релиза их не содержат.
pub fn env_dir() -> PathBuf {
    if let Some(value) = std::env::var_os("HERNESS_ENV_DIR") {
        if !value.is_empty() {
            return PathBuf::from(value);
        }
    }
    if let Ok(text) = fs::read_to_string(crate::data_dir().join("providers.json")) {
        if let Ok(value) = serde_json::from_str::<serde_json::Value>(&text) {
            if let Some(dir) = value.get("env_dir").and_then(|v| v.as_str()) {
                if !dir.trim().is_empty() {
                    return PathBuf::from(dir.trim());
                }
            }
        }
    }
    PathBuf::from(r"C:\111\env")
}

pub fn key_file() -> PathBuf {
    let qwen = env_dir().join("secrets").join("qwen_cloud_key.txt");
    if qwen.is_file() { qwen } else { env_dir().join("secrets").join("bailian_key.txt") }
}

pub fn token_file() -> PathBuf {
    env_dir().join("bridge-token.txt")
}

pub fn credentials_file() -> PathBuf {
    let home = std::env::var_os("USERPROFILE")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from(r"C:\Users\Admin"));
    home.join(r".dsh").join(".credentials.yaml")
}

/// GET /health на мосту (быстро, 300 мс).
pub fn bridge_health() -> bool {
    let Ok(addr) = BRIDGE_ADDR.parse() else {
        return false;
    };
    let Ok(mut stream) = TcpStream::connect_timeout(&addr, Duration::from_millis(300)) else {
        return false;
    };
    let _ = stream.set_read_timeout(Some(Duration::from_millis(500)));
    let _ = stream.set_write_timeout(Some(Duration::from_millis(500)));
    let request = "GET /health HTTP/1.1\r\nHost: 127.0.0.1:8790\r\nConnection: close\r\n\r\n";
    if stream.write_all(request.as_bytes()).is_err() {
        return false;
    }
    // Новый мост активного репо (15.12) требует half-close запроса (иначе 408
    // BRIDGE_HTTP_TIMEOUT "client did not half-close request"); старый мост это тоже принимает.
    let _ = stream.shutdown(std::net::Shutdown::Write);
    let mut response = Vec::new();
    let mut buf = [0u8; 256];
    loop {
        match stream.read(&mut buf) {
            Ok(0) => break,
            Ok(n) => {
                response.extend_from_slice(&buf[..n]);
                if response.len() >= 1024 {
                    break;
                }
            }
            Err(_) => break,
        }
    }
    let text = String::from_utf8_lossy(&response);
    text.starts_with("HTTP/1.1 200") || text.starts_with("HTTP/1.0 200")
}

pub fn parse_credential(text: &str, name: &str) -> Option<String> {
    for line in text.lines() {
        let trimmed = line.trim_start();
        let Some(rest) = trimmed.strip_prefix(name) else {
            continue;
        };
        let rest = rest.trim_start();
        let Some(mut value) = rest.strip_prefix(':') else {
            continue;
        };
        value = value.trim();
        if value.len() >= 2
            && ((value.starts_with('"') && value.ends_with('"'))
                || (value.starts_with('\'') && value.ends_with('\'')))
        {
            value = &value[1..value.len() - 1];
        }
        if !value.is_empty() {
            return Some(value.to_string());
        }
    }
    None
}

/// Ключ Alibaba для herness: `<env_dir>\secrets\bailian_key.txt` (создать из DSH credentials, если нет).
/// Значение ключа нигде не печатается и не логируется.
pub fn ensure_key_file() -> Result<PathBuf, String> {
    let path = key_file();
    if let Ok(text) = fs::read_to_string(&path) {
        if !text.trim().is_empty() {
            return Ok(path);
        }
    }
    let cred = credentials_file();
    let text = fs::read_to_string(&cred).map_err(|e| {
        format!(
            "нет ключа {} и не прочитать {}: {e}. Положите BAILIAN_API_KEY в {}",
            path.display(),
            cred.display(),
            path.display()
        )
    })?;
    let key = parse_credential(&text, "QWEN_TOKEN_PLAN_API_KEY").or_else(|| parse_credential(&text, "BAILIAN_API_KEY")).ok_or_else(|| {
        format!(
            "QWEN_TOKEN_PLAN_API_KEY/BAILIAN_API_KEY не найден в {}; положите ключ в {}",
            cred.display(),
            path.display()
        )
    })?;
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("не создать {}: {e}", parent.display()))?;
    }
    fs::write(&path, key).map_err(|e| format!("не записать {}: {e}", path.display()))?;
    crate::log_line(&format!("bridge: ключ Alibaba сохранён в {}", path.display()));
    Ok(path)
}

/// Поднять мост, если 8790 не отвечает. Возвращает Ok(started_now).
pub fn ensure_bridge(root: &Path, _runtime: &Path) -> Result<bool, String> {
    let _guard = BRIDGE_LOCK.lock().unwrap_or_else(|e| e.into_inner());
    if bridge_health() {
        return Ok(false);
    }
    let key_path = ensure_key_file()?;
    let key = fs::read_to_string(&key_path)
        .map_err(|e| format!("не прочитать ключ {}: {e}", key_path.display()))?
        .trim()
        .to_string();
    if key.is_empty() {
        return Err(format!("пустой файл ключа {}", key_path.display()));
    }
    let python = find_python()
        .ok_or_else(|| "python.exe не найден (нужен Python 3.13 для bin/bridge.py)".to_string())?;
    let bridge_py = root.join("bin").join("bridge.py");
    if !bridge_py.is_file() {
        return Err(format!(
            "не найден {} — проверьте --root / HERNESS_ROOT",
            bridge_py.display()
        ));
    }
    let token = token_file();
    if !token.is_file() {
        return Err(format!(
            "не найден файл локального токена моста {} (его кладёт herness)",
            token.display()
        ));
    }
    let logs = crate::logs_dir();
    fs::create_dir_all(&logs).map_err(|e| format!("не создать {}: {e}", logs.display()))?;
    let log_jsonl = logs.join("bridge.jsonl");
    let log_err = logs.join("bridge.err");
    let log_out = logs.join("bridge.out");
    let err_file = fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(&log_err)
        .map_err(|e| format!("не открыть {}: {e}", log_err.display()))?;
    let out_file = fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(&log_out)
        .map_err(|e| format!("не открыть {}: {e}", log_out.display()))?;
    let mut cmd = Command::new(&python);
    cmd.arg(&bridge_py)
        .args([
            "--port",
            "8790",
            "--upstream",
            UPSTREAM,
            "--token-file",
            token.to_str().unwrap_or_default(),
            "--log",
            log_jsonl.to_str().unwrap_or_default(),
        ])
        .current_dir(root)
        .env("HS_BRIDGE_KEY", &key)
        .env("PATH", crate::room::child_path_env(_runtime))
        .stdin(Stdio::null())
        .stdout(Stdio::from(out_file))
        .stderr(Stdio::from(err_file))
        .creation_flags(CREATE_NO_WINDOW);
    let child = cmd
        .spawn()
        .map_err(|e| format!("не удалось запустить мост ({}): {e}", python.display()))?;
    crate::log_line(&format!(
        "bridge: запущен pid={} upstream={} log={}",
        child.id(),
        UPSTREAM,
        log_jsonl.display()
    ));
    let deadline = Instant::now() + Duration::from_secs(20);
    while Instant::now() < deadline {
        thread::sleep(Duration::from_millis(120));
        if bridge_health() {
            return Ok(true);
        }
    }
    let err_tail = fs::read_to_string(&log_err)
        .map(|t| crate::room::tail_text(&t, 500))
        .unwrap_or_default();
    Err(format!(
        "мост не ответил на 127.0.0.1:8790 за 20 с. Хвост {}: {}",
        log_err.display(),
        err_tail
    ))
}

#[cfg(test)]
mod tests {
    use super::parse_credential;

    #[test]
    fn parses_plain_and_quoted_credentials() {
        let text = "version: 1\nrefs:\n  BAILIAN_API_KEY: abcd1234\n  OTHER: x\nrecords:\n";
        assert_eq!(parse_credential(text, "BAILIAN_API_KEY").as_deref(), Some("abcd1234"));
        let quoted = "refs:\n  BAILIAN_API_KEY: \"q-123\"\n";
        assert_eq!(parse_credential(quoted, "BAILIAN_API_KEY").as_deref(), Some("q-123"));
        assert_eq!(parse_credential(quoted, "MISSING_KEY"), None);
        assert_eq!(parse_credential("  BAILIAN_API_KEY_2: z\n", "BAILIAN_API_KEY"), None);
    }
}
