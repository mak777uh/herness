//! UI-стриминг/TTFT (task-37, D-59): состояние живого прогона и tolerant-парсер событий.
//!
//! Контракт (согласуется с herness-dev; UI устойчив к вариантам):
//! `<root>/runs/accept/stream.jsonl` (override: env `HERNESS_STREAM_FILE`), append-only JSONL,
//! перезаписывается в начале прогона. События:
//!   {"type":"run_start","id":"T-…"}
//!   {"type":"phase","phase":"thinking"|"tool"|"writing"}
//!   {"type":"llm_start","call":1,"model":"…"}
//!   {"type":"ttft","call":1,"ttft_ms":840}
//!   {"type":"delta","text":"…"}            (опционально — живой текст)
//!   {"type":"tool_call","name":"read","args":"/mnt/README.md"}
//!   {"type":"tool_result","name":"read","ok":true}
//!   {"type":"usage","usage":{…}} / {"type":"usage","metrics":{…}}  (сырой Alibaba или canonical)
//!   {"type":"done","verdict":"PASS","seconds":23.5}
//! Неизвестные типы/поля игнорируются; при отсутствии файла — старый fallback UI («выполняю…»).
//! Секретов здесь нет; текст ответа может быть большим — ограничиваем длину.

use crate::ask_user::{apply_answer, cards_from_value, AskCard};
use crate::metrics::TokenUsage;
use crate::plan::PlanItem;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::fs;
use std::path::Path;

/// Максимум живого текста (защита от разрастания; финальный ответ всё равно в ленте).
pub const LIVE_TEXT_MAX: usize = 24_000;
/// Максимум аргументов инструмента в статусе.
pub const TOOL_ARGS_MAX: usize = 120;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Phase {
    #[default]
    Waiting,
    Thinking,
    Tool,
    Writing,
    Done,
    Unknown,
}

impl Phase {
    pub fn label(&self) -> &'static str {
        match self {
            Phase::Waiting => "думаю…",
            Phase::Thinking => "думает…",
            Phase::Tool => "инструмент",
            Phase::Writing => "пишет…",
            Phase::Done => "готово",
            Phase::Unknown => "выполняется…",
        }
    }
}

/// D-67: мгновенная карточка сразу после постановки в очередь — ещё до stream.jsonl и до
/// старта воркера; UI показывает её в том же кадре, что и отправку (≤0,5 с).
pub fn pending_run() -> LiveRun {
    LiveRun {
        phase: Phase::Waiting,
        ..LiveRun::default()
    }
}

/// D-81/task-56 (OPT-015): видимый след действий прогона — только из реальных событий
/// stream.jsonl (`llm_start`/`tool_call`/`tool_result`), без выдуманных строк.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
pub enum ActionKind {
    #[default]
    Model,
    Tool,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
pub enum ActionStatus {
    #[default]
    Running,
    Done,
    Failed,
}

impl ActionStatus {
    pub fn label(&self) -> &'static str {
        match self {
            ActionStatus::Running => "выполняется",
            ActionStatus::Done => "готово",
            ActionStatus::Failed => "ошибка",
        }
    }
}

/// Одна строка трейса «Действия»: запрос к модели или вызов инструмента.
/// `args` — модель для Model / аргументы инструмента (≤ TOOL_ARGS_MAX); никакого reasoning.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct ActionEntry {
    #[serde(default)]
    pub kind: ActionKind,
    #[serde(default)]
    pub title: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub args: Option<String>,
    #[serde(default)]
    pub status: ActionStatus,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub call: Option<u32>,
}

impl ActionEntry {
    /// Компактная подпись: `read /mnt/README.md` / `Запрос к модели deepseek-v4.1-flash`.
    pub fn label(&self) -> String {
        let mut out = self.title.clone();
        if let Some(args) = &self.args {
            if !args.is_empty() {
                out.push(' ');
                out.push_str(&truncate_args(args));
            }
        }
        out
    }
}

/// Воркер взял задачу: pending → «думает…» (если поток ещё не прислал свою фазу).
/// Не перетирает уже пришедшие из stream.jsonl фазы (Tool/Writing/Done).
pub fn worker_started(live: &mut LiveRun) {
    if matches!(live.phase, Phase::Waiting | Phase::Unknown) {
        live.phase = Phase::Thinking;
    }
}

/// Живое состояние прогона для UI (обновляется потоком WorkerEvent::Live).
#[derive(Clone, Debug, Default)]
pub struct LiveRun {
    pub run_id: Option<String>,
    pub phase: Phase,
    pub llm_calls: u32,
    /// TTFT первого ответа (мс): из события ttft/first_token или metrics.ttft_ms.
    pub ttft_ms: Option<u64>,
    /// Общий первый отклик прогона (мс): `done.first_feedback_ms` / `ttft_overall` (task-37).
    pub first_feedback_ms: Option<u64>,
    /// Живой текст (дельты) или финальный answer, если пришёл раньше.
    pub text: String,
    pub tool: Option<String>,
    pub tool_args: Option<String>,
    pub usage: Option<TokenUsage>,
    pub done: bool,
    pub verdict: Option<String>,
    pub seconds: Option<f64>,
    pub model: Option<String>,
    pub context_window: Option<u64>,
    pub events: u32,
    pub note: Option<String>,
    /// D-81/task-56: трейс «Действия» (live); после прогона — в ChatRow.actions, если backend/история его сохранили.
    pub actions: Vec<ActionEntry>,
    /// T-152: DSH todo projection; whole-list `todo_write` events, cleared on run_start.
    pub todos: Vec<PlanItem>,
    /// T-160: неблокирующие карточки ask_user (копиться, ответы owner-only).
    pub cards: Vec<AskCard>,
}

