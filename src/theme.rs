//! Дизайн-токены herness-ui (task-16/D-40; палитра v2 — task-39/D-58,
//! DESIGN-SYSTEM.md §«Палитра v2»). В app.rs — только ссылки на токены, 0 hex-литералов.
//! Основа — нейтральный графит (как DSH dark): primary почти белый, синий #7AAAFF — только
//! ссылки/focus/info/выделение; success/warn/danger/violet — статусы. Контраст проверяется
//! тестами (WCAG 2.1 relative luminance), пары — реально используемые в UI.

use eframe::egui::Color32;

// --- Поверхности (нейтральный графит) ---
pub const BG: Color32 = Color32::from_rgb(0x15, 0x15, 0x17);
pub const S1: Color32 = Color32::from_rgb(0x23, 0x23, 0x24);
pub const S2: Color32 = Color32::from_rgb(0x2c, 0x2c, 0x2e);
pub const S3: Color32 = Color32::from_rgb(0x35, 0x36, 0x38);
/// Глубже фона (поля ввода/код-блоки).
pub const BG_DEEP: Color32 = Color32::from_rgb(0x10, 0x10, 0x12);
/// Основная обводка — rgba(255,255,255,.10); subtle .06; strong .16.
pub const BORDER: Color32 = Color32::from_rgba_unmultiplied_const(255, 255, 255, 26);
pub const BORDER_SUBTLE: Color32 = Color32::from_rgba_unmultiplied_const(255, 255, 255, 15);
pub const BORDER_STRONG: Color32 = Color32::from_rgba_unmultiplied_const(255, 255, 255, 41);

// --- Текст ---
pub const TEXT: Color32 = Color32::from_rgb(0xf9, 0xfa, 0xfb);
pub const TEXT2: Color32 = Color32::from_rgb(0xcf, 0xd3, 0xd6);
pub const TEXT3: Color32 = Color32::from_rgb(0xad, 0xb2, 0xb8);
/// Caption #979DA6 — только на BG/S1 (на S2/S3 < 4.5 — там TEXT3).
pub const TEXT_CAPTION: Color32 = Color32::from_rgb(0x97, 0x9d, 0xa6);

// --- Акценты ---
/// Синий #7AAAFF — только ссылки, focus-ring, info, выделение (не заливки!).
pub const ACCENT: Color32 = Color32::from_rgb(0x7a, 0xaa, 0xff);
/// Hover синих ссылок/инфо (#9CC0FF).
pub const ACCENT_LINK_HOVER: Color32 = Color32::from_rgb(0x9c, 0xc0, 0xff);
/// PRIMARY fill (главная кнопка/CTA): почти белый #F9FAFB; подпись ON_ACCENT #151517.
pub const ACCENT_STRONG: Color32 = Color32::from_rgb(0xf9, 0xfa, 0xfb);
/// Hover/pressed primary fill (#E9ECF2 / #DEE3EA), подпись та же тёмная.
pub const ACCENT_HOVER: Color32 = Color32::from_rgb(0xe9, 0xec, 0xf2);
pub const ACCENT_PRESSED: Color32 = Color32::from_rgb(0xde, 0xe3, 0xea);
/// Подпись на primary-кнопке (тёмная).
pub const ON_ACCENT: Color32 = Color32::from_rgb(0x15, 0x15, 0x17);
/// Focus-ring 2px (#7AAAFF).
pub const FOCUS: Color32 = Color32::from_rgb(0x7a, 0xaa, 0xff);
/// Выделение текста / информация: rgba(122,170,255,.14).
pub const ACCENT_SELECTION: Color32 = Color32::from_rgba_unmultiplied_const(122, 170, 255, 36);

// --- Статусы ---
pub const SUCCESS: Color32 = Color32::from_rgb(0x4e, 0xd1, 0x7e);
/// Заливка успеха (только с тёмной подписью/тинтом).
pub const SUCCESS_FILL: Color32 = Color32::from_rgb(0x22, 0xc5, 0x5e);
pub const WARN: Color32 = Color32::from_rgb(0xf7, 0xad, 0x31);
pub const DANGER: Color32 = Color32::from_rgb(0xff, 0x8a, 0x8a);
/// Заливка danger (#F25A5A) — только с тёмной подписью/тинтом.
pub const DANGER_FILL: Color32 = Color32::from_rgb(0xf2, 0x5a, 0x5a);
/// Tool/violet.
pub const VIOLET: Color32 = Color32::from_rgb(0xb7, 0xa3, 0xff);

