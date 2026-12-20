# AV-SHELL-SEQUENCE-STATE-R0 — verified multi-step sequence (T-664)

Finishes the T-648 SHELL-SEQUENCE PARTIAL using the T-657/T-659 verified-click machinery:
every step is observe → anchor-guard → click → fresh state read → typed verdict. No blind retry.

## What it is

`tools/av_shell_sequence_state.py` (schema `agentview.sequence-state.v1`) drives the same own
Tk 560x220 fixture as `av_click_state` (title label, Save/Clear buttons, Auto-export
Checkbutton) through a fixed 5-step plan:

| step | kind | action | verification |
|---|---|---|---|
| check_on | checkbox | click Auto-export | ink-count OFF→ON + caption match (`state_verdict`, expected `on`) |
| check_off | checkbox | click again | ink-count ON→OFF + caption match (expected `off`) |
| save_2026 | title | click Save | title OCR == "Export saved. Invoice 2026." (strict normalized equality) |
| save_2027 | title | click Save | title OCR == "Export saved. Invoice 2027." |
| clear | title | click Clear | title OCR == "Invoice export" |

Overall verdict (`sequence_verdict`): CONFIRMED only if all steps CONFIRMED; any UNKNOWN/
refused → UNKNOWN; MISMATCH only when nothing is UNKNOWN. Receipts per step+attempt in
`report.json` (`lab/tasks/T-664-evidence/run-*/report.json`).

## Input modes (`--input`)

- **stealth (default)** — real OS path (`SetCursorPos` + `SendInput`, SM_SWAPBUTTON honoured)
  with the cursor sprite hidden via `ShowCursor` for ~50 ms and the previous position restored.
  The cursor position is verified at the target immediately before the button events; if it is
  not (user moved the physical mouse inside the ~10 ms window) the click is **aborted unsent**
  and the step reports UNKNOWN. Built after the owner asked that runs not disturb them.
- **tk_event** — cursor-free `widget.invoke()` (Tk equivalent of the UIA Invoke pattern).
  App-level activation, not the OS input stack.
- **sendinput** — visible real cursor click, reference path.

Measured dead ends (kept honest, do not retry blindly): `event_generate <Button-1>`,
`SendMessage`/`PostMessage WM_LBUTTON*`, and `BM_CLICK` to the TkChild "Button" hwnd all fail
to fire Tk commands on this build (evidence `run-pm`, `run-tk` — `tk_state` all zeros).

## Guards carried over / added

- `WindowFromPoint` + `GA_ROOT` anchor ownership before every click (T-657); activation
  re-check on the sendinput path.
- Capture plan from `av_click_text_v2` (DXGI vs PrintWindow clip under occlusion, T-663 now
  measured for foreign windows too).
- Checkbox caption OCR + ink-count state — T-658/T-659 calibrated geometry, unchanged.
- Title OCR at 3x upscale, **strict normalized equality** — a fuzzy matcher was observed live
  calling "2026" vs "2027" a match (run-clean save_2027 false UNKNOWN); prefix-containment was
  rejected for the same reason. Imperfect OCR → honest UNKNOWN, never false CONFIRMED.
- Pre-click refusals: caption must already match (checkbox); expected post-state must NOT
  already be present (title) — otherwise the click would be unverifiable.
- Target-window moved/resized since calibration → refuse (stale coords).
- Post-click `_wait_change`: bounded poll for a changed tile inside the step ROI before the
  authoritative state read — fixes stale pre-click frame reads (observed OFF→OFF one step late).
- Fixture pinned `-topmost` for the run (same choice as T-648 runtime): a foreign always-on-top
  browser window was observed photobombing the button row mid-sequence (run-inject: three typed
  refusals, zero wrong clicks — the guard worked as designed).

## Live evidence (all own Tk window, dxcam venv)

| run | input | inject | result |
|---|---|---|---|
| run-clean | sendinput | none | UNKNOWN — pre-fix iteration (fuzzy title match + stale reads) |
| run-final / run-final2 | sendinput | none | CONFIRMED 5/5 |
| run-inject4 | sendinput | occlude | CONFIRMED 5/5 — att1 refused anchor-occluded (0 clicks), decoy removed, logged re-observe, att2 CONFIRMED |
| run-stealth | stealth | none | CONFIRMED 5/5 |
| run-stealth-inject2 | stealth | occlude | CONFIRMED 5/5 — same refuse→re-observe→recover path |
| run-stealth-inject | stealth | occlude | UNKNOWN — honest: two stealth clicks missed under user mouse activity, typed UNKNOWN/MISMATCH, no blind retry, no false CONFIRMED |
| run-final3 / run-final4 | stealth | none | MISMATCH/UNKNOWN — same environmental misses; demonstrates honesty under interference |
| run-pm / run-tk | postmessage/tk_event prototypes | none | dead ends above |

## Honest limits

- Verification is OCR of OUR OWN fixture labels only (strict equality at 3x for titles,
  T-659 calibrated rules for the checkbox) — not a general UI-reading claim.
- stealth clicks are best-effort under active user mouse use: the ~30 ms down/up gap can still
  be interrupted by physical mouse movement; misses surface as typed UNKNOWN/MISMATCH, never
  false CONFIRMED (observed run-final3/4, run-stealth-inject).
- `--inject occlude` exercises refusal+re-observe once, on step 1 only.
- No foreign-window clicking (T-663 scope was capture-only); no unattended loop wiring (gap 3
  of the inventory remains open).

## Tests

`tests/test_av_shell_sequence_state.py` — 16 pure tests rc0: title_match strictness
regressions (2026-vs-2027, prefix-truncation, containment rejected), sequence_verdict matrix
(all-CONFIRMED / UNKNOWN / MISMATCH / empty), plan order and calibrated points, receipt schema.
