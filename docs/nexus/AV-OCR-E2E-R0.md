# AV-OCR-E2E-R0 — one reproducible read → OCR → verify pass on our own temp Tk window (T-599)

**Status: P1 code CLI, pure stdlib parent + Tk/PIL/Tesseract from a temp env; own window only,
no external HWND, no input simulated, UIA is unavailable on this host.** `tools/av_ocr_e2e.py`
chains T-593/T-597 (Win32 fallback cannot read Tk labels) and T-596 (PrintWindow capture of an own
Tk window is OCR-readable) into one command with a verification step and retained artifacts.

## Commands
```
python -B tools/av_ocr_e2e.py --dry-run                 # offline plan JSON, rc 0
python -B tools/av_ocr_e2e.py --out <dir> [--transcript <file>] [--tesseract <exe>]
```
`--out` directory (default: fresh temp dir) receives `ui.png` (capture) and `transcript.json`
(default `<out>/transcript.json`); the JSON is also printed. Tesseract is taken from `--tesseract`
or auto-found in the T-594/T-592 temp env layout (`%TEMP%\av-ocr-env-*\tesseract*\tesseract.exe`
with `tessdata/eng.traineddata`) or PATH. rc: 0 = PASS (Label and Button matched), 1 = FAIL (OCR
ran, a required substring missing), 2 = UNAVAILABLE (no child output / no OCR), argparse errors 2.

## Pass
1. Parent launches itself with `--child`: a child Python process shows its own disposable Tk
   `Toplevel` titled "AV OCR e2e", 640×204, with Label "Export saved. Invoice 2026." and Button
   "Save" (command is a no-op; no click/keypress is simulated).
2. The child captures its OWN client area with `PrintWindow(PW_RENDERFULLCONTENT)` into a DIB
   (`GetWindowDC` of its Tk hwnd, no screen grab, no external window), saves `ui.png`
   (sha256 recorded; uniform-frame check recorded — false means real pixels).
3. The child runs portable Tesseract: `tesseract ui.png stdout -l eng --oem 3 --psm 3` with
   `TESSDATA_PREFIX=<tesseract>\tessdata`, prints one JSON line (pid, hwnd, Tk version, capture
   sha256, OCR text, stderr, ms) and exits.
4. Parent verifies the raw OCR text: Label and Button must each appear as a contiguous lowercase
   token sequence with word boundaries (so the button "Save" is never satisfied by "saved");
   whitespace is canonicalised. `word_recall` = fraction of expected word tokens found (label
   0.5 because "saved" and "save" are the same token — documented), `raw_cer` = Levenshtein(
   reference, text)/len(reference) over canonical strings with reference "<label> <button>".
5. Transcript (`agentview.ocr-e2e.v1`): `window_title`, `window_title_ocr_matched` (informational:
   the client-area capture excludes the caption bar, so the title is not in the OCR text),
   `ocr_text_blocks` (one {block_id, kind text_line, text, source_layer ocr, evidence_class
   degraded} per non-empty line), `ocr_text`, `word_recall`, `raw_cer`, `raw_cer_definition`, `ms`
   {total, capture, ocr}, `source_layer: "ocr"`, `degraded: true`, `evidence_class: "degraded"`,
   `degraded_reason` starting "UIA_UNAVAILABLE: CUIAutomation not registered on this host; Win32
   fallback cannot read Tk labels (T-597); OCR on rendered pixels is the read route",
   `uia_available: false`, `expected`, `matched`, `verdict`, `evidence` {capture_method, child_pid,
   child_rc, child_hwnd, tk_version, png, png_sha256, uniform_capture, ocr_returned, tesseract,
   tesseract_version, ocr_stderr, error, thread_of_evidence}.

## Measured on this host (2026-12-20, lab/tasks/T-599-evidence/live/)
Retained artifacts: `lab/tasks/T-599-evidence/live/transcript.json`, `lab/tasks/T-599-evidence/live/ui.png` (7426 B, sha256 694ea668506a5691…),
`live-run.log`. OCR text `Export saved. Invoice 2026.\r\n\r\nSave\r\n`; blocks 2; matched
label True, button True; verdict PASS rc 0; raw_cer 0.0; word_recall label 0.5 / button 1.0 / all
0.6; ms total 854.5 (capture 497.7, OCR 164.3); Tesseract v5.4.0.20240606 in
`%TEMP%\av-ocr-env-lrl4s5xp\tesseract\tesseract.exe` (T-594 env reused); capture method
PrintWindow(PW_RENDERFULLCONTENT), uniform_capture False; child exit 0. `--dry-run` rc 0
(lab/tasks/T-599-evidence/dry_run.json).

## Tests (`tests/test_av_ocr_e2e.py`, 14 methods OK twice; live test optional)
Pure helpers: canonical/levenshtein/raw_cer, verify_text Label+Button, spacing noise tolerance and
token-boundary strictness ("saved" is not "Save"), missing/garbled label or button rejected,
contains_expected, blocks, constants, transcript builder PASS/FAIL/UNAVAILABLE and degraded labels,
plan, CLI --dry-run rc 0, retained-artifact offline verification. Optional live test runs the pass
only when a portable Tesseract exists in a temp env (ran here → PASS). Logs:
lab/tasks/T-599-evidence/unittest.log, unittest-run2.log.

## Limits
Windows-only live pass (PrintWindow/Tk); OCR is a degraded pixel-level read (not UIA evidence),
depends on fonts/scaling; the title is only informational; token-boundary matching is deliberately
strict (a missing space after a full stop makes the label not matched); timings are single-run
samples on this host; the Tesseract/Pillow payload lives in a temp env outside the repo.
