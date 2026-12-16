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
    if let Some(card) = cards.iter_mut().find(|c| c.card_id == cid) {
        card.answers = answers;
        card.state = if skipped { "skipped".into() } else { "answered".into() };
        card.answered_at = value.get("answered_at").and_then(|v| v.as_str()).map(str::to_string);
    }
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
    let mut fh = OpenOptions::new().create(true).append(true).open(&path).map_err(|e| e.to_string())?;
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
        let v: Value = serde_json::from_str(text.lines().next().unwrap()).unwrap();
        assert_eq!(v["type"], "answer");
        assert_eq!(v["delivery"]["callId"], "ask-1");
        assert_eq!(v["delivery"]["card_id"], "qcard-1");
        assert_eq!(v["delivery"]["answers"][0]["selected"][0], "B");
        let _ = std::fs::remove_dir_all(&root);
    }
}
