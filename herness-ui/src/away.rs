//! «Пока вас не было»: read-only дайджест событий из существующих store'ов
//! (goalmap revisions, taskqueue, ask_user cards, autopool runs) с момента
//! последнего «прочитано». Никаких новых прав: только чтение JSON в data-dir
//! и одна маленькая метка away-seen.json, которую пишет сам UI по кнопке.

use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::fs;
use std::path::{Path, PathBuf};

const SEEN_FILE: &str = "away-seen.json";
const MAX_EVENTS: usize = 60;
/// Без метки «прочитано» показываем события за последние сутки — иначе первый
/// запуск вывалил бы всю историю goalmap.
const DEFAULT_WINDOW_SECS: i64 = 24 * 3600;

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub struct AwayEvent {
    /// Нормализованный ключ сортировки/сравнения: первые 19 символов ISO-времени.
    pub at: String,
    pub kind: String,
    pub text: String,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct AwaySeen {
    pub last_seen_at: String,
}

fn read_json(path: &Path) -> Option<Value> {
    let text = fs::read_to_string(path).ok()?;
    serde_json::from_str(&text).ok()
}

/// Сравнимый префикс времени: "YYYY-MM-DDTHH:MM:SS" — общий для Z и +00:00.
fn time_key(raw: &str) -> String {
    raw.trim().chars().take(19).collect()
}

fn seen_path(data_dir: &Path) -> PathBuf {
    data_dir.join(SEEN_FILE)
}

pub fn load_seen(data_dir: &Path) -> AwaySeen {
    read_json(&seen_path(data_dir))
        .and_then(|v| serde_json::from_value::<AwaySeen>(v).ok())
        .unwrap_or_default()
}

pub fn save_seen(data_dir: &Path, seen: &AwaySeen) -> Result<(), String> {
    let path = seen_path(data_dir);
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|e| e.to_string())?;
    }
    let tmp = path.with_extension("json.tmp");
    let body = serde_json::to_string_pretty(seen).map_err(|e| e.to_string())?;
    fs::write(&tmp, body).map_err(|e| e.to_string())?;
    fs::rename(&tmp, &path).map_err(|e| e.to_string())?;
    Ok(())
}

/// «Сейчас» в том же ISO-формате, что и источники (UTC, секунды, Z).
pub fn now_iso() -> String {
    // Без chrono-зависимости: SystemTime →secs, формат вручную через civil-from-days.
    let secs = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_secs() as i64)
        .unwrap_or(0);
    iso_from_unix(secs)
}

fn iso_from_unix(secs: i64) -> String {
    // days→civil (Howard Hinnant algorithm)
    let z = secs.div_euclid(86400) + 719468;
    let era = z.div_euclid(146097);
    let doe = z.rem_euclid(146097);
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let y = yoe + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    let year = if m <= 2 { y + 1 } else { y };
    let sod = secs.rem_euclid(86400);
    format!(
        "{year:04}-{m:02}-{d:02}T{:02}:{:02}:{:02}Z",
        sod / 3600,
        (sod / 60) % 60,
        sod % 60
    )
}

fn push(events: &mut Vec<AwayEvent>, at_raw: &str, kind: &str, text: String, since_key: &str) {
    let key = time_key(at_raw);
    if key.is_empty() || key.as_str() < since_key {
        return;
    }
    events.push(AwayEvent { at: key, kind: kind.to_string(), text });
}

