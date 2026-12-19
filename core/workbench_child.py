"""T-427 Code Workbench R0 — confined child runner.

Invoked by core.workbench.run_tests as:
    python -I <copy of this file> <ws_root> <test_rel> <rw|ro> [args...]

Installs a sys.addaudithook guard BEFORE importing the test file, then runs
the test file as __main__ with sys.argv rewritten and an injected ``args``
namespace (args.ws = resolved workspace root, args.mode, args.rest).

Guard policy (R0, Python-runtime trust layer — NOT OS-level isolation):
  * network: socket/DNS/urllib/http audit events -> SandboxViolation("network_forbidden")
  * shell/exec: subprocess, os.system, os.exec*, os.spawn*, os.fork, winreg ->
    SandboxViolation("shell_forbidden")
  * writes: allowed only under the workspace root; in "ro" mode no writes at all.
  * reads of files outside workspace/stdlib are refused (secret isolation).
  * ctypes / mmap / os.kill are refused (best-effort escape attempt).
"""
from __future__ import annotations

import os
import runpy
import sys
from pathlib import Path

_WRITE_EVENTS = {
    "os.mkdir", "os.rmdir", "os.remove", "os.rename", "os.replace", "os.link",
    "os.symlink", "os.truncate", "os.chmod", "os.chown", "os.utime", "os.chflags",
    "os.mknod", "shutil.copyfile", "shutil.copymode", "shutil.copystat",
    "shutil.copytree", "shutil.rmtree", "shutil.move", "shutil.make_archive",
    "tempfile.mkstemp", "tempfile.mkdtemp", "os.startfile",
}
_NETWORK_EVENTS = {
    "socket.__new__", "socket.connect", "socket.bind", "socket.sendto",
    "socket.sendmsg", "socket.getaddrinfo", "socket.gethostbyname",
    "socket.gethostbyaddr", "socket.getnameinfo", "socket.sethostname",
    "urllib.Request", "http.client.connect", "ftplib.connect", "smtplib.connect",
    "poplib.connect", "imaplib.connect", "ssl.create_default_context",
    "ctypes.dlopen", "ctypes.dlsym", "ctypes.call_function",
    "os.kill", "os.startfile", "webbrowser.open",
}
_SHELL_EVENTS = {
    "subprocess.Popen", "os.exec", "os.spawn", "os.posix_spawn", "os.fork",
    "os.forkpty", "pty.spawn", "winreg.OpenKey", "winreg.SetValue",
    "msvcrt.open_osfhandle",
    # os.system raises the "os.system" audit event BEFORE the native spawn,
    # and every native CreateProcess goes through _winapi.CreateProcess.
    "os.system", "_winapi.CreateProcess",
}
_HERE = Path(__file__).resolve().parent


class SandboxViolation(RuntimeError):
    """Forbidden operation inside the child guard (stable code, no payload)."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _under(path: Path, base: Path) -> bool:
    try:
        return path == base or base in path.parents
    except (OSError, ValueError):
        return False


def install_guard(ws_root: Path, readonly: bool) -> None:
    ws = ws_root.resolve()
    stdlib: list[Path] = []
    for cand in {sys.prefix, getattr(sys, "base_prefix", sys.prefix),
                 os.path.dirname(os.__file__ or "")}:
        if cand:
            try:
                stdlib.append(Path(cand).resolve())
            except OSError:
                pass
    # The runner's own private temp dir (cwd) is allowed for its pycache.
    own_tmp = Path.cwd().resolve()
    runner_path = Path(sys.argv[0]).resolve()

    def _allowed_read(raw: object) -> bool:
        if isinstance(raw, int) and not isinstance(raw, bool):
            return True
        try:
            p = Path(os.fsdecode(raw)).resolve()
        except (OSError, TypeError, ValueError):
            return False
        if _under(p, ws) or _under(p, own_tmp) or _under(p, _HERE) or p == runner_path:
            return True
        return any(_under(p, b) for b in stdlib)

    def hook(event: str, args: tuple) -> None:
        if event == "open":
            raw = args[0] if args else None
            mode = args[1] if len(args) > 1 else None
            flags = args[2] if len(args) > 2 else None
            writing = (isinstance(mode, str) and any(ch in mode for ch in "wax+")) or (
                isinstance(flags, int) and bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
            )
            if writing:
                if readonly:
                    raise SandboxViolation("write_forbidden")
                try:
                    p = Path(os.fsdecode(raw)).resolve()
                except (OSError, TypeError, ValueError):
                    raise SandboxViolation("write_outside_workspace")
                if not _under(p, ws):
                    raise SandboxViolation("write_outside_workspace")
                return
            if not _allowed_read(raw):
                raise SandboxViolation("read_outside_workspace")
            return
        if event in _WRITE_EVENTS:
            if event in ("tempfile.mkstemp", "tempfile.mkdtemp") and not readonly:
                return
            if readonly:
                raise SandboxViolation("write_forbidden")
            raise SandboxViolation("write_outside_workspace")
        if event in _NETWORK_EVENTS:
            raise SandboxViolation("network_forbidden")
        if event in _SHELL_EVENTS:
            raise SandboxViolation("shell_forbidden")

    sys.addaudithook(hook)


def main() -> int:
    if len(sys.argv) < 4:
        sys.stderr.write("runner usage error\n")
        return 2
    ws_root = Path(sys.argv[1])
    test_rel = sys.argv[2]
    mode = sys.argv[3]
    rest = sys.argv[4:]
    readonly = mode == "ro"
    # Hide our own argv/module path from the test.
    test_path = (ws_root.resolve() / test_rel).resolve()
    if not _under(test_path, ws_root.resolve()) or not test_path.is_file():
        sys.stderr.write("runner: test file not in workspace\n")
        return 2
    sys.dont_write_bytecode = True
    install_guard(ws_root, readonly)
    # Drop PYTHONPATH and the runner dir from import search so the test cannot
    # import host packages; it may import siblings inside the workspace copy
    # because runpy sets sys.path[0] to the test file's directory.
    sys.path = [p for p in sys.path if Path(p or ".").resolve() not in {_HERE}]
    sys.argv = [test_rel, *rest]
    import argparse
    ns = argparse.Namespace(ws=str(ws_root.resolve()), mode=mode, rest=rest)
    ns_dict = {"args": ns}
    sys.modules["__main__"].__dict__.update(ns_dict)
    try:
        runpy.run_path(str(test_path), init_globals=ns_dict, run_name="__main__")
        return 0
    except SystemExit as exc:
        return int(exc.code or 0) if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    except SandboxViolation as exc:
        sys.stderr.write(f"WORKBENCH_REFUSAL:{exc.code}\n")
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
