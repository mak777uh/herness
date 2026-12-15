//! Дизайн-токены herness-ui (task-16, DESIGN-SYSTEM.md, D-40). В app.rs — только ссылки на токены.
//! Контраст проверяется тестами (WCAG 2.1 relative luminance); пары ниже — те, что реально в UI.

use eframe::egui::Color32;

pub const BG: Color32 = Color32::from_rgb(0x0b, 0x0e, 0x14);
pub const S1: Color32 = Color32::from_rgb(0x12, 0x16, 0x1f);
pub const S2: Color32 = Color32::from_rgb(0x16, 0x1b, 0x26);
pub const S3: Color32 = Color32::from_rgb(0x1c, 0x22, 0x30);
pub const BORDER: Color32 = Color32::from_rgb(0x2a, 0x31, 0x40);
pub const TEXT: Color32 = Color32::from_rgb(0xe7, 0xea, 0xf0);
pub const TEXT2: Color32 = Color32::from_rgb(0xa8, 0xb0, 0xbf);
/// Не использовать на S3 (4.33:1 < 4.5) — только на BG/S1/S2 или для декора.
pub const TEXT3: Color32 = Color32::from_rgb(0x7c, 0x86, 0x97);
pub const ACCENT: Color32 = Color32::from_rgb(0x5b, 0x8c, 0xff);
pub const ACCENT_STRONG: Color32 = Color32::from_rgb(0x2f, 0x62, 0xd6);
pub const ACCENT_HOVER: Color32 = Color32::from_rgb(0x3d, 0x6f, 0xe0);
pub const ACCENT_PRESSED: Color32 = Color32::from_rgb(0x26, 0x53, 0xb8);
pub const SUCCESS: Color32 = Color32::from_rgb(0x4c, 0xc2, 0x6a);
pub const WARN: Color32 = Color32::from_rgb(0xe3, 0xb3, 0x41);
pub const DANGER: Color32 = Color32::from_rgb(0xf8, 0x51, 0x49);
pub const FOCUS: Color32 = Color32::from_rgb(0x7a, 0xa2, 0xff);
pub const ON_ACCENT: Color32 = Color32::from_rgb(0xff, 0xff, 0xff);

// Поверхности/тинты состояний (task-16 остаток: в app.rs больше нет hex-литералов).
pub const BG_DEEP: Color32 = Color32::from_rgb(0x0b, 0x0d, 0x11);
pub const S1_HOVER: Color32 = Color32::from_rgb(0x26, 0x2e, 0x3d);
pub const S1_ACTIVE: Color32 = Color32::from_rgb(0x2b, 0x3a, 0x57);
pub const ACCENT_SELECTION: Color32 = Color32::from_rgba_unmultiplied_const(91, 140, 255, 90);
pub const DANGER_TINT: Color32 = Color32::from_rgba_unmultiplied_const(248, 81, 73, 26);
pub const DANGER_BORDER: Color32 = Color32::from_rgb(0x6b, 0x2a, 0x28);
pub const WARN_TINT: Color32 = Color32::from_rgba_unmultiplied_const(227, 179, 65, 26);
pub const WARN_BORDER: Color32 = Color32::from_rgb(0x5a, 0x45, 0x18);
pub const INFO_TINT: Color32 = Color32::from_rgba_unmultiplied_const(91, 140, 255, 26);
pub const INFO_BORDER: Color32 = Color32::from_rgb(0x2a, 0x3f, 0x66);
pub const SUCCESS_TINT: Color32 = Color32::from_rgba_unmultiplied_const(76, 194, 106, 22);
pub const SUCCESS_BORDER: Color32 = Color32::from_rgb(0x2a, 0x4a, 0x30);
pub const BADGE_SUCCESS_BG: Color32 = Color32::from_rgba_unmultiplied_const(76, 194, 106, 40);
pub const BADGE_DANGER_BG: Color32 = Color32::from_rgba_unmultiplied_const(248, 81, 73, 40);
pub const BADGE_WARN_BG: Color32 = Color32::from_rgba_unmultiplied_const(227, 179, 65, 40);
pub const ATTACH_TEXT: Color32 = Color32::from_rgb(0xd7, 0xe2, 0xff);

/// Геометрия (логические точки; DESIGN-SYSTEM.md §4–§7).
pub const SIDEBAR_W: f32 = 280.0;
pub const HEADER_H: f32 = 48.0;
pub const TABS_H: f32 = 44.0;
pub const MAX_BUBBLE: f32 = 760.0;
pub const TARGET_MIN: f32 = 32.0;
pub const RADIUS_SM: u8 = 6;
pub const RADIUS_MD: u8 = 8;
pub const RADIUS_LG: u8 = 12;

/// WCAG 2.1 relative luminance.
pub fn rel_luminance(c: Color32) -> f64 {
    let f = |v: u8| {
        let s = v as f64 / 255.0;
        if s <= 0.03928 {
            s / 12.92
        } else {
            ((s + 0.055) / 1.055).powf(2.4)
        }
    };
    0.2126 * f(c.r()) + 0.7152 * f(c.g()) + 0.0722 * f(c.b())
}

/// Контраст пары цветов (1..21).
pub fn contrast_ratio(a: Color32, b: Color32) -> f64 {
    let (la, lb) = (rel_luminance(a), rel_luminance(b));
    let (hi, lo) = if la >= lb { (la, lb) } else { (lb, la) };
    (hi + 0.05) / (lo + 0.05)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn user_bubble_and_buttons_pass_aa() {
        // D-40: белый на accent-strong 5.47:1; hover 4.62:1; старый #4C8DFF — 3.20:1, запрещён.
        assert!(contrast_ratio(ON_ACCENT, ACCENT_STRONG) >= 4.5);
        assert!(contrast_ratio(ON_ACCENT, ACCENT_HOVER) >= 4.5);
        assert!(contrast_ratio(ON_ACCENT, ACCENT) < 4.5);
        assert!(contrast_ratio(ON_ACCENT, ACCENT_PRESSED) >= 4.5);
    }

    #[test]
    fn text_pairs_pass_aa() {
        assert!(contrast_ratio(TEXT, BG) >= 7.0);
        assert!(contrast_ratio(TEXT, S1) >= 7.0);
        assert!(contrast_ratio(TEXT2, S1) >= 4.5);
        assert!(contrast_ratio(TEXT2, S2) >= 4.5);
        assert!(contrast_ratio(TEXT2, BG) >= 4.5);
        // text3 на S3 — известный провал 4.33:1 (не использовать для текста)
        assert!(contrast_ratio(TEXT3, S3) < 4.5);
        assert!(contrast_ratio(TEXT3, BG) >= 4.5);
        assert!(contrast_ratio(ACCENT, S1) >= 4.5);
        assert!(contrast_ratio(FOCUS, BG) >= 4.5);
    }

    #[test]
    fn status_colors_on_surfaces() {
        assert!(contrast_ratio(SUCCESS, S1) >= 4.5);
        assert!(contrast_ratio(WARN, S1) >= 4.5);
        assert!(contrast_ratio(DANGER, S1) >= 4.5);
    }
}
