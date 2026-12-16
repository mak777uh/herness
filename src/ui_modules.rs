//! D-92/task-42 first safe slice: декларативные UI-модули.
//!
//! Модуль — только JSON-манифест, который добавляет кнопки-подсказки в панель
//! «Модули». Он не исполняет код, не пишет файлы, не ходит в сеть/процессы; кнопка
//! лишь вставляет prompt в поле ввода (отправляет его владелец). Никакого WASM/
//! горячего кода здесь пока нет — это минимальный безопасный слой для UI.

use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::collections::{BTreeMap, HashSet};
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};

pub const SCHEMA: &str = "herness.ui-module.v1";
pub const SLOTS: &[&str] = &["panel"];
pub const MAX_MANIFEST_BYTES: u64 = 64 * 1024;
pub const MAX_DESCRIPTION: usize = 160;
pub const MAX_TITLE: usize = 80;
pub const MAX_ACTIONS: usize = 12;
pub const MAX_ACTION_LABEL: usize = 40;
pub const MAX_ACTION_PROMPT: usize = 2000;

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct UiModuleAction {
    pub label: String,
    pub prompt: String,
    #[serde(default)]
    pub description: Option<String>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct UiModuleManifest {
    pub schema: String,
    pub id: String,
    pub version: String,
    pub slot: String,
    pub title: String,
    pub description: String,
    pub permissions: Vec<String>,
    pub actions: Vec<UiModuleAction>,
    /// sha256:<hex> канонического JSON манифеста без самого поля digest.
    pub digest: String,
}

#[derive(Clone, Debug, PartialEq)]
pub struct UiModule {
    pub path: PathBuf,
    pub manifest: UiModuleManifest,
}

fn slug_ok(id: &str) -> bool {
    !id.is_empty()
        && id.len() <= 64
        && id.chars().next().is_some_and(|c| c.is_ascii_alphanumeric())
        && id.chars().all(|c| c.is_ascii_alphanumeric() || matches!(c, '-' | '_' | '.'))
}

fn version_ok(version: &str) -> bool {
    let parts: Vec<&str> = version.split('.').collect();
    parts.len() == 3 && parts.iter().all(|p| !p.is_empty() && p.chars().all(|c| c.is_ascii_digit()))
}

fn canonicalize(value: &serde_json::Value) -> serde_json::Value {
    match value {
        serde_json::Value::Object(map) => {
            let mut sorted = BTreeMap::new();
            for (key, item) in map {
                sorted.insert(key.clone(), canonicalize(item));
            }
            let mut out = serde_json::Map::new();
            for (key, item) in sorted {
                out.insert(key, item);
            }
            serde_json::Value::Object(out)
        }
        serde_json::Value::Array(items) => {
            serde_json::Value::Array(items.iter().map(canonicalize).collect())
        }
        other => other.clone(),
    }
}

/// sha256 канонического JSON (ключи отсортированы, без пробелов) манифеста без digest.
pub fn compute_digest(manifest: &UiModuleManifest) -> String {
    let mut value = match serde_json::to_value(manifest) {
        Ok(value) => value,
        Err(_) => return String::new(),
    };
    if let Some(object) = value.as_object_mut() {
        object.remove("digest");
    }
    let text = serde_json::to_string(&canonicalize(&value)).unwrap_or_default();
    let mut hasher = Sha256::new();
    hasher.update(text.as_bytes());
    let bytes = hasher.finalize();
    let mut hex = String::with_capacity(64);
    for byte in bytes {
        use std::fmt::Write as _;
        let _ = write!(hex, "{byte:02x}");
    }
    format!("sha256:{hex}")
}

pub fn validate(manifest: &UiModuleManifest) -> Result<(), String> {
    if manifest.schema != SCHEMA {
        return Err(format!("schema должен быть {SCHEMA}"));
    }
    let expected_digest = compute_digest(manifest);
    if manifest.digest != expected_digest {
        return Err(format!(
            "digest не совпадает: ожидался {expected_digest} (посчитан по манифесту без digest)"
        ));
    }
    if !slug_ok(&manifest.id) {
        return Err("id: только [a-z0-9._-], до 64 символов".into());
    }
    if !version_ok(&manifest.version) {
        return Err("version: ожидалась x.y.z".into());
    }
    if !SLOTS.contains(&manifest.slot.as_str()) {
        return Err(format!("slot: допустимо только {:?}", SLOTS));
    }
    if manifest.title.trim().is_empty() || manifest.title.chars().count() > MAX_TITLE {
        return Err(format!("title: непустой, до {MAX_TITLE} символов"));
    }
    if manifest.description.trim().is_empty() || manifest.description.chars().count() > MAX_DESCRIPTION {
        return Err(format!("description: непустая, до {MAX_DESCRIPTION} символов"));
    }
    if manifest.permissions != ["declarative"] {
        return Err("permissions: разрешён только [\"declarative\"]; fs/net/process запрещены".into());
    }
    if manifest.actions.is_empty() || manifest.actions.len() > MAX_ACTIONS {
        return Err(format!("actions: 1..{MAX_ACTIONS}"));
    }
    let mut labels = std::collections::HashSet::new();
    for (index, action) in manifest.actions.iter().enumerate() {
        let label = action.label.trim();
        if label.is_empty() || label.chars().count() > MAX_ACTION_LABEL {
            return Err(format!("actions[{index}].label: непустой, до {MAX_ACTION_LABEL} символов"));
        }
        if !labels.insert(label.to_string()) {
            return Err(format!("actions[{index}].label: дубль {label:?}"));
        }
        if action.prompt.trim().is_empty() || action.prompt.chars().count() > MAX_ACTION_PROMPT {
            return Err(format!("actions[{index}].prompt: непустой, до {MAX_ACTION_PROMPT} символов"));
        }
        if let Some(description) = &action.description {
            if description.chars().count() > MAX_DESCRIPTION {
                return Err(format!("actions[{index}].description: до {MAX_DESCRIPTION} символов"));
            }
        }
    }
    Ok(())
}

/// Загрузить все .json из каталога; ошибки не скрываются и не роняют остальные.
pub fn load_dir(dir: &Path) -> (Vec<UiModule>, Vec<String>) {
    let mut modules = Vec::new();
    let mut errors = Vec::new();
    let Ok(entries) = fs::read_dir(dir) else {
        return (modules, errors);
    };
    let mut paths: Vec<PathBuf> = entries
        .flatten()
        .map(|entry| entry.path())
        .filter(|path| path.extension().and_then(|ext| ext.to_str()) == Some("json"))
        .collect();
    paths.sort();
    let mut seen = std::collections::HashSet::new();
    for path in paths {
        let name = path.file_name().and_then(|name| name.to_str()).unwrap_or("?").to_string();
        match fs::metadata(&path) {
            Ok(meta) if meta.len() > MAX_MANIFEST_BYTES => {
                errors.push(format!("{name}: манифест больше {MAX_MANIFEST_BYTES} байт"));
                continue;
            }
            Err(error) => {
                errors.push(format!("{name}: {error}"));
                continue;
            }
            _ => {}
        }
        let text = match fs::read_to_string(&path) {
            Ok(text) => text,
            Err(error) => {
                errors.push(format!("{name}: {error}"));
                continue;
            }
        };
        let manifest: UiModuleManifest = match serde_json::from_str(&text) {
            Ok(manifest) => manifest,
            Err(error) => {
                errors.push(format!("{name}: JSON/схема: {error}"));
                continue;
            }
        };
        if let Err(error) = validate(&manifest) {
            errors.push(format!("{name}: {error}"));
            continue;
        }
        if !seen.insert(manifest.id.clone()) {
            errors.push(format!("{name}: дубль id {}", manifest.id));
            continue;
        }
        modules.push(UiModule { path, manifest });
    }
    (modules, errors)
}

/// Append-only аудит нажатий prompt-кнопок: без текста prompt и без секретов.
pub fn record_action(
    dir: &Path,
    manifest: &UiModuleManifest,
    action: &UiModuleAction,
    cell_id: &str,
) -> Result<PathBuf, String> {
    fs::create_dir_all(dir).map_err(|error| format!("не создать {}: {error}", dir.display()))?;
    let path = dir.join("ui-module-actions.jsonl");
    let record = serde_json::json!({
        "at": chrono::Utc::now().to_rfc3339(),
        "module_id": manifest.id,
        "version": manifest.version,
        "action": action.label.trim(),
        "cell_id": cell_id,
        "prompt_chars": action.prompt.chars().count(),
    });
    let line = serde_json::to_string(&record).map_err(|error| error.to_string())?;
    let mut file = fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(&path)
        .map_err(|error| format!("не открыть {}: {error}", path.display()))?;
    writeln!(file, "{line}").map_err(|error| format!("не записать {}: {error}", path.display()))?;
    Ok(path)
}

fn parse_enabled(text: &str) -> Option<HashSet<String>> {
    serde_json::from_str::<Vec<String>>(text)
        .ok()
        .map(|ids| ids.into_iter().collect())
}

fn enabled_lkg(path: &Path) -> PathBuf {
    path.with_extension("json.lkg")
}

/// Включённые модули хранятся отдельно от манифестов: по умолчанию модуль выключен
/// до явного действия владельца в панели «Модули». Битый основной файл откатывается
/// на последний валидный `.lkg` (как state.json.lkg в UI).
pub fn load_enabled(path: &Path) -> HashSet<String> {
    if let Ok(text) = fs::read_to_string(path) {
        if let Some(enabled) = parse_enabled(&text) {
            return enabled;
        }
    }
    fs::read_to_string(enabled_lkg(path))
        .ok()
        .and_then(|text| parse_enabled(&text))
        .unwrap_or_default()
}

pub fn save_enabled(path: &Path, enabled: &HashSet<String>) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|error| format!("не создать {}: {error}", parent.display()))?;
    }
    if let Ok(text) = fs::read_to_string(path) {
        if parse_enabled(&text).is_some() {
            fs::copy(path, enabled_lkg(path))
                .map_err(|error| format!("не сохранить LKG {}: {error}", path.display()))?;
        }
    }
    let mut ids: Vec<&String> = enabled.iter().collect();
    ids.sort();
    let text = serde_json::to_string_pretty(&ids).map_err(|error| error.to_string())?;
    let tmp = path.with_extension("json.tmp");
    fs::write(&tmp, text + "\n").map_err(|error| format!("не записать {}: {error}", tmp.display()))?;
    fs::rename(&tmp, path).map_err(|error| format!("не заменить {}: {error}", path.display()))
}

