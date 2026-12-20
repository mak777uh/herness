//! Шкалы расхода (task-26, D-47, METRICS.md): canonical TokenUsage/CallMetrics,
//! нормализация провайдеров, context %, tok/s, «—» вместо нулей.
//! Данные: vision-проба Alibaba (usage сразу), комната — elapsed сейчас, usage — после task-25.

use serde::{Deserialize, Serialize};
use std::fs;
use std::path::{Path, PathBuf};

/// DSH-семантика: input — только некэшированный вход; output включает reasoning.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct TokenUsage {
    #[serde(default)]
    pub input_tokens: u64,
    #[serde(default)]
    pub output_tokens: u64,
    #[serde(default)]
    pub total_tokens: Option<u64>,
    #[serde(default)]
    pub cache_read_tokens: Option<u64>,
    #[serde(default)]
    pub cache_write_tokens: Option<u64>,
    #[serde(default)]
    pub reasoning_tokens: Option<u64>,
    #[serde(default)]
    pub estimated: bool,
}

impl TokenUsage {
    /// Billed input = input + cache_read + cache_write (DSH).
    pub fn billed_input(&self) -> u64 {
        self.input_tokens
            + self.cache_read_tokens.unwrap_or(0)
            + self.cache_write_tokens.unwrap_or(0)
    }

    /// Доля попаданий кэша от billed input; None — если cache_read неизвестен или input=0.
    pub fn cache_hit_rate(&self) -> Option<f32> {
        let read = self.cache_read_tokens?;
        let billed = self.billed_input();
        if billed == 0 {
            None
        } else {
            Some(read as f32 / billed as f32)
        }
    }

    pub fn total(&self) -> u64 {
        self.total_tokens
            .unwrap_or_else(|| self.billed_input() + self.output_tokens)
    }

    /// output tok/s: gen_ms (стрим, точно) → иначе wall_ms (оценка, speed_estimated = true).
    /// Возвращает (tok/s, оценка).
    pub fn output_tps(&self, gen_ms: Option<u64>, wall_ms: Option<u64>) -> (Option<f32>, bool) {
        if self.output_tokens == 0 {
            return (None, false);
        }
        if let Some(ms) = gen_ms {
            if ms > 0 {
                return (Some(self.output_tokens as f32 * 1000.0 / ms as f32), false);
            }
        }
        if let Some(ms) = wall_ms {
            if ms > 0 {
                return (Some(self.output_tokens as f32 * 1000.0 / ms as f32), true);
            }
        }
        (None, false)
    }

    /// OpenAI-compatible (Alibaba/OpenRouter/vLLM): prompt_tokens включает кэш;
    /// input = prompt - cached; reasoning входит в completion (не прибавлять).
    pub fn from_openai_like(
        prompt_tokens: u64,
        completion_tokens: u64,
        total_tokens: Option<u64>,
        cached_tokens: Option<u64>,
        reasoning_tokens: Option<u64>,
    ) -> TokenUsage {
        let cached = cached_tokens.unwrap_or(0).min(prompt_tokens);
        TokenUsage {
            input_tokens: prompt_tokens - cached,
            output_tokens: completion_tokens,
            total_tokens,
            cache_read_tokens: cached_tokens,
            cache_write_tokens: None,
            reasoning_tokens,
            estimated: false,
        }
    }

    /// DeepSeek native: prompt_tokens = hit + miss; input=miss, cache_read=hit.
    pub fn from_deepseek(
        cache_hit_tokens: u64,
        cache_miss_tokens: u64,
        completion_tokens: u64,
        total_tokens: Option<u64>,
        reasoning_tokens: Option<u64>,
    ) -> TokenUsage {
        TokenUsage {
            input_tokens: cache_miss_tokens,
            output_tokens: completion_tokens,
            total_tokens,
            cache_read_tokens: Some(cache_hit_tokens),
            cache_write_tokens: None,
            reasoning_tokens,
            estimated: false,
        }
    }