fn phase_from_str(s: &str) -> Phase {
    match s.trim().to_ascii_lowercase().as_str() {
        "thinking" | "think" | "думает" | "model" => Phase::Thinking,
        "tool" | "tool_call" | "инструмент" => Phase::Tool,
        "writing" | "write" | "пишет" | "streaming" => Phase::Writing,
        "done" | "finished" | "complete" => Phase::Done,
        "waiting" | "queued" => Phase::Waiting,
        _ => Phase::Unknown,
    }
}

fn as_u64(v: Option<&Value>) -> Option<u64> {
    match v {
        Some(Value::Number(n)) => n.as_u64().or_else(|| n.as_f64().map(|f| f.max(0.0) as u64)),
        Some(Value::String(s)) => s.trim().parse::<u64>().ok(),
        _ => None,
    }
}

fn as_f64(v: Option<&Value>) -> Option<f64> {
    match v {
        Some(Value::Number(n)) => n.as_f64(),
        Some(Value::String(s)) => s.trim().parse::<f64>().ok(),
        _ => None,
    }
}

fn as_str(v: Option<&Value>) -> Option<String> {
    match v {
        Some(Value::String(s)) if !s.is_empty() => Some(s.clone()),
        _ => None,
    }
}

fn as_bool(v: Option<&Value>) -> Option<bool> {
    match v {
        Some(Value::Bool(b)) => Some(*b),
        Some(Value::String(s)) => match s.trim().to_ascii_lowercase().as_str() {
            "true" | "ok" | "1" => Some(true),
            "false" | "fail" | "error" | "0" => Some(false),
            _ => None,
        },
        Some(Value::Number(n)) => n.as_i64().map(|n| n != 0),
        _ => None,
    }
}

fn truncate_args(s: &str) -> String {
    if s.chars().count() > TOOL_ARGS_MAX {
        s.chars().take(TOOL_ARGS_MAX).collect::<String>() + "…"
    } else {
        s.to_string()
    }
}

/// Предыдущий запрос к модели завершён (ttft/первый delta/новый вызов/инструмент/конец).
fn finish_model_actions(live: &mut LiveRun) {
    for a in live.actions.iter_mut() {
        if a.kind == ActionKind::Model && a.status == ActionStatus::Running {
            a.status = ActionStatus::Done;
        }
    }
}

fn finish_all_actions(live: &mut LiveRun) {
    for a in live.actions.iter_mut() {
        if a.status == ActionStatus::Running {
            a.status = ActionStatus::Done;
        }
    }
}

/// Отметить последний выполняющийся инструмент (по имени, если задано) как Done/Failed.
fn finish_tool_action(live: &mut LiveRun, name: Option<&str>, ok: bool) {
    let status = if ok { ActionStatus::Done } else { ActionStatus::Failed };
    if let Some(idx) = live.actions.iter().rposition(|a| {
        a.kind == ActionKind::Tool
            && a.status == ActionStatus::Running
            && name.map(|n| a.title == n).unwrap_or(true)
    }) {
        live.actions[idx].status = status;
        return;
    }
    // Tolerant: tool_result без парного tool_call (например, после рестарта чтения) — добавляем строку.
    if let Some(n) = name {
        live.actions.push(ActionEntry {
            kind: ActionKind::Tool,
            title: n.to_string(),
            args: None,
            status,
            call: None,
        });
    }
}

/// Canonical TokenUsage из JSON: сначала canonical-поля (input/output/cache_read/...),
/// иначе OpenAI/DeepSeek-подобные (prompt_tokens/completion_tokens + cached/reasoning).
pub fn usage_from_json(v: &Value) -> Option<TokenUsage> {
    // nested "usage" (journal/task-25: {"metrics":{"usage":{...}}})
    if let Some(inner) = v.get("usage") {
        if let Some(u) = usage_from_json(inner) {
            return Some(u);
        }
    }
    if v.get("input_tokens").is_some() || v.get("output_tokens").is_some() {
        return Some(TokenUsage {
            input_tokens: as_u64(v.get("input_tokens")).unwrap_or(0),
            output_tokens: as_u64(v.get("output_tokens")).unwrap_or(0),
            total_tokens: as_u64(v.get("total_tokens")).or_else(|| as_u64(v.get("total"))),
            cache_read_tokens: as_u64(v.get("cache_read_tokens")),
            cache_write_tokens: as_u64(v.get("cache_write_tokens")),
            reasoning_tokens: as_u64(v.get("reasoning_tokens")),
            estimated: v.get("estimated").and_then(|b| b.as_bool()).unwrap_or(false),
        });
    }
    let prompt = as_u64(v.get("prompt_tokens")).or_else(|| {
        v.get("prompt_cache_hit_tokens")
            .and_then(|h| h.as_u64())
            .zip(v.get("prompt_cache_miss_tokens").and_then(|m| m.as_u64()))
            .map(|(h, m)| h + m)
    });
    let completion = as_u64(v.get("completion_tokens")).or_else(|| as_u64(v.get("output_tokens")));
    if let (Some(p), Some(c)) = (prompt, completion) {
        let cached = as_u64(
            v.get("cached_tokens")
                .or_else(|| v.pointer("/prompt_tokens_details/cached_tokens")),
        )
        .or_else(|| as_u64(v.get("prompt_cache_hit_tokens")));
        let reasoning = as_u64(
            v.get("reasoning_tokens")
                .or_else(|| v.pointer("/completion_tokens_details/reasoning_tokens")),
        );
        let total = as_u64(v.get("total_tokens"));
        return Some(TokenUsage::from_openai_like(p, c, total, cached, reasoning));
    }
    None
}

fn push_text(live: &mut LiveRun, extra: &str) {
    if live.text.chars().count() >= LIVE_TEXT_MAX {
        return;
    }
    let room = LIVE_TEXT_MAX.saturating_sub(live.text.chars().count());
    let mut take = extra.chars().take(room).collect::<String>();
    if extra.chars().count() > room {
        take.push('…');
    }
    live.text.push_str(&take);
}

