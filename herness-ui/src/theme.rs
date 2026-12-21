//! Дизайн-токены herness-ui (task-16/D-40; палитра v2 — task-39/D-58,
//! D-105 — мягкие акценты). В app.rs — только ссылки на токены, 0 hex-литералов.
//! Основа — нейтральный графит (как DSH dark): primary почти белый; синий — только
//! небольшие ссылки/иконки/выделение активного элемента (не заливки и не рамка
//! композера); success — только маленькие точки/галочки, не большие строки текста.
//! Контраст проверяется тестами (WCAG 2.1 relative luminance).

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
/// Мягкий пыльно-синий #9BB1CC — только небольшие ссылки, иконки, выделение активного
/// элемента и info. Не яркий #7AAAFF и не заливка больших поверхностей.
pub const ACCENT: Color32 = Color32::from_rgb(0x9b, 0xb1, 0xcc);
/// Hover синих ссылок/инфо (#B7C7D9).
pub const ACCENT_LINK_HOVER: Color32 = Color32::from_rgb(0xb7, 0xc7, 0xd9);
/// PRIMARY fill (главная кнопка/CTA): почти белый #F9FAFB; подпись ON_ACCENT #151517.
pub const ACCENT_STRONG: Color32 = Color32::from_rgb(0xf9, 0xfa, 0xfb);
/// Hover/pressed primary fill (#E9ECF2 / #DEE3EA), подпись та же тёмная.
pub const ACCENT_HOVER: Color32 = Color32::from_rgb(0xe9, 0xec, 0xf2);
pub const ACCENT_PRESSED: Color32 = Color32::from_rgb(0xde, 0xe3, 0xea);
/// Подпись на primary-кнопке (тёмная).
pub const ON_ACCENT: Color32 = Color32::from_rgb(0x15, 0x15, 0x17);
/// Focus-ring небольших интерактивных элементов — тот же мягкий синий.
pub const FOCUS: Color32 = Color32::from_rgb(0x9b, 0xb1, 0xcc);
/// Нейтральная рамка сфокусированного композера: не синяя заливка/обводка целого поля.
pub const FOCUS_NEUTRAL: Color32 = Color32::from_rgba_unmultiplied_const(255, 255, 255, 56);
/// Выделение текста / информация: rgba(155,177,204,.14).
pub const ACCENT_SELECTION: Color32 = Color32::from_rgba_unmultiplied_const(155, 177, 204, 36);

// --- Статусы ---
/// Мягкий шалфейный успех #8FB79A — маленькие точки/галочки, не большие строки.
pub const SUCCESS: Color32 = Color32::from_rgb(0x8f, 0xb7, 0x9a);
/// Заливка успеха (только с тёмной подписью/тинтом).
pub const SUCCESS_FILL: Color32 = Color32::from_rgb(0x7f, 0xa9, 0x8b);
pub const WARN: Color32 = Color32::from_rgb(0xf7, 0xad, 0x31);
pub const DANGER: Color32 = Color32::from_rgb(0xff, 0x8a, 0x8a);
/// Заливка danger (#F25A5A) — только с тёмной подписью/тинтом.
pub const DANGER_FILL: Color32 = Color32::from_rgb(0xf2, 0x5a, 0x5a);
/// Tool/violet.
pub const VIOLET: Color32 = Color32::from_rgb(0xb7, 0xa3, 0xff);

// --- Семантика выбора/навигации (белая подложка, не синяя) ---
pub const S1_HOVER: Color32 = Color32::from_rgb(0x35, 0x36, 0x38);
pub const S1_ACTIVE: Color32 = Color32::from_rgb(0x3f, 0x40, 0x42);
/// Активный nav/выбранный элемент: bg rgba(255,255,255,.08), текст #F9FAFB;
/// тонкое подчёркивание мягким синим (небольшой акцент, не заливка).
pub const NAV_ACTIVE_BG: Color32 = Color32::from_rgba_unmultiplied_const(255, 255, 255, 20);
pub const NAV_UNDERLINE: Color32 = ACCENT;
/// User-bubble — нейтральный S2 (#2C2C2E) + TEXT; border rgba(255,255,255,.08).
pub const USER_BUBBLE: Color32 = Color32::from_rgb(0x2c, 0x2c, 0x2e);
pub const USER_BUBBLE_BORDER: Color32 = Color32::from_rgba_unmultiplied_const(255, 255, 255, 20);

