"""T-543: generic atomic JSONL append for logs with lock, fsync and torn-tail policy.

Pure helper (stdlib only), no network, no runtime wiring. Pattern reused from
core/web_cache.append: one serialized line per call, appended with O_APPEND under an
OS-visible advisory lock held on ``<path>.lock`` while the target tail is checked,
the line is written in one ``os.write`` and ``os.fsync`` is called on the target.

Torn-tail policy:
  * ``read_valid_lines`` reads existing records and *skips* an unterminated last
    line (a torn tail) or the whole file if it ends mid-character; complete prior
    lines are still returned. It is read-only and never repairs.
  * ``append_line`` REFUSES (``TornTailError``) when an existing file does not end
    with ``\\n``; anything non-newline-terminated is an ambiguous tail that must be
    recovered explicitly so that a later append cannot fuse two records into one.
  * ``truncate_torn_tail`` is the explicit opt-in recovery: under the same lock
    it cuts the file back to the last ``\\n`` and fsyncs; returns removed byte
    count. Never called implicitly; an unreadable target raises ``JsonlError``.

Not a replacement for a journal hash chain or for fsyncing the parent directory:
rename/create metadata durability is the filesystem's business. Advisory locks
are mandatory across all writers of the same log; a writer that bypasses the lock
is outside this helper's guarantee.
"""
from __future__ import annotations

import contextlib
import json
import os
from pathlib import Path
import stat
from typing import Any

__all__ = [
    "AtomicJsonl",
    "JsonlError",
    "TornTailError",
    "DEFAULT_MAX_LINE_BYTES",
]


class JsonlError(ValueError):
    """Invalid JSONL helper input or log state."""


class TornTailError(JsonlError):
    """Append refused: the existing file has an unterminated tail (torn write?)."""


DEFAULT_MAX_LINE_BYTES = 1024 * 1024
# On Windows this Python gives os.open fds text-mode newline translation unless
# O_BINARY is set explicitly (a raw b"\n" becomes b"\r\n" on disk). All
# file I/O here is byte-exact JSONL, so every os.open passes O_BINARY.
O_BINARY = getattr(os, "O_BINARY", 0)


def _ensure_parent(path: Path) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise JsonlError(f"cannot create parent directory: {exc}") from exc



def _read_exact(path: Path) -> bytes:
    """Read raw bytes without newline translation; raise FileNotFoundError if absent."""
    fd = os.open(str(path), os.O_RDONLY | O_BINARY)
    try:
        chunks = []
        while True:
            chunk = os.read(fd, 1 << 20)
            if not chunk:
                break
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        os.close(fd)


def _ensure_binary(fd: int) -> None:
    """Force byte-exact I/O on Windows CRT descriptors (O_BINARY is not always honoured)."""
    if os.name == "nt":
        import msvcrt
        if hasattr(msvcrt, "setmode"):
            msvcrt.setmode(fd, os.O_BINARY)


@contextlib.contextmanager
def _locked(path: Path):
    """Advisory OS lock held on a sibling ``.lock`` file (never the log itself).

    Windows: ``msvcrt.locking`` on one byte at offset 0 of a non-empty lock file;
    POSIX: ``fcntl.flock`` exclusive. The lock file is created once, made
    non-empty once, and never unlinked (unlinking would race with waiting
    writers holding the old inode).
    """
    lock_path = path.with_name(path.name + ".lock")
    _ensure_parent(lock_path)
    try:
        fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR | O_BINARY, 0o600)
    except OSError as exc:
        raise JsonlError(f"cannot open lock file: {exc}") from exc
    locked = False
    try:
        _ensure_binary(fd)
        if os.name == "nt":
            import msvcrt
            if os.fstat(fd).st_size == 0:
                os.write(fd, b"\0")
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX)
        locked = True
        yield
    finally:
        try:
            if locked:
                if os.name == "nt":
                    import msvcrt
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


