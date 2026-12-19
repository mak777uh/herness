//! D-75: компактный центрированный композер (как в DeepSeek Harness и других харнессах).
//! Геометрия и клавиатура вынесены в чистые функции — тестируются без GUI/комнаты.
//!
//! - ширина: max 760 px (диапазон 720–820), центрирован по ленте (chat area = окно − сайдбар),
//!   поля по краям ленты ≥24 px; на узком окне — адаптивно (12 px, минимум 180 px);
//! - ввод: 1 строка минимум, auto-grow до 6 строк (~130 px), дальше внутренний скролл;
//! - Enter — отправить, Shift+Enter — перенос; кнопка «Отправить» 32–36 px.

/// Максимальная ширина контейнера композера (D-75: ~720–820 px).
pub const MAX_WIDTH: f32 = 760.0;
/// Поле по краям ленты на обычном окне.
pub const SIDE_MARGIN: f32 = 24.0;
/// Поле на узком окне (адаптивно).
pub const NARROW_SIDE: f32 = 12.0;
/// Внутренний горизонтальный отступ нижней панели (совпадает с app.rs).
pub const PANEL_MARGIN_X: f32 = 14.0;
/// Внутренний горизонтальный отступ центральной панели ленты (совпадает с app.rs, D-81).
pub const FEED_MARGIN_X: f32 = 16.0;
/// Минимум/максимум строк ввода.
pub const INPUT_MIN_ROWS: usize = 1;
pub const INPUT_MAX_ROWS: usize = 6;
/// Высота строки ввода (px) и максимальная высота поля (6 строк + внутренние поля).
pub const INPUT_ROW_HEIGHT: f32 = 20.0;
pub const INPUT_MAX_HEIGHT: f32 = INPUT_ROW_HEIGHT * INPUT_MAX_ROWS as f32 + 10.0;
/// UR-08: оценка CPL для Inter ~8.66px @16 (760px → 88 CPL; 680px → 79 CPL).
pub const PROSE_CHAR_PX: f32 = 8.66;
/// Ширина, при которой проза укладывается в ~79 CPL (кодовые блоки могут быть шире).
pub const PROSE_COMFORT_WIDTH: f32 = 680.0;

pub fn estimated_cpl(width_px: f32) -> f32 {
    (width_px / PROSE_CHAR_PX).round()
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Layout {
    /// Ширина контейнера композера (px).
    pub width: f32,
    /// Отступ слева от внутренней области нижней панели (px).
    pub left: f32,
    /// Фактическое поле между контейнером и краем ленты (px).
    pub side: f32,
}

/// D-81/task-56: колонка ленты чата, центрированная по видимой ленте (центральная панель уже
/// без сайдбара/правой панели). Композер использует ту же ширину/центр.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Column {
    pub width: f32,
    /// Отступ слева внутри доступной ширины ленты (px).
    pub left: f32,
    /// Поле между колонкой и краем ленты (px).
    pub side: f32,
}

/// Ширина/центр колонки ленты: max 760, поля ≥24 px (12 px на узкой ленте), минимум 180;
/// на экстремально узкой ленте (масштаб 150% + правая панель) — до 120, чтобы текст не
/// вылезал за рамку чата.
pub fn feed_column(content_avail: f32) -> Column {
    let content_avail = content_avail.max(0.0);
    let side = if content_avail < 420.0 { NARROW_SIDE } else { SIDE_MARGIN };
    let min_w = if content_avail < 204.0 { 120.0 } else { 180.0 };
    let width = (content_avail - side * 2.0)
        .clamp(min_w, MAX_WIDTH)
        .min(content_avail.max(min_w));
    let left = ((content_avail - width) / 2.0).max(0.0);
    Column { width, left, side }
}

/// Геометрия композера: центрирование по ленте (окно − сайдбар), max-width 760, поля ≥24 px.
/// `content_avail` — `ui.available_width()` внутри нижней панели (без её полей).
pub fn layout(content_avail: f32, sidebar_w: f32) -> Layout {
    layout_with_right(content_avail, sidebar_w, 0.0)
}

