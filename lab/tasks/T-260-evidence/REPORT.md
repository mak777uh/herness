# T-260 — UI live stream: equal/longer overwrite and terminal done-before-stop (room-ui, 17.12.2026)

## RED before fix
- `red-before-fix.txt`: after adding 3 worker tests, old code produced **1 passed / 3 failed**:
  - `stream_monitor_detects_equal_length_overwrite` — FAILED (new equal-length run not observed);
  - `stream_monitor_detects_longer_overwrite_from_start` — FAILED (run_start/начало нового потока потеряно);
  - `stream_monitor_final_drain_delivers_done_before_stop` — FAILED (Finished без терминального Live done).
- Old mechanism: monitor started `offset = metadata.len()` inside thread; `tail_events` reset only when `len < offset`; stop loop exited without a final poll.

## Fix (UI only)
- `herness-ui/src/stream.rs`: added `StreamTailState` (`at_end` / `at_start`), FNV-1a fingerprint of the consumed prefix, and `tail_events_tracked`. A changed consumed prefix resets read to byte 0 even when new size >= old (equal/longer rewrite); ordinary appends keep reset=false; complete-line/broken-line semantics preserved. Existing `tail_events` API kept unchanged for compatibility.
- `herness-ui/src/worker.rs`: monitor captures `StreamTailState::at_end` synchronously before spawning thread/run; uses tracked tail; after stop does a guaranteed final poll/drain before joining. Worker still joins monitor before sending Finished, so final Live done precedes Finished.
- Test-harness only: `a11y.rs` / `app.rs` headless debug tests clear ignored `TexturesDelta` (no renderer consumes uploads) so egui's unapplied-delta debug assertion doesn't fail otherwise-green T-176/T-170 tests. Runtime app untouched.

## Tests
- `all-ui-tests.txt`: `cargo test -- --test-threads=1` in `herness-ui`: lib **143 passed**, bin **4 passed** (including all T-170/T-176 tests); CLI/doc 0 tests; rc 0.
- `worker-tests-x5.txt`: worker suite 4/4 passed in 5 consecutive runs (new 3 + existing stream monitor test).
- stream tracked test 10/10 included in lib run (`tail_events` truncate regression still passes).
- `cargo test --lib worker::` after RED fix: 4/4; `cargo test --lib stream::`: 10/10.

## Limits
- Temp filesystem-only Rust tests; no live QEMU / real GUI deployment / screenshot; active GUI untouched; no sealed/loopmod/accept/gates changes.
- Final drain is one synchronous poll after stop is observed; no wait loop for late asynchronous writers (existing worker contract writes done before accept-run exits, then joins monitor before Finished). Test covers done written immediately before stop.
- Only UI unit/bin tests run; no runtime restart/deploy.
