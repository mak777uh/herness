# T-543 — generic atomic JSONL append helper (`core/jsonl_atomic.py`)

**Verdict: PASS for the pure helper slice.** Added `core/jsonl_atomic.py` (stdlib only, no
runtime wiring): `AtomicJsonl(base)` with `append_line(obj)` (compact UTF-8 JSON
serialization, `allow_nan=False`; refusal before the file is touched), advisory OS lock
on `<base>.lock` (`msvcrt.locking(LK_LOCK,1)` on Windows, `fcntl.flock(LOCK_EX)` on POSIX,
mirroring `core/web_cache._lock`), torn-tail refusal (`TornTailError` when the existing
file does not end with `\n`, no rewrite), one `O_APPEND` write + `os.fsync`, read-only
`read_valid_lines()` / `scan()` that skip an unterminated last line (also parseable-one-
without-newline, mid-UTF-8, and 200 KB torn tails) plus invalid complete/blank lines, and
explicit opt-in recovery `truncate_torn_tail()` (locked, ftruncate to last `\n`, fsync,
returns removed bytes; no-op 0 on missing/empty/clean files). Default cap 1 MiB/line.
Docs: `docs/JSONL-ATOMIC-R0.md`.

**Windows finding handled.** On this Python 3.13/Windows host `os.open` returned
text-mode descriptors: a raw `os.write(fd, b'{"a":1}\n')` landed on disk as
`{"a":1}\r\n` (first run failed `test_lock_file_persists_and_nonempty`). The helper now
passes `os.O_BINARY` on every `os.open`, calls `msvcrt.setmode(fd, O_BINARY)` as a
defensive shim, and reads bytes via `os.read`. After that the suite passes and files
end with a single `\n`.

Test-development corrections (transparent): (1) `json.dumps` coerces non-string keys
(`{1: "k"}` → `{"1":"k"}`); the test now checks that coercion instead of claiming
rejection; (2) invalid complete lines are not repaired, so `scan()` reports exactly the
2 invalid lines present in the fixture (`ok/invalid = 4/2`); (3) the truncate test now
expects the two complete lines to survive (`n=1, 2, 3` after the next append);
(4) directory-refusal test creates the directory with `parents=True`; (5) the
whole-module determinism run is 3× `Ran 22 tests ... OK`.

Evidence (`lab/tasks/T-543-evidence/`):
- `unittest.log` — `python -B -m unittest tests.test_jsonl_atomic -v` → Ran 22 tests, OK, rc0.
- `determinism.log` — three consecutive whole-module runs, each rc0 / OK.
- `diff.patch` — working diff of the five authored files.
- sha256: `core/jsonl_atomic.py` 71bdfd0c…, `tests/test_jsonl_atomic.py` d2c57655…,
  `docs/JSONL-ATOMIC-R0.md` 4cc8fb12….

**Limitations.** Pure helper only — nothing wired into runtime logs (`core/journal.py`,
`intake/history.jsonl`, task board untouched), no network/active root touched, no
wall-clock defaults. POSIX `fcntl` branch exists per the `web_cache` pattern but was
not executed on this Windows host. `os.fsync` covers the target fd only (no
parent-directory fsync); a torn middle line followed by a newline is reported as
invalid and skipped, not repaired; `O_APPEND` atomicity is assumed for well-behaved
lock-respecting writers on a local filesystem; not tamper-evident (use
`core/journal_checkpoint.py` for that). Concurrency proven with 8 threads × 40 records
and 4 spawned processes × 30 records on local temp storage only.
