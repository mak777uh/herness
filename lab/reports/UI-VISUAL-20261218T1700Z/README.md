# UI-VISUAL-20261218T1700Z — T-343 D-77 daily visual audit capture

**Status: CAPTURED_WITH_FINDINGS (audit/capture only; no product code changed).** Fresh temp-home screenshot set after T-340 GTD Inbox and T-342 Goal Map R2. 54 screenshots = 18 states × 3 sizes (1280×720, 1536×864, narrow 900×700) + 2 dense-result detail proxy screenshots at 1280×720. Lead will read images and write the UI-VISUAL report.

**Captured:** 2026-12-18T17:32:12.752003+00:00 · **UI HEAD:** `925d08bb3105c97d116ffa057c76ee89a9da0243` (`925d08b`, T-342) · **exe:** `C:\111\herness-ui-rs\target\debug\herness-ui.exe` · **sha256:** `316068fca0957f1faf037d2bdfa264a0fdbe73ac5d8ce93d2ec6d8c639fb81c8`

**Fixture:** synthetic temp home/root/`HERNESS_ENV_DIR` built by lab/tasks/T-343-evidence/prepare_fixture.py (derived from T-299 fixture, dates 18.12) + current goalmap 7 goals/10 revisions + gtd 7 items/6 decisions. No `/ask`, no active GUI/root/data/keys; `HERNESS_WARM_PORT=8799`; `HERNESS_UI_NO_AUTOMIN=1`; `HERNESS_UI_REDUCE_MOTION=1`. `--screenshot` mode; raw physical frames 1600×900 / 1920×1080 / 1125×875 were resized (LANCZOS) to the requested logical sizes. Full hashes/env are in [index.json](index.json); raw frames in lab/tasks/T-343-evidence/raw/.

## State → file mapping

| state | 1280×720 | 1536×864 | narrow 900×700 | what it shows |
|---|---|---|---|---|
| `feed` | [feed-1280x720.png](screens/feed-1280x720.png) | [feed-1536x864.png](screens/feed-1536x864.png) | — | chat feed; row «Детали» collapsed; archive button collapsed |
| `composer-single` | [composer-single-1280x720.png](screens/composer-single-1280x720.png) | [composer-single-1536x864.png](screens/composer-single-1536x864.png) | — | single-line composer draft |
| `composer-multiline` | [composer-multiline-1280x720.png](screens/composer-multiline-1280x720.png) | [composer-multiline-1536x864.png](screens/composer-multiline-1536x864.png) | — | multi-line composer draft with internal scroll |
| `pending` | [pending-1280x720.png](screens/pending-1280x720.png) | [pending-1536x864.png](screens/pending-1536x864.png) | — | pending assistant state (demo env) |
| `live` | [live-1280x720.png](screens/live-1280x720.png) | [live-1536x864.png](screens/live-1536x864.png) | — | live/demo streaming state (demo env) |
| `error-retry` | [error-retry-1280x720.png](screens/error-retry-1280x720.png) | [error-retry-1536x864.png](screens/error-retry-1536x864.png) | — | error banner + retry + collapsed «Подробности» |
| `archive-collapsed` | [archive-collapsed-1280x720.png](screens/archive-collapsed-1280x720.png) | [archive-collapsed-1536x864.png](screens/archive-collapsed-1536x864.png) | — | archive button collapsed (header: 4 старых записей) |
| `archive-expanded` | [archive-expanded-1280x720.png](screens/archive-expanded-1280x720.png) | [archive-expanded-1536x864.png](screens/archive-expanded-1536x864.png) | — | archive expanded (header: 5 старых записей; «Скрыть архив») |
| `board` | [board-1280x720.png](screens/board-1280x720.png) | [board-1536x864.png](screens/board-1536x864.png) | — | board/tasks sidebar (env completed) |
| `settings` | [settings-1280x720.png](screens/settings-1280x720.png) | [settings-1536x864.png](screens/settings-1536x864.png) | — | settings right panel |
| `spend` | [spend-1280x720.png](screens/spend-1280x720.png) | [spend-1536x864.png](screens/spend-1536x864.png) | — | Расход/usage right panel |
| `plus-menu` | [plus-menu-1280x720.png](screens/plus-menu-1280x720.png) | [plus-menu-1536x864.png](screens/plus-menu-1536x864.png) | — | plus-menu open |
| `sessions` | [sessions-1280x720.png](screens/sessions-1280x720.png) | [sessions-1536x864.png](screens/sessions-1536x864.png) | — | sessions/history sidebar |
| `goalmap-tree-selected` | [goalmap-tree-selected-1280x720.png](screens/goalmap-tree-selected-1280x720.png) | [goalmap-tree-selected-1536x864.png](screens/goalmap-tree-selected-1536x864.png) | — | Goal Map R2 tree, g-1-3 selected; breadcrumb + inspector |
| `goalmap-tree-collapsed` | [goalmap-tree-collapsed-1280x720.png](screens/goalmap-tree-collapsed-1280x720.png) | [goalmap-tree-collapsed-1536x864.png](screens/goalmap-tree-collapsed-1536x864.png) | — | Goal Map R2 tree, g-1-3 selected; g-2 collapsed |
| `goalmap-map-selected` | [goalmap-map-selected-1280x720.png](screens/goalmap-map-selected-1280x720.png) | [goalmap-map-selected-1536x864.png](screens/goalmap-map-selected-1536x864.png) | — | Goal Map R2 «Карта связей», g-1-3 selected path |
| `goalmap-map-collapsed` | [goalmap-map-collapsed-1280x720.png](screens/goalmap-map-collapsed-1280x720.png) | [goalmap-map-collapsed-1536x864.png](screens/goalmap-map-collapsed-1536x864.png) | — | Goal Map R2 «Карта связей», g-1-3 selected; g-2 collapsed |
| `inbox-selected` | [inbox-selected-1280x720.png](screens/inbox-selected-1280x720.png) | [inbox-selected-1536x864.png](screens/inbox-selected-1536x864.png) | — | GTD «Входящие», selected in-20261218-1540 with two decisions |

