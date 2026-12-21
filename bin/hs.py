#!/usr/bin/env python3
"""hs — прибор харнесса: факты среды, прогоны, гейты.

Правило: любое число, которое печатает этот инструмент, воспроизводимо командой,
показанной рядом с ним. Если команды нет — это не результат.
"""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import errno
import hashlib
import importlib.util
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / "home"
RUNS = ROOT / "runs"
IS_WIN = sys.platform == "win32"


class MissingData(Exception):
    """Гейт не может быть оценён в этом окружении: данных нет — это не дефект репозитория.

    Отсутствие `runs/` или `core-rs/target/` — это `unknown`, а не «ноль проблем»
    (этап 1.5: отсутствие данных не читается как ноль) и не «дефект репозитория»
    (382 из 383 прогонов CI были красными именно из-за этой подмены класса).

    Чем считать unknown, решает профиль, а не гейт:
      auto — N/A: печатается причиной и считается отдельно, вердикт по остальным;
      full — провал: выпускать, не прогнав тесты, нельзя.

    Молчаливый пропуск запрещён: причина всегда печатается, число N/A всегда считается.
    """

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


# ---------------------------------------------------------------- helpers

def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def run_capture(cmd: list[str], timeout: int = 20, env: dict | None = None) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, env=env, text=True, errors="replace")
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except FileNotFoundError:
        return 127, "not found"
    except subprocess.TimeoutExpired:
        return 124, "timeout"
    except OSError as exc:
        return 126, str(exc)


def first_line(text: str) -> str:
    for line in text.splitlines():
        line = line.strip()
        if line:
            return line
    return ""


# ---------------------------------------------------------------- read-only helpers

COPY_IGNORED_DIRS = {
    ".git", "__pycache__", ".venv", "venv", "node_modules", "target",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".secrets", ".ssh",
    "home", "runs", "refs-cache",
}
DISPOSABLE_DENY_SUFFIXES = {".pem", ".key", ".pfx", ".p12", ".kdbx", ".pyc", ".pyo"}
DISPOSABLE_DENY_NAMES = {
    ".env", ".gh-token", ".npmrc", ".pypirc", ".netrc", "credentials.yaml",
    ".credentials.yaml", "credentials.json", "id_rsa", "id_ed25519",
}


def gate_env() -> dict[str, str]:
    """Окружение subprocess: UTF-8 и никаких bytecode-артефактов в проверяемом root.

    Каталог sys.executable ставится первым в PATH: на Windows `python`/`python3`
    могут разрешаться в заглушки WindowsApps (rc=49 без интерпретатора), и
    командные проверки утверждений падали не по существу, а по среде.
    """
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    exe_dir = str(Path(sys.executable).resolve().parent)
    env["PATH"] = exe_dir + os.pathsep + env.get("PATH", "")
    return env


@contextlib.contextmanager
def no_bytecode():
    previous_flag = sys.dont_write_bytecode
    previous_env = os.environ.get("PYTHONDONTWRITEBYTECODE")
    sys.dont_write_bytecode = True
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        yield
    finally:
        sys.dont_write_bytecode = previous_flag
        if previous_env is None:
            os.environ.pop("PYTHONDONTWRITEBYTECODE", None)
        else:
            os.environ["PYTHONDONTWRITEBYTECODE"] = previous_env


def load_gate_module(root: Path, relative: str):
    """Загрузить validator именно из root, не из sys.modules другого checkout.

    Имя модуля включает digest байтов: повторный вызов после правки не получает
    cached старый код. Регистрация в sys.modules нужна dataclasses и импортам.
    Исполняются только прочитанные source bytes: timestamp-valid `.pyc` не имеет
    права подменить их и дать ложный зелёный (E-0087 review F3).
    """
    root = Path(root).resolve()
    path = (root / relative).resolve()
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"gate module вне root: {relative}") from exc
    data = path.read_bytes()
    token = hashlib.sha256(str(path).encode("utf-8") + b"\0" + data).hexdigest()[:20]
    name = "_herness_gate_" + token
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"не удалось загрузить {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    previous = sys.dont_write_bytecode
    previous_path = sys.path[:]
    sys.dont_write_bytecode = True
    try:
        code = compile(data, str(path), "exec", dont_inherit=True)
        exec(code, module.__dict__)
    finally:
        sys.dont_write_bytecode = previous
        sys.path[:] = previous_path
    return module


def remove_disposable(path: Path) -> None:
    """Удалить только нашу temp-копию, включая read-only файлы Windows checkout.

    Краткие Windows locks (WinError 5/32/33/145: AV/индексатор держит свежий
    каталог после git/python subprocess) отрабатываются ограниченным по времени
    retry; устойчивый lock остаётся ошибкой, а не маскируется успехом.
    """
    def make_writable(function, filename, _exc_info):
        os.chmod(filename, stat.S_IWRITE | stat.S_IREAD)
        function(filename)

    deadline = time.monotonic() + 10.0
    delay = 0.02
    while True:
        try:
            shutil.rmtree(path, onerror=make_writable)
            return
        except FileNotFoundError:
            return
        except OSError as exc:
            winerror = getattr(exc, "winerror", None)
            transient = winerror in {5, 32, 33, 145} or exc.errno in {
                errno.EACCES, errno.EPERM, errno.EBUSY,
            }
            if not transient or time.monotonic() >= deadline:
                raise
            time.sleep(delay)
            delay = min(delay * 2, 0.2)


def cleanup_disposable(path: Path, primary: BaseException, remover=None) -> None:
    """Cleanup после ошибки не подменяет её ошибкой удаления.

    При успешном cleanup исходное исключение продолжает unwind. При неуспешном
    оно повторно выбрасывается с cleanup-заметкой и явным cause; ни первичная
    причина, ни факт неудачного cleanup не теряются.
    """
    try:
        (remove_disposable if remover is None else remover)(path)
    except BaseException as cleanup:
        detail = f"disposable cleanup failed: {type(cleanup).__name__}: {cleanup}"
        add_note = getattr(primary, "add_note", None)
        if add_note is not None:
            add_note(detail)
        raise primary from cleanup


def _path_is_link(path: Path) -> bool:
    """Symlink или Windows junction/reparse point: оба не копируются."""
    if path.is_symlink():
        return True
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction and is_junction())


def _disposable_denied(relative: Path) -> bool:
    parts = {part.lower() for part in relative.parts}
    return bool(parts & COPY_IGNORED_DIRS) or relative.name.lower() in DISPOSABLE_DENY_NAMES \
        or relative.suffix.lower() in DISPOSABLE_DENY_SUFFIXES


def _disposable_source(root: Path, relative: Path) -> Path | None:
    """Вернуть только существующий обычный файл внутри root без symlink-компонентов."""
    relative = Path(relative)
    if relative.is_absolute() or ".." in relative.parts or _disposable_denied(relative):
        return None
    current = root
    for part in relative.parts:
        current = current / part
        if _path_is_link(current):
            return None
    source = root / relative
    try:
        source.resolve(strict=True).relative_to(root)
    except (OSError, RuntimeError, ValueError):
        return None
    return source if source.is_file() else None


def disposable_files(root: Path) -> list[tuple[Path, Path]]:
    """Tracked + nonignored untracked файлы root; fail-closed вне git worktree.

    Игнорируемые и секретные зоны не попадают в disposable copy даже если они
    случайно force-added. Symlink-файлы и symlink-компоненты пути не копируются.
    """
    root = Path(root).resolve()

    def git_names(arguments: list[str], label: str) -> set[str]:
        try:
            listed = subprocess.run(
                ["git", "ls-files", *arguments, "-z"],
                cwd=str(root), capture_output=True, timeout=60, env=gate_env(),
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise MissingData(f"disposable copy: git ls-files {label} недоступен: {type(exc).__name__}") from exc
        if listed.returncode != 0:
            detail = listed.stderr.decode("utf-8", "replace").strip().splitlines()
            raise MissingData(
                f"disposable copy: git ls-files {label} отказал ({detail[0] if detail else 'git error'})")
        return {name for name in listed.stdout.decode("utf-8", "surrogateescape").split("\0") if name}

    # --exclude-standard не убирает cached-файл, который ранее был force-added
    # в ignored-зону. Поэтому ignored-tracked вычитается отдельным fail-closed
    # запросом, а не только фиксированным denylist имён/каталогов.
    names = git_names(["-c", "-o", "--exclude-standard"], "allowed")
    ignored = git_names(["-c", "-i", "--exclude-standard"], "ignored")
    files: list[tuple[Path, Path]] = []
    for name in sorted(names - ignored):
        relative = Path(name)
        source = _disposable_source(root, relative)
        if source is not None:
            files.append((relative, source))
    return sorted(files, key=lambda item: item[0].as_posix())


def disposable_copy(root: Path) -> Path:
    """Exact-byte/mtime копия safe worktree вне root для mutating claim commands.

    Берутся только tracked и nonignored untracked файлы. Ignored/cache/build,
    home/runs, секретные имена и любые symlink исключаются. Source root только
    читается; ошибка подготовки удаляет частичный temp-каталог.
    """
    root = Path(root).resolve()
    files = disposable_files(root)
    target = Path(tempfile.mkdtemp(prefix="hs-gates-copy-"))
    try:
        target.resolve().relative_to(root)
    except ValueError:
        pass
    else:
        primary = RuntimeError("disposable copy оказался внутри source root")
        cleanup_disposable(target, primary)
        raise primary
    try:
        for relative, source in files:
            if _path_is_link(source):
                raise RuntimeError(f"disposable copy: источник стал symlink: {relative.as_posix()}")
            destination = target / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination, follow_symlinks=False)
        return target
    except BaseException as exc:
        cleanup_disposable(target, exc)
        raise


def cli_path() -> Path | None:
    env = os.environ.get("DSH_CLI")
    if env:
        p = Path(env)
        return p if p.exists() else None
    local = os.environ.get("LOCALAPPDATA")
    if local:
        p = Path(local) / "Programs/DeepSeek Harness/resources/runtime/cli/bin/dsh.cmd"
        if p.exists():
            return p
    found = shutil.which("dsh")
    return Path(found) if found else None


def cli_command(cli: Path, args: list[str]) -> list[str]:
    """Prefer invoking the Electron binary directly: one process, no cmd wrapper,
    so a timeout can kill the whole tree instead of orphaning grandchildren.

    Путь к cli.js лежит внутри app.asar и виртуален: файловая система его не видит,
    читает его Electron. Поэтому существование не проверяем.
    """
    if cli.suffix.lower() in {".cmd", ".bat"} and len(cli.parents) >= 5:
        exe = cli.parents[4] / "DeepSeek Harness.exe"
        js = cli.parents[3] / "app.asar/dsh/node_modules/@deepseek-ai/dsh-desktop-host/lib/cli.js"
        if exe.exists():
            return [str(exe), "--expose-internals", str(js), *args]
        return ["cmd", "/c", str(cli), *args]
    return [str(cli), *args]

def mem_gb() -> tuple[float, float]:
    if IS_WIN:
        class MSX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        st = MSX()
        st.dwLength = ctypes.sizeof(MSX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
        return st.ullTotalPhys / 2**30, st.ullAvailPhys / 2**30
    info = {}
    with open("/proc/meminfo") as fh:
        for line in fh:
            key, _, rest = line.partition(":")
            info[key] = int(rest.split()[0]) * 1024
    return info["MemTotal"] / 2**30, info["MemAvailable"] / 2**30


def disk_gb(path: Path) -> tuple[float, float]:
    usage = shutil.disk_usage(str(path))
    return usage.free / 2**30, usage.total / 2**30


def collect_tools() -> dict[str, str]:
    out: dict[str, str] = {}
    for name, cmd in {
        "node": ["node", "--version"],
        "python": ["python", "--version"],
        "git": ["git", "--version"],
        "pwsh": ["pwsh", "-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"],
        "cargo": ["cargo", "--version"],
        "go": ["go", "version"],
        "forge": ["forge", "--version"],
        "lake": ["lake", "--version"],
    }.items():
        rc, text = run_capture(cmd, timeout=25)
        out[name] = first_line(text) if rc == 0 else f"(нет: rc={rc})"
    return out


# ---------------------------------------------------------------- facts

def cmd_facts(args) -> int:
    total_mem, free_mem = mem_gb()
    free_disk, total_disk = disk_gb(ROOT)
    cli = cli_path()
    dsh_version = "(нет CLI)"
    if cli:
        rc, text = run_capture(cli_command(cli, ["--version"]), timeout=60)
        dsh_version = first_line(text) if rc == 0 else f"(ошибка rc={rc})"

    facts = {
        "at": now_iso(),
        "os": {
            "platform": platform.platform(),
            "release": platform.release(),
            "machine": platform.machine(),
        },
        "cpu_logical": os.cpu_count(),
        "mem_gb": {"total": round(total_mem, 1), "free": round(free_mem, 1)},
        "disk_gb": {"free": round(free_disk, 1), "total": round(total_disk, 1)},
        "dsh": {"cli": str(cli) if cli else None, "version": dsh_version},
        "tools": collect_tools(),
        "repo": str(ROOT),
    }

    if args.md:
        rows = [
            ("поле", "значение"),
            ("---", "---"),
            ("ОС", facts["os"]["platform"]),
            ("CPU (логических)", facts["cpu_logical"]),
            ("RAM, ГБ (всего/свободно)", f'{facts["mem_gb"]["total"]} / {facts["mem_gb"]["free"]}'),
            ("Диск, ГБ (свободно/всего)", f'{facts["disk_gb"]["free"]} / {facts["disk_gb"]["total"]}'),
            ("DSH CLI", facts["dsh"]["cli"] or "(нет)"),
            ("DSH версия", facts["dsh"]["version"]),
        ]
        rows.extend((f"`{k}`", f"`{v}`") for k, v in facts["tools"].items())
        for a, b in rows:
            print(f"| {a} | {b} |")
    else:
        print(json.dumps(facts, ensure_ascii=False, indent=2))
    return 0


# ---------------------------------------------------------------- doctor

def cmd_doctor(args) -> int:
    checks: list[tuple[bool, str]] = []

    cli = cli_path()
    checks.append((cli is not None, f"CLI найден: {cli}" if cli else "CLI не найден (DSH_CLI / LOCALAPPDATA)"))

    if cli:
        rc, text = run_capture(cli_command(cli, ["--version"]), timeout=60)
        looks_like_error = any(marker in text for marker in
                              ("ERROR:", "Error:", "Отказано в доступе", "Unable to", "panic"))
        checks.append((rc == 0 and not looks_like_error,
                       f"dsh --version -> {first_line(text) or rc}"))

    home = Path(args.home).resolve() if args.home else HOME
    home.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["DSH_HOME"] = str(home)
    env["ELECTRON_RUN_AS_NODE"] = "1"
    env.pop("DSH_PROFILE", None)
    if cli:
        rc, text = run_capture(cli_command(cli, ["--profile", "headless", "--dump-config"]), timeout=120, env=env)
        ok = rc == 0 and "dsh-base" in text
        checks.append((ok, f"профиль headless собирается в {home.name} (rc={rc})"))

    free_disk, _ = disk_gb(ROOT)
    checks.append((free_disk >= 5, f"диск свободно {free_disk:.1f} ГБ (порог 5)"))

    total_mem, free_mem = mem_gb()
    checks.append((free_mem >= 2.5, f"RAM свободно {free_mem:.1f} ГБ (порог 2.5)"))

    for ok, msg in checks:
        print(f"[{'ok' if ok else 'FAIL'}] {msg}")
    failed = [m for ok, m in checks if not ok]
    print(f"\nитог: {len(checks) - len(failed)}/{len(checks)} ok")
    return 0 if not failed else 1


# ---------------------------------------------------------------- run

def _kill_tree(proc: subprocess.Popen) -> None:
    if IS_WIN:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        try:
            os.killpg(os.getpgid(proc.pid), 9)
        except OSError:
            proc.kill()


def cmd_run(args) -> int:
    cli = cli_path()
    if not cli:
        print("CLI не найден: задайте DSH_CLI", file=sys.stderr)
        return 2

    home = Path(args.home).resolve() if args.home else HOME
    home.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["DSH_HOME"] = str(home)
    env["ELECTRON_RUN_AS_NODE"] = "1"
    env.pop("DSH_PROFILE", None)

    cmd = cli_command(cli, ["--profile", args.profile, args.task])
    kwargs = {}
    if IS_WIN:
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True

    started = now_iso()
    t0 = time.perf_counter()
    timed_out = False
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, **kwargs) as proc:
        try:
            out, err = proc.communicate(timeout=args.timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            _kill_tree(proc)
            out, err = proc.communicate()
    duration = time.perf_counter() - t0

    run_id = datetime.now().strftime("%Y%m%dT%H%M%S") + "-" + digest(args.task.encode())[:6]
    run_dir = RUNS / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "stdout.txt").write_bytes(out)
    (run_dir / "stderr.log").write_bytes(err)

    meta = {
        "run_id": run_id,
        "started": started,
        "duration_s": round(duration, 2),
        "exit_code": None if timed_out else proc.returncode,
        "timed_out": timed_out,
        "profile": args.profile,
        "task": args.task,
        "home": str(home),
        "cmd": cmd[:2] + ["…"] if len(cmd) > 2 else cmd,
        "stdout_sha256": digest(out),
        "stderr_sha256": digest(err),
        "stdout_bytes": len(out),
        "stderr_bytes": len(err),
        "facts": {"os": platform.platform(), "cpu": os.cpu_count()},
    }
    (run_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    RUNS.mkdir(parents=True, exist_ok=True)
    with (RUNS / "index.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"run_id": run_id, "exit": meta["exit_code"], "s": meta["duration_s"],
                             "stdout": meta["stdout_sha256"]}, ensure_ascii=False) + "\n")

    print(json.dumps(meta, ensure_ascii=False, indent=2))
    print("\nчто это не доказывает: успешный код возврата не подтверждает, что модель не выдумала")
    print("факт; истинность содержимого проверяет слой истины, а не код выхода.")
    return 0 if meta["exit_code"] == 0 else 1


