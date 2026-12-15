//! D-98: типографика и масштаб текста.
//!
//! Роли (базовые logical px при 100%): title 20, section/panel 16, body/chat 16,
//! nav/tabs/buttons 14–15, meta/status 13, small 13, mono 14. `px()` применяет
//! выбранный владельцем масштаб 100/115/130/150% ко всем явным размерам и
//! базовым стилям egui; значения хранятся в настройках (`text_scale`).

use std::sync::atomic::{AtomicU32, Ordering};

use egui::{FontFamily, FontId, TextStyle};

pub const TITLE: f32 = 20.0;
pub const SECTION: f32 = 16.0;
pub const BODY: f32 = 16.0;
pub const NAV: f32 = 14.0;
pub const BUTTON: f32 = 15.0;
pub const META: f32 = 13.0;
pub const SMALL: f32 = 13.0;
pub const MONO: f32 = 14.0;

static SCALE_PCT: AtomicU32 = AtomicU32::new(100);

pub fn set_scale_percent(pct: u32) {
    SCALE_PCT.store(pct.clamp(100, 150), Ordering::Relaxed);
}

pub fn scale_percent() -> u32 {
    SCALE_PCT.load(Ordering::Relaxed)
}

pub fn scale() -> f32 {
    scale_percent() as f32 / 100.0
}

/// Базовый размер роли. Масштаб 100/115/130/150% применяется через
/// `Context::set_zoom_factor` — текст и элементы масштабируются вместе, поэтому
/// композер/сайдбар/шапка не перекрываются на 130/150%.
pub fn px(base: f32) -> f32 {
    base
}

/// Применить масштаб к базовым стилям egui (Body/Button/Heading/Small/Monospace)
/// и минимальным hit-target'ам. Вызывается каждый кадр перед отрисовкой.
pub fn apply(ctx: &egui::Context) {
    ctx.set_zoom_factor(scale());
    ctx.all_styles_mut(|style| {
        style
            .text_styles
            .insert(TextStyle::Heading, FontId::new(px(TITLE), FontFamily::Proportional));
        style
            .text_styles
            .insert(TextStyle::Body, FontId::new(px(BODY), FontFamily::Proportional));
        style
            .text_styles
            .insert(TextStyle::Button, FontId::new(px(BUTTON), FontFamily::Proportional));
        style
            .text_styles
            .insert(TextStyle::Small, FontId::new(px(SMALL), FontFamily::Proportional));
        style
            .text_styles
            .insert(TextStyle::Monospace, FontId::new(px(MONO), FontFamily::Monospace));
        style.spacing.interact_size = egui::vec2(40.0, 36.0_f32.max(px(36.0)));
        style.spacing.button_padding = egui::vec2(px(10.0), px(7.0));
    });
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn text_scale_clamps_and_scales_tokens() {
        set_scale_percent(100);
        assert_eq!(scale_percent(), 100);
        assert!((px(BODY) - 16.0).abs() < 0.01);
        assert!((scale() - 1.0).abs() < 0.001);
        set_scale_percent(130);
        assert_eq!(scale_percent(), 130);
        assert!((scale() - 1.3).abs() < 0.001);
        assert!((px(BODY) - 16.0).abs() < 0.01, "px — базовый токен; масштаб через zoom");
        set_scale_percent(150);
        assert!((scale() - 1.5).abs() < 0.001);
        set_scale_percent(200);
        assert_eq!(scale_percent(), 150, "clamp до 150");
        set_scale_percent(50);
        assert_eq!(scale_percent(), 100, "clamp до 100");
        set_scale_percent(100);
    }

    #[test]
    fn settings_text_scale_defaults_to_100_and_roundtrips() {
        use crate::cells::Settings;
        let old: Settings = serde_json::from_str("{}").unwrap();
        assert_eq!(old.text_scale, 100, "старые state без text_scale → 100");
        let mut s = old.clone();
        s.text_scale = 130;
        let json = serde_json::to_string(&s).unwrap();
        let back: Settings = serde_json::from_str(&json).unwrap();
        assert_eq!(back.text_scale, 130);
    }
}
