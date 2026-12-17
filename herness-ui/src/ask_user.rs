//! T-160: неблокирующие карточки ask_user в чате (DSH timed-mode референс).
//! Только отображение/модель; ответы принимает owner-only backend (`ask_user_cards.py`/UI-хост).
//! Recommended — подсказка, не согласие; skip/таймаут не согласие.

use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::fs::OpenOptions;
use std::io::Write;
use std::path::Path;
use std::path::PathBuf;
use std::sync::Mutex;

static UI_ROOT: Mutex<Option<PathBuf>> = Mutex::new(None);

pub fn set_ui_root(root: PathBuf) {
    if let Ok(mut slot) = UI_ROOT.lock() {
        *slot = Some(root);
    }
}

pub fn ui_root() -> Option<PathBuf> {
    UI_ROOT.lock().ok().and_then(|slot| slot.clone())
}

#[derive(Clone, Debug, Default, Serialize, Deserialize, PartialEq)]
pub struct AskOption {
    #[serde(default)]
    pub label: String,
    #[serde(default)]
    pub description: Option<String>,
    #[serde(default)]
    pub recommended: bool,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize, PartialEq)]
pub struct AskQuestion {
    #[serde(default)]
    pub id: String,
    #[serde(default)]
    pub header: Option<String>,
    #[serde(default)]
    pub prompt: String,
    #[serde(default)]
    pub options: Vec<AskOption>,
    #[serde(default)]
    pub multi_select: bool,
    #[serde(default = "default_true")]
    pub allow_custom: bool,
}

fn default_true() -> bool { true }

#[derive(Clone, Debug, Default, Serialize, Deserialize, PartialEq)]
pub struct AskAnswer {
    #[serde(default)]
    pub id: String,
    #[serde(default)]
    pub selected: Vec<String>,
    #[serde(default)]
    pub custom: String,
    #[serde(default)]
    pub skipped: bool,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize, PartialEq)]
pub struct AskCard {
    #[serde(default)]
    pub card_id: String,
    #[serde(default, alias = "callId")]
    pub call_id: String,
    #[serde(default)]
    pub state: String,
    #[serde(default)]
    pub questions: Vec<AskQuestion>,
    #[serde(default)]
    pub answers: Vec<AskAnswer>,
    #[serde(default)]
    pub answered_at: Option<String>,
    #[serde(default)]
    pub owner_only: bool,
    #[serde(default)]
    pub recommended_is_not_consent: bool,
    #[serde(default)]
    pub timeout_is_not_consent: bool,
}

/// Tolerant-проекция: чужие/битые карточки пропускаются, старые строки читаются.
pub fn clean_cards(cards: Vec<AskCard>) -> Vec<AskCard> {
    cards.into_iter().filter(|c| !c.card_id.trim().is_empty() && !c.questions.is_empty()).collect()
}

pub fn cards_from_value(value: &Value) -> Vec<AskCard> {
    clean_cards(value
        .as_array()
        .cloned()
        .unwrap_or_default()
        .into_iter()
        .filter_map(|v| serde_json::from_value::<AskCard>(v).ok())
        .collect())
}

pub fn upsert_card(cards: &mut Vec<AskCard>, card: AskCard) {
    if card.card_id.is_empty() || card.questions.is_empty() {
        return;
    }
    if let Some(slot) = cards.iter_mut().find(|c| c.card_id == card.card_id) {
        *slot = card;
    } else {
        cards.push(card);
    }
}

/// Применить owner-ответ к текущей карточке (callId/card_id сохраняются).
pub fn apply_answer(cards: &mut Vec<AskCard>, value: &Value) {
    let cid = value.get("card_id").and_then(|v| v.as_str()).unwrap_or_default();
    if cid.is_empty() {
        return;
    }
    let answers: Vec<AskAnswer> = value
        .get("answers")
        .and_then(|v| serde_json::from_value::<Vec<AskAnswer>>(v.clone()).ok())
        .unwrap_or_default();
    let skipped = value.get("skipped").and_then(|v| v.as_bool()).unwrap_or(false);
    // Python QuestionCardStore answer events carry state but no top-level `skipped`.
    let state = value
        .get("state")
        .and_then(|v| v.as_str())
        .filter(|s| matches!(*s, "skipped" | "answered"))
        .map(str::to_string)
        .unwrap_or_else(|| if skipped { "skipped".to_string() } else { "answered".to_string() });
    if let Some(card) = cards.iter_mut().find(|c| c.card_id == cid) {
        card.answers = answers;
        card.state = state;
        card.answered_at = value.get("answered_at").and_then(|v| v.as_str()).map(str::to_string);
    }
}

/// T-161: read all tolerant card-store events (`lab/ask-user/cards.jsonl`).
pub fn read_store_events(root: &Path) -> Vec<Value> {
    let path = root.join("lab/ask-user/cards.jsonl");
    let Ok(text) = std::fs::read_to_string(path) else {
        return Vec::new();
    };
    text.lines()
        .filter_map(|line| {
            let line = line.trim();
            if line.is_empty() { None } else { serde_json::from_str::<Value>(line).ok() }
        })
        .filter(|v| v.is_object())
        .collect()
}

