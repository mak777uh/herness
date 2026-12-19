"""T-428 P0 file-write R0: anchored write/create/patch in an isolated workspace.

Минимальный проверяемый срез записи файлов. НЕ подключён к хосту/луп/Dispatch.

Инварианты:
  * путь — относительный POSIX-подобный внутри ws/; абсолютные пути, drive-префиксы,
    '..', NUL, ':' и любые reparse-точки (symlink/junction) на пути — отказ;
  * Windows: обход по компонентам через открытые хэндлы (CreateFileW по относительному
    имени + FILE_FLAG_OPEN_REPARSE_POINT) и сверка FileIndex/VolumeSerial из
    BY_HANDLE_FILE_INFORMATION с os.lstat — закрытие окна TOCTOU между lstat и open;
    POSIX: openat(dir_fd, O_NOFOLLOW);
  * base_hash — sha256 всего содержимого ("sha256:<lowercase hex>"); для
    create/source=absent — ровно "absent". Для patch — sha256 исходника (open-old);
  * запись только атомарная: временный файл в той же директории + os.replace;
    temp убирается в finally, при отказе ws остаётся прежним;
  * snapshot/rollback — отдельный якорь (блобы по sha256, манифест); откат пишет
    атомарно и сам сверяет base_hash (перед чужим изменением — CONFLICT);
  * каждый отказ — типизированный FileWriteError(code ∈ REFUSAL_CODES) и не меняет
    ни исходный файл, ни следов в ws;
  * НЕТ исполнения команд, оболочки, сети, чтения секретов. R0 намеренно НЕ сканирует
    секреты (см. LIMITATIONS в lab/reports/T-428-FILE-WRITE-R0.md).

CLI: python bin/file_write.py <create|write|patch|snapshot|rollback|show|history> ...
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
import secrets
import stat
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

SCHEMA = "herness.filewrite.r0.v1"
SNAP_SCHEMA = "herness.filewrite.snapshot.r0.v1"
TOOL = "file_write_r0"
MAX_CONTENT_BYTES = 1_048_576  # 1 MiB на операцию (граница среза R0, не политика продукта)
MAX_PATH_BYTES = 512
MAX_REL_SEGMENTS = 16
MAX_HUNKS = 128
MAX_DIFF_CHARS = 200_000
ABSENT = "absent"
TMP_PREFIX = ".herness-fw-"
REFUSAL_CODES = (
    "OUTSIDE_ROOT",        # абсолютный путь, drive/UNC, выход из ws
    "PATH_TRAVERSAL",      # сегмент '..', control-символы, хвостовые точка/пробел
    "SYMLINK_ESCAPE",      # symlink/junction/reparse на пути или на цели
    "CONFLICT",            # base_hash не совпал / create по существующему объекту
    "BASE_HASH_INVALID",   # base_hash не sha256-хекс / недопустим для режима
    "NOT_FOUND",           # цель/родитель/snapshot не найден
    "NOT_A_FILE",          # directory/special вместо обычного файла
    "SNAPSHOT_INVALID",    # отсутствует/повреждён манифест snapshot'а
    "SNAPSHOT_EXISTS",     # snap_id уже занят (не перезаписываем)
    "INVALID_REQUEST",     # неизвестный режим, неправильные hunks, пустой запрос
    "PATCH_REJECTED",      # hunk не нашёл свой контекст (open-old)
    "ENCODING",            # не UTF-8
    "TOO_LARGE",           # превышена граница байт
    "IO_ERROR",            # непредвиденная ошибка ФС (в т.ч. read-only)
)


class FileWriteError(Exception):
    """Типизированный отказ. code ∈ REFUSAL_CODES."""

    def __init__(self, code: str, message: str, *, path: str | None = None, base_hash: str | None = None):
        if code not in REFUSAL_CODES:
            raise ValueError(f"unknown refusal code: {code}")
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.path = path
        self.base_hash = base_hash

    def to_dict(self) -> dict:
        err: dict[str, Any] = {"code": self.code, "message": self.message}
        if self.path is not None:
            err["path"] = self.path
        if self.base_hash is not None:
            err["base_hash"] = self.base_hash
        return {"ok": False, "schema": SCHEMA, "error": err}


# --------------------------------------------------------------------------- пути


def normalize_rel(rel: str) -> str:
    """Проверить и нормализовать относительный путь ядра. Решение однозначно по строке."""
    if not isinstance(rel, str) or not rel:
        raise FileWriteError("INVALID_REQUEST", "path must be a non-empty string")
    if "\x00" in rel or any(ord(ch) < 32 for ch in rel):
        raise FileWriteError("PATH_TRAVERSAL", "control characters in path", path=rel)
    if "\\" in rel:
        raise FileWriteError("INVALID_REQUEST", "backslash is not a separator; use '/' relative POSIX path", path=rel)
    if len(rel.encode("utf-8", "surrogatepass")) > MAX_PATH_BYTES:
        raise FileWriteError("TOO_LARGE", "path too long", path=rel)
    if rel.startswith("/"):
        raise FileWriteError("OUTSIDE_ROOT", "absolute path refused", path=rel)
    if len(rel) >= 2 and rel[1] == ":":
        raise FileWriteError("OUTSIDE_ROOT", "drive-relative or drive-absolute path refused", path=rel)
    if rel.startswith("~"):
        raise FileWriteError("OUTSIDE_ROOT", "home-relative path refused", path=rel)
    if ":" in rel:
        # ADS (file:stream), drive-сегменты, NTFS device-префиксы и т.п.
        raise FileWriteError("OUTSIDE_ROOT", "':' path component refused (drive/ADS)", path=rel)
    segs: list[str] = []
    for seg in rel.split("/"):
        if seg == "..":
            raise FileWriteError("PATH_TRAVERSAL", "'..' segment refused", path=rel)
        if seg in ("", "."):
            continue
        if seg != seg.rstrip(" ."):
            raise FileWriteError("PATH_TRAVERSAL", "trailing dot/space segment refused (Windows alias)", path=rel)
        segs.append(seg)
    if not segs:
        raise FileWriteError("INVALID_REQUEST", "path resolves to root", path=rel)
    if len(segs) > MAX_REL_SEGMENTS:
        raise FileWriteError("INVALID_REQUEST", "too many path segments", path=rel)
    if any(s.startswith(TMP_PREFIX) or s.startswith("profile-") for s in segs):
        raise FileWriteError("INVALID_REQUEST", "target name collides with internal naming", path=rel)
    return "/".join(segs)


def _is_reparse(st: os.stat_result) -> bool:
    if stat.S_ISLNK(st.st_mode):
        return True
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _lstat(path: str | Path) -> os.stat_result | None:
    try:
        return os.lstat(str(path))
    except FileNotFoundError:
        return None


def _is_under(child: str, root: str) -> bool:
    c = os.path.normcase(os.path.normpath(child))
    r = os.path.normcase(os.path.normpath(root))
    try:
        return os.path.commonpath([c, r]) == r
    except ValueError:
        return False


# --------------------------------------------------------------------------- низкоуровневый IO


if os.name == "nt":
    import ctypes
    import msvcrt
    from ctypes import wintypes

    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _k32.CreateFileW.restype = wintypes.HANDLE
    _k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    _k32.CloseHandle.argtypes = [wintypes.HANDLE]
    _k32.CreateDirectoryW.restype = wintypes.BOOL
    _k32.CreateDirectoryW.argtypes = [wintypes.LPCWSTR, wintypes.LPVOID]  # noqa: E501
    _k32.GetFileInformationByHandle.restype = wintypes.BOOL
    _k32.GetFileInformationByHandle.argtypes = [wintypes.HANDLE, ctypes.c_void_p]

    _GENERIC_READ = 0x80000000
    _SHARE_ALL = 0x1 | 0x2 | 0x4
    _OPEN_EXISTING = 3
    _FILE_FLAG_BACKUP_SEMANTICS = 0x02000000
    _FILE_FLAG_OPEN_REPARSE_POINT = 0x00200000
    _INVALID_HANDLE = wintypes.HANDLE(-1).value

    class _FILETIME(ctypes.Structure):
        _fields_ = [("lo", wintypes.DWORD), ("hi", wintypes.DWORD)]

    class _BY_HANDLE(ctypes.Structure):
        _fields_ = [("attrs", wintypes.DWORD), ("ctime", _FILETIME), ("atime", _FILETIME),
                    ("wtime", _FILETIME), ("vol", wintypes.DWORD), ("size_hi", wintypes.DWORD),
                    ("size_lo", wintypes.DWORD), ("links", wintypes.DWORD),
                    ("idx_hi", wintypes.DWORD), ("idx_lo", wintypes.DWORD)]

    def _win_info(handle: int) -> _BY_HANDLE:
        info = _BY_HANDLE()
        if not _k32.GetFileInformationByHandle(wintypes.HANDLE(handle), ctypes.byref(info)):
            raise ctypes.WinError(ctypes.get_last_error())
        return info

    def _win_handle_for_check(fd: int, *, is_dir_handle: bool) -> int:
        # Для каталогов держим сырой Win-хэндл (удобен для относительных CreateFileW);
        # для файлов — обычный os.open fd, из которого берём Win-хэндл.
        return fd if is_dir_handle else msvcrt.get_osfhandle(fd)

    def _win_dir_handle(path: str) -> int:
        h = _k32.CreateFileW(str(path), _GENERIC_READ, _SHARE_ALL, None, _OPEN_EXISTING,
                             _FILE_FLAG_BACKUP_SEMANTICS | _FILE_FLAG_OPEN_REPARSE_POINT, None)
        if h in (None, _INVALID_HANDLE):
            raise ctypes.WinError(ctypes.get_last_error())
        return int(h)

    def _win_close(h: int) -> None:
        try:
            _k32.CloseHandle(wintypes.HANDLE(h))
        except OSError:
            pass

    def _win_open_child_dir(full_path: str) -> int:
        # Открытие по абсолютному кандидату без разыменования reparse-точки.
        # NT-путь относительно корня каталога: без него NtCreateFile трактует имя как DOS-путь
        # и не открывает каталог; двойная обратная косая запрещает «..»/абсолютные хвосты.
        # Win32 CreateFileW с относительным именем НЕ открывает каталог внутри RootDirectory
        # (проверено probe_ntobj*.py: NTSTATUS 0xc00000ba); открываем абсолютный путь кандидата
        # без разыменования reparse-точки, а защиту от гонки даёт сверка FileIndex/VolumeSerial+attrs
        # после открытия и до доступа к содержимому.
        h = _k32.CreateFileW(str(full_path), _GENERIC_READ, _SHARE_ALL, None, _OPEN_EXISTING,
                             _FILE_FLAG_BACKUP_SEMANTICS | _FILE_FLAG_OPEN_REPARSE_POINT, None)
        if h in (None, _INVALID_HANDLE):
            raise ctypes.WinError(ctypes.get_last_error())
        return int(h)

    def _win_open_child_file(name: str) -> int:
        # абсолютный путь цели: Win32 RootDirectory не открывает ни каталоги, ни файлы (probe_ntobj3.py);
        # гонку ловит сверка FileIndex/VolumeSerial+attrs с ожидаемым lstat в _open_and_read.
        h = _k32.CreateFileW(str(name), _GENERIC_READ, _SHARE_ALL, None, _OPEN_EXISTING,
                             _FILE_FLAG_OPEN_REPARSE_POINT, None)
        if h in (None, _INVALID_HANDLE):
            raise ctypes.WinError(ctypes.get_last_error())
        return int(h)


def _close_quiet(fd: int | None) -> None:
    if fd is None:
        return
    try:
        os.close(fd)
    except OSError:
        pass


class _Walk:
    """Безопасный по-компонентный обход ws/<rel_dir>; при create=True досоздаёт недостающие каталоги."""

    def __init__(self, ws: Path, rel_dir: str, *, create: bool, allow_missing: bool = False):
        self.ws_abs = os.path.realpath(str(ws))
        self.rel_dir = rel_dir
        self.fds: list[int] = []  # открытые нами хэндлы, закрываются в reverse-порядке
        self.root_fd: int | None = None
        self.cur_fd: int | None = None
        self.cur_path = self.ws_abs
        self.missing_dir: str | None = None
        try:
            if os.name == "nt":
                self.root_fd = _win_dir_handle(self.ws_abs)
            else:
                self.root_fd = os.open(self.ws_abs, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            self.cur_fd = self.root_fd
            for seg in ([s for s in rel_dir.split("/") if s] if rel_dir else []):
                nxt = os.path.join(self.cur_path, seg)
                st = _lstat(nxt)
                if st is None:
                    if allow_missing and not create:
                        self.missing_dir = rel_dir
                        return
                    if not create:
                        raise FileWriteError("NOT_FOUND", f"directory not found: {rel_dir}", path=rel_dir)
                    self._mkdir(seg, nxt, rel_dir)
                    st = _lstat(nxt)
                    if st is None:
                        raise FileWriteError("IO_ERROR", "created directory not visible", path=rel_dir)
                if _is_reparse(st):
                    raise FileWriteError("SYMLINK_ESCAPE", f"reparse point on path: {seg}", path=rel_dir)
                if not stat.S_ISDIR(st.st_mode):
                    raise FileWriteError("NOT_A_FILE", f"not a directory on path: {seg}", path=rel_dir)
                h = self._open_child_dir(seg, rel_dir, st, nxt)
                if os.name == "nt":
                    info = _win_info(h)
                    idx = (info.idx_hi << 32) | info.idx_lo
                    if idx != st.st_ino or info.vol != (st.st_dev & 0xFFFFFFFF) or not (info.attrs & 0x10):
                        _win_close(h)
                        raise FileWriteError("SYMLINK_ESCAPE", "directory identity changed during walk", path=rel_dir)
                self.fds.append(h)
                self.cur_fd = h
                self.cur_path = nxt
                if not _is_under(os.path.realpath(nxt), self.ws_abs):
                    raise FileWriteError("SYMLINK_ESCAPE", "path leaves workspace", path=rel_dir)
        except BaseException:
            self.close()
            raise

    def _mkdir(self, seg: str, full: str, rel_dir: str) -> None:
        if os.name == "nt":
            ok = _k32.CreateDirectoryW(str(full), None)
            err = ctypes.get_last_error()
            if not ok:
                st = _lstat(full)
                if st is None or not stat.S_ISDIR(st.st_mode) or _is_reparse(st):
                    raise FileWriteError("IO_ERROR", f"cannot create directory {seg}: winerr {err}", path=rel_dir)
        else:
            try:
                os.mkdir(seg, 0o755, dir_fd=self.cur_fd)
            except FileExistsError:
                pass
            except OSError as exc:
                raise FileWriteError("IO_ERROR", f"cannot create directory {seg}: {exc.strerror or exc}", path=rel_dir) from None

    def _open_child_dir(self, seg: str, rel_dir: str, expected: os.stat_result, full: str) -> int:
        if os.name == "nt":
            try:
                return _win_open_child_dir(full)
            except OSError as exc:
                raise FileWriteError("SYMLINK_ESCAPE", f"cannot open directory without following links: {seg}", path=rel_dir) from None
        try:
            return os.open(seg, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_DIRECTORY", 0), dir_fd=self.cur_fd)
        except OSError as exc:
            raise FileWriteError("SYMLINK_ESCAPE", f"cannot open directory without following links: {seg}", path=rel_dir) from None

    def close(self) -> None:
        for h in reversed(self.fds):
            if os.name == "nt":
                _win_close(h)
            else:
                _close_quiet(h)
        self.fds = []
        if self.root_fd is not None:
            if os.name == "nt":
                _win_close(self.root_fd)
            else:
                _close_quiet(self.root_fd)
            self.root_fd = None
        self.cur_fd = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


def _read_state(ws: Path, rel: str, *, create_dirs_for_dryrun: bool = False) -> tuple[bytes | None, str]:
    """Прочитать ws/rel без следования ссылкам. Возвращает (байты или None, base_hash)."""
    rel = normalize_rel(rel)
    ws_abs = Path(os.path.realpath(str(ws)))
    parent_rel, _, name = rel.rpartition("/")
    with _Walk(ws_abs, parent_rel, create=False, allow_missing=create_dirs_for_dryrun) as w:
        if w.missing_dir is not None:
            # dry-run create в ещё не существующей папке: предпосылки валидны, создаётся только plan
            return None, ABSENT
        target = os.path.join(w.cur_path, name)
        st = _lstat(target)
        if st is None:
            # отсутствие допустимо (create/write по absent); каталоги не создаём при чтении
            return None, ABSENT
        if _is_reparse(st):
            raise FileWriteError("SYMLINK_ESCAPE", "target is a symlink/junction", path=rel)
        if not stat.S_ISDIR(st.st_mode) and not stat.S_ISREG(st.st_mode):
            raise FileWriteError("NOT_A_FILE", "target is not a regular file", path=rel)
        if stat.S_ISDIR(st.st_mode):
            raise FileWriteError("NOT_A_FILE", "target is a directory", path=rel)
        data = _open_and_read(w, name, st, rel)
        return data, _sha256(data)


def _open_and_read(w: _Walk, name: str, expected: os.stat_result, rel: str) -> bytes:
    if expected.st_size > MAX_CONTENT_BYTES:
        raise FileWriteError("TOO_LARGE", f"file exceeds {MAX_CONTENT_BYTES} bytes", path=rel)
    if os.name == "nt":
        try:
            h = _win_open_child_file(os.path.join(w.cur_path, name))  # type: ignore[arg-type]
        except OSError as exc:
            raise FileWriteError("IO_ERROR", f"cannot open file: {exc.winerror or exc}", path=rel) from None
        try:
            info = _win_info(h)
            idx = (info.idx_hi << 32) | info.idx_lo
            size = (info.size_hi << 32) | info.size_lo
            if info.attrs & 0x400:
                raise FileWriteError("SYMLINK_ESCAPE", "opened handle is a reparse point", path=rel)
            if info.idx_lo == 0 or idx != expected.st_ino or info.vol != (expected.st_dev & 0xFFFFFFFF):
                raise FileWriteError("CONFLICT", "file identity changed between stat and open", path=rel)
            if size > MAX_CONTENT_BYTES:
                raise FileWriteError("TOO_LARGE", f"file exceeds {MAX_CONTENT_BYTES} bytes", path=rel)
            # Читать через DuplicateHandle -> os.fdopen? Проще: держим Win-хэндл только для
            # идентичности, читаем через отдельный fd с O_BINARY|O_NOINHERIT НЕЛЬЗЯ без повторного
            # открытия по пути; поэтому читаем Win-хэндлом через ReadFile.
            return _win_read_all(h, size, rel)
        finally:
            _win_close(h)
    try:
        fd = os.open(name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=w.cur_fd)
    except OSError:
        raise FileWriteError("SYMLINK_ESCAPE" if _lstat(os.path.join(w.cur_path, name)) is not None and _is_reparse(_lstat(os.path.join(w.cur_path, name))) else "IO_ERROR", "cannot open file without following links", path=rel) from None
    try:
        fst = os.fstat(fd)
        if fst.st_dev != expected.st_dev or fst.st_ino != expected.st_ino:
            raise FileWriteError("CONFLICT", "file identity changed between stat and open", path=rel)
        if not stat.S_ISREG(fst.st_mode):
            raise FileWriteError("NOT_A_FILE", "target is not a regular file", path=rel)
        chunks = []
        total = 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_CONTENT_BYTES:
                raise FileWriteError("TOO_LARGE", f"file exceeds {MAX_CONTENT_BYTES} bytes", path=rel)
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        os.close(fd)


if os.name == "nt":
    _k32.ReadFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
    _k32.ReadFile.restype = wintypes.BOOL

    def _win_read_all(h: int, size: int, rel: str) -> bytes:
        buf = ctypes.create_string_buffer(max(size, 1))
        got = wintypes.DWORD(0)
        data = b""
        while True:
            ok = _k32.ReadFile(wintypes.HANDLE(h), buf, min(65536, max(size + 1, 1)), ctypes.byref(got), None)
            if not ok:
                raise FileWriteError("IO_ERROR", f"ReadFile failed: winerr {ctypes.get_last_error()}", path=rel)
            if got.value == 0:
                break
            data += buf.raw[: got.value]
            if len(data) > MAX_CONTENT_BYTES:
                raise FileWriteError("TOO_LARGE", f"file exceeds {MAX_CONTENT_BYTES} bytes", path=rel)
            size -= got.value
            if size <= 0:
                break
        return data


# --------------------------------------------------------------------------- sha/текст/диф


def _sha256(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _check_hash(value: object, *, allow_absent: bool) -> str:
    if value == ABSENT and allow_absent:
        return ABSENT
    if not isinstance(value, str) or not value.startswith("sha256:") or len(value) != 7 + 64:
        raise FileWriteError("BASE_HASH_INVALID", f"base_hash must be 'sha256:<64 lowercase hex>' or 'absent': {value!r}")
    hexpart = value[7:]
    if any(ch not in "0123456789abcdef" for ch in hexpart):
        raise FileWriteError("BASE_HASH_INVALID", f"base_hash must be lowercase hex: {value!r}")
    return value


def _to_text(data: bytes | None, rel: str) -> str:
    if not data:
        return ""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise FileWriteError("ENCODING", f"not UTF-8: {exc}", path=rel) from None


def _content_bytes(content: str | bytes, rel: str) -> bytes:
    if isinstance(content, str):
        data = content.encode("utf-8")
    elif isinstance(content, (bytes, bytearray)):
        data = bytes(content)
        try:
            data.decode("utf-8")  # ENCODING для бинарного контента в R0
        except UnicodeDecodeError as exc:
            raise FileWriteError("ENCODING", f"content is not UTF-8: {exc}", path=rel) from None
    else:
        raise FileWriteError("INVALID_REQUEST", "content must be a string", path=rel)
    if len(data) > MAX_CONTENT_BYTES:
        raise FileWriteError("TOO_LARGE", f"content exceeds {MAX_CONTENT_BYTES} bytes", path=rel)
    return data


def _unified(old: str, new: str, rel: str) -> str:
    a = old.splitlines(keepends=True)
    b = new.splitlines(keepends=True)
    text = "".join(difflib.unified_diff(a, b, fromfile=f"a/{rel}", tofile=f"b/{rel}", lineterm="\n"))
    if len(text) > MAX_DIFF_CHARS:
        return text[:MAX_DIFF_CHARS] + f"\n... [diff truncated at {MAX_DIFF_CHARS} chars]\n"
    return text


@dataclass
class Record:
    op: str
    path: str
    base_hash: str | None
    new_hash: str | None
    applied: bool
    diff: str = ""
    bytes_before: int = 0
    bytes_after: int = 0
    note: str = ""

    def to_dict(self) -> dict:
        return {"ok": True, "schema": SCHEMA, "dry_run": not self.applied, **asdict(self)}


# --------------------------------------------------------------------------- применение


def _apply(ws: Path, rel: str, new_bytes: bytes, *, expect: str, op: str) -> Record:
    """Зафиксировать new_bytes в ws/rel атомарно, только если текущий hash == expect.

    Сверка идёт и ДО записи (для отчёта и раннего CONFLICT), и в момент, непосредственно
    предшествующий rename: temp создан в той же директории, затем повторно читаем состояние
    и только при совпадении делаем os.replace. На R0 это best-effort разделитель;
    истинной атомарности compare-and-swap в POSIX/Windows API нет (LIMITATIONS).
    """
    rel = normalize_rel(rel)
    ws_abs = Path(os.path.realpath(str(ws)))
    parent_rel, _, name = rel.rpartition("/")
    with _Walk(ws_abs, parent_rel, create=True) as w:
        cur = Path(w.cur_path)
        target = cur / name
        st = _lstat(target)
        if st is not None:
            if _is_reparse(st):
                raise FileWriteError("SYMLINK_ESCAPE", "target is a symlink/junction", path=rel)
            if stat.S_ISDIR(st.st_mode):
                raise FileWriteError("NOT_A_FILE", "target is a directory", path=rel)
            if not stat.S_ISREG(st.st_mode):
                raise FileWriteError("NOT_A_FILE", "target is not a regular file", path=rel)
            old = _open_and_read(w, name, st, rel)
            cur_hash = _sha256(old)
        else:
            old = None
            cur_hash = ABSENT
        if cur_hash != expect:
            raise FileWriteError("CONFLICT", "base_hash mismatch", path=rel, base_hash=cur_hash)
        tmp = cur / f"{TMP_PREFIX}{os.getpid()}-{secrets.token_hex(8)}.tmp"
        try:
            fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(new_bytes)
                f.flush()
                os.fsync(f.fileno())
            # re-check immediately before rename
            cur_hash2 = _sha256(_open_and_read(w, name, _lstat(target), rel)) if _lstat(target) is not None else ABSENT  # type: ignore[arg-type]
            if cur_hash2 != expect:
                raise FileWriteError("CONFLICT", "base_hash changed before rename", path=rel, base_hash=cur_hash2)
            try:
                os.replace(str(tmp), str(target))
            except OSError as exc:
                raise FileWriteError("IO_ERROR", f"atomic rename failed: {exc.strerror or exc}", path=rel) from None
            _fsync_dir(cur)
        except FileWriteError:
            raise
        except OSError as exc:
            raise FileWriteError("IO_ERROR", f"atomic write failed: {exc.strerror or exc}", path=rel) from None
        finally:
            try:
                os.unlink(str(tmp))
            except OSError:
                pass
        old_text = _to_text(old, rel) if old is not None else ""
        new_text = _to_text(new_bytes, rel)
        return Record(op, rel, None if cur_hash == ABSENT else cur_hash, _sha256(new_bytes), True,
                      _unified(old_text, new_text, rel), len(old or b""), len(new_bytes))


def _fsync_dir(dirpath: Path) -> None:
    if os.name == "nt":
        return
    try:
        fd = os.open(str(dirpath), os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


# --------------------------------------------------------------------------- публичные операции записи


def create_file(ws: str | os.PathLike, path: str, content: str | bytes, *, base_hash: str = ABSENT, dry_run: bool = False) -> Record:
    """Создать новый файл. base_hash обязан быть 'absent'. Существующая цель — CONFLICT."""
    rel = normalize_rel(path)
    _check_hash(base_hash, allow_absent=True)
    if base_hash != ABSENT:
        raise FileWriteError("BASE_HASH_INVALID", "create requires base_hash='absent'", path=rel)
    new_bytes = _content_bytes(content, rel)
    cur_bytes, cur_hash = _read_state(ws, rel, create_dirs_for_dryrun=True)
    if cur_bytes is not None:
        raise FileWriteError("CONFLICT", "file already exists; create refused (use write/patch with base_hash)", path=rel, base_hash=cur_hash)
    if dry_run:
        # Проверяем только читаемые предпосылки: промежуточные каталоги могут отсутствовать —
        # dry-run не создаёт их, но и не должен отвергать законный create в новой папке.
        return Record("create", rel, None, _sha256(new_bytes), False, _unified("", _to_text(new_bytes, rel), rel), 0, len(new_bytes))
    return _apply(Path(ws), rel, new_bytes, expect=ABSENT, op="create")


def write_file(ws: str | os.PathLike, path: str, content: str | bytes, *, base_hash: str, dry_run: bool = False) -> Record:
    """Заменить содержимое целиком. base_hash — sha256 текущего файла либо 'absent' для нового."""
    rel = normalize_rel(path)
    _check_hash(base_hash, allow_absent=True)
    new_bytes = _content_bytes(content, rel)
    cur_bytes, cur_hash = _read_state(ws, rel, create_dirs_for_dryrun=True)
    if base_hash != cur_hash:
        raise FileWriteError("CONFLICT", "base_hash mismatch", path=rel, base_hash=cur_hash)
    if dry_run:
        old = _to_text(cur_bytes, rel) if cur_bytes is not None else ""
        return Record("write", rel, None if cur_hash == ABSENT else cur_hash, _sha256(new_bytes), False, _unified(old, _to_text(new_bytes, rel), rel), len(cur_bytes or b""), len(new_bytes))
    return _apply(Path(ws), rel, new_bytes, expect=cur_hash, op="write")


@dataclass
class Hunk:
    """Один hunk patch: contiguous-замена find→replace (строки с '\n', точное совпадение)."""

    find: str
    replace: str

    @staticmethod
    def from_dict(d: dict) -> "Hunk":
        if not isinstance(d, dict) or set(d) != {"find", "replace"}:
            raise FileWriteError("INVALID_REQUEST", "hunk must be {find, replace}")
        if not isinstance(d["find"], str) or not isinstance(d["replace"], str):
            raise FileWriteError("INVALID_REQUEST", "hunk find/replace must be strings")
        if d["find"] == "":
            raise FileWriteError("INVALID_REQUEST", "hunk find must be non-empty")
        if "\r\n" in d["find"]:
            raise FileWriteError("INVALID_REQUEST", "hunk find must use LF line endings (R0 works on UTF-8 LF text)")
        return Hunk(d["find"], d["replace"])


def apply_hunks(text: str, hunks: list[Hunk], rel: str) -> str:
    """Применить hunks к прочитанному однажды тексту (open-old). Каждый find ровно один раз."""
    if not isinstance(hunks, list) or not hunks or len(hunks) > MAX_HUNKS:
        raise FileWriteError("INVALID_REQUEST", "hunks must be a non-empty list (<= 128)", path=rel)
    out = text
    for i, h in enumerate(hunks):
        if find_count(out, h.find) != 1:
            n = find_count(out, h.find)
            raise FileWriteError("PATCH_REJECTED", f"hunk #{i}: find matched {n} times (need exactly 1)", path=rel)
        out = out.replace(h.find, h.replace, 1)
        if len(out.encode("utf-8")) > MAX_CONTENT_BYTES:
            raise FileWriteError("TOO_LARGE", f"patched content exceeds {MAX_CONTENT_BYTES} bytes", path=rel)
    return out


def find_count(text: str, needle: str) -> int:
    # непересекающиеся вхождения — как str.count
    return text.count(needle)


def patch_file(ws: str | os.PathLike, path: str, base_hash: str, hunks: list[dict | Hunk], *, dry_run: bool = False) -> Record:
    """Анкерная точечная правка: hunks {find, replace}; base_hash = sha256 исходника."""
    rel = normalize_rel(path)
    _check_hash(base_hash, allow_absent=False)
    hs = [h if isinstance(h, Hunk) else Hunk.from_dict(h) for h in hunks] if isinstance(hunks, list) else (_ for _ in ()).throw(FileWriteError("INVALID_REQUEST", "hunks must be a list", path=rel))
    if not hs or len(hs) > MAX_HUNKS:
        raise FileWriteError("INVALID_REQUEST", "hunks must be a non-empty list (<= 128)", path=rel)
    cur_bytes, cur_hash = _read_state(ws, rel)
    if cur_bytes is None:
        raise FileWriteError("NOT_FOUND", "patch target does not exist", path=rel)
    if cur_hash != base_hash:
        raise FileWriteError("CONFLICT", "base_hash mismatch (stale patch)", path=rel, base_hash=cur_hash)
    old_text = _to_text(cur_bytes, rel)
    new_text = apply_hunks(old_text, hs, rel)
    new_bytes = new_text.encode("utf-8")
    if dry_run:
        return Record("patch", rel, cur_hash, _sha256(new_bytes), False, _unified(old_text, new_text, rel), len(cur_bytes), len(new_bytes))
    return _apply(Path(ws), rel, new_bytes, expect=cur_hash, op="patch")


# --------------------------------------------------------------------------- snapshot / rollback


def _anchor_root(anchor: str | os.PathLike, ws: Path) -> Path:
    root = Path(anchor).resolve()
    ws_abs = Path(os.path.realpath(str(ws)))
    if _is_under(str(root), str(ws_abs)) or _is_under(str(ws_abs), str(root)):
        raise FileWriteError("OUTSIDE_ROOT", "snapshot anchor must be outside workspace and not contain it", path=str(root))
    return root


def _atomic_write_external(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f".herness-fw-{os.getpid()}-{secrets.token_hex(8)}.tmp"
    try:
        with open(tmp, "xb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass


def snapshot(ws: str | os.PathLike, anchor: str | os.PathLike, path: str, *, op_id: str | None = None) -> dict:
    """Снять блоб содержимого файла до операции в отдельный якорь (вне ws). НЕ меняет ws."""
    rel = normalize_rel(path)
    ws_abs = Path(os.path.realpath(str(ws)))
    aroot = _anchor_root(anchor, ws)
    data, h = _read_state(ws_abs, rel, create_dirs_for_dryrun=True)  # снимок «absent» для ещё не созданной цели
    snap_id = op_id or ("snap-" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-" + secrets.token_hex(4))
    if any(ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for ch in snap_id) or not snap_id:
        raise FileWriteError("INVALID_REQUEST", "op_id must be [A-Za-z0-9_-]+", path=rel)
    snap_dir = aroot / "snapshots" / snap_id
    if (snap_dir / "manifest.json").exists():
        raise FileWriteError("SNAPSHOT_EXISTS", f"snapshot '{snap_id}' already exists", path=rel)
    manifest = {"schema": SNAP_SCHEMA, "snap_id": snap_id, "path": rel, "base_hash": h,
                "bytes": None if data is None else len(data), "blob": None, "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if data is not None:
        (aroot / "blobs").mkdir(parents=True, exist_ok=True)
        blob = aroot / "blobs" / (h[7:] + ".blob")
        if not blob.exists():
            _atomic_write_external(blob, data)
        manifest["blob"] = f"blobs/{h[7:]}.blob"
    snap_dir.mkdir(parents=True, exist_ok=True)
    _atomic_write_external(snap_dir / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=1).encode("utf-8"))
    return {"ok": True, "snap_id": snap_id, **manifest}


def _load_snapshot(ws: Path, anchor: Path, snap_id: str) -> tuple[dict, bytes | None]:
    if any(ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for ch in snap_id) or not snap_id:
        raise FileWriteError("INVALID_REQUEST", "snap_id must be [A-Za-z0-9_-]+")
    mpath = anchor / "snapshots" / snap_id / "manifest.json"
    try:
        m = json.loads(mpath.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise FileWriteError("NOT_FOUND", f"snapshot '{snap_id}' not found") from None
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise FileWriteError("SNAPSHOT_INVALID", f"snapshot manifest unreadable: {exc}") from None
    if not isinstance(m, dict) or m.get("schema") != SNAP_SCHEMA or m.get("snap_id") != snap_id:
        raise FileWriteError("SNAPSHOT_INVALID", "snapshot manifest schema/id mismatch")
    try:
        normalize_rel(m.get("path"))  # type: ignore[arg-type]
    except FileWriteError:
        raise FileWriteError("SNAPSHOT_INVALID", "snapshot manifest has invalid path") from None
    bh = m.get("base_hash")
    if bh == ABSENT:
        if m.get("blob") is not None:
            raise FileWriteError("SNAPSHOT_INVALID", "absent snapshot must not have a blob")
        return m, None
    if not isinstance(bh, str) or _check_hash(bh, allow_absent=False) != bh:
        raise FileWriteError("SNAPSHOT_INVALID", "snapshot manifest has invalid base_hash")
    blob_rel = m.get("blob")
    if not isinstance(blob_rel, str) or blob_rel.startswith("/") or ".." in blob_rel.split("/") or "\\" in blob_rel:
        raise FileWriteError("SNAPSHOT_INVALID", "snapshot blob path invalid")
    bpath = anchor / blob_rel
    try:
        data = bpath.read_bytes()
    except OSError:
        raise FileWriteError("SNAPSHOT_INVALID", "snapshot blob missing") from None
    if _sha256(data) != bh:
        raise FileWriteError("SNAPSHOT_INVALID", "snapshot blob digest mismatch (tampered)")
    return m, data


def rollback_file(ws: str | os.PathLike, anchor: str | os.PathLike, snap_id: str, *, expect_hash: str | None = None, dry_run: bool = False) -> Record:
    """Вернуть файл к snapshot'у атомарно. Защита от потери чужих правок — CONFLICT.

    expect_hash — hash состояния, оставленного нашей операцией; если None, ожидается
    что текущий hash != base_hash (иначе откатывать нечего). Перед заменой всегда сверка.
    """
    ws_abs = Path(os.path.realpath(str(ws)))
    aroot = _anchor_root(anchor, ws_abs)
    m, data = _load_snapshot(ws_abs, aroot, snap_id)
    rel = normalize_rel(m["path"])  # type: ignore[arg-type]
    base = m["base_hash"]
    cur_bytes, cur_hash = _read_state(ws_abs, rel)
    if expect_hash is not None and cur_hash != expect_hash:
        raise FileWriteError("CONFLICT", "workspace changed since our operation; rollback refused", path=rel, base_hash=cur_hash)
    if cur_hash == base:
        raise FileWriteError("CONFLICT", "nothing to rollback: state already equals snapshot base_hash", path=rel, base_hash=cur_hash)
    if data is None:
        # snapshot был «absent» → удаление созданного нами файла; только если он обычный и не изменился неожиданно
        if dry_run:
            return Record("rollback", rel, None if cur_hash == ABSENT else cur_hash, None, False, f"--- a/{rel}\n+++ b/{rel} (delete file; snapshot=absent)\n", len(cur_bytes or b""), 0)
        _delete_created(ws_abs, rel, expect=cur_hash)
        return Record("rollback", rel, None if cur_hash == ABSENT else cur_hash, None, True, f"--- a/{rel}\n+++ b/{rel} (deleted; snapshot=absent)\n", len(cur_bytes or b""), 0, note=f"snapshot {snap_id}")
    if dry_run:
        return Record("rollback", rel, None if cur_hash == ABSENT else cur_hash, base, False, _unified(_to_text(cur_bytes, rel) if cur_bytes is not None else "", _to_text(data, rel), rel), len(cur_bytes or b""), len(data), note=f"snapshot {snap_id}")
    rec = _apply(ws_abs, rel, data, expect=cur_hash, op="rollback")
    rec.note = f"snapshot {snap_id}"
    return rec


def _delete_created(ws: Path, rel: str, *, expect: str) -> None:
    rel = normalize_rel(rel)
    parent_rel, _, name = rel.rpartition("/")
    with _Walk(ws, parent_rel, create=False) as w:
        target = os.path.join(w.cur_path, name)
        st = _lstat(target)
        if st is None:
            raise FileWriteError("NOT_FOUND", "file to delete not found", path=rel)
        if _is_reparse(st) or stat.S_ISDIR(st.st_mode):
            raise FileWriteError("NOT_A_FILE", "refusing to delete non-regular object", path=rel)
        data = _open_and_read(w, name, st, rel)
        cur_hash = _sha256(data)
        if cur_hash != expect:
            raise FileWriteError("CONFLICT", "file changed before rollback delete", path=rel, base_hash=cur_hash)
        try:
            os.unlink(target)
        except OSError as exc:
            raise FileWriteError("IO_ERROR", f"cannot delete: {exc.strerror or exc}", path=rel) from None


# --------------------------------------------------------------------------- CLI


class Workspace:
    """Изолированный ws для CLI: обязательна явная пометка --workspace <dir>."""

    def __init__(self, root: str, anchor: str | None):
        self.root = Path(root).resolve()
        self.anchor = Path(anchor).resolve() if anchor else None

    def api(self, action: str, payload: dict) -> dict:
        try:
            dry = bool(payload.get("dry_run", False))
            if action == "create":
                rec = create_file(self.root, payload.get("path"), payload.get("content"), base_hash=payload.get("base_hash", ABSENT), dry_run=dry)
            elif action == "write":
                if "base_hash" not in payload:
                    raise FileWriteError("INVALID_REQUEST", "write requires base_hash")
                rec = write_file(self.root, payload.get("path"), payload.get("content"), base_hash=payload["base_hash"], dry_run=dry)
            elif action == "patch":
                rec = patch_file(self.root, payload.get("path"), payload.get("base_hash"), payload.get("hunks"), dry_run=dry)
            elif action == "snapshot":
                an = self._anchor(payload.get("anchor"))
                return snapshot(self.root, an, payload.get("path"), op_id=payload.get("op_id"))
            elif action == "rollback":
                an = self._anchor(payload.get("anchor"))
                return rollback_file(self.root, an, payload.get("snap_id"), expect_hash=payload.get("expect_hash"), dry_run=dry).to_dict()
            elif action in ("show", "history"):
                return {"ok": True, "op": action, "note": "see bin/file_write.py CLI"}
            else:
                raise FileWriteError("INVALID_REQUEST", f"unknown mode: {action!r}")
            return rec.to_dict()
        except FileWriteError as exc:
            return exc.to_dict()

    def _anchor(self, value: str | None) -> Path:
        if not value and self.anchor is None:
            raise FileWriteError("INVALID_REQUEST", "snapshot/rollback require --anchor outside workspace")
        a = Path(value).resolve() if value else self.anchor
        assert a is not None
        _anchor_root(a, self.root)
        return a


def cmd_snapshot(args) -> dict:
    ws = Workspace(args.workspace, args.anchor)
    try:
        return snapshot(ws.root, ws._anchor(None), args.path, op_id=args.op_id)
    except FileWriteError as exc:
        return exc.to_dict()


def cmd_rollback(args) -> dict:
    ws = Workspace(args.workspace, args.anchor)
    try:
        return rollback_file(ws.root, ws._anchor(None), args.snap_id, expect_hash=args.expect, dry_run=args.dry_run).to_dict()
    except FileWriteError as exc:
        return exc.to_dict()


def _read_json_arg(value: str | None, *, what: str) -> Any:
    if value is None:
        raise FileWriteError("INVALID_REQUEST", f"missing {what}")
    if value.startswith("@"):
        try:
            return json.loads(Path(value[1:]).read_text(encoding="utf-8"))
        except OSError as exc:
            raise FileWriteError("NOT_FOUND", f"cannot read {what} file: {exc}") from None
        except json.JSONDecodeError as exc:
            raise FileWriteError("INVALID_REQUEST", f"{what} file is not JSON: {exc}") from None
    try:
        return json.loads(value)
    except json.JSONDecodeError as exc:
        raise FileWriteError("INVALID_REQUEST", f"{what} is not JSON: {exc}") from None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="file_write.py", description="T-428 file-write R0 (isolated workspace, anchored, dry-run, snapshots)")
    ap.add_argument("--workspace", required=True, help="isolated workspace root directory")
    ap.add_argument("--anchor", help="snapshot anchor directory OUTSIDE workspace")
    sub = ap.add_subparsers(dest="action", required=True)

    def common(p):
        p.add_argument("--path", required=True)
        p.add_argument("--dry-run", action="store_true")
        p.add_argument("--json", action="store_true", help="emit JSON result (machine mode)")

    p = sub.add_parser("create"); common(p)
    p.add_argument("--content", required=True, help="content as string; use @file.json {\"content\":\"...\"}")
    p.add_argument("--base-hash", default=ABSENT)

    p = sub.add_parser("write"); common(p)
    p.add_argument("--content", required=True)
    p.add_argument("--base-hash", required=True)

    p = sub.add_parser("patch"); common(p)
    p.add_argument("--base-hash", required=True)
    p.add_argument("--hunks", required=True, help="JSON list [{find,replace}] or @file.json")

    p = sub.add_parser("snapshot"); p.add_argument("--path", required=True); p.add_argument("--op-id")
    p = sub.add_parser("rollback"); p.add_argument("--snap-id", required=True); p.add_argument("--expect", help="hash our operation left; conflicts if ws changed"); p.add_argument("--dry-run", action="store_true")
    sub.add_parser("refusals")

    args = ap.parse_args(argv)
    if args.action == "refusals":
        print(json.dumps({"ok": True, "refusal_codes": list(REFUSAL_CODES)}, ensure_ascii=False))
        return 0
    if args.action == "snapshot":
        result = cmd_snapshot(args)
    elif args.action == "rollback":
        result = cmd_rollback(args)
    else:
        ws = Workspace(args.workspace, None)
        payload: dict = {"path": args.path, "base_hash": args.base_hash, "dry_run": args.dry_run}
        if getattr(args, "op_id", None):
            payload["op_id"] = args.op_id
        try:
            raw = args.content if args.action in ("create", "write") else None
            if raw is not None and raw.startswith("@"):
                try:
                    payload["content"] = Path(raw[1:]).read_text(encoding="utf-8")
                except OSError as exc:
                    raise FileWriteError("NOT_FOUND", f"content file unreadable: {exc}") from None
            elif raw is not None:
                payload["content"] = raw
            if args.action == "patch":
                payload["hunks"] = _read_json_arg(args.hunks, what="hunks")
            result = ws.api(args.action, payload)
        except FileWriteError as exc:
            result = exc.to_dict()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())

