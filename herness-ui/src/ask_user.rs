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

/// Свернуть все события `lab/ask-user/cards.jsonl` в текущее состояние карточек:
/// `card` → upsert, `answer`/`expire` → apply. Глобальная проекция для панелей,
/// где карточка не привязана к live-run ячейке (owner inbox «Вопросы»).
pub fn store_cards(root: &Path) -> Vec<AskCard> {
    let mut cards: Vec<AskCard> = Vec::new();
    for event in read_store_events(root) {
        match event.get("type").and_then(|v| v.as_str()) {
            Some("card") => {
                if let Some(raw) = event.get("card") {
                    if let Ok(card) = serde_json::from_value::<AskCard>(raw.clone()) {
                        upsert_card(&mut cards, card);
                    }
                }
            }
            _ => {
                apply_answer_events(&mut cards, std::slice::from_ref(&event));
            }
        }
    }
    cards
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
/// T-386: одна карточка в плане массового ответа владельца (одинаково для UI и submit).
#[derive(Clone, Debug, PartialEq)]
pub struct BatchPlanItem {
    pub card_id: String,
    pub call_id: String,
    pub answers: Vec<AskAnswer>,
    /// true, если все вопросы этой карточки уйдут как пропуск (пустые поля = пропуск, не согласие).
    pub skipped: bool,
}

/// T-386: сводка плана: сколько карточек будет отвечено, сколько пропущено, сколько уже не open.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct BatchPlanSummary {
    pub open_cards: usize,
    pub answered: usize,
    pub skipped: usize,
    pub answers: usize,
    pub skipped_questions: usize,
}

/// T-386: детерминированный план массового ответа: только open-карточки, порядок как в списке,
/// пустые вопросы = пропуск. Ничего не пишет — используется и для preview, и для confirm.
pub fn plan_batch_answers(
    cards: &[AskCard],
    answers_for: &dyn Fn(&AskCard) -> Vec<AskAnswer>,
) -> Vec<BatchPlanItem> {
    cards
        .iter()
        .filter(|c| c.state == "open")
        .map(|c| {
            let mut answers: Vec<AskAnswer> = answers_for(c);
            for a in &mut answers {
                if a.selected.is_empty() && a.custom.trim().is_empty() {
                    a.skipped = true;
                }
            }
            let skipped = !answers.is_empty() && answers.iter().all(|a| a.skipped);
            BatchPlanItem { card_id: c.card_id.clone(), call_id: c.call_id.clone(), answers, skipped }
        })
        .collect()
}

pub fn summarize_batch(plan: &[BatchPlanItem]) -> BatchPlanSummary {
    let mut s = BatchPlanSummary { open_cards: plan.len(), ..Default::default() };
    for item in plan {
        if item.skipped {
            s.skipped += 1;
        } else {
            s.answered += 1;
        }
        s.answers += item.answers.iter().filter(|a| !a.skipped).count();
        s.skipped_questions += item.answers.iter().filter(|a| a.skipped).count();
    }
    s
}

/// T-386: описание предпросмотра «X ответов, Y пропусков» + карточки, которые станут пропуском.
pub fn summarize_batch_text(plan: &[BatchPlanItem], s: &BatchPlanSummary) -> String {
    let mut out = format!(
        "Открытых карточек: {}. Будет ответов: {} (вопросов с ответом: {}), пропусков: {} (вопросов-пропусков: {}). Пустые поля уходят как пропуск — это не согласие.",
        s.open_cards, s.answered, s.answers, s.skipped, s.skipped_questions
    );
    if s.skipped > 0 {
        let skipped_cards: Vec<&str> = plan.iter().filter(|i| i.skipped).map(|i| i.card_id.as_str()).collect();
        out.push_str(&format!(" Целиком пропущены: {}.", skipped_cards.join(", ")));
    }
    out
}

