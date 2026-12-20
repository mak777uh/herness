# AV-SHELL-CLICK-STATE-R0 — state-verified click on the own-Tk Checkbutton (T-659)

**Status: PASS. `tools/av_click_state.py` (schema `agentview.click-state.v1`) is the first control in the
AV-SHELL line whose verdict requires an observed STATE FLIP (ink-count ON↔OFF), not just a text change.
It reuses the T-657 occlusion-aware capture/anchor guards and the T-658 checkbox policy.**

## What it does

Own Tk 560x220 `av_shell_task` fixture; request = toggle `Auto-export` Checkbutton at (20,100,110x31).

1. **Occlusion scan + capture plan** — identical to `av_click_text_v2`: EnumWindows Z-order (shell
   classes + WS_EX_TRANSPARENT excluded, rects only), `visible_fraction` → DXGI fast path or
   PrintWindow clip of the TkChild client.
2. **Initial reads** — caption OCR on the widget crop upscaled 2x + ink-count state on the measured
   indicator box.
3. **Anchor-safe click** at the checkbox centre (75,115) — WindowFromPoint + GetAncestor(GA_ROOT)
   must be the target top-level, re-checked after activation; else REFUSE, zero clicks.
4. **Post-click** — DXGI tile-diff frames, then a state frame per capture plan → ink-count re-read +
   caption re-OCR.
5. **Verdict CONFIRMED** iff ink state flipped ON↔OFF (both recognized — UNKNOWN never confirms) AND
   caption still matches; `--expect-state flip|on|off`; `--initial off|on` for direction control.

## Measured geometry (probe_geometry.py + debug_dxgi_frame.py, own fixture only)

- Checkbutton widget 110x31 at window (20,100); ON-vs-OFF PrintWindow diff bbox x28..34 y112..119.
- Row y=113 is a **constant border/artifact line present in BOTH states** (7 pure-black px) — excluded:
  `INDICATOR_BOX=(28,114,35,121)`, 49 samples. OFF=0 dark px, ON≈20 dark px (luma<128) on DXGI;
  PW frame measured 0/21 in the wider probe box.
- Caption: tight post-indicator crops read garbage on this fixture (`Rugornres`, `Auto-expc`,
  `Auto-expon` — Tesseract truncates/corrupts the final chars of 12-char small text, consistent with
  T-652's fragility finding). Working recipe: **whole-widget crop `[18,98,116,36]` upscaled 2x** →
  reads `T Auto-export` / `T™ Auto-export` / `¥ Auto-expo!` variants.

## Match rules (fixture-calibrated, declared — not a general OCR claim)

`caption_match` tries: literal → policy suffix → tolerant glyph-strip suffix (leading token stripped
after removing non-alpha chars, so `T™`/`¥`/`‘T` indicator noise is removed) → **prefix rule**: OCR
norm that is a prefix of `auto-export` with ≥9 chars counts (Tesseract consistently drops the final
1–2 chars here). Middle corruption (`Auto-expon`, `Xuto-export`, `Save Auto-expo`, <9 chars) stays
rejected — negative tests cover each.

## Live runs (lab/tasks/T-659-evidence/, dxcam venv python, Tesseract portable)

| run | args | visible_fraction | capture | caption OCR | state | ink dark | verdict |
|---|---|---|---|---|---|---|---|
| run-flip-off-on | `--initial off` | 1.0 | dxgi | `T™ Auto-expo!` | OFF→ON | 0→20 | CONFIRMED |
| run-flip-on-off | `--initial on` | 1.0 | dxgi | `¥ Auto-expo!` | ON→OFF | 20→0 | CONFIRMED |
| run-flip-decoy | `--decoy auto` | 0.8367 | printwindow_clip | `T™ Auto-expo!` | OFF→ON | 0→20 | CONFIRMED |

First changed frame ≈191–196 ms after dispatch; action dispatch ≈31–38 ms; initial scan ≈300 ms
(OCR-bound). The decoy (own Toplevel over the Clear button / checkbutton right edge) did not cover
the click point — the clip path still carried all state reads cleanly.

## Honest limits

- Own Tk fixture only; ink threshold (luma<128) and counts calibrated on THIS rendered checkbox —
  other themes/toolkits need recalibration (same caveat as T-658).
- Caption match rules are fixture-calibrated: the ≥9-char prefix rule exists because this
  Tesseract truncates `Auto-export` at this size; it is NOT a general fuzzy matcher.
- Border row y113 exclusion is fixture-specific; a different widget style could shift it.
- `state_from_ink_count` UNKNOWN states never confirm (fail-closed); a frame where neither state
  reads yields UNKNOWN, not a guess.
- No runtime wiring into a persistent agent loop; DWM quirk T-627 applies to the DXGI path.

## Tests

`tests/test_av_click_state.py` — 20 pure-stdlib tests OK twice: geometry constants inside widget,
ink_samples shape/values, OFF/ON/partial-uniform-UNKNOWN states, border-row exclusion, caption match
incl. glyph noise + truncation floor + prefix-only negatives, full verdict matrix
(flip/on/off/unchanged/unreadable/no-click/caption-mismatch), schema names.
