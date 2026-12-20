# AV-SHELL-V1-R0 — SHELL-V1: one coherent own-window shell demo CLI (T-646)

**Status: P0 demo, CONFIRMED live run on our own Tk window plus offline dry-run/unit proof; AGENT VIEW
is the primary output.** `tools/av_shell_v1.py` combines the verified pieces: own Tk
window (T-635 structure: title Label `Invoice export`, real tk.Button `Save` whose command sets the title
to `Export saved. Invoice 2026.` on first use / `Export saved. Invoice 2027.` later and status `Saved`,
tk.Button `Clear`, Checkbutton `Auto-export`) → DXGI dxcam capture of ONLY the own window rect (policy B,
T-636: the ROI is our window rect, the desktop background is never in the diff) → tile diff 16 px
(`av_shell_capture.tile_diff`/`coalesce_tiles`) → changed ROI + margin (thin text rows → full-width line
band) → Tesseract (psm 6) ONLY on changed ROIs → persistent elements with stable eids (T-635 `update_state`/
`same_element`: IoU ≥ 0.30, centre shift ≤ 0.60·h, height ratio ≤ 1.5, text similarity ≥ 0.25 or IoU ≥ 0.5;
a label whose text changed keeps the SAME eid as `changed`) → terminal screen/delta via
`av_screen_terminal.render_screen/render_delta` → **guarded real OS click on Save through the injectable
loop `av_shell_action.run_action_loop` (T-638)** with `ActionContract`/`PilotAdapters`/`ActionBudget`:
window_fn (own top hwnd/pid/rect/title/freshness), capture_fn (fresh pre/post tokens), ocr_fn, clock_fn;
click_fn = activation click on our own title text + `dispatch_click` (SetCursorPos + SendInput; host
SM_SWAPBUTTON=1 → RIGHTDOWN/RIGHTUP) → fresh capture → OCR → verdict CONFIRMED / UNKNOWN / MISMATCH.

## CLI
```
python -B tools/av_shell_v1.py --dry-run [--brief|--json] [--out dir]          # pure offline demo, no Tk/DXGI/OCR
%TEMP%\av-dxcam-t624\venv\Scripts\python.exe -B -X utf8 tools/av_shell_v1.py --out <dir> --frames 4 --watch-seconds 2 --brief --json
```
`--brief`: compact AGENT VIEW (eid | text | rect | enabled | source, with rev/elements header);
`--json`: JSON object with verdict, elements, events, timings; `--watch-seconds N`: live incremental
terminal deltas for N s after the action (ledger mode: new changed frames are OCR'd on changed ROIs and
appended as changed/appeared/moved/gone events with eids, deltas printed); `--out` writes `report.json`,
`events.jsonl`, `screen.txt` (rev projection), `brief.txt`, `delta.txt` and the tiny ROI PNGs (OCR inputs
only — full frames are never saved).  `--screen-file` is accepted (screen.txt is always written when
`--out` is given).  No runtime wiring beyond this CLI; own window only; OCR/click are adapters.

## Real numbers — live run (lab/tasks/T-646-evidence/run/report.json, run.log; dxcam venv, Tk 8.6.15)
- action_loop: {'verdict': 'CONFIRMED', 'confirmed': True, 'reason': 'after observation contains expected new text', 'phase': 'verified', 'op_id': 'shell-v1-1797743826017430100', 'attempts': 1, 'captures': 2, 'click_calls': 1, 'ocr_calls': 2} (attempts 1, captures 2, click_calls 1, ocr_calls 2).
- initial scan 677.62 ms (capture + 3 line-band OCRs: title 187.72 ms,
  buttons 147.03 ms, checkbox 142.82 ms).
- action dispatch 43.634 ms (activation click 38.241 ms; cursor
  [141, 189]); **time from action to first changed frame 841.22 ms**;
  changed-frame latency (diff + OCR + state + delta) 249.82 ms; OCR warm (changed ROI)
  230.14 ms; total after action 3188.22 ms; later frames 2..4 no change
  (~11 ms each), watch window 1.5 s: no incremental deltas (nothing changed).