**Additional dense-result proxy (1280×720 only):** [dense-result-collapsed-1280x720.png](screens/dense-result-collapsed-1280x720.png) · [dense-result-expanded-1280x720.png](screens/dense-result-expanded-1280x720.png) — dense «Мои задачи» result with «Подробности» collapsed/expanded (`HERNESS_UI_DENSE_TASKS=1 HERNESS_UI_DENSE_TASK=T-343`, expanded also `HERNESS_UI_DENSE_EXPAND=1`). This is a proxy, not the chat-row «Детали».

## Coverage / not captured

- **Captured:** chat feed, composer single + multi-line, pending, live/demo, error/retry, archive collapsed/expanded, board, settings, Расход, plus-menu, sessions/history, Goal Map tree selected/collapsed, Goal Map «Карта связей» selected/collapsed, Inbox selected — at all three sizes. Chat-row «Детали» collapsed is visible in every `feed-*` screenshot.
- **Not captured — chat-row «Детали» expanded:** screenshot mode cannot click and CUA app approval is unavailable to the delegated `room-ui` session (`APP_APPROVAL_UNAVAILABLE`). The dense-result expanded proxy above is close in spirit but uses the dense modal’s «Подробности», not the feed row’s «Детали». Needs a focused temp-window click / live CUA follow-up.
- **Not captured:** archived rows themselves while archive expanded (header count changes 4→5 and the button becomes «Скрыть архив»; view remains at recent rows). This is the same observation as the older UI-VISUAL archive note.
- **Pending/live** use the app’s explicit demo env hooks (`HERNESS_UI_DEMO_PENDING=1`, `HERNESS_UI_DEMO_LIVE=1`); these are deterministic demo states, not live LLM runs.

## Visible findings / suspicions (not fixed — audit only)

