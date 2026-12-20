# AV-SHELL-FOREIGN-CAPTURE-R0 — first MEASURED capture data on a foreign (non-Tk) window (T-663)

**Status: measurement, not a superiority claim.** One foreign target: `notepad.exe`
(Windows 11 Store Notepad, class `Notepad`, XAML/WinUI content — NOT classic Win32
EDIT control, NOT Tk). Three probe runs, 3 frames each, plus a controlled-occlusion
sub-test in run3. All prior AV-SHELL numbers came from our own Tk windows; this is
the first foreign-window dataset. It closes gap 2 of `AV-SHELL-INVENTORY-R0.md` §3
for *one* toolkit only.

Tool: `tools/av_foreign_probe.py` (schema `agentview.foreign-capture-probe.v1`), run
under the T-624 dxcam venv python. Probe text: `HERNESS FOREIGN CAPTURE PROBE 12345`
in `%TEMP%\av_foreign_probe_input.txt`. Window found by EnumWindows title match
(`av_foreign_probe_input.txt — Блокнот`); launcher PID ≠ window PID (Store Notepad
re-parents) — cleanup kills the window-owning PID tree. Verified: 0 notepad
processes left after runs.

## 1. Per-path measured table (9 frames/path across run1–run3)

| path | runs | rc | capture ms (range / mean) | pure-black % | mean luma | OCR exact / partial / no-match |
|---|---|---|---|---|---|---|
| PrintWindow `PW_RENDERFULLCONTENT` (flag=2), client DC 1424×731 | 9 | 9/9 rc=1 | 318–867 / ~470 | 0.031 (constant) | ~246 | **9/9 exact** (+2/2 under own-Tk occlusion) |
| PrintWindow `PW_CLIENTONLY` (flag=1), client DC 1424×731 | 9 | 9/9 rc=1 | 286–667 / ~410 | **18.20 (constant)** | ~203 | **9/9 exact** — clean single-line OCR |
| DXGI `cam.grab(region=window rect)` | 9 | n/a | 4–34 / ~9 | 0.00–0.09 | 38–246 (varies with z-order) | see §2 |

Capture+OCR wall time per frame is dominated by Tesseract (~230–850 ms); capture
itself: PW ~0.3–0.9 s vs DXGI ~4–34 ms → **PW is ~30–100× slower than DXGI** on this
foreign window, consistent with T-656's own-Tk ratio direction.

## 2. DXGI region capture — the honest picture

DXGI returns **whatever is composited topmost** in the rect; it does not know the
target hwnd. Three distinct observed regimes:

- **run1, notepad NOT raised**: window rect (195,195,1440,739) was covered by a
  Steam store window → DXGI luma 38, OCR = Steam game-store text, probe
  `no-match` 3/3. PW paths unaffected (per-hwnd). *Accidental real-world
  occlusion datum — exactly the failure mode T-656 predicted.*
- **run2+run3, notepad raised** (`SetWindowPos` TOPMOST→NOTOPMOST +
  `SetForegroundWindow` rc=0, `WindowFromPoint` centre resolves to self):
  DXGI shows notepad (luma ~215–246) but probe-text OCR is **flaky: 3/6 exact**,
  3/6 no-match. The misses still OCR the tab strip and Russian status bar
  (`Строка 1, столбец … UTF-8`) — image contains the window, psm-6 full-frame OCR
  just loses the body line on some frames. PW paths stayed 6/6 exact on the same
  moments.
- **run3 controlled occlusion** (own Tk decoy 720×369, `-topmost`,
  `WindowFromPoint` verified `who=decoy` at both decoy and notepad centre):
  DXGI luma drops to ~127–135, OCR shows decoy text (`1663 occluder (own Tk)`)
  plus *other* foreign windows bleeding into the rect (camera app, Chrome,
  Russian-localized app) → probe `no-match` 2/2. PW_RENDERFULLCONTENT stayed
  **exact 2/2, 0.031% black** — the occluder is fully excluded per-hwnd.

## 3. Negative controls (all runs)

- solid-black 400×120 frame → OCR `empty` (no probe tokens). PASS.
- last DXGI frame with top-left quadrant painted over → OCR `no-match`. PASS.
- Detector never fired on blank/covered frames; `classify_ocr` requires the full
  probe string for `exact`, distinctive tokens for `partial`.

## 4. What this means for the capture policy (`av_occlusion.occlusion_policy`, `av_click_text_v2`)

- The documented fear — *"PrintWindow may return black on foreign windows"* —
  **did not materialise on this target**: 0.03% pure-black on PW_RENDERFULLCONTENT,
  18.2% (constant, likely chrome/padding region) on PW_CLIENTONLY, 9/9+2/2 exact
  OCR including under verified occlusion. `printwindow_clip` is viable for
  state/verdict reads on *this* foreign toolkit.
- DXGI stays the right fast path **only when the rect is verified unoccluded**;
  run1 shows a real foreign window silently replacing the target's pixels, and
  even "clean" raised-notepad DXGI frames lose body-text OCR ~half the time at
  psm 6 full-frame. The existing `visible_fraction`/`WindowFromPoint` gate is
  not optional — it is the only thing that distinguishes regime 2 from regime 1.
- `PW_CLIENTONLY` is cheaper to OCR (single clean line vs full chrome) but pays
  the same ~0.3–0.6 s and carries the unexplained constant 18.2% black region —
  needs a per-app look before being trusted as "clean".

## 5. Honest limits

- **ONE foreign toolkit.** Notepad (Store/WinUI) is unusually PrintWindow-friendly
  (XAML island still answers WM_PRINT). Says nothing about GPU-rendered apps,
  Electron, Qt, games, or elevated/protected windows — each may still return
  black. Do not generalise `printwindow_clip` beyond measured targets.
- Window was raised by us before DXGI frames; an agent in the wild cannot always
  raise the target (focus stealing, permissions). run1 is the un-raised truth.
- `client_rect` top == `window_rect` top: this XAML app draws its own chrome
  inside the client area; "client" here ≈ whole visible window. PW images are
  1424×731, DXGI region 1440×739.
- OCR numbers are psm-6 full-frame Tesseract on this host's portable build;
  flaky DXGI misses are OCR-level, not proof the pixels were wrong (status bar
  still read). DPI: single-monitor, coordinates in physical px; multi-DPI
  untested.
- Occlusion decoy is our own Tk (allowed); the *other* foreign windows that
  bled into DXGI captures were not ours and were never saved as evidence — only
  the notepad-rect crops in `run*/`.
- Timing includes first-call JIT/dxcam warm-up variance; n=9 per path, one host,
  one session.

## 6. Evidence

`lab/tasks/T-663-evidence/run{1,2,3}/` — `foreign-report.json` (full per-frame
records: rc, ms, pixel stats, raw OCR, classes), PNG captures per path per frame
(`f*_pw_*.png`, `f*_dxgi_region.png`, `occ*.png`, `neg_*.png`). run1 = unraised
window; run2 = raised, pre-zorder-fix decoy; run3 = raised + verified-topmost
decoy. Probe script: `tools/av_foreign_probe.py`.
