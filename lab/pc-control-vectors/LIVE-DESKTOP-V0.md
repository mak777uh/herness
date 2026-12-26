# LIVE-DESKTOP-V0 — hypothesis before code

Date: 2026-12-25. Scope: hidden desktop only. No visible input.

## Hypothesis

A minimal `read / act / wait` runtime over the existing `tools/av_desktop.py`
hidden-desktop sensors can control the Acme Portal webapp end-to-end and emit
machine-readable `ScreenState v0` + `ActionReceipt` objects, without screenshots
as the primary channel.

## Why now

Safe-suite baseline (`results-safe-r1`) is green on hidden desktop:

- CDP read `document.querySelectorAll('#users tr').length` → PASS, ~0.7–137 ms.
- CDP fill/click/verify task → PASS.
- UIA tree read on Chrome/Acme and native Блокнот → PASS.

Missing piece is not another sensor; it is the unified contract: one state
object, typed receipts, and independent verification (`EXECUTED ≠ PASS`).

## ScreenState v0 schema (frozen for this experiment)

```json
{
  "schema": "herness.screen-state.v0",
  "ts": "ISO-8601",
  "desktop": "herness",
  "revision": "sha256-16",
  "windows": [{"hwnd": 0, "pid": 0, "name": "", "rect": [l,t,r,b]}],
  "tree": {"window": "", "hwnd": 0, "elements": 0},
  "elements": [{"eid": "e0", "ct": 50000, "role": "Button", "name": "", "aid": "", "rect": [], "offscreen": false, "source": "uia"}],
  "cdp": {"pages": [{"title": "", "url": ""}]},
  "events": [{"type": "read", "at_ms": 0}],
  "provenance": {"ops": ["windows", "uia_tree", "cdp_targets"], "ok": true},
  "read_ms": 0
}
```

`revision` = sha256-16 over `{windows, elements, cdp}` canonical JSON. It is a
cheap stale guard, not a semantic diff.

## ActionReceipt v0

```json
{"schema":"herness.action-receipt.v0","id":"...","op":"cdp_fill","via":"cdp",
 "target":{"sel":"#uname"},"dispatched_ms":0,"ok":true,
 "verdict":"DISPATCHED|OBSERVED|VERIFIED|UNKNOWN|FAILED","response":{}}
```

Only `VERIFIED` counts as task PASS. `DISPATCHED` means the sensor accepted the
call; it is not success.

## Commands

- `read --tree-match Acme --match webapp --json`
- `act --op cdp_fill --sel #uname --value NAME --match webapp --json`
- `wait --expr "document.getElementById('users').innerText" --contains NAME --match webapp --timeout 5`
- `act-intent --intent fill --target uname --value NAME --match webapp` — router
  picks CDP vs UIA; explicit `--via` overrides.
- `wait-revision --tree-match X --since REV [--no-cdp]` — generic state-change wait.
- `bench-read --tree-match X --runs N [--no-cdp]` — read p50/p95 + full/compact bytes.
- `task-webapp-create-user --user NAME --out PATH` — full read→act→wait→verify.
- `task-notepad-setvalue --text TXT --match Блокнот --out PATH` — native UIA
  `setvalue`, independent status-bar verify.
- `task-notepad-new-tab --match Блокнот --aid AddButton --out PATH` — native UIA
  `invoke` + `wait-revision` + TabItem count verify.
- `task-window-focus --match A --other B --out PATH` — window focus cycle
  A→B→A verified by z-order (`focus_window` returns `z_index`).
- `task-webapp-new-tab --out PATH` — `cdp_open about:blank#marker`, verify via
  `cdp_targets`, then `cdp_activate webapp` cleanup so Acme tab stays active.
- `task-notepad-save-dialog --out PATH` — File menu → `Сохранить как` by name →
  verify dialog `Edit Имя файла` + action buttons → `close` cancel.
- `task-notepad-open-dialog --out PATH` — same path with `--item Открыть`.
- `av_desktop.py focus-window|foreground` — low-level window ops; on hidden
  desktop `GetForegroundWindow()` is `0`, so verify via z-order, not fg hwnd.

Native tasks pin `tree_hwnd` from the before-state after the first read, so a
title change, `PopupHost`, or a second same-name window cannot make the
read-back silently empty (this was the `results-safe-r5` FAIL cause).

## Success criteria

- `task-webapp-create-user` writes result JSON with `verdict: PASS` only when
  the users table independently contains both `user` and `email` after click.
- No visible-desktop input; all work stays on hidden desktop `herness`.
- Runtime files stay small; Chrome temp-profile is logged in RESOURCE-LEDGER.

