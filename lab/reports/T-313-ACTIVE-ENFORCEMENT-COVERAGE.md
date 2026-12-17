# T-313 — active enforcement coverage (read/list/search + net special path)

**Status: PASS evidence/classification + tests; no implementation or new powers/activation.** T-302 facts authoritative: active registry = read/list/search; head candidate; write/seal/netprobe quarantined; net special path outside registry and not granted by default. All 51 limit rows are machine-readable in research/outputs/enforcement-active-coverage.json and lab/reports/T-313-ACTIVE-ENFORCEMENT-COVERAGE.json; no silent claims.

## Counts by machine class (51 rows)

| class | count |
|---|---:|
| ENFORCED_RUNTIME | 28 |
| ENFORCED_BY_OS | 1 |
| OBSERVED_ONLY | 0 |
| DECLARATIVE_ONLY | 18 |
| NOT_IMPLEMENTED | 4 |

**ENFORCED_RUNTIME** includes code-level construction limits (no spawn/write/bridge, one file/dir path); **ENFORCED_BY_OS** is the kernel `openat2` path scope for read; `OBSERVED_ONLY` has no rows (no telemetry-only limit claimed). `DECLARATIVE_ONLY` = declared in card but not enforced by any layer; `NOT_IMPLEMENTED` = no mechanism in active path.

## What is actually enforced (evidence)

- **read:** `READ_OUTPUT=8192` byte window checked at `loopmod.rs:543,1190` (card says `output_bytes=8000`; response suffix can add metadata); `MAX_FILE=1MiB` checked at `loopmod.rs:1149`; read uses openat2 `BENEATH|NO_SYMLINKS` (path matrix 72/72); one file/no spawn/no write/no bridge by construction. **Not enforced:** card `line_count 1..200` (runtime second arg is a start line, no line_count field), `outputs.lines.max 200` (only byte window), `max_bytes_read 65536` (runtime reads/hashes up to 1MiB); wall/cpu/memory/max_open_fds declared only; no setrlimit.
- **list:** `LIST_LIMIT=100` checked at `loopmod.rs:988,1070-1085`; tests `w12_list_100`, `w12_list_101`, `w12_list_200`, `w12_list_201`; metadata-only/no write/no bridge/no spawn by construction; symlink skip/count and path checks pass path matrix. **Not enforced:** `output_bytes=8000` (no byte cap; 100 entries plus marker/tail may exceed), wall/cpu/memory/max_open_fds declared only.
- **search:** `MAX_FILES=500` (file_capped + `S15_SCAN_PARTIAL`), `MAX_DEPTH=4` (depth_capped), `MAX_FILE=1MiB` per file skip, `MAX_MATCHES=40` display cap (total matches still counted), min 2-char needle; tests `scan_coverage_file_cap_marks_partial`, `scan_coverage_depth_cap_marks_partial`, `поиск_называет_нечитаемые_файлы`, `поиск_отбивает_короткую_иголку_и_не_каталог`; symlink skip/count/path matrix pass. **Not enforced / gaps:** card values `max_files=0`, `max_depth=0`, `max_bytes_read=0`, `outputs.matches.max=100` conflict with actual runtime 500/4/1MiB/40; `query.max_bytes=256` has no runtime max check (only min 2); `output_bytes=32000` no explicit byte cap; wall/cpu/memory/max_open_fds declared only; no setrlimit.
- **net special path (not active):** `registry_allows_state` special-cases `net` regardless of registry state (`loopmod.rs:1506-1512`) but `tool_authority` still requires `net` in the run grant; default grants read/list/search do not include it → S6 refusal. If granted, policy `net-allow-bridge` allows only `net:bridge-host:8790`, and `tool_net` uses host bridge `Granted::connect`, no direct socket/shell. **No net card, no wall/output/timeout matrix, no live net test**; N-01..N-04/K-03 remain separate open security gaps. No activation/permission change.
- **OS class:** read path scope via kernel openat2; no `setrlimit`/`RLIMIT_` found; no OS CPU/memory/fd limits for active tools. `max_open_fds` declared-only everywhere.

## Tests actually run (existing; no source changes)

- `cargo test --release --lib -- --test-threads=1`: **257 passed, 0 failed, 0 ignored**, 3.63 s (`cargo-test-lib.log`); includes list 101/200/201, search file/depth cap, read output cap, path matrix tests.
- `tests/test_enforcement_matrix.py`: 10 checks, 0 fail; `tests/test_list_card_matrix.py`: 10 checks, 0 fail; `tests/test_list_contract.py`: 8/8; `tests/test_path_matrix.py`: 72/72 and 6/6; `tests/test_enforceability_r1.py`: 6/6. Logs in T-313 evidence.
- **Test gaps (not hidden):** no dedicated read >1MiB file exceed test; no read >200 short-lines/line_count exceed test; no read 64KiB max_bytes_read exceed test (not enforced); no search >256-byte query test; no search/list output_bytes exceed test; no wall/cpu/memory/max_open_fds OS exceed test (not implemented); no live net test (not active, forbidden). These are recorded in JSON `known_gap`/`test_result`.

## Gaps / disposition (future tasks; no code here)

- **P0 fix candidates:** align card values with runtime (or implement missing): read `line_count`/`lines.max`, `max_bytes_read` 64KiB vs 1MiB; search card `max_files/max_depth/max_bytes_read/matches.max` vs runtime 500/4/1MiB/40; search query max 256; list/search `output_bytes`; ensure no false declaration. **Do not activate/change limits in T-313.**
- **P1 measurement/OS:** wall_ms/cpu_ms/memory_bytes/max_open_fds/max_processes as declarative vs future OS enforcement (separate prereg; no setrlimit now); report `ENFORCED_BY_OS` only for openat2 path.
- **Net special path:** not active; separate security prereg N-01..N-04/K-03; no live test; special registry gate ≠ grant/policy.
- **Owner/lead decisions:** whether to fix card/runtime mismatch now (docs-only? code changes require prereg) or record waiver; no new powers, no active/network; QF-hold T-317 NO-GO remains; T-318 blocked; no new audits before measured exchange.
- **Not claimed:** digest/different; no full enforcement of all declared limits; no OS isolation proof; no net activation; no capability; no K9/safety proof; all 51 rows + exact tests/gaps in JSON; no silent pass.

**Evidence:** lab/tasks/T-313-evidence/ (`cargo-test-lib.log`, test logs, inspect scripts, `build_coverage.py`); research/outputs/enforcement-active-coverage.json; report JSON; lab STATE/STATUS/ISSUES/PROBLEMS/AUDIT-LOG updated. `run_lab`/pointers/seal checked before commit.