- events: [('appeared', 'el-1'), ('appeared', 'el-2'), ('appeared', 'el-3'), ('moved', 'el-1'), ('changed', 'el-1')] — initial 3 appeared (title band el-1, buttons band
  el-2, checkbox band el-3); after frame 1: moved el-1 [0,0,560,52]→[0,0,560,55], changed el-1
  `Invoice export` → `Export saved. Invoice 2026.` (same eid), el-2/el-3 persisted, gone 0.
- tk state {'save': 1, 'clear': 0, 'hits': 1}; widget after label `Export saved. Invoice 2026.`, status `Saved`.
- AGENT VIEW brief (brief.txt):
```
AGENT VIEW rev=2 elements=3
el-1 | Export saved. Invoice 2026. | (0,0,560x55) | enabled=True | source=ocr
el-2 | Save Clear | (0,52,560x48) | enabled=True | source=ocr
el-3 | T Auto-export | (0,100,560x44) | enabled=True | source=ocr
```
- screen.txt: `screen rev=2 cursor=- focus=- opaque=0 simulated=1
[el-1] @(0,0) text — Export saved. Invoice 2026. | 560x55 ocr_simulated c=1.000
[el-2] @(0,52) text — Save Clear | 560x48 ocr_simulated c=1.000
[el-3] @(0,100) text — T Auto-export | 560x44 ocr_simulated c=1.000`; delta.txt: `~set el-1 [el-1] @(0,0) text — Export saved. Invoice 2026. | 560x55 …`.

## Dry-run proof (lab/tasks/T-646-evidence/dry/report.json, dry-run.log)
`--dry-run --brief --out`: no Tk/DXGI/Tesseract; synthetic frames go through the same reducer and the
real T-638 `run_action_loop` with injected adapters → verdict CONFIRMED (click_calls
1, captures 2, ocr_calls 2);
brief shows el-1 `Export saved. Invoice 2026.` with the same eid el-1.

## Honest limitations
* Single own window only; allowlist = own hwnd/pid; guard checks alive/visible/pid/hwnd/rect/title/freshness
  before any click (via the loop); the desktop background is outside the ROI.
* OCR of tiny buttons/checkbox is weak ("Save Clear", "T Auto-export") → click target comes from the known
  geometry of our own window, not OCR; elements are OCR line-band texts (one eid per band, not per widget).
* Status "Saved" is verified in Tk widget state, not in the OCR band (the changed ROI is the title line).
* The first Save press yields 2026 (the 2027 transition is covered by tests / identity logic only).
* Host quirks: DWM compositing needs a topmost toggle on our own window to present it (T-627); mouse
  buttons are swapped (SM_SWAPBUTTON=1) → RIGHTDOWN/RIGHTUP + an activation click on own title text (T-631).
* OCR timing varies with Tesseract cold/warm state; the numbers are from the retained run.
* `run_action_loop` was exercised live through adapters (window_fn/capture_fn/ocr_fn/click_fn/clock_fn):
  loop phase/verdict in report.json; the screenshot after the click is the same frame the observe phase
  then diffs.  No runtime wiring.

## Tests (`tests/test_av_shell_v1.py`, 13 methods OK twice)
CLI builder defaults/flags; dry-run reaches CONFIRMED via injected loop (click_calls 1, captures 2, ocr_calls 2);
CLI stdout brief and JSON; dry-run writes report/events/screen/brief; brief line format with sorted eids;
screen projection + events view; apply_track identity (changed keeps eid, no gone) and delta; apply_track new
+ gone; injected adapters CONFIRMED; refused (not alive) → no click UNKNOWN; no-effect → UNKNOWN refuted,
one click; stale capture → UNKNOWN after_click; MISMATCH; replay of same op_id refused.  Run:
`python -B -m unittest tests.test_av_shell_v1 -v`.


