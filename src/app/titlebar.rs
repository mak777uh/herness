//! T-506: собственный тёмный заголовок окна herness (без системной белой полосы).
//!
//! Рисуем внутри egui: название, значок, кнопки «Свернуть», «Развернуть/Восстановить»,
//! «Полный экран» и «Закрыть». Команды уходят через стандартный ViewportCommand.
//! На Windows верхняя полоса остаётся нативной (WS_CAPTION), поэтому перетаскивание,
//! двойной клик, Aero Snap и изменение размера работают; тёмный цвет задаём DWM атрибутами.

use eframe::egui::{self, Color32, FontId, Layout, Margin, RichText};
use herness_ui::theme;

pub const TITLEBAR_H: f32 = 32.0;

#[derive(Default)]
pub struct RoomTitleBar;

/// Чистая функция: какие команды окна должны быть отправлены по нажатию.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ChromeAction {
    Minimize,
    ToggleMaximize,
    ToggleFullscreen,
    Close,
}

/// Действие по кнопке заголовка (без побочных эффектов; проверяется тестами).
pub fn command_for(action: ChromeAction, maximized: bool, fullscreen: bool) -> egui::ViewportCommand {
    match action {
        ChromeAction::Minimize => egui::ViewportCommand::Minimized(true),
        ChromeAction::ToggleMaximize => egui::ViewportCommand::Maximized(!maximized),
        ChromeAction::ToggleFullscreen => egui::ViewportCommand::Fullscreen(!fullscreen),
        ChromeAction::Close => egui::ViewportCommand::Close,
    }
}

/// Подпись кнопки максимизации по текущему состоянию окна.
pub fn maximize_label(maximized: bool) -> &'static str {
    if maximized { "Восстановить" } else { "Развернуть" }
}

/// Подсказка (tooltip) для кнопки максимизации.
pub fn maximize_tooltip(maximized: bool) -> &'static str {
    if maximized { "Восстановить окно" } else { "Развернуть окно" }
}

impl RoomTitleBar {
    pub fn new() -> Self { Self::default() }

    /// Нарисовать заголовок (высота TITLEBAR_H) и отправить команды окна.
    /// Возвращает высоту полосы, чтобы её можно было вычесть из доступной площади.
    ///
    /// Кастомная полоса рисует кнопки внутри окна; системная декорация отключена
    /// в `main.rs`, поэтому белой рамки Windows над контентом больше нет.
    /// Верхняя полоса перетаскиваема через `ViewportCommand::StartDrag` ниже.
    pub fn show(&mut self, ui: &mut egui::Ui) -> f32 {
        let ctx = ui.ctx().clone();
        let vp = ctx.input(|i| i.viewport().clone());
        let maximized = vp.maximized.unwrap_or(false);
        let fullscreen = vp.fullscreen.unwrap_or(false);

        let bar = egui::Panel::top("herness-titlebar")
            .exact_size(TITLEBAR_H)
            .frame(
                egui::Frame::new()
                    .fill(theme::BG)
                    .inner_margin(Margin::symmetric(10, 0)),
            )
            .show(ui, |ui| {
                ui.horizontal_centered(|ui| {
                    // Название слева + перетаскивание окна за свободную часть полосы.
                    let drag = ui
                        .add(
                            egui::Label::new(
                                RichText::new("≡  herness — комната")
                                    .size(12.5)
                                    .color(theme::TEXT2),
                            )
                            .sense(egui::Sense::click_and_drag()),
                        )
                        .on_hover_text("Перетащить окно (двойной клик — развернуть/восстановить)");
                    if drag.dragged() {
                        ctx.send_viewport_cmd(egui::ViewportCommand::StartDrag);
                    }
                    if drag.double_clicked() {
                        ctx.send_viewport_cmd(command_for(ChromeAction::ToggleMaximize, maximized, fullscreen));
                    }
                    // Свободная часть полосы тоже перетаскивает окно.
                    let rest = ui.allocate_response(ui.available_size(), egui::Sense::click_and_drag());
                    if rest.dragged() {
                        ctx.send_viewport_cmd(egui::ViewportCommand::StartDrag);
                    }
                    if rest.double_clicked() {
                        ctx.send_viewport_cmd(command_for(ChromeAction::ToggleMaximize, maximized, fullscreen));
                    }
                    ui.with_layout(Layout::right_to_left(egui::Align::Center), |ui| {
                        ui.spacing_mut().item_spacing.x = 2.0;
                        let close = chrome_button(ui, "×", "Закрыть", theme::DANGER, 44.0);
                        let fs = chrome_button(
                            ui,
                            "◱",
                            if fullscreen { "Выйти из полного экрана" } else { "Полный экран" },
                            theme::TEXT2,
                            40.0,
                        );
                        let max = chrome_button(
                            ui,
                            if maximized { "❐" } else { "□" },
                            maximize_tooltip(maximized),
                            theme::TEXT2,
                            40.0,
                        );
                        let min = chrome_button(ui, "−", "Свернуть", theme::TEXT2, 40.0);
                        if min.clicked() { ctx.send_viewport_cmd(command_for(ChromeAction::Minimize, maximized, fullscreen)); }
                        if max.clicked() {
                            if fullscreen {
                                ctx.send_viewport_cmd(egui::ViewportCommand::Fullscreen(false));
                            }
                            ctx.send_viewport_cmd(command_for(ChromeAction::ToggleMaximize, maximized, fullscreen));
                        }
                        if fs.clicked() { ctx.send_viewport_cmd(command_for(ChromeAction::ToggleFullscreen, maximized, fullscreen)); }
                        if close.clicked() { ctx.send_viewport_cmd(command_for(ChromeAction::Close, maximized, fullscreen)); }
                    });
                });
            });
        TITLEBAR_H
    }
}

fn chrome_button(ui: &mut egui::Ui, glyph: &str, tooltip: &str, color: Color32, width: f32) -> egui::Response {
    let btn = egui::Button::new(RichText::new(glyph).size(15.0).color(color))
        .frame(false)
        .min_size(egui::vec2(width, TITLEBAR_H - 2.0));
    ui.add(btn).on_hover_text(tooltip)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn minimize_command_is_typed() {
        assert_eq!(
            command_for(ChromeAction::Minimize, false, false),
            egui::ViewportCommand::Minimized(true)
        );
    }

    #[test]
    fn maximize_toggles_state() {
        assert_eq!(
            command_for(ChromeAction::ToggleMaximize, false, false),
            egui::ViewportCommand::Maximized(true)
        );
        assert_eq!(
            command_for(ChromeAction::ToggleMaximize, true, false),
            egui::ViewportCommand::Maximized(false)
        );
        assert_eq!(maximize_label(true), "Восстановить");
        assert_eq!(maximize_label(false), "Развернуть");
    }

    #[test]
    fn fullscreen_and_close_commands() {
        assert_eq!(
            command_for(ChromeAction::ToggleFullscreen, true, false),
            egui::ViewportCommand::Fullscreen(true)
        );
        assert_eq!(
            command_for(ChromeAction::ToggleFullscreen, false, true),
            egui::ViewportCommand::Fullscreen(false)
        );
        assert_eq!(command_for(ChromeAction::Close, false, false), egui::ViewportCommand::Close);
    }
}