# ---------------------------------------------------------------- bench

def cmd_bench(args) -> int:
    """Cold start with --dump-config: no model call, no cost, measurable."""
    cli = cli_path()
    if not cli:
        print("CLI не найден", file=sys.stderr)
        return 2
    home = Path(args.home).resolve() if args.home else HOME
    home.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["DSH_HOME"] = str(home)
    env["ELECTRON_RUN_AS_NODE"] = "1"
    env.pop("DSH_PROFILE", None)

    samples = []
    for _ in range(args.n):
        t0 = time.perf_counter()
        rc, _text = run_capture(cli_command(cli, ["--profile", "headless", "--dump-config"]), timeout=180, env=env)
        samples.append(time.perf_counter() - t0)
        if rc != 0:
            print(f"прогон упал rc={rc}", file=sys.stderr)
            return 1
    samples.sort()
    p50 = samples[len(samples) // 2]
    print(json.dumps({"n": len(samples), "seconds": [round(s, 2) for s in samples],
                      "p50": round(p50, 2), "min": round(samples[0], 2),
                      "max": round(samples[-1], 2), "mode": "dump-config (без модели)"},
                     ensure_ascii=False, indent=2))
    return 0


# ---------------------------------------------------------------- gates

SECRET_PATTERNS = {
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    # Ключи провайдеров часто имеют дефис после префикса: sk-proj-…, sk-ant-…, sk-or-v1-…
    # Старый шаблон требовал буквенно-цифрового хвоста и такие ключи пропускал (F-0048).
    "provider_key": re.compile(r"\b(?:sk|pk|rk)-(?:[A-Za-z0-9]+-)*[A-Za-z0-9]{20,}"),
    "github_pat_legacy": re.compile(r"\bghp_[A-Za-z0-9]{20,}"),
    "slack_token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"),
    "aws_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "generic_secret": re.compile(r"(?i)\b(?:api[_-]?key|secret|passwd|password|token)\b\s*[:=]\s*['\"][^'\"]{12,}['\"]"),
    "evm_key": re.compile(r"\b0x[0-9a-fA-F]{64}\b"),
    # J-05b: паттерны высокой точности (T-016/T-021). JWT и ssh_pub сознательно
    # не включены: JWT — не секрет, публичные ssh-ключи — отдельный класс аномалий.
    "github_pat_fine": re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}"),
    "gh_token": re.compile(r"\bgh[ousr]_[A-Za-z0-9]{20,}"),
    "gitlab_pat": re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}"),
    "google_api": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    "slack_app": re.compile(r"\bxapp-[A-Za-z0-9-]{10,}"),
    "shopify_token": re.compile(r"\bshp(?:at|ca|pa)_[A-Za-z0-9]{20,}"),
    "do_token": re.compile(r"\bdop_v1_[a-f0-9]{64}\b"),
    "sendgrid": re.compile(r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}"),
    "npm_token": re.compile(r"\bnpm_[A-Za-z0-9]{30,}"),
    "pypi_token": re.compile(r"\bpypi-[A-Za-z0-9_-]{20,}"),
    "age_key": re.compile(r"\bage1[02-9ac-hj-np-z]{50,}"),
}

# J-05b allowlist: (path_prefix, pattern_id | "*") — pattern_id = ключ SECRET_PATTERNS.
# "*" — все паттерны. Применяется в gate_secrets и tracked_scan до problems.append.
SECRET_ALLOWLIST = {
    # Внешний корпус: slug'и вида sk-intelligence-… — данные, не ключи (T-016).
    ("research/hn-reports/", "provider_key"),
    ("research/hn-reports-index.json", "provider_key"),
    ("research/hackernoon-reports.json", "provider_key"),
    # Фикстуры/векторы: синтетические ключи легальны (нужен allowlist до расширения).
    ("tests/", "*"),
    ("lab/fixtures/", "*"),
    # T-567: excerpts внешних README как evidence — placeholder-значения API_KEY
    # в чужом документе, не наши секреты; легализация в lab/secrets-allowlist.jsonl.
    ("lab/tasks/T-567-evidence/excerpts/", "generic_secret"),
}


def _allowlisted(rel: str, pattern_id: str) -> bool:
    return any(rel.startswith(prefix) and (pid == "*" or pid == pattern_id)
               for prefix, pid in SECRET_ALLOWLIST)


SKIP_DIRS = {".git", "node_modules", "home", "runs", "refs-cache", "__pycache__", ".venv", "dist", "build", "sessions", "out", ".secrets", "parts"}
TEXT_EXT = {".md", ".py", ".ts", ".js", ".json", ".yml", ".yaml", ".toml", ".txt", ".ps1", ".sh", ".cfg", ".ini",
            # J-05b: закрытие дыры — jsonl/log/out/csv/tsv тоже текстовая published-поверхность
            ".jsonl", ".log", ".out", ".csv", ".tsv"}


def iter_files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            p = Path(dirpath) / name
            if p.suffix.lower() in TEXT_EXT and p.stat().st_size < 1_000_000:
                yield p


def gate_secrets(root: Path) -> list[str]:
    """Секреты: запрещённые паттерны в файлах дерева; второй проход (J-05
    PUBLISHED-SCAN-R1) — ровно tracked-файлы (git ls-files -c), включая runs/ и прочие
    каталоги из SKIP_DIRS, добавленные в git принудительно (git add -f, практика
    runs/exp-ci-residuals): F9 — первый проход их не видит, а published-поверхность
    обязана сканироваться. parts/ исключён с причиной (субпроекты, чужая поверхность,
    счётчик); нет .git (снапшот git archive, мини-дерево selftest) — второй проход
    не состоится (первый продолжает работать); git сломан на дереве с .git — проблема
    (fail-closed, не вакуумный PASS).
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: FAIL.
    """
    problems = []
    seen = set()
    for path in iter_files(root):
        rel = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for pattern_id, pat in SECRET_PATTERNS.items():
                if pat.search(line) and not _allowlisted(rel, pattern_id):
                    problems.append(f"{rel}:{lineno}: подозрение на секрет ({pattern_id})")
                    seen.add((rel, lineno))
                    break
    tracked_problems, _report = tracked_scan(root, seen)
    problems.extend(tracked_problems)
    return problems


def tracked_scan(root: Path, seen: set[tuple[str, int]] | None = None) -> tuple[list[str], dict]:
    """J-05: скан published-поверхности (git ls-files -c -z) теми же SECRET_PATTERNS.

    Дедупликация против первого прохода по (путь, строка). Возвращает (проблемы, отчёт
    со счётчиками: tracked/scanned/skipped_parts/skipped_filtered; при недоступности —
    ключ na с причиной). .git нет → ([], {na: …}); git не найден/сломан → проблема
    (fail-closed). runs/ и parts/ сканируются, если tracked, кроме parts/ — исключён
    с причиной: субпроекты (например, VecDHT) — не наша published-поверхность, их
    документация содержит чужие примеры ключей.
    """
    seen = seen or set()
    report = {"tracked": 0, "scanned": 0, "skipped_parts": 0, "skipped_filtered": 0}
    if not (root / ".git").exists():
        report["na"] = "нет .git (снапшот/мини-дерево) — второй проход не состоялся"
        return [], report
    git = shutil.which("git") or shutil.which("git.exe")
    if not git:
        return ["published-scan: git недоступен — второй проход не состоялся (fail-closed)"], report
    try:
        proc = subprocess.run([git, "-C", str(root), "ls-files", "-c", "-z"],
                              capture_output=True, timeout=60)
    except subprocess.TimeoutExpired:
        return ["published-scan: git ls-files превысил 60 с — второй проход не состоялся"], report
    if proc.returncode != 0:
        detail = proc.stderr.decode("utf-8", "replace")[:120].strip()
        return [f"published-scan: git ls-files rc={proc.returncode}: {detail}"], report
    problems = []
    for raw in proc.stdout.split(b"\0"):
        if not raw:
            continue
        rel = raw.decode("utf-8", "replace").replace("\\", "/")
        report["tracked"] += 1
        if rel.startswith("parts/"):
            report["skipped_parts"] += 1
            continue
        path = root / rel
        try:
            if not path.exists():
                continue
            if path.suffix.lower() not in TEXT_EXT or path.stat().st_size >= 1_000_000:
                report["skipped_filtered"] += 1
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        report["scanned"] += 1
        for lineno, line in enumerate(text.splitlines(), 1):
            if (rel, lineno) in seen:
                continue
            for pattern_id, pat in SECRET_PATTERNS.items():
                if pat.search(line) and not _allowlisted(rel, pattern_id):
                    problems.append(f"{rel}:{lineno}: подозрение на секрет [tracked] ({pattern_id})")
                    break
    return problems, report


def gate_claims(root: Path) -> list[str]:
    """Утверждения: структура строк CLAIMS.md.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
    """
    claims = root / "CLAIMS.md"
    if not claims.exists():
        return ["CLAIMS.md отсутствует"]
    problems = []
    lines = claims.read_text(encoding="utf-8").splitlines()
    # Число колонок задаёт заголовок таблицы. Раньше оно было зашито (6), и седьмая колонка
    # «ожидание» не проверялась вовсе: строки с ней и без неё выглядели одинаково (F-0053).
    width = 6
    for line in lines:
        if line.startswith("| id |"):
            width = len([c for c in line.strip().strip("|").split("|")])
            break
    for lineno, line in enumerate(lines, 1):
        if not line.startswith("| C-"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != width:
            problems.append(f"CLAIMS.md:{lineno}: {len(cells)} полей вместо {width}")
            continue
        cid, text, ctype, cmd, artifact, _date = cells[:6]
        if not cmd or not artifact:
            problems.append(f"CLAIMS.md:{lineno}: {cid} без команды или артефакта")
        if ctype not in {"proof", "test", "statistics", "observation", "judgment", "withdrawn",
                         "not established", "measurement", "absence"}:
            problems.append(f"CLAIMS.md:{lineno}: {cid} неизвестный тип '{ctype}'")
        if ctype != "proof" and re.search(r"(?i)доказан|гарантир|всегда", text):
            problems.append(f"CLAIMS.md:{lineno}: {cid} формулировка сильнее типа ({ctype})")
    # T-401 / F-05: boundary claims need first-class verified-on (substrate).
    boundary_script = root / "bin" / "claim_boundaries.py"
    if not boundary_script.exists():
        problems.append("нет bin/claim_boundaries.py (verified-on gate)")
    else:
        import subprocess
        result = subprocess.run(
            [sys.executable, str(boundary_script), "--check",
             "--file", str(root / "lab" / "boundary-claims.json")],
            capture_output=True, text=True, encoding="utf-8", cwd=root, env=gate_env(),
        )
        if result.returncode != 0:
            lines = [line.strip() for line in (result.stdout or "").splitlines()
                     if line.strip().startswith("[FAIL]")]
            problems.extend(lines or ["boundary claims: verified-on gate failed"])
    return problems


LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
WINDOWS_ABSOLUTE_RE = re.compile(r"^[A-Za-z]:[\\/]")


def gate_links(root: Path) -> list[str]:
    """Ссылки и указатели: markdown-ссылки в *.md резолвятся; backtick-пути и bare-ячейки
    таблиц проверяет bin/pointers.py (J-03 POINTER-DOMAIN-R1): конвенция — пути ОТ КОРНЯ,
    двусмысленность резолва — S_PATH_AMBIGUOUS (∀, вне храповика), битые указатели —
    храповик research/pointer-ratchet.json, data-зоны/плейсхолдеры/ID/приват-зоны —
    N/A со счётчиком; нет храповика — MissingData, не вакуумный PASS.
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: N/A.
    """
    problems = []
    for path in iter_files(root):
        if path.suffix.lower() != ".md":
            continue
        rel = path.relative_to(root).as_posix()
        if (rel.startswith("docs/research/external/") or rel.startswith("docs/incoming/")
                or rel.startswith("skills/")
                or re.match(r"lab/tasks/[^/]+-evidence/raw/", rel)):
            # Сырые внешние ответы, входящие документы, вендорный бандл skills/
            # (SHA256SUMS — байт-в-байт) и raw-капчуры evidence — свидетельства,
            # а не документация: их markdown-ссылки относятся к чужим репозиториям
            # и не резолвятся здесь. Гейт судит документацию.
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for target in LINK_RE.findall(text):
            target = target.strip()
            # CommonMark: destination в угловых скобках <path> — легальная форма.
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1].strip()
            target = target.split("#", 1)[0].strip()
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            if WINDOWS_ABSOLUTE_RE.match(target):
                problems.append(
                    f"{path.relative_to(root)}: абсолютный Windows-путь -> {target}"
                )
                continue
            resolved = (path.parent / target).resolve()
            if not resolved.exists():
                problems.append(f"{path.relative_to(root)}: битая ссылка -> {target}")
    # J-03: указатели подключаются там, где есть модуль (в мини-деревьях негативных
    # тестов его нет — там гейт деградирует до md-ссылок, без исключения).
    if (root / "bin" / "pointers.py").exists():
        problems.extend(load_gate_module(root, "bin/pointers.py").problems(root))
    return problems