// --- Тинты/рамки/бейджи ---
pub const DANGER_TINT: Color32 = Color32::from_rgba_unmultiplied_const(242, 90, 90, 31);
pub const DANGER_BORDER: Color32 = Color32::from_rgba_unmultiplied_const(255, 138, 138, 80);
pub const WARN_TINT: Color32 = Color32::from_rgba_unmultiplied_const(247, 173, 49, 31);
pub const WARN_BORDER: Color32 = Color32::from_rgba_unmultiplied_const(247, 173, 49, 80);
/// info-tint rgba(155,177,204,.12) — только небольшие info-плашки/бейджи.
pub const INFO_TINT: Color32 = Color32::from_rgba_unmultiplied_const(155, 177, 204, 31);
pub const INFO_BORDER: Color32 = Color32::from_rgba_unmultiplied_const(155, 177, 204, 89);
pub const SUCCESS_TINT: Color32 = Color32::from_rgba_unmultiplied_const(143, 183, 154, 31);
pub const SUCCESS_BORDER: Color32 = Color32::from_rgba_unmultiplied_const(143, 183, 154, 80);
pub const VIOLET_TINT: Color32 = Color32::from_rgba_unmultiplied_const(183, 163, 255, 31);
pub const BADGE_SUCCESS_BG: Color32 = Color32::from_rgba_unmultiplied_const(143, 183, 154, 51);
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

/// T-378: source-over compositing полупрозрачного tint на непрозрачную подложку (WCAG blended contrast).
pub fn blend_over(fg: Color32, bg: Color32) -> Color32 {
    let a = fg.a() as f64 / 255.0;
    let ch = |f: u8, b: u8| (f as f64 * a + b as f64 * (1.0 - a)).round().clamp(0.0, 255.0) as u8;
    Color32::from_rgb(ch(fg.r(), bg.r()), ch(fg.g(), bg.g()), ch(fg.b(), bg.b()))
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
        // активный nav — белая подложка/текст, но тонкое подчёркивание мягким синим (D-105)
        assert_eq!(NAV_UNDERLINE, ACCENT);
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
        assert_eq!(ACCENT, Color32::from_rgb(0x9b, 0xb1, 0xcc));
        assert_eq!(FOCUS, ACCENT, "focus-ring — мягкий синий");
        assert_ne!(FOCUS_NEUTRAL, ACCENT, "рамка композера — нейтральная, не синяя");
        assert_eq!(SUCCESS, Color32::from_rgb(0x8f, 0xb7, 0x9a));
        assert_eq!(ACCENT_STRONG, TEXT);
        assert_eq!(ON_ACCENT, Color32::from_rgb(0x15, 0x15, 0x17));
    }
}

/// T-524: placeholder/hint text contrast helper over the composer input background (BG, opaque)
/// using existing blend_over-safe tokens. The hint is painted with TEXT3 (DIM is not used for hint_text).
pub fn placeholder_hint_contrast(bg: Color32) -> f64 {
    contrast_ratio(TEXT3, bg)
}

#[cfg(test)]
mod t378_blended_tint_contrast_tests {
    use super::*;

    fn tint_pairs() -> Vec<(&'static str, Color32, &'static str, Color32, f64)> {
        vec![
            // (name, tint, surface, text, required)
            ("danger tint on BG + TEXT", DANGER_TINT, "BG", TEXT, 4.5),
            ("danger tint + DANGER text", DANGER_TINT, "BG", DANGER, 3.0),
            ("warn tint + TEXT", WARN_TINT, "BG", TEXT, 4.5),
            ("info tint + TEXT", INFO_TINT, "BG", TEXT, 4.5),
            ("info tint + ACCENT", INFO_TINT, "BG", ACCENT, 3.0),
            ("success tint + TEXT", SUCCESS_TINT, "BG", TEXT, 4.5),
            ("violet tint + TEXT", VIOLET_TINT, "BG", TEXT, 4.5),
            ("selection + TEXT", ACCENT_SELECTION, "BG", TEXT, 4.5),
            ("danger tint on S1 + TEXT", DANGER_TINT, "S1", TEXT, 4.5),
            ("warn tint on S1 + TEXT", WARN_TINT, "S1", TEXT, 4.5),
            ("info tint on S1(pis) + TEXT", INFO_TINT, "S1", TEXT, 4.5),
            ("danger tint on S2 + DANGER", DANGER_TINT, "S2", DANGER, 3.0),
            ("warn tint on S2 + WARN", WARN_TINT, "S2", WARN, 3.0),
            ("info tint on S2 + ACCENT", INFO_TINT, "S2", ACCENT, 3.0),
            ("success tint on S2 + SUCCESS", SUCCESS_TINT, "S2", SUCCESS, 3.0),
        ]
    }

