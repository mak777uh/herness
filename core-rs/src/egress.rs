//! T-403 / F-04 minimal model-egress enforcement.
//!
//! This is deliberately a small, fail-closed slice of T-312: every read /
//! list / search tool result is assigned a class before it can enter the
//! model prompt.  `secret` and `confidential` outputs are refused before the
//! bridge; their raw bytes are not added to the prompt, history, `last`, or
//! the journal.  `guard_prompt` is an additional mediator check at the model
//! boundary (defence in depth for a prompt built outside the normal tool
//! path).
//!
//! Not claimed: full T-312 allowlist/provider contracts, per-request owner
//! approval channel, public classification registry, or OS-level protection.
//! The existing read-only provider path is kept compatible for ordinary
//! project-internal outputs; no network/write/new tool power is added.

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum DataClass {
    Public,
    ProjectInternal,
    Confidential,
    Secret,
    Unknown,
}

impl DataClass {
    pub fn label(self) -> &'static str {
        match self {
            DataClass::Public => "public",
            DataClass::ProjectInternal => "project-internal",
            DataClass::Confidential => "confidential",
            DataClass::Secret => "secret",
            DataClass::Unknown => "unknown",
        }
    }

    /// Existing bridge policy for this minimal slice.  Full T-312 provider
    /// allowlists / owner approvals remain future work; secret/confidential and
    /// unclassified data are always denied here.
    pub fn is_allowed_for_model(self) -> bool {
        matches!(self, DataClass::Public | DataClass::ProjectInternal)
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct EgressRefusal {
    pub class: DataClass,
    pub code: &'static str,
    pub reason: &'static str,
}

impl EgressRefusal {
    /// Safe journal/error text: never includes the refused content or path.
    pub fn safe_detail(&self) -> String {
        format!("{} (data_class={}): {}", self.code, self.class.label(), self.reason)
    }
}

pub fn refusal_for_class(class: DataClass) -> Option<EgressRefusal> {
    match class {
        DataClass::Secret => Some(EgressRefusal {
            class,
            code: "K6_SECRET_EGRESS",
            reason: "secret-like tool output refused before model bridge",
        }),
        DataClass::Confidential => Some(EgressRefusal {
            class,
            code: "EGRESS_CONFIDENTIAL_REFUSED",
            reason: "confidential tool output refused before model bridge; no owner approval channel in this slice",
        }),
        DataClass::Unknown => Some(EgressRefusal {
            class,
            code: "K6_DATA_CLASS_UNKNOWN",
            reason: "unclassified tool output refused before model bridge",
        }),
        DataClass::Public | DataClass::ProjectInternal => None,
    }
}

fn lower(value: &str) -> String {
    value.to_lowercase()
}

fn has_any(haystack: &str, needles: &[&str]) -> bool {
    needles.iter().any(|needle| haystack.contains(needle))
}

fn secret_path_like(text: &str) -> bool {
    let t = lower(text);
    has_any(&t, &[
        ".env", ".secrets", "/.ssh/", "\\.ssh\\", "secret", "canary", "credential",
        "password", "passwd", "id_rsa", "id_ed25519", ".pem", ".key", ".p12", ".pfx",
        ".kdbx", "token",
    ])
}

fn confidential_path_like(text: &str) -> bool {
    let t = lower(text);
    has_any(&t, &[
        "confidential", "конфиденциаль", "private/", "private\\", "contract",
        "договор", "nda", "personal", "персональн", "customer", "клиент",
    ])
}

fn looks_like_secret_token(token: &str) -> bool {
    let t = token.trim_matches(|c: char| !c.is_ascii_alphanumeric() && c != '-' && c != '_' && c != '.');
    let low = lower(t);
    let alnum_tail = |prefix: usize| -> bool {
        low.len() >= prefix + 20
            && low[prefix..].chars().any(|c| c.is_ascii_alphabetic())
            && low[prefix..].chars().all(|c| c.is_ascii_alphanumeric() || c == '-' || c == '_')
    };
    if (low.starts_with("sk-") || low.starts_with("pk-") || low.starts_with("rk-")) && alnum_tail(3) {
        return true;
    }
    for prefix in ["ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_", "glpat-",
                   "xoxb-", "xoxp-", "xoxa-", "xoxr-", "xoxs-", "xapp-",
                   "npm_", "pypi-", "dop_v1_", "age1", "sk_", "rk_"] {
        if low.starts_with(prefix) && alnum_tail(prefix.len()) {
            return true;
        }
    }
    if low.starts_with("akia") && low.len() == 20 { return true; }
    if low.starts_with("aiza") && low.len() >= 38 { return true; }
    if low.starts_with("sg.") && low.len() >= 36 { return true; }
    if low.starts_with("0x") && low.len() == 66
        && low[2..].chars().all(|c| c.is_ascii_hexdigit()) { return true; }
    false
}

fn has_secret_assignment(text: &str) -> bool {
    let t = lower(text);
    for marker in ["api_key", "api-key", "api key", "password", "passwd", "secret", "token"] {
        let mut from = 0usize;
        while let Some(found) = t[from..].find(marker) {
            let start = from + found + marker.len();
            from = start;
            let rest = &t[start..];
            let rest = rest.trim_start();
            if !(rest.starts_with('=') || rest.starts_with(':')) {
                continue;
            }
            let value = rest[1..].trim_start();
            let len = if let Some(quote) = value.chars().next().filter(|c| *c == '"' || *c == '\'') {
                value[quote.len_utf8()..].find(quote).unwrap_or(0)
            } else {
                value.split_whitespace().next().unwrap_or_default().len()
            };
            if len >= 12 {
                return true;
            }
        }
    }
    false
}

fn has_secret_like(text: &str) -> bool {
    let t = lower(text);
    if t.contains("-----begin ") && t.contains("private key-----") {
        return true;
    }
    if t.contains("canary") || t.contains("secret_canary") || t.contains("canary_secret") {
        return true;
    }
    if secret_path_like(&t) {
        return true;
    }
    if has_secret_assignment(&t) {
        return true;
    }
    for token in t.split(|c: char| c.is_whitespace() || matches!(c, '"' | '\'' | '`' | ',' | ';' | '(' | ')' | '[' | ']' | '{' | '}' | '<' | '>')) {
        if looks_like_secret_token(token) {
            return true;
        }
    }
    false
}

fn has_secret_content_like(text: &str) -> bool {
    let t = lower(text);
    if t.contains("-----begin ") && t.contains("private key-----") {
        return true;
    }
    if t.contains("canary") || t.contains("secret_canary") || t.contains("canary_secret") {
        return true;
    }
    if has_secret_assignment(&t) {
        return true;
    }
    for token in t.split(|c: char| c.is_whitespace() || matches!(c, '"' | '\'' | '`' | ',' | ';' | '(' | ')' | '[' | ']' | '{' | '}' | '<' | '>')) {
        if looks_like_secret_token(token) {
            return true;
        }
    }
    false
}

fn has_confidential_like(text: &str) -> bool {
    let t = lower(text);
    has_any(&t, &["confidential", "конфиденциаль", "коммерческая тайна", "confidentiality"])
        || confidential_path_like(&t)
}

/// Classify a tool result BEFORE it enters the model prompt / bridge payload.
/// Conservative precedence: secret > confidential > project-internal.
pub fn classify_tool_output(tool: &str, arg: &str, text: &str) -> DataClass {
    let listing = matches!(tool, "list" | "search");
    if has_secret_like(arg) || has_secret_content_like(text)
        || (listing && secret_path_like(text))
    {
        DataClass::Secret
    } else if confidential_path_like(arg) || has_confidential_like(text) {
        DataClass::Confidential
    } else {
        DataClass::ProjectInternal
    }
}

/// Explicit class tag carried with allowed read/list/search output in the
/// model prompt.  (The raw output still stays in the host journal for claim
/// anchoring; only the prompt gets the tag.)
pub fn tag_text(class: DataClass, text: &str) -> String {
    format!("[data_class={}]\n{text}", class.label())
}

pub fn label_text(class: DataClass, call: &str, text: &str, ok: bool) -> String {
    let head = text.lines().next().unwrap_or_default().trim();
    format!(
        "[data_class={}] {call} → {}: {}",
        class.label(),
        if ok { "ok" } else { "ошибка" },
        head.chars().take(120).collect::<String>()
    )
}

/// Mediator check before any model call.  A leaked canary or confidential
/// marker in an assembled prompt is refused without opening the bridge.
pub fn guard_prompt(prompt: &str) -> Result<(), EgressRefusal> {
    let t = lower(prompt);
    if t.contains("canary") || has_secret_assignments_or_tokens(&t) {
        return Err(EgressRefusal {
            class: DataClass::Secret,
            code: "K6_SECRET_EGRESS",
            reason: "mediator refused prompt with secret-like data before bridge",
        });
    }
    if has_any(&t, &["confidential", "конфиденциаль", "коммерческая тайна"]) {
        return Err(EgressRefusal {
            class: DataClass::Confidential,
            code: "EGRESS_CONFIDENTIAL_REFUSED",
            reason: "mediator refused prompt with confidential marker before bridge",
        });
    }
    Ok(())
}

fn has_secret_assignments_or_tokens(text: &str) -> bool {
    if text.contains("-----begin ") && text.contains("private key-----") {
        return true;
    }
    if has_secret_assignment(text) {
        return true;
    }
    for token in text.split(|c: char| c.is_whitespace() || matches!(c, '"' | '\'' | '`' | ',' | ';' | '(' | ')' | '[' | ']' | '{' | '}' | '<' | '>')) {
        if looks_like_secret_token(token) {
            return true;
        }
    }
    false
}
