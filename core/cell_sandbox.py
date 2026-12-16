"""D-92/task-43 slice 2: Python-level sandbox guard для read-only исполнения ячейки.

Это НЕ ядро изоляции и НЕ замена seccomp/namespaces/контейнеру: guard стоит на
Python audit hooks и защищает только Python-код воркера от записи/сети/shell,
а также от чтения вне песочницы. Он нужен для среза 2 (read-only операции над
копией входа в temp-каталоге), пока мы не заявляем произвольный/нативный код,
LLM-цикл, UI-интеграцию или полный task-43.

Слой доверия: Python runtime + наш воркер `bin/cell_worker.py`; вредоносный
нативный код/ctypes-обход в срез не входит. Ключи/секреты воркеру не передаются.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ALLOWED_TOOLS = ("read", "list", "search")
FORBIDDEN_TOOLS = ("write", "shell", "network")


class SandboxViolation(RuntimeError):
    """Запрещённая операция внутри песочницы (код — стабильный, без содержимого)."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


_WRITE_EVENTS = {
    "os.mkdir", "os.rmdir", "os.remove", "os.rename", "os.replace", "os.link",
    "os.symlink", "os.truncate", "os.chmod", "os.chown", "os.utime", "os.chflags",
    "os.lchmod", "os.lchown", "os.mknod", "os.startfile", "shutil.copyfile",
    "shutil.copymode", "shutil.copystat", "shutil.copytree", "shutil.rmtree",
    "shutil.move", "shutil.make_archive", "tempfile.mkstemp", "tempfile.mkdtemp",
}
_NETWORK_EVENTS = {
    "socket.__new__", "socket.connect", "socket.bind", "socket.sendto", "socket.sendmsg",
    "socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr",
    "socket.getnameinfo", "socket.sethostname", "urllib.Request", "http.client.connect",
    "ftplib.connect", "smtplib.connect", "telnetlib.connect", "poplib.connect",
    "imaplib.connect", "nntplib.connect", "ssl.create_default_context",
}
_SHELL_EVENTS = {
    "subprocess.Popen", "os.system", "os.exec", "os.spawn", "os.posix_spawn",
    "os.fork", "os.forkpty", "pty.spawn", "webbrowser.open", "os.kill",
}
_ESCAPE_EVENTS = {"ctypes.dlopen", "ctypes.dlsym", "ctypes.call_function"}


def _under(path: Path, base: Path) -> bool:
    try:
        return path == base or base in path.parents
    except (OSError, ValueError):
        return False


def install_guard(sandbox_dir: str | Path, allowed_tools: tuple[str, ...] | list[str]) -> None:
    """Установить audit hook: запись/сеть/shell/ctypes-обход запрещены; чтение —
    только внутри sandbox или Python stdlib (нужно импортам воркера)."""
    sandbox = Path(sandbox_dir).resolve()
    allowed = set(allowed_tools)
    can_read = bool(allowed & set(ALLOWED_TOOLS))
    stdlib_roots: list[Path] = []
    for candidate in {sys.prefix, getattr(sys, "base_prefix", sys.prefix),
                      os.path.dirname(getattr(os, "__file__", "") or "")}:
        if candidate:
            try:
                stdlib_roots.append(Path(candidate).resolve())
            except OSError:
                pass

    def _read_allowed(raw: object) -> bool:
        if isinstance(raw, int) and not isinstance(raw, bool):
            return True
        try:
            path = Path(os.fsdecode(raw)).resolve()
        except (OSError, TypeError, ValueError):
            return False
        if _under(path, sandbox):
            return True
        return any(_under(path, base) for base in stdlib_roots)

    def hook(event: str, args: tuple) -> None:  # noqa: ARG001 (args used by event)
        if event == "open":
            raw = args[0] if args else None
            mode = args[1] if len(args) > 1 else None
            flags = args[2] if len(args) > 2 else None
            if isinstance(mode, str) and any(ch in mode for ch in "wax+"):
                raise SandboxViolation("write_forbidden")
            if isinstance(flags, int) and (
                flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)
            ):
                raise SandboxViolation("write_forbidden")
            if not can_read:
                raise SandboxViolation("read_forbidden")
            if not _read_allowed(raw):
                raise SandboxViolation("read_outside_sandbox")
            return
        if event in _WRITE_EVENTS:
            raise SandboxViolation("write_forbidden")
        if event in _NETWORK_EVENTS:
            raise SandboxViolation("network_forbidden")
        if event in _SHELL_EVENTS:
            raise SandboxViolation("shell_forbidden")
        if event in _ESCAPE_EVENTS:
            raise SandboxViolation("escape_forbidden")

    sys.addaudithook(hook)