## Measured 2026-12-25 (hidden desktop `herness`)

- `read --tree-match Acme`: `revision=c9bb5df75f04da32`, `windows=5`,
  `elements=112`, `read_ms≈148`, `cdp_pages=1`.
- `read --tree-match Acme --compact`: `herness.screen-state-compact.v0`,
  11,737 bytes vs full state JSON 18,197 bytes (~35% smaller); actionable
  elements 77/116, windows=5, cdp_pages=1. Compact is the model-facing view;
  full state stays evidence/debug.
- `task-webapp-create-user --user lvtest01`: `verdict=PASS`, `total_ms≈362`.
  Receipts: `cdp_fill#uname=1.3ms DISPATCHED`, `cdp_fill#email=1.3ms DISPATCHED`,
  `cdp_click#create=35.5ms DISPATCHED`; `wait=VERIFIED` in 1 poll / 2.0 ms;
  independent DOM verify contained both user and email; state revision
  `c9bb5df75f04da32 -> dda905a943e02419`. Evidence: `live-webapp-test.json`.
- `task-notepad-setvalue --text hello-from-live-desktop`: `verdict=PASS`,
  `total_ms≈2437` (UIA first-touch slow). Receipt `setvalue` DISPATCHED with
  ValuePattern readback; independent `wait_text` VERIFIED when status bar
  showed `23 символа`; state revision `56fd35eca4e4d2ff -> d4a6e3c72136922f`.
  Evidence: `live-notepad-test.json`, `results-live-notepad`.
- Tournament `results-safe-r2`: 9 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED
  (visible-only). `live-desktop-webapp-task` PASS (`ms≈379` metric,
  wall≈650 ms). `webapp-uia-task` PASS; isolated rerun of
  `hd_scenario_uia.py --iters 1` gave `user_screen_touched=0` with unchanged
  foreground hwnd/title (an earlier batch run showed a transient `touched=1`).
- `task-webapp-create-user-uia` (same ScreenState contract, UIA act by aid):
  `verdict=PASS`, `total_ms≈6468`; tournament `results-live-webapp-uia`
  `ms≈6501` vs CDP `live-desktop-webapp-task` `ms≈385` — same receipts/verify,
  ~17x slower for web act. UIA stays right for native (Notepad PASS ~2.4 s)
  and as semantic fallback.
- Tournament `results-safe-r3` (after `live-desktop-notepad-task` added):
  **10 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED**. Preliminary hidden-desktop
  winner: hybrid router — CDP for web page targets (fastest verified act),
  UIA for native windows, ScreenState v0 + receipts as the contract;
  pixel/OCR only as fallback for own/custom blind zones.
- Tournament `results-safe-r4` (all three ScreenState tasks): **11 PASS /
  0 FAIL / 0 UNKNOWN / 2 SKIPPED** over 13 tasks.
- Negative controls on live CDP path: `cdp_fill #missing-control` → receipt
  `FAILED` (`no element`), `cdp_eval` bad JS → `UNKNOWN`, `wait --contains
  NO_SUCH_USER_XYZ` → `TIMEOUT` after 9 polls / 1078 ms, never `VERIFIED`.
  Invariant `EXECUTED ≠ PASS` holds on the live path.
- `bench-read` (5 runs): Acme `read_p50≈174 ms`, `p95≈187 ms`, full≈17.8 KB,
  compact≈11.4 KB (-35.8%); Блокнот `--no-cdp` `read_p50≈102 ms`,
  `p95≈117 ms`, full≈6.6 KB, compact≈5.1 KB (-22.8%).
- `wait-revision`: after Notepad `setvalue` DISPATCHED 2109 ms, state revision
  `36ce9384d8c6a9da -> 18697bbc08c8b8f0` VERIFIED in 1 poll / 113 ms.
- `act-intent` router: `fill uname --value router-test --match webapp`
  auto-resolved to `cdp_fill #uname` DISPATCHED 1.4 ms; independent
  `cdp_eval` OBSERVED `value=router-test`. UIA route reuses proven
  `do_act` setvalue/invoke path.
- `task-notepad-new-tab`: `verdict=PASS`, `total_ms≈2483`; receipt `invoke`
  `AddButton` DISPATCHED ~2050 ms, `wait-revision` VERIFIED, TabItem count
  `5 -> 6`. Evidence: `results-safe-r6`.