/// T-152: short activity label derived only from stream phases/tool (never a percent,
/// never a plan item). Used by the lower activity strip; separate from the plan.
pub fn activity_text(live: &LiveRun) -> String {
    match live.phase {
        Phase::Thinking => "думает…".to_string(),
        Phase::Tool => match &live.tool {
            Some(tool) if !tool.trim().is_empty() => format!("инструмент: {tool}"),
            _ => "инструмент".to_string(),
        },
        Phase::Writing => "пишет…".to_string(),
        Phase::Done => "готово".to_string(),
        Phase::Waiting => "жду воркер…".to_string(),
        Phase::Unknown => "выполняется…".to_string(),
    }
}

/// Применить одно событие (JSON-объект) к живому состоянию; неизвестное — no-op.
pub fn apply_event(live: &mut LiveRun, value: &Value) {
    live.events = live.events.saturating_add(1);
    let kind = as_str(value.get("type"))
        .or_else(|| as_str(value.get("event")))
        .or_else(|| as_str(value.get("kind")))
        .unwrap_or_default()
        .to_ascii_lowercase();
    match kind.as_str() {
        "run_start" => {
            live.run_id = as_str(value.get("id")).or_else(|| as_str(value.get("run_id")));
            live.phase = Phase::Thinking;
            live.actions.clear();
            live.todos.clear();
            live.cards.clear();
            live.tool = None;
            live.tool_args = None;
        }
        "phase" | "status" => {
            if let Some(p) = as_str(value.get("phase")).or_else(|| as_str(value.get("text"))) {
                live.phase = phase_from_str(&p);
            }
            if let Some(name) = as_str(value.get("tool")).or_else(|| as_str(value.get("name"))) {
                live.phase = Phase::Tool;
                live.tool = Some(name);
            }
        }
        "llm_start" | "llm_call" | "model_start" => {
            finish_model_actions(live);
            live.llm_calls = live.llm_calls.saturating_add(1);
            live.phase = Phase::Thinking;
            live.tool = None;
            live.tool_args = None;
            let model = as_str(value.get("model"));
            if let Some(model) = model.clone() {
                live.model = Some(model);
            }
            live.actions.push(ActionEntry {
                kind: ActionKind::Model,
                title: "Запрос к модели".to_string(),
                args: model,
                status: ActionStatus::Running,
                call: as_u64(value.get("call")).map(|v| v as u32),
            });
        }
        "ttft" | "first_token" | "first_chunk" => {
            if live.ttft_ms.is_none() {
                live.ttft_ms = as_u64(value.get("ttft_ms"))
                    .or_else(|| as_u64(value.get("ms")))
                    .or_else(|| as_u64(value.get("elapsed_ms")));
            }
            finish_model_actions(live);
            live.phase = Phase::Writing;
        }
        "delta" | "text_delta" | "chunk" | "token" => {
            if let Some(text) = as_str(value.get("text"))
                .or_else(|| as_str(value.get("delta")))
                .or_else(|| as_str(value.get("content")))
            {
                push_text(live, &text);
                finish_model_actions(live);
                live.phase = Phase::Writing;
            }
        }
        "tool_call" => {
            finish_model_actions(live);
            live.phase = Phase::Tool;
            let name = as_str(value.get("name")).or_else(|| as_str(value.get("tool")));
            live.tool = name.clone();
            let args = as_str(value.get("args"))
                .or_else(|| as_str(value.get("arguments")))
                .map(|s| truncate_args(&s));
            live.tool_args = args.clone();
            live.actions.push(ActionEntry {
                kind: ActionKind::Tool,
                title: name.unwrap_or_else(|| "инструмент".to_string()),
                args,
                status: ActionStatus::Running,
                call: as_u64(value.get("call")).map(|v| v as u32),
            });
        }
        "tool_result" => {
            let name = as_str(value.get("name")).or_else(|| as_str(value.get("tool")));
            let ok = as_bool(value.get("ok")).unwrap_or(true);
            finish_tool_action(live, name.as_deref(), ok);
            live.phase = Phase::Thinking;
        }
        "todo_write" | "todo/write" => {
            let raw = value.get("todos").or_else(|| value.get("items"));
            let items: Vec<PlanItem> = raw
                .and_then(|v| serde_json::from_value::<Vec<PlanItem>>(v.clone()).ok())
                .unwrap_or_default();
            live.todos = crate::plan::clean_items(&items);
        }
        "ask_user_card" | "ask/card" => {
            let cards = cards_from_value(&Value::Array(vec![value.clone()]));
            for card in cards {
                if let Some(slot) = live.cards.iter_mut().find(|c| c.card_id == card.card_id) {
                    *slot = card;
                } else {
                    live.cards.push(card);
                }
            }
        }
        "ask_user_answer" | "ask/answer" => {
            apply_answer(&mut live.cards, value);
        }
        "answer" | "assistant_message" => {
            live.text = as_str(value.get("answer"))
                .or_else(|| as_str(value.get("text")))
                .unwrap_or_default();
        }
        "metrics" | "usage" | "call_metrics" => {
            let metrics = value.get("metrics").unwrap_or(value);
            if let Some(ms) = as_u64(metrics.get("ttft_ms")).or_else(|| as_u64(value.get("ttft_ms"))) {
                if live.ttft_ms.is_none() {
                    live.ttft_ms = Some(ms);
                }
            }
            if let Some(window) = as_u64(metrics.get("context_window")) {
                live.context_window = Some(window);
            }
            if let Some(model) = as_str(metrics.get("model")) {
                live.model = Some(model);
            }
            if let Some(u) = usage_from_json(metrics) {
                live.usage = Some(u);
            }
        }
        "done" | "finished" | "run_end" => {
            finish_all_actions(live);
            live.done = true;
            live.phase = Phase::Done;
            live.verdict = as_str(value.get("verdict")).or_else(|| as_str(value.get("reported")));
            live.seconds = as_f64(value.get("seconds"));
            if let Some(u) = usage_from_json(value) {
                live.usage = Some(u);
            }
            if let Some(ttft) = as_u64(value.get("ttft_ms")) {
                if live.ttft_ms.is_none() {
                    live.ttft_ms = Some(ttft);
                }
            }
            if let Some(fb) = as_u64(value.get("first_feedback_ms"))
                .or_else(|| as_u64(value.get("ttft_overall")))
            {
                live.first_feedback_ms = Some(fb);
            }
        }
        _ => {
            // Неизвестный тип: всё равно пробуем вытащить метрики/TTFT (tolerant к расширениям).
            if let Some(ms) = as_u64(value.get("ttft_ms")) {
                if live.ttft_ms.is_none() {
                    live.ttft_ms = Some(ms);
                }
            }
            if let Some(u) = usage_from_json(value) {
                live.usage = Some(u);
            }
            if let Some(fb) = as_u64(value.get("first_feedback_ms"))
                .or_else(|| as_u64(value.get("ttft_overall")))
            {
                live.first_feedback_ms = Some(fb);
            }
        }
    }
}

