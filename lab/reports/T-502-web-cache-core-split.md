# T-502 — T-450a cache core split (deterministic TTL/digest/roundtrip core, no scrub)

- Task: T-502 (parent: T-450, left untouched, still `done`/PARTIAL by lead in board).
- Executor: executor-code-r1. Date: 2026-12-19/20 (UTC+3 local).
- Commit: `f4693c6a` — "T-502 core: deterministic TTL/digest/roundtrip cache core (web_cache_core.py, no scrub) + 10 temp-dir tests; T-450 module untouched".
- Verdict: **PASS** for the bounded T-450a core-cache slice.

## What changed

Only two files were added (nothing else modified; no other agent's dirty files touched):

| File | sha256 |
|---|---|
| `core/web_cache_core.py` | `7007494a44088015b702c04ff9625764170b03579f4a2327592519e5307110cd` |
| `tests/test_t502_web_cache_core.py` | `a305376a806ef32032302b9c8c41b605cf7e6db793ff285fd4d4a81c3a9c50ac` |

### Core API (`core/web_cache_core.py`)

- Schema `herness.web-cache.core.v1` (distinct from T-450 `herness.web-cache.v1`; the core rejects the old schema).
- `utc(dt)`, `iso(dt)`, `parse_time(s)`: trusted tz-aware UTC clock only; canonical second-precision `YYYY-MM-DDTHH:MM:SSZ`.
- `canonical_json(value)` -> UTF-8 bytes (sorted keys, compact, `ensure_ascii=False`, rejects NaN/Infinity); `content_digest(value)` -> SHA-256 hex over canonical results payload only.
- `make_record(key, results_json, *, fetched_at, ttl_seconds, locale=None, provider=None, source_url=None)`: validates opaque `wc1-<64 lowercase hex>` key, non-empty dict/list payload, size ≤ `MAX_RECORD_BYTES`, `ttl_seconds` int in `1..MAX_TTL_SECONDS` (30 days, bool rejected), optional safe public provenance URL.
- `validate_record(rec, *, key=None, now=None) -> str`: schema, required fields, key/hash shapes, TTL arithmetic (`expires_at - fetched_at == ttl`), digest recomputation, payload/size; status `fresh` / `stale` / `clock-before-fetch` / `unknown` (no `now`).
- `freshness(record, *, now)`: status, remaining seconds (`0` once stale, `None` when clock-before-fetch), timestamps and content digest.
- `append(path, record)`: validates before any write (refused append creates no log and no lock file); regular-file check; OS advisory lock; single `os.write` + `fsync`; refuses unterminated tail without rewriting.
- `lookup(path, key, *, now)` (alias `get`): read-only under lock; only a verified `fresh` record is a hit, with `record` populated; newest `fetched_at` wins, same-instant ties deterministically take min canonical UTF-8 bytes regardless of append order; verified-but-expired records yield `status="stale", hit=False, record=None`; invalid/clock-before-fetch candidates never hit and are reported as `corrupt` when no fresh/stale record exists.
- `record_from_line(line)`: decodes one JSONL line (bytes/str) into an object or raises `CacheError`.
- Scope boundary: no scrub/PII/path/email/secret handling, no `cache_key` derivation, no network, no wall-clock, no daemon/telemetry; raw queries never reach this module (caller supplies an opaque key).

### Tests (`tests/test_t502_web_cache_core.py`)

10 tests, temp directories only, no network. They import only `core.web_cache_core` (not T-450's `web_cache`):
digest/determinism and UTC normalization; TTL boundaries (59.999999s fresh, 60s stale, 30d max, max+1 refused); invalid inputs (ttl, payloads incl. NaN/Inf, naive clock, bad key/locale/provider/url); roundtrip lookup/append/stale boundary/miss for other key/uppercase malformed key; tamper and schema refusal; corrupt/torn-line isolation and UTF-8/BOM handling; future-clock and stale-selection cases; same-instant tie determinism in both append orders; 4-process locked append (160 records, order-independent winner verified against reversed log); AST check that core imports no network/subprocess/tempfile modules and does not reference `scrub_query`/`cache_key`/the T-450 module.

## Verification (commands, rc, evidence)

Run from `C:\111\herness` with `C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe -B`:

1. `-m unittest tests.test_t502_web_cache_core -v` -> `Ran 10 tests ... OK`, rc=0.
   Log: `lab/tasks/T-502-evidence/test_t502_core.log`, sha256 `6beafa1b579d6990629508463bebb8e2cfcce7fd65013cb69bb38faf306d6ab3`.
2. Regression: `-m unittest tests.test_web_cache tests.test_web_cache_compact -v` -> `Ran 8 tests ... OK`, rc=0 (T-450 module untouched).
   Log: `lab/tasks/T-502-evidence/test_t450_regression.log`, sha256 `7185bc8890f344c791392cafc36293ec440128754aef7153187d8632e051b6c4`.
3. `git show --stat f4693c6a`: 2 files added, 714 insertions; `git status --short` for both paths is clean; T-450 files show no diff.

## Limitations / out of scope

- Does not replace or rewrite `core/web_cache.py` (T-450); the parent module and its tests are unchanged. Wiring the core into `web_search_pipeline.py` or T-450 is not part of this slice (pipeline still has only an optional probe).
- The core assumes the caller's key is privacy-safe; scrub/PII/path normalization remains T-450's heuristic and is explicitly outside this module. Payloads stored in the log are whatever the caller supplies (no content scrubbing).
- This implementation's schema string differs from T-450 (`herness.web-cache.core.v1` vs `herness.web-cache.v1`), so the two log formats are not interchangeable; records written by T-450 are rejected by the core.
- Advisory file lock only (no lock timeout/polling, no crash-recovery journal); an unterminated tail blocks further appends by design.
- No live network, no runtime/CLI activation, no performance benchmarking beyond the 4×40 append test.
