# T-339 — Goal Map R1: live deploy/CUA verification (18.12.2026 ~09:59–10:04 MSK)

**PASS live** for D-131/D-133 first real goal map slice. Implementation: room-ui, `herness-ui-rs` local commit **`bb7d12a`** (parent `dece048`); main report `lab/reports/T-339-GOALMAP-R1.md`, commit `510a8cf2`; contract GOALMAP-R1.md in UI repo.

## Deploy

- Rebuilt via `cargo test --release` (154 lib + 8 bin pass) and `cargo build --release --bins` with writable TEMP/TMP (`C:\111\herness-lab\tmp\t339-test-temp`; default TEMP caused 47 fs-permission test failures, not a code regression).
- New exe `C:\Users\Admin\herness-ui\herness-ui.exe` SHA256 `4787F55209DFFBB61617E725D56DBA14C50FF2897E477F0F291B1E30D756F6FD` (29,401,806 bytes); previous exe SHA `2F3F56E2…` backed up to `C:\111\herness-lab\reports\ui-backups\herness-ui-before-T339-20261218-0945.exe`.
- Active-guard stop old PID 32580, copy exe/cli, start PID 30692 with temporary `HERNESS_UI_GOALMAP=1` (opens the map for the owner; the env is not persistent in the OS). `lead_cycle` at deploy time: OK; UI HEAD bb7d12a source/build fresh.
- The window briefly screenshotted blank while the display had gone into standby; waking the display with a tiny system pointer move restored rendering. Old and new exe both behaved the same; this was **not** a T-339 regression. A temporary rollback was made during diagnosis, then T-339 was redeployed. At ~17:00 next day the UI process was not running (owner closed it); installed exe remains T-339 and `ui-deploy` is current. `herness-cli --bridge` was used to restore bridge 8790 for readiness; `lead_cycle` then OK (warn ui-process, e2e age).

## Real seed (not demo data)

`C:\Users\Admin\AppData\Local\herness-ui\data\goalmap.json`, schema `herness.goalmap.r1`, project `main` «Главная». Seed source `lab/tasks/T-339-evidence/live-cua/seed-goalmap-real-r1.json`, `lab/tasks/T-339-evidence/live-cua/goalmap-after-live.json`.

- Root `g-root`: history imported from `docs/GOAL.md` R1–R5 (owner), plus agent v6 changing only `next_step` to open the goal map to the owner. Full R5 wording preserved; `done_when` is the seed's explicit derived criterion (owner can edit it).
- 5 subgoals created by the agent from real D-131..D-133 work: `g-ui` (active, child `g-ui-design` done by T-337 evidence), `g-trust` (active), `g-impact` (active), `g-bc-audit` (done by T-338 evidence). Total before live edit: 6 goals / 11 revisions.
- **Owner live edit (through UI):** opened root edit form (v6→v7), appended to `next_step`: «Владелец смотрит карту.», filled required `why`, clicked «Сохранить как v7». Result: toast «Сохранено: v7 · владелец»; root badge v7 owner; history 7 versions; v7 shows «было → стало» for next_step; source file now has 12 revisions, root latest v7 owner at `2026-12-18T07:02:53Z`. All old revisions intact.
- **External agent revision (same on-disk contract, author=agent):** appended `g-ui` v2 changing only `next_step` to «T-339 развёрнут и live-CUA проверен: карта целей доступна владельцу; дальше — комментарии владельца и следующий UI-срез.» with a non-empty `why`. Open UI picked it up by mtime: notice «Карта перечитана с диска: +1 рев. · последний автор — агент»; tree row g-ui became v2 · агент without restart. File now 16,843 bytes. Backup before that revision: `lab/tasks/T-339-evidence/live-cua/goalmap-before-agent-rev.json`.
- No fake demo goals in production: initial absent-file state is honest per source; seed was written explicitly as real data before first launch. Only the default `main` project was seeded.

## Live CUA sequence (screens in `lab/tasks/T-339-evidence/live-cua/`)

1. Launch → goal map auto-opens: «Карта целей · Главная · 6 целей · 11 ревизий»; pinned root «… · в работе · v6 · агент · 2026-12-18 09:45», «1 из 4 подцелей»; compact tree with statuses/done counts; right inspector. `t339-live-main.png`
2. Click row «Проверяемые свидетельства и границы» → inspector changes to that goal (v1 agent, next_step, done_when, tasks). `t339-live-trust-selected.png`
3. Click pinned «Открыть» → inspector root; scroll inside inspector → «История формулировки · 7 версий», v7 owner, why, diff «было → стало». `t339-live-root-history.png`
4. Click «Изменить» → owner edit form v6→v7; fill next_step via clipboard paste and why; save → toast, v7 visible, history diff. `t339-live-owner-saved-v7.png`, `t339-live-after-save-top.png`
5. External append g-ui v2 via atomic JSON write → UI reload notice and v2 row. `t339-live-external-reload.png`

## Limitations / not proven live

- `Conflict`/stale expected_revision, add-child UI click, corrupt-file fail-closed are covered by unit tests (9 goal_map) and not separately clicked live here; `+Подцель` button visible.
- No reparenting/deletion/automatic task-goal linking/structured evidence checking; those are outside R1.
- Test harness must use writable TEMP/TMP on this host; documented in UI contract GOALMAP-R1.md.
- The owner has not yet given feedback; this is lead/self-test under D-129/D-133. No new powers/network; QF-hold T-317/T-318 unchanged.

**Next:** owner opens «Карта целей» and comments; after feedback — link tasks/evidence, conflict live-check if wanted; H-BC-01 remains a separate future research pilot.
