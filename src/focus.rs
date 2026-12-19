//! BUG-010 / task-51 (D-77): авто-сворачивание окна при переходе фокуса на другое окно.
//!
//! Чистая машина состояний для `viewport().focused`:
//! - при переходе `Some(true) → Some(false)` — `Minimize` (один раз; повторные `false` — no-op);
//! - `None` (нет данных на старте/в фоне) и первый `Some(false)` — не трогаем (не ловим старт);
//! - `guard` (нативный файловый диалог / открытое своё попап-меню / идущий прогон или
//!   pending) блокирует сворачивание;
//! - `already_minimized` — не шлём команду повторно;
//! - `enabled=false` — для `--screenshot`, bench (E-001), `HERNESS_UI_NO_AUTOMIN=1`.
//! Возврат из свёрнутого состояния делает ОС (клик по taskbar/alt-tab), мы не дёргаем restore:
//! при возврате фокуса `Some(true)` состояние снова готово к следующему сворачиванию.

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum FocusAction {
    None,
    Minimize,
}

#[derive(Clone, Debug)]
pub struct AutoMinimize {
    enabled: bool,
    prev_focused: Option<bool>,
    guard: bool,
}

impl AutoMinimize {
    pub fn new(enabled: bool) -> Self {
        Self {
            enabled,
            prev_focused: None,
            guard: false,
        }
    }

    pub fn is_enabled(&self) -> bool {
        self.enabled
    }

    /// T-380: change the opt-in setting at runtime; restart focus tracking so
    /// enabling from Settings can never trigger on a stale pre-toggle transition.
    pub fn set_enabled(&mut self, enabled: bool) {
        if self.enabled != enabled {
            self.enabled = enabled;
            self.prev_focused = None;
        }
    }

    /// Нативный файловый диалог открыт или открыто своё попап-меню → не сворачивать.
    pub fn set_guard(&mut self, guard: bool) {
        self.guard = guard;
    }

    pub fn guard(&self) -> bool {
        self.guard
    }

    /// Наблюдение фокуса окна: `focused` = `viewport().focused`, `already_minimized` =
    /// `viewport().minimized == Some(true)`.
    pub fn observe(&mut self, focused: Option<bool>, already_minimized: bool) -> FocusAction {
        if !self.enabled {
            return FocusAction::None;
        }
        match focused {
            // Нет данных (старт/платформа не сообщает) — не меняем состояние и не сворачиваем.
            None => FocusAction::None,
            Some(true) => {
                self.prev_focused = Some(true);
                FocusAction::None
            }
            Some(false) => {
                let was_focused = self.prev_focused == Some(true);
                self.prev_focused = Some(false);
                if was_focused && !self.guard && !already_minimized {
                    FocusAction::Minimize
                } else {
                    FocusAction::None
                }
            }
        }
    }
}