class AtomicJsonl:
    """One JSON-object-per-line log with locked, fsynced, torn-tail-safe appends."""

    def __init__(self, base: str | Path, *, max_line_bytes: int = DEFAULT_MAX_LINE_BYTES,
                 encoding: str = "utf-8"):
        if not isinstance(base, (str, Path)) or not str(base):
            raise JsonlError("base must be a nonempty filesystem path")
        if type(max_line_bytes) is not int or max_line_bytes < 1:
            raise JsonlError("max_line_bytes must be a positive integer")
        if not isinstance(encoding, str) or not encoding:
            raise JsonlError("encoding must be a nonempty string")
        self.base = Path(base)
        self.max_line_bytes = max_line_bytes
        self.encoding = encoding

    # ---- path helpers -------------------------------------------------
    @property
    def lock_path(self) -> Path:
        return self.base.with_name(self.base.name + ".lock")

    def exists(self) -> bool:
        return self.base.exists()

    def _reject_non_regular(self) -> None:
        if os.path.lexists(self.base) and (self.base.is_dir() or self.base.is_symlink()):
            raise JsonlError("target must be a regular file")
        if not self.base.exists():
            return
        try:
            st = os.stat(self.base, follow_symlinks=False)
        except OSError as exc:
            raise JsonlError(f"cannot stat target: {exc}") from exc
        if not stat.S_ISREG(st.st_mode):
            raise JsonlError("target must be a regular file")

    # ---- encoding -----------------------------------------------------
    def encode(self, obj: Any) -> bytes:
        """Canonical single-line JSON bytes with trailing newline; rejects non-JSON."""
        try:
            text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"),
                              allow_nan=False, check_circular=True)
        except (ValueError, TypeError, RecursionError) as exc:
            raise JsonlError(f"value is not JSON-serializable: {exc}") from exc
        if "\n" in text or "\r" in text:
            # json.dumps escapes control characters in strings, so this is
            # defensive only (e.g. a future indent/separator change).
            raise JsonlError("serialized JSON must be a single line")
        try:
            data = (text + "\n").encode(self.encoding)
        except UnicodeError as exc:
            raise JsonlError(f"cannot encode as {self.encoding}: {exc}") from exc
        if len(data) > self.max_line_bytes:
            raise JsonlError("serialized line exceeds max_line_bytes")
        return data

    # ---- append -------------------------------------------------------
    @staticmethod
    def _tail_state(target: Path) -> str:
        """Return 'missing' | 'empty' | 'ok' | 'torn' for the target's last byte."""
        try:
            with target.open("rb") as fh:
                fh.seek(0, os.SEEK_END)
                size = fh.tell()
                if size == 0:
                    return "empty"
                fh.seek(-1, os.SEEK_END)
                return "ok" if fh.read(1) == b"\n" else "torn"
        except FileNotFoundError:
            return "missing"
        except OSError as exc:
            raise JsonlError(f"cannot inspect target tail: {exc}") from exc

    def append_line(self, obj: Any) -> Any:
        """Append one JSON value as a line; returns ``obj`` like web_cache.append.

        Raises TornTailError (without touching the file) if the existing file does
        not end with a newline. Raises JsonlError for invalid input; the file is
        not created when ``obj`` cannot be serialized.
        """
        line = self.encode(obj)
        self._reject_non_regular()
        with _locked(self.base):
            self._reject_non_regular()
            if self._tail_state(self.base) == "torn":
                raise TornTailError("unterminated JSONL tail; refusing append (no rewrite)")
            try:
                fd = os.open(str(self.base), os.O_WRONLY | os.O_CREAT | os.O_APPEND | O_BINARY, 0o600)
            except OSError as exc:
                raise JsonlError(f"cannot open target for append: {exc}") from exc
            try:
                _ensure_binary(fd)
                written = os.write(fd, line)
                if written != len(line):
                    raise OSError("short locked append write")
                os.fsync(fd)
            except OSError as exc:
                raise JsonlError(f"append write/fsync failed: {exc}") from exc
            finally:
                os.close(fd)
        return obj

    # ---- read ---------------------------------------------------------
    def read_valid_lines(self) -> list[Any]:
        """Return JSON values of complete valid lines; skip torn tail/incomplete lines.

        A line is complete only if it ends in ``\\n``. The unterminated tail is
        never parsed (even if it happens to be valid JSON without a newline).
        Invalid UTF-8 or invalid JSON complete lines inside the file are skipped
        too, because a log may already contain foreign/corrupt lines; use
        ``scan`` for accounting.
        """
        return self.scan()["records"]

    def scan(self) -> dict:
        """Read-only report: records, complete/invalid/torn accounting.

        Keys: records (list of parsed JSON values), ok (count of parsed complete
        lines), invalid (complete lines that were not valid JSON), torn_tail
        (bool: file non-empty and not newline-terminated), torn_tail_bytes,
        size, exists.
        """
        report = {"records": [], "ok": 0, "invalid": 0, "torn_tail": False,
                  "torn_tail_bytes": 0, "size": 0, "exists": self.base.exists()}
        if not report["exists"]:
            return report
        self._reject_non_regular()
        try:
            raw = _read_exact(self.base)
        except OSError as exc:
            raise JsonlError(f"cannot read target: {exc}") from exc
        report["size"] = len(raw)
        if raw and not raw.endswith(b"\n"):
            report["torn_tail"] = True
            report["torn_tail_bytes"] = len(raw) - (raw.rfind(b"\n") + 1)
            raw = raw[: raw.rfind(b"\n") + 1]
        for chunk in raw.split(b"\n"):
            if not chunk.strip():
                continue
            try:
                value = json.loads(chunk.decode(self.encoding))
            except (UnicodeError, ValueError):
                report["invalid"] += 1
                continue
            report["ok"] += 1
            report["records"].append(value)
        return report

    # ---- explicit recovery -------------------------------------------
    def truncate_torn_tail(self) -> int:
        """Recovery: drop bytes after the last newline (or whole unterminated file).

        Explicit opt-in only; returns the number of bytes removed (0 if the file
        is missing/empty or already newline-terminated: no-op, no rewrite). Must
        only be used when no other writer can be mid-append outside the lock;
        with well-behaved writers the lock serializes this with appends.
        """
        self._reject_non_regular()
        with _locked(self.base):
            self._reject_non_regular()
            state = self._tail_state(self.base)
            if state in ("missing", "empty", "ok"):
                return 0
            try:
                fd = os.open(str(self.base), os.O_RDWR | O_BINARY)
            except OSError as exc:
                raise JsonlError(f"cannot open target for recovery: {exc}") from exc
            try:
                _ensure_binary(fd)
                size = os.lseek(fd, 0, os.SEEK_END)
                pos = size
                last_nl = -1
                while pos > 0:
                    step = min(65536, pos)
                    pos -= step
                    os.lseek(fd, pos, os.SEEK_SET)
                    chunk = os.read(fd, step)
                    idx = chunk.rfind(b"\n")
                    if idx != -1:
                        last_nl = pos + idx
                        break
                cut = last_nl + 1
                os.ftruncate(fd, cut)
                os.fsync(fd)
            except OSError as exc:
                raise JsonlError(f"torn-tail recovery failed: {exc}") from exc
            finally:
                os.close(fd)
            return size - cut