def gate_criteria(root: Path) -> list[str]:
    """Критерии: обязательные поля критериев проверки (core/criteria.py).
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
    """
    return load_gate_module(root, "core/criteria.py").problems(root)


def cmd_refs(args) -> int:
    sys.path.insert(0, str(ROOT))
    from core import refs

    if args.action == "sync":
        stats = refs.sync(args.repo)
        print(json.dumps(stats, ensure_ascii=False))
        return 0 if stats["fetched"] else 1
    if args.action == "add":
        if not args.query:
            print("нужен адрес: refs add <url>", file=sys.stderr)
            return 2
        print(json.dumps(refs.add(args.query), ensure_ascii=False))
        return 0
    if args.action == "search":
        if not args.query:
            print("нужен запрос: refs search \"<что ищем>\"", file=sys.stderr)
            return 2
        if not refs.available():
            print("справочника нет: refs sync (пусто ≠ успех)", file=sys.stderr)
            return 2
        print(refs.render_search(args.query, args.k))
        return 0
    if args.action == "watch":
        before = refs.snapshot()
        stats = refs.sync(args.repo)
        changes = refs.diff(before, refs.snapshot())
        print(json.dumps({"fetched": stats["fetched"], "changes": len(changes)}, ensure_ascii=False))
        for c in changes:
            print(f"  {c['status']:<10} {c['source']}/{c['doc']}  {c['from']} -> {c['to']}")
        return 0

    if args.action == "list":
        for row in refs.summary():
            print(f"{row['id']:<28} документов {row['docs']:<2} {row['bytes']:>7} b  {', '.join(row['docs_list'])}")
        return 0
    return 2


def _dir_gb(path: Path) -> float:
    total = 0
    for dirpath, _dirnames, filenames in os.walk(path):
        for name in filenames:
            try:
                total += os.path.getsize(os.path.join(dirpath, name))
            except OSError:
                pass
    return total / 2**30


def cmd_tools(args) -> int:
    """Инвентарь тулчейнов: что уже стоит, сколько занимает, что сломано."""
    home = Path.home()
    elan = home / ".elan" / "toolchains"
    rows = []

    if elan.exists():
        for tc in sorted(elan.iterdir()):
            if not tc.is_dir():
                continue
            lake = tc / "bin" / "lake.exe" if IS_WIN else tc / "bin" / "lake"
            rows.append({"toolchain": tc.name, "gb": round(_dir_gb(tc), 2),
                         "lake": lake.exists()})

    for name, path in (("rustup", home / ".rustup"), ("cargo", home / ".cargo"),
                       ("foundry", home / ".foundry"), ("lake-cache", home / ".lake")):
        if path.exists():
            rows.append({"toolchain": name, "gb": round(_dir_gb(path), 2), "lake": None})

    versions = {}
    for name, exe in (("cargo", home / ".cargo" / "bin" / ("cargo.exe" if IS_WIN else "cargo")),
                      ("forge", home / ".foundry" / "bin" / ("forge.exe" if IS_WIN else "forge")),
                      ("lean", home / ".elan" / "bin" / ("lean.exe" if IS_WIN else "lean"))):
        if exe.exists():
            rc, text = run_capture([str(exe), "--version"], timeout=30)
            versions[name] = first_line(text) if rc == 0 else f"(ошибка rc={rc})"

    total = round(sum(r["gb"] for r in rows), 2)
    payload = {"toolchain_dirs": rows, "versions": versions, "total_gb": total}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    broken = [r["toolchain"] for r in rows if r["lake"] is False]
    if broken:
        print(f"\n[!] без lake: {', '.join(broken)} — эти тулчейны не собирают Lean-проекты")
    return 0


def cmd_criteria(args) -> int:
    sys.path.insert(0, str(ROOT))
    from core import criteria

    data = criteria.summary(ROOT)
    print(f"критериев: {data['total']}")
    for status, count in sorted(data["counts"].items(), key=lambda kv: -kv[1]):
        print(f"  {status:<14} {count}")
    if data["open_judgments"]:
        print(f"  без замера (суждение): {', '.join(data['open_judgments'])}")
    if data["refuted"]:
        print(f"  опровергнуто: {', '.join(data['refuted'])}")
    issues = criteria.problems(ROOT)
    for issue in issues:
        print(f"  [!] {issue}")
    return 0 if not issues else 1



def gate_audit(root: Path) -> list[str]:
    """Аудит: core/audit.py по research-файлам аудита.
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: N/A.
    """
    return load_gate_module(root, "core/audit.py").problems(root)


def cmd_audit(args) -> int:
    sys.path.insert(0, str(ROOT))
    from core import audit

    data = audit.summary(ROOT)
    print(f"заметок: {data['total']}  находок: {len(data['findings'])}  мнений: {len(data['opinions'])}  некорректных: {len(data['invalid'])}  виды: {data['kinds']}")
    if data["findings"]:
        print("\nнаходки:")
        for n in data["findings"]:
            print(f"  [{n.get('severity', '?'):<6}] -> {n['_target']:<12} {n.get('about', ''):<18} {(n.get('finding') or '')[:90]}")
    if data["opinions"]:
        print("\nмнения без воспроизводящего случая (в совет не идут):")
        for n in data["opinions"]:
            print(f"  -> {n['_target']:<12} {(n.get('finding') or '')[:90]}")
    if data["repeats"]:
        print("\nповторяющиеся:")
        for (target, finding), count in data["repeats"][:5]:
            if count > 1:
                print(f"  ×{count} -> {target}: {finding[:80]}")
    issues = audit.problems(ROOT)
    for issue in issues:
        print(f"  [!] {issue}")
    return 0 if not issues else 1


def cmd_request(args) -> int:
    sys.path.insert(0, str(ROOT))
    from core.contracts import ContractError, Request

    if getattr(args, "corpus", False):
        cases = sorted((ROOT / "lab" / "requests" / "corpus").glob("*.json"))
        bad = 0
        for case_path in cases:
            data = json.loads(case_path.read_text(encoding="utf-8"))
            kwargs = {k: (tuple(v) if isinstance(v, list) else v) for k, v in data.get("parsed", {}).items()}
            try:
                Request(**kwargs).validate()
                print(f"[ok] {case_path.name}")
            except (ContractError, TypeError) as exc:
                bad += 1
                print(f"[FAIL] {case_path.name}: {exc}")
        print(f"\nкорпус: {len(cases) - bad}/{len(cases)} ok")
        return 0 if not bad else 1

    if not args.file:
        print("нужен файл разбора или --corpus", file=sys.stderr)
        return 2
    path = Path(args.file)
    if not path.exists():
        print(f"нет файла: {path}", file=sys.stderr)
        return 2
    data = json.loads(path.read_text(encoding="utf-8"))
    kwargs = {k: (tuple(v) if isinstance(v, list) else v) for k, v in data.items()}
    try:
        req = Request(**kwargs)
        req.validate()
    except (ContractError, TypeError) as exc:
        print(f"[FAIL] {exc}")
        return 1
    print(f"цель: {req.goal}")
    print(f"определено: {len(req.defined)}  не определено: {len(req.undefined)}")
    print(f"вопросов: {len(req.questions)}  экспериментов: {len(req.experiments)}  допущений: {len(req.assumptions)}")
    print(f"действия: {', '.join(req.next_actions)}")
    if req.contradictions:
        print(f"[!] противоречия: {'; '.join(req.contradictions)}")
    return 0


def cmd_ping(args) -> int:
    sys.path.insert(0, str(ROOT))
    from core.http_provider import OpenAICompatProvider

    extra = {}
    if getattr(args, "session", None):
        # Go-эндпоинт требует стабильный id разговора: без него 400 MissingSessionID
        extra["x-opencode-session"] = args.session
    provider = OpenAICompatProvider(args.base, args.model, args.key_env, extra_headers=extra)
    if not provider.has_key():
        print(f"нет ключа в переменной {args.key_env}", file=sys.stderr)
        return 2
    try:
        result = provider.complete([{"role": "user", "content": "ответь одним словом: ok"}],
                                   stream=not args.no_stream)
    except Exception as exc:  # noqa: BLE001
        print(f"[FAIL] {exc}")
        return 1
    print(json.dumps({
        "status": result.status,
        "latency_ms": result.latency_ms,
        "chunks": result.raw_chunks,
        "text": result.reply.text[:80],
        "usage": result.reply.usage,
        "model": args.model,
    }, ensure_ascii=False, indent=2))
    return 0


def gate_failures(root: Path) -> list[str]:
    """Отказы: runs/failures — отказ обязан быть назван и классифицирован.
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: N/A.
    """
    return load_gate_module(root, "core/failures.py").problems(root)


def cmd_failures(args) -> int:
    sys.path.insert(0, str(ROOT))
    from core import failures

    data = failures.summary(ROOT)
    print(f"отказов: {data['total']}")
    for cls, count in sorted(data["classes"].items(), key=lambda kv: -kv[1]):
        print(f"  {cls:<20} {count}")
    for case in data["cases"]:
        print(f"  {case.get('id')} [{case.get('class')}] {case.get('what','')[:90]}")
    issues = failures.problems(ROOT)
    for issue in issues:
        print(f"  [!] {issue}")
    return 0 if not issues else 1


def cmd_execute(args) -> int:
    """Прогон собственным циклом (mock) с отчётом: задача → журнал → артефакты → report.md."""
    sys.path.insert(0, str(ROOT))
    from core import report
    from core.journal import Journal
    from core.loop import MockProvider, Step, run as loop_run
    from core.tools import ShellTool, ToolRouter

    run_id = datetime.now().strftime("%Y%m%dT%H%M%S") + "-mock"
    run_dir = RUNS / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    provider = MockProvider([
        Step(tool={"name": "shell", "args": {"command": f"echo {args.task}"}}),
        Step(text="прогон завершён (mock): инструмент вызван, артефакт записан"),
    ])
    journal = Journal(run_dir)
    result = loop_run(args.task, provider, ShellTool(ROOT), journal, max_steps=args.steps)

    boundaries = (
        "mock-прогон: модель не вызывалась, ответ сценария заранее задан",
        "поведение на реальном ответе модели не проверено",
        "артефакт содержит вывод оболочки, а не проверенный факт о мире",
    )
    path = report.write(run_dir, args.task, boundaries=boundaries)
    print(json.dumps({"run": run_id, "status": result["status"], "steps": result["steps"],
                      "report": str(path)}, ensure_ascii=False, indent=2))
    return 0


def gate_journals(root: Path) -> list[str]:
    """Цепочка журналов не должна быть нарушена: иначе свидетельствам нельзя верить.
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: N/A.
    """
    try:
        verify_run = load_gate_module(root, "bin/verify_journal.py").verify_run
    except Exception as exc:  # noqa: BLE001
        return [f"проверка журналов недоступна: {type(exc).__name__}"]
    problems = []
    # мусор негативных тестов (test-*) журналами не считается
    candidates = [p for p in (root / "runs").glob("*") if p.is_dir() and not p.name.startswith("test-")]
    if not candidates:
        raise MissingData("нет runs/: журналов прогонов в клоне нет (каталог не в git)")
    runs = sorted(candidates, key=lambda p: p.stat().st_mtime)[-60:]
    checked = 0
    for run_dir in runs:
        if not run_dir.is_dir() or not (run_dir / "events.jsonl").exists():
            continue
        report = verify_run(run_dir)
        if report.legacy:
            continue
        checked += 1
        if not report.ok:
            problems.append(f"{run_dir.name}: событие {report.broken_at} — {report.reason}")
    if checked == 0:
        raise MissingData("журналы есть, но ни одного с цепочкой событий: проверять нечего")
    return problems


def cmd_verify_journal(args) -> int:
    """Проверка цепочки журналов: подмена и удаление событий видны."""
    sys.path.insert(0, str(ROOT))
    from bin.verify_journal import verify_run

    targets = [Path(arg) for arg in args.paths] if args.paths else sorted((RUNS).glob("*"))
    broken = legacy = 0
    for run_dir in targets:
        if not run_dir.is_dir():
            continue
        report = verify_run(run_dir)
        if report.legacy:
            legacy += 1
            continue
        if not report.ok:
            broken += 1
            print(f"[FAIL] {run_dir.name}: событие {report.broken_at} — {report.reason}")
    print(f"проверено: {len(targets)}, legacy: {legacy}, нарушено: {broken}")
    return 0 if broken == 0 else 1


def cmd_browser(args) -> int:
    """Поиск через живой браузер (CDP): обходит капчу, потому что браузер человеческий."""
    sys.path.insert(0, str(ROOT))
    from core import browser_search

    result = browser_search.search(args.query, engine=args.engine, limit=args.limit,
                                    ensure=args.ensure)
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    if args.run:
        from core.journal import Journal

        run_dir = RUNS / args.run
        run_dir.mkdir(parents=True, exist_ok=True)
        journal = Journal(run_dir)
        try:
            journal.run_start("browser " + args.query, model="browser")
            journal.tool_call("browser-1", "browser_search",
                              {"query": args.query, "engine": args.engine})
            ref = journal.put_artifact(json.dumps(result.to_dict(), ensure_ascii=False).encode("utf-8"))
            journal.tool_result("browser-1", ref, ok=result.kind == "ok", preview=result.note)
            journal.run_end("done" if result.kind == "ok" else "error")
            print("журнал:", run_dir)
        finally:
            journal.close()
    return 0 if result.kind == "ok" else 1


def cmd_fetch(args) -> int:
    """Сетевой доступ с лимитом и записью в журнал (ADR-0032)."""
    sys.path.insert(0, str(ROOT))
    from core import webfetch

    result = webfetch.fetch(args.url, max_bytes=args.max_bytes, timeout=args.timeout,
                            proxy=args.proxy)
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    if args.run:
        from core.journal import Journal

        run_dir = RUNS / args.run
        run_dir.mkdir(parents=True, exist_ok=True)
        journal = Journal(run_dir)
        try:
            journal.run_start(args.task or ("fetch " + args.url), model="fetch")
            journal.tool_call("fetch-1", "fetch", {"url": args.url, "max_bytes": args.max_bytes})
            ref = journal.put_artifact(result.text.encode("utf-8"))
            journal.tool_result("fetch-1", ref, ok=result.ok, preview=result.text[:400])
            journal.run_end("done" if result.ok else "error")
            print("журнал:", run_dir)
        finally:
            journal.close()
    return 0 if result.ok else 1


