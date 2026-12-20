# T-599 AV-OCR-E2E — one reproducible read → OCR → verify pass (PASS, live rc0 with retained artifacts)

**Verdict: PASS (live PASS rc0 on this host, pure tests offline).** `tools/av_ocr_e2e.py`:
parent launches a child process showing its own temp Tk window ("AV OCR e2e", Label "Export saved.
Invoice 2026.", Button "Save", no input simulated); the child captures its own client area via
PrintWindow(PW_RENDERFULLCONTENT) into `ui.png`, runs portable Tesseract v5.4.0 (temp env from
T-594) with `-l eng --oem 3 --psm 3`, prints JSON; parent verifies that the raw OCR text contains
the Label and the Button as word-bounded token sequences and emits `agentview.ocr-e2e.v1`:
window_title, ocr_text_blocks, word_recall, raw_cer, ms{total,capture,ocr}, source_layer "ocr",
degraded true, degraded_reason "UIA_UNAVAILABLE …", uia_available false, evidence{…}, expected,
matched, verdict. `--out`/`--transcript` write transcript.json + keep ui.png; rc0 only when both
Label and Button match (rc1 FAIL when OCR ran but a substring is missing, rc2 UNAVAILABLE).

Measured live: rc0 PASS, OCR text `Export saved. Invoice 2026.\r\n\r\nSave\r\n`, blocks 2,
matched label+button True, raw_cer 0.0, word_recall label 0.5 / button 1.0 / all 0.6, ms total
854.5 (capture 497.7, OCR 164.3), uniform_capture False, child rc 0. Artifacts retained:
lab/tasks/T-599-evidence/live/transcript.json, live/ui.png (7426 B), live-run.log; dry_run.json.

Tests: `python -B -m unittest tests.test_av_ocr_e2e -v` → Ran 14 tests OK rc0 twice
(lab/tasks/T-599-evidence/unittest.log, unittest-run2.log); the live test is optional and ran here
(temp Tesseract env present). Docs: docs/nexus/AV-OCR-E2E-R0.md.

Limitations: Windows-only live pass; OCR is degraded pixel evidence (not UIA); window title not in
client capture (informational only); strict word-boundary matching (so "Save" never matches
"saved"); single-run timings; Tesseract/Pillow payload stays in the temp env.
