//! Canonical JSON bytes and content addressing.
//!
//! The Python implementation (`src/nomos/canonical.py`) is the reference. This
//! module must produce byte-identical output: UTF-8, keys sorted by code point at
//! every depth, no insignificant whitespace, no ASCII escaping, no NaN/Infinity.

use serde_json::Value;
use sha2::{Digest, Sha256};

pub fn canonical_bytes(value: &Value) -> Vec<u8> {
    let mut out = String::new();
    write_value(value, &mut out);
    out.into_bytes()
}

pub fn digest(value: &Value) -> String {
    let bytes = canonical_bytes(value);
    let mut hasher = Sha256::new();
    hasher.update(bytes);
    let sum = hasher.finalize();
    let mut hex = String::with_capacity(64);
    for byte in sum {
        hex.push_str(&format!("{:02x}", byte));
    }
    hex
}

pub fn digest_bytes(bytes: &[u8]) -> String {
    let mut hasher = Sha256::new();
    hasher.update(bytes);
    let sum = hasher.finalize();
    let mut hex = String::with_capacity(64);
    for byte in sum {
        hex.push_str(&format!("{:02x}", byte));
    }
    hex
}

fn write_value(value: &Value, out: &mut String) {
    match value {
        Value::Null => out.push_str("null"),
        Value::Bool(true) => out.push_str("true"),
        Value::Bool(false) => out.push_str("false"),
        Value::Number(number) => out.push_str(&number.to_string()),
        Value::String(text) => write_string(text, out),
        Value::Array(items) => {
            out.push('[');
            for (index, item) in items.iter().enumerate() {
                if index > 0 {
                    out.push(',');
                }
                write_value(item, out);
            }
            out.push(']');
        }
        Value::Object(map) => {
            out.push('{');
            for (index, (key, item)) in map.iter().enumerate() {
                if index > 0 {
                    out.push(',');
                }
                write_string(key, out);
                out.push(':');
                write_value(item, out);
            }
            out.push('}');
        }
    }
}

fn write_string(text: &str, out: &mut String) {
    out.push('"');
    for ch in text.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            '\u{08}' => out.push_str("\\b"),
            '\u{0c}' => out.push_str("\\f"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn keys_are_sorted_and_whitespace_is_absent() {
        let value = json!({"b": 1, "a": [true, null, "x"]});
        assert_eq!(String::from_utf8(canonical_bytes(&value)).unwrap(), r#"{"a":[true,null,"x"],"b":1}"#);
    }

    #[test]
    fn unicode_is_not_escaped() {
        let value = json!({"t": "право"});
        assert_eq!(String::from_utf8(canonical_bytes(&value)).unwrap(), "{\"t\":\"право\"}");
    }

    #[test]
    fn control_characters_are_escaped() {
        let value = json!({"t": "a\nb"});
        assert_eq!(String::from_utf8(canonical_bytes(&value)).unwrap(), r#"{"t":"a\nb"}"#);
    }

    #[test]
    fn digest_is_stable() {
        let value = json!({"a": 1});
        assert_eq!(digest(&value), digest(&value));
        assert_eq!(digest(&value).len(), 64);
    }
}
