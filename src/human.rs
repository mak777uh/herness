//! D-68: человекочитаемое общение в UI (raw остаётся в evidence/деталях).
//! - `human_answer`/`human_from_raw` — что показать в основном пузыре вместо `ждёт человека`,
//!   `остановлен: застой…`, `Ошибка: …`, verdict-сырья;
//! - `verdict_label` — «Проверено / Не получилось / Без проверки» (не PASS/FAIL/UNKNOWN);
//! - `is_archive_row` — старые/тестовые записи (08.11 и т.п.) сворачиваются в «Архив»;
//! D-69: классификатор/chat-ворота НЕ используются — единый прямой путь через комнату.

use crate::cells::{ChatRow, CONT_ROUNDS_MAX, CONT_ROUNDS_MIN};
use chrono::{Local, NaiveDateTime};

/// D-84/task-60: узкая директивная форма в ответе агента. UI строго принимает только
/// `continuous.max_rounds=N` (N целое, кламп 1..=1000); остальные `[[herness-set: ...]]`
/// игнорируются и вырезаются из отображаемого текста (аудит — в лог).
pub const AGENT_SET_PREFIX: &str = "[[herness-set:";
pub const AGENT_ROUNDS_FIELD: &str = "continuous.max_rounds";
pub const AGENT_DIRECTIVE_MAX_LEN: usize = 200;

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct AgentSetParse {
    /// Текст без директив (то, что показываем в пузыре/деталях).
    pub cleaned: String,
    /// Валидные значения лимита раундов (уже с клампом 1..=1000), в порядке появления.
    pub rounds: Vec<u32>,
    /// Причины игнорирования невалидных/запрещённых директив (для лога/аудита).
    pub ignored: Vec<String>,
}

fn tidy_after_strip(text: &str) -> String {
    let normalized = text.replace("\r\n", "\n").replace('\r', "\n");
    let trimmed = normalized.trim();
    // схлопываем длинные пустые хвосты после вырезанных строк-директив
    let mut out = String::with_capacity(trimmed.len());
    let mut blank = 0usize;
    for line in trimmed.lines() {
        if line.trim().is_empty() {
            blank += 1;
            if blank <= 1 {
                out.push('\n');
            }
        } else {
            blank = 0;
            out.push_str(line.trim_end());
            out.push('\n');
        }
    }
    while out.ends_with('\n') {
        out.pop();
    }
    out
}

/// Строгий разбор директив агента и вырезание их из текста.
pub fn parse_agent_set_rounds(text: &str) -> AgentSetParse {
    let mut cleaned = String::with_capacity(text.len());
    let mut rounds = Vec::new();
    let mut ignored = Vec::new();
    let mut rest = text;
    while let Some(start) = rest.find(AGENT_SET_PREFIX) {
        cleaned.push_str(&rest[..start]);
        let after = &rest[start + AGENT_SET_PREFIX.len()..];
        let Some(end) = after.find("]]") else {
            // незакрытая конструкция — не директива; оставляем как есть
            cleaned.push_str(&rest[start..]);
            rest = "";
            break;
        };
        let body = after[..end].trim();
        let consumed = AGENT_SET_PREFIX.len() + end + 2;
        rest = &rest[start + consumed..];
        if body.len() > AGENT_DIRECTIVE_MAX_LEN {
            ignored.push("слишком длинная директива".to_string());
            continue;
        }
        let Some((key, value)) = body.split_once('=') else {
            ignored.push("нет пары поле=значение".to_string());
            continue;
        };
        let key = key.trim();
        let value = value.trim();
        if key != AGENT_ROUNDS_FIELD {
            ignored.push(format!(
                "поле «{key}» запрещено (разрешено только {AGENT_ROUNDS_FIELD})"
            ));
            continue;
        }
        if value.is_empty() || !value.chars().all(|c| c.is_ascii_digit()) {
            ignored.push(format!("значение «{value}» не целое число"));
            continue;
        }
        match value.parse::<u64>() {
            Ok(n) => {
                let clamped = n.clamp(CONT_ROUNDS_MIN as u64, CONT_ROUNDS_MAX as u64) as u32;
                rounds.push(clamped);
            }
            Err(_) => ignored.push(format!("значение «{value}» вне допустимого диапазона")),
        }
    }
    cleaned.push_str(rest);
    AgentSetParse {
        cleaned: tidy_after_strip(&cleaned),
        rounds,
        ignored,
    }
}

