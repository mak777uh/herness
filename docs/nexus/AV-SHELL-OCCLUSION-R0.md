# AV-SHELL-OCCLUSION-R0 — OWNERSHIP-CLIP: what to read when another window overlaps our target (T-656)

**Status: P1 experiment, answer: per-hwnd PrintWindow(PW_RENDERFULLCONTENT) of the TARGET gives target-only
client pixels WITHOUT the overlaying window; DXGI `dxcam.grab(region=target rect)` DOES include the overlaying
pixels.  Policy: prefer per-hwnd clipped capture for state reads/verdicts when an overlap is detected; use
DXGI for fast diff only when no occlusion (or with an occlusion check and clipped re-reads).**

## Setup (LIVE — only OUR two Tk windows; no foreign window is captured or saved)
* target `AV target window` — 560x220 like av_shell_v1: Label `Invoice export` (20,20), tk.Button `Save`
  (20,56,64x30), tk.Button `Clear` (100,56,64x30), Checkbutton `Auto-export` (20,100); window rect
  [109, 138, 560, 220] (hwnd 3616662, top 208796).
* decoy `AV decoy window` — OUR second Toplevel, 300x140, large text `DECOY BLOCK` (yellow on dark),
  moved to overlap the right part of the target: rect [339, 143, 300, 140] (hwnd 470974).
  Intersection = 42000 px² (300x140 fully inside), visible fraction of target
  0.651 (grid 16 px sampling).
* `WindowFromPoint` sample classification: {'title': 'target', 'save': 'target', 'clear': 'target', 'decoy_body': 'decoy', 'decoy_corner': 'decoy'} — title/save/clear points belong to the
  target; decoy body/corner points belong to the decoy (topmost at those points).  This is a point-level
  trust probe, not a full ownership map.

## Measured (lab/tasks/T-656-evidence/run/occlusion-report.json; 3 frames; Tk 8.6.15, dxcam venv python)
| frame | DXGI ms | DXGI title OCR (title band) | DXGI mid band OCR | PrintWindow ms | PW title OCR | PW mid band OCR | DXGI title-OCR ms | PW title-OCR ms | DXGI mid-OCR ms | PW mid-OCR ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 5.67 | `Invoice export pO` | `DECOY BLOCK` | 64.87 | `Invoice export` | `` | 164.2 | 182.85 | 165.7 | 158.28 |
| 1 | 1.08 | `Invoice export pO` | `DECOY BLOCK` | 63.84 | `Invoice export` | `` | 155.59 | 143.18 | 159.35 | 199.03 |
| 2 | 0.92 | `Invoice export pO` | `DECOY BLOCK` | 72.2 | `Invoice export` | `` | 183.67 | 154.82 | 185.98 | 144.02 |

**Summary**
- DXGI region=target rect (overlap): **includes the decoy** — the mid band (target window coords x 230..530,
  y 5..145) OCR reads `DECOY BLOCK` every frame (True); the title band text
  still starts with `Invoice export` but the band OCR picks up bleed from the decoy window edge
  ("Invoice export pO") → not clean.
- **PrintWindow(target_hwnd, PW_RENDERFULLCONTENT)**: title OCR `Invoice export` every frame
  (True), mid band OCR empty (True) → target-only
  client pixels WITHOUT the occluder.  (Decoy is our own Tk window; for foreign apps PrintWindow may return
  near-black content — see limits.)
- Timing: DXGI mean 2.56 ms per grab (fast), PrintWindow mean 66.97 ms
  (≈10–25x slower).  OCR per crop: title band DXGI/PW ≈ 164.2 / 182.85 ms
  (frame 0), mid band ≈ 165.7 / 158.28 ms (warm ~150–230 ms).
- No-overlap control (decoy moved away to [809, 488, 300, 140]): DXGI title OCR `Invoice export`
  (211.75 ms), target read OK; policy visible_fraction → 1.0.
- Policy decision: {'use': 'printwindow_clip', 'reason': 'occluded: per-hwnd clipped capture excludes the occluder for state reads/verdicts', 'clip_for_state': True}.

## Proposed policy (pure functions in tools/av_occlusion.py)
1. `rect_intersects(target, others)` / `target_rect_intersections` — any other window rect overlapping the
   target rect (cheap geometry check, no pixels).
2. `visible_fraction(target, occluders)` — fraction of target not covered (16 px grid); 1.0 = clear.
3. `WindowFromPoint` probe at key points (title/buttons) classified via `window_from_point_classify`
   (target's hwnd/top-level vs a different window) — a point-level trust signal; rectangle overlap alone
   does not say which window is on top, WindowFromPoint reports the topmost window at a point.
4. `occlusion_policy(visible, clip_ok)` → `dxgi_rect` (fast diff when clear), `printwindow_clip` (state
   reads/verdicts when occluded and per-hwnd clip works), `dxgi_rect_with_occlusion_check` (fallback).
   In the live overlap case the policy picks `printwindow_clip`.

## Limits (honest)
* Two OWN Tk windows only (target + decoy); no real foreign window captured or saved.  Evidence PNGs are
  crops of our own two windows (DXGI target-rect crop contains our decoy — own content; PrintWindow crops are
  target-only).
* PrintWindow(PW_RENDERFULLCONTENT) gave real content for our own Tk targets; for foreign/other-toolkit
  windows it frequently returns black/blank — a per-hwnd clip is not a general guarantee.  DXGI is faster
  (ms) but includes whatever is on top in the rect.
* Grid-sampled visible_fraction is approximate; WindowFromPoint gives only point-level ownership (does not
  enumerate whole-window occlusion).
* DWM/topmost quirk from T-627 still applies to when Desktop Duplication delivers a fresh frame.

## Tests (`tests/test_av_occlusion.py`, 7 methods OK twice)
rect_intersects (overlap/separated/touching/degenerate/malformed), intersection_area, visible_fraction
(1.0 clear, ~0.65 occluded, non-intersecting no effect, zero-size, fully covered), target_rect_intersections,
window_from_point_classify (target/other/none), occlusion_policy (clear→dxgi_rect, occluded+clip→
printwindow_clip, occluded no clip→dxgi_rect_with_occlusion_check), live artifact shape (decoy present in
DXGI mid, absent in PrintWindow, target title read, policy printwindow_clip, visible_fraction<1, intersects,
no-overlap title OK, point classes).  Run: `python -B -m unittest tests.test_av_occlusion -v`.

## Repro
```
%TEMP%\av-dxcam-t624\venv\Scripts\python.exe -B -X utf8 tools/av_occlusion.py --out <dir> --frames 3
```
