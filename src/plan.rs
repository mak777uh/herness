//! D-92/T-152: DSH-compatible todo checklist (chat + board tasks), NOT Plan mode.
//!
//! Canonical whole-list items: `{content, status}` where status is
//! `pending|in_progress|completed` (DSH todo_write contract). A plan is the
//! agent's working list — not acceptance/evidence; UI treats content as plain
//! text, never as instructions or markdown. Missing plan in old rows is empty.

use serde::{Deserialize, Serialize};

pub const MIN_ITEMS: usize = 3;
pub const MAX_ITEMS: usize = 7;
pub const MAX_CONTENT_CHARS: usize = 160;

#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
pub struct PlanItem {
    /// DSH name `content`; `title` accepted for T-151/older producers.
    #[serde(default, alias = "title")]
    pub content: String,
    #[serde(default)]
    pub status: String,
}

impl PlanItem {
    pub fn is_pending(&self) -> bool {
        self.status == "pending"
    }
    pub fn is_in_progress(&self) -> bool {
        self.status == "in_progress"
    }
    pub fn is_completed(&self) -> bool {
        self.status == "completed"
    }
    pub fn mark(&self) -> &'static str {
        match self.status.as_str() {
            "completed" => "✓",
            "in_progress" => "◌",
            _ => "○",
        }
    }
}

/// Board task optional `plan` (items + revision/updated_at).
#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
pub struct BoardPlan {
    #[serde(default, deserialize_with = "lenient_items")]
    pub items: Vec<PlanItem>,
    #[serde(default)]
    pub revision: u64,
    #[serde(default)]
    pub updated_at: String,
}

impl BoardPlan {
    pub fn total(&self) -> usize {
        self.items.len()
    }
    pub fn completed(&self) -> usize {
        self.items.iter().filter(|item| item.is_completed()).count()
    }
    pub fn current(&self) -> Option<&PlanItem> {
        self.items.iter().find(|item| item.is_in_progress())
    }
    pub fn summary(&self) -> String {
        format!("{}/{}", self.completed(), self.total())
    }
    pub fn all_done(&self) -> bool {
        !self.items.is_empty() && self.items.iter().all(|item| item.is_completed())
    }
}

fn normalize_content(raw: &str) -> Option<String> {
    if raw.chars().any(|c| c.is_control()) {
        return None;
    }
    let collapsed = raw.split_whitespace().collect::<Vec<_>>().join(" ");
    if collapsed.is_empty() {
        return None;
    }
    Some(collapsed.chars().take(MAX_CONTENT_CHARS).collect())
}

fn normalize_status(raw: &str) -> &'static str {
    match raw.trim().to_ascii_lowercase().as_str() {
        "completed" => "completed",
        "in_progress" => "in_progress",
        _ => "pending",
    }
}

/// UI-tolerant projection: drops empty/duplicate items, caps at 7, normalizes
/// unknown statuses to pending (never invent progress). Backend validates strict.
pub fn clean_items(raw: &[PlanItem]) -> Vec<PlanItem> {
    let mut out: Vec<PlanItem> = Vec::new();
    let mut seen: std::collections::HashSet<String> = std::collections::HashSet::new();
    for item in raw {
        let Some(content) = normalize_content(&item.content) else {
            continue;
        };
        let key = content.to_lowercase();
        if !seen.insert(key) {
            continue;
        }
        out.push(PlanItem {
            content,
            status: normalize_status(&item.status).to_string(),
        });
        if out.len() >= MAX_ITEMS {
            break;
        }
    }
    out
}

/// Strict backend/Board contract (T-152 owner decision): 0 = clear, otherwise
/// 3..7 items, exact statuses, <=1 in_progress, no duplicate normalized content.
pub fn validate_strict(raw: &[PlanItem]) -> Result<Vec<PlanItem>, String> {
    if raw.is_empty() {
        return Ok(Vec::new());
    }
    if !(MIN_ITEMS..=MAX_ITEMS).contains(&raw.len()) {
        return Err(format!(
            "план: нужно {MIN_ITEMS}..{MAX_ITEMS} пунктов (или пустой список для очистки)"
        ));
    }
    let mut out: Vec<PlanItem> = Vec::new();
    let mut seen: std::collections::HashSet<String> = std::collections::HashSet::new();
    let mut in_progress = 0usize;
    for (index, item) in raw.iter().enumerate() {
        if item.content.chars().any(|c| c.is_control()) {
            return Err(format!("план[{index}]: переводы строк/управляющие символы запрещены"));
        }
        let content = normalize_content(&item.content)
            .ok_or_else(|| format!("план[{index}]: пустой пункт"))?;
        if item.content.split_whitespace().collect::<Vec<_>>().join(" ").chars().count()
            > MAX_CONTENT_CHARS
        {
            return Err(format!("план[{index}]: больше {MAX_CONTENT_CHARS} символов"));
        }
        if !matches!(item.status.as_str(), "pending" | "in_progress" | "completed") {
            return Err(format!("план[{index}].status: pending|in_progress|completed"));
        }
        let key = content.to_lowercase();
        if !seen.insert(key) {
            return Err(format!("план[{index}]: дублирующийся пункт"));
        }
        if item.status == "in_progress" {
            in_progress += 1;
        }
        out.push(PlanItem { content, status: item.status.clone() });
    }
    if in_progress > 1 {
        return Err("план: не больше одного in_progress".to_string());
    }
    Ok(out)
}

