# T-495 — Automation timers tab (herness-ui-rs)

Owner request (19.12 ~21:55): in herness-ui add new button «Задачи автоматизации» next to goals/inbox/knowledge buttons; timers tied to concrete agent (session); opening chat with agent shows all its timers; extra tab «Все агенты» shows all agents timers in human-friendly form.

Implemented in `C:\111\herness-ui-rs\src\app.rs` (commit 8481cc0, local master; note: local repo remote is github mak777uh/herness-ui, push returned 403):
- `HerenessApp` fields `automation_open: bool`, `automation_scope: u8` (0=this agent, 1=all agents), default false/0 (option HERNESS_UI_AUTOMATION=1 disabled default).
- Home button row (next to Входящие/Задачи/Заметки) adds button «Задачи автоматизации» opening modal (`self.automation_open = true`).
- `automation_ui(ctx)` modal: title «Задачи автоматизации» + total timers; switcher «Этот агент» / «Все агенты» + button «Открыть расписание»; list of ScheduleItem filtered: this agent = items whose session_id matches active_session_id() (or no session_id = general); all agents = all items, each row shows task title, agent/session title (store.session_by_id or «общий таймер»), repeat.label, next run time (or — if disabled, «уже пора» if due), runs count, enabled state; actions «включён (выключить)» / «выключен (включить)», «Запустить сейчас», «Удалить» (PendingConfirm confirmation), uses same save/run logic as ui_schedule_panel.
- Wired call `self.automation_ui(&ctx);` in update after notes_ui.
- Headless egui test `app::automation_ui_tests::automation_modal_shows_this_agent_and_all_agents_timers`: two timers (own session and other session), checks title/tabs, own visible in «Этот агент», other hidden, both visible in «Все агенты». Needs two frames (warm + settled) like notes modal.

Verification:
- `cargo +stable-x86_64-pc-windows-gnu check --release` rc=0 (after adding modal)
- `cargo +stable-x86_64-pc-windows-gnu build --release` rc=0
- `cargo +stable-x86_64-pc-windows-gnu test --release --bin herness-ui automation_ui_tests` -> 1 passed (0 failed).
- Note: MSVC toolchain lacks link.exe/build tools on this machine; gnu toolchain with mingw gcc in PATH is used; default cargo still uses msvc, use `+stable-x86_64-pc-windows-gnu` and PATH prefix for rebuilds.
- Test temp home under `C:/111/herness-ui-rs/target-t435/ui-test-tmp/automation-home-*` because system TEMP dir denies create on this host.

Not done: deployment/rebuild of running GUI (active root/GUI not touched); push to herness-ui remote 403; no live screenshot of deployed app. To see it: rebuild herness-ui.exe from C:\111\herness-ui-rs (gnu toolchain) and restart the desktop client / deploy per usual flow (owner-gated).