## T-651 SHELL-ENGINE-HARDENING — warm-up, compact agent events, edge cases

### OCR warm-up before timing (default `--warmup`; disable with `--no-warmup`)
`av_shell_v1.py` now runs Tesseract once on a tiny synthetic ROI PNG (`roi_warmup.png`, 64x24 light image, not a screen capture) before any measured timing; `report["ocr_warmup_ms"]` records it.  The retained warm run: warm-up 156.46 ms; then the measured initial scan / OCR-warm numbers below.  (The earlier T-646 numbers 656 ms scan / 201 ms warm OCR are superseded by the warm run: the Tesseract process pool was already hot.)

### Warm timings (lab/tasks/T-651-evidence/run/report.json, run.log; dxcam venv python; --frames 4 --watch-seconds 1.0 --brief)
- action_loop verdict CONFIRMED (phase verified, attempts 1, captures 2, click_calls 1, ocr_calls 2).
- OCR warm-up 156.46 ms; **initial scan 671.34 ms** (capture + 3 band OCRs 180.36 / 148.61 / 152.89 ms);
  action dispatch 37.306 ms; **action→first changed frame 821.94 ms**; **changed-frame latency 204.01 ms**;
  **OCR warm (changed ROI) 187.82 ms**; total after action 2640.19 ms (includes the 1 s watch window); unchanged frames 2..4 ≈ 10.56 ms each.
- events: 3 appeared (el-1/el-2/el-3), moved el-1 [0,0,560,52]→[0,0,560,55], changed el-1 `Invoice export` → `Export saved. Invoice 2026.` (same eid), gone 0; tk state {'save': 1, 'clear': 0, 'hits': 1}; widget after {'label': 'Export saved. Invoice 2026.', 'status': 'Saved'}.

### Compact agent events (`events.agent.jsonl`, one line per delta event)
Shape per line: `{"rev": <state seq>, "op": "appeared|changed|moved|gone", "eid": ..., "text": <current element text>, "rect": [x,y,w,h]}` — 5 keys only, written next to the terminal text (`screen.txt`, `delta.txt`).  Retained run:
```
{"rev": 2, "op": "moved", "eid": "el-1", "text": "Export saved. Invoice 2026.", "rect": [0, 0, 560, 55]}
{"rev": 2, "op": "changed", "eid": "el-1", "text": "Export saved. Invoice 2026.", "rect": [0, 0, 560, 55]}
```
Initial `appeared` observations are in `events.jsonl` (full trace); the compact agent stream starts at the first delta (rev 2).

### Edge-case tests (new file `tests/test_av_shell_v1_hardening.py`, 10 methods OK twice)
- **No change:** identical frames → `update_state` yields no events and identical elements; `av_shell_capture.tile_diff` on identical bytes → `[]`; a no-change delta text contains only the rev header (no `~set/~add/~del`), `agent_events([]) == []`.
- **Fast double change:** 2026→2027→2028 keeps eid `el-1` with two `changed` events (and two deltas); 2026→2027→2026 returns to the original text with the same eid; final state has one element.
- **Empty / garbled OCR never confirms:** injected `run_action_loop` adapters returning `""`, `"Expt ~~ ##"`, `"??????????"`, `"Export saved. Invoice 2025."` → `MISMATCH` (not confirmed); the unchanged `"Invoice export"` case → `UNKNOWN/refuted`; `choose_verdict` with empty or garbled after text → not confirmed.
- **Warm-up / agent events:** `--no-warmup` parser flag; `agent_events` compact shape `rev/op/eid/text/rect` for moved/changed; retained warm artifact shape (warmup ms > 0, events.agent.jsonl lines have exactly those 5 keys, a changed line for el-1 with 2026, roi_warmup.png exists).
Combined run: `tests.test_av_shell_v1_hardening tests.test_av_shell_v1 tests.test_av_shell_task` → 40 tests OK twice (lab/tasks/T-651-evidence/unittest.log, unittest-run2.log).