/// То же с открытой правой панелью (330 px): центрирование по реально видимой ленте,
/// а не по окну целиком (D-77: композер не заезжает под «Настройки»/«Расход»/«Расписание»).
/// D-81: ширина/центр = `feed_column` (колонка ленты и композер совпадают).
pub fn layout_with_right(content_avail: f32, sidebar_w: f32, right_w: f32) -> Layout {
    let window_w = content_avail + PANEL_MARGIN_X * 2.0;
    let feed_outer = (window_w - sidebar_w - right_w).max(180.0);
    let feed_content = (feed_outer - FEED_MARGIN_X * 2.0).max(120.0);
    let col = feed_column(feed_content);
    let width = col.width.min(content_avail.max(180.0));
    // Центр видимой ленты в координатах содержимого нижней панели.
    let chat_center = sidebar_w + feed_outer / 2.0 - PANEL_MARGIN_X;
    let max_left = (content_avail - width).max(0.0);
    let left = (chat_center - width / 2.0).clamp(0.0, max_left);
    Layout { width, left, side: col.side }
}

/// UR-06/T-381: минимальная ширина центральной ленты до relief-режима.
pub const MIN_FEED_CENTRAL: f32 = 200.0;
/// Ниже этой логической ширины sidebar — overlay/drawer, а не inline-панель.
pub const DRAWER_BREAKPOINT: f32 = 1100.0;

/// Raw central width (может быть отрицательной — именно этот дефект ловит relief).
pub fn central_width(window_w: f32, sidebar_w: f32, right_w: f32) -> f32 {
    window_w - sidebar_w - right_w
}