/// Результат чтения новых строк stream.jsonl с offset.
#[derive(Clone, Debug, Default)]
pub struct TailResult {
    pub events: Vec<Value>,
    pub new_offset: u64,
    /// Файл стал короче offset (перезаписан новым прогоном) → состояние сбросить.
    pub reset: bool,
}

/// Прочитать новые **полные** JSONL-строки после `offset` (частичная последняя строка остаётся
/// на следующий раз). Битые строки пропускаются. Файл маленький — читаем целиком.
pub fn tail_events(path: &Path, offset: u64) -> TailResult {
    let bytes = match fs::read(path) {
        Ok(b) => b,
        Err(_) => {
            return TailResult {
                events: Vec::new(),
                new_offset: offset,
                reset: false,
            }
        }
    };
    let (mut start, reset) = if (bytes.len() as u64) < offset {
        (0usize, true)
    } else {
        (offset as usize, false)
    };
    let slice = &bytes[start.min(bytes.len())..];
    let Some(last_nl) = slice.iter().rposition(|&b| b == b'\n') else {
        return TailResult {
            events: Vec::new(),
            new_offset: if reset { 0 } else { offset },
            reset,
        };
    };
    let consumed = last_nl + 1;
    let text = String::from_utf8_lossy(&slice[..consumed]);
    let mut events = Vec::new();
    for line in text.lines() {
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        if let Ok(value) = serde_json::from_str::<Value>(line) {
            if value.is_object() {
                events.push(value);
            }
        }
    }
    start += consumed;
    TailResult {
        events,
        new_offset: start as u64,
        reset,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn phases_llm_ttft_delta_tool_and_done() {
        let mut live = LiveRun::default();
        assert_eq!(live.phase, Phase::Waiting);
        apply_event(&mut live, &json!({"type":"run_start","id":"T-1"}));
        assert_eq!(live.run_id.as_deref(), Some("T-1"));
        assert_eq!(live.phase, Phase::Thinking);
        apply_event(&mut live, &json!({"type":"llm_start","call":1,"model":"deepseek-v4.1-flash"}));
        assert_eq!(live.llm_calls, 1);
        assert_eq!(live.model.as_deref(), Some("deepseek-v4.1-flash"));
        apply_event(&mut live, &json!({"type":"ttft","call":1,"ttft_ms":840}));
        assert_eq!(live.ttft_ms, Some(840));
        assert_eq!(live.phase, Phase::Writing);
        apply_event(&mut live, &json!({"type":"delta","text":"Привет, "}));
        apply_event(&mut live, &json!({"type":"delta","text":"мир"}));
        assert_eq!(live.text, "Привет, мир");
        apply_event(&mut live, &json!({"type":"tool_call","name":"read","args":"/mnt/README.md"}));
        assert_eq!(live.phase, Phase::Tool);
        assert_eq!(live.tool.as_deref(), Some("read"));
        assert_eq!(live.tool_args.as_deref(), Some("/mnt/README.md"));
        apply_event(&mut live, &json!({"type":"tool_result","name":"read","ok":true}));
        assert_eq!(live.phase, Phase::Thinking);
        apply_event(&mut live, &json!({"type":"llm_start","call":2}));
        assert_eq!(live.llm_calls, 2);
        apply_event(&mut live, &json!({"type":"done","verdict":"PASS","seconds":23.5}));
        assert!(live.done);
        assert_eq!(live.phase, Phase::Done);
        assert_eq!(live.verdict.as_deref(), Some("PASS"));
        assert_eq!(live.seconds, Some(23.5));
        assert_eq!(live.events, 9);
        assert_eq!(Phase::Thinking.label(), "думает…");
        assert_eq!(Phase::Tool.label(), "инструмент");
        assert_eq!(Phase::Writing.label(), "пишет…");
        assert_eq!(Phase::Done.label(), "готово");
    }

    #[test]
    fn usage_raw_and_canonical_and_journal_metrics() {
        // сырой Alibaba/OpenAI: prompt включает кэш → input = prompt - cached; reasoning в output
        let mut live = LiveRun::default();
        apply_event(
            &mut live,
            &json!({"type":"usage","call":1,"usage":{
                "prompt_tokens":273,"completion_tokens":45,"total_tokens":318,
                "prompt_tokens_details":{"cached_tokens":256},
                "completion_tokens_details":{"reasoning_tokens":39}
            }}),
        );
        let u = live.usage.clone().unwrap();
        assert_eq!(u.input_tokens, 17);
        assert_eq!(u.cache_read_tokens, Some(256));
        assert_eq!(u.output_tokens, 45);
        assert_eq!(u.reasoning_tokens, Some(39));
        assert_eq!(u.billed_input(), 273);
        assert_eq!(u.total(), 318);
        assert!((u.cache_hit_rate().unwrap() - 256.0 / 273.0).abs() < 1e-5);
        // canonical (task-25 журнал): metrics.usage + metrics.ttft_ms
        let mut live2 = LiveRun::default();
        apply_event(
            &mut live2,
            &json!({"type":"usage","step":4,"metrics":{
                "ttft_ms": 812, "context_window": 1000000, "model":"deepseek-v4.1-flash",
                "usage":{"input_tokens":2166,"output_tokens":226,"cache_read_tokens":256,
                         "cache_write_tokens":null,"reasoning_tokens":209,"estimated":false}
            }}),
        );
        let u2 = live2.usage.clone().unwrap();
        assert_eq!(u2.input_tokens, 2166);
        assert_eq!(u2.output_tokens, 226);
        assert_eq!(u2.cache_read_tokens, Some(256));
        assert_eq!(u2.billed_input(), 2422);
        assert_eq!(live2.ttft_ms, Some(812));
        assert_eq!(live2.context_window, Some(1000000));
        assert_eq!(live2.model.as_deref(), Some("deepseek-v4.1-flash"));
        // DeepSeek native hit/miss
        let u3 = usage_from_json(&json!({"prompt_cache_hit_tokens":800,"prompt_cache_miss_tokens":200,"completion_tokens":100})).unwrap();
        assert_eq!(u3.input_tokens, 200);
        assert_eq!(u3.cache_read_tokens, Some(800));
        assert_eq!(u3.billed_input(), 1000);
        // нет usage — None, не нули
        assert!(usage_from_json(&json!({"foo":1})).is_none());
    }

    #[test]
    fn unknown_events_ignored_and_text_is_capped() {
        let mut live = LiveRun::default();
        apply_event(&mut live, &json!({"type":"weird","x":1}));
        assert_eq!(live.phase, Phase::Waiting);
        assert!(live.usage.is_none());
        // huge delta cap
        let big = "x".repeat(LIVE_TEXT_MAX + 500);
        apply_event(&mut live, &json!({"type":"delta","text":big}));
        assert!(live.text.chars().count() <= LIVE_TEXT_MAX + 1, "текст ограничен");
        assert_eq!(live.phase, Phase::Writing);
        // alias-поля: event вместо type, text для phase
        let mut live2 = LiveRun::default();
        apply_event(&mut live2, &json!({"event":"phase","text":"thinking"}));
        assert_eq!(live2.phase, Phase::Thinking);
        apply_event(&mut live2, &json!({"kind":"delta","delta":"ok"}));
        assert_eq!(live2.text, "ok");
    }

    #[test]
    fn tail_reads_only_complete_lines_and_resets_on_truncate() {
        let dir = std::env::temp_dir().join(format!(
            "herness-stream-test-{}-{}",
            std::process::id(),
            chrono::Local::now().timestamp_millis()
        ));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join("stream.jsonl");
        fs::write(&path, "{\"type\":\"run_start\",\"id\":\"T-1\"}\n{\"type\":\"phase\",").unwrap();
        let r1 = tail_events(&path, 0);
        assert_eq!(r1.events.len(), 1, "частичная строка не читается");
        assert!(!r1.reset);
        // дописали остаток + ещё событие
        let mut f = fs::OpenOptions::new().append(true).open(&path).unwrap();
        use std::io::Write;
        writeln!(f, "\"phase\":\"writing\"}}").unwrap();
        writeln!(f, "{{\"type\":\"delta\",\"text\":\"hi\"}}").unwrap();
        drop(f);
        let r2 = tail_events(&path, r1.new_offset);
        assert_eq!(r2.events.len(), 2);
        // мусорная строка пропускается
        let mut f = fs::OpenOptions::new().append(true).open(&path).unwrap();
        writeln!(f, "not-json").unwrap();
        writeln!(f, "{{\"type\":\"done\",\"verdict\":\"PASS\"}}").unwrap();
        drop(f);
        let r3 = tail_events(&path, r2.new_offset);
        assert_eq!(r3.events.len(), 1);
        // файл перезаписан новым прогоном → reset
        fs::write(&path, "{\"type\":\"run_start\",\"id\":\"T-2\"}\n").unwrap();
        let r4 = tail_events(&path, r3.new_offset);
        assert!(r4.reset, "truncate → reset");
        assert_eq!(r4.events.len(), 1);
        assert_eq!(r4.new_offset, fs::metadata(&path).unwrap().len());
        let _ = fs::remove_dir_all(&dir);
    }

    /// Контракт herness-dev (task-37): canonical usage в `usage{call,usage{…}}`,
    /// `done{verdict,seconds,first_feedback_ms}`, `ttft_overall` как fallback общего TTFT.
    #[test]
    fn confirmed_contract_canonical_usage_and_first_feedback() {
        let mut live = LiveRun::default();
        apply_event(
            &mut live,
            &json!({"type":"usage","call":2,"usage":{
                "input_tokens":111,"output_tokens":22,"total_tokens":389,
                "cache_read_tokens":256,"cache_write_tokens":null,"reasoning_tokens":7,
                "billed_input":367,"total":389,"cache_hit_rate":0.6975,"estimated":false
            }}),
        );
        let u = live.usage.clone().unwrap();
        assert_eq!(u.input_tokens, 111);
        assert_eq!(u.output_tokens, 22);
        assert_eq!(u.cache_read_tokens, Some(256));
        assert_eq!(u.billed_input(), 367);
        assert_eq!(u.total(), 389, "total_tokens из canonical");
        assert!((u.cache_hit_rate().unwrap() - 0.6975).abs() < 1e-4);
        apply_event(
            &mut live,
            &json!({"type":"done","verdict":"PASS","seconds":12.3,"first_feedback_ms":1150}),
        );
        assert_eq!(live.first_feedback_ms, Some(1150));
        assert_eq!(live.ttft_ms, None, "first_feedback_ms — не per-call ttft");
        assert_eq!(live.verdict.as_deref(), Some("PASS"));
        // ttft_overall — это first_feedback_ms (общий первый отклик), не per-call ttft
        let mut live2 = LiveRun::default();
        apply_event(
            &mut live2,
            &json!({"type":"done","verdict":"PASS","seconds":5.0,"ttft_overall":900}),
        );
        assert_eq!(live2.first_feedback_ms, Some(900));
        assert_eq!(live2.ttft_ms, None);
        // per-call ttft приоритетнее: done не перетирает ttft_ms
        let mut live3 = LiveRun::default();
        apply_event(&mut live3, &json!({"type":"ttft","call":1,"ttft_ms":840}));
        apply_event(
            &mut live3,
            &json!({"type":"done","verdict":"PASS","seconds":9.0,"first_feedback_ms":1200,"ttft_overall":1200}),
        );
        assert_eq!(live3.ttft_ms, Some(840));
        assert_eq!(live3.first_feedback_ms, Some(1200));
    }

    /// D-81/task-56: трейс «Действия» — только из реальных llm_start/tool_call/tool_result;
    /// статусы Running→Done/Failed; аргументы ≤120; reasoning не копируется.
    #[test]
    fn tool_trace_collects_llm_and_tools_with_statuses() {
        let mut live = LiveRun::default();
        apply_event(&mut live, &json!({"type":"run_start","id":"T-2"}));
        apply_event(&mut live, &json!({"type":"llm_start","call":1,"model":"deepseek-v4.1-flash","reasoning":"secret"}));
        assert_eq!(live.actions.len(), 1);
        let a = &live.actions[0];
        assert_eq!(a.kind, ActionKind::Model);
        assert_eq!(a.label(), "Запрос к модели deepseek-v4.1-flash");
        assert_eq!(a.status, ActionStatus::Running);
        assert_eq!(a.call, Some(1));
        assert!(!a.label().contains("secret"), "reasoning не попадает в трейс");
        apply_event(&mut live, &json!({"type":"tool_call","name":"read","args":"/mnt/README.md"}));
        assert_eq!(live.actions.len(), 2);
        assert_eq!(live.actions[0].status, ActionStatus::Done, "модель завершила шаг перед tool_call");
        assert_eq!(live.actions[1].kind, ActionKind::Tool);
        assert_eq!(live.actions[1].status, ActionStatus::Running);
        assert_eq!(live.actions[1].label(), "read /mnt/README.md");
        apply_event(&mut live, &json!({"type":"tool_result","name":"read","ok":true}));
        assert_eq!(live.actions[1].status, ActionStatus::Done);
        apply_event(&mut live, &json!({"type":"llm_start","call":2,"model":"deepseek-v4.1-flash"}));
        apply_event(&mut live, &json!({"type":"ttft","call":2,"ttft_ms":840}));
        assert_eq!(live.actions[2].status, ActionStatus::Done, "ttft закрыл запрос к модели");
        let big = "x".repeat(300);
        apply_event(&mut live, &json!({"type":"tool_call","name":"search","args":big}));
        let args = live.actions[3].args.clone().unwrap();
        assert!(args.chars().count() <= TOOL_ARGS_MAX + 1, "args ≤120 + …");
        assert!(args.ends_with('…'));
        apply_event(&mut live, &json!({"type":"tool_result","name":"search","ok":false}));
        assert_eq!(live.actions[3].status, ActionStatus::Failed);
        apply_event(&mut live, &json!({"type":"done","verdict":"PASS","seconds":9.0}));
        assert!(
            live.actions.iter().all(|a| a.status != ActionStatus::Running),
            "done закрывает выполняющиеся; ошибка инструмента остаётся ошибкой"
        );
        assert_eq!(live.actions[3].status, ActionStatus::Failed);
        // tolerant: event/kind вместо type; tool_result без пары; ok=false строкой
        let mut t = LiveRun::default();
        apply_event(&mut t, &json!({"event":"llm_start","call":1}));
        apply_event(&mut t, &json!({"kind":"tool_call","tool":"list","arguments":"/mnt"}));
        apply_event(&mut t, &json!({"event":"tool_result","name":"list","ok":"false"}));
        assert_eq!(t.actions.len(), 2);
        assert_eq!(t.actions[1].status, ActionStatus::Failed);
        assert_eq!(t.actions[1].label(), "list /mnt");
        apply_event(&mut t, &json!({"type":"tool_result","name":"orphan","ok":true}));
        assert_eq!(t.actions.len(), 3, "tool_result без пары добавляется (tolerant)");
        assert_eq!(t.actions[2].title, "orphan");
        // новые события: run_start очищает трейс; пустой поток — пустой трейс
        apply_event(&mut t, &json!({"type":"run_start","id":"T-3"}));
        assert!(t.actions.is_empty());
        assert_eq!(LiveRun::default().actions.len(), 0);
    }

    /// D-67: pending-карточка доступна сразу (до событий), воркер переводит в «думает…»,
    /// но не перетирает уже полученную фазу потока.
    #[test]
    fn pending_card_is_immediate_and_worker_started_keeps_stream_phase() {
        let pending = pending_run();
        assert_eq!(pending.phase, Phase::Waiting);
        assert_eq!(pending.phase.label(), "думаю…");
        assert!(pending.text.is_empty());
        assert!(!pending.done);
        let mut live = pending.clone();
        worker_started(&mut live);
        assert_eq!(live.phase, Phase::Thinking);
        assert_eq!(live.phase.label(), "думает…");
        let mut writing = pending.clone();
        writing.phase = Phase::Writing;
        worker_started(&mut writing);
        assert_eq!(writing.phase, Phase::Writing, "фаза потока не перетирается");
    }

    #[test]
    fn todo_write_whole_list_clear_and_activity_strip_are_separate() {
        let mut live = LiveRun::default();
        apply_event(&mut live, &json!({"type":"run_start","id":"T-152"}));
        apply_event(&mut live, &json!({"type":"phase","phase":"thinking"}));
        apply_event(&mut live, &json!({
            "type":"todo_write",
            "todos":[
                {"content":"изучить контракт","status":"completed"},
                {"content":"сделать UI","status":"in_progress"},
                {"content":"тесты","status":"pending"}
            ]
        }));
        assert_eq!(live.todos.len(), 3);
        assert_eq!(live.todos[0].content, "изучить контракт");
        assert!(live.actions.is_empty(), "план не дублируется в действиях");
        assert_eq!(activity_text(&live), "думает…");
        // whole-list replace (DSH), not append
        apply_event(&mut live, &json!({
            "type":"todo/write",
            "todos":[
                {"content":"новый 1","status":"pending"},
                {"content":"новый 2","status":"in_progress"},
                {"content":"новый 3","status":"completed"}
            ]
        }));
        assert_eq!(live.todos.len(), 3);
        assert_eq!(live.todos[0].content, "новый 1");
        // activity strip uses phase/tool only, never a percentage
        apply_event(&mut live, &json!({"type":"tool_call","name":"read","args":"README.md"}));
        assert_eq!(activity_text(&live), "инструмент: read");
        apply_event(&mut live, &json!({"type":"tool_result","name":"read","ok":true}));
        apply_event(&mut live, &json!({"type":"delta","text":"пишу"}));
        assert_eq!(activity_text(&live), "пишет…");
        apply_event(&mut live, &json!({"type":"done","verdict":"PASS","seconds":1.0}));
        assert_eq!(activity_text(&live), "готово");
        assert_eq!(live.todos.len(), 3, "завершённый план остаётся в live/истории до нового run");
        // next turn/start clears the live projection (DSH), history stays
        apply_event(&mut live, &json!({"type":"run_start","id":"T-153"}));
        assert!(live.todos.is_empty());
        assert!(live.actions.is_empty());
    }

    #[test]
    fn ask_cards_from_stream_accumulate_and_owner_answer_applies() {
        let mut live = LiveRun::default();
        apply_event(&mut live, &json!({"type":"run_start","id":"T-161"}));
        apply_event(&mut live, &json!({"type":"ask_user_card","card_id":"qcard-s1","call_id":"ask-s1",
            "state":"open","questions":[{"id":"q1","prompt":"Q1?","options":[{"label":"A"}]}]}));
        apply_event(&mut live, &json!({"type":"ask/card","card_id":"qcard-s2","call_id":"ask-s2",
            "state":"open","questions":[{"id":"q2","prompt":"Q2?","options":[{"label":"B"}]}]}));
        assert_eq!(live.cards.len(), 2, "stream cards accumulate");
        assert_eq!(live.cards[0].questions[0].prompt, "Q1?");
        apply_event(&mut live, &json!({"type":"ask_user_answer","card_id":"qcard-s1",
            "call_id":"ask-s1","state":"answered","answered_at":"unix-1",
            "answers":[{"id":"q1","selected":["A"],"custom":"","skipped":false}]}));
        assert_eq!(live.cards[0].state, "answered");
        assert_eq!(live.cards[0].answers[0].selected, vec!["A".to_string()]);
        assert_eq!(live.cards[1].state, "open", "other card unchanged");
        apply_event(&mut live, &json!({"type":"run_start","id":"T-162"}));
        assert!(live.cards.is_empty(), "new run clears live cards; history keeps its own");
    }
}

#[cfg(test)]
mod t423_oracle_tests {
    use super::*;
    use serde_json::json;

    fn kinds(live: &LiveRun) -> Vec<(String, ActionStatus)> {
        live.actions.iter().filter(|a| a.kind == ActionKind::Tool).map(|a| (a.title.clone(), a.status)).collect()
    }

    /// T-423 (F-24/F-61): canonical positive controls — todo_write/ask_user events project to their own
    /// fields; tool calls produce exact ordered action list; malformed/unpaired tool_result does not
    /// misattribute status to an unrelated action, and last_tool tracking ends the previous tool on
    /// a new tool_call; stray results without pair stay explicit.
    #[test]
    fn t423_canonical_positive_controls_exact_events() {
        let mut live = LiveRun::default();
        apply_event(&mut live, &json!({"type":"run_start","id":"T-423"}));
        apply_event(&mut live, &json!({"type":"llm_start","call":1,"model":"deepseek-v4.1-flash"}));
        apply_event(&mut live, &json!({"type":"tool_call","name":"todo_write","args":"{\"todos\":[{\"content\":\"a\",\"status\":\"pending\"}]}"}));
        apply_event(&mut live, &json!({"type":"tool_result","name":"todo_write","ok":true}));
        apply_event(&mut live, &json!({"type":"todo_write","todos":[{"content":"a","status":"in_progress"},{"content":"b","status":"pending"}]}));
        apply_event(&mut live, &json!({"type":"tool_call","name":"ask_user","args":"{\"question\":\"Q?\"}"}));
        apply_event(&mut live, &json!({"type":"tool_result","name":"ask_user","ok":true}));
        apply_event(&mut live, &json!({"type":"ask_user_card","card_id":"qcard-423","call_id":"ask-423","state":"open","questions":[{"id":"q1","prompt":"Q?","options":[{"label":"A"}]}]}));
        assert_eq!(live.todos.len(), 2, "todo_write whole-list projected");
        assert_eq!(live.todos[0].status, "in_progress");
        assert_eq!(live.cards.len(), 1);
        assert_eq!(live.cards[0].card_id, "qcard-423");
        let tools = kinds(&live);
        assert_eq!(tools, vec![("todo_write".to_string(), ActionStatus::Done), ("ask_user".to_string(), ActionStatus::Done)], "exact canonical tool events");
        assert_eq!(live.phase, Phase::Thinking);
    }

    /// T-423 F-24: malformed / unpaired stream cases around tool results.
    #[test]
    fn t423_malformed_unpaired_tool_result_not_misattributed() {
        // 1) unpaired result with no running tool of that name → explicit synthetic failed/done row (tolerant), others untouched
        let mut live = LiveRun::default();
        apply_event(&mut live, &json!({"type":"tool_call","name":"read","args":"a"}));
        apply_event(&mut live, &json!({"type":"tool_call","name":"search","args":"b"}));
        apply_event(&mut live, &json!({"type":"tool_result","name":"read","ok":false}));
        let tools = kinds(&live);
        assert_eq!(tools[0], ("read".to_string(), ActionStatus::Failed), "read failed");
        assert_eq!(tools[1], ("search".to_string(), ActionStatus::Running), "search still running (not misattributed)");
        // 2) result for a name never called → extra tolerant row, running calls untouched
        apply_event(&mut live, &json!({"type":"tool_result","name":"orphan","ok":true}));
        let tools = kinds(&live);
        assert!(tools.iter().any(|(n,s)| n=="orphan" && *s==ActionStatus::Done), "orphan tolerant row");
        assert!(tools.iter().any(|(n,s)| n=="search" && *s==ActionStatus::Running), "search stays running");
        // 3) malformed tool_call without name → titled «инструмент», result without name marks it; never panics
        let mut m = LiveRun::default();
        apply_event(&mut m, &json!({"type":"tool_call"}));
        assert_eq!(m.actions.len(), 1);
        apply_event(&mut m, &json!({"type":"tool_result","ok":false}));
        assert_eq!(kinds(&m)[0], ("инструмент".to_string(), ActionStatus::Failed), "nameless pair resolves");
        // 4) result with missing ok → treated as ok (tolerant)
        let mut o = LiveRun::default();
        apply_event(&mut o, &json!({"type":"tool_call","name":"list","args":"/"}));
        apply_event(&mut o, &json!({"type":"tool_result","name":"list"}));
        assert_eq!(kinds(&o)[0], ("list".to_string(), ActionStatus::Done));
        // 5) malformed tool_call with numeric/odd args: no panic, action still recorded
        let mut q = LiveRun::default();
        apply_event(&mut q, &json!({"type":"tool_call","name":"read","args":12345}));
        assert_eq!(q.actions.len(), 1);
        assert_eq!(q.actions[0].args, None, "non-string args ignored safely");
        // 6) nameless tool_result after a nameless tool_call resolves to first running nameless tool
        let mut n = LiveRun::default();
        apply_event(&mut n, &json!({"type":"tool_call"}));
        apply_event(&mut n, &json!({"type":"tool_result","ok":true}));
        assert_eq!(kinds(&n)[0].1, ActionStatus::Done);
    }

    /// T-423 F-61: canonical Rust fixture format {name} {arg} (tool_call name + args) for todo_write with
    /// call id c1 is accepted; exact expected events list; no noncanonical c1 wrapper.
    #[test]
    fn t423_canonical_todo_write_fixture_exact_expected_events() {
        let stream = [
            json!({"type":"run_start","id":"T-423"}),
            json!({"type":"llm_start","call":1,"model":"deepseek-v4.1-flash"}),
            json!({"type":"tool_call","name":"todo_write","args":"{\"todos\":[{\"content\":\"one\",\"status\":\"pending\"}]}"}),
            json!({"type":"tool_result","name":"todo_write","ok":true}),
            json!({"type":"todo_write","todos":[{"content":"one","status":"in_progress"},{"content":"two","status":"pending"}]}),
            json!({"type":"llm_start","call":2,"model":"deepseek-v4.1-flash"}),
            json!({"type":"delta","text":"ok"}),
            json!({"type":"done"}),
        ];
        let mut live = LiveRun::default();
        for ev in &stream { apply_event(&mut live, ev); }
        // exact expected event list after projection:
        assert_eq!(live.llm_calls, 2);
        assert_eq!(live.phase, Phase::Done);
        let tools = kinds(&live);
        assert_eq!(tools.len(), 1);
        assert_eq!(tools[0], ("todo_write".to_string(), ActionStatus::Done), "exactly one canonical todo_write tool event");
        assert_eq!(live.todos.len(), 2);
        assert_eq!(live.todos[0].status, "in_progress");
        assert_eq!(live.todos[1].content, "two");
        assert_eq!(live.actions.iter().filter(|a| a.kind == ActionKind::Model).count(), 2, "two LLM model actions");
        // canonical positive-control stream for ask_user produces card + action, no todo confusion
        let mut a = LiveRun::default();
        apply_event(&mut a, &json!({"type":"tool_call","name":"ask_user","args":"{\"question\":\"Q?\"}"}));
        apply_event(&mut a, &json!({"type":"tool_result","name":"ask_user","ok":true}));
        apply_event(&mut a, &json!({"type":"ask_user_card","card_id":"qcard-423b","call_id":"ask-423b","state":"open","questions":[{"id":"q1","prompt":"Q?","options":[{"label":"A"}]}]}));
        assert_eq!(a.todos.len(), 0, "ask_user does not touch todo list");
        assert_eq!(a.actions.len(), 1);
        assert_eq!(a.actions[0].title, "ask_user");
        assert_eq!(a.cards.len(), 1);
    }
}
