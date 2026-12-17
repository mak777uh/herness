//! T-134: read-only чтение очереди self-spawn (T-130).
//!
//! UI только показывает заявки и по явному/автоматическому reload читает state;
//! approve/deny — только owner через CLI (`bin/self_spawn.py approve|deny`).

use serde::Serialize;
use std::fs;
use std::path::{Path, PathBuf};

/// Сколько последних заявок показывать в панели.
pub const REQUESTS_LIMIT: usize = 20;
/// Допустимые статусы заявок (остальные файлы считаются невалидными и пропускаются).
pub const REQUEST_STATUSES: &[&str] = &["pending", "approved", "denied"];

/// Allowlist-представление заявки: id/parent/name/status/created.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct SpawnRequest {
    pub id: String,
    pub parent: String,
    pub name: String,
    pub status: String,
    pub created: String,
}

fn clean(text: &str, max_chars: usize) -> String {
    let mut out = String::new();
    let mut last_space = false;
    for ch in text.chars() {
        if ch.is_control() || ch.is_whitespace() {
            if !last_space && !out.is_empty() {
                out.push(' ');
                last_space = true;
            }
        } else if out.chars().count() < max_chars {
            out.push(ch);
            last_space = false;
        }
        if out.chars().count() >= max_chars {
            break;
        }
    }
    out.trim().to_string()
}

fn value_str<'a>(value: &'a serde_json::Value, key: &str) -> Option<&'a str> {
    value.get(key).and_then(|v| v.as_str())
}

fn parse_request(path: &Path, text: &str) -> Option<SpawnRequest> {
    let value: serde_json::Value = serde_json::from_str(text).ok()?;
    if !value.is_object() {
        return None;
    }
    let status_raw = value_str(&value, "status")?.trim();
    if !REQUEST_STATUSES.contains(&status_raw) {
        return None;
    }
    let name = clean(value_str(&value, "name")?, 80);
    if name.is_empty() {
        return None;
    }
    let stem = path
        .file_stem()
        .and_then(|s| s.to_str())
        .unwrap_or("");
    let id_raw = value_str(&value, "id").filter(|s| !s.trim().is_empty()).unwrap_or(stem);
    let id = clean(id_raw, 96);
    if id.is_empty() {
        return None;
    }
    let parent = clean(value_str(&value, "parent_id").unwrap_or(""), 64);
    let created = clean(
        value_str(&value, "at")
            .or_else(|| value_str(&value, "created_at"))
            .unwrap_or(""),
        48,
    );
    Some(SpawnRequest {
        id,
        parent: if parent.is_empty() { "—".to_string() } else { parent },
        name,
        status: status_raw.to_string(),
        created: if created.is_empty() { "—".to_string() } else { created },
    })
}

/// T-134: заявки из `<data>/self-spawn/requests/*.json`, новые первыми.
/// Отсутствующая папка/битые/нечитаемые/неполные файлы — пропускаются, без паники.
/// Читаются только allowlist-поля; requested_by/trace_id/prompt/секреты не возвращаются.
pub fn read_requests(data_dir: &Path, limit: usize) -> Vec<SpawnRequest> {
    if limit == 0 {
        return Vec::new();
    }
    let dir: PathBuf = data_dir.join("self-spawn").join("requests");
    let entries = match fs::read_dir(&dir) {
        Ok(entries) => entries,
        Err(_) => return Vec::new(),
    };
    let mut items = Vec::new();
    for entry in entries.flatten() {
        let path = entry.path();
        if path.extension().and_then(|e| e.to_str()) != Some("json") {
            continue;
        }
        let text = match fs::read_to_string(&path) {
            Ok(text) => text,
            Err(_) => continue,
        };
        if let Some(request) = parse_request(&path, &text) {
            items.push(request);
        }
    }
    items.sort_by(|a, b| {
        b.created
            .cmp(&a.created)
            .then_with(|| a.id.cmp(&b.id))
    });
    items.truncate(limit);
    items
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp_data(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "herness-ui-self-spawn-{tag}-{}",
            crate::room::rand_hex(6)
        ));
        let _ = fs::create_dir_all(dir.join("self-spawn").join("requests"));
        dir
    }

    #[test]
    fn requests_read_all_statuses_tolerates_broken_and_hides_extras() {
        let data = temp_data("statuses");
        let dir = data.join("self-spawn").join("requests");
        fs::write(
            dir.join("SP-1.json"),
            r#"{"id":"SP-1","parent_id":"main","name":"Первый","status":"pending","at":"2026-12-16T17:00:00Z","requested_by":"agent","trace_id":"sec","prompt":"SECRET_PROMPT","secret":"sk-SECRET"}"#,
        )
        .unwrap();
        fs::write(
            dir.join("SP-2.json"),
            r#"{"id":"SP-2","parent_id":"project-2","name":"Второй","status":"approved","at":"2026-12-16T17:02:00Z","created_id":"sub-1"}"#,
        )
        .unwrap();
        fs::write(
            dir.join("SP-3.json"),
            r#"{"id":"SP-3","parent_id":"main","name":"Третий","status":"denied","at":"2026-12-16T17:01:00Z","reason":"owner_denied"}"#,
        )
        .unwrap();
        fs::write(dir.join("broken.json"), "{ не json").unwrap();
        fs::write(
            dir.join("unknown-status.json"),
            r#"{"id":"SP-X","parent_id":"main","name":"X","status":"weird","at":"2026-12-16T17:09:00Z"}"#,
        )
        .unwrap();
        fs::write(
            dir.join("no-name.json"),
            r#"{"id":"SP-Y","parent_id":"main","status":"pending"}"#,
        )
        .unwrap();
        fs::write(dir.join("ignored.json.tmp"), "{ }").unwrap();
        let all = read_requests(&data, 20);
        assert_eq!(all.len(), 3, "валидные pending/approved/denied; битые пропущены");
        assert_eq!(all[0].id, "SP-2", "новые первыми");
        assert_eq!(all[0].status, "approved");
        assert_eq!(all[0].name, "Второй");
        assert_eq!(all[0].parent, "project-2");
        assert_eq!(all[1].status, "denied");
        assert_eq!(all[2].status, "pending");
        let two = read_requests(&data, 2);
        assert_eq!(two.len(), 2);
        assert_eq!(two[0].id, "SP-2");
        assert_eq!(two[1].id, "SP-3");
        let serialized = serde_json::to_string(&all).unwrap();
        assert!(!serialized.contains("SECRET"), "секреты/prompt не читаются");
        assert!(!serialized.contains("requested_by"));
        assert!(!serialized.contains("created_id"));
        let _ = fs::remove_dir_all(&data);
    }

    #[test]
    fn missing_or_invalid_request_dir_does_not_break() {
        let missing = std::env::temp_dir().join(format!(
            "herness-ui-self-spawn-missing-{}",
            crate::room::rand_hex(6)
        ));
        assert!(read_requests(&missing, 20).is_empty());
        let data = temp_data("invalid");
        let dir = data.join("self-spawn").join("requests");
        fs::write(dir.join("bad1.json"), [0xff, 0xfe, 0x00]).unwrap();
        fs::write(dir.join("bad2.json"), "null").unwrap();
        assert!(read_requests(&data, 20).is_empty());
        assert!(read_requests(&data, 0).is_empty());
        let _ = fs::remove_dir_all(&data);
    }
}
