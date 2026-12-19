//! Ядро харнесса: канонизация, хеш-цепочка журнала, печать методологии.
//!
//! Контракт с эталонной реализацией на Python заморожен в `tests/vectors/*.json`.
//! Расхождение — дефект одной из реализаций, а не «другая трактовка».

pub mod admit;
pub mod admission;
pub mod clock;
pub mod egress;
pub mod head;
pub mod host_event;
pub mod journal;
pub mod loopmod;
pub mod model;
pub mod ownersig;
pub mod relay;
// F-AUD-2/T-349 boundary (NOT-CLAIMED NC-030): the kernel has Landlock ABI 7,
// but this crate does NOT apply a Landlock ruleset. main.rs only probes the
// ABI (landlock_create_ruleset with VERSION_FLAG); there is no landlock_add_rule
// or landlock_restrict_self. Current path/socket enforcement in core-rs is
// openat2 (RESOLVE_*) plus the seccomp-BPF socket filter, not Landlock.
pub mod sandbox;

use serde_json::{Map, Value};
use sha2::{Digest, Sha256};

/// Маркер, после которого начинается печать (не входит в хеш).
pub const SEAL_MARKER: &str = "## Seal";

/// Канонический JSON: ключи отсортированы, без пробелов, UTF-8 без экранирования.
pub fn canonical_json(value: &Value) -> String {
    serde_json::to_string(value).expect("значение сериализуемо")
}

/// Канонический префикс файла: CRLF/CR -> LF, отсечение после маркера, `rstrip` + `\n`.
pub fn canonical_seal(text: &str) -> String {
    let normalized = text.replace("\r\n", "\n").replace('\r', "\n");
    let prefix = match normalized.find(SEAL_MARKER) {
        Some(index) => &normalized[..index],
        None => &normalized[..],
    };
    format!("{}\n", prefix.trim_end())
}

pub fn sha256_hex(bytes: &[u8]) -> String {
    let mut hasher = Sha256::new();
    hasher.update(bytes);
    hex::encode(hasher.finalize())
}

pub fn seal_hash(text: &str) -> String {
    sha256_hex(canonical_seal(text).as_bytes())
}

/// Хеш события журнала: SHA-256 по каноническому JSON события вместе с `prev`.
pub fn event_hash(event: &Value, prev: &str) -> String {
    let mut object: Map<String, Value> = event.as_object().cloned().unwrap_or_default();
    object.insert("prev".to_string(), Value::String(prev.to_string()));
    sha256_hex(canonical_json(&Value::Object(object)).as_bytes())
}

/// Цепочка: (prev, hash) для каждого события.
pub fn chain(events: &[Value]) -> Vec<(String, String)> {
    let mut result = Vec::with_capacity(events.len());
    let mut prev = String::new();
    for event in events {
        let digest = event_hash(event, &prev);
        result.push((prev.clone(), digest.clone()));
        prev = digest;
    }
    result
}