- Tournament `results-safe-r6` (after hwnd pinning + new-tab task): **12 PASS /
  0 FAIL / 0 UNKNOWN / 2 SKIPPED** over 14 tasks. `results-safe-r5` had one
  honest FAIL (`live-desktop-notepad-new-tab`) because read-back lost the
  tree after `PopupHost`/title change; fixed by pinning `tree_hwnd`.
- Window focus: `focus_window` works as z-order act on hidden desktop
  (`GetForegroundWindow()` stays `0` — no input desktop). Cycle
  Блокнот→charmap→Блокнот gave `z_index 18 -> 22 -> 18`;
  `task-window-focus` PASS `total_ms≈263` manual / `ms≈276.7` tournament.
- Tournament `results-safe-r7` (after `task-window-focus`): **13 PASS /
  0 FAIL / 0 UNKNOWN / 2 SKIPPED** over 15 tasks.
- `task-webapp-new-tab`: `verdict=PASS`, `total_ms≈97` manual / `ms≈102.8`
  tournament; CDP pages `1 -> 2`, marker `about:blank#live-*` observed, then
  `cdp_activate webapp` restored Acme as active tab.
- `results-safe-r8` exposed a real side effect: leaving the `about:blank`
  tab active made `webapp-uia-task` FAIL (`Acme Portal` window match lost).
  Fix: `cdp_activate` cleanup in `task-webapp-new-tab`; `results-cdp-activate`
  2/2 PASS, `results-safe-r9` clean.
- Tournament `results-safe-r9`: **14 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED**
  over 16 tasks.
- Manual file-dialog probe is now `task-notepad-file-dialog` family:
  `task-notepad-save-dialog` PASS `ms≈4028`, `task-notepad-open-dialog` PASS
  `ms≈4072` (r11); dialog `Сохранить как`/`Открыть` verified
  (`filename_edit`, `action_buttons`) and closed via WM_CLOSE, no file saved.
  Lesson kept: menu items have no `aid`; invoke by `--name` hits the
  `MenuItem`, while `--x/--y` can hit child `TextBlock` → `no InvokePattern`.
- Tournament `results-safe-r10`: **15 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED**
  over 17 tasks.
- `results-safe-r11` FAIL `live-desktop-notepad-newtab`: after many suite runs
  the old Notepad process stopped honoring `AddButton` (invoke EXECUTED but
  TabItem count stayed 10; even focus+invoke did not help). Fix for the stand:
  launch a fresh `notepad.exe` window (pid 22132, hwnd 42141942) — new-tab PASS
  `1 -> 2`. Keep the native contour to one fresh Notepad window; stale pid
  17288 windows remain lower priority until hidden-desktop reset.
- Tournament `results-safe-r12`: **16 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED**
  over 18 tasks.
- `task-notepad-open-file` first run FAILed: dialog filename `setvalue`
  readback stayed empty and `invoke aid=1/name=Открыть` resolved to a list
  item because common-dialog controls share aid/name. Fixed by pinning the
  dialog hwnd and targeting element centers from compact `role/name/rect`
  (`Edit Имя файла`, `Button Открыть` aid `1` preferred). Manual rerun PASS
  `total_ms≈8545`; evidence `live_desktop_notepad_openfile_result2.json`.
- Tournament `results-safe-r13`: **17 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED**
  over 19 tasks.
- `task-notepad-save-file` first FAILed/hard: Save As filename `setvalue`
  readback was correct, but `invoke`, posted `type` Enter/CR, UIA `focus`, and
  posted-mouse `click` left `Сохранить как` open; ValuePattern readback ≠
  validation/focus. Fix: clear filename (`setvalue ""`), `focus` edit by rect
  center, `type` full path via WM_CHAR (`aid=filename_aid`, cps=200), then
  `click` child `Button` (BM_CLICK+WM_COMMAND). Manual PASS `total_ms≈11808`;
  tournament `live-desktop-notepad-savefile` PASS `ms≈11842`.
- `click` op (`hd_agent.py`/`av_desktop.py`): screen→client posted mouse; for
  `Button` class BM_CLICK+WM_COMMAND. Tier-B primitive now used by save-file.
- Tournament `results-safe-r15`: **18 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED**
  over 20 tasks.
- `task-explorer-open-folder` first FAILed: `live_open_target.txt` was absent
  from the UIA tree because Explorer Details virtualizes the list (only
  visible rows). Fixed by verifying visible item `agent.py`; manual PASS
  `total_ms≈2380`, tournament `ms≈2726`. Lesson: Explorer/file lists need a
  visible-item or scroll/search strategy, not assume every file is in UIA.
- Tournament `results-safe-r16`: **19 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED**
  over 21 tasks.
