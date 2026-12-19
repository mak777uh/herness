//! T-380 / UR-01/UR-02: window autonomy is opt-in (default no auto-minimize),
//! completion reaches attention via an opt-in OS signal (FlashWindowEx), and
//! A/B focus/restore plus completion counters are persisted for measurement.
//! No new powers, no network, no destructive action; BUG-017 guard stays.

use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, Default, Serialize, Deserialize, PartialEq, Eq)]
#[serde(default)]
pub struct AttentionCounters {
    /// A = auto-minimize OFF (default): focus-loss/focus-return cycles.
    pub focus_losses_auto_off: u64,
    pub restore_cycles_auto_off: u64,
    /// B = auto-minimize ON (opt-in): same cycles, plus actual minimize actions.
    pub focus_losses_auto_on: u64,
    pub restore_cycles_auto_on: u64,
    pub auto_minimize_actions: u64,
    pub completion_requested: u64,
    pub completion_delivered: u64,
    pub completion_suppressed: u64,
    pub completion_skipped_opt_out: u64,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum FocusCycleEvent {
    None,
    FocusLost,
    FocusRestored,
}

#[derive(Clone, Debug, Default)]
pub struct AttentionExperiment {
    prev_focused: Option<bool>,
}

impl AttentionExperiment {
    /// Classify viewport focus transitions for A/B counting. Counters are only
    /// recorded by the app after this classification; None/initial false do not count.
    pub fn observe_focus(&mut self, focused: Option<bool>, _auto_minimize_enabled: bool) -> FocusCycleEvent {
        let event = if focused == Some(false) && self.prev_focused == Some(true) {
            FocusCycleEvent::FocusLost
        } else if focused == Some(true) && self.prev_focused == Some(false) {
            FocusCycleEvent::FocusRestored
        } else {
            FocusCycleEvent::None
        };
        self.prev_focused = focused;
        event
    }
}

pub fn record_focus_event(counters: &mut AttentionCounters, auto_minimize_enabled: bool, event: FocusCycleEvent) {
    match (auto_minimize_enabled, event) {
        (true, FocusCycleEvent::FocusLost) => counters.focus_losses_auto_on += 1,
        (false, FocusCycleEvent::FocusLost) => counters.focus_losses_auto_off += 1,
        (true, FocusCycleEvent::FocusRestored) => counters.restore_cycles_auto_on += 1,
        (false, FocusCycleEvent::FocusRestored) => counters.restore_cycles_auto_off += 1,
        _ => {}
    }
}

pub fn record_minimize_action(counters: &mut AttentionCounters) {
    counters.auto_minimize_actions += 1;
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CompletionOutcome {
    SkippedOptOut,
    Delivered,
    Suppressed,
}

/// Opt-in completion signal accounting. When opt-out (default), the OS is not
/// asked and only the skipped counter moves. When opted in, requested increments
/// and delivered/suppressed reflects the actual FlashWindowEx return; no false success.
pub fn record_completion_signal(
    opt_in: bool,
    delivered_by_os: bool,
    counters: &mut AttentionCounters,
) -> CompletionOutcome {
    if !opt_in {
        counters.completion_skipped_opt_out += 1;
        return CompletionOutcome::SkippedOptOut;
    }
    counters.completion_requested += 1;
    if delivered_by_os {
        counters.completion_delivered += 1;
        CompletionOutcome::Delivered
    } else {
        counters.completion_suppressed += 1;
        CompletionOutcome::Suppressed
    }
}

/// Opt-in OS completion signal: flash the main herness window via Win32
/// FlashWindowEx. No tray icon/network/new dependency; non-Windows is false.
#[cfg(windows)]
pub fn flash_window() -> bool {
    use std::ffi::c_void;
    #[repr(C)]
    struct FlashWindowInfo {
        cb_size: u32,
        hwnd: *mut c_void,
        flags: u32,
        count: u32,
        timeout: u32,
    }
    #[link(name = "user32")]
    extern "system" {
        fn FindWindowW(class_name: *const u16, window_name: *const u16) -> *mut c_void;
        fn FlashWindowEx(info: *mut FlashWindowInfo) -> i32;
    }
    const FLASHW_ALL: u32 = 0x0000_0003;
    const FLASHW_TIMERNOFG: u32 = 0x0000_000C;
    unsafe {
        let title: Vec<u16> = "herness — комната".encode_utf16().chain(std::iter::once(0)).collect();
        let hwnd = FindWindowW(std::ptr::null(), title.as_ptr());
        if hwnd.is_null() {
            return false;
        }
        let mut info = FlashWindowInfo {
            cb_size: std::mem::size_of::<FlashWindowInfo>() as u32,
            hwnd,
            flags: FLASHW_ALL | FLASHW_TIMERNOFG,
            count: 3,
            timeout: 0,
        };
        FlashWindowEx(&mut info) != 0
    }
}

#[cfg(not(windows))]
pub fn flash_window() -> bool {
    false
}
