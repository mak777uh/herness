# T-594 AV-PACK — disposable temp OCR environment helper (PASS, real setup measured)

**Verdict: PASS (helper + measured OCR_READY on this host; global Python untouched).**
`tools/av_ocr_env.py`: pure-stdlib helper that creates a temp venv under `%TEMP%\av-ocr-env-*\`,
pips `pytesseract` + `Pillow` there, finds or fetches a portable Tesseract into the same temp dir
(GitHub UB-Mannheim release, sha256 pin recorded/checked, NSIS installer extracted with 7z into
temp — never run with elevation), writes `env.json` manifest and prints `agentview.ocr-env.v1`
JSON; `--dry-run` prints the plan offline (rc0); non-temp roots and bad args → rc2; venv/pip
failures → `SETUP_FAILED` rc3; missing tesseract → honest `OCR_UNAVAILABLE`.

Measured: dry-run rc0; fresh real run rc0 `OCR_READY` — Python 3.13.15 venv with Pillow 13.0.0,
pytesseract 0.3.13, tesseract v5.4.0.20240606 at `<temp>\...\tesseract\tesseract.exe`
(downloaded 50 175 248 bytes sha256 c885fff6…78b60c9 matching the pin, extracted via 7z);
`tessdata_prefix=<root>/tesseract/tessdata`; smoke OCR of PIL-drawn "HELLO AV" → `HELLOAV` rc0
(eng/osd); global Python has no pytesseract and PATH no tesseract. Evidence:
lab/tasks/T-594-evidence/ (dry_run.json, run4.json, run3.json, run.log, unittest.log/run2).
Earlier failed attempts preserved and explained in docs: 404 URL, mirror NSIS needing elevation
(WinError 740), TESSDATA_PREFIX pointing at the wrong dir before the fix.

Tests: `python -B -m unittest tests.test_av_ocr_env -v` → Ran 9 tests OK rc0 twice. Docs:
docs/nexus/AV-OCR-ENV-R0.md.

Limitations: real setup needs network and pip; NSIS extraction requires 7z for no-elevation runs;
temp root left for caller cleanup; OCR quality is not measured here (T-592 side).
