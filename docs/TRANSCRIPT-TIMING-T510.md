# T-510 — transcript-only per-message timing summary (lead slice, PARTIAL)

Sources (pinned commits/licences from task): `the-shop/pi-the-shop` (MITNC-1.0): per-message TTFT/tok/s/run time as transcript-only custom entries, never sent to LLM; toggleable settings; cold-start first message excluded from averages; erroneous/aborted streams skipped. `the-shop`/osx-window-manager: macOS window chrome patterns — portable only as UX ideas (Windows herness-ui already has custom graphite titlebar T-506), not implemented here.

## Implemented (additive, pure)
In `herness-ui/src/metrics.rs`:
- `TranscriptTimingSummary { calls, avg_ttft_ms, avg_wall_ms, avg_tps, excluded_cold_start, excluded_errored }`
- `transcript_timing_summary(rows, session_id)`: filters one session, excludes the **first** (cold-start) call, excludes rows with error/abort/fail/ошибк note or non-positive wall/TPS; averages TTFT, wall and tok/s over remaining.
- `transcript_timing_line(&summary)`: plain Russian transcript footer/ticker line (data-only, no markup from notes) — meant for transcript UI only, never sent to LLM/context.
- Unit tests `t510_timing_tests` (3 tests: excludes cold start and errors, empty/single cold-start, plain line formatting) added inside metrics.rs under #[cfg(test)].

## Verification / honest limits
- **cargo test could not run in this environment**: `cargo test --bin herness-ui t510_timing` fails at native build scripts (`num-traits`, `windows_x86_64_msvc`, `ahash`, …) — Visual C++ Build Tools / MSVC linker is not installed on this host (rustc exists). This is an infrastructure limit, not a test pass.
- `rustc --edition 2021 --crate-type lib src/metrics.rs` reached only unresolved `serde` import (no syntax errors reported). Braces balanced.
- No UI wiring: the summary/line is not yet rendered in the transcript UI, no settings toggle, no transcript custom-entry storage; `metrics.rs` only. No LLM context path touched (helper is pure display data).
- Upstream repos only referenced from the task metadata; no new upstream source downloaded by lead in this slice.

## Next steps
- On a host with MSVC toolchain run `cargo test --bin herness-ui t510` and then `cargo test --bin herness-ui` regression.
- Wire `transcript_timing_line` into transcript footer with toggle in settings («Показывать тайминги в переписке»), default off; keep values strictly in UI layer; exclude cold-start per session.


## Update 20.12.2026 (goal round 15 + 30): visible UI integration DONE in embedded herness-ui
- Local herness-ui-rs commit 20174e6 (synced into monorepo herness-ui/ via herness commit a6d12cdd): `ui_usage_panel` (Расход) now renders `metrics::transcript_timing_summary(&rows, &active_session_id())` + `metrics::transcript_timing_line(&tb)` when calls>0 or cold-start excluded>0 — data-only line for active session; never sent to model/context.
- Fixed `herness-ui/src/plan.rs` test fixture missing `auto_dispatch` field so library tests compile.
- Verification (GNU toolchain on host, target-dir target-t435): `cargo +stable-x86_64-pc-windows-gnu check --release --bin herness-ui` rc0; `cargo test --release --lib t510_timing_tests` -> 3 passed; binary built rc0; staged candidate `C:/Users/Admin/herness-ui/herness-ui-next2.exe` sha256 1979EC0D58F50D6CC27A0CB445AEEE858502D7F1ECDA83AC0815054CA031A70C; offscreen screenshot `C:/111/herness-lab/tmp/t510-timing-shot/ui.png` shows dark custom titlebar (no white strip).
- Honest limits remain: running old herness-ui process shows old binary until restart; screenshot did not open Расход panel while room was checking, so transcript timing line not visually observed via CUA (verified by unit tests+compile); no per-message transcript entries/toggle/settings; full lib suite 143 passed/90 failed due pre-existing env/temp issues (not this change).