/// T-386: выполнить план по одной карточке. Возвращает статус на карточку; не бросает,
/// чтобы частичный сбой не отменял уже отправленные. Повторный вызов для уже не-open
/// карточки ничего не пишет (submit_answer откажет с «уже не открыта»).
pub fn submit_batch_item(root: &Path, card: &AskCard, item: &BatchPlanItem) -> Result<(), String> {
    if card.card_id != item.card_id || card.call_id != item.call_id {
        return Err("план не соответствует карточке (card_id/call_id)".into());
    }
    submit_answer(root, card, item.answers.clone(), item.skipped)
}

pub fn submit_answer(root: &Path, card: &AskCard, answers: Vec<AskAnswer>, skip: bool) -> Result<(), String> {
    if card.card_id.trim().is_empty() || card.call_id.trim().is_empty() {
        return Err("карточка без card_id/callId".into());
    }
    if card.state != "open" {
        return Err(format!("карточка уже не открыта: {}", card.state));
    }
    // T-386 (F-70/F-28): валидация перед записью — вопрос без id/текста, ответ на
    // неизвестный/дублирующийся вопрос, выбор не из списка или пустой выбор с skipped=false
    // не должны попадать в журнал как «ответ владельца».
    if card.questions.is_empty() {
        return Err("карточка без вопросов — отвечать не на что".into());
    }
    let mut seen_q = std::collections::HashSet::new();
    for q in &card.questions {
        if q.id.trim().is_empty() {
            return Err("вопрос без id".into());
        }
        if !seen_q.insert(q.id.as_str()) {
            return Err(format!("дублирующийся id вопроса: {}", q.id));
        }
    }
    let mut normalized = answers;
    if normalized.len() != card.questions.len() {
        return Err(format!(
            "ответов {}, а вопросов в карточке {} — нужен ровно один ответ на каждый вопрос",
            normalized.len(),
            card.questions.len()
        ));
    }
    let mut seen_a = std::collections::HashSet::new();
    for a in &normalized {
        let Some(q) = card.questions.iter().find(|q| q.id == a.id) else {
            return Err(format!("ответ на неизвестный вопрос: {}", a.id));
        };
        if !seen_a.insert(a.id.as_str()) {
            return Err(format!("дублирующийся ответ на вопрос: {}", a.id));
        }
        if !skip && !a.skipped && a.selected.is_empty() && a.custom.trim().is_empty() {
            return Err(format!("пустой ответ на вопрос {}: выберите вариант, впишите текст или отметьте пропуск", a.id));
        }
        if !skip && !q.options.is_empty() {
            for sel in &a.selected {
                if !q.options.iter().any(|o| &o.label == sel) {
                    return Err(format!("вариант «{sel}» не из списка вопроса {}", a.id));
                }
            }
        }
        if !skip && !q.multi_select && a.selected.len() > 1 {
            return Err(format!("вопрос {} допускает только один вариант", a.id));
        }
        if !skip && !q.allow_custom && !a.custom.trim().is_empty() {
            // custom не разрешён — не принимаем пользовательский текст как ответ
            return Err(format!("вопрос {} не допускает свой ответ", a.id));
        }
    }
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

    #[test]
    fn store_cards_folds_card_answer_and_expire_events() {
        let unique = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.as_nanos()).unwrap_or(0);
        let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("target")
            .join(format!("ask-store-test-{}-{unique}", std::process::id()));
        std::fs::create_dir_all(root.join("lab/ask-user")).unwrap();
        let card1 = AskCard {
            card_id: "qcard-s1".into(), call_id: "ask-s1".into(), state: "open".into(),
            questions: vec![AskQuestion { id: "q1".into(), prompt: "Q1?".into(),
                options: vec![AskOption { label: "A".into(), ..Default::default() }],
                allow_custom: true, ..Default::default() }],
            ..Default::default()
        };
        let card2 = AskCard {
            card_id: "qcard-s2".into(), call_id: "ask-s2".into(), state: "open".into(),
            questions: vec![AskQuestion { id: "q1".into(), prompt: "Q2?".into(),
                options: vec![AskOption { label: "B".into(), ..Default::default() }],
                allow_custom: true, ..Default::default() }],
            ..Default::default()
        };
        let events = serde_json::json!([
            {"type":"card","card":card1},
            {"type":"card","card":card2},
            {"type":"answer","card_id":"qcard-s1","state":"answered",
             "answers":[{"id":"q1","selected":["A"],"custom":"","skipped":false}]},
            {"type":"expire","card_id":"qcard-s2"},
            {"type":"noise","card_id":"qcard-s1"}
        ]);
        let text = events.as_array().unwrap().iter()
            .map(|v| v.to_string()).collect::<Vec<_>>().join("\n") + "\n";
        std::fs::write(root.join("lab/ask-user/cards.jsonl"), text).unwrap();
        let cards = store_cards(&root);
        assert_eq!(cards.len(), 2);
        let s1 = cards.iter().find(|c| c.card_id == "qcard-s1").unwrap();
        let s2 = cards.iter().find(|c| c.card_id == "qcard-s2").unwrap();
        assert_eq!(s1.state, "answered");
        assert_eq!(s1.answers[0].selected, vec!["A".to_string()]);
        assert_eq!(s2.state, "expired");
        let _ = std::fs::remove_dir_all(&root);
    }
}