/// Только текст без директив (для пузыря/живого текста/сырого ответа в «Деталях»).
pub fn strip_agent_directives(text: &str) -> String {
    parse_agent_set_rounds(text).cleaned
}

pub fn verdict_label(verdict: &str) -> &'static str {
    match verdict.trim().to_ascii_uppercase().as_str() {
        "PASS" => "Проверено",
        "FAIL" => "Не получилось",
        _ => "Без проверки",
    }
}

fn contains_any(low: &str, markers: &[&str]) -> bool {
    markers.iter().any(|m| low.contains(m))
}

fn tech_raw(low: &str) -> bool {
    contains_any(
        low,
        &[
            "wsl",
            "e_accessdenied",
            "access denied",
            "traceback",
            "ошибка:",
            "error:",
            "timeout",
            "таймаут",
            "rc=",
            "exit=",
            "мост не поднят",
            "no such file",
            "panic",
            "exception",
            "0x8007",
            "runtime-шим",
        ],
    )
}

pub fn human_error(err: &str) -> &'static str {
    let low = err.to_lowercase();
    if low.contains("не готова") || low.contains("readiness") || low.contains("комната") {
        "Комната временно не готова, проверяю ещё раз…"
    } else {
        "Сервис временно недоступен, попробуй ещё раз"
    }
}

/// Человеческий текст для пузыря: `user_message` от backend в приоритете, иначе маппинг raw.
pub fn human_answer(row: &ChatRow) -> String {
    if let Some(message) = row
        .user_message
        .as_deref()
        .map(str::trim)
        .filter(|m| !m.is_empty())
    {
        // backend может вернуть PASS-текст с ведущим DONE — срезаем маркер и здесь.
        let cleaned = strip_agent_directives(strip_markers(message));
        if !cleaned.is_empty() {
            return cleaned;
        }
    }
    strip_agent_directives(&human_from_raw(&row.answer, &row.verdict))
}

/// BUG-014: текст для кнопки «Повторить» у неуспешного ряда (UNKNOWN/FAIL/пустой ответ/
/// диагностика). Для успешного PASS без замечаний — None. Повтор отправляет тот же `task`
/// в intake (как обычный Enter), не архивные записи (фильтр в UI).
pub fn retry_text(row: &ChatRow) -> Option<String> {
    let verdict = row.verdict.trim().to_ascii_uppercase();
    let failed = verdict != "PASS" || row.diagnostic.is_some() || row.answer.trim().is_empty();
    if !failed {
        return None;
    }
    let task = if !row.task.trim().is_empty() {
        row.task.trim()
    } else {
        row.display.as_deref().unwrap_or("").trim()
    };
    if task.is_empty() {
        None
    } else {
        Some(task.to_string())
    }
}

/// Срезать ведущие служебные маркеры (`DONE `, `DONE:`, `Ответ:`) у текста ответа.
fn strip_markers(raw: &str) -> &str {
    let mut cleaned = raw.trim();
    for prefix in ["DONE ", "DONE:", "DONE", "Ответ:"] {
        if let Some(rest) = cleaned.strip_prefix(prefix) {
            cleaned = rest.trim_start_matches([':', ' ', '—', '-']).trim();
            break;
        }
    }
    cleaned
}