/// BUG-017 / D-90: guard авто-сворачивания. Пока идёт прогон или показана pending-карточка
/// (`running_cell.is_some()`), окно не сворачиваем: иначе завершение/ошибка не видно до
/// восстановления, а `ask finish` приходит с задержкой (444800 мс в инциденте 19:38).
pub fn auto_minimize_guard(native_dialog_open: bool, plus_menu_open: bool, running: bool) -> bool {
    native_dialog_open || plus_menu_open || running
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn startup_none_and_initial_unfocused_do_not_minimize() {
        let mut m = AutoMinimize::new(true);
        assert_eq!(m.observe(None, false), FocusAction::None);
        assert_eq!(m.observe(None, false), FocusAction::None);
        // окно ещё ни разу не было в фокусе — ложный первый false не сворачивает
        assert_eq!(m.observe(Some(false), false), FocusAction::None);
        assert_eq!(m.observe(Some(false), false), FocusAction::None);
    }

    #[test]
    fn focused_then_unfocused_minimizes_once() {
        let mut m = AutoMinimize::new(true);
        assert_eq!(m.observe(Some(true), false), FocusAction::None);
        assert_eq!(m.observe(Some(false), false), FocusAction::Minimize);
        assert_eq!(m.observe(Some(false), false), FocusAction::None, "повторный false — no-op");
        assert_eq!(m.observe(None, false), FocusAction::None);
        assert_eq!(m.observe(Some(false), false), FocusAction::None);
    }

    #[test]
    fn dialog_guard_blocks_and_resumes_after_focus_cycle() {
        let mut m = AutoMinimize::new(true);
        assert_eq!(m.observe(Some(true), false), FocusAction::None);
        m.set_guard(true); // нативный файловый диалог / plus-меню открыты
        assert_eq!(m.observe(Some(false), false), FocusAction::None, "guard блокирует");
        m.set_guard(false);
        assert_eq!(m.observe(Some(false), false), FocusAction::None, "после guard нет перехода true→false");
        // диалог закрыт, фокус вернулся, затем снова ушли — теперь сворачиваем
        assert_eq!(m.observe(Some(true), false), FocusAction::None);
        assert_eq!(m.observe(Some(false), false), FocusAction::Minimize);
    }

    #[test]
    fn already_minimized_and_disabled_never_minimize() {
        let mut m = AutoMinimize::new(true);
        assert_eq!(m.observe(Some(true), false), FocusAction::None);
        assert_eq!(m.observe(Some(false), true), FocusAction::None, "уже свёрнуто ОС");
        // disabled (screenshot/bench/NO_AUTOMIN)
        let mut off = AutoMinimize::new(false);
        assert!(!off.is_enabled());
        assert_eq!(off.observe(Some(true), false), FocusAction::None);
        assert_eq!(off.observe(Some(false), false), FocusAction::None);
    }

    #[test]
    fn alt_tab_cycle_can_minimize_again_after_restore() {
        let mut m = AutoMinimize::new(true);
        assert_eq!(m.observe(Some(true), false), FocusAction::None);
        assert_eq!(m.observe(Some(false), false), FocusAction::Minimize);
        assert_eq!(m.observe(Some(false), true), FocusAction::None);
        // вернулись в окно (ОС восстановила/alt-tab)
        assert_eq!(m.observe(Some(true), false), FocusAction::None);
        assert_eq!(m.observe(Some(false), false), FocusAction::Minimize);
    }

    #[test]
    fn plus_menu_guard_is_same_as_dialog_guard() {
        let mut m = AutoMinimize::new(true);
        m.set_guard(true); // plus_menu_open
        assert!(m.guard());
        assert_eq!(m.observe(Some(true), false), FocusAction::None);
        assert_eq!(m.observe(Some(false), false), FocusAction::None);
        m.set_guard(false);
        assert!(!m.guard());
        assert_eq!(m.observe(Some(true), false), FocusAction::None);
        assert_eq!(m.observe(Some(false), false), FocusAction::Minimize);
    }

    #[test]
    fn running_guard_blocks_auto_minimize_until_run_ends() {
        // D-90/BUG-017: guard «running_cell.is_some()» не даёт свернуть окно во время прогона,
        // а после завершения прогона для нового сворачивания нужен новый цикл фокуса.
        let mut m = AutoMinimize::new(true);
        assert_eq!(m.observe(Some(true), false), FocusAction::None);
        m.set_guard(auto_minimize_guard(false, false, true));
        assert!(m.guard());
        assert_eq!(
            m.observe(Some(false), false),
            FocusAction::None,
            "running/pending guard блокирует сворачивание"
        );
        assert_eq!(
            m.observe(Some(false), false),
            FocusAction::None,
            "повторный false при активном прогоне — no-op"
        );
        // прогон завершился: guard снят, но фокус уже false → без нового true→false не сворачиваем
        m.set_guard(auto_minimize_guard(false, false, false));
        assert_eq!(m.observe(Some(false), false), FocusAction::None);
        assert_eq!(m.observe(Some(true), false), FocusAction::None);
        m.set_guard(auto_minimize_guard(false, false, true));
        assert_eq!(m.observe(Some(false), false), FocusAction::None);
        m.set_guard(auto_minimize_guard(false, false, false));
        assert_eq!(m.observe(Some(true), false), FocusAction::None);
        assert_eq!(m.observe(Some(false), false), FocusAction::Minimize);
    }

    #[test]
    fn auto_minimize_guard_combinations() {
        assert!(!auto_minimize_guard(false, false, false));
        assert!(auto_minimize_guard(true, false, false));
        assert!(auto_minimize_guard(false, true, false));
        assert!(auto_minimize_guard(false, false, true));
        assert!(auto_minimize_guard(true, true, true));
    }
}