/// Аудит owner-действия enable/disable (без prompt/секретов).
pub fn record_control(
    dir: &Path,
    manifest: &UiModuleManifest,
    enabled: bool,
    cell_id: &str,
) -> Result<PathBuf, String> {
    fs::create_dir_all(dir).map_err(|error| format!("не создать {}: {error}", dir.display()))?;
    let path = dir.join("ui-module-actions.jsonl");
    let record = serde_json::json!({
        "at": chrono::Utc::now().to_rfc3339(),
        "module_id": manifest.id,
        "version": manifest.version,
        "event": if enabled { "enable" } else { "disable" },
        "cell_id": cell_id,
    });
    let line = serde_json::to_string(&record).map_err(|error| error.to_string())?;
    let mut file = fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(&path)
        .map_err(|error| format!("не открыть {}: {error}", path.display()))?;
    writeln!(file, "{line}").map_err(|error| format!("не записать {}: {error}", path.display()))?;
    Ok(path)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn valid() -> UiModuleManifest {
        let mut manifest = UiModuleManifest {
            schema: SCHEMA.into(),
            id: "quick-actions".into(),
            version: "1.0.0".into(),
            slot: "panel".into(),
            title: "Быстрые действия".into(),
            description: "Готовые подсказки для композера".into(),
            permissions: vec!["declarative".into()],
            actions: vec![UiModuleAction {
                label: "Кратко".into(),
                prompt: "Ответь кратко и по делу.".into(),
                description: None,
            }],
            digest: String::new(),
        };
        manifest.digest = compute_digest(&manifest);
        manifest
    }

    #[test]
    fn valid_declarative_module_passes() {
        assert!(validate(&valid()).is_ok());
    }

    #[test]
    fn digest_detects_tampering_and_requires_sha256_format() {
        let mut manifest = valid();
        assert!(validate(&manifest).is_ok());
        let original = manifest.clone();
        manifest.actions[0].prompt = "Ответь подробно.".into();
        let err = validate(&manifest).unwrap_err();
        assert!(err.contains("digest не совпадает"), "{err}");
        manifest.digest = compute_digest(&manifest);
        assert!(validate(&manifest).is_ok(), "после пересчёта digest снова валиден");
        let mut bad = original;
        bad.digest = "md5:1234".into();
        assert!(validate(&bad).is_err());
    }

    #[test]
    fn digest_matches_documented_python_canonical_fixture() {
        let manifest = UiModuleManifest {
            schema: SCHEMA.into(),
            id: "quick-actions".into(),
            version: "1.0.0".into(),
            slot: "panel".into(),
            title: "Быстрые действия".into(),
            description: "Готовые подсказки для композера".into(),
            permissions: vec!["declarative".into()],
            actions: vec![UiModuleAction {
                label: "Кратко".into(),
                prompt: "Ответь кратко и по делу.".into(),
                description: Some("Вставит подсказку в поле ввода".into()),
            }],
            digest: String::new(),
        };
        assert_eq!(
            compute_digest(&manifest),
            "sha256:2625c0d37f224257323dfd9145f259fbfd2cdef811258547ecbec3e9f9ba378d"
        );
    }

    #[test]
    fn forbidden_permissions_and_unknown_fields_fail() {
        let mut permissions = valid();
        permissions.permissions = vec!["declarative".into(), "net".into()];
        assert!(validate(&permissions).is_err());
        let mut fs_permission = valid();
        fs_permission.permissions = vec!["fs".into()];
        assert!(validate(&fs_permission).is_err());
        let mut desc = valid();
        desc.description = "x".repeat(MAX_DESCRIPTION + 1);
        assert!(validate(&desc).is_err());
        let mut slot = valid();
        slot.slot = "anywhere".into();
        assert!(validate(&slot).is_err());
        let mut id = valid();
        id.id = "../escape".into();
        assert!(validate(&id).is_err());
        let mut actions = valid();
        actions.actions = vec![];
        assert!(validate(&actions).is_err());
        let mut dup = valid();
        dup.actions.push(dup.actions[0].clone());
        assert!(validate(&dup).is_err());
        let mut prompt = valid();
        prompt.actions[0].prompt = " ".into();
        assert!(validate(&prompt).is_err());
        let raw = r#"{"schema":"herness.ui-module.v1","id":"x","version":"1.0.0","slot":"panel","title":"x","description":"x","permissions":["declarative"],"actions":[{"label":"x","prompt":"x"}],"entry":"script.js"}"#;
        assert!(serde_json::from_str::<UiModuleManifest>(raw).is_err());
    }

    #[test]
    fn load_dir_reports_bad_and_keeps_good_modules() {
        let dir = std::env::temp_dir().join(format!("herness-ui-modules-{}", crate::room::rand_hex(6)));
        fs::create_dir_all(&dir).unwrap();
        fs::write(
            dir.join("good.json"),
            serde_json::to_string(&valid()).unwrap(),
        )
        .unwrap();
        fs::write(dir.join("bad.json"), r#"{"schema":"wrong"}"#).unwrap();
        let (modules, errors) = load_dir(&dir);
        assert_eq!(modules.len(), 1);
        assert_eq!(modules[0].manifest.id, "quick-actions");
        assert_eq!(errors.len(), 1);
        assert!(errors[0].contains("bad.json"));
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn module_action_audit_has_no_prompt_text() {
        let dir = std::env::temp_dir().join(format!("herness-ui-audit-{}", crate::room::rand_hex(6)));
        let manifest = valid();
        record_action(&dir, &manifest, &manifest.actions[0], "sub-1").unwrap();
        let text = fs::read_to_string(dir.join("ui-module-actions.jsonl")).unwrap();
        assert!(text.contains("\"module_id\":\"quick-actions\""));
        assert!(text.contains("\"cell_id\":\"sub-1\""));
        assert!(!text.contains("Ответь кратко"), "prompt не должен попадать в аудит");
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn enabled_state_roundtrips_and_defaults_off() {
        let dir = std::env::temp_dir().join(format!("herness-ui-enabled-{}", crate::room::rand_hex(6)));
        let path = dir.join("ui-modules-enabled.json");
        assert!(load_enabled(&path).is_empty(), "новые модули выключены по умолчанию");
        let mut enabled = HashSet::new();
        enabled.insert("quick-actions".to_string());
        save_enabled(&path, &enabled).unwrap();
        assert_eq!(load_enabled(&path), enabled);
        let manifest = valid();
        record_control(&dir, &manifest, true, "main").unwrap();
        let audit = fs::read_to_string(dir.join("ui-module-actions.jsonl")).unwrap();
        assert!(audit.contains("\"event\":\"enable\""));
        assert!(!audit.contains("Ответь кратко"));
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn corrupted_enabled_state_falls_back_to_lkg() {
        let dir = std::env::temp_dir().join(format!("herness-ui-enabled-lkg-{}", crate::room::rand_hex(6)));
        let path = dir.join("ui-modules-enabled.json");
        let mut first = HashSet::new();
        first.insert("quick-actions".to_string());
        save_enabled(&path, &first).unwrap();
        let mut second = HashSet::new();
        second.insert("other".to_string());
        save_enabled(&path, &second).unwrap();
        assert!(dir.join("ui-modules-enabled.json.lkg").exists());
        fs::write(&path, "{ не json").unwrap();
        assert_eq!(load_enabled(&path), first, "битый enabled должен вернуть LKG");
        fs::write(&path, "[]").unwrap();
        assert!(load_enabled(&path).is_empty(), "валидный пустой список — не LKG");
        let _ = fs::remove_dir_all(&dir);
    }
}