def cmd_live(args) -> int:
    """Живой прогон нашим циклом: модель → инструмент → журнал → артефакт → отчёт."""
    sys.path.insert(0, str(ROOT))
    from core import report
    from core.http_provider import OpenAICompatProvider
    from core.journal import Journal
    from core.live import LiveProvider
    from core.loop import run as loop_run
    from core.tools import ShellTool, ToolRouter

    extra = {}
    if args.session:
        extra["x-opencode-session"] = args.session

    from core import reply as reply_mod

    decision = reply_mod.decide(args.task)
    if getattr(args, "dry_run", False):
        from core import routing as routing_mod

        routes = routing_mod.route(args.task, top=1)
        print(json.dumps({"decision": decision["type"],
                          "class": routes[0]["class"] if routes else None,
                          "why": decision["reason"]}, ensure_ascii=False, indent=2))
        return 0
    if decision["type"] == "REFUSE" and not getattr(args, "force", False):
        print(json.dumps({"action": "refuse", "why": decision["reason"],
                          "alternatives": decision.get("alternatives", []),
                          "note": "решение харнесса, модель не вызывалась"},
                         ensure_ascii=False, indent=2))
        return 3

    if getattr(args, "auto", False):
        from core import profiles, routing

        routes = routing.route(args.task, top=1)
        class_id = routes[0]["class"] if routes else None
        if class_id is None and not getattr(args, "force", False):
            print(json.dumps({"action": "ask", "why": "класс задачи не определён: ни один не похож",
                              "note": "догадка запрещена, модель не вызывалась"},
                             ensure_ascii=False, indent=2))
            return 4
        profile = profiles.for_class(class_id)
        args.model = profile.get("model", args.model)
        args.steps = profile.get("steps", args.steps)
        args.max_tokens = profile.get("max_tokens", args.max_tokens)
        if profile.get("tools") is False:
            args.no_tools = True
        print(json.dumps({"auto": True, "class": class_id,
                          "name": routes[0]["name"] if routes else "?",
                          "model": args.model, "tools": not getattr(args, "no_tools", False),
                          "steps": args.steps, "max_tokens": args.max_tokens,
                          "why": profile.get("why", "")}, ensure_ascii=False, indent=2))

    client = OpenAICompatProvider(args.base, args.model, args.key_env, extra_headers=extra,
                                  max_tokens=getattr(args, "max_tokens", 2048))
    if not client.has_key():
        print(f"нет ключа: {args.key_env}", file=sys.stderr)
        return 2

    run_id = datetime.now().strftime("%Y%m%dT%H%M%S") + "-live"
    run_dir = RUNS / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    provider = LiveProvider(client, args.task, max_steps=args.steps,
                            use_tools=not getattr(args, "no_tools", False))
    journal = Journal(run_dir)
    started = time.perf_counter()
    try:
        result = loop_run(args.task, provider, ToolRouter(Path(args.cwd or ROOT)), journal,
                          max_steps=args.steps, snapshot_root=Path(args.cwd or ROOT))
    finally:
        elapsed = round(time.perf_counter() - started, 1)

    boundaries = (
        f"живой прогон: модель {args.model}, шагов {result['steps']}, время {elapsed}s",
        "ответ модели не проверялся третьей стороной: это её вывод, а не факт о мире",
        "вывод инструментов записан как артефакт, но его истинность не проверялась",
    )
    path = report.write(run_dir, args.task, boundaries=boundaries)
    print(json.dumps({"run": run_id, "status": result["status"], "steps": result["steps"],
                      "seconds": elapsed, "report": str(path)}, ensure_ascii=False, indent=2))
    # T-421 / F-20: a flail/budget/incomplete run is not a success exit code.
    return live_exit_code(result)


def live_exit_code(result: dict) -> int:
    """T-421/F-20: cmd_live rc — 0 only for status 'done'; typed nonzero otherwise."""
    status = result.get("status")
    if status == "done":
        return 0
    if status == "flail":
        return 10
    if status == "budget":
        return 11
    if status in ("incomplete", "error", "exception", None):
        return 12
    return 13


def live_health() -> dict:
    """Board size health for the live health metric (1 MiB gate, T-421/F-19)."""
    from core.board_gate import MAX_BOARD_BYTES
    from core.task_protocol import TaskBoard

    board_path = ROOT / "lab" / "tasks" / "board.json"
    if not board_path.exists():
        return {"ok": False, "status": "missing", "path": str(board_path), "limit_bytes": MAX_BOARD_BYTES}
    size = board_path.stat().st_size
    return {"ok": size <= MAX_BOARD_BYTES, "status": "ok" if size <= MAX_BOARD_BYTES else "too_large",
            "bytes": size, "limit_bytes": MAX_BOARD_BYTES,
            "headroom_bytes": MAX_BOARD_BYTES - size}


def cmd_record(args) -> int:
    """Записать событие в журнал прогона (для работы агента руками)."""
    sys.path.insert(0, str(ROOT))
    from core.journal import Journal

    run_dir = RUNS / args.run
    run_dir.mkdir(parents=True, exist_ok=True)
    journal = Journal(run_dir)
    try:
        if args.artifact:
            data = Path(args.artifact).read_bytes()
            ref = journal.put_artifact(data, Path(args.artifact).suffix or ".txt")
            journal.tool_result(args.call_id, ref, ok=True, preview=args.preview or "")
            print(json.dumps({"artifact": ref.path, "sha256": ref.sha256, "bytes": ref.bytes}, ensure_ascii=False))
        else:
            journal.event(args.type, json.loads(args.payload) if args.payload else {})
            print("ok")
    finally:
        journal.close()
    return 0


def cmd_report(args) -> int:
    """Собрать report.md из журнала готового прогона."""
    sys.path.insert(0, str(ROOT))
    from core import report
    from core.contracts import Claim

    claims = []
    for raw in args.claim or []:
        cid, text, ctype, origin = (raw.split("|", 3) + ["", "", "", ""])[:4]
        claims.append(Claim(id=cid.strip(), text=text.strip(), type=ctype.strip() or "observation",
                            origin=origin.strip() or "observed", evidence=("journal",),
                            not_claimed=("что это проверено повторно",)))
    try:
        path = report.write(RUNS / args.run, args.task, claims=claims, boundaries=tuple(args.boundary or ()))
    except Exception as exc:  # noqa: BLE001
        print(f"[FAIL] {exc}")
        return 1
    print(str(path))
    return 0


_CD = re.compile(r'^\s*cd\s+(?:"([^"]+)"|(\S+))\s*(?:;|&&)\s*(.*)$', re.DOTALL)


def _strip_cd(command: str, base: Path) -> tuple[str, Path, bool]:
    """Убирает ведущий `cd ...;` и переносит его в рабочий каталог.

    Наблюдение из журналов: 19 372 команды начинались с cd — это служебный шум,
    а не работа. Каталог задаётся один раз.
    """
    m = _CD.match(command)
    if not m:
        return command, base, False
    target = m.group(1) or m.group(2)
    rest = m.group(3).strip()
    if not rest:
        return command, base, False
    return rest, (base / target).resolve(), True


def _find_previous_command(run_dir: Path, command: str) -> dict | None:
    """Ищет в журнале уже выполненную такую же команду: повтор нужно показать, но не отменять."""
    path = run_dir / "events.jsonl"
    if not path.exists():
        return None
    found = None
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") != "tool/call":
            continue
        if (event.get("payload", {}).get("arguments") or {}).get("command") == command:
            found = {"seq": event.get("seq"), "ts": event.get("ts")}
    return found


def _python_exe() -> Path:
    """Интерпретатор проекта: venv, если он есть, иначе текущий."""
    venv = Path(r"C:\111\env\python\.venv\Scripts\python.exe")
    return venv if venv.exists() else Path(sys.executable)


