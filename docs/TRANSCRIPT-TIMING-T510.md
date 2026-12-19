# T-510 — transcript-only per-message timing summary (lead slice, PARTIAL)

Sources (pinned commits/licences from task): `the-shop/pi-the-shop` (MITNC-1.0): per-message TTFT/tok/s/run time as transcript-only custom entries, never sent to LLM; toggleable settings; cold-start first message excluded from averages; erroneous/aborted streams skipped. `the-shop`/osx-window-manager: macOS window chrome patterns — portable only as UX ideas (Windows herness-ui already has custom graphite titlebar T-506), not implemented here.

## Implemented (additive, pure)
In `herness-ui-rs/src/metrics.rs`:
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