/// UR-06: нужен relief (overlay/drawer/auto-close), если центральная лента <200pt.
pub fn feed_needs_relief(window_w: f32, sidebar_w: f32, right_w: f32) -> bool {
    central_width(window_w, sidebar_w, right_w) < MIN_FEED_CENTRAL
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum SidebarMode {
    Hidden,
    Inline,
    Drawer,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum RightMode {
    Hidden,
    Inline,
}

/// T-381 adaptive layout plan (pure, no egui): inline widths never consume the
/// feed below 200pt; narrow sidebar is an overlay drawer (0 inline width), and
/// the right panel is auto-closed when its inline width would starve the feed.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct AdaptiveLayout {
    pub sidebar_mode: SidebarMode,
    pub right_mode: RightMode,
    /// Inline width participating in panel sum (Drawer/Hidden = 0).
    pub inline_sidebar_w: f32,
    pub inline_right_w: f32,
    pub feed_w: f32,
}

pub fn adaptive_layout(
    window_w: f32,
    sidebar_w: f32,
    right_w: f32,
    sidebar_open: bool,
    drawer_open: bool,
    right_open: bool,
) -> AdaptiveLayout {
    let window_w = window_w.max(0.0);
    let wide = window_w >= DRAWER_BREAKPOINT;
    let (sidebar_mode, inline_sidebar_w) = if wide && sidebar_open {
        (SidebarMode::Inline, sidebar_w)
    } else if !wide && drawer_open {
        (SidebarMode::Drawer, 0.0)
    } else {
        (SidebarMode::Hidden, 0.0)
    };
    let right_fits = right_open
        && !feed_needs_relief(window_w, inline_sidebar_w, right_w);
    let (right_mode, inline_right_w) = if right_fits {
        (RightMode::Inline, right_w.min((window_w - inline_sidebar_w).max(0.0)))
    } else {
        (RightMode::Hidden, 0.0)
    };
    let feed_w = (window_w - inline_sidebar_w - inline_right_w).max(0.0);
    AdaptiveLayout {
        sidebar_mode,
        right_mode,
        inline_sidebar_w,
        inline_right_w,
        feed_w,
    }
}


/// D-85: подпись кликабельного чипа модели у композера. Модель комнаты общая для всех
/// ячеек (`bridge::BRIDGE_MODEL_LINE`), effort — настройка; на узком окне — коротко.
/// 760/600 px → «model · provider · effort high»; 430–559 → «model · effort high»;
/// <430 → «model · high».
/// D-102: ширина пользовательского пузыря — 62–68% колонки ленты, но не уже ~220 px;
/// на экстремально узкой ленте не шире самой ленты.
pub fn user_bubble_width(column_w: f32) -> f32 {
    let column_w = column_w.max(0.0);
    if column_w <= 220.0 {
        return column_w;
    }
    (column_w * 0.65).clamp(220.0, column_w)
}

pub fn model_chip_label(room_model_line: &str, effort: &str, width: f32) -> String {
    let effort = effort.trim();
    let effort = if effort.is_empty() { "—" } else { effort };
    let (model, provider) = match room_model_line.split_once(" · ") {
        Some((m, p)) => (m.trim(), p.trim()),
        None => (room_model_line.trim(), ""),
    };
    if width >= 560.0 && !provider.is_empty() {
        format!("{model} · {provider} · effort {effort}")
    } else if width >= 430.0 {
        format!("{model} · effort {effort}")
    } else {
        format!("{model} · {effort}")
    }
}

/// Сколько строк показать минимум (подсказка для TextEdit; фактический рост — по контенту
/// через ScrollArea с max_height = INPUT_MAX_HEIGHT).
pub fn desired_rows(text: &str) -> usize {
    let lines = text.lines().count().max(1);
    lines.clamp(INPUT_MIN_ROWS, INPUT_MAX_ROWS)
}

/// Enter без Shift — отправить; Shift+Enter — перенос строки.
pub fn should_send_on_enter(enter_pressed: bool, shift: bool) -> bool {
    enter_pressed && !shift
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn width_is_compact_and_centered_in_chat_area() {
        // 1280px окно, сайдбар 250, нижняя панель с полями 14: content_avail = 1252.
        let l = layout(1252.0, 250.0);
        assert_eq!(l.width, 760.0, "не растягивается на 1280");
        assert!(l.side >= 24.0, "поля ≥24 px");
        let window_w = 1280.0;
        let chat_left = 250.0;
        let chat_right = window_w;
        let container_left = l.left + PANEL_MARGIN_X;
        let container_right = container_left + l.width;
        let chat_center = (chat_left + chat_right) / 2.0;
        assert!(
            ((container_left + container_right) / 2.0 - chat_center).abs() <= 1.0,
            "центр композера совпадает с центром ленты"
        );
        assert!(container_left >= chat_left + 24.0, "слева ≥24 px от ленты");
        assert!(container_right <= chat_right - 24.0, "справа ≥24 px от ленты");
        // 1536px: та же компактная ширина, не растягивается.
        let l2 = layout(1508.0, 250.0);
        assert_eq!(l2.width, 760.0);
        assert!(l2.side >= 24.0);
    }

    #[test]
    fn right_panel_keeps_composer_centered_in_visible_feed() {
        // 1280 окно, сайдбар 280, правая панель 330 → видимая лента 670 px.
        let l = layout_with_right(1252.0, 280.0, 330.0);
        assert_eq!(l.width, 590.0, "лента 670 − 2*16 полей центральной панели = 638; −2*24 = 590");
        let container_left = l.left + PANEL_MARGIN_X;
        let feed_center = (280.0 + (1280.0 - 330.0)) / 2.0; // 600
        assert!(
            ((container_left + container_left + l.width) / 2.0 - feed_center).abs() <= 1.0,
            "центр по видимой ленте, а не по окну"
        );
        assert!(container_left + l.width <= 950.0 - 24.0 + 0.5, "не заезжает под панель");
        // narrow 960 + панель: лента 350 → контент 318 → 294, поля 12.
        let n = layout_with_right(932.0, 280.0, 330.0);
        assert_eq!(n.width, 294.0);
        assert_eq!(n.side, NARROW_SIDE);
        assert!(n.left + n.width <= 932.0);
    }

    #[test]
    fn narrow_window_adaptive_margins() {
        // 800px окно: лента 550 → контент 518 → 470.
        let l = layout(772.0, 250.0);
        assert_eq!(l.width, 470.0);
        assert!(l.left >= 0.0);
        assert!(l.left + l.width <= 772.0);
        // Очень узкое окно: поля 12, ширина меньше, ничего не выходит за пределы.
        let l2 = layout(420.0, 250.0);
        assert!(l2.side == NARROW_SIDE);
        assert!(l2.width <= 420.0);
        assert!(l2.left >= 0.0 && l2.left + l2.width <= 420.0 + 0.5);
    }

    #[test]
    fn width_never_exceeds_max_or_available() {
        for avail in [300.0_f32, 500.0, 900.0, 1252.0, 1600.0] {
            let l = layout(avail, 250.0);
            assert!(l.width <= MAX_WIDTH + 0.01);
            assert!(l.width <= avail + 0.01, "не шире доступного {avail}");
            assert!(l.left >= 0.0);
        }
    }

    #[test]
    fn feed_column_is_single_centered_column_like_composer() {
        // 1280: центральная панель 1000 − поля 32 = 968 → колонка 760, слева 104.
        let c = feed_column(968.0);
        assert_eq!(c.width, 760.0);
        assert_eq!(c.side, 24.0);
        assert!((c.left - 104.0).abs() < 0.5);
        assert!((c.left + c.width / 2.0 - 968.0 / 2.0).abs() < 0.5, "центр ленты");
        // с правой панелью 330: контент ленты 638 → 590, слева 24 (совпадает с композером 590).
        let d = feed_column(638.0);
        assert_eq!(d.width, 590.0);
        assert_eq!(d.left, 24.0);
        // 960: контент 648 → 600, слева 24.
        let n = feed_column(648.0);
        assert_eq!(n.width, 600.0);
        assert!(n.left >= 24.0);
        // narrow 350: 318 → 294, поля 12 (совпадает с композером 294).
        let w = feed_column(318.0);
        assert_eq!(w.width, 294.0);
        assert_eq!(w.side, NARROW_SIDE);
        // экстремально узкая лента (150% + правая панель): не вылезаем за available.
        let e = feed_column(181.0);
        assert!(e.width <= 181.0);
        assert_eq!(e.width, 157.0);
        // композер и лента: одна ширина и один центр (1280, сайдбар 280).
        let cl = layout(1252.0, 280.0);
        let fc = feed_column(968.0);
        assert_eq!(cl.width, fc.width);
        let composer_left_window = cl.left + PANEL_MARGIN_X;
        assert!((composer_left_window - (280.0 + FEED_MARGIN_X + fc.left)).abs() <= 1.0);
    }

    #[test]
    fn user_bubble_width_is_compact_and_right_band() {
        let w = user_bubble_width(760.0);
        assert!(w >= 760.0 * 0.62 && w <= 760.0 * 0.68, "62–68% колонки: {w}");
        assert_eq!(user_bubble_width(300.0), 220.0, "не уже ~220 px");
        assert_eq!(user_bubble_width(200.0), 200.0, "экстремально узкая лента");
        assert!(user_bubble_width(320.0) >= 220.0);
    }

    #[test]
    fn input_rows_and_height_are_bounded() {
        assert_eq!(desired_rows(""), 1);
        assert_eq!(desired_rows("одна строка"), 1);
        assert_eq!(desired_rows("a\nb\nc"), 3);
        assert_eq!(desired_rows(&"x\n".repeat(20)), INPUT_MAX_ROWS);
        assert_eq!(INPUT_MAX_ROWS, 6);
        assert!(INPUT_MAX_HEIGHT >= 6.0 * INPUT_ROW_HEIGHT);
        assert!(INPUT_MAX_HEIGHT <= 6.0 * INPUT_ROW_HEIGHT + 16.0, "дальше — внутренний скролл");
    }

    #[test]
    fn enter_sends_and_shift_enter_is_newline() {
        assert!(should_send_on_enter(true, false));
        assert!(!should_send_on_enter(true, true), "Shift+Enter — перенос строки");
        assert!(!should_send_on_enter(false, false));
        assert!(!should_send_on_enter(false, true));
    }

    #[test]
    fn model_chip_label_is_compact_by_available_width() {
        let line = "deepseek-v4.1-flash · Alibaba";
        assert_eq!(model_chip_label(line, "high", 760.0), "deepseek-v4.1-flash · Alibaba · effort high");
        assert_eq!(model_chip_label(line, "high", 600.0), "deepseek-v4.1-flash · Alibaba · effort high");
        assert_eq!(model_chip_label(line, "high", 470.0), "deepseek-v4.1-flash · effort high");
        assert_eq!(model_chip_label(line, "high", 294.0), "deepseek-v4.1-flash · high");
        assert_eq!(model_chip_label(line, "", 294.0), "deepseek-v4.1-flash · —");
        assert_eq!(model_chip_label("only-model", "high", 760.0), "only-model · effort high");
    }

}

#[cfg(test)]
mod ur06_tests {
    use super::*;

    #[test]
    fn ur06_narrow_zoom_matrix() {
        // main.rs min_inner_size=900; zoom 1.5 → 600pt; sidebar 300 + right 340.
        assert!(feed_needs_relief(600.0, 300.0, 340.0)); // -40
        assert!(feed_needs_relief(640.0, 300.0, 340.0)); // 960@150% → 0
        assert!(feed_needs_relief(768.0, 300.0, 340.0)); // 1152@150% → 128
        assert!(!feed_needs_relief(853.0, 300.0, 340.0)); // 1280@150% → 213
        assert!(!feed_needs_relief(900.0, 300.0, 0.0)); // без правой панели
        assert_eq!(central_width(640.0, 300.0, 340.0), 0.0);
    }

    #[test]
    fn ur06_headless_layout_gate_960_1024_1280_at_150_percent() {
        // Physical viewport widths at 150% → logical points. Gate: panel sum
        // never exceeds width and feed stays >0 (in fact >=200pt) for every
        // sidebar/right/drawer combination, including T-375 merged tabs state
        // (tabs are top panels and never consume horizontal width).
        for physical in [960.0_f32, 1024.0, 1280.0] {
            let logical = physical / 1.5;
            for sidebar_open in [false, true] {
                for drawer_open in [false, true] {
                    for right_open in [false, true] {
                        let p = adaptive_layout(
                            logical, 300.0, 340.0, sidebar_open, drawer_open, right_open,
                        );
                        let panel_sum = p.inline_sidebar_w + p.inline_right_w;
                        assert!(
                            panel_sum <= logical + 0.01,
                            "physical={physical} logical={logical} panels={panel_sum}"
                        );
                        assert!(
                            p.feed_w > 0.0 && p.feed_w >= MIN_FEED_CENTRAL - 0.01,
                            "physical={physical} logical={logical} mode=({:?},{:?}) feed={}",
                            p.sidebar_mode, p.right_mode, p.feed_w
                        );
                        assert!(
                            p.inline_sidebar_w + p.inline_right_w + p.feed_w <= logical + 0.01
                        );
                        // 960/1024 logical are below drawer breakpoint; only inline ≤1100pt.
                        if logical < DRAWER_BREAKPOINT {
                            assert_ne!(p.sidebar_mode, SidebarMode::Inline);
                        }
                    }
                }
            }
        }
    }

    #[test]
    fn ur06_kill_criterion_900x600_at_150_percent_feed_ge_200() {
        let logical = 900.0 / 1.5; // 600pt
        for sidebar_open in [false, true] {
            for drawer_open in [false, true] {
                for right_open in [false, true] {
                    let p = adaptive_layout(
                        logical, 300.0, 340.0, sidebar_open, drawer_open, right_open,
                    );
                    assert!(
                        p.feed_w >= 200.0,
                        "kill criterion: 900x600@150% feed {}pt <200 (right={right_open}, drawer={drawer_open})",
                        p.feed_w
                    );
                    assert!(p.feed_w > 0.0);
                }
            }
        }
        let open_right = adaptive_layout(logical, 300.0, 340.0, true, false, true);
        assert_eq!(open_right.sidebar_mode, SidebarMode::Hidden);
        assert_eq!(open_right.right_mode, RightMode::Inline);
        assert_eq!(open_right.feed_w, 260.0);
    }

    #[test]
    fn ur06_wide_sidebar_inline_and_collapsible_state() {
        let wide = adaptive_layout(1280.0, 300.0, 340.0, true, false, true);
        assert_eq!(wide.sidebar_mode, SidebarMode::Inline);
        assert_eq!(wide.right_mode, RightMode::Inline);
        assert_eq!(wide.feed_w, 640.0);
        let collapsed = adaptive_layout(1280.0, 300.0, 340.0, false, false, true);
        assert_eq!(collapsed.sidebar_mode, SidebarMode::Hidden);
        assert_eq!(collapsed.feed_w, 940.0);
        let narrow_drawer = adaptive_layout(900.0, 300.0, 340.0, true, true, false);
        assert_eq!(narrow_drawer.sidebar_mode, SidebarMode::Drawer);
        assert_eq!(narrow_drawer.inline_sidebar_w, 0.0);
        assert_eq!(narrow_drawer.feed_w, 900.0);
        // Extreme narrow with both overlays: inline sum still leaves positive feed.
        let tiny = adaptive_layout(400.0, 300.0, 340.0, true, true, true);
        assert_eq!(tiny.sidebar_mode, SidebarMode::Drawer);
        assert_eq!(tiny.right_mode, RightMode::Hidden);
        assert_eq!(tiny.feed_w, 400.0);
    }

    #[test]
    fn ur08_estimated_cpl_at_760_and_680() {
        assert_eq!(estimated_cpl(MAX_WIDTH), 88.0);
        assert_eq!(estimated_cpl(PROSE_COMFORT_WIDTH), 79.0);
        assert!(PROSE_COMFORT_WIDTH < MAX_WIDTH);
    }

    #[test]
    fn ur06_egui_headless_panels_never_starve_feed() {
        // Actual egui headless pass: inline panel widths from the guard leave a
        // central feed; this is the runtime-panel part of the layout gate.
        for physical in [960.0_f32, 1024.0, 1280.0] {
            let logical = physical / 1.5;
            for sidebar_open in [false, true] {
                for right_open in [false, true] {
                    let plan = adaptive_layout(
                        logical, 300.0, 340.0, sidebar_open, false, right_open,
                    );
                    let ctx = egui::Context::default();
                    let mut raw = egui::RawInput::default();
                    raw.screen_rect = Some(egui::Rect::from_min_size(
                        egui::pos2(0.0, 0.0),
                        egui::vec2(logical, 600.0),
                    ));
                    let mut panel_sum = 0.0_f32;
                    let mut feed_w = 0.0_f32;
                    let out = ctx.run_ui(raw, |ui| {
                        if plan.sidebar_mode == SidebarMode::Inline {
                            let p = egui::Panel::left("gate-sidebar")
                                .resizable(false)
                                .exact_size(plan.inline_sidebar_w)
                                .show(ui, |ui| {
                                    ui.label("sidebar");
                                });
                            panel_sum += p.response.rect.width();
                        }
                        if plan.right_mode == RightMode::Inline {
                            let p = egui::Panel::right("gate-right")
                                .resizable(false)
                                .exact_size(plan.inline_right_w)
                                .show(ui, |ui| {
                                    ui.label("right");
                                });
                            panel_sum += p.response.rect.width();
                        }
                        let _ = egui::CentralPanel::default().show(ui, |ui| {
                            feed_w = ui.available_width();
                        });
                    });
                    out.drop_without_applying_deltas();
                    assert!(
                        panel_sum <= logical + 0.5,
                        "headless physical={physical} logical={logical} panels={panel_sum}"
                    );
                    assert!(
                        feed_w > 0.0,
                        "headless feed must be positive physical={physical} logical={logical}"
                    );
                    assert!(
                        feed_w >= 100.0,
                        "headless feed unexpectedly tiny: {feed_w} ({physical}@{sidebar_open},{right_open})"
                    );
                }
            }
        }
    }
}
