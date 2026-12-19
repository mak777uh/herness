# T-380 / UI P1 focus/window autonomy + completion signal

**UI commit:** herness-ui-rs f71d2de on c8e2a7f; release exe sha256 4A926186212B1238A6BD7B3EF3ECDEBAD73D587DFF6ABDE1CCA67DF27597F24F.

**Status: PASS tested UI slice; ui_impact=yes; 2 temp-home screenshots + red→green tests. Live CUA after deploy = lead (pending).** Built on UI c8e2a7f; no active prod/root touched; no new powers/network/deps.

## Implemented

### Default OFF, persisted and visible
- `Settings in src/cells.rs gains auto_minimize: bool` (default false) and `completion_notify: bool` (default false), both `#[serde(default)]`; legacy state without fields loads OFF. Existing setting remains visible in Settings → «Окно и внимание».
- Checkboxes are wired to `store.save()`; save errors surface in `action_error. Default-OFF state persisted; on/off state reopens checked/unchanged (screenshot ON fixture).
- AutoMinimize::set_enabled` resets focus-tracking on toggle so enabling can never fire on a stale pre-toggle transition. Screenshot mode, bench, and `HERNESS_UI_NO_AUTOMIN=1` still force it off.
- Text explicitly says default off and that Alt+Tab no longer hides the window without the owner's choice.

### BUG-017 guard preserved
- `auto_minimize_step` still sets `auto_minimize_guard(native_dialog_open, plus_menu_open, running_cell.is_some()); existing guard function unchanged. Running/pending/menu/native dialog blocks minimize even with the opt-in setting ON; existing BUG-010 transitions and tests remain. No auto-minimize is performed in default arm A.

### Opt-in completion signal
- New src/attention.rs`: pure `CompletionOutcome / record_completion_signal` accounting + Windows `flash_window()` calling Win32 `FindWindowW` + `FlashWindowEx` (`FLASHW_ALL | FLASHW_TIMERNOFG`, 3 flashes) on the herness window.
- On `WorkerEvent::Finished` (success **or** error), `completion_attention_signal runs: opt-out (default) never calls OS, only increments skipped-opt-out; opt-in requests signal and records delivered vs suppressed truthfully (no fake success). No tray icon, no network, no new dependency; non-Windows returns false/suppressed; persistence errors surface in action_error.
- Internal notifications and existing run behavior unchanged.

### A/B counters
- AttentionCounters` persisted in `StateFile.attention with serde default: focus loss/return cycles for arm A (auto-min OFF) and arm B (auto-min ON), actual auto-minimize actions, completion requested/delivered/suppressed/skipped-opt-out.
- AttentionExperiment` classifies focus transitions; app records arm counters on `auto_minimize_step and persisted state, visible in Settings as an A/B counter line. No random assignment, no hidden telemetry; local state only. Sample counters render in the ON screenshot.

## Tests / evidence

- Red first: lab/tasks/T-380-evidence/t380-red.log — 4 new integration tests fail to compile (unresolved import herness_ui::attention, no fields auto_minimize/completion_notify on Settings).
- Green: cargo test --release → **195 lib + 18 bin + 4 t380_attention + 6 t385_safety integration passed, 0 failed** (cargo-test-release.log). cargo build --release --target-dir target-t360 succeeded; exe sha256 recorded in capture-manifest.json.
- 4 T-380 tests: settings default OFF + legacy JSON OFF; A/B counters and default arm does not auto-minimize; BUG-017 guard blocks during running/menu and disabled instance never minimizes; completion opt-out/opt-in delivered/suppressed counts.
- 2 temp-home screenshots (synthetic template; no production data): screens/settings-attention-off.png and screens/settings-attention-on.png; capture-manifest.json records settings values (None/absent → default OFF vs true/true persisted) and sample A/B counters. Exe used is the fresh release build from this working tree.
- Capture script: lab/tasks/T-380-evidence/capture_t380.py. Note first screenshot attempt hit a transient timeout; retry succeeded with identical build; raw screenshots are kept outside the repo in herness-lab temp.

## Limitations / not claimed

- Live CUA before/after is lead's after deploy; OS FlashWindowEx delivery was compiled and pure logic tested, not live-observed in this delegated session. No toast/tray implementation (FlashWindowEx chosen as minimal opt-in). No CI claim. No change to T-347/T-385/T-379; no active prod/root; no new powers/agents/network; no redesign. A/B counters are local measurement counters, not a randomized trial. FindWindowW` targets the titled herness window; multiple simultaneous herness windows are not disambiguated (single-window app assumption).