1. **VF-343-1 · narrow Goal Map «Карта связей» — hint line crowded/clipped by toolbar (P3 cosmetic, confirmed in temp capture).** At 900×700, the hint `root → дети слева направо · колесо — масштаб · фон — панорама` ends behind/right next to the `Вписать` toolbar; text appears cut (`панорам…`). Files: [goalmap-map-selected-narrow-900x700.png](screens/goalmap-map-selected-narrow-900x700.png), [goalmap-map-collapsed-narrow-900x700.png](screens/goalmap-map-collapsed-narrow-900x700.png). Likely a small follow-up `ui_impact=yes` task (e.g. stack toolbar below hint or shorten hint on narrow).
2. **VF-343-2 · Goal Map tree bottom row clipped at scroll boundary (P3 observation).** At 1280×720 and narrow 900×700 the last visible tree row is cut at the lower edge of the tree scroll area; no scrollbar/scroll cue is visible in the screenshot. Scrollability itself was not live-tested. Files: [goalmap-tree-selected-1280x720.png](screens/goalmap-tree-selected-1280x720.png), [goalmap-tree-selected-narrow-900x700.png](screens/goalmap-tree-selected-narrow-900x700.png), [goalmap-tree-collapsed-narrow-900x700.png](screens/goalmap-tree-collapsed-narrow-900x700.png).
3. **VF-343-3 · Board board groups below the sidebar fold at 1280×720 and narrow (P3, confirmed).** `board-1280x720.png` and `board-narrow-900x700.png` are byte-identical to the corresponding `feed-*` capture; the task groups start below the scroll viewport. At 1536×864 only «В работе: 1» is visible; «Ожидают/Выполнено» remain below. This reproduces the old VF-299-4 observation. Files: [board-1280x720.png](screens/board-1280x720.png), [board-narrow-900x700.png](screens/board-narrow-900x700.png), [board-1536x864.png](screens/board-1536x864.png).
4. **VF-343-4 · Plus-menu bottom row visually clipped at all sizes (P3 observation; panel is viewport-clamped but last row cut).** At 1280×720, 1536×864 and 900×700 the menu panel ends inside the viewport, but its last row is cut at the bottom and no scrollbar is visible. Scrollability was not live-tested here; T-300 had closed the earlier viewport overflow. Files: [plus-menu-1280x720.png](screens/plus-menu-1280x720.png), [plus-menu-1536x864.png](screens/plus-menu-1536x864.png), [plus-menu-narrow-900x700.png](screens/plus-menu-narrow-900x700.png).
5. **VF-343-5 · Active Goal Map tab is subtle (P3 subjective; lead asked).** `Дерево` and `Карта связей` differ mainly by text color/weight and a slightly lighter fill; the inactive/active contrast is weak at a glance, especially narrow. Files: [goalmap-tree-selected-1280x720.png](screens/goalmap-tree-selected-1280x720.png), [goalmap-map-selected-narrow-900x700.png](screens/goalmap-map-selected-narrow-900x700.png).
6. **VF-343-6 · Scroll containers clip a row without visible scroll cue (P3 observation).** The Inbox list bottom row is cut at 1280×720 and narrow, the Goal Map tree bottom row is cut, and the multi-line composer shows ~3 lines with the 3rd clipped and an internal scrollbar; all are likely scrollable. Files: [inbox-selected-1280x720.png](screens/inbox-selected-1280x720.png), [inbox-selected-narrow-900x700.png](screens/inbox-selected-narrow-900x700.png), [composer-multiline-1280x720.png](screens/composer-multiline-1280x720.png).

**No new functional regression found in captured states:** feed/composer/pending/live/error-retry/archive/settings/Расход/sessions render; Goal Map R2 tree rails/breadcrumb and graph selected path/collapse render; Inbox selected detail renders. Observations above are visual/layout; separate owner-approved tasks needed for fixes.

## Artifacts

- `screens/` — 54 state screenshots + 2 dense proxies; `index.json` — env/hash/dimensions; this README.
- lab/tasks/T-343-evidence/ — `prepare_fixture.py`/manifest, `capture_t343.py`, capture logs, `REPORT.md`, hashes.
