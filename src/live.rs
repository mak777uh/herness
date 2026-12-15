//! Живые состояния задач (task-38, D-57 / DESIGN-SYSTEM.md §«Живые состояния задач»):
//! логика анимации/иконок/таймера без egui — её проверяют unit-тесты.
//! Спиннер: кольцо 12 px, дуга primary #F9FAFB (НЕ синяя), ~1.1 с/оборот, только
//! active + visible + не reduced-motion; completed — зелёная галочка #4ED17E + «Готово».

/// Период оборота спиннера, мс (D-57: ~1.1 с).
pub const SPINNER_MS: u64 = 1100;
/// Внешний диаметр спиннера, логические px (D-57: 10–12 px).
pub const SPINNER_SIZE: f32 = 12.0;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum StatusKind {
    Active,
    Done,
    Pending,
    Blocked,
}

/// Статус → вид значка/подписи. Неизвестные значения — нейтральные (pending).
pub fn status_kind(status: &str) -> StatusKind {
    match status {
        "in_progress" => StatusKind::Active,
        "completed" => StatusKind::Done,
        "blocked" => StatusKind::Blocked,
        _ => StatusKind::Pending,
    }
}

/// Подпись состояния (D-57: не только цвет — и иконка, и текст).
pub fn status_caption(status: &str) -> &'static str {
    match status {
        "in_progress" => "В работе",
        "completed" => "Готово",
        "blocked" => "Заблокировано",
        "pending" => "Ожидает",
        _ => "Ожидает",
    }
}

/// Крутить ли спиннер: только active И видимо И не reduced-motion.
/// `visible` — группа раскрыта, вкладка «Задачи» активна, окно не свёрнуто.
pub fn should_animate(status: &str, visible: bool, reduce_motion: bool) -> bool {
    status_kind(status) == StatusKind::Active && visible && !reduce_motion
}

/// Угол дуги спиннера, радианы [0, 2π): один оборот за SPINNER_MS (~1.1 с).
pub fn spinner_angle(elapsed_ms: u64) -> f32 {
    let phase = (elapsed_ms % SPINNER_MS) as f32 / SPINNER_MS as f32;
    phase * std::f32::consts::TAU
}

/// Длительность в формате m:ss (или h:mm:ss для ≥1 ч); отрицательное → "0:00".
pub fn format_duration(secs: i64) -> String {
    let s = secs.max(0);
    let (h, m, sec) = (s / 3600, (s % 3600) / 60, s % 60);
    if h > 0 {
        format!("{h}:{m:02}:{sec:02}")
    } else {
        format!("{m}:{sec:02}")
    }
}

/// Таймер работы для in_progress: от claimed_at до now (локальное ISO "YYYY-MM-DDTHH:MM:SS").
/// Нет/битая дата → None (в UI «—», не выдумываем 0:00). Формат m:ss / h:mm:ss.
pub fn work_timer(claimed_at: Option<&str>, now_iso: &str) -> Option<String> {
    let claimed = claimed_at?;
    let start = chrono::NaiveDateTime::parse_from_str(claimed.trim(), "%Y-%m-%dT%H:%M:%S").ok()?;
    let now = chrono::NaiveDateTime::parse_from_str(now_iso.trim(), "%Y-%m-%dT%H:%M:%S")
        .unwrap_or_else(|_| chrono::Local::now().naive_local());
    Some(format_duration((now - start).num_seconds()))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn spinner_only_active_visible_not_reduced() {
        assert!(should_animate("in_progress", true, false));
        assert!(!should_animate("in_progress", true, true), "reduced-motion → статичный значок");
        assert!(!should_animate("in_progress", false, false), "не видимо → не крутим");
        assert!(!should_animate("completed", true, false), "completed не крутится");
        assert!(!should_animate("pending", true, false));
        assert!(!should_animate("blocked", true, false));
        assert!(!should_animate("", true, false));
    }

    #[test]
    fn spinner_period_is_about_one_second_one_turn() {
        assert_eq!(SPINNER_MS, 1100);
        assert!((10.0..=12.0).contains(&SPINNER_SIZE));
        assert!((spinner_angle(0) - 0.0).abs() < 1e-6);
        let half = spinner_angle(550);
        assert!((half - std::f32::consts::PI).abs() < 1e-4, "половина периода = π");
        let full = spinner_angle(1100);
        assert!(full < 1e-4 || (std::f32::consts::TAU - full) < 1e-4, "полный период = 2π (mod)");
        let q = spinner_angle(275);
        assert!((q - std::f32::consts::FRAC_PI_2).abs() < 1e-4);
        assert!(spinner_angle(10) < spinner_angle(300), "монотонно в пределах оборота");
        assert!((spinner_angle(1100 + 275) - q).abs() < 1e-4, "периодичность");
    }

    #[test]
    fn timer_formats_and_handles_missing() {
        assert_eq!(format_duration(0), "0:00");
        assert_eq!(format_duration(137), "2:17");
        assert_eq!(format_duration(59), "0:59");
        assert_eq!(format_duration(3661), "1:01:01");
        assert_eq!(format_duration(-5), "0:00");
        assert_eq!(
            work_timer(None, "2026-12-15T13:30:00"),
            None,
            "нет claimed_at → «—», не 0:00"
        );
        assert_eq!(work_timer(Some("bad-date"), "2026-12-15T13:30:00"), None);
        assert_eq!(
            work_timer(Some("2026-12-15T13:27:43"), "2026-12-15T13:30:00"),
            Some("2:17".to_string())
        );
        assert_eq!(
            work_timer(Some("2026-12-15T12:30:00"), "2026-12-15T13:30:00"),
            Some("1:00:00".to_string())
        );
    }

    #[test]
    fn captions_carry_status_without_color() {
        assert_eq!(status_kind("in_progress"), StatusKind::Active);
        assert_eq!(status_kind("completed"), StatusKind::Done);
        assert_eq!(status_kind("pending"), StatusKind::Pending);
        assert_eq!(status_kind("blocked"), StatusKind::Blocked);
        assert_eq!(status_kind("что-то"), StatusKind::Pending);
        assert_eq!(status_caption("in_progress"), "В работе");
        assert_eq!(status_caption("completed"), "Готово");
        assert_eq!(status_caption("pending"), "Ожидает");
        assert_eq!(status_caption("blocked"), "Заблокировано");
    }
}