    fn surface(name: &str) -> Color32 {
        match name { "BG" => BG, "S1" => S1, "S2" => S2, "S3" => S3, "PANEL" => S1, _ => BG }
    }

    /// T-378: blended alpha-tint contrast (theme.rs) — tints must stay ≥4.5 for text and ≥3.0 for
    /// component/status tokens on every surface they are used on; no regression from palette changes.
    #[test]
    fn t378_blended_tint_contrast_measured() {
        let mut report = Vec::new();
        for (name, tint, surf, text, req) in tint_pairs() {
            let blended = blend_over(tint, surface(surf));
            let ratio = contrast_ratio(text, blended);
            report.push(format!("{name}: {ratio:.3} (required >= {req:.1})"));
            assert!(ratio >= req, "{name}: contrast {ratio:.3} < {req} on blended {:?}", blended);
        }
        // sanity: unblended S3 caption fails conventional check (documented limitation, not PASS claim)
        assert!(contrast_ratio(TEXT_CAPTION, S3) < 4.5);
        assert!(contrast_ratio(TEXT_CAPTION, BG) >= 4.5);
        let _ = report;
    }

    #[test]
    fn t378_focus_ring_and_composer_border_measurement() {
        // Focus ring (OPAQUE FOCUS #9BB1CC) non-text contrast ≥3:1 vs surfaces
        for surf in [BG, S1, S2] {
            let r = contrast_ratio(FOCUS, surf);
            assert!(r >= 3.0, "focus ring contrast {r:.3} on {surf:?}");
        }
        // Focus neutral ring is a translucent hairline; blended on PANEL measured (honest low ratio documented)
        let blended_ring = blend_over(FOCUS_NEUTRAL, S1);
        let r = contrast_ratio(blended_ring, S1);
        // record realistic value: translucent hairline intentionally subtle; we assert it is measured, not WCAG-pass
        assert!(r > 0.0 && r < 3.0, "translucent focus hairline ratio {r:.3} expected below 3.0 (measured gap)");
        // Composer focus vs non-focus borders: measured values (no claim of 3:1)
        let non_focus = contrast_ratio(blend_over(BORDER, BG), BG);
        let focus = contrast_ratio(blend_over(FOCUS_NEUTRAL, BG), BG);
        assert!(focus > non_focus, "focus border must be stronger than idle border: {focus:.3} > {non_focus:.3}");
    }
}

#[cfg(test)]
mod t524_placeholder_contrast_tests {
    use super::*;
    #[test]
    fn placeholder_contrast_over_bg_meets_4_5() {
        // T-524: placeholder hint «Напиши сообщение…» uses TEXT3 on BG (composer input fill);
        // audit feared dim look: measure token contrast rather than change palette.
        let r = placeholder_hint_contrast(BG);
        assert!(r >= 4.5, "placeholder TEXT3 on BG contrast {r:.3} below 4.5");
        // hint on S1 (panels) also must hold for hint tokens used in dialogs
        assert!(contrast_ratio(TEXT3, S1) >= 4.5);
        // TEXT_CAPTION intentionally not used as placeholder on BG? it passes BG, fails S3
        assert!(contrast_ratio(TEXT3, S3) >= 4.5, "TEXT3 is the hint token on S3 too");
        // the same helper must agree with generic contrast_ratio (no double standard)
        assert!((r - contrast_ratio(TEXT3, BG)).abs() < 1e-12);
    }
}