// --- Семантика выбора/навигации (белая подложка, не синяя) ---
pub const S1_HOVER: Color32 = Color32::from_rgb(0x35, 0x36, 0x38);
pub const S1_ACTIVE: Color32 = Color32::from_rgb(0x3f, 0x40, 0x42);
/// Активный nav/выбранный элемент: bg rgba(255,255,255,.08), текст #F9FAFB, underline #F9FAFB.
pub const NAV_ACTIVE_BG: Color32 = Color32::from_rgba_unmultiplied_const(255, 255, 255, 20);
pub const NAV_UNDERLINE: Color32 = Color32::from_rgb(0xf9, 0xfa, 0xfb);
/// User-bubble — нейтральный S2 (#2C2C2E) + TEXT; border rgba(255,255,255,.08).
pub const USER_BUBBLE: Color32 = Color32::from_rgb(0x2c, 0x2c, 0x2e);
pub const USER_BUBBLE_BORDER: Color32 = Color32::from_rgba_unmultiplied_const(255, 255, 255, 20);

// --- Тинты/рамки/бейджи ---
pub const DANGER_TINT: Color32 = Color32::from_rgba_unmultiplied_const(242, 90, 90, 31);
pub const DANGER_BORDER: Color32 = Color32::from_rgba_unmultiplied_const(255, 138, 138, 80);
pub const WARN_TINT: Color32 = Color32::from_rgba_unmultiplied_const(247, 173, 49, 31);
pub const WARN_BORDER: Color32 = Color32::from_rgba_unmultiplied_const(247, 173, 49, 80);
/// info-tint rgba(122,170,255,.12) — только info-плашки/бейджи (не заливки-баннеры целиком).
pub const INFO_TINT: Color32 = Color32::from_rgba_unmultiplied_const(122, 170, 255, 31);
pub const INFO_BORDER: Color32 = Color32::from_rgba_unmultiplied_const(122, 170, 255, 89);
pub const SUCCESS_TINT: Color32 = Color32::from_rgba_unmultiplied_const(78, 209, 126, 31);
pub const SUCCESS_BORDER: Color32 = Color32::from_rgba_unmultiplied_const(78, 209, 126, 80);
pub const VIOLET_TINT: Color32 = Color32::from_rgba_unmultiplied_const(183, 163, 255, 31);
pub const BADGE_SUCCESS_BG: Color32 = Color32::from_rgba_unmultiplied_const(78, 209, 126, 51);
pub const BADGE_DANGER_BG: Color32 = Color32::from_rgba_unmultiplied_const(242, 90, 90, 51);
pub const BADGE_WARN_BG: Color32 = Color32::from_rgba_unmultiplied_const(247, 173, 49, 51);
pub const BADGE_VIOLET_BG: Color32 = Color32::from_rgba_unmultiplied_const(183, 163, 255, 51);
/// Текст вложений/цитат — нейтральный TEXT2 (не синий).
pub const ATTACH_TEXT: Color32 = Color32::from_rgb(0xcf, 0xd3, 0xd6);
pub const OVERLAY: Color32 = Color32::from_rgba_unmultiplied_const(0, 0, 0, 140);
pub const SHADOW: Color32 = Color32::from_rgba_unmultiplied_const(0, 0, 0, 89);

