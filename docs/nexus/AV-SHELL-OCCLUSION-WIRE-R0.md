# AV-SHELL-OCCLUSION-WIRE-R0 — occlusion-aware click-by-OCR-text (T-657)

**Status: wired. `tools/av_click_text_v2.py` takes the T-654 click-by-OCR-text loop and adds the T-656
capture/ownership policy plus one new safety guard: the click is refused when the window under the OCR
anchor point is not the target. Schema `agentview.click-text-occl.v1`.**

## What v1 could not do

v1 read all bands and picked the click anchor from DXGI region pixels only. Under occlusion it could
(a) OCR foreign window text as button labels and (b) SendInput-click **through** an occluder onto the
wrong window — there was no ownership check at the click point at all.

## The three guards (all measured live, own Tk windows only)

1. **Occluder scan** — `EnumWindows` in Z-order; only windows *above* the target top-level that
   intersect its rect are candidates. Excluded: shell surfaces (`Progman`, `WorkerW`, `Shell_TrayWnd`,
   `Windows.UI.Core.CoreWindow`, …) and `WS_EX_TRANSPARENT` hit-test-transparent overlays
   (e.g. `CEF-OSC-WIDGET`, fullscreen 1919x1080, exstyle 0x800a8 — it sits above every window but owns
   no click point). Foreign windows contribute **rectangles only, never pixels**. `visible_fraction`
   (grid sampling, av_occlusion) feeds the capture plan.
2. **Anchor safety** — before dispatch, `WindowFromPoint` at the OCR anchor screen point →
   `GetAncestor(GA_ROOT)` must be the target top-level hwnd; re-checked after the activation click.
   Otherwise verdict UNKNOWN, reason `anchor-occluded`, **zero clicks sent**.
3. **Capture policy** — `visible_fraction == 1.0` → DXGI fast path identical to v1; occluded →
   `PrintWindow(PW_RENDERFULLCONTENT)` of the **client hwnd** (`winfo_id` = `TkChild`) for initial
   title/buttons OCR and after-change ROI OCR; DXGI only for tile-diff frames. PrintWindow failure →
   `dxgi_fallback` flag, never silent.

**Probe finding (probe_child.py):** `PrintWindow` must target the `TkChild` client window
(`winfo_id`), not the `GetParent` frame — the frame render includes the ~31px title bar and shifts all
client content down, which broke band alignment on the first run.

## Measured (lab/tasks/T-657-evidence/, 4 runs, dxcam venv python, Tesseract portable)

| run | decoy | visible_fraction | plan | verdict | clicks | notes |
|---|---|---|---|---|---|---|
| run-clear-decoy | own Toplevel over Clear | 0.8367 | printwindow_clip | UNKNOWN refused `anchor-occluded` | 0 | OCR still found Clear via PW; WFP owner = other |
| run-save-decoy | same | 0.8367 | printwindow_clip | CONFIRMED | 1 | PW reads clean: title `Invoice export`, words `Save Clear` — no DECOY BLOCK |
| run-save-nodecoy | none | 1.0 | dxgi | CONFIRMED | 1 | fast path, t_first_changed ≈ 188 ms |
| run-clear-nodecoy | none | 1.0 | dxgi | UNKNOWN `no observed change` | 1 | honest unchanged-detection (Clear on already-clear state) |

Timings (decoy runs): initial scan ≈ 300 ms (OCR-bound), PrintWindow ≈ 36–44 ms/call, action
dispatch ≈ 32–38 ms, first changed frame ≈ 190–200 ms, after-ROI OCR ≈ 150–160 ms.
Occluder scan itself: 5 windows above target, 1 shell-denied, 1 hit-test-transparent — all
rectangles only.

## Honest limits

- Live evidence uses **our own two Tk windows**; no foreign window was captured or saved.
- `WS_EX_TRANSPARENT` exclusion assumes such overlays don't paint pixels — a transparent+layered
  window *could* still contaminate OCR; the anchor WFP check still guards the click itself.
- `WindowFromPoint`/`GetAncestor` are point-level, not a full ownership map; occluder scan is
  Z-order + rectangle intersection (grid-sampled `visible_fraction` is approximate).
- PrintWindow may return black for foreign/other-toolkit windows → `dxgi_fallback` flag records it.
- DWM quirk T-627 applies to DXGI path as before.

## Tests

`tests/test_av_click_text_v2.py` — 17 pure-stdlib tests OK (run twice): capture-plan choice incl.
honest fallback, anchor ownership (target/descendant/foreign/none/exception), occluder filtering with
negative controls (separated, invisible, malformed, target itself), `visible_fraction` wiring, v1
helper/verdict reuse, schema names.
