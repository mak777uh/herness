//! Таймер/расписание (E-006): модель и расчёт срабатываний.

use serde::{Deserialize, Serialize};
use std::time::{SystemTime, UNIX_EPOCH};

pub fn now_secs() -> f64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or(0.0)
}

fn default_true() -> bool {
    true
}

#[derive(Clone, Debug, Serialize, Deserialize, PartialEq)]
pub enum Repeat {
    Once,
    EveryMinutes(u64),
    Daily { hour: u32, minute: u32 },
}

impl Repeat {
    pub fn label(&self, next_run_at: f64) -> String {
        match self {
            Repeat::Once => format!("разово, {}", format_time(next_run_at)),
            Repeat::EveryMinutes(m) => format!("каждые {m} мин"),
            Repeat::Daily { hour, minute } => format!("ежедневно {hour:02}:{minute:02}"),
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ScheduleItem {
    pub id: String,
    #[serde(default)]
    pub title: String,
    pub task: String,
    pub cell_id: String,
    #[serde(default)]
    pub session_id: Option<String>,
    pub repeat: Repeat,
    pub next_run_at: f64,
    #[serde(default = "default_true")]
    pub enabled: bool,
    #[serde(default)]
    pub created_at: String,
    #[serde(default)]
    pub last_run_at: Option<f64>,
    #[serde(default)]
    pub runs: u32,
}

pub fn format_time(ts: f64) -> String {
    use chrono::TimeZone;
    match chrono::Local.timestamp_opt(ts as i64, 0).single() {
        Some(dt) => dt.format("%d.%m %H:%M:%S").to_string(),
        None => format!("{ts:.0}"),
    }
}

fn next_daily(hour: u32, minute: u32, from: f64) -> f64 {
    use chrono::{Duration, Local, NaiveTime, TimeZone};
    let now = Local
        .timestamp_opt(from as i64, 0)
        .single()
        .unwrap_or_else(Local::now);
    let time = NaiveTime::from_hms_opt(hour.min(23), minute.min(59), 0).unwrap_or(NaiveTime::MIN);
    let mut cand = now.date_naive().and_time(time);
    let mut ts = Local
        .from_local_datetime(&cand)
        .single()
        .map(|d| d.timestamp() as f64)
        .unwrap_or(from + 86400.0);
    if ts <= from {
        cand += Duration::days(1);
        ts = Local
            .from_local_datetime(&cand)
            .single()
            .map(|d| d.timestamp() as f64)
            .unwrap_or(from + 86400.0);
    }
    ts
}

/// Следующее срабатывание после `now` (None — больше не повторяется).
pub fn next_run(repeat: &Repeat, now: f64) -> Option<f64> {
    match repeat {
        Repeat::Once => None,
        Repeat::EveryMinutes(m) => {
            let step = (*m).max(1) as f64 * 60.0;
            let mut next = now + step;
            // шаг от текущего момента; при пропусках не копим догоняющие очереди
            while next < now {
                next += step;
            }
            Some(next)
        }
        Repeat::Daily { hour, minute } => Some(next_daily(*hour, *minute, now)),
    }
}

/// Разбор аргументов команды `/timer`:
///   `5m <задача>`              — разово через 5 минут;
///   `every 15m <задача>`       — каждые 15 минут;
///   `daily 09:30 <задача>`     — ежедневно в 09:30.
pub fn parse_timer(args: &str, now: f64) -> Result<(Repeat, f64, String), String> {
    let args = args.trim();
    if args.is_empty() {
        return Err("формат: /timer 5m <задача> | /timer every 15m <задача> | /timer daily 09:30 <задача>".to_string());
    }
    let (kind, rest) = match args.split_once(char::is_whitespace) {
        Some((a, b)) => (a.trim().to_lowercase(), b.trim()),
        None => ((args.to_lowercase()), ""),
    };
    let (repeat, next, task) = match kind.as_str() {
        "every" | "each" => {
            let (value, task) = rest
                .split_once(char::is_whitespace)
                .ok_or_else(|| "формат: /timer every <интервал> <задача>".to_string())?;
            let minutes = parse_interval_minutes(value)?;
            (Repeat::EveryMinutes(minutes), now + minutes as f64 * 60.0, task.trim().to_string())
        }
        "daily" | "day" => {
            let (value, task) = rest
                .split_once(char::is_whitespace)
                .ok_or_else(|| "формат: /timer daily HH:MM <задача>".to_string())?;
            let (hour, minute) = parse_hhmm(value)?;
            let repeat = Repeat::Daily { hour, minute };
            let next = next_daily(hour, minute, now);
            (repeat, next, task.trim().to_string())
        }
        _ => {
            let minutes = parse_interval_minutes(&kind)?;
            (Repeat::Once, now + minutes as f64 * 60.0, rest.trim().to_string())
        }
    };
    if task.is_empty() {
        return Err("нужна задача после интервала".to_string());
    }
    Ok((repeat, next, task))
}

fn parse_interval_minutes(token: &str) -> Result<u64, String> {
    let t = token.trim().to_lowercase();
    let (num, mult) = if let Some(v) = t.strip_suffix("min") {
        (v, 1.0)
    } else if let Some(v) = t.strip_suffix('m') {
        (v, 1.0)
    } else if let Some(v) = t.strip_suffix('h') {
        (v, 60.0)
    } else if let Some(v) = t.strip_suffix('s') {
        (v, 1.0 / 60.0)
    } else {
        (t.as_str(), 1.0)
    };
    let n: f64 = num
        .trim()
        .parse()
        .map_err(|_| format!("не понял интервал «{token}» (примеры: 5m, 1h, 30s)"))?;
    if n <= 0.0 {
        return Err("интервал должен быть положительным".to_string());
    }
    let minutes = (n * mult).round().max(1.0) as u64;
    Ok(minutes)
}

fn parse_hhmm(token: &str) -> Result<(u32, u32), String> {
    let (h, m) = token
        .trim()
        .split_once(':')
        .ok_or_else(|| format!("не понял время «{token}» (пример: 09:30)"))?;
    let hour: u32 = h.trim().parse().map_err(|_| format!("час «{h}» не число"))?;
    let minute: u32 = m.trim().parse().map_err(|_| format!("минуты «{m}» не число"))?;
    if hour > 23 || minute > 59 {
        return Err("время вне диапазона (00:00–23:59)".to_string());
    }
    Ok((hour, minute))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_once_every_daily() {
        let now = 1_800_000_000.0;
        let (r, n, task) = parse_timer("5m собрать отчёт", now).unwrap();
        assert_eq!(r, Repeat::Once);
        assert!((n - (now + 300.0)).abs() < 1.0);
        assert_eq!(task, "собрать отчёт");
        let (r, n, task) = parse_timer("every 15m проверить журнал", now).unwrap();
        assert_eq!(r, Repeat::EveryMinutes(15));
        assert!((n - (now + 900.0)).abs() < 1.0);
        assert_eq!(task, "проверить журнал");
        let (r, n, task) = parse_timer("daily 09:30 утренний отчёт", now).unwrap();
        assert_eq!(r, Repeat::Daily { hour: 9, minute: 30 });
        assert!(n > now);
        assert_eq!(task, "утренний отчёт");
        assert!(parse_timer("", now).is_err());
        assert!(parse_timer("every xx задача", now).is_err());
    }

    #[test]
    fn next_run_advances() {
        let now = 1_800_000_000.0;
        assert_eq!(next_run(&Repeat::Once, now), None);
        assert!((next_run(&Repeat::EveryMinutes(10), now).unwrap() - (now + 600.0)).abs() < 1.0);
        assert!(next_run(&Repeat::Daily { hour: 10, minute: 0 }, now).unwrap() > now);
    }
}
