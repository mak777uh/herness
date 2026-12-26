# VISIBLE-HANDOVER — visible desktop contour (run ONLY after owner handover)

Status: prepared, NOT run. Do not execute visible-desktop tasks until the owner
explicitly hands over keyboard/mouse and says the visible contour may use real
input. Read-only visible UIA is still part of the visible contour — keep it
skipped until then.

## What is already proven without visible input

- Hidden desktop `herness`: CDP webapp create-user PASS, UIA native Notepad
  setvalue PASS, ScreenState v0 read/act/wait PASS.
- Safe suite `results-safe-r3`: 10 PASS / 0 FAIL / 0 UNKNOWN / 2 SKIPPED.
- Winner for dev contour: hybrid router — CDP for web, UIA for native,
  ScreenState v0 + receipts as contract, pixel/OCR fallback only.

## Preflight before any visible run

1. Owner confirms handover in chat. Record the exact message/time in the run
   notes; do not assume a previous handover extends to a new run.
2. No secrets/password fields/UAC/secure desktop as targets. No foreign windows
   as targets — only windows our task creates or explicitly names.
3. Start a watchdog/panic path BEFORE input: foreground signature before/after,
   abort on user input or focus change, and a hard timeout per task.
4. Check dependencies honestly:
   - `visible-uia-bench` uses `tools/av_perception.py` in-process UIA — should
     work if Python has `comtypes` (use Python313 or set env).
   - `own-tk-live` needs `%TEMP%/av-dxcam-t624/venv` (dxcam) and
     `%TEMP%/dsh-t592-ocr/portable/tesseract.exe`. Both are MISSING now —
     either recreate them (log in RESOURCE-LEDGER.md first) or expect UNKNOWN.
5. Disk/memory: visible runs may create own Tk windows and OCR artifacts; keep
   outputs under `lab/pc-control-vectors/results-visible-*` and log sizes.

## Commands after handover

```powershell
cd C:\Users\Admin\herness
# read-only visible UIA bench first (no input):
py -3 -B tools/av_vector_tournament.py --include-visible --only visible-uia-bench --out lab/pc-control-vectors/results-visible-uia

# own-Tk live pixel/OCR pipeline (creates own window; needs dxcam+tesseract):
py -3 -B tools/av_vector_tournament.py --include-visible --only own-tk-live --out lab/pc-control-vectors/results-visible-own-tk
```

If `--include-visible` is passed, the runner will also run every other
non-`requires_visible` task again unless `--only` is used. Prefer `--only` for
the first visible runs.

## Safety invariants for visible contour

- `EXECUTED ≠ PASS`: verdict only from independent read-back.
- No SendInput/real keyboard/mouse until the specific task lease starts; stop on
  any user input.
- Own windows/temp profiles only; never the owner's default Chrome profile.
- If a task needs secure desktop/UAC/anti-cheat/password fields — typed
  UNKNOWN/refusal, not a workaround.

## Metrics to collect

Same tournament report plus, for visible runs, explicit fields:
`foreground_before`, `foreground_after`, `user_input_detected`, `lease_held`,
`task_wall_ms`, `verified_action_rate`, `UNKNOWN_rate`. Add them to the result
JSON before comparing hidden vs visible.