#[cfg(test)]
mod t386_validation_tests {
    use super::*;

    fn card3() -> Vec<AskCard> {
        cards_from_value(&serde_json::json!([
            {"card_id":"qcard-386-a","call_id":"ask-386-a","state":"open","questions":[
                {"id":"q1","prompt":"A?","options":[{"label":"A1"},{"label":"A2"}],"allow_custom":true}]},
            {"card_id":"qcard-386-b","call_id":"ask-386-b","state":"open","questions":[
                {"id":"q2","prompt":"B?","options":[{"label":"B1"},{"label":"B2"}],"allow_custom":false}]},
            {"card_id":"qcard-386-c","call_id":"ask-386-c","state":"open","questions":[
                {"id":"q3","prompt":"C?","options":[{"label":"C1"},{"label":"C2"}],"allow_custom":true}]}
        ]))
    }

    fn root(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!("herness-ui-test-t386-{tag}-{}", crate::room::rand_hex(6)));
        std::fs::create_dir_all(&dir).unwrap();
        dir
    }

    #[test]
    fn t386_submit_answer_rejects_invalid_without_writing() {
        let root = root("invalid");
        let cards = card3();
        let c = &cards[0];
        // wrong count
        assert!(submit_answer(&root, c, vec![], false).unwrap_err().contains("вопросов"));
        // unknown question id
        let e = submit_answer(&root, c, vec![AskAnswer { id: "zz".into(), selected: vec!["A1".into()], ..Default::default() }], false).unwrap_err();
        assert!(e.contains("неизвестный вопрос"), "{e}");
        // empty answer not marked skipped
        assert!(submit_answer(&root, c, vec![AskAnswer { id: "q1".into(), ..Default::default() }], false).unwrap_err().contains("пустой ответ"));
        // selected not in options
        let e = submit_answer(&root, c, vec![AskAnswer { id: "q1".into(), selected: vec!["NOPE".into()], ..Default::default() }], false).unwrap_err();
        assert!(e.contains("не из списка"), "{e}");
        // custom disallowed on card b (q2) — custom only still accepted as text? allow_custom=false → reject custom
        let e = submit_answer(&root, &cards[1], vec![AskAnswer { id: "q2".into(), custom: "hack".into(), ..Default::default() }], false).unwrap_err();
        assert!(e.contains("не допускает свой ответ") || e.contains("пустой"), "{e}");
        // duplicate answers (two-question card)
        let c2 = cards_from_value(&serde_json::json!([{"card_id":"qcard-386-2q","call_id":"ask-386-2q","state":"open","questions":[
            {"id":"q1","prompt":"1?","options":[{"label":"A1"}],"allow_custom":true},
            {"id":"q2","prompt":"2?","options":[{"label":"B1"}],"allow_custom":true}]}]))[0].clone();
        let e = submit_answer(&root, &c2, vec![
            AskAnswer { id: "q1".into(), selected: vec!["A1".into()], ..Default::default() },
            AskAnswer { id: "q1".into(), selected: vec!["A1".into()], ..Default::default() },
        ], false).unwrap_err();
        assert!(e.contains("дублирующийся"), "{e}");
        // nothing written for rejected submissions
        assert!(!root.join("lab/ask-user/cards.jsonl").exists(), "rejected submit must not write");
        // valid answer + skip still work
        submit_answer(&root, c, vec![AskAnswer { id: "q1".into(), selected: vec!["A1".into()], ..Default::default() }], false).unwrap();
        let events = read_store_events(&root);
        assert_eq!(events.iter().filter(|v| v["type"] == "answer" && v["card_id"] == "qcard-386-a").count(), 1);
        let _ = std::fs::remove_dir_all(&root);
    }

    #[test]
    fn t386_plan_summary_preview_and_partial_submit() {
        let root = root("plan");
        let mut cards = card3();
        // 3 cards: 1 filled (a.answered) + b filled as skip checkbox + c empty=skip → answers 1, skips 2
        let answers_for = |c: &AskCard| -> Vec<AskAnswer> {
            match c.card_id.as_str() {
                "qcard-386-a" => vec![AskAnswer { id: "q1".into(), selected: vec!["A1".into()], ..Default::default() }],
                _ => vec![AskAnswer { id: c.questions[0].id.clone(), selected: vec![], custom: String::new(), skipped: true }],
            }
        };
        let plan = plan_batch_answers(&cards, &answers_for);
        assert_eq!(plan.len(), 3);
        let s = summarize_batch(&plan);
        assert_eq!((s.open_cards, s.answered, s.skipped, s.answers, s.skipped_questions), (3, 1, 2, 1, 2));
        let text = summarize_batch_text(&plan, &s);
        assert!(text.contains("ответов: 1") && text.contains("пропусков: 2") && text.contains("qcard-386-b") && text.contains("qcard-386-c"), "{text}");
        assert!(text.contains("не согласие"));
        // preview writes nothing
        assert!(!root.join("lab/ask-user/cards.jsonl").exists(), "plan/preview must not write");
        // confirm → exactly 3 answers, no dup; a answered, b/c skipped
        for item in &plan {
            let c = cards.iter().find(|c| c.card_id == item.card_id).unwrap();
            submit_batch_item(&root, c, item).unwrap();
        }
        let events = read_store_events(&root);
        let answers: Vec<_> = events.iter().filter(|v| v["type"] == "answer").collect();
        assert_eq!(answers.len(), 3, "ровно 3 ответа без дублей");
        assert_eq!(answers.iter().filter(|v| v["state"] == "answered").count(), 1);
        assert_eq!(answers.iter().filter(|v| v["state"] == "skipped").count(), 2);
        // repeated confirm on already-closed cards writes nothing new (state answered/skipped)
        cards[0].state = "answered".into();
        cards[1].state = "skipped".into();
        cards[2].state = "skipped".into();
        let again = plan_batch_answers(&cards, &answers_for);
        assert!(again.is_empty(), "closed cards must not be planned again");
        for item in &again {
            let c = cards.iter().find(|c| c.card_id == item.card_id).unwrap();
            let _ = submit_batch_item(&root, c, item);
        }
        let events2 = read_store_events(&root);
        assert_eq!(events2.iter().filter(|v| v["type"] == "answer").count(), 3, "no duplicates after re-run on closed cards");
        let _ = std::fs::remove_dir_all(&root);
    }
}
