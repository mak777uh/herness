# T-342 — D-137 Goal Map R2: live deploy/CUA (18.12.2026 ~20:05–20:08 MSK)

**PASS live.** UI `herness-ui-rs` local commit `925d08b` (parent `ca2d246`); main report/evidence `65d5dbc5`; CI `50344770648` gates success. Report: `lab/reports/T-342-GOAL-MAP-R2.md`.

## Deploy

- Independent `cargo test --release` with writable TEMP/TMP: **166 lib + 13 bin passed, 0 failed** (3 goal_graph layout + 3 UI T-342; R1 etc kept). `cargo build --release --bins` rc0; exe sha256 `3188CF908B03E1489ECCC88BB42FE1C30361F33A5FC7FE239092043077800674`.
- Active-guard: backup old T-340 exe (`herness-ui-before-T342-20261218-2005.exe`, sha `C6022258…`), old PID 21348 stopped, new PID 15636, `HERNESS_UI_GOALMAP=1` opened Goal Map automatically. `lead_cycle` after deploy OK 10 checks warn 0.
- Real owner goalmap untouched: `goalmap.json` schema `herness.goalmap.r1`, 6 goals / 13 revisions.

## Live CUA (screens `lab/tasks/T-342-evidence/live-cua/`)

1. **Tree:** tabs «Дерево» | «Карта связей», hint «32 px на уровень · рельсы-вилки · клик → карточка». Root «Понятный интерфейс…» has vertical rail + elbow to child «Три направления…» with badge «подцель · 2» and tinted capsule; next sibling «Проверяемые свидетельства…» starts at rail level 1, breadcrumb in inspector. `t342-live-tree-root.png`
2. **Map:** click «Карта связей» → horizontal layered node-link map: root on left, 4 children in column, 1 grandchild at next column, bezier edges, status dots, version; selected path accent; toolbar «Вписать / 110% / − / +»; legend hint; 6 real goals fit in left pane. `t342-live-map-root.png`
3. Click node «Понятный интерфейс…» → same right inspector (done_when/tasks/evidence), selected node border accent, path from root accent; breadcrumb includes that node. `t342-live-map-selected-child.png`
4. Switch back to «Дерево» → **same selection persisted**; rail selected row visible. `t342-live-tree-selected-child.png`
5. In map click root `−` → root collapses to card with `+4 подцели`, canvas clears; click `+` → branch and child edges restored. `t342-live-map-collapsed-root.png`
6. Click `+` zoom → 126% (content larger); click «Вписать» → 110% restored. Pan/double-click were exercised in room-ui temp UI tests, not separately by lead.

## Scope / limitations

- Read-only map (click selects; edit/history/open in same inspector); no schema change, no new deps/network, no radial/force/drag; no UI write side effects. Tree/map selection and collapse shared.
- Room-ui temp screenshots at 1477×1014 and 1280×900 + 10-node dense fixture are in evidence; live CUA by lead at 1477×1014 only. R1 edit/history/conflict/restore functions not re-edited live in this pass (existing tests pass, same right inspector).
- `ui_impact=yes`; `ui_evidence` recorded on T-342 close (this live pass). QF-hold T-317/T-318 unchanged. Owner can now click «Карта связей» in the open UI.