/// Собрать события с `since_key` (19-символьный ISO-ключ) по всем store'ам.
/// `data_dir` — каталог herness-ui data (goalmap/taskqueue/autopool/taskpassports).
/// `repo_root` — корень репозитория для lab/ask-user/cards.jsonl.
pub fn collect(data_dir: &Path, repo_root: &Path, since_key: &str) -> Vec<AwayEvent> {
    let mut events = Vec::new();

    // 1) goalmap: новые ревизии целей
    if let Some(gm) = read_json(&data_dir.join("goalmap.json")) {
        if let Some(projects) = gm.get("projects").and_then(|p| p.as_object()) {
            for (pname, proj) in projects {
                if let Some(revs) = proj.get("revisions").and_then(|r| r.as_array()) {
                    for rev in revs {
                        let at = rev.get("at").and_then(|v| v.as_str()).unwrap_or("");
                        let gid = rev.get("goal_id").and_then(|v| v.as_str()).unwrap_or("?");
                        let rno = rev.get("revision").and_then(|v| v.as_u64()).unwrap_or(0);
                        let author = rev.get("author").and_then(|v| v.as_str()).unwrap_or("?");
                        let why = rev.get("why").and_then(|v| v.as_str()).unwrap_or("");
                        let status = rev.get("status").and_then(|v| v.as_str()).unwrap_or("");
                        let mut text = format!("карта целей {pname}: {gid} → rev{rno} ({author})");
                        if !status.is_empty() { text.push_str(&format!(" · {status}")); }
                        if !why.is_empty() { text.push_str(&format!(" — {}", why.chars().take(90).collect::<String>())); }
                        push(&mut events, at, "goalmap", text, since_key);
                    }
                }
            }
        }
    }

    // 2) taskqueue: задачи, обновлённые после since
    if let Some(tq) = read_json(&data_dir.join("taskqueue.json")) {
        if let Some(tasks) = tq.get("tasks").and_then(|t| t.as_array()) {
            for t in tasks {
                let at = t.get("updated_at").and_then(|v| v.as_str()).unwrap_or("");
                let id = t.get("id").and_then(|v| v.as_str()).unwrap_or("?");
                let title = t.get("title").and_then(|v| v.as_str()).unwrap_or("");
                let state = t.get("state").and_then(|v| v.as_str()).unwrap_or("?");
                let short: String = title.chars().take(70).collect();
                push(&mut events, at, "queue",
                     format!("очередь: {id} → {state} — {short}"), since_key);
            }
        }
    }

    // 3) ask_user cards: созданные после since и ещё открытые
    let cards_path = repo_root.join("lab/ask-user/cards.jsonl");
    if let Ok(text) = fs::read_to_string(&cards_path) {
        // Сворачиваем как ask_user::store_cards, но нужен created_at — читаем сырые card-события.
        for line in text.lines() {
            let Ok(v) = serde_json::from_str::<Value>(line) else { continue };
            if v.get("type").and_then(|x| x.as_str()) != Some("card") { continue; }
            let card = v.get("card").cloned().unwrap_or(Value::Null);
            let at = card.get("created_at").and_then(|x| x.as_str()).unwrap_or("");
            let cid = card.get("card_id").and_then(|x| x.as_str()).unwrap_or("?");
            let questions: Vec<String> = card.get("questions").and_then(|q| q.as_array())
                .map(|qs| qs.iter()
                    .filter_map(|q| q.get("prompt").and_then(|p| p.as_str()))
                    .map(|p| p.chars().take(80).collect())
                    .collect())
                .unwrap_or_default();
            push(&mut events, at, "question",
                 format!("новый вопрос {cid}: {}", questions.join(" · ")), since_key);
        }
    }

    // 4) autopool runs: завершённые после since
    if let Some(runs) = read_json(&data_dir.join("autopool-run.json")) {
        if let Some(list) = runs.get("runs").and_then(|r| r.as_array()) {
            for r in list {
                let at = r.get("finished_at").and_then(|v| v.as_str())
                    .or_else(|| r.get("updated_at").and_then(|v| v.as_str()))
                    .unwrap_or("");
                if at.is_empty() { continue; }
                let tid = r.get("task_id").and_then(|v| v.as_str()).unwrap_or("?");
                let st = r.get("finished_state").and_then(|v| v.as_str()).unwrap_or("?");
                push(&mut events, at, "autopool",
                     format!("автопул: {tid} → {st}"), since_key);
            }
        }
    }

    events.sort_by(|a, b| b.at.cmp(&a.at));
    events.truncate(MAX_EVENTS);
    events
}

