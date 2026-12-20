# AV-OCR-ENV-R0 — optional disposable OCR environment helper (T-594)

**Status: P1 code helper, pure stdlib, network only for the real setup (not for --dry-run).**
`tools/av_ocr_env.py` creates a DISPOSABLE venv inside the system temp directory
(`%TEMP%\av-ocr-env-<random>\.venv`), installs `pytesseract` and `Pillow` there (never into the
global Python), tries to find/fetch a portable Tesseract into the same temp directory and writes
`<root>/env.json` with the manifest. Nothing is written to the repository or user profile; the
temporary root can be deleted by the caller after the experiment.

## Commands
```
python -B tools/av_ocr_env.py --dry-run          # offline plan JSON, rc 0, nothing created
python -B tools/av_ocr_env.py --root <temp dir>  # reuse a temp dir (must be under the system temp)
python -B tools/av_ocr_env.py                    # real setup: temp venv + pip + tesseract search/fetch
```
Exit codes: 0 = environment created (status `OCR_READY` or honest `OCR_UNAVAILABLE`), 2 = invalid
input (root outside temp / bad CLI argument), 3 = venv/pip step failed (`status: SETUP_FAILED`
with `error`).
Output JSON `{schema: agentview.ocr-env.v1, dry_run, root, venv, python, pillow, pytesseract,
tesseract_path, tesseract_version, tessdata_prefix?, downloads[{url, name, ok, bytes, sha256,
expected_sha256, reason, extract, …}], status: OCR_READY|OCR_UNAVAILABLE|SETUP_FAILED,
global_install: false}`.

## Tesseract candidates
`TESSERACT_URLS` lists the UB Mannheim builds; `TESSERACT_SHA256` pins the sha256 of downloaded
files (recorded and checked on download). A candidate is downloaded only into the temp dir
(bounded 96 MB), then extracted with `7z` if present (no elevation, no registry, installer never
run) — `tesseract.exe` + `tessdata/` land in `<root>/tesseract/`. If extraction is unavailable the
installer is attempted silently into the temp dir (may need elevation; a failure is recorded in the
manifest and the status becomes `OCR_UNAVAILABLE`). `tessdata_prefix` points at the extracted
`tessdata` directory for pytesseract callers (`TESSDATA_PREFIX` env or `--tessdata-dir`).

## Measured on this host (2026-12-20)
* `--dry-run` → rc 0, JSON above (`lab/tasks/T-594-evidence/dry_run.json`).
* Fresh real run (`run4.json`, rc 0): status `OCR_READY`, Python 3.13.15, Pillow 13.0.0,
  pytesseract 0.3.13 in the temp venv; downloaded
  `tesseract-ocr-w64-setup-5.4.0.20240606.exe` (GitHub UB-Mannheim release), 50 175 248 bytes,
  sha256 `c885fff6998e0608ba4bb8ab51436e1c6775c2bafc2559a19b423e18678b60c9` (matches the pin);
  extracted with 7z into `<root>/tesseract/tesseract.exe`, `tesseract v5.4.0.20240606` (leptonica
  1.82.0); `tessdata_prefix=<root>/tesseract/tessdata`.
* Smoke OCR in the temp venv: PIL-drawn text "HELLO AV" → pytesseract text `HELLOAV` rc 0,
  languages `eng`, `osd`. Global Python has no pytesseract and PATH has no tesseract.
* Earlier attempts (kept as evidence): `run.log` — an older URL 404s, an unreachable NSIS mirror
  downloaded but executing it needed elevation (WinError 740); `run3.json` — same settings before
  the TESSDATA_PREFIX fix (`TESSDATA_PREFIX=tesseract` failed for OCR; fixed to `tesseract/tessdata`).

## Tests (`tests/test_av_ocr_env.py`, 9 methods OK twice, offline)
Dry-run rc0/JSON structure/pins, plan uses OS temp dir and creates nothing, offline `run(offline=True)`
returns plan only, non-temp root refused (and not created), download refuses non-temp target,
`find_tesseract` None or str, CLI invalid root rc2 typed INVALID_INPUT, unknown argument rc2, pins
correspond to listed URLs. Run: `python -B -m unittest tests.test_av_ocr_env -v`.

## Limits
Network-dependent real setup (pip index + Tesseract download/extract); extraction needs 7z for the
NSIS installer without elevation; no OCR quality metrics here (executor-research T-580/T-592);
the temp root is left for the caller to inspect/clean; OCR_UNAVAILABLE is returned honestly when
tesseract cannot be found or obtained.
