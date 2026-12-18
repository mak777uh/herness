# T-340 — GTD «Входящие» R1: live deploy/CUA (18.12.2026 ~18:35 MSK)

**PASS live display/deploy** for D-135 R1. UI `herness-ui-rs` local commit **`ca2d246`** (parent `bb7d12a`); main `ebd4ed1f` CI gates success. Room-ui report `lab/reports/T-340-GTD-INBOX-R1.md`.

## Deploy

- Independent `cargo test --release` with writable TEMP: 163 lib + 10 bin pass; `cargo build --release --bins`: rc0. Exe `C:\Users\Admin\herness-ui\herness-ui.exe` SHA256 `C6022258CF37A36492F8AE1A2293A058916DAC437F007B02D798BEDDC9FDE36F`.
- Active-guard: backed up T-339 exe (`herness-ui-before-T340-20261218-1835.exe`, sha `4787F552…`), stopped PID 17380, started PID 21348 with temporary `HERNESS_UI_GTD=1` (auto-opens Входящие for the owner). `lead_cycle` at deploy: OK.
- Board file near 1 MiB: changed `TaskBoard.save` indent 1→0 (one line per value, deterministic) to restore headroom; board size 976,565 bytes after resave; contracts 95/95 pass.

## Real seed

`C:\Users\Admin\AppData\Local\herness-ui\data\gtd.json`, schema `herness.gtd.r1`, 2 real owner comments and 2 main-agent decisions (no synthetic demo):
1. `in-20261218-1745-gtd-pipeline` — owner GTD message → decision outcome `subgoal`, refs `g-root`, `T-340`, why → docs/GTD-HERNESS-R0.md / R1-T-340.
2. `in-20261218-1656-repo-links` — owner advice to give external models repo link → decision outcome `reference`, why D-134.
Snapshots: `lab/tasks/T-340-evidence/live-cua/seed-gtd-real-r1.json`, `gtd-after-live.json`.

## Live CUA (screens `lab/tasks/T-340-evidence/live-cua/`)

- Window 1477×1014 auto-opened: «Входящие · 2 записей · 0 ждут разбора · 2 решений»; quick-capture field; list newest-first; row1 selected → inspector: raw text, «владелец · 2026-12-18 14:45 · сырая запись · status новое», one decision «подцель · текущее · агент · 18:12 14:50», why + refs.
- Click row2 «Внешним моделям…» → selected, inspector shows `справка` decision D-134; click row1 text works as selection. No issue observed (first click was maybe off text; later text clicks confirmed).
- `t340-live-inbox.png` (row1 selected), `t340-live-reference-row.png` (row2 selected).
- Capture Enter/button and external triage reload with preserved draft were exercised by room-ui temp UI tests (screens/report); not re-clicked live by lead (no junk records added to production inbox).

## Scope / limitations

R1 = quick capture + inbox list/detail + append-only triage decision display only. No chat auto-capture, no owner triage UI, no task/goal creation from inbox, no workers/auto-pool/acceptance; goal_refs/task_refs are plain strings. No new powers/network. QF-hold T-317/T-318 unchanged. Active UI now running PID 21348; owner can close/comment.

## Next

R2: task passport + context pack, link triage outcome to real goal/task; then R3 auto-pool + 2 worker slots (owner-approved) + acceptance.