    /// Anthropic-style: input (некэш), cache_read_input_tokens, cache_creation_input_tokens, output.
    pub fn from_anthropic(
        input_tokens: u64,
        cache_read_input_tokens: Option<u64>,
        cache_creation_input_tokens: Option<u64>,
        output_tokens: u64,
    ) -> TokenUsage {
        TokenUsage {
            input_tokens,
            output_tokens,
            total_tokens: None,
            cache_read_tokens: cache_read_input_tokens,
            cache_write_tokens: cache_creation_input_tokens,
            reasoning_tokens: None,
            estimated: false,
        }
    }
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct ModelInfo {
    pub id: String,
    #[serde(default)]
    pub context_window: Option<u64>,
    #[serde(default)]
    pub max_output: Option<u64>,
    #[serde(default)]
    pub vision: Option<bool>,
    #[serde(default)]
    pub source: Option<String>,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
struct ModelsFile {
    #[serde(default = "one")]
    version: u32,
    #[serde(default)]
    pub source: String,
    #[serde(default)]
    pub models: Vec<ModelInfo>,
}

fn one() -> u32 {
    1
}

/// data/models.json: окна контекста из DSH-профиля (cordis.patch.yml, Alibaba Token Plan,
/// 15.12.2026: 1214/1017 — 1 000 000 / 393 216). Неизвестные — null → в UI «—», не «на глаз».
pub fn ensure_models_file(data_dir: &Path) -> Result<(), String> {
    let path = data_dir.join("models.json");
    if path.exists() {
        return Ok(());
    }
    let _ = fs::create_dir_all(data_dir);
    let known = "DSH profile cordis.patch.yml (qwen-token-plan-individual, 15.12.2026)";
    let models = vec![
        ModelInfo { id: "deepseek-v4.1-flash-1214".into(), context_window: Some(1_000_000), max_output: Some(393_216), vision: Some(true), source: Some(known.into()) },
        ModelInfo { id: "deepseek-v4.1-flash-1017".into(), context_window: Some(1_000_000), max_output: Some(393_216), vision: Some(true), source: Some(known.into()) },
        ModelInfo { id: "deepseek-v4.1-flash".into(), context_window: None, max_output: None, vision: None, source: None },
        ModelInfo { id: "qwen3.8-max".into(), context_window: None, max_output: None, vision: None, source: None },
        ModelInfo { id: "qwen3.8-flash".into(), context_window: None, max_output: None, vision: None, source: None },
        ModelInfo { id: "qwen3.7-plus".into(), context_window: None, max_output: None, vision: None, source: None },
        ModelInfo { id: "qwen3.6-flash".into(), context_window: None, max_output: None, vision: None, source: None },
        ModelInfo { id: "qwen4-max".into(), context_window: None, max_output: None, vision: None, source: None },
    ];
    let doc = ModelsFile {
        version: 1,
        source: "DSH profile / Alibaba Token Plan personal (Singapore); неизвестные окна — null, показывать «—»".into(),
        models,
    };
    let text = serde_json::to_string_pretty(&doc).map_err(|e| e.to_string())?;
    fs::write(&path, text + "\n").map_err(|e| format!("не записать {}: {e}", path.display()))
}

pub fn load_models(data_dir: &Path) -> Vec<ModelInfo> {
    let path = data_dir.join("models.json");
    fs::read_to_string(path)
        .ok()
        .and_then(|t| serde_json::from_str::<ModelsFile>(&t).ok())
        .map(|f| f.models)
        .unwrap_or_default()
}

pub fn context_window_for(data_dir: &Path, model: &str) -> Option<u64> {
    load_models(data_dir)
        .into_iter()
        .find(|m| m.id == model)
        .and_then(|m| m.context_window)
}

/// Строка data/metrics.jsonl (один вызов: vision-проба или прогон комнаты).
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct MetricRow {
    pub at: String,
    /// "vision" | "room"
    pub kind: String,
    #[serde(default)]
    pub cell_id: String,
    #[serde(default)]
    pub session_id: String,
    #[serde(default)]
    pub model: Option<String>,
    #[serde(default)]
    pub wall_ms: Option<u64>,
    #[serde(default)]
    pub ttft_ms: Option<u64>,
    #[serde(default)]
    pub gen_ms: Option<u64>,
    #[serde(default)]
    pub usage: Option<TokenUsage>,
    #[serde(default)]
    pub context_window: Option<u64>,
    #[serde(default)]
    pub tokens_per_second: Option<f32>,
    #[serde(default)]
    pub speed_estimated: bool,
    #[serde(default)]
    pub context_used_tokens: Option<u64>,
    #[serde(default)]
    pub context_used_pct: Option<f32>,
    #[serde(default)]
    pub note: Option<String>,
}

impl MetricRow {
    /// Собрать метрику: tps (gen или wall с «≈»), context used/pct (billed_input / window).
    #[allow(clippy::too_many_arguments)]
    pub fn build(
        kind: &str,
        cell_id: &str,
        session_id: &str,
        model: Option<&str>,
        usage: Option<TokenUsage>,
        wall_ms: Option<u64>,
        gen_ms: Option<u64>,
        ttft_ms: Option<u64>,
        context_window: Option<u64>,
        note: Option<&str>,
    ) -> MetricRow {
        let mut row = MetricRow {
            at: crate::cells::now_local(),
            kind: kind.to_string(),
            cell_id: cell_id.to_string(),
            session_id: session_id.to_string(),
            model: model.map(|s| s.to_string()),
            wall_ms,
            ttft_ms,
            gen_ms,
            usage: None,
            context_window,
            tokens_per_second: None,
            speed_estimated: false,
            context_used_tokens: None,
            context_used_pct: None,
            note: note.map(|s| s.to_string()),
        };
        if let Some(u) = usage {
            let (tps, est) = u.output_tps(gen_ms, wall_ms);
            let used = u.billed_input();
            row.tokens_per_second = tps;
            row.speed_estimated = est;
            row.context_used_tokens = Some(used);
            row.context_used_pct = context_window
                .filter(|w| *w > 0)
                .map(|w| used as f32 / w as f32 * 100.0);
            row.usage = Some(u);
        }
        row
    }
}

pub fn metrics_path(data_dir: &Path) -> PathBuf {
    data_dir.join("metrics.jsonl")
}

pub fn append_row(data_dir: &Path, row: &MetricRow) -> Result<(), String> {
    let path = metrics_path(data_dir);
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("не создать {}: {e}", parent.display()))?;
    }
    let line = serde_json::to_string(row).map_err(|e| e.to_string())?;
    use std::io::Write;
    let mut file = fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(&path)
        .map_err(|e| format!("не открыть {}: {e}", path.display()))?;
    writeln!(file, "{line}").map_err(|e| format!("не записать {}: {e}", path.display()))
}

