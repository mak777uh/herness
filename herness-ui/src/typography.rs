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

/// T-168: semantic type tokens. The eight roles above are the complete base
/// scale; `px(role)` is applied under one global zoom factor (no double-scale).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum TypeRole {
    Title,
    Section,
    Body,
    Nav,
    Button,
    Meta,
    Small,
    Mono,
}

impl TypeRole {
    pub fn base_px(self) -> f32 {
        match self {
            TypeRole::Title => TITLE,
            TypeRole::Section => SECTION,
            TypeRole::Body => BODY,
            TypeRole::Nav => NAV,
            TypeRole::Button => BUTTON,
            TypeRole::Meta => META,
            TypeRole::Small => SMALL,
            TypeRole::Mono => MONO,
        }
    }
    pub fn name(self) -> &'static str {
        match self {
            TypeRole::Title => "title",
            TypeRole::Section => "section",
            TypeRole::Body => "body",
            TypeRole::Nav => "nav",
            TypeRole::Button => "button",
            TypeRole::Meta => "meta",
            TypeRole::Small => "small",
            TypeRole::Mono => "mono",
        }
    }
}

pub const TYPE_ROLES: [TypeRole; 8] = [
    TypeRole::Title,
    TypeRole::Section,
    TypeRole::Body,
    TypeRole::Nav,
    TypeRole::Button,
    TypeRole::Meta,
    TypeRole::Small,
    TypeRole::Mono,
];
pub const SCALE_STEPS: [u32; 4] = [100, 115, 130, 150];

static SCALE_PCT: AtomicU32 = AtomicU32::new(100);

pub fn set_scale_percent(pct: u32) {
    SCALE_PCT.store(normalize_scale(pct), Ordering::Relaxed);
}

pub fn scale_percent() -> u32 {
    SCALE_PCT.load(Ordering::Relaxed)
}

pub fn scale() -> f32 {
    scale_percent() as f32 / 100.0
}

/// T-168: one canonical clamp for persisted settings, env override and zoom.
pub fn normalize_scale(pct: u32) -> u32 {
    pct.clamp(SCALE_STEPS[0], SCALE_STEPS[SCALE_STEPS.len() - 1])
}

/// Logical size after applying the selected scale. UI uses `Context::set_zoom_factor`
/// (so layout scales too); this helper is for tokens/tests/measurement.
pub fn effective_px(role: TypeRole, pct: u32) -> f32 {
    role.base_px() * normalize_scale(pct) as f32 / 100.0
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
            .insert(TextStyle::Heading, FontId::new(px(TypeRole::Title.base_px()), FontFamily::Proportional));
        style
            .text_styles
            .insert(TextStyle::Body, FontId::new(px(TypeRole::Body.base_px()), FontFamily::Proportional));
        style
            .text_styles
            .insert(TextStyle::Button, FontId::new(px(TypeRole::Button.base_px()), FontFamily::Proportional));
        style
            .text_styles
            .insert(TextStyle::Small, FontId::new(px(TypeRole::Small.base_px()), FontFamily::Proportional));
        style
            .text_styles
            .insert(TextStyle::Monospace, FontId::new(px(TypeRole::Mono.base_px()), FontFamily::Monospace));
        let comfort = crate::a11y::COMFORT_TARGET_PX;
        style.spacing.interact_size = egui::vec2(40.0_f32.max(comfort), comfort.max(px(comfort)));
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

    #[test]
    fn type_role_tokens_cover_base_scale_and_effective_sizes() {
        for role in TYPE_ROLES {
            assert!(role.base_px() >= 13.0, "{} below readable floor", role.name());
            assert_eq!(role.base_px(), px(role.base_px()));
            assert_eq!(role.base_px(), effective_px(role, 100));
            assert!((effective_px(role, 150) - role.base_px() * 1.5).abs() < 0.01);
        }
        assert_eq!(TypeRole::Title.base_px(), TITLE);
        assert_eq!(TypeRole::Body.base_px(), BODY);
        assert_eq!(TypeRole::Nav.base_px(), NAV);
        assert_eq!(TypeRole::Meta.base_px(), META);
        assert_eq!(TypeRole::Mono.base_px(), MONO);
        assert_eq!(SCALE_STEPS, [100, 115, 130, 150]);
        assert_eq!(normalize_scale(99), 100);
        assert_eq!(normalize_scale(120), 120);
        assert_eq!(normalize_scale(151), 150);
        assert_eq!(SCALE_STEPS.iter().map(|p| normalize_scale(*p)).collect::<Vec<_>>(), SCALE_STEPS.to_vec());
    }

    #[test]
    fn scaled_tokens_do_not_double_apply_zoom() {
        set_scale_percent(130);
        assert_eq!(px(BODY), BODY, "px is base; zoom factor is applied once by egui");
        assert!((effective_px(TypeRole::Body, 130) - 20.8).abs() < 0.01);
        set_scale_percent(100);
    }
}
