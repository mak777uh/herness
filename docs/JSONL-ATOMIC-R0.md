# JSONL-ATOMIC-R0 — generic atomic JSONL append helper (T-543)

`core/jsonl_atomic.py` is a pure stdlib helper for append-only JSONL logs. It is the
generic twin of the `core/web_cache.append` / `read` pattern (lock → tail check →
single `O_APPEND` write → `fsync`), without cache schema or TTL. No runtime wiring,
no network, no wall-clock defaults.

## API

| Call | Behaviour |
| --- | --- |
| `AtomicJsonl(base)` | Target path `base`; optional `max_line_bytes` (default 1 MiB) and `encoding` (default utf-8). Constructor accepts str/Path only. |
| `append_line(obj)` | Serializes one compact JSON line (ensure_ascii=False, NaN/Inf refused), takes the advisory lock on `<base>.lock`, refuses a non-newline-terminated tail, appends the line, fsyncs the file; returns `obj`. Parent directory created on first append. |
| `read_valid_lines()` | Read-only: parses complete newline-terminated lines, returns valid JSON values; skips an unterminated last line (torn tail, even if parseable or ending mid-UTF-8), blank lines and invalid complete lines. Missing file → `[]` (no file created). |
| `scan()` | `{records, ok, invalid, torn_tail, torn_tail_bytes, size, exists}` accounting. |
| `truncate_torn_tail()` | Explicit opt-in recovery: under the same lock cuts back to the last `\n` (whole file if none), fsyncs, returns removed byte count; no-op returning 0 on missing/empty/clean files. Never called implicitly. |

Errors: `JsonlError(ValueError)` for bad input/log state; `TornTailError(JsonlError)`
when append is refused because the tail is unterminated. Invalid `obj` never creates
or touches the file (serialization happens before the lock).

## Torn-tail policy

- A line is committed only when it ends with a newline. A writer that died mid-line
  leaves an unterminated tail; `append_line` then refuses with `TornTailError` and does
  not rewrite or truncate anything, because appending after a torn fragment would fuse
  the fragment and the new record into one unparseable line.
- `read_valid_lines` still returns the complete lines before the torn tail, so readers
  do not lose history to one interrupted write.
- Recovery is explicit: inspect `scan()["torn_tail"]`, call `truncate_torn_tail()` (a
  no-op on a clean file) only after deciding the tail is garbage, then append again.
- A torn *middle* line followed by a later writer's newline cannot be distinguished
  from ordinary corruption by this helper; it is reported in `invalid` and skipped,
  not repaired.

## Locking and durability facts

- Advisory lock: `msvcrt.locking(LK_LOCK)` on one byte of `<base>.lock` on Windows,
  `fcntl.flock(LOCK_EX)` on POSIX. The lock file is created once and never unlinked
  (no inode race); it persists next to the log.
- On Windows this Python (3.13, Windows 11) was observed returning descriptors with
  newline translation unless `O_BINARY`/`msvcrt.setmode(fd, O_BINARY)` is applied: a
  raw `os.write(fd, b"a\n")` landed as `a\r\n` on disk. The helper therefore opens
  every descriptor with `O_BINARY` **and** calls `setmode(fd, O_BINARY)` on
  Windows, and reads bytes back with `os.read` rather than translated paths, so files
  always end with a single `\n` byte.
- `os.fsync` is called on the target fd after the write (and after an ftruncate in
  recovery). Parent-directory fsync (directory entry durability) is not performed;
  that matters for new-file creation crash semantics on some POSIX filesystems.
- Writers that bypass the lock are outside the guarantee; the byte-level atomicity of
  a single `O_APPEND` write on a local filesystem is assumed (true for local NTFS/ext4
  appends within a lock, not for NFS).
- `json.dumps` coerces non-string dict keys to strings (`{1: x}` → `{"1": x}`); the
  helper does not reject that, callers needing strict keys validate before calling.
- This is not a tamper-evident journal: an arbitrary rewrite passes. For that use
  `core/journal_checkpoint.py` / `core/journal_anchor.py`.

## Tests (offline, temp dirs only)

`python -B -m unittest tests.test_jsonl_atomic -v` — 22 tests, rc0 (see
`lab/tasks/T-543-evidence/unittest.log`): round-trip, missing/empty files, invalid
values, size cap, embedded newlines, torn tails (fragment, parseable JSON without
newline, mid-UTF-8, huge), refusal without rewrite, explicit recovery, 8 threads × 40
records and 4 spawned processes × 30 records whole-line/lossless checks, lock
serialization, lock-file persistence.

## Limits

Pure helper only: no runtime log is wired to it, no network or active root touched.
Crash-durability semantics depend on the OS/filesystem flush behaviour; concurrency
tests run on local temp storage only. POSIX `fcntl` branch is written per the
`web_cache` pattern but not executed on this Windows host.