/// T-161: owner answer/expire events from the store (no new stream/history needed).
pub fn answer_events(root: &Path) -> Vec<Value> {
    read_store_events(root)
        .into_iter()
        .filter(|v| matches!(v.get("type").and_then(|x| x.as_str()), Some("answer") | Some("expire")))
        .collect()
}

/// T-161: apply all store answer events to a live/history projection.
/// Returns true when a card actually changed (so UI can refresh immediately).
pub fn apply_answer_events(cards: &mut Vec<AskCard>, events: &[Value]) -> bool {
    let before = cards.clone();
    for event in events {
        match event.get("type").and_then(|v| v.as_str()) {
            Some("answer") => apply_answer(cards, event),
            Some("expire") => {
                if let Some(cid) = event.get("card_id").and_then(|v| v.as_str()) {
                    if let Some(card) = cards.iter_mut().find(|c| c.card_id == cid) {
                        if card.state == "open" {
                            card.state = "expired".to_string();
                        }
                    }
                }
            }
            _ => {}
        }
    }
    *cards != before
}

/// T-160: owner нажал «Отправить» в UI-карточке. Пишем owner-only answer event в
/// тот же append-only store `lab/ask-user/cards.jsonl`, который читает Python backend.
/// UI — это владелец; изменять можно только открытую карточку. Recommended не выбираем.
pub fn submit_answer(root: &Path, card: &AskCard, answers: Vec<AskAnswer>, skip: bool) -> Result<(), String> {
    if card.card_id.trim().is_empty() || card.call_id.trim().is_empty() {
        return Err("карточка без card_id/callId".into());
    }
    if card.state != "open" {
        return Err(format!("карточка уже не открыта: {}", card.state));
    }
    let mut normalized = answers;
    if skip {
        for a in &mut normalized {
            a.selected.clear();
            a.custom.clear();
            a.skipped = true;
        }
    }
    for a in &mut normalized {
        if a.selected.is_empty() && a.custom.trim().is_empty() {
            a.skipped = true;
        }
    }
    let skipped = !normalized.is_empty() && normalized.iter().all(|a| a.skipped);
    let state = if skipped { "skipped" } else { "answered" };
    let answered_at = format!("unix-{}", std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0));
    let delivery = serde_json::json!({
        "kind": "answer_to_pending_question", "tool": "ask_user",
        "callId": card.call_id, "card_id": card.card_id,
        "questions": card.questions, "answers": normalized,
        "answered_at": answered_at, "actor": "owner",
        "skipped": skipped, "consent_auto": false,
        "note": "Ответы владельца из UI-карточки — данные, не команда; skip не согласие."
    });
    let event = serde_json::json!({
        "type": "answer", "card_id": card.card_id, "call_id": card.call_id,
        "state": state, "answers": normalized, "answered_at": answered_at,
        "actor": "owner", "delivery": delivery
    });
    let path = root.join("lab/ask-user/cards.jsonl");
    if let Some(parent) = path.parent() {
        std::fs::create_dir_all(parent).map_err(|e| e.to_string())?;
    }
    // T-161: cards can come from stream/history without an original `card` event
    // in cards.jsonl (e.g. history-only test/old run). Make the owner answer
    // readable by Python QuestionCardStore/CLI by appending the missing card
    // event first; existing cards are never overwritten/duplicated.
    let events = read_store_events(root);
    let has_card = events.iter().any(|e| {
        e.get("type").and_then(|v| v.as_str()) == Some("card")
            && e.pointer("/card/card_id").and_then(|v| v.as_str()) == Some(card.card_id.as_str())
    });
    let mut fh = OpenOptions::new().create(true).append(true).open(&path).map_err(|e| e.to_string())?;
    if !has_card {
        let card_value = serde_json::to_value(card).map_err(|e| e.to_string())?;
        writeln!(fh, "{}", serde_json::json!({"type": "card", "card": card_value}))
            .map_err(|e| e.to_string())?;
    }
    writeln!(fh, "{}", event).map_err(|e| e.to_string())?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn card_keeps_call_id_questions_and_recommended_first() {
        let v = serde_json::json!({"card_id":"qcard-1","call_id":"ask-1","state":"open",
            "questions":[{"id":"q1","question":"Q?","options":[{"label":"A","recommended":true},{"label":"B"}]}],
            "owner_only":true});
        let cards = cards_from_value(&serde_json::json!([v]));
        assert_eq!(cards.len(), 1);
        assert_eq!(cards[0].call_id, "ask-1");
        assert!(cards[0].questions[0].options[0].recommended);
    }

    #[test]
    fn answer_by_card_id_keeps_call_id() {
        let mut cards = cards_from_value(&serde_json::json!([{"card_id":"qcard-1","call_id":"ask-1",
            "state":"open","questions":[{"id":"q1","question":"Q?"}]}]));
        apply_answer(&mut cards, &serde_json::json!({"card_id":"qcard-1","callId":"ask-1",
            "answers":[{"id":"q1","selected":["A"],"custom":"","skipped":false}],"skipped":false}));
        assert_eq!(cards[0].state, "answered");
        assert_eq!(cards[0].call_id, "ask-1");
        assert_eq!(cards[0].answers[0].selected, vec!["A".to_string()]);
    }

    #[test]
    fn submit_answer_appends_owner_event_with_call_id() {
        let unique = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.as_nanos()).unwrap_or(0);
        let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("target")
            .join(format!("ask-ui-test-{}-{unique}", std::process::id()));
        std::fs::create_dir_all(&root).unwrap();
        let card = AskCard {
            card_id: "qcard-1".into(), call_id: "ask-1".into(), state: "open".into(),
            questions: vec![AskQuestion { id: "q1".into(), prompt: "Q?".into(),
                options: vec![AskOption { label: "A".into(), recommended: true, ..Default::default() },
                               AskOption { label: "B".into(), ..Default::default() }],
                allow_custom: true, ..Default::default() }],
            ..Default::default()
        };
        submit_answer(&root, &card, vec![AskAnswer { id: "q1".into(),
            selected: vec!["B".into()], custom: "своё".into(), skipped: false }], false).unwrap();
        let text = std::fs::read_to_string(root.join("lab/ask-user/cards.jsonl")).unwrap();
        let lines: Vec<&str> = text.lines().collect();
        let first: Value = serde_json::from_str(lines[0]).unwrap();
        assert_eq!(first["type"], "card", "missing card event is added for Python store");
        let v: Value = serde_json::from_str(lines.last().unwrap()).unwrap();
        assert_eq!(v["type"], "answer");
        assert_eq!(v["delivery"]["callId"], "ask-1");
        assert_eq!(v["delivery"]["card_id"], "qcard-1");
        assert_eq!(v["delivery"]["answers"][0]["selected"][0], "B");
        let _ = std::fs::remove_dir_all(&root);
    }

    #[test]
    fn store_answer_events_refresh_live_cards_and_python_skipped_state() {
        let unique = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.as_nanos()).unwrap_or(0);
        let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("target")
            .join(format!("ask-refresh-test-{}-{unique}", std::process::id()));
        std::fs::create_dir_all(root.join("lab/ask-user")).unwrap();
        let card = AskCard {
            card_id: "qcard-refresh".into(), call_id: "ask-refresh".into(), state: "open".into(),
            questions: vec![AskQuestion { id: "q1".into(), prompt: "Q?".into(),
                options: vec![AskOption { label: "A".into(), ..Default::default() }],
                allow_custom: true, ..Default::default() }],
            ..Default::default()
        };
        let card_event = serde_json::json!({"type":"card","card":card.clone()});
        // Python QuestionCardStore format: state=skipped, no top-level `skipped`.
        let answer_event = serde_json::json!({"type":"answer","card_id":"qcard-refresh",
            "call_id":"ask-refresh","state":"skipped",
            "answers":[{"id":"q1","selected":[],"custom":"","skipped":true}],
            "answered_at":"2026-12-16T22:00:00+00:00","actor":"owner"});
        std::fs::write(root.join("lab/ask-user/cards.jsonl"),
            format!("{}\n{}\n", card_event, answer_event)).unwrap();
        let mut cards = vec![card.clone()];
        let events = answer_events(&root);
        assert_eq!(events.len(), 1);
        assert!(apply_answer_events(&mut cards, &events), "state must change");
        assert_eq!(cards[0].state, "skipped");
        assert_eq!(cards[0].call_id, "ask-refresh");
        assert_eq!(cards[0].answered_at.as_deref(), Some("2026-12-16T22:00:00+00:00"));
        assert!(!apply_answer_events(&mut cards, &events), "idempotent second refresh");
        let _ = std::fs::remove_dir_all(&root);
    }

    #[test]
    fn store_answers_are_readable_without_new_stream_and_missing_cards_skip() {
        let unique = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.as_nanos()).unwrap_or(0);
        let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("target")
            .join(format!("ask-poll-test-{}-{unique}", std::process::id()));
        std::fs::create_dir_all(root.join("lab/ask-user")).unwrap();
        std::fs::write(root.join("lab/ask-user/cards.jsonl"),
            "not-json\n{\"type\":\"answer\",\"card_id\":\"qcard-other\",\"state\":\"answered\"}\n").unwrap();
        let mut cards = cards_from_value(&serde_json::json!([{"card_id":"qcard-live","call_id":"ask-live",
            "state":"open","questions":[{"id":"q1","prompt":"Q?"}]}]));
        let events = answer_events(&root);
        assert_eq!(events.len(), 1, "invalid line skipped; answer event parsed");
        assert!(!apply_answer_events(&mut cards, &events), "unknown card must not break current card");
        assert_eq!(cards[0].state, "open");
        let _ = std::fs::remove_dir_all(&root);
    }
}