pub fn human_from_raw(raw: &str, verdict: &str) -> String {
    let raw_trimmed = raw.trim();
    let low = raw_trimmed.to_lowercase();
    // «ждёт человека»/BLOCKED: модель не поняла задачу.
    if contains_any(
        &low,
        &[
            "ждёт человека",
            "ждет человека",
            "ждём человека",
            "blocked",
            "не содержит вопроса",
            "вопроса в задаче нет",
            "вопрос в задаче не поставлен",
            "awaiting human",
            "нужен человек",
        ],
    ) {
        return "Не понял задачу — уточни, пожалуйста".to_string();
    }
    // застой/лимит шагов/остановка.
    if contains_any(
        &low,
        &[
            "остановлен",
            "останов",
            "застой",
            "шаги кончились",
            "кончились шаги",
            "лимит шагов",
            "max_steps",
            "stall",
            "исчерпан",
            "budget exceeded",
        ],
    ) {
        return "Не смог продвинуться по задаче — попробуй переформулировать или разбить на части"
            .to_string();
    }
    if tech_raw(&low) {
        return "Сервис временно недоступен, попробуй ещё раз".to_string();
    }
    let verdict_up = verdict.trim().to_ascii_uppercase();
    let cleaned = strip_markers(raw_trimmed);
    match verdict_up.as_str() {
        "PASS" => {
            if cleaned.is_empty() {
                "Ответ получен, но текст пустой — подробности в «Деталях»".to_string()
            } else {
                cleaned.to_string()
            }
        }
        "FAIL" => "Не получилось — попробуй ещё раз или переформулируй задачу".to_string(),
        _ => {
            if cleaned.is_empty() {
                "Не удалось проверить результат — подробности в «Деталях»".to_string()
            } else {
                cleaned.to_string()
            }
        }
    }
}

fn parse_at(at: &str) -> Option<NaiveDateTime> {
    let trimmed = at.trim().trim_end_matches('Z');
    NaiveDateTime::parse_from_str(trimmed, "%Y-%m-%dT%H:%M:%S")
        .ok()
        .or_else(|| NaiveDateTime::parse_from_str(trimmed, "%Y-%m-%dT%H:%M:%S%.f").ok())
}

/// Старая/тестовая запись: старше 7 дней или legacy-мусор («вопроса в задаче нет»,
/// «остановлен: застой», 08.11-серия). Такие записи по умолчанию свёрнуты в «Архив»;
/// `history.jsonl` не переписывается/не удаляется (evidence).
pub fn is_archive_row(row: &ChatRow) -> bool {
    is_archive_at(&row.answer, &row.at, Local::now().naive_local())
}

pub fn is_archive_at(answer: &str, at: &str, now: NaiveDateTime) -> bool {
    let answer_low = answer.to_lowercase();
    let legacy = contains_any(
        &answer_low,
        &[
            "вопроса в задаче нет",
            "остановлен: застой",
            "остановлен: шаги",
            "шаги кончились",
            "привет — вопроса",
            "вопрос в задаче не поставлен",
        ],
    );
    let old = at.trim().starts_with("2026-11-")
        || parse_at(at)
            .map(|t| (now - t).num_days() >= 7)
            .unwrap_or(false);
    legacy || old
}