/// Прочитать metrics.jsonl; битые/оборванные строки пропускаются (fail-open, UI не падает).
pub fn read_rows(data_dir: &Path) -> Vec<MetricRow> {
    let text = fs::read_to_string(metrics_path(data_dir)).unwrap_or_default();
    text.lines()
        .filter_map(|line| {
            let line = line.trim();
            if line.is_empty() {
                None
            } else {
                serde_json::from_str::<MetricRow>(line).ok()
            }
        })
        .collect()
}

/// Сумма за сессию (только строки с usage; время — по всем строкам).
#[derive(Clone, Debug, Default)]
pub struct SessionTotals {
    pub calls: usize,
    pub calls_with_usage: usize,
    pub input_tokens: u64,
    pub output_tokens: u64,
    pub cache_read_tokens: u64,
    pub cache_write_tokens: u64,
    pub reasoning_tokens: u64,
    pub billed_input: u64,
    pub wall_ms: u64,
}

pub fn session_totals(rows: &[MetricRow], session_id: &str) -> SessionTotals {
    let mut t = SessionTotals::default();
    for row in rows.iter().filter(|r| r.session_id == session_id) {
        t.calls += 1;
        t.wall_ms += row.wall_ms.unwrap_or(0);
        if let Some(u) = &row.usage {
            t.calls_with_usage += 1;
            t.input_tokens += u.input_tokens;
            t.output_tokens += u.output_tokens;
            t.cache_read_tokens += u.cache_read_tokens.unwrap_or(0);
            t.cache_write_tokens += u.cache_write_tokens.unwrap_or(0);
            t.reasoning_tokens += u.reasoning_tokens.unwrap_or(0);
            t.billed_input += u.billed_input();
        }
    }
    t
}

// ---------- форматирование и пороги (UI) ----------

/// 1234 → «1.2k», 1_200_000 → «1.2M», <1000 → как есть. None → «—».
pub fn fmt_opt_tokens(v: Option<u64>) -> String {
    match v {
        None => "—".to_string(),
        Some(n) => fmt_tokens(n),
    }
}

pub fn fmt_tokens(n: u64) -> String {
    if n >= 1_000_000 {
        format!("{:.1}M", n as f64 / 1_000_000.0)
    } else if n >= 1_000 {
        format!("{:.1}k", n as f64 / 1_000.0)
    } else {
        n.to_string()
    }
}

/// Процент: None → «—»; <1% → 2 знака (0.03%), иначе целое (34%).
pub fn fmt_pct(v: Option<f32>) -> String {
    match v {
        None => "—".to_string(),
        Some(p) if p == 0.0 => "0%".to_string(),
        Some(p) if p < 1.0 => format!("{p:.2}%"),
        Some(p) => format!("{p:.0}%"),
    }
}