/// Геометрия (логические точки; DESIGN-SYSTEM.md §4–§7).
pub const SIDEBAR_W: f32 = 300.0;
pub const HEADER_H: f32 = 48.0;
pub const TABS_H: f32 = 44.0;
pub const MAX_BUBBLE: f32 = 760.0;
/// D-98: минимальная зона нажатия (было 32 px — мелко для владельца).
pub const TARGET_MIN: f32 = 36.0;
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
    fn primary_buttons_pass_aaa() {
        // D-58: primary fill #F9FAFB, подпись #151517; hover #E9ECF2 / pressed #DEE3EA — подпись ≥7.
        assert!(contrast_ratio(ON_ACCENT, ACCENT_STRONG) >= 7.0);
        assert!(contrast_ratio(ON_ACCENT, ACCENT_HOVER) >= 7.0);
        assert!(contrast_ratio(ON_ACCENT, ACCENT_PRESSED) >= 7.0);
        // тёмная подпись на синем accent тоже читаема (если понадобится), но синий — не primary.
        assert!(contrast_ratio(ON_ACCENT, ACCENT) >= 4.5);
    }

    #[test]
    fn text_pairs_pass_aa() {
        for surface in [BG, S1, S2, S3] {
            assert!(contrast_ratio(TEXT, surface) >= 7.0, "TEXT на {surface:?}");
        }
        for surface in [BG, S1, S2, S3] {
            assert!(contrast_ratio(TEXT2, surface) >= 7.0, "TEXT2 на {surface:?}");
            assert!(contrast_ratio(TEXT3, surface) >= 4.5, "TEXT3 на {surface:?}");
        }
        // caption #979DA6 — только BG/S1; на S3 проваливается (не использовать там).
        assert!(contrast_ratio(TEXT_CAPTION, BG) >= 4.5);
        assert!(contrast_ratio(TEXT_CAPTION, S1) >= 4.5);
        assert!(contrast_ratio(TEXT_CAPTION, S3) < 4.5);
    }

    #[test]
    fn accent_only_links_focus_info() {
        // Синий #7AAAFF — ссылки/focus/info/выделение; контраст на всех тёмных поверхностях.
        for surface in [BG, S1, S2, S3] {
            assert!(contrast_ratio(ACCENT, surface) >= 4.5, "ACCENT на {surface:?}");
            assert!(contrast_ratio(ACCENT_LINK_HOVER, surface) >= 4.5);
        }
        assert!(contrast_ratio(FOCUS, BG) >= 4.5);
        assert_eq!(ACCENT, FOCUS, "focus-ring = #7AAAFF");
    }

    #[test]
    fn status_colors_on_surfaces() {
        for surface in [S1, S2, S3] {
            for (name, c) in [
                ("success", SUCCESS),
                ("warn", WARN),
                ("danger", DANGER),
                ("violet", VIOLET),
            ] {
                assert!(contrast_ratio(c, surface) >= 4.5, "{name} на {surface:?}");
            }
        }
        assert!(contrast_ratio(SUCCESS, BG) >= 7.0);
    }

    #[test]
    fn user_bubble_is_neutral() {
        assert!(contrast_ratio(TEXT, USER_BUBBLE) >= 7.0);
        assert_eq!(USER_BUBBLE, S2, "user-bubble = S2 #2C2C2E, не синий");
        assert_ne!(USER_BUBBLE, ACCENT_STRONG);
        // активный nav — белая подложка/текст, не синий
        assert_eq!(NAV_UNDERLINE, TEXT);
    }

    #[test]
    fn palette_v2_no_old_blues() {
        let old = [
            Color32::from_rgb(0x4c, 0x8d, 0xff),
            Color32::from_rgb(0x5b, 0x8c, 0xff),
            Color32::from_rgb(0x2f, 0x62, 0xd6),
            Color32::from_rgb(0x3d, 0x6f, 0xe0),
            Color32::from_rgb(0x26, 0x53, 0xb8),
            Color32::from_rgb(0x7a, 0xa2, 0xff),
        ];
        for c in [
            ACCENT,
            ACCENT_STRONG,
            ACCENT_HOVER,
            ACCENT_PRESSED,
            ACCENT_LINK_HOVER,
            FOCUS,
            ON_ACCENT,
            ACCENT_SELECTION,
            BG,
            S1,
            S2,
            S3,
        ] {
            assert!(!old.contains(&c), "старый синий в токенах v2: {c:?}");
        }
        assert_eq!(ACCENT, Color32::from_rgb(0x7a, 0xaa, 0xff));
        assert_eq!(ACCENT_STRONG, TEXT);
        assert_eq!(ON_ACCENT, Color32::from_rgb(0x15, 0x15, 0x17));
    }
}