/// Технические детали для сворачиваемого блока «Детали» (raw/verdict/диагностика/время).
pub fn details_text(row: &ChatRow) -> String {
    let raw_verdict = if row.verdict.trim().is_empty() {
        "UNKNOWN"
    } else {
        row.verdict.trim()
    };
    let mut out = format!("Статус: {} ({raw_verdict})\n", verdict_label(raw_verdict));
    if let Some(diag) = row.diagnostic.as_deref().map(str::trim).filter(|d| !d.is_empty()) {
        out.push_str(&format!("Диагностика: {diag}\n"));
    }
    let raw = strip_agent_directives(row.answer.trim());
    out.push_str(&format!(
        "Сырой ответ: {}\n",
        if raw.is_empty() { "(пусто)" } else { raw.as_str() }
    ));
    out.push_str(&format!("Время: {:.1} с", row.seconds));
    if !row.at.is_empty() {
        out.push_str(&format!(" · {}", row.at));
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn row(task: &str, answer: &str, verdict: &str, at: &str) -> ChatRow {
        ChatRow {
            task: task.to_string(),
            display: None,
            files: Vec::new(),
            answer: answer.to_string(),
            verdict: verdict.to_string(),
            seconds: 22.5,
            at: at.to_string(),
            user_message: None,
            diagnostic: None,
            actions: Vec::new(),
        }
    }

    #[test]
    fn human_mapping_blocked_stall_errors_and_markers() {
        assert_eq!(
            human_from_raw("ждёт человека", "FAIL"),
            "Не понял задачу — уточни, пожалуйста"
        );
        assert_eq!(
            human_from_raw("остановлен: застой: 3 результата подряд без новых данных", "FAIL"),
            "Не смог продвинуться по задаче — попробуй переформулировать или разбить на части"
        );
        assert_eq!(
            human_from_raw("остановлен: шаги кончились (24)", "FAIL"),
            "Не смог продвинуться по задаче — попробуй переформулировать или разбить на части"
        );
        assert_eq!(
            human_from_raw("Ошибка: Wsl/E_ACCESSDENIED rc=-1", "FAIL"),
            "Сервис временно недоступен, попробуй ещё раз"
        );
        assert_eq!(
            human_from_raw("", "PASS"),
            "Ответ получен, но текст пустой — подробности в «Деталях»"
        );
        assert_eq!(human_from_raw("DONE 44 — NC-019", "PASS"), "44 — NC-019");
        assert_eq!(human_from_raw("44 — NC-019", "PASS"), "44 — NC-019");
        assert_eq!(
            human_from_raw("что-то непонятное", "FAIL"),
            "Не получилось — попробуй ещё раз или переформулируй задачу"
        );
        assert_eq!(
            human_from_raw("", "UNKNOWN"),
            "Не удалось проверить результат — подробности в «Деталях»"
        );
        // user_message от backend имеет приоритет над raw
        let mut r = row("привеь", "ждёт человека", "FAIL", "2026-12-15T16:05:07");
        r.user_message = Some("Привет! Чем помочь?".to_string());
        assert_eq!(human_answer(&r), "Привет! Чем помочь?");
        r.user_message = Some("DONE Привет! Чем помочь?".to_string());
        assert_eq!(
            human_answer(&r),
            "Привет! Чем помочь?",
            "ведущий DONE срезается и у user_message"
        );
        // verdict-подписи без сырых бейджей
        assert_eq!(verdict_label("PASS"), "Проверено");
        assert_eq!(verdict_label("FAIL"), "Не получилось");
        assert_eq!(verdict_label("UNKNOWN"), "Без проверки");
        assert_eq!(verdict_label(""), "Без проверки");
        // ошибки сервиса/готовности
        assert_eq!(
            human_error("комната не готова — задача не запущена"),
            "Комната временно не готова, проверяю ещё раз…"
        );
        assert_eq!(
            human_error("воркер недоступен: канал закрыт"),
            "Сервис временно недоступен, попробуй ещё раз"
        );
        // детали сохраняют raw + диагностику
        let mut d = row("привеь", "ждёт человека", "FAIL", "2026-12-15T16:05:07");
        d.diagnostic = Some("accept-run не сообщил «итог:»".to_string());
        let details = details_text(&d);
        assert!(details.contains("Не получилось (FAIL)"));
        assert!(details.contains("Сырой ответ: ждёт человека"));
        assert!(details.contains("Диагностика: accept-run"));

        // BUG-014: «Повторить» — для FAIL/UNKNOWN/пустого/диагностики; для чистого PASS — нет.
        let mut unknown = row("шалом", "", "UNKNOWN", "2026-12-15T17:46:24");
        unknown.user_message = Some(
            "Не получилось выполнить задачу — попробуй переформулировать или уточни детали."
                .to_string(),
        );
        unknown.diagnostic = Some("accept-run не сообщил «итог:» (exit=Some(1))".to_string());
        assert_eq!(retry_text(&unknown).as_deref(), Some("шалом"));
        assert_eq!(
            human_answer(&unknown),
            "Не получилось выполнить задачу — попробуй переформулировать или уточни детали."
        );
        assert_eq!(
            retry_text(&row("найди все", "ждёт человека", "FAIL", "2026-12-15T17:00:00")).as_deref(),
            Some("найди все")
        );
        assert_eq!(
            retry_text(&row("пусто", "", "PASS", "2026-12-15T17:00:00")).as_deref(),
            Some("пусто"),
            "пустой PASS с диагностикой/без ответа можно повторить"
        );
        assert_eq!(
            retry_text(&row("44", "44 — NC-019", "PASS", "2026-12-15T17:00:00")),
            None,
            "чистый PASS не предлагает повтор"
        );
        let mut diag_pass = row("44", "44 — NC-019", "PASS", "2026-12-15T17:00:00");
        diag_pass.diagnostic = Some("проверка с замечанием".to_string());
        assert_eq!(retry_text(&diag_pass).as_deref(), Some("44"));
    }

    #[test]
    fn archive_marks_old_and_legacy_rows_only() {
        let now = NaiveDateTime::parse_from_str("2026-12-15T16:10:00", "%Y-%m-%dT%H:%M:%S").unwrap();
        assert!(is_archive_at(
            "остановлен: застой: 3 результата подряд",
            "2026-12-15T15:00:00",
            now
        ));
        assert!(is_archive_at(
            "29 — NC-019",
            "2026-11-08T11:28:19",
            now
        ));
        assert!(is_archive_at(
            "привет — вопроса в задаче нет",
            "2026-12-15T15:00:00",
            now
        ));
        assert!(!is_archive_at(
            "ждёт человека",
            "2026-12-15T16:05:07",
            now
        ));
        assert!(!is_archive_at("44 — NC-019", "2026-12-15T13:47:52", now));
        // старый 08.11-ряд и legacy-ряд — архив; today «привеь» — нет
        let old = row("Сколько строк…", "29 — NC-019", "PASS", "2026-11-08T11:29:31");
        assert!(is_archive_row(&old));
        let today = row("привеь", "ждёт человека", "FAIL", "2026-12-15T16:05:07");
        assert!(!is_archive_row(&today));
    }


    #[test]
    fn agent_set_directive_parses_strictly_clamps_and_strips() {
        let p = parse_agent_set_rounds("Готово.\n[[herness-set: continuous.max_rounds=20]]\nСделано.");
        assert_eq!(p.rounds, vec![20]);
        assert_eq!(p.cleaned, "Готово.\n\nСделано.");
        assert!(p.ignored.is_empty());
        // один и тот же текст без директивы не меняется
        let plain = parse_agent_set_rounds("Привет, мир!");
        assert_eq!(plain.cleaned, "Привет, мир!");
        assert!(plain.rounds.is_empty() && plain.ignored.is_empty());
        // кламп 1..=1000 (0 → 1, 100000 → 1000)
        assert_eq!(parse_agent_set_rounds("[[herness-set: continuous.max_rounds=0]]").rounds, vec![1]);
        assert_eq!(parse_agent_set_rounds("[[herness-set: continuous.max_rounds=100000]]").rounds, vec![1000]);
        assert_eq!(parse_agent_set_rounds("[[herness-set: continuous.max_rounds=1000]]").rounds, vec![1000]);
        // несколько директив — в порядке появления; текст вычищен
        let multi = parse_agent_set_rounds("A [[herness-set: continuous.max_rounds=20]] B [[herness-set: continuous.max_rounds=7]] C");
        assert_eq!(multi.rounds, vec![20, 7]);
        assert!(multi.cleaned.contains('A') && multi.cleaned.contains('B') && multi.cleaned.contains('C'));
        assert!(!multi.cleaned.contains("herness-set"));
        // невалидные значения: игнор + вырезано
        for (text, needle) in [
            ("x[[herness-set: continuous.max_rounds=abc]]", "не целое"),
            ("x[[herness-set: continuous.max_rounds=]]", "не целое"),
            ("x[[herness-set: continuous.max_rounds=-5]]", "не целое"),
        ] {
            let r = parse_agent_set_rounds(text);
            assert!(r.rounds.is_empty(), "{text}");
            assert!(r.ignored.iter().any(|m| m.contains(needle)), "{text}: {:?}", r.ignored);
            assert_eq!(r.cleaned, "x", "директива вырезана: {text}");
        }
        // чужие поля запрещены (агент не меняет on/off, время, ошибки), но вырезаются
        for (field, val) in [
            ("continuous.enabled", "false"),
            ("continuous.enabled", "true"),
            ("continuous.max_wall_time_s", "99999"),
            ("continuous.max_consecutive_failures", "50"),
            ("max_rounds", "5"),
            ("other.field", "1"),
        ] {
            let text = format!("ответ [[herness-set: {field}={val}]]");
            let r = parse_agent_set_rounds(&text);
            assert!(r.rounds.is_empty(), "{field}");
            assert!(r.ignored.iter().any(|m| m.contains("запрещено")), "{field}: {:?}", r.ignored);
            assert_eq!(r.cleaned, "ответ", "{field}");
        }
        // мусор/слишком длинная/незакрытая
        let bad = parse_agent_set_rounds("[[herness-set: garbage]]");
        assert!(bad.ignored.iter().any(|m| m.contains("поле=значение")));
        assert!(bad.cleaned.is_empty());
        let long = format!("[[herness-set: continuous.max_rounds={}]]", "9".repeat(300));
        let long_p = parse_agent_set_rounds(&long);
        assert!(long_p.rounds.is_empty());
        assert!(long_p.ignored.iter().any(|m| m.contains("длинная")));
        let unclosed = parse_agent_set_rounds("текст [[herness-set: continuous.max_rounds=5");
        assert!(unclosed.rounds.is_empty());
        assert!(unclosed.cleaned.contains("[[herness-set:"), "незакрытая не вырезается");
        // пузырь и «Детали» не показывают директиву
        let mut r = row("шалом", "Готово [[herness-set: continuous.max_rounds=20]]", "PASS", "2026-12-15T19:00:00");
        r.user_message = None;
        assert_eq!(human_answer(&r), "Готово");
        assert!(!details_text(&r).contains("herness-set"));
        r.user_message = Some("Сделано [[herness-set: continuous.max_rounds=7]]".to_string());
        assert_eq!(human_answer(&r), "Сделано");
        assert!(!human_answer(&r).contains("herness-set"));
        // ответ только из директивы → пустой пузырь (app покажет «(пустой ответ)»)
        let only = row("x", "[[herness-set: continuous.max_rounds=20]]", "PASS", "2026-12-15T19:00:00");
        assert_eq!(human_answer(&only), "");
    }


    #[test]
    fn agent_directive_off_ignored_and_stripped_allow_on_applies() {
        use crate::cells::{
            apply_agent_round_directives, AgentLimitApply, ContinuousState, CONT_ROUNDS_MAX,
        };
        let text = "Готово [[herness-set: continuous.max_rounds=20]]";
        let mut r = row("x", text, "PASS", "2026-12-15T19:00:00");
        let parsed = parse_agent_set_rounds(&r.answer);
        assert_eq!(parsed.rounds, vec![20]);
        let mut c = ContinuousState::default();
        assert_eq!(c.max_rounds, 10);
        // OFF: директива не применяется, но из пузыря/деталей вырезана
        assert_eq!(
            apply_agent_round_directives(false, &parsed.rounds, &mut c),
            AgentLimitApply::IgnoredDisabled
        );
        assert_eq!(c.max_rounds, 10, "OFF — лимит не изменён");
        assert_eq!(human_answer(&r), "Готово");
        assert!(!details_text(&r).contains("herness-set"));
        // ON: применяется (кламп 1..=1000)
        assert_eq!(
            apply_agent_round_directives(true, &[CONT_ROUNDS_MAX + 5], &mut c),
            AgentLimitApply::Applied { value: CONT_ROUNDS_MAX, stop_reason: None }
        );
        assert_eq!(c.max_rounds, CONT_ROUNDS_MAX);
        assert_eq!(human_answer(&r), "Готово");
        // пустой/невалидный ввод не меняет state
        let before = c.max_rounds;
        assert_eq!(apply_agent_round_directives(true, &[], &mut c), AgentLimitApply::None);
        assert_eq!(c.max_rounds, before);
    }

}