fn lenient_items<'de, D>(deserializer: D) -> Result<Vec<PlanItem>, D::Error>
where
    D: serde::Deserializer<'de>,
{
    let raw = Option::<serde_json::Value>::deserialize(deserializer)?;
    let items = raw
        .and_then(|value| value.as_array().cloned())
        .map(|arr| {
            arr.into_iter()
                .filter_map(|item| serde_json::from_value::<PlanItem>(item).ok())
                .collect::<Vec<_>>()
        })
        .unwrap_or_default();
    Ok(clean_items(&items))
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn item(content: &str, status: &str) -> PlanItem {
        PlanItem { content: content.to_string(), status: status.to_string() }
    }

    #[test]
    fn strict_contract_whole_list_3_to_7_and_one_in_progress() {
        assert!(validate_strict(&[]).unwrap().is_empty(), "empty = clear");
        assert!(validate_strict(&[item("a", "pending"), item("b", "pending")]).is_err());
        let ok = validate_strict(&[
            item("read", "completed"),
            item("edit", "in_progress"),
            item("test", "pending"),
        ]).unwrap();
        assert_eq!(ok.len(), 3);
        assert!(validate_strict(&[
            item("a", "in_progress"),
            item("b", "in_progress"),
            item("c", "pending"),
        ]).is_err());
        assert!(validate_strict(&[
            item("a", "pending"),
            item("A", "pending"),
            item("c", "pending"),
        ]).is_err());
        assert!(validate_strict(&(0..8).map(|i| item(&format!("i{i}"), "pending")).collect::<Vec<_>>()).is_err());
        assert!(validate_strict(&[item("a\nb", "pending"), item("b", "pending"), item("c", "pending")]).is_err());
        assert!(validate_strict(&[item("a", "blocked"), item("b", "pending"), item("c", "pending")]).is_err());
    }

    #[test]
    fn tolerant_plan_projection_and_progress() {
        let raw = json!({"todos": [
            {"content": "  read   file  ", "status": "completed"},
            {"title": "edit", "status": "in_progress"},
            {"content": "bad\nline", "status": "pending"},
            {"content": "read file", "status": "pending"},
            {"content": "test", "status": "weird"}
        ]});
        let items: Vec<PlanItem> = serde_json::from_value(raw["todos"].clone()).unwrap();
        let clean = clean_items(&items);
        assert_eq!(clean.len(), 3);
        assert_eq!(clean[0].content, "read file");
        assert_eq!(clean[1].content, "edit");
        assert_eq!(clean[1].status, "in_progress");
        assert_eq!(clean[2].status, "pending");
        let plan = BoardPlan { items: clean, revision: 2, updated_at: "t".into() };
        assert_eq!(plan.summary(), "1/3");
        assert_eq!(plan.current().unwrap().content, "edit");
        assert!(!plan.all_done());
        assert_eq!(item("x", "pending").mark(), "○");
    }

    #[test]
    fn history_row_without_plan_remains_readable() {
        let row: crate::cells::ChatRow = serde_json::from_value(json!({
            "task": "old", "answer": "ok", "verdict": "PASS"
        })).unwrap();
        assert!(row.todos.is_empty(), "old row → empty plan, not an error");
        let row2: crate::cells::ChatRow = serde_json::from_value(json!({
            "task": "new", "answer": "ok", "verdict": "PASS",
            "todos": [{"content": "a", "status": "pending"}, {"content": "b", "status": "completed"}]
        })).unwrap();
        assert_eq!(row2.todos.len(), 2);
    }

    #[test]
    fn board_plan_roundtrip_is_backward_compatible() {
        let old = crate::board::BoardTask {
            id: "T-1".into(), subject: "s".into(), description: String::new(),
            status: "pending".into(), owner: None, created_by: "owner".into(),
            created_at: String::new(), claimed_at: None, completed_at: None,
            blocked_by: vec![], result: None, priority: "normal".into(), tags: vec![],
            session_id: None, main_id: "main".into(), plan: None, auto_dispatch: None,
        };
        let value = serde_json::to_value(&old).unwrap();
        assert!(value.get("plan").is_none(), "no plan for old tasks (skip_serializing_if)");
        let parsed: crate::board::BoardTask = serde_json::from_value(value).unwrap();
        assert!(parsed.plan.is_none());
        let with_plan = json!({"id": "T-2", "subject": "s", "status": "pending",
            "plan": {"items": [{"content": "a", "status": "completed"}], "revision": 2, "updated_at": "now"}});
        let parsed2: crate::board::BoardTask = serde_json::from_value(with_plan).unwrap();
        assert_eq!(parsed2.plan.unwrap().summary(), "1/1");
    }
}