/// tok/s: None → «—»; оценка по wall_ms → префикс «≈».
pub fn fmt_tps(tps: Option<f32>, estimated: bool) -> String {
    match tps {
        None => "—".to_string(),
        Some(v) => {
            if estimated {
                format!("≈{v:.0} tok/s")
            } else {
                format!("{v:.0} tok/s")
            }
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Pressure {
    Normal,
    Warning,
    Danger,
}

/// Порог давления контекста (DSH): 80% — жёлтый, 95% — красный.
pub fn context_pressure(pct: f32) -> Pressure {
    if pct >= 95.0 {
        Pressure::Danger
    } else if pct >= 80.0 {
        Pressure::Warning
    } else {
        Pressure::Normal
    }
}

/// D-85: пустая строка датчиков — «—», не нули.
pub const NO_DATA_LINE: &str = "↑ — · ↓ — · кэш — · ctx — · tok/s —";

/// D-85: последняя запись с usage (строки с `usage:null` пропускаются; если usage-записи
/// нет — None). Порядок — как в metrics.jsonl (последняя в файле = самая свежая).
pub fn latest_with_usage(rows: &[MetricRow]) -> Option<&MetricRow> {
    rows.iter().rev().find(|r| r.usage.is_some())
}

/// D-85: датчики для композера — live usage (если поток уже дал usage), иначе последняя
/// запись с usage; без данных — `NO_DATA_LINE`. `estimated` — tok/s по wall (≈).
#[derive(Clone, Debug, PartialEq)]
pub struct ComposerMeters {
    pub line: String,
    pub estimated: bool,
    /// "live" | "last" | "none"
    pub source: &'static str,
}

/// `live_elapsed_s` — wall-время live-прогона (если `live.seconds` ещё нет): используется
/// только для оценки tok/s (≈); сами токены — только из usage-события потока (не фейкуем).
pub fn composer_meters(
    rows: &[MetricRow],
    live: Option<&crate::stream::LiveRun>,
    live_elapsed_s: Option<f64>,
) -> ComposerMeters {
    if let Some(live) = live {
        if let Some(usage) = &live.usage {
            let wall_s = live.seconds.or(live_elapsed_s);
            let wall_ms = wall_s.map(|s| (s.max(0.0) * 1000.0) as u64);
            let row = MetricRow::build(
                "live",
                "",
                "",
                live.model.as_deref(),
                Some(usage.clone()),
                wall_ms,
                None,
                live.ttft_ms,
                live.context_window,
                None,
            );
            return ComposerMeters {
                line: compact_line(&row),
                estimated: row.speed_estimated,
                source: "live",
            };
        }
    }
    if let Some(row) = latest_with_usage(rows) {
        return ComposerMeters {
            line: compact_line(row),
            estimated: row.speed_estimated,
            source: "last",
        };
    }
    ComposerMeters {
        line: NO_DATA_LINE.to_string(),
        estimated: false,
        source: "none",
    }
}

/// Компактная строка шкалы: `↑ 273 · ↓ 45 · кэш 0% · ctx 0.03% · ≈21 tok/s`.
pub fn compact_line(row: &MetricRow) -> String {
    let up = fmt_opt_tokens(row.usage.as_ref().map(|u| u.input_tokens));
    let down = fmt_opt_tokens(row.usage.as_ref().map(|u| u.output_tokens));
    let cache = fmt_pct(row.usage.as_ref().and_then(|u| u.cache_hit_rate()).map(|r| r * 100.0));
    let ctx = fmt_pct(row.context_used_pct);
    let tps = if row.tokens_per_second.is_none() {
        "tok/s —".to_string()
    } else {
        fmt_tps(row.tokens_per_second, row.speed_estimated)
    };
    format!("↑ {up} · ↓ {down} · кэш {cache} · ctx {ctx} · {tps}")
}

// ---------------------------------------------------------------------------
// T-510: transcript-only per-message timing summary.
// Pure display data: never sent to the model/context. First call of a session
// is the cold start and is excluded from averages; errored/aborted rows are
// skipped. See docs/TRANSCRIPT-TIMING-T510.md.
// ---------------------------------------------------------------------------

#[derive(Clone, Debug, Default)]
pub struct TranscriptTimingSummary {
    /// Session rows seen (before exclusions).
    pub calls: usize,
    pub avg_ttft_ms: Option<f64>,
    pub avg_wall_ms: Option<f64>,
    pub avg_tps: Option<f64>,
    /// 1 when the first session call was excluded as cold start.
    pub excluded_cold_start: usize,
    pub excluded_errored: usize,
    /// Rows that survived exclusions and fed the averages.
    pub timed: usize,
}

fn note_is_error(note: &Option<String>) -> bool {
    let Some(note) = note else { return false };
    let n = note.to_lowercase();
    ["error", "abort", "fail", "ошибк"].iter().any(|k| n.contains(k))
}

/// Summarize timing for one session. Rows are expected in append order; the
/// FIRST row of the session is treated as cold start and excluded.
pub fn transcript_timing_summary(rows: &[MetricRow], session_id: &str) -> TranscriptTimingSummary {
    let mut summary = TranscriptTimingSummary::default();
    let mut ttft_sum = 0f64;
    let mut ttft_n = 0usize;
    let mut wall_sum = 0f64;
    let mut wall_n = 0usize;
    let mut tps_sum = 0f64;
    let mut tps_n = 0usize;
    let mut timed = 0usize;
    for (index, row) in rows.iter().enumerate() {
        if row.session_id != session_id {
            continue;
        }
        // Only rows that carry timing data count as calls at all.
        if row.wall_ms.is_none() && row.ttft_ms.is_none() && row.tokens_per_second.is_none() {
            continue;
        }
        summary.calls += 1;
        let is_first_of_session = rows[..index]
            .iter()
            .all(|r| r.session_id != session_id
                || (r.wall_ms.is_none() && r.ttft_ms.is_none() && r.tokens_per_second.is_none()));
        if is_first_of_session {
            summary.excluded_cold_start += 1;
            continue;
        }
        let wall = row.wall_ms.filter(|w| *w > 0);
        let tps = row.tokens_per_second.filter(|t| t.is_finite() && *t > 0.0);
        if note_is_error(&row.note) || (wall.is_none() && tps.is_none()) {
            summary.excluded_errored += 1;
            continue;
        }
        if let Some(w) = wall {
            wall_sum += w as f64;
            wall_n += 1;
        }
        if let Some(t) = row.ttft_ms.filter(|t| *t > 0) {
            ttft_sum += t as f64;
            ttft_n += 1;
        }
        if let Some(t) = tps {
            tps_sum += t as f64;
            tps_n += 1;
        }
        timed += 1;
    }
    summary.timed = timed;
    if timed > 0 {
        summary.avg_wall_ms = (wall_n > 0).then(|| wall_sum / wall_n as f64);
        summary.avg_tps = (tps_n > 0).then(|| tps_sum / tps_n as f64);
        summary.avg_ttft_ms = (ttft_n > 0).then(|| ttft_sum / ttft_n as f64);
    }
    summary
}

/// Plain one-line footer for the transcript UI (data-only, no markup).
pub fn transcript_timing_line(s: &TranscriptTimingSummary) -> String {
    if s.timed == 0 {
        if s.excluded_cold_start > 0 {
            return format!(
                "тайминги: {} вызов(ов), холодный старт исключён, измеримых нет",
                s.calls
            );
        }
        return "тайминги: нет данных".to_string();
    }
    let mut parts = vec![format!("{} вызов(ов)", s.calls)];
    if s.excluded_cold_start > 0 {
        parts.push("холодный старт исключён".to_string());
    }
    if s.excluded_errored > 0 {
        parts.push(format!("ошибочных пропущено: {}", s.excluded_errored));
    }
    if let Some(ttft) = s.avg_ttft_ms {
        parts.push(format!("ttft ~{:.0} мс", ttft));
    }
    if let Some(wall) = s.avg_wall_ms {
        parts.push(format!("wall ~{:.0} мс", wall));
    }
    if let Some(tps) = s.avg_tps {
        parts.push(format!("~{:.1} tok/s", tps));
    }
    format!("тайминги: {}", parts.join(" · "))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn openai_like_subtracts_cache_and_keeps_reasoning_in_output() {
        // фактический usage vision-пробы 15.12: 273/45/318, cached 0, reasoning 42
        let u = TokenUsage::from_openai_like(273, 45, Some(318), Some(0), Some(42));
        assert_eq!(u.input_tokens, 273);
        assert_eq!(u.cache_read_tokens, Some(0));
        assert_eq!(u.output_tokens, 45);
        assert_eq!(u.reasoning_tokens, Some(42));
        assert_eq!(u.billed_input(), 273);
        assert_eq!(u.total(), 318);
        assert_eq!(u.total_tokens, Some(318), "reasoning не прибавляется к total");
        assert_eq!(u.cache_hit_rate(), Some(0.0));
        // с кэшем
        let v = TokenUsage::from_openai_like(1000, 100, Some(1100), Some(800), Some(30));
        assert_eq!(v.input_tokens, 200);
        assert_eq!(v.cache_read_tokens, Some(800));
        assert_eq!(v.billed_input(), 1000);
        assert!((v.cache_hit_rate().unwrap() - 0.8).abs() < 1e-6);
        assert_eq!(v.output_tokens, 100);
        // cached > prompt — не уходит в минус
        let w = TokenUsage::from_openai_like(10, 5, None, Some(50), None);
        assert_eq!(w.input_tokens, 0);
    }

    #[test]
    fn deepseek_hit_miss_semantics() {
        let u = TokenUsage::from_deepseek(800, 200, 100, Some(1100), Some(60));
        assert_eq!(u.input_tokens, 200);
        assert_eq!(u.cache_read_tokens, Some(800));
        assert_eq!(u.billed_input(), 1000, "prompt = hit + miss");
        assert_eq!(u.cache_hit_rate(), Some(0.8));
        assert_eq!(u.total(), 1100);
        assert_eq!(u.reasoning_tokens, Some(60));
        assert_eq!(u.output_tokens, 100);
    }

    #[test]
    fn anthropic_fields_and_billed() {
        let u = TokenUsage::from_anthropic(200, Some(800), Some(50), 100);
        assert_eq!(u.billed_input(), 1050, "input + cache_read + cache_write");
        assert_eq!(u.cache_write_tokens, Some(50));
        assert_eq!(u.cache_read_tokens, Some(800));
        assert!((u.cache_hit_rate().unwrap() - 800.0 / 1050.0).abs() < 1e-6);
        assert_eq!(u.total(), 1150);
    }

    #[test]
    fn unknown_usage_is_none_not_zero() {
        let row = MetricRow::build("room", "main", "s1", Some("deepseek-v4.1-flash"), None, Some(32900), None, None, None, Some("usage комнаты — task-25"));
        assert!(row.usage.is_none());
        assert_eq!(row.tokens_per_second, None);
        assert_eq!(row.context_used_pct, None);
        let line = compact_line(&row);
        assert!(line.contains("↑ —"), "{line}");
        assert!(line.contains("кэш —"), "{line}");
        assert!(line.contains("ctx —"), "{line}");
        assert!(line.contains("tok/s —"), "{line}");
        assert!(!line.contains("↑ 0"), "не должно быть нулей вместо —: {line}");
    }

    #[test]
    fn tps_estimated_vs_exact() {
        let u = TokenUsage::from_openai_like(273, 45, Some(318), Some(0), Some(42));
        let (tps, est) = u.output_tps(None, Some(2100));
        assert!(est, "без gen_ms — оценка по wall");
        assert!((tps.unwrap() - 45.0 * 1000.0 / 2100.0).abs() < 0.01);
        let (tps2, est2) = u.output_tps(Some(1000), Some(2100));
        assert!(!est2, "gen_ms — точно");
        assert!((tps2.unwrap() - 45.0).abs() < 1e-6);
        assert_eq!(u.output_tps(None, None), (None, false));
        let zero = TokenUsage::default();
        assert_eq!(zero.output_tps(Some(100), Some(200)), (None, false));
        assert_eq!(fmt_tps(Some(21.43), true), "≈21 tok/s");
        assert_eq!(fmt_tps(Some(45.0), false), "45 tok/s");
        assert_eq!(fmt_tps(None, false), "—");
    }

    #[test]
    fn context_pct_and_thresholds() {
        let u = TokenUsage::from_openai_like(500_000, 100, None, Some(0), None);
        let row = MetricRow::build("vision", "main", "s1", Some("deepseek-v4.1-flash-1214"), Some(u), Some(2100), None, None, Some(1_000_000), None);
        let pct = row.context_used_pct.unwrap();
        assert!((pct - 50.0).abs() < 1e-4);
        assert_eq!(context_pressure(pct), Pressure::Normal);
        assert_eq!(context_pressure(80.0), Pressure::Warning);
        assert_eq!(context_pressure(94.99), Pressure::Warning);
        assert_eq!(context_pressure(95.0), Pressure::Danger);
        // без окна — «—», не 0
        let row2 = MetricRow::build("vision", "main", "s1", Some("qwen3.8-max"), Some(TokenUsage::from_openai_like(10, 5, None, None, None)), Some(1000), None, None, None, None);
        assert_eq!(row2.context_used_pct, None);
        assert_eq!(fmt_pct(row2.context_used_pct), "—");
        assert_eq!(row.context_window, Some(1_000_000));
        assert_eq!(row.context_used_tokens, Some(500_000));
    }

    #[test]
    fn compact_line_real_vision_fixture() {
        let u = TokenUsage::from_openai_like(273, 45, Some(318), Some(0), Some(42));
        let row = MetricRow::build("vision", "main", "s1", Some("deepseek-v4.1-flash-1214"), Some(u), Some(2100), None, None, Some(1_000_000), None);
        let line = compact_line(&row);
        assert_eq!(line, "↑ 273 · ↓ 45 · кэш 0% · ctx 0.03% · ≈21 tok/s");
    }

    #[test]
    fn session_totals_sum_only_known_usage() {
        let u1 = TokenUsage::from_openai_like(273, 45, Some(318), Some(0), Some(42));
        let u2 = TokenUsage::from_openai_like(1000, 100, Some(1100), Some(800), Some(30));
        let rows = vec![
            MetricRow::build("vision", "main", "s1", None, Some(u1), Some(2100), None, None, Some(1_000_000), None),
            MetricRow::build("room", "main", "s1", None, None, Some(32900), None, None, None, None),
            MetricRow::build("vision", "main", "s2", None, Some(u2), Some(1500), None, None, Some(1_000_000), None),
        ];
        let t = session_totals(&rows, "s1");
        assert_eq!(t.calls, 2);
        assert_eq!(t.calls_with_usage, 1);
        assert_eq!(t.input_tokens, 273);
        assert_eq!(t.output_tokens, 45);
        assert_eq!(t.cache_read_tokens, 0);
        assert_eq!(t.billed_input, 273);
        assert_eq!(t.wall_ms, 2100 + 32900);
    }

    #[test]
    fn formatting_helpers() {
        assert_eq!(fmt_tokens(999), "999");
        assert_eq!(fmt_tokens(1234), "1.2k");
        assert_eq!(fmt_tokens(1_200_000), "1.2M");
        assert_eq!(fmt_opt_tokens(None), "—");
        assert_eq!(fmt_pct(None), "—");
        assert_eq!(fmt_pct(Some(0.0273)), "0.03%");
        assert_eq!(fmt_pct(Some(34.4)), "34%");
        assert_eq!(fmt_pct(Some(0.0)), "0%");
    }

    #[test]
    fn latest_with_usage_skips_null_usage_and_uses_latest_usage_row() {
        let usage = TokenUsage {
            input_tokens: 826,
            output_tokens: 75,
            total_tokens: Some(901),
            cache_read_tokens: Some(0),
            ..Default::default()
        };
        let row_usage = MetricRow::build(
            "room", "main", "main-default", Some("deepseek-v4.1-flash"), Some(usage),
            Some(22500), None, None, Some(1_000_000), None,
        );
        let mut row_null = MetricRow::build(
            "room", "main", "main-default", Some("deepseek-v4.1-flash"), None,
            Some(25000), None, None, None, None,
        );
        row_null.at = "2026-12-15T16:10:00".to_string();
        // последняя запись — usage:null; её не выбираем
        let rows = vec![row_usage, row_null];
        let picked = latest_with_usage(&rows).expect("usage-запись есть");
        assert!(picked.usage.is_some());
        assert_eq!(picked.usage.as_ref().unwrap().input_tokens, 826);
        let m = composer_meters(&rows, None, None);
        assert_eq!(m.source, "last");
        assert!(m.line.contains("↑ 826"), "{}", m.line);
        assert!(m.line.contains("↓ 75"), "{}", m.line);
        assert!(m.line.contains("≈3 tok/s"), "{}", m.line);
        assert!(m.line.contains("ctx 0.08%"), "{}", m.line);
        assert!(m.estimated);
        assert!(!m.line.contains("↑ —"));
        // только null-записи → «—», не 0
        let nulls = vec![MetricRow::build("room", "main", "s", None, None, Some(1000), None, None, None, None)];
        assert!(latest_with_usage(&nulls).is_none());
        assert_eq!(composer_meters(&nulls, None, None).line, NO_DATA_LINE);
        assert_eq!(composer_meters(&[], None, None).line, NO_DATA_LINE);
    }

    #[test]
    fn composer_meters_prefers_live_usage_and_marks_estimated_tps() {
        use crate::stream::{apply_event, LiveRun};
        let mut live = LiveRun::default();
        apply_event(&mut live, &serde_json::json!({"type":"usage","call":1,"context_window":1000,"usage":{
            "input_tokens":100,"output_tokens":50,"total_tokens":170,
            "cache_read_tokens":20,"cache_write_tokens":null,"reasoning_tokens":5,"estimated":false
        }}));
        live.seconds = Some(10.0);
        let usage = TokenUsage { input_tokens: 100, output_tokens: 50, total_tokens: Some(170), cache_read_tokens: Some(20), ..Default::default() };
        let row = MetricRow::build("room", "main", "s", None, Some(usage), Some(30000), None, None, None, None);
        let m = composer_meters(std::slice::from_ref(&row), Some(&live), None);
        assert_eq!(m.source, "live", "live usage приоритетнее metrics");
        assert!(m.line.contains("↑ 100"), "{}", m.line);
        assert!(m.line.contains("↓ 50"), "{}", m.line);
        assert!(m.line.contains("кэш 17%"), "{}", m.line); // 20 / 120
        assert!(m.line.contains("ctx 12%"), "{}", m.line); // 120 / 1000
        // wall 10 s, output 50 → 5 tok/s, оценка по wall (gen_ms нет)
        assert!(m.line.contains("≈5 tok/s"), "{}", m.line);
        assert!(m.estimated);
        // live без usage → fallback на usage-запись metrics
        let mut live_no_usage = LiveRun::default();
        apply_event(&mut live_no_usage, &serde_json::json!({"type":"run_start","id":"T"}));
        let fallback = composer_meters(std::slice::from_ref(&row), Some(&live_no_usage), None);
        assert_eq!(fallback.source, "last");
        // live usage без seconds → elapsed как wall-оценка (≈), токены — из usage
        live.seconds = None;
        let elapsed = composer_meters(&[], Some(&live), Some(5.0));
        assert!(elapsed.line.contains("≈10 tok/s"), "{}", elapsed.line);
        assert!(elapsed.estimated && elapsed.source == "live");
        // без elapsed и seconds → tps —, но токены/ctx показываются
        let no_wall = composer_meters(&[], Some(&live), None);
        assert!(no_wall.line.contains("↑ 100") && no_wall.line.contains("tok/s —"), "{}", no_wall.line);
    }

    mod t510_timing_tests {
        use super::*;

        fn row(session: &str, wall: Option<u64>, ttft: Option<u64>, tps: Option<f32>, note: Option<&str>) -> MetricRow {
            MetricRow {
                at: "2026-12-20T10:00:00".to_string(),
                kind: "room".to_string(),
                cell_id: String::new(),
                session_id: session.to_string(),
                model: None,
                wall_ms: wall,
                ttft_ms: ttft,
                gen_ms: None,
                usage: None,
                context_window: None,
                tokens_per_second: tps,
                speed_estimated: false,
                context_used_tokens: None,
                context_used_pct: None,
                note: note.map(|s| s.to_string()),
            }
        }

        #[test]
        fn excludes_cold_start_and_errored_rows() {
            let rows = vec![
                row("s1", Some(60000), Some(5000), Some(10.0), None), // cold start
                row("s1", Some(1000), Some(100), Some(20.0), None),
                row("s1", Some(3000), Some(300), Some(30.0), Some("error: boom")),
                row("s1", Some(2000), Some(200), Some(40.0), None),
                row("s2", Some(9999), Some(999), Some(99.0), None), // other session
            ];
            let s = transcript_timing_summary(&rows, "s1");
            assert_eq!(s.calls, 4);
            assert_eq!(s.excluded_cold_start, 1);
            assert_eq!(s.excluded_errored, 1);
            assert_eq!(s.timed, 2);
            assert_eq!(s.avg_wall_ms, Some(1500.0));
            assert_eq!(s.avg_ttft_ms, Some(150.0));
            assert_eq!(s.avg_tps, Some(30.0));
        }

        #[test]
        fn empty_and_single_cold_start() {
            assert_eq!(transcript_timing_summary(&[], "s").timed, 0);
            let rows = vec![row("s", Some(1000), Some(100), Some(10.0), None)];
            let s = transcript_timing_summary(&rows, "s");
            assert_eq!(s.calls, 1);
            assert_eq!(s.excluded_cold_start, 1);
            assert_eq!(s.timed, 0);
            assert_eq!(s.avg_wall_ms, None);
        }

        #[test]
        fn line_is_plain_and_shows_exclusions() {
            let rows = vec![
                row("s", Some(60000), Some(5000), Some(10.0), None),
                row("s", Some(1000), Some(100), Some(20.0), None),
            ];
            let s = transcript_timing_summary(&rows, "s");
            let line = transcript_timing_line(&s);
            assert!(line.contains("холодный старт исключён"), "{line}");
            assert!(line.contains("wall ~1000 мс"), "{line}");
            assert!(line.contains("~20.0 tok/s"), "{line}");
            assert!(!line.contains('<') && !line.contains('>'), "{line}");
            assert!(transcript_timing_line(&TranscriptTimingSummary::default()).contains("нет данных"));
        }
    }

}
