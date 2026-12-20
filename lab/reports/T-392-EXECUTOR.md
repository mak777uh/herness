# T-392 — UI P1: chat history read_rows report — partial/missing/permission errors visible, no silent filter_map drop

**Status: PASS (tested local slice, herness-ui-rs commit `844e2da`).** No deploy to active prod/GUI/root; no keys/secrets; local commit only, not pushed. Only `herness-ui/src/cells.rs` + `herness-ui/src/app.rs` committed; concurrent `herness-ui/src/worker.rs` edit by another executor left untouched.

## Root cause (H-003)
`cells::read_rows` did `let Ok(text) = fs::read_to_string(path) else { return Vec::new(); }` and `text.lines().filter_map(|l| serde_json::from_str(...).ok())`: permission/I/O errors looked like an empty chat, broken JSONL lines were silently dropped, and a trailing partial line vanished without notice.

## Implemented (cells.rs)
- `HistoryFileState { Missing, Empty, Ok, Error }` and `ReadReport { rows, file_state, skipped_lines, trailing_partial, read_error, last_valid_offset }` with `is_degraded()` and `warning_text()`.
- `read_rows_report(path)`: byte-accurate line walk (LF offsets, CR-tolerant trim); valid rows collected; non-empty lines that fail to parse count in `skipped_lines`; a final line without newline that fails to parse is `trailing_partial = true` (separate from skipped middle lines); `last_valid_offset` = byte offset after the last valid complete line; `Missing` for genuinely absent file, `Empty` for 0-byte file, `Error` + `read_error` for unreadable path (incl. existing directory / access denied); read-only, **never rewrites or repairs the file**.
- `read_rows(path)` kept as compatibility wrapper returning `report.rows`.
- `Cell.history_report: ReadReport` populated by `Cell::from_meta`.

## Implemented (app.rs)
- `rows_report_with_telemetry(path)` replaces the old `.rows`-only read in `refresh_active_history` / `reload_active_session`; `refresh_active_history` now also replaces rows when the new read is degraded (so a permission error is shown honestly instead of masked by stale in-memory rows).
- `history_warning_ui(ui)` + `history_warning_rendered` painted in `chat_ui` before the error banner: WARN frame with `warning_text()` — «История чата прочитана частично: пропущено строк: N, последняя строка недописана (обрыв записи). Показано валидных строк: M. Файл не изменён.» or «История чата не прочитана: <path>: <err>. Показано строк: M. Файл не изменён.»; healthy/missing/empty history shows nothing.

## Evidence (lab/tasks/T-392-evidence; rc/sha256 in result)
- `lib-t392.cells.log` — `cargo test --lib t392_history`: **2 passed** (missing/empty/valid/directory Error/denied read; mid-corrupt + trailing partial with skipped=2, trailing flag, last_valid_offset, file bytes unchanged).
- `lib-cells.log` — `cargo test --lib cells::`: **28 passed, 0 failed**.
- `bin-t392.ui.log` — `cargo test --bin herness-ui t392`: **1 passed** — headless egui gate: real `rows_report_with_telemetry` on a real chat.jsonl with a broken middle line + trailing partial → valid row kept (1), skipped=1, trailing=true, file bytes identical; `history_warning_ui` paints «прочитана частично», «пропущено строк: 1», «недописана», «Файл не изменён»; healthy history has no banner.
- `bin-t391-regression.log`, `bin-t393-regression.log` — prior UI gates still pass.
- `build-bins.log` — `cargo build --bins` rc 0.
- `lib-full.log` — **214 passed / 1 failed** (`t176_modal…` pre-existing epaint Dropped TexturesDelta).
- `bin-full.log` — **24 passed / 2 failed** (`t170_*` pre-existing epaint texture-delta).

## Limitations
- No live desktop screenshot (same environment issue as T-391/T-393); UI verified by headless egui gate on painted shapes.
- `Cell` has one report for the last read; other views that call `read_rows` directly (cli.rs) still get `Vec` only (compat wrapper) — their report-aware surfacing is out of this slice.
- Tests ran with `TEMP/TMP=target	mp	391` (sandbox os error 5 on default temp).
- Brief concurrent compile interference from another executor editing `herness-ui/src/worker.rs` during evidence runs; final logs above are after it compiled; my commit excludes that file.