def cmd_py(args) -> int:
    """Процедура: запуск Python с правильным интерпретатором и UTF-8.

    Кристаллизация из ADR-0023: преамбула `$py=...; $env:PYTHONIOENCODING=...` повторялась
    тысячи раз. Теперь это одна команда.
    """
    exe = _python_exe()
    if args.code:
        cmd = [str(exe), "-c", args.code]
    elif args.target:
        cmd = [str(exe), args.target] + (args.args or [])
    else:
        print("нужен файл или --code", file=sys.stderr)
        return 2
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    proc = subprocess.run(cmd, cwd=str(Path(args.cwd or ROOT)), env=env,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (proc.stdout or "") + (proc.stderr or "")
    print(out.rstrip())
    return proc.returncode


def cmd_budget(args) -> int:
    """Сколько потрачено в прогоне: шаги, время, объём."""
    sys.path.insert(0, str(ROOT))
    from core import budget as budget_mod

    run_dir = RUNS / args.run
    if not run_dir.exists():
        print(f"нет прогона {args.run}")
        return 2
    print(json.dumps(budget_mod.usage(run_dir), ensure_ascii=False, indent=2))
    return 0


def cmd_step(args) -> int:
    """Один шаг работы: выполнить команду и записать её в журнал как свидетельство.

    Заменяет собой пять команд ручного протоколирования: вызов, исполнение,
    артефакт, проверка дайджеста, запись результата — всё за один вызов.
    """
    sys.path.insert(0, str(ROOT))
    from core.journal import Journal
    from core.tools import ShellTool, ToolRouter

    run_dir = RUNS / args.run
    run_dir.mkdir(parents=True, exist_ok=True)
    from core import budget as budget_mod

    over, reason = budget_mod.exceeded(run_dir, args.max_steps, args.max_seconds, args.max_bytes)
    if over:
        print(json.dumps({"stopped": reason, "usage": budget_mod.usage(run_dir)},
                         ensure_ascii=False, indent=2))
        return 3
    journal = Journal(run_dir)
    try:
        started = (run_dir / "events.jsonl").exists() and (run_dir / "events.jsonl").stat().st_size > 0
        if not started or args.start:
            journal.run_start(args.task or args.run, model="agent")
        command = args.command or ""
        if not command:
            print("нужна команда", file=sys.stderr)
            return 2
        workdir = Path(args.cwd or ROOT)
        command, workdir, normalized = _strip_cd(command, workdir)
        previous = _find_previous_command(run_dir, command)
        out = ShellTool(workdir).run(command)
        call_id = f"step-{int(time.time() * 1000)}"
        journal.tool_call(call_id, "shell", {"command": command,
                                             "repeat_of": previous["seq"] if previous else None})
        ref = journal.put_artifact(out.text.encode("utf-8"))
        journal.tool_result(call_id, ref, ok=out.ok, preview=out.text[:600])
        print(json.dumps({
            "exit": out.exit_code,
            "digest": ref.sha256[:16],
            "bytes": ref.bytes,
            "artifact": ref.path,
            "repeat_of": previous["seq"] if previous else None,
            "cwd_normalized": normalized,
            "preview": out.text[:300],
        }, ensure_ascii=False, indent=2))
        return 0 if out.ok else 1
    finally:
        journal.close()


def cmd_repeats(args) -> int:
    """Кандидаты в процедуры: что повторяется в журналах и сколько шагов это стоит."""
    sys.path.insert(0, str(ROOT))
    from core import repeats

    if args.sessions:
        single, pairs = repeats.scan_sessions(args.limit)
        source = f"сессии (выборка {args.limit or 'все'})"
    else:
        single, pairs = repeats.scan_runs(RUNS)
        source = "наши прогоны"
    cands = repeats.candidates(single, pairs, args.min_single, args.min_pair)
    print(f"источник: {source}; вызовов: {sum(single.values())}; кандидатов: {len(cands)}")
    for c in cands[: args.top]:
        mark = "связка" if c["kind"] == "pair" else "команда"
        print(f"  ×{c['count']:<6} {mark:<8} {c['what']}")
    return 0


def cmd_reply(args) -> int:
    """Какой тип ответа нужен задаче: исполнять, спросить, искать, отказать."""
    sys.path.insert(0, str(ROOT))
    from core import reply

    out = reply.decide(args.task)
    print(f"тип: {out['type']}")
    print(f"почему: {out['reason']}")
    if out.get("alternatives"):
        print(f"альтернативы: {', '.join(out['alternatives'])}")
    print(f"близость к классу: {out['score']:.3f}")
    return 0


def cmd_route(args) -> int:
    """Семантическая раскладка задачи по классам и инструментам."""
    sys.path.insert(0, str(ROOT))
    from core import routing

    rows = routing.route(args.task, args.top)
    if not rows:
        print("нет совпадений: задача не похожа ни на один класс (это тоже ответ)")
        return 0
    for row in rows:
        tools = ", ".join(row["tools"]) or "—"
        print(f"  {row['class']} {row['name']:<22} score {row['score']:.3f}  инструменты: {tools}")
    return 0


def cmd_learn(args) -> int:
    """Запись результата и предложение новых классов по накоплению."""
    sys.path.insert(0, str(ROOT))
    from core import routing

    if args.propose:
        proposals = routing.propose_classes(args.min_support)
        if not proposals:
            print(f"предложений нет: нужно ≥{args.min_support} успешных задач вне известных классов")
            return 0
        for prop in proposals:
            print(f"  поддержка {prop['support']}; общие термины: {', '.join(prop['shared_terms'])}; "
                  f"инструменты: {', '.join(prop['tools'])}")
        return 0

    if not args.task or not args.tool:
        print("нужны --task и --tool (или --propose)", file=sys.stderr)
        return 2
    record = routing.learn(args.task, args.tool, args.cls, not args.fail)
    print(json.dumps(record, ensure_ascii=False))
    return 0


def cmd_spread(args) -> int:
    """Куда инструменты могут пойти дальше: соседние классы, где выигрыш ещё не проверен."""
    sys.path.insert(0, str(ROOT))
    from core import propagation

    classes = propagation.load_classes()
    tools = propagation.load_tools()
    rows = []
    for tool in tools:
        rows.extend(propagation.suggest(tool, classes, args.min_advantage, args.min_similarity))
    print(f"инструментов: {len(tools)}; предложений переноса: {len(rows)}")
    for row in rows:
        print(f"  {row['tool']}: {row['from']} → {row['to']}  ({row['reason']})")
    if not rows:
        print("  переносить нечего: либо нет измеренного выигрыша, либо соседние классы уже пробованы")
    return 0


def cmd_procs(args) -> int:
    """Реестр процедур: что кристаллизовано и чем проверяется."""
    path = ROOT / "procedures.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data.get("procedures", [])
    problems = []
    seen = set()
    for row in rows:
        pid = row.get("id", "")
        if pid in seen:
            problems.append(f"дубликат id {pid}")
        seen.add(pid)
        for field in ("id", "name", "what", "selftest", "status"):
            if not row.get(field):
                problems.append(f"{pid}: нет поля {field}")
        if row.get("status") not in {"active", "candidate", "retired"}:
            problems.append(f"{pid}: неизвестный статус {row.get('status')!r}")
    print(f"процедур: {len(rows)}")
    for row in rows:
        print(f"  {row.get('id')} [{row.get('status'):<9}] {row.get('name'):<16} заменяет: {str(row.get('replaces'))[:60]}")
    for issue in problems:
        print(f"  [!] {issue}")
    return 0 if not problems else 1


def cmd_plan(args) -> int:
    sys.path.insert(0, str(ROOT))
    from core import plan as planner

    if args.compare:
        data = json.load(open(ROOT / "research" / "sessions" / "digest.json", encoding="utf-8"))
        samples = [s for s in data.get("task_samples", []) if len(s) > 40][:args.limit or 100]
        print(json.dumps(planner.compare(samples), ensure_ascii=False, indent=2))
        return 0

    if args.stats:
        data = json.load(open(ROOT / "research" / "sessions" / "digest.json", encoding="utf-8"))
        samples = [s for s in data.get("task_samples", []) if len(s) > 40][:args.limit or 100]
        print(json.dumps(planner.summarize(samples), ensure_ascii=False, indent=2))
        return 0

    if not args.request:
        print("нужен запрос или --stats", file=sys.stderr)
        return 2
    print(json.dumps(planner.plan(args.request), ensure_ascii=False, indent=2))
    return 0

def gate_procs(root: Path) -> list[str]:
    """Процедуры: procedures.json — обязательные поля каждой процедуры.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
    """
    path = root / "procedures.json"
    if not path.exists():
        return ["нет procedures.json"]
    data = json.loads(path.read_text(encoding="utf-8"))
    out = []
    for row in data.get("procedures", []):
        for field in ("id", "name", "what", "selftest", "status"):
            if not row.get(field):
                out.append(f"procedures.json: {row.get('id', '?')} без поля {field}")
    return out


RESERVED_WORDS = ("доказан", "гарантир", "неизбежн", "полностью исключ")
RESERVED_TYPES = {"proof", "test"}


def gate_wording(root: Path) -> list[str]:
    """Потолок формулировки: слово силы допустимо только для типа, который его выдерживает.

    Правило взято из портфеля (docs/CLAIMS.md в spec и flowguard-spec): утверждение не может быть
    сформулировано сильнее, чем позволяет тип свидетельства.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
    """
    claims = root / "CLAIMS.md"
    if not claims.exists():
        return []
    problems = []
    for lineno, line in enumerate(claims.read_text(encoding="utf-8").splitlines(), 1):
        if not line.startswith("| C-"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        cid, text, ctype = cells[0], cells[1].lower(), cells[2].lower()
        for word in RESERVED_WORDS:
            if word in text and ctype not in RESERVED_TYPES:
                problems.append(f"CLAIMS.md:{lineno}: {cid} — слово «{word}» при типе {ctype!r}")
    return problems

def gate_readme_numbers(root: Path) -> list[str]:
    """Документ не сильнее дерева: число в README обязано иметь владельца в CLAIMS.md,
    а блок чисел — совпадать с артефактами проверок (docs/README-POLICY.md R2; F-0096,
    срез №19 VITRINA-R2: рецидив класса F-0094 глубже — №45 закрыл прозу↔блок, этот
    срез закрыл блок↔артефакты; сверку выполняет bin/readme_numbers.py problems(root),
    fail-closed: расхождение, отсутствие блока или артефактов сверки — проблема, не молчание).

    Механизм из портфеля (VecDHT check-status-claims): строка, утверждающая наличие, требует
    доказательства; строка, которая сильнее дерева, — находка.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
    """
    readme = root / "README.md"
    claims = root / "CLAIMS.md"
    found: list[str] = []
    if not readme.exists() or not claims.exists():
        return found
    body = claims.read_text(encoding="utf-8")
    for lineno, line in enumerate(readme.read_text(encoding="utf-8").splitlines(), 1):
        for match in re.finditer(r"\b(\d{1,4})\b", line):
            value = match.group(1)
            number = int(value)
            if 2020 <= number <= 2030:
                continue
            if value in body or str(number) in body:
                continue
            found.append(f"README.md:{lineno}: число {value} без владельца в CLAIMS.md")
    try:
        mod = load_gate_module(root, "bin/readme_numbers.py")
    except Exception as exc:  # noqa: BLE001 — прибор недоступен = красный, не N/A
        return found + [f"сверка блока чисел недоступна: {type(exc).__name__}: {exc}"]
    check_block = getattr(mod, "problems", None)
    if check_block is None:
        return found + ["bin/readme_numbers.py без problems(root): сверка блока чисел не подключена"]
    return found + list(check_block(root))


def gate_readme_policy(root: Path) -> list[str]:
    """Витрина под контрактом: скелет README, проза не расходится с блоком чисел,
    числа-метрики с командой рядом (собственная мерка verify_repo, F-0094),
    команды ссылаются на существующие скрипты (docs/README-POLICY.md, R0–R10).
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: FAIL.
    """
    try:
        mod = load_gate_module(root, "bin/readme_check.py")
    except Exception as exc:  # noqa: BLE001 — прибор недоступен = красный, не N/A
        return [f"проверка витрины недоступна: {type(exc).__name__}: {exc}"]
    return mod.problems(root)


PINNED_MODEL = "deepseek-v4.1-flash"


def gate_live_numbers(root: Path) -> list[str]:
    """Живые числа: «N <юнит>» в доках обязан совпадать с деревом (принцип 17 marfagenez).

    README «19 правил» при 23 в policy.json и «356 утверждений» при 358 строках —
    дрейф, который ловился только глазами владельца. Код инструмента — из ROOT
    (этого репозитория), данные — из переданного root: disposable копии W18
    и probe-sandbox проверяются тем же кодом на своих файлах.
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: N/A.
    """
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    try:
        from bin.live_numbers import collect_problems
    except ImportError as exc:
        return [f"нет bin/live_numbers.py ({exc})"]
    return collect_problems(root)


def gate_models(root: Path) -> list[str]:
    """Модель закреплена: любая другая в профилях или умолчаниях — находка.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: N/A.
    """
    problems = []
    profiles_path = root / "profiles.json"
    if profiles_path.exists():
        data = json.loads(profiles_path.read_text(encoding="utf-8"))
        default = (data.get("default") or {}).get("model")
        if default and default != PINNED_MODEL:
            problems.append(f"profiles.json: default {default!r} вместо {PINNED_MODEL!r}")
        for key, profile in (data.get("classes") or {}).items():
            model = profile.get("model")
            if model and model != PINNED_MODEL:
                problems.append(f"profiles.json: {key} использует {model!r}")
    return problems


def gate_claims_run(root: Path) -> list[str]:
    """Быстрая проверка утверждений внутри гейтов, только на disposable копии.

    Аудит 29.10: «0 провалов держится на том, что запускать некому». Гейт запускает проверку сам;
    сетевые и тяжёлые команды в быстром режиме пропускаются, полный прогон остаётся в CI.
    Некоторые fast commands пересобирают производные файлы, поэтому source root не исполняет их.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
    """
    script = root / "bin" / "verify_claims.py"
    if not script.exists():
        return ["нет bin/verify_claims.py"]
    clean = disposable_copy(root)
    primary = None
    try:
        copied_script = clean / "bin" / "verify_claims.py"
        proc = subprocess.run([sys.executable, str(copied_script), "--fast"],
                              cwd=str(clean), capture_output=True, text=True, timeout=900,
                              encoding="utf-8", errors="replace", env=gate_env())
    except BaseException as exc:
        primary = exc
        raise
    finally:
        if primary is None:
            remove_disposable(clean)
        else:
            cleanup_disposable(clean, primary)
    if proc.returncode == 0:
        return []
    # Число без имени — не результат: гейт обязан назвать упавшее утверждение,
    # иначе в CI видно «провалено: 1» и непонятно, что именно чинить.
    lines = (proc.stdout or "").splitlines()
    failed: list[str] = []
    for index, line in enumerate(lines):
        if line.startswith("[FAIL] C-"):
            claim_id = line[len("[FAIL] "):].split()[0]
            detail = lines[index + 1].strip() if index + 1 < len(lines) else ""
            failed.append(f"{claim_id}: {detail[:180]}")
    tail = " ".join(lines[-2:])
    return failed[:6] + [f"verify_claims --fast: {tail[:180]}"]


def gate_harnesses(root: Path) -> list[str]:
    """Реестр харнессов: обязательные поля, уникальные id, разбираемые даты.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: N/A.
    """
    path = root / "harnesses.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    problems = []
    seen = set()
    for item in data.get("items", []):
        for field in ("id", "name", "repo", "stars", "license", "last_push", "what", "when"):
            if not item.get(field) and item.get(field) != 0:
                problems.append(f"harnesses.json: {item.get('id', '?')} без поля {field}")
        if item.get("id") in seen:
            problems.append(f"harnesses.json: дубликат id {item.get('id')}")
        seen.add(item.get("id"))
        pushed = str(item.get("last_push", ""))
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", pushed):
            problems.append(f"harnesses.json: {item.get('id')} дата push {pushed!r} не в формате YYYY-MM-DD")
    return problems


def gate_core_claims(root: Path) -> list[str]:
    """Ядро утверждений: каждый id существует, ядро не меньше 15 (docs/AUDIT-PLAN.md P0.3).
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
    """
    import subprocess

    script = root / "bin" / "core_claims.py"
    if not script.exists():
        return ["нет bin/core_claims.py"]
    result = subprocess.run(
        [sys.executable, str(script)], capture_output=True, text=True, encoding="utf-8", cwd=root,
        env=gate_env(),
    )
    if result.returncode == 0:
        return []
    return [line for line in (result.stdout or "").splitlines() if line.startswith("[FAIL]")]


def gate_adoptions(root: Path) -> list[str]:
    """Механизм нельзя внедрить без источника и отрицательного контроля (docs/TOP-REVIEW.md §5).
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: N/A.
    """
    import subprocess

    script = root / "bin" / "check_adoptions.py"
    if not script.exists():
        return ["нет bin/check_adoptions.py"]
    checks = []
    for extra in ([], ["--self-test"]):
        result = subprocess.run(
            [sys.executable, str(script), *extra],
            capture_output=True, text=True, encoding="utf-8", cwd=root,
            env=gate_env(),
        )
        if result.returncode != 0:
            label = "self-test" if extra else "склад решений"
            lines = [line for line in (result.stdout or "").splitlines() if line.startswith("[FAIL]")]
            checks.extend(f"{label}: {line}" for line in lines) or [f"{label}: ошибка запуска"]
    return checks


def gate_autonomy(root: Path) -> list[str]:
    """Правила автономии: структура и защищённые пути в индексе без записи в журнале решений.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
    """
    import subprocess

    script = root / "bin" / "check_autonomy.py"
    if not script.exists():
        return ["нет bin/check_autonomy.py"]
    result = subprocess.run(
        [sys.executable, str(script), "--staged"],
        capture_output=True, text=True, encoding="utf-8", cwd=root,
        env=gate_env(),
    )
    if result.returncode == 0:
        return []
    lines = [line for line in (result.stdout or "").splitlines() if line.startswith("[FAIL]")]
    return lines or ["check_autonomy.py завершился с ошибкой"]


def gate_docs(root: Path) -> list[str]:
    """Числа в документации обязаны совпадать с файлами (F-DOC-1).

    В docs/CONTINUE.md стояло «NOT-CLAIMED.md — 29 записей» при 14 живых, и
    «45 решений» при 53 ADR. Гейт README сверяет число с CLAIMS.md, но не с
    файлом; здесь сверка идёт с самими реестрами.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
    """
    import io

    try:
        docs_main = load_gate_module(root, "bin/gate_docs.py").main
    except Exception as exc:  # noqa: BLE001
        return [f"проверка документов недоступна: {type(exc).__name__}: {exc}"]

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = docs_main(root)
    if code == 0:
        return []
    lines = [line.strip().lstrip("- ").strip() for line in buffer.getvalue().splitlines()
             if line.strip().startswith("- ")]
    return lines or ["расхождение чисел в документации"]


def gate_rust(root: Path) -> list[str]:
    """Rust-тесты ядра: артефакт должен быть свежее исходника (F-BUILD-1).

    Быстрый режим: Cargo на /mnt/c не замечает правок и переиспользует старый
    артефакт — тесты тогда исполняются над прежним кодом, и это ложное зелёное.
    Полный прогон в WSL — отдельно: python bin/gate_rust.py --rust (около 70 с,
    поэтому не в каждом прогоне гейтов).
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: N/A.
    """
    try:
        problems = load_gate_module(root, "bin/gate_rust.py").check_fresh(root)
    except Exception as exc:  # noqa: BLE001
        return [f"проверка Rust недоступна: {type(exc).__name__}: {exc}"]
    # Артефакта нет вовсе — это не дрейф, а «в этом окружении не собирали».
    # Дрейф (артефакт есть, но старше исходника) остаётся провалом в любом профиле.
    if problems and all("нет артефактов ядра" in p for p in problems):
        raise MissingData("нет core-rs/target/release: Rust-тесты в этом окружении не собирались")

    # F-0087: свежести мало. Бинарник мог быть собран из кода, где формат журнала ещё старый.
    try:
        binary_problems = load_gate_module(root, "bin/binary_version.py").problems
        problems += binary_problems(root, missing_data=MissingData)
    except MissingData as exc:
        # Артефакты ядра есть, а писателя журнала нет: сборка неполная.
        problems.append(str(exc))
    return problems

    # ADMIT-R1 (E-0129): дайджест политики вшит в бинарник тем же build.rs-мостом
    # (HS_POLICY_SHA256): бинарник, собранный не из этой политики, — отставание исполнителя.
    try:
        policy_problems = load_gate_module(root, "bin/policy_binary.py").problems
        problems += policy_problems(root, missing_data=MissingData)
    except MissingData as exc:
        problems.append(str(exc))
    return problems


def gate_policy_parity(root: Path) -> list[str]:
    """Политика: один источник, карточка не шире правил, provenance не устарел.

    Отдельный гейт, потому что до R8 `policy_sync.py` игнорировал `implied`-правила:
    сравнивал 14 из 19 и был зелёным, пока пять запретов не проверялись.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
    """
    result = subprocess.run(
        [sys.executable, str(root / "bin" / "check_policy_parity.py"), "--check"],
        cwd=str(root), capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=120, env=gate_env(),
    )
    if result.returncode == 0:
        return []
    lines = [line.strip() for line in (result.stdout or "").splitlines()
             if line.strip().startswith("[FAIL]")]
    return lines or [f"проверка политики завершилась с кодом {result.returncode}"]


def gate_policy_hygiene(root: Path) -> list[str]:
    """Гигиена политики (E-0115 POLICY-HYGIENE-R1): асимметрии политики учтены.

    Согласованность политики с production-поверхностью (call-сайты policy_allows
    вне assert-строк, диспетчер run_tool_g, KNOWN_TOOLS, реестр инструментов)
    не проверялась никем: 12 правил из 23 не запрашиваются production-кодом,
    net вне реестра, head вне диспетчера — RED @ db6f0ba задокументировал
    14 асимметрий с нулевым учётом (класс T-034 №1 — «дисциплина вместо
    прибора»). Каждая находка обязана иметь строку-легализацию {key, kind,
    reason, date} в lab/policy-hygiene.jsonl; каждая строка обязана
    соответствовать живой находке. Fail-closed в обе стороны: нелегализованная
    находка, устаревшая/битая/дублирующая строка, неизвестный kind, отсутствие
    манифеста/политики, пустая политика — провал.
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: FAIL.
    """
    try:
        mod = load_gate_module(root, "bin/policy_hygiene.py")
    except Exception as exc:  # noqa: BLE001
        return [f"аудит гигиены политики недоступен: {type(exc).__name__}: {exc}"]
    return mod.problems(root)


def gate_journal_typed(root: Path) -> list[str]:
    """Типизация журнала (E-0116 JOURNAL-TYPED-R1): асимметрии словарей типов учтены.

    Согласованность словарей типов событий с production-поверхностью не
    проверял никто: писатель core/*.py производит литералы kind без словаря
    (fail-open), потребитель-проекция bin/journal_event.py держит закрытый
    TYPES, не знающий 4 производимых типа (assistant/message, run/budget,
    run/flail, run/snapshot) и содержащий 7 вакансий, поле event хост-журнала
    v2 — произвольная строка, EVENT_TYPES реестра держит 3 неиспользуемых
    типа — RED @ ed4c4ad задокументировал 15 асимметрий с нулевым учётом
    (класс E-0115 — «дисциплина вместо прибора»). Каждая находка обязана
    иметь строку-легализацию {key, kind, reason, date} в
    lab/journal-typed.jsonl; каждая строка обязана соответствовать живой
    находке. Fail-closed в обе стороны: нелегализованная находка, устаревшая/
    битая/дублирующая строка, неизвестный kind, отсутствие манифеста или
    источников, пустые словари — провал.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
    """
    try:
        mod = load_gate_module(root, "bin/journal_typed.py")
    except Exception as exc:  # noqa: BLE001
        return [f"аудит типизации журнала недоступен: {type(exc).__name__}: {exc}"]
    return mod.problems(root)


def gate_bridge_policy(root: Path) -> list[str]:
    """Политика моста (E-0117 BRIDGE-POLICY-R1): копии адреса моста учтены.

    Политика сети разрешает ровно один адрес — net:10.0.2.2:8790, но
    сам адрес размножен копиями по production-дереву без прибора сверки
    (default-фолбэки core-rs/src/loopmod.rs и main.rs, константа
    bin/check_net_policy.py, фикстуры и черновики карточек), а restrict-гость
    10.0.2.15 упомянут в коде, но политикой не разрешён — RED @ 87baf40
    задокументировал 11 асимметрий с нулевым учётом (класс E-0115 —
    «дисциплина вместо прибора»). Каждая находка обязана иметь
    строку-легализацию {key, kind, reason, date} в lab/bridge-policy.jsonl;
    каждая строка обязана соответствовать живой находке. Fail-closed
    в обе стороны: нелегализованная находка, устаревшая/битая/
    дублирующая строка, неизвестный kind, отсутствие манифеста,
    policy.json или net-правил, пустая поверхность — провал.
    Область прибора (J-01/ADR-0063): domain: git; quantifier: ∀; empty: FAIL.
    """
    try:
        mod = load_gate_module(root, "bin/bridge_policy.py")
    except Exception as exc:  # noqa: BLE001
        return [f"аудит политики моста недоступен: {type(exc).__name__}: {exc}"]
    return mod.problems(root)


def gate_write_closure(root: Path) -> list[str]:
    """Замыкание записи (E-0118 WRITE-CLOSURE-R1): production-записи комнаты учтены.

    Замыкание инструментов измеряет closure_probe (E-0114 R2) — но только
    тела fn tool_<name>\\w* против объявленных замыканий реестра.
    Production-записи комнаты ВНЕ инструментных тел не измерял никто:
    журнал прогона (journal.rs open/append/quarantine), атомарный писатель
    печатей write_beneath, обрезка оборванного хвоста run_task_resume,
    инфраструктура main.rs (capabilities, export_journal,
    journal_durability, init_mode) и релей моста (relay.rs) — RED @
    e82c67a задокументировал 10 инфра-функций с нулевым учётом (класс
    E-0115 — «дисциплина вместо прибора»). Каждая находка обязана иметь
    строку-легализацию {key, kind, reason, date} в lab/write-closure.jsonl;
    каждая строка обязана соответствовать живой находке. Запись
    определяется маркерами closure_probe.WRITE_MARKERS (единственное
    определение); инструментные тела и тесты исключены. Fail-closed в обе
    стороны: нелегализованная находка, устаревшая/битая/дублирующая
    строка, неизвестный kind, отсутствие манифеста, core-rs/src или
    closure_probe, ноль маркеров на поверхности — провал.
    Область прибора (J-01/ADR-0063): domain: git; quantifier: ∀; empty: FAIL.
    """
    try:
        mod = load_gate_module(root, "bin/write_closure.py")
    except Exception as exc:  # noqa: BLE001
        return [f"аудит замыкания записи недоступен: {type(exc).__name__}: {exc}"]
    return mod.problems(root)


def gate_rule_genesis(root: Path) -> list[str]:
    """Генезис правил (E-0119 RULE-GENESIS-R1): происхождение стен и отказов учтено.

    Приборы фазы C сверяют стены с копиями, журнал с типами, адреса с
    политикой, записи с замыканиями — но генезис самой стены не
    измерял никто: 23 правила policy.json и 12 кодов отказа core-rs
    существуют без размеченного происхождения (recon 05.12:
    35 субъектов, разметка 0, класс E-0115 — «дисциплина вместо
    прибора»). Каждый субъект обязан иметь строку манифеста
    {key, subject: rule|code, genesis: reactive|constructive, origin,
    reason, date} в lab/rule-genesis.jsonl; реактивный исток обязан
    быть живым F-случаем корпуса отказов lab/failures (трассируется
    к конкретной F-XXXX — «стена из страха»), конструктивный —
    выведен из объявленной функции ячейки («граница из понимания»)
    и F-случаем быть не обязан. Fail-closed в обе стороны:
    нелегализованный субъект, устаревшая/битая/дублирующая строка,
    неизвестный subject/genesis, реактивный исток без живого
    F-случая, конструктивный с F-origin, отсутствие манифеста,
    policy.json, core-rs/src, write_closure (конвенции тест-регионов),
    0 правил или 0 кодов на поверхности — провал.
    Область прибора (J-01/ADR-0063): domain: git; quantifier: ∀; empty: FAIL.
    """
    try:
        mod = load_gate_module(root, "bin/rule_genesis.py")
    except Exception as exc:  # noqa: BLE001
        return [f"аудит генезиса правил недоступен: {type(exc).__name__}: {exc}"]
    return mod.problems(root)


def gate_requirements(root: Path) -> list[str]:
    """У каждого принятого требования есть инвариант или явное «не проверяется».
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: N/A.
    """
    import subprocess

    script = root / "bin" / "gate_requirements.py"
    if not script.exists():
        return ["нет bin/gate_requirements.py"]
    result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True,
                            encoding="utf-8", cwd=root, env=gate_env())
    if result.returncode == 0:
        return []
    return [line.strip(" -") for line in (result.stdout or "").splitlines()
            if line.strip().startswith("-")][:10] or ["гейт требований не прошёл"]


def gate_depths(root: Path) -> list[str]:
    """Карта глубин должна покрывать все решения: каждый ADR упомянут в depths.json.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
    """
    path = root / "depths.json"
    if not path.exists():
        return ["нет depths.json"]
    text = path.read_text(encoding="utf-8")
    adrs = sorted(p.stem.split("-")[1] for p in (root / "docs").glob("ADR-*.md"))
    problems = []
    for number in adrs:
        if "ADR-" + number not in text:
            problems.append(f"ADR-{number} не на карте глубин")
    return problems


def gate_capabilities(root: Path) -> list[str]:
    """Карта способностей не должна расходиться с кодом: иначе привязка проверяет вымысел.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
    """
    path = root / "capabilities.json"
    if not path.exists():
        return ["нет capabilities.json"]
    try:
        generator = load_gate_module(root, "bin/gen_capabilities.py")
        expected = generator.build(root)
    except Exception as exc:  # noqa: BLE001
        return [f"генератор способностей недоступен: {type(exc).__name__}: {exc}"]
    actual = json.loads(path.read_text(encoding="utf-8"))
    problems = []
    if expected["tools"] != actual.get("tools"):
        problems.append("список инструментов в capabilities.json расходится с кодом")
    if expected["workflow"] != actual.get("workflow"):
        problems.append("список шагов воркфлоу расходится с кодом")
    return problems


def gate_reviews(root: Path) -> list[str]:
    """Рецензии: поля на месте, вердикт из словаря, индекс не разошёлся с файлами.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: N/A.
    """
    try:
        collect = load_gate_module(root, "bin/build_reviews_index.py").collect
        entries, problems = collect(root)
    except Exception as exc:  # noqa: BLE001
        return [f"сборщик рецензий недоступен: {type(exc).__name__}: {exc}"]
    index_path = root / "lab" / "reviews" / "index.json"
    if not index_path.exists():
        problems.append("нет lab/reviews/index.json: пересобрать build_reviews_index.py")
        return problems
    index = json.loads(index_path.read_text(encoding="utf-8"))
    files = sorted(item.get("file") for item in entries)
    indexed = sorted(item.get("file") for item in index.get("entries", []))
    if files != indexed:
        problems.append("индекс рецензий расходится с файлами: пересобрать")
    return problems


def gate_prereg(root: Path) -> list[str]:
    """Пре-регистрация: обязательные поля на месте, закрытие — только с выводом.
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: N/A.
    """
    try:
        entries = load_gate_module(root, "bin/prereg.py").entries
        _items, problems = entries(root / "lab" / "prereg", root)
    except Exception as exc:  # noqa: BLE001
        return [f"проверка пре-регистраций недоступна: {type(exc).__name__}: {exc}"]
    return problems


def gate_lab(root: Path) -> list[str]:
    """Реестр программы: фаза, следующие гипотезы, связь экспериментов с отчётами и утверждениями.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
    """
    if not (root / "lab" / "registry.json").exists():
        return ["нет lab/registry.json"]
    try:
        laboratory = load_gate_module(root, "bin/lab.py")
        return laboratory.validate(laboratory.load(root), root)
    except Exception as exc:  # noqa: BLE001
        return [f"валидатор лаборатории недоступен: {type(exc).__name__}: {exc}"]


def cmd_supervise(args) -> int:
    """Очередь работ: status, check, run."""
    sys.path.insert(0, str(ROOT))
    from bin import supervise as supervise_mod

    argv = [args.action] + list(getattr(args, "extra", []) or [])
    return supervise_mod.main(argv)


def cmd_models(args) -> int:
    """Модели: список и проверка отклика."""
    sys.path.insert(0, str(ROOT))
    from bin import models as models_mod

    return models_mod.main([args.action] + list(getattr(args, "extra", []) or []))


def cmd_lab(args) -> int:
    """Стенд: где мы, что закрыто, что дальше (docs/CYCLE.md)."""
    sys.path.insert(0, str(ROOT))
    from bin import lab as lab_mod

    return lab_mod.main([args.action])


def gate_seals(root: Path) -> list[str]:
    """Печати: sidecar обязан сходиться с каноническим префиксом файла (fail-closed);
    ∀ (J-02): закрытый эксперимент обязан иметь печать (closed_unsealed красит),
    незапечатанный prereg — disposition {sealed-retro/open/withdrawn} в
    lab/prereg-coverage.json с кодом в NOT-CLAIMED; пустая область — MissingData.
    Область прибора (J-02/ADR-0063): domain: registry; quantifier: ∀; empty: N/A.
    """
    try:
        seal_mod = load_gate_module(root, "bin/seal.py")
    except Exception as exc:  # noqa: BLE001
        return [f"проверка печатей недоступна: {type(exc).__name__}"]
    problems = seal_mod.verify_all(root)
    coverage_fn = getattr(seal_mod, "coverage", None)
    if coverage_fn is None:
        # fail-closed: неполный seal.py — это красный гейт, а не краш прибора
        problems.append("seal.py: нет coverage(root) — гейт печатей неполон")
    else:
        problems += coverage_fn(root)
    return problems


def gate_absence(root: Path) -> list[str]:
    """Утверждение об отсутствии обязано иметь артефакт попыток проверки.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: N/A.
    """
    problems = []
    for line in (root / "CLAIMS.md").read_text(encoding="utf-8").splitlines():
        if not line.startswith("| C-"):
            continue
        cells = [cell.strip().strip("`").strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 5 or cells[2] != "absence":
            continue
        artifact = root / cells[4]
        if not artifact.exists():
            problems.append(f"{cells[0]}: артефакта попыток нет ({cells[4]})")
            continue
        text = artifact.read_text(encoding="utf-8", errors="replace")
        if not any(marker in text.lower() for marker in ("попыт", "attempt", "http", "код ответа")):
            problems.append(f"{cells[0]}: артефакт не похож на журнал попыток")
    return problems


def gate_compile(root: Path) -> list[str]:
    """Все скрипты bin/ и core/ должны компилироваться и не ссылаться на чужой чекаут.

    Синтаксис ломается незаметно, а абсолютный путь к своему каталогу ломает тише:
    код зелёный, но проверяет другой репозиторий (F-0092, F-0093).
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: FAIL.
    """
    problems = []
    for path in sorted(list((root / "bin").glob("*.py")) + list((root / "core").glob("*.py"))):
        try:
            compile(path.read_bytes(), str(path), "exec")
        except SyntaxError as exc:
            problems.append(f"{path.name}: {exc.msg}")
    try:
        abs_path_problems = load_gate_module(root, "bin/check_abs_paths.py").problems
        problems += abs_path_problems(root)
    except Exception as exc:  # noqa: BLE001
        problems.append(f"проверка абсолютных путей недоступна: {type(exc).__name__}: {exc}")
    return problems


def gate_vectors(root: Path) -> list[str]:
    """Замороженные векторы должны воспроизводиться: иначе контракт для Rust сломан.
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: N/A.
    """
    import hashlib

    canonical = load_gate_module(root, "bin/seal.py").canonical

    problems = []
    vectors = root / "tests" / "vectors"

    journal_path = vectors / "journal.json"
    if not journal_path.exists():
        problems.append("нет tests/vectors/journal.json")
    else:
        data = json.loads(journal_path.read_text(encoding="utf-8"))
        prev = ""
        for index, row in enumerate(data.get("chain", []), start=1):
            body = json.dumps({**row["event"], "prev": prev}, ensure_ascii=False,
                              sort_keys=True, separators=(",", ":"))
            digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
            if digest != row["hash"] or prev != row["prev"]:
                problems.append(f"journal: цепочка расходится на событии {index}")
                break
            prev = digest

    seal_path = vectors / "seal.json"
    if not seal_path.exists():
        problems.append("нет tests/vectors/seal.json")
    else:
        for case in json.loads(seal_path.read_text(encoding="utf-8")):
            if canonical(case["input"]) != case["canonical"]:
                problems.append(f"seal: канонизация разошлась ({case['name']})")
            digest = hashlib.sha256(canonical(case["input"]).encode("utf-8")).hexdigest()
            if digest != case["sha256"]:
                problems.append(f"seal: хеш разошёлся ({case['name']})")
    return problems


def gate_coverage(root: Path) -> list[str]:
    """Артефакт покрытия обязан совпадать с живым пересчётом по CLAIMS.md.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
    """
    artifact = root / "research" / "claims-coverage.json"
    claims = root / "CLAIMS.md"
    if not claims.exists():
        return ["нет CLAIMS.md"]
    if not artifact.exists():
        return ["нет research/claims-coverage.json"]
    stored = json.loads(artifact.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="hs-coverage-") as temporary:
        fresh_path = Path(temporary) / "claims-coverage.json"
        probe = subprocess.run([sys.executable, str(root / "bin" / "coverage.py"),
                                str(claims), "--out", str(fresh_path)],
                               cwd=str(root), capture_output=True, text=True, timeout=300,
                               encoding="utf-8", errors="replace", env=gate_env())
        if probe.returncode not in (0, 1) or not fresh_path.exists():
            return [f"пересчёт покрытия не удался: {probe.stderr.strip()[:80]}"]
        fresh = json.loads(fresh_path.read_text(encoding="utf-8"))
    problems = []
    # Дрейф-гейт: артефакт обязан совпадать с живым пересчётом. С ADR-0058 сверяем и строгие
    # поля (strict_coverage/weak_expects/descriptive_artifacts) — иначе прибор мог бы молча
    # уронить строгую меру, а anchored- headline остался бы зелёным. Это ужесточение, не порог.
    for field in ("total", "closed", "malformed", "verdict",
                  "strict_coverage", "weak_expects", "descriptive_artifacts"):
        if stored.get(field) != fresh.get(field):
            problems.append(f"покрытие: {field} {stored.get(field)!r} в артефакте против {fresh.get(field)!r} живьём")
    return problems


def gate_selfref(root: Path) -> list[str]:
    """Храповик самоссылочных утверждений: новых быть не может, старые обязаны убывать.
    Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: N/A.
    """
    return load_gate_module(root, "bin/selfref.py").problems(root)


def gate_bigfiles(root: Path) -> list[str]:
    """Отслеживаемые файлы больше 1 МБ: данные не должны попадать в репозиторий.

    Зачем: образ диска на 64 МБ попал в коммит и раздул историю (F-0023). Гейт смотрит только
    то, что реально в индексе, а не всё, что лежит в рабочем каталоге.
    Область прибора (J-01/ADR-0063): domain: git; quantifier: ∀; empty: N/A.
    """
    import subprocess
    limit = 1024 * 1024
    problems: list[str] = []
    try:
        listed = subprocess.run(["git", "ls-files", "-z"], cwd=str(root), capture_output=True,
                                text=True, encoding="utf-8", timeout=120)
    except Exception as exc:  # noqa: BLE001
        return [f"git ls-files недоступен: {type(exc).__name__}"]
    if listed.returncode != 0:
        return ["git ls-files вернул ошибку"]
    for name in listed.stdout.split("\0"):
        if not name:
            continue
        path = root / name
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size > limit:
            problems.append(f"{name}: {size} байт — больше {limit}")
    return problems


def gate_runs_index(root: Path) -> list[str]:
    """Индекс прогонов: у каждого журнала есть запись, у каждой записи — существующий критерий.
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: N/A.
    """
    import subprocess

    # Индексировать нечего, если журналов нет: runs/ не в git, а тесты кладут туда
    # свой мусор (test-*, как и в гейте журналов). «Нет журналов» — это N/A, а не развал.
    accept = root / "runs" / "accept"
    journals = list(accept.glob("*.bin")) if accept.exists() else []
    if not journals:
        raise MissingData("нет runs/accept/*.bin: журналов для индекса в клоне нет")
    script = root / "bin" / "runs_index.py"
    if not script.exists():
        return ["нет bin/runs_index.py"]
    result = subprocess.run([sys.executable, str(script), "--check"],
                            capture_output=True, text=True, encoding="utf-8", cwd=root,
                            env=gate_env())
    if result.returncode == 0:
        return []
    return [line.strip(" -") for line in (result.stdout or "").splitlines() if line.strip().startswith("-")][:10] \
        or ["индекс прогонов не сходится"]


def gate_allowlist(root: Path) -> list[str]:
    """Allowlist-манифест секретов (E-0104 ALLOWLIST-AUTOMATION-R1): слепой квадрант
    T-034 №1 перестаёт быть безусловным. Каждое подавленное allowlist-ом совпадение
    (tests/, lab/fixtures/, hn-корпус) обязано иметь строку-легализацию {path,
    pattern_id, reason, date} в lab/secrets-allowlist.jsonl; каждая строка обязана
    соответствовать живому подавлению. Fail-closed в обе стороны: нелегализованный
    секрет в tests/ краснит; устаревшая/битая/внезонная строка краснит; нет
    манифеста — провал. Зоны и паттерны — из SECRET_ALLOWLIST/SECRET_PATTERNS этого
    файла (единственный источник, без второй копии списка).
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: N/A
    (0 подавлений и пустой манифест печатаются явно как 0/0, не вакуумный PASS).
    """
    try:
        mod = load_gate_module(root, "bin/allowlist_audit.py")
    except Exception as exc:  # noqa: BLE001
        return [f"аудит allowlist недоступен: {type(exc).__name__}: {exc}"]
    return mod.problems(root)


def gate_domains(root: Path) -> list[str]:
    """Области приборов: у каждого гейта объявлены domain:/quantifier:/empty: (J-01, ADR-0063).

    Класс дефекта «область прибора ≠ область предмета»: прибор без объявленной области
    строит знаменатель из собственных следов и даёт вакуумный зелёный на пустой области.
    Знаменатель — gate_circuits() этого файла; дрейф research/instrument-domains.json
    против живого пересчёта красит. Область прибора: domain: fs; quantifier: ∀; empty: FAIL.
    """
    try:
        domains = load_gate_module(root, "bin/instrument_domains.py")
    except Exception as exc:  # noqa: BLE001
        return [f"проверка областей приборов недоступна: {type(exc).__name__}: {exc}"]
    return domains.problems(root)


def gate_admit(root: Path) -> list[str]:
    """Посредник как свойство кода (E-0129 ADMIT-R1): инструментальные входы loopmod
    идут через admit(), прямые вызовы std::fs/std::net/env вне зон красят, allow-места
    заперты baseline-потолком lab/tools/admit-allowlist.json. До среза допуск и
    исполнение жили в одном файле: обойти политику значило дописать вызов рядом.
    Прибор bin/admit_allowlist.py судит три слоя: маркеры компиляции (build.rs,
    clippy.toml, Cargo [lints], отсутствие pub-конструктора у Granted), allow-зоны
    с reason и храповик прямых вызовов. Данные — не код: рост потолка требует
    новой записи с reason, а не правки прибора.
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: FAIL.
    """
    try:
        mod = load_gate_module(root, "bin/admit_allowlist.py")
    except Exception as exc:  # noqa: BLE001
        return [f"прибор посредника недоступен: {type(exc).__name__}: {exc}"]
    return mod.problems(root)


def gate_callgraph(root: Path) -> list[str]:
    """Граф замыкания: инструментальные входы не достигают sink (E-0132 CALLGRAPH-R1).

    ADMIT-R1 запер посредник маркерами вызовов и храповиком allow-зон, но судил
    подстроки: обход через обёртку или трейт-метод в неавторизованном коде слепую
    зону не закрывал. Прибор tools/callgraph (ADR-0067) строит граф вызовов по
    syn-AST, берёт sink-набор из disallowed-methods core-rs/clippy.toml (данные,
    не код) и проверяет достижимость от 7 инструментальных входов loopmod до sink
    после удаления авторизованных функций (файловые и точечные allow с
    unsafe_code/disallowed_methods/disallowed_types). Гейт: живой прогон прибора
    (offline-first, при сетевой ошибке ретрай без --offline), вердикт PASS,
    7 корней, 0 нарушений и байт-в-байт совпадение свежего отчёта с закоммиченным
    research/outputs/callgraph-report.json (рэтчет детерминизма). Недоступность
    cargo — провал, а не N/A: свойство заявлено о дереве, «проверить нечем»
    не имеет права звучать зелёным.
    Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: FAIL.
    """
    try:
        mod = load_gate_module(root, "bin/callgraph_gate.py")
    except Exception as exc:  # noqa: BLE001
        return [f"прибор графа замыкания недоступен: {type(exc).__name__}: {exc}"]
    return mod.problems(root)


def gate_circuits() -> tuple[list[tuple[str, object]], list[tuple[str, object]]]:
    """Контуры гейтов: A — механизм, B — целостность репозитория.

    Два независимых контура (ресёрч: seL4 и Rust разделяют корректность механизма и
    целостность репозитория). Ошибка в README не должна выглядеть как провал механизма,
    а зелёный README — как подтверждение безопасности.

    Контур A — механизм: политика, посредник, журнал, опора, модели, компиляция.
    Контур B — целостность: ссылки, печати, README, формулировки, структура, индексы.

    Списки переиспользуются экзаменом recall (bin/gate_recall.py): он судит те же
    гейты по тем же именам. Дословность контуров — часть контракта: переименование
    гейта здесь молча ломает назначенных ловцов экзамена.
    """
    circuit_a = [("секреты", gate_secrets), ("критерии", gate_criteria), ("отказы", gate_failures),
                 ("политика", gate_policy_parity), ("гигиена политики", gate_policy_hygiene),
                 ("типизация журнала", gate_journal_typed),
                 ("политика моста", gate_bridge_policy),
                 ("замыкание записи", gate_write_closure),
                 ("посредник", gate_admit),
                 ("граф", gate_callgraph),
                 ("генезис правил", gate_rule_genesis),
                 ("модели", gate_models), ("утверждения-проверка", gate_claims_run),
                 ("самоссылка", gate_selfref), ("журналы", gate_journals),
                 ("автономия", gate_autonomy), ("способности", gate_capabilities),
                 ("компиляция", gate_compile), ("векторы", gate_vectors),
                 ("требования", gate_requirements), ("rust", gate_rust)]
    circuit_b = [("утверждения", gate_claims), ("ссылки", gate_links), ("аудит", gate_audit),
                 ("процедуры", gate_procs), ("формулировки", gate_wording),
                 ("README", gate_readme_numbers),
                 ("витрина", gate_readme_policy),
                 ("харнессы", gate_harnesses),
                 ("глубины", gate_depths), ("решения", gate_adoptions),
                 ("ядро утверждений", gate_core_claims), ("рецензии", gate_reviews),
                 ("пре-регистрация", gate_prereg), ("лаборатория", gate_lab),
                 ("allowlist", gate_allowlist),
                 ("печати", gate_seals), ("отсутствие", gate_absence),
                 ("покрытие", gate_coverage), ("большие файлы", gate_bigfiles),
                 ("индекс прогонов", gate_runs_index), ("документы", gate_docs),
                 ("живые числа", gate_live_numbers),
                 ("области приборов", gate_domains)]
    return circuit_a, circuit_b


def cmd_gates(args) -> int:
    """Все гейты. --circuit a — только механизм, b — только целостность репозитория."""
    root = Path(args.root).resolve()
    circuit_a, circuit_b = gate_circuits()
    which = getattr(args, "circuit", "all")
    if which == "a":
        checks = circuit_a
    elif which == "b":
        checks = circuit_b
    else:
        checks = circuit_a + circuit_b
    total = 0
    profile = getattr(args, "profile", "auto")
    skipped: list[tuple[str, str]] = []
    with no_bytecode():
        for name, fn in checks:
            try:
                problems = fn(root)
            except MissingData as exc:
                # Гейт не может быть оценён здесь: данных нет. Это не «ok» и не «FAIL».
                if profile == "full":
                    total += 1
                    print(f"[FAIL] {name}: 1 проблем")
                    print(f"   - {exc.reason} (профиль full: отсутствие данных считается провалом)")
                else:
                    skipped.append((name, exc.reason))
                    print(f"[N/A] {name}: {exc.reason}")
                continue
            total += len(problems)
            print(f"[{'ok' if not problems else 'FAIL'}] {name}: {len(problems)} проблем")
            for p in problems[:20]:
                print(f"   - {p}")
    # Mutation probes — отдельный явный self-test: bin/gate_probe.py. Обычный gates
    # не мутирует worktree через probes и не перезаписывает их report. --no-probes
    # сохранён как legacy flag; read-only критерий проверяет E-0087 отдельно.
    evaluated = len(checks) - len(skipped)
    tail = f"; N/A {len(skipped)} ({', '.join(name for name, _ in skipped)})" if skipped else ""
    print(f"\nпрофиль {profile}: оценено {evaluated} из {len(checks)} гейтов{tail}")
    if skipped and profile != "full":
        print("N/A — не «зелёный»: проверка не состоялась. Полный профиль: --profile full")
    return 0 if total == 0 else 1


# ---------------------------------------------------------------- tests / selftest

def cmd_tests(args) -> int:
    """Запустить единый manifest; неизвестный selection не превращается в пустой зелёный."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from bin.test_manifest import main as manifest_main

    command = ["--root", str(ROOT)]
    if args.manifest:
        command += ["--manifest", str(args.manifest)]
    command.append("--check" if args.check else "--list" if args.list else "--run")
    if args.python_only:
        command.append("--python-only")
    if args.rust_only:
        command.append("--rust-only")
    for suite_id in args.only:
        command += ["--only", suite_id]
    if args.timeout:
        command += ["--timeout", str(args.timeout)]
    return manifest_main(command)


def selftest_suite_message(result) -> str:
    """Summary для любого suite; bounded diagnostics только для failed suite.

    Граница совпадает с `test_manifest`: note и последние не более 30 строк уже
    сохранённого output. Успешный suite не печатает payload, verdict и rc не меняются.
    """
    message = result.summary()
    if result.na or result.ok:
        return message
    details: list[str] = []
    if result.note:
        details.append(f"   - {result.note}")
    tail = result.output.strip().splitlines()[-30:]
    details.extend(f"   | {line}" for line in tail)
    return "\n".join([message, *details])


def cmd_selftest(args) -> int:
    """Negative tests: a gate that cannot fail proves nothing."""
    results: list[tuple[bool | None, str]] = []
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)

        secret_file = tmpdir / "leak.md"
        secret_file.write_text('api_key = "sk-' + "a" * 24 + '"\n', encoding="utf-8")
        hits = gate_secrets(tmpdir)
        results.append((len(hits) == 1, f"детектор секретов ловит посаженный ключ (найдено {len(hits)})"))

        bad_claims = tmpdir / "CLAIMS.md"
        bad_claims.write_text("| C-9999 | это доказано | observation | | | |\n", encoding="utf-8")
        hits = gate_claims(tmpdir)
        results.append((len(hits) >= 1, f"линтер утверждений отбивает «доказано» без proof (найдено {len(hits)})"))

        (tmpdir / "a.md").write_text("[битая](nope.md)\n", encoding="utf-8")
        hits = [p for p in gate_links(tmpdir) if "nope.md" in p]
        results.append((len(hits) == 1, "проверка ссылок ловит битую"))

        # J-03: двусмысленная конвенция указателя красит всегда (∀), отсутствие
        # храповика — MissingData, а не вакуумный зелёный.
        (tmpdir / "bin").mkdir()
        shutil.copy2(ROOT / "bin" / "pointers.py", tmpdir / "bin" / "pointers.py")
        sub = tmpdir / "docs"
        sub.mkdir()
        (sub / "doc.md").write_text("см. `../notes.md`\n", encoding="utf-8")
        (tmpdir / "notes.md").write_text("цель\n", encoding="utf-8")
        hits = [p for p in gate_links(tmpdir) if "S_PATH_AMBIGUOUS" in p]
        results.append((len(hits) == 1, f"проверка указателей ловит docrel-двусмысленность (найдено {len(hits)})"))
        hits = [p for p in gate_links(tmpdir) if "MissingData" in p]
        results.append((len(hits) == 1, "проверка указателей требует храповик (MissingData при отсутствии)"))

    # Проба гейта правит настоящий файл и откатывает. Текстовый откат нормализует CRLF в LF
    # и меняет digest замороженного файла — возврат обязан быть байт-в-байт.
    with tempfile.TemporaryDirectory() as tmp4:
        sys.path.insert(0, str(ROOT))
        from bin.gate_probe import backup_exact, restore_exact

        original = b'{\r\n "closed": true\r\n}\r\n'
        probe_dir = Path(tmp4) / "prereg"
        probe_dir.mkdir()
        target = probe_dir / "P.json"
        target.write_bytes(original)
        backup = backup_exact(probe_dir)
        target.write_bytes(b'{"closed": false}\n')
        restore_exact(probe_dir, backup)
        results.append((target.read_bytes() == original, "проба гейта возвращает точные байты каталога (CRLF)"))

        single = Path(tmp4) / "one.json"
        single.write_bytes(original)
        backup = backup_exact(single)
        single.write_bytes(b'{"x": 1}\n')
        restore_exact(single, backup)
        results.append((single.read_bytes() == original, "проба гейта возвращает точные байты файла (CRLF)"))

    old = os.environ.get("DSH_CLI")
    os.environ["DSH_CLI"] = str(ROOT / "definitely-not-here.cmd")
    try:
        results.append((cli_path() is None, "CLI-резолвер отбивает несуществующий путь"))
    finally:
        if old is None:
            os.environ.pop("DSH_CLI", None)
        else:
            os.environ["DSH_CLI"] = old

    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from bin.test_manifest import load_manifest, result_counts, run_manifest, validate_manifest

    manifest = load_manifest(ROOT / "tests" / "test-manifest.json")
    manifest_problems = validate_manifest(ROOT, manifest)
    if manifest_problems:
        results.append((False, "test manifest: " + "; ".join(manifest_problems[:3])))
    else:
        _skip = set(getattr(args, "skip", None) or [])
        # L-05: skipped suite исчезают из suite_results (only= их не выбирает),
        # поэтому честная N/A-строка печатается из списка skip до run_manifest.
        for _sid in sorted(_skip):
            results.append((None, f"{_sid}: known-residual, исключён из блокирующего selftest (non-blocking шаг CI)"))
        suite_results, problems = run_manifest(ROOT, manifest, python=True, rust=False,
                                               only=[e["id"] for e in manifest.get("python", []) if e["id"] not in _skip] or None)
        if problems:
            results.append((False, "test manifest: " + "; ".join(problems)))
        else:
            executed, _failed, _na = result_counts(suite_results)
            if executed == 0:
                results.append((False, "test manifest: ни один suite не выполнен (N/A не PASS)"))
            for result in suite_results:
                verdict = None if result.na else result.ok
                results.append((verdict, f"{result.id}: {selftest_suite_message(result)}"))

    with tempfile.TemporaryDirectory() as tmp3:
        docs = Path(tmp3) / "docs"
        docs.mkdir(parents=True)
        (docs / "CRITERIA.md").write_text("| K9 | нечто | неизвестно | | |\n", encoding="utf-8")
        # Root-aware validator.loader читает и код, и данные из переданного root.
        # В synthetic fixture поэтому нужен код критерия, а не только CRITERIA.md.
        criteria_code = Path(tmp3) / "core" / "criteria.py"
        criteria_code.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "core" / "criteria.py", criteria_code)
        issues = gate_criteria(Path(tmp3))
        results.append((len(issues) >= 1, f"реестр критериев отбивает строку без способа установления ({len(issues)} замечаний)"))

    for ok, msg in results:
        label = "N/A" if ok is None else ("ok" if ok else "FAIL")
        print(f"[{label}] {msg}")
    return 0 if all(ok is not False for ok, _ in results) else 1


# ---------------------------------------------------------------- main

def cmd_selfaudit(args) -> int:
    """Повторяемый аудит: факты + долги, вычисляемые каждый запуск (bin/audit.py)."""
    import subprocess

    root = Path(__file__).resolve().parents[1]
    command = [sys.executable, str(root / "bin" / "audit.py")]
    if getattr(args, "strict", False):
        command.append("--strict")
    return subprocess.run(command, cwd=root).returncode


MIN_PYTHON = (3, 12)


def python_version_refusal(version: tuple[int, ...] = sys.version_info) -> str | None:
    """PYTHON_TOO_OLD: минимальный Python прибора — 3.12: гейт-модули используют
    PEP 701 (f-строки с backslash, bin/verify_repo.py), на 3.11 и старше загрузка
    гейт-модуля падает SyntaxError до всякой сводки. Отказ поимённый и fail-closed:
    прибор не падает синтаксисом, а называет код отказа. Код host-only: порог
    интерпретатора хоста, вне словаря отказов tool-card (контракт карточек замкнут
    provenance.schema_digest; срез №21 README-TRUTH-R1, разведка 3330/3332)."""
    if tuple(version[:2]) >= MIN_PYTHON:
        return None
    return (
        f"PYTHON_TOO_OLD: прибору нужен Python >= {MIN_PYTHON[0]}.{MIN_PYTHON[1]} "
        f"(CI гоняет 3.13); этот интерпретатор {version[0]}.{version[1]} — гейт-модули "
        "используют PEP 701 (f-строки с backslash). "
        "Код host-only (порог хоста, вне словаря tool-card): "
        "поднять Python до 3.12 или новее и повторить запуск"
    )


def cmd_chain(args) -> int:
    """K9: проверка композиции (checker)."""
    import subprocess, sys
    from pathlib import Path
    script = ROOT / "bin" / "check_chain.py"
    proc = subprocess.run([sys.executable, str(script), "--input", args.input],
                          cwd=str(ROOT), capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    print(proc.stdout.strip())
    return proc.returncode


def main(argv: list[str]) -> int:
    version_refusal = python_version_refusal()
    if version_refusal:
        print(version_refusal, file=sys.stderr)
        return 1
    ap = argparse.ArgumentParser(prog="hs", description="прибор харнесса")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("facts", help="факты среды")
    p.add_argument("--md", action="store_true", help="вывод таблицей markdown")
    p.set_defaults(func=cmd_facts)

    p = sub.add_parser("doctor", help="проверка среды")
    p.add_argument("--home", help="свой DSH_HOME")
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("run", help="один прогон задачи через dsh headless")
    p.add_argument("task")
    p.add_argument("--profile", default="headless")
    p.add_argument("--timeout", type=int, default=900)
    p.add_argument("--home")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("bench", help="холодный старт без вызова модели")
    p.add_argument("-n", type=int, default=3)
    p.add_argument("--home")
    p.set_defaults(func=cmd_bench)

    sub.add_parser("audit", help="заметки аудита: находки и мнения").set_defaults(func=cmd_audit)

    p = sub.add_parser("selfaudit", help="повторяемый аудит: факты и долги")
    p.add_argument("--strict", action="store_true", help="exit 1 при FAIL")
    p.set_defaults(func=cmd_selfaudit)
    sub.add_parser("failures", help="корпус отказов процесса").set_defaults(func=cmd_failures)

    p = sub.add_parser("request", help="проверить разбор запроса")
    p.add_argument("file", nargs="?")
    p.add_argument("--corpus", action="store_true", help="проверить корпус регрессии")
    p.set_defaults(func=cmd_request)

    p = sub.add_parser("execute", help="прогон своим циклом (mock) с отчётом")
    p.add_argument("task")
    p.add_argument("--steps", type=int, default=8)
    p.set_defaults(func=cmd_execute)

    p = sub.add_parser("repeats", help="кандидаты в процедуры по журналам")
    p.add_argument("--sessions", action="store_true", help="сканировать сессии DSH (медленно)")
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--top", type=int, default=15)
    p.add_argument("--min-single", type=int, default=3)
    p.add_argument("--min-pair", type=int, default=5)
    p.set_defaults(func=cmd_repeats)

    p = sub.add_parser("reply", help="какой тип ответа нужен задаче")
    p.add_argument("task")
    p.set_defaults(func=cmd_reply)

    p = sub.add_parser("route", help="разложить задачу по классам и инструментам")
    p.add_argument("task")
    p.add_argument("--top", type=int, default=3)
    p.set_defaults(func=cmd_route)

    p = sub.add_parser("learn", help="записать результат и предложить новые классы")
    p.add_argument("--task")
    p.add_argument("--tool")
    p.add_argument("--class", dest="cls")
    p.add_argument("--fail", action="store_true")
    p.add_argument("--propose", action="store_true")
    p.add_argument("--min-support", type=int, default=3)
    p.set_defaults(func=cmd_learn)

    p = sub.add_parser("spread", help="перенос инструментов между классами задач")
    p.add_argument("--min-advantage", type=float, default=0.2)
    p.add_argument("--min-similarity", type=float, default=0.5)
    p.set_defaults(func=cmd_spread)

    sub.add_parser("procs", help="реестр процедур").set_defaults(func=cmd_procs)

    p = sub.add_parser("py", help="запустить Python проекта (venv + UTF-8)")
    p.add_argument("target", nargs="?")
    p.add_argument("args", nargs="*")
    p.add_argument("--code", help="код вместо файла")
    p.add_argument("--cwd")
    p.set_defaults(func=cmd_py)

    p = sub.add_parser("browser", help="поиск через живой Chrome по CDP (обход капчи)")
    p.add_argument("query")
    p.add_argument("--engine", default="ddg", choices=["ddg", "google", "startpage", "bing"])
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--ensure", action="store_true", help="поднять Chrome с CDP, если порт закрыт")
    p.add_argument("--run")
    p.set_defaults(func=cmd_browser)


    p = sub.add_parser("supervise", help="очередь работ: status | check | run [id]")
    p.add_argument("action", nargs="?", default="status", choices=["status", "check", "run"])
    p.add_argument("extra", nargs="*")
    p.set_defaults(func=cmd_supervise)

    p = sub.add_parser("models", help="модели: list | ping")
    p.add_argument("action", nargs="?", default="list", choices=["list", "ping"])
    p.add_argument("extra", nargs="*")
    p.set_defaults(func=cmd_models)

    p = sub.add_parser("lab", help="научный цикл: статус программы и валидация реестра")
    p.add_argument("action", nargs="?", default="status", choices=["status", "validate"])
    p.set_defaults(func=cmd_lab)

    p = sub.add_parser("verify-journal", help="проверить цепочку журналов")
    p.add_argument("paths", nargs="*")
    p.set_defaults(func=cmd_verify_journal)

    p = sub.add_parser("fetch", help="забрать URL: лимит байтов, классификация, журнал")
    p.add_argument("url")
    p.add_argument("--max-bytes", type=int, default=200_000)
    p.add_argument("--timeout", type=int, default=20)
    p.add_argument("--proxy")
    p.add_argument("--run")
    p.add_argument("--task")
    p.set_defaults(func=cmd_fetch)

    p = sub.add_parser("live", help="живой прогон: модель, инструмент, журнал, отчёт")
    p.add_argument("task")
    p.add_argument("--base", default="https://opencode.ai/inference/go/openai/v1")
    p.add_argument("--model", default="deepseek-v4.1-flash")
    p.add_argument("--key-env", default="OPENCODE_GO_API_KEY")
    p.add_argument("--session", default="herness-live")
    p.add_argument("--steps", type=int, default=6)
    p.add_argument("--max-tokens", type=int, default=8000)
    p.add_argument("--no-tools", action="store_true", help="L0: отвечать без инструментов")
    p.add_argument("--auto", action="store_true", help="выбрать модель и режим по классу задачи")
    p.add_argument("--force", action="store_true", help="выполнить даже при отказе харнесса")
    p.add_argument("--dry-run", action="store_true", help="только решение, без вызова модели")
    p.add_argument("--cwd")
    p.set_defaults(func=cmd_live)

    p = sub.add_parser("record", help="записать событие в журнал прогона")
    p.add_argument("--run", required=True)
    p.add_argument("--type", default="note")
    p.add_argument("--payload")
    p.add_argument("--artifact")
    p.add_argument("--call-id", default="cli")
    p.add_argument("--preview")
    p.set_defaults(func=cmd_record)

    p = sub.add_parser("budget", help="потрачено в прогоне: шаги, время, объём")
    p.add_argument("--run", required=True)
    p.set_defaults(func=cmd_budget)

    p = sub.add_parser("step", help="выполнить команду и записать её в журнал")
    p.add_argument("--run", required=True)
    p.add_argument("command", nargs="?", help="команда (позиционно, без флагов)")
    p.add_argument("--task")
    p.add_argument("--cwd")
    p.add_argument("--start", action="store_true", help="открыть прогон этим шагом")
    p.add_argument("--max-steps", type=int, default=0, help="потолок шагов в прогоне")
    p.add_argument("--max-seconds", type=float, default=0, help="потолок времени прогона")
    p.add_argument("--max-bytes", type=int, default=0, help="потолок объёма артефактов")
    p.set_defaults(func=cmd_step)

    p = sub.add_parser("report", help="собрать report.md из журнала")
    p.add_argument("--run", required=True)
    p.add_argument("--task", required=True)
    p.add_argument("--boundary", nargs="*")
    p.add_argument("--claim", nargs="*")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("plan", help="раскладка запроса на типы и уровень")
    p.add_argument("request", nargs="?")
    p.add_argument("--stats", action="store_true", help="точность распознавания на журналах")
    p.add_argument("--compare", action="store_true", help="насколько правила отличаются от всегда-L1")
    p.add_argument("--limit", type=int, default=100)
    p.set_defaults(func=cmd_plan)

    p = sub.add_parser("ping", help="живая проверка провайдера")
    p.add_argument("--base", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--key-env", default="OPENCODE_API_KEY")
    p.add_argument("--no-stream", action="store_true")
    p.add_argument("--session", help="id разговора для x-opencode-session")
    p.set_defaults(func=cmd_ping)

    p = sub.add_parser("gates", help="секреты, утверждения, ссылки")
    p.add_argument("--root", default=str(ROOT))
    p.add_argument("--no-probes", action="store_true",
                   help="legacy-совместимость: пробы гейтов всегда запускаются отдельно")
    p.add_argument("--circuit", choices=["a", "b", "all"], default="all",
                   help="a — механизм, b — целостность репозитория, all — оба")
    p.add_argument("--profile", choices=["auto", "full"], default="auto",
                   help="auto — гейты без данных на этой машине печатаются как N/A (для чистого клона и CI); "
                        "full — отсутствие данных считается провалом (перед выпуском)")
    p.set_defaults(func=cmd_gates)

    p = sub.add_parser("refs", help="справочник: репозитории и внешние источники")
    p.add_argument("action", choices=["sync", "search", "list", "add", "watch"])
    p.add_argument("query", nargs="?")
    p.add_argument("-k", type=int, default=8)
    p.add_argument("--repo", nargs="*", help="только эти источники")
    p.set_defaults(func=cmd_refs)

    sub.add_parser("criteria", help="реестр критериев и их статусов").set_defaults(func=cmd_criteria)
    sub.add_parser("tools", help="инвентарь тулчейнов: размеры, версии, поломки").set_defaults(func=cmd_tools)

    p = sub.add_parser("tests", help="единый manifest тестов с ненулевыми счётчиками")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="только проверить покрытие manifest")
    mode.add_argument("--list", action="store_true", help="напечатать suites")
    surface = p.add_mutually_exclusive_group()
    surface.add_argument("--python-only", action="store_true")
    surface.add_argument("--rust-only", action="store_true")
    p.add_argument("--only", action="append", default=[], metavar="ID")
    p.add_argument("--manifest")
    p.add_argument("--timeout", type=int, default=900)
    p.set_defaults(func=cmd_tests)

    p = sub.add_parser("chain", help="K9: проверка композиции (checker)")
    p.add_argument("--input", "-i", required=True)
    p.set_defaults(func=cmd_chain)

    p = sub.add_parser("selftest", help="негативные тесты инструмента")
    p.add_argument("--skip", action="append", default=[], metavar="ID",
                   help="suite id, исключённый из блокирующего прогона (known-residual, прогоняется отдельным non-blocking шагом CI)")
    p.set_defaults(func=cmd_selftest)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
















