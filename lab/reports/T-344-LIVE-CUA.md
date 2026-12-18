# T-344 — VF-343-1 narrow Goal Map hint fix: live deploy (18.12.2026 ~21:30 MSK)

**PASS deploy + wide live regression.** UI local commit `c0ba4c7` (parent `925d08b`), main report `4775fc68`; independent `cargo test --release` 166 lib + 14 bin passed, 0 failed. Exe sha `22F4F65048CE41191FD899221146A32D8336819551927638B3EA85FFD4CB0426`.

## Deploy

- Active-guard: prior UI process 23456 (window title empty; audit/capture leftover) stopped; backup `herness-ui-before-T344-20261218-2130.exe`; new PID **27424** started with temporary `HERNESS_UI_GOALMAP=1`, `HERNESS_UI_GOALMAP_VIEW=map`.
- 1477×1014 live: `t344-live-map-1477.png` — map view opened, full legend «root → дети слева направо · колесо — масштаб · фон — панорама» unchanged, toolbar «Вписать / 110% / − / +» visible, no overlap. So 1280+ expected unchanged; room-ui 1280×720 after capture byte-identical T-343.

## Narrow verification (900×700)

- Room-ui T-344 evidence `t344-map-selected-narrow-900x700.png` read by lead: short legend «панорама: фон · масштаб: колесо» now ends before the toolbar; «Вписать 75% − +» fully visible; no clipping. `t344-map-collapsed-narrow-900x700.png` likewise. Before: `before-t343-map-selected-narrow-900x700.png` showed truncated «панорам…».
- Lead did not complete a live narrow resize: UIA `Transform.Resize` after off-screen move auto-minimized the app (WINDOW_MINIMIZED), then window restored at 1477 via `window.show`; no data changed. Narrow-after evidence is room-ui temp-home screenshot (the exact 900×700 scenario); live CUA covers 1477 wide only. Not claimed otherwise.

## Scope

Only VF-343-1. Other P3 findings from T-343 (board below fold, plus-menu clipped row, subtle active tab, scroll cues) untouched. No data/schema/behavior change besides hint width. `ui_impact=yes`; `ui_evidence` recorded at T-344 close. No new powers/network; QF-hold unchanged.