/// since_key для collect: из AwaySeen либо «сейчас − 24ч» при пустой метке.
pub fn effective_since(seen: &AwaySeen) -> String {
    let key = time_key(&seen.last_seen_at);
    if key.len() >= 19 {
        return key[..19].to_string();
    }
    // Без метки: окно в сутки назад. now_iso → unix обратно не нужен:
    // считаем через SystemTime напрямую.
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_secs() as i64)
        .unwrap_or(0);
    iso_from_unix(now - DEFAULT_WINDOW_SECS)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn time_key_normalizes_z_and_offset() {
        assert_eq!(time_key("2026-12-21T02:05:46+00:00"), "2026-12-21T02:05:46");
        assert_eq!(time_key("2026-12-21T02:05:46Z"), "2026-12-21T02:05:46");
        assert_eq!(time_key(" 2026-12-21T02:05:46.123Z "), "2026-12-21T02:05:46");
    }

    #[test]
    fn iso_from_unix_known_epoch() {
        assert_eq!(iso_from_unix(0), "1970-01-01T00:00:00Z");
        assert_eq!(iso_from_unix(1766361600), "2025-12-22T00:00:00Z");
    }

    #[test]
    fn collect_filters_by_since_and_sorts_desc() {
        let unique = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.as_nanos()).unwrap_or(0);
        let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("target")
            .join(format!("away-test-{}-{unique}", std::process::id()));
        let data = root.join("data");
        let repo = root.join("repo");
        fs::create_dir_all(&data).unwrap();
        fs::create_dir_all(repo.join("lab/ask-user")).unwrap();
        fs::write(data.join("goalmap.json"), serde_json::json!({
            "projects": {"main": {"revisions": [
                {"goal_id":"g1","revision":2,"author":"agent","at":"2026-12-21T10:00:00Z","why":"w2","status":"active"},
                {"goal_id":"g1","revision":1,"author":"owner","at":"2026-12-20T10:00:00Z","why":"w1","status":"active"}
            ]}}
        }).to_string()).unwrap();
        fs::write(data.join("taskqueue.json"), serde_json::json!({
            "tasks":[{"id":"tq-1","title":"done task","state":"done","updated_at":"2026-12-21T11:00:00Z"},
                     {"id":"tq-0","title":"old","state":"done","updated_at":"2026-12-19T11:00:00Z"}]
        }).to_string()).unwrap();
        fs::write(repo.join("lab/ask-user/cards.jsonl"),
            "{\"type\":\"card\",\"card\":{\"card_id\":\"q1\",\"created_at\":\"2026-12-21T12:00:00+00:00\",\"questions\":[{\"prompt\":\"Q?\"}]}}\n").unwrap();
        fs::write(data.join("autopool-run.json"), serde_json::json!({
            "runs":[{"task_id":"tq-9","finished_state":"done","finished_at":"2026-12-21T13:00:00Z"}]
        }).to_string()).unwrap();

        let events = collect(&data, &repo, "2026-12-21T00:00:00");
        assert_eq!(events.len(), 4, "events: {events:?}");
        assert_eq!(events[0].at, "2026-12-21T13:00:00", "sorted desc");
        assert!(events.iter().any(|e| e.kind == "question"));
        assert!(events.iter().all(|e| e.at.as_str() >= "2026-12-21T00:00:00"));

        // seen roundtrip
        let seen = AwaySeen { last_seen_at: "2026-12-21T12:30:00Z".into() };
        save_seen(&data, &seen).unwrap();
        assert_eq!(load_seen(&data).last_seen_at, "2026-12-21T12:30:00Z");
        let after = collect(&data, &repo, &effective_since(&load_seen(&data)));
        assert_eq!(after.len(), 1, "only autopool event after 12:30");
        let _ = fs::remove_dir_all(&root);
    }
}
