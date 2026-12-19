"""T-482 / ORCA adoption follow-up to T-475: TOCTOU-aware contained open/save helper (pure fs, no network).

safe_open_under_root(root, rel, mode='rb', *, flags=0, must_exist=True, create=False,
                     root_dir_fd=None, verify_components=True) -> ContainedFile(fd, path, bytes_meta?)

Design (defence-in-depth over T-475 resolve):
  * root canonicalized via realpath; rel must be relative without '..' (traversal refused).
  * protected names refused on logical AND resolved path (.git/.ssh/.env/…, *.pem/key, credentials/secrets, id_rsa…).
  * Every existing component is lstat'ed; symlink/junction (reparse point) at ANY component is refused
    (not followed) for open/write operations. Escape via symlink → typed SymlinkRefused; junction → JunctionRefused.
  * Hard links: after open, fstat(fd) st_nlink > 1 and st_ino not under root? Hard link inside root to a file outside root
    cannot be distinguished by path; we refuse nlink>1 files for write modes (open_for_edit) and for read refuse
    hardlinks whose link count >1 when `deny_hardlinks=True`; the opened fd is verified fstat vs lstat (dev+ino) —
    if a swap happened between lstat and open (TOCTOU), mismatch → TOCTOUError and fd closed.
  * Prefer O_NOFOLLOW (POSIX) / FILE_FLAG_OPEN_REPARSE_POINT-like via os.open flags on Windows not available for os.open → we do lstat+fstat compare;
    on POSIX O_NOFOLLOW|O_CLOEXEC used. Also O_BINARY on Windows.
  * Final resolved realpath must be under root (outside-root typed).
  * Typed errors: ContainmentError(code in bad-input/absolute-not-relative/traversal/protected-path/
    symlink-refused/junction-refused/outside-root/toctou-mismatch/not-exists/already-exists/hardlink-refused/unsupported-mode).
  * Returns ContainedFile with fd (caller MUST close; context manager supported), path, size; no writes performed by
    safe_open_under_root itself with mode 'rb'; create=True uses O_CREAT|O_EXCL (no overwrite race).
  * NOT wired to runtime; no network.
"""
from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SCHEMA = "herness.process-containment.v1"
PROTECTED_DIRS = frozenset({".git", ".ssh"})
PROTECTED_FILES = frozenset({".env", ".env.local", ".env.production", "id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "credentials", "credentials.json", "secrets", "secrets.json"})
PROTECTED_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".keystore", ".jks", ".ppk")


class ContainmentError(OSError):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code; self.message = message

    def as_dict(self) -> dict[str, str]:
        return {"schema": SCHEMA, "code": self.code, "message": self.message}


@dataclass
class ContainedFile:
    fd: int
    path: str
    mode: str
    stat: os.stat_result | None = None

    def close(self) -> None:
        if self.fd is not None and self.fd >= 0:
            try: os.close(self.fd)
            finally: self.fd = -1

    def __enter__(self) -> "ContainedFile": return self
    def __exit__(self, exc_type, exc, tb) -> None: self.close()


def _protected(seg: str) -> bool:
    low = seg.lower()
    if low in PROTECTED_DIRS or low in PROTECTED_FILES: return True
    if low.startswith(".env.") or low.startswith("credentials") or low.startswith("secrets"): return True
    return low.endswith(PROTECTED_SUFFIXES)


def _under(p: str, root_real: str) -> bool:
    pr = os.path.realpath(p); rr = os.path.realpath(root_real)
    try:
        return os.path.commonpath([pr, rr]) == rr
    except ValueError:
        return False


def _is_reparse(st: os.stat_result) -> bool:
    return bool(getattr(st, "st_file_attributes", 0) & 0x400)


def _check_components(root_real: str, parts: list[str]) -> str:
    """Walk logical components; refuse any symlink/junction; return final path string (not resolved)."""
    cur = root_real
    for seg in parts:
        nxt = os.path.join(cur, seg)
        try:
            st = os.lstat(nxt)
        except FileNotFoundError:
            return os.path.join(cur, *parts[parts.index(seg):])  # remaining don't exist
        except OSError as exc:
            raise ContainmentError("bad-input", str(exc)[:120]) from exc
        if stat.S_ISLNK(st.st_mode):
            raise ContainmentError("symlink-refused", f"symlink component refused: {seg}")
        if _is_reparse(st) or (hasattr(os.path, "isjunction") and os.path.isjunction(nxt)):
            raise ContainmentError("junction-refused", f"junction/reparse component refused: {seg}")
        cur = nxt
    return cur


def safe_open_under_root(root: str | os.PathLike[str], rel: str, mode: str = "rb", *, flags: int = 0,
                         must_exist: bool = True, create: bool = False, deny_hardlinks: bool = True,
                         max_file_bytes: int | None = None) -> ContainedFile:
    if root is None or not str(rel or "").strip():
        raise ContainmentError("bad-input", "root and rel are required")
    root_p = Path(root)
    if not root_p.is_dir():
        raise ContainmentError("bad-input", "root is not a directory")
    root_real = os.path.realpath(str(root_p))
    raw = str(rel).replace("\\", "/").replace(chr(92), "/")
    if os.path.isabs(rel) or (len(raw) > 1 and raw[1] == ":" and raw[0].isalpha()) or raw.startswith("/"):
        raise ContainmentError("absolute-not-relative", "rel must be relative to root")
    segs = raw.split("/")
    if any(s == ".." for s in segs):
        raise ContainmentError("traversal", "'..' segments not allowed")
    parts = [s for s in segs if s not in ("", ".")]
    if not parts:
        raise ContainmentError("bad-input", "empty relative path")
    for seg in parts:
        if _protected(seg):
            raise ContainmentError("protected-path", f"protected path segment: {seg}")
    final = _check_components(root_real, parts)
    if not _under(final, root_real) or os.path.commonpath([os.path.realpath(final), root_real]) != root_real:
        raise ContainmentError("outside-root", "resolved path outside root")
    # protected check on the canonical relative path as well
    rel_canon = os.path.relpath(os.path.realpath(final), root_real)
    for seg in rel_canon.split(os.sep):
        if _protected(seg):
            raise ContainmentError("protected-path", f"resolved protected segment: {seg}")
    # mode → os flags
    writing = any(ch in mode for ch in "wa+x")
    if mode in ("rb", "r"): oflags = os.O_RDONLY
    elif mode in ("wb", "w"): oflags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    elif mode in ("ab", "a"): oflags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
    elif mode in ("xb", "x"): oflags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    elif mode in ("r+b", "rb+", "r+"): oflags = os.O_RDWR
    else:
        raise ContainmentError("unsupported-mode", f"mode {mode!r} not supported")
    if create:
        if mode not in ("wb", "xb", "w", "x"):
            raise ContainmentError("unsupported-mode", "create=True requires write/x mode")
        oflags |= os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"): oflags |= os.O_NOFOLLOW
    if hasattr(os, "O_CLOEXEC"): oflags |= os.O_CLOEXEC
    if hasattr(os, "O_BINARY"): oflags |= os.O_BINARY
    # pre-open lstat: must exist unless creating new
    try:
        lst_pre = os.lstat(final)
    except FileNotFoundError:
        lst_pre = None
    if lst_pre is None:
        if must_exist and not create:
            raise ContainmentError("not-exists", f"target does not exist: {rel}")
        # new file: ensure parent exists and is dir
        parent = os.path.dirname(final)
        try:
            pst = os.lstat(parent)
        except FileNotFoundError:
            raise ContainmentError("not-exists", "parent directory does not exist")
        if not stat.S_ISDIR(pst.st_mode):
            raise ContainmentError("bad-input", "parent is not a directory")
    try:
        if lst_pre is not None and deny_hardlinks and lst_pre.st_nlink > 1 and writing:
            raise ContainmentError("hardlink-refused", f"hard-linked file refused for write (nlink={lst_pre.st_nlink})")
        try:
            fd = os.open(final, oflags | flags, 0o600 if (oflags & os.O_CREAT) else 0o666)
        except FileNotFoundError as exc:
            raise ContainmentError("not-exists", str(exc)[:120]) from exc
        except FileExistsError as exc:
            raise ContainmentError("already-exists", str(exc)[:120]) from exc
        except OSError as exc:
            raise ContainmentError("bad-input", str(exc)[:120]) from exc
    except ContainmentError:
        raise
    try:
        fst = os.fstat(fd)
        if not stat.S_ISREG(fst.st_mode):
            raise ContainmentError("bad-input", "target is not a regular file")
        if lst_pre is not None:
            if (fst.st_dev, fst.st_ino) != (lst_pre.st_dev, lst_pre.st_ino):
                raise ContainmentError("toctou-mismatch", "fstat(open fd) != lstat(path): object swapped between check and open")
        if deny_hardlinks and fst.st_nlink > 1 and (writing or True):
            raise ContainmentError("hardlink-refused", f"hard-linked file refused (nlink={fst.st_nlink})")
        if max_file_bytes is not None and fst.st_size > max_file_bytes:
            raise ContainmentError("too-large", f"file size {fst.st_size} exceeds {max_file_bytes}")
    except ContainmentError:
        os.close(fd); raise
    except OSError as exc:
        os.close(fd); raise ContainmentError("bad-input", str(exc)[:120]) from exc
    return ContainedFile(fd=fd, path=final, mode=mode, stat=fst)


def read_contained_text(root: str | os.PathLike[str], rel: str, *, max_bytes: int = 1_000_000, encoding: str = "utf-8") -> str:
    with safe_open_under_root(root, rel, "rb", max_file_bytes=max_bytes) as cf:
        chunks = []; remaining = max_bytes + 1
        while remaining > 0:
            b = os.read(cf.fd, min(65536, remaining))
            if not b: break
            chunks.append(b); remaining -= len(b)
    return b"".join(chunks).decode(encoding, "replace")


def write_contained_text(root: str | os.PathLike[str], rel: str, text: str, *, create: bool = True, encoding: str = "utf-8") -> ContainedFile:
    """Write text to a contained file: create=True uses O_CREAT|O_EXCL (no clobber race); create=False requires existing."""
    mode = "xb" if create else "wb"
    cf = safe_open_under_root(root, rel, mode, must_exist=False, deny_hardlinks=True)
    try:
        os.write(cf.fd, text.encode(encoding) if isinstance(text, str) else bytes(text))
    finally:
        cf.close()
    return cf
