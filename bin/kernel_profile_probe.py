"""Прибор профиля ядра E-0154 KERNEL-PROFILE-R1 (№80, S, P0, блок М, волна 0).

Объявленный профиль интерфейса ядра — lab/kernel_profile.json — извлекается из
СУЩЕСТВУЮЩИХ артефактов (код core-rs/src, конфиги core-rs/kernel, стены
bin/kernel_audit.py WALLS), БЕЗ загрузки VM. Прибор сверяет ЖИВОЙ код и конфиги
с объявленным профилем В ОБЕ СТОРОНЫ: syscall в коде вне профиля — RED
(негатив: подложенный лишний syscall, 1/1, P-K4 блокирующий), источник профиля
без подтверждения в коде — RED, стена потеряна/лишняя — RED, стена исчезла из
эталонного конфига (не NOT_OPTIONS) — RED, механизм матрицы без вердикта — RED.
docs/KERNEL-SWAP.md ГЕНЕРИРУЕТСЯ прибором (--docs) и сверяется байт-в-байт
(--check): ручная правка = дрейф RED. Матрица печатает «X из Y стен непереносимы
нативно» (вердикты — авторские по B19, прибор проверяет полноту, не семантику).

Область прибора (J-01/ADR-0063): domain: code+profile+docs; quantifier: ∀;
empty: FAIL (пустой профиль — провал, не N/A). Fail-closed: битая JSON —
красный; N/A (rc=2 «N/A, не зелёный» с причиной) — ТОЛЬКО отсутствие исходников
core-rs/src или конфигов core-rs/kernel (нет предмета); N/A ≠ PASS.

Граница (честная): соответствие ЖИВОГО гостя объявленному профилю — допущение
A-0002 реестра E-0153, этот срез его НЕ закрывает (VM не загружается, P-K1 —
об извлечении из артефактов); ступень «ядро» = assumed (A-0004), вывод ядра не
заявляется. Заменяемость ядра — В КЛАССЕ ядер, сохраняющих профиль (P-K3);
вне класса — новое доказательство (№74), не сборка.

--check [--root PATH]: профиль валиден, обе стороны алфавита, стены <->
kernel_audit.WALLS, эталонный конфиг, MODULES, матрица, docs-сверка.
--docs [--root PATH]: перезаписывает docs/KERNEL-SWAP.md — единственная
пишущая команда прибора.
--self-test: 10 кейсов на tmp-песочнице (1 положительный с повтором
байт-в-байт + 9 мутантов), rc=0 только при 10/10.

Прибор ничего не скачивает и не пишет в дерево вне --docs.
Запуск: python3 bin/kernel_profile_probe.py --check (чистый Python).
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE_REL = Path("lab/kernel_profile.json")
CODE_REL = Path("core-rs/src")
KERNEL_REL = Path("core-rs/kernel")
DOCS_REL = Path("docs/KERNEL-SWAP.md")

# Известные libc-обёртки системных вызовов: если код вызывает одну из них и
# место вызова не покрыто профилем — RED «syscall в коде вне профиля».
KNOWN_SYSCALL_WRAPPERS = frozenset("""
accept accept4 access acct bpf brk capget capset chdir chmod chown chroot
clock_gettime clock_nanosleep clone close connect delete_module dup dup2 dup3
epoll_create epoll_create1 epoll_ctl epoll_pwait epoll_wait eventfd execve
execveat exit faccessat fchdir fchmod fchown fcntl fdatasync flock fork forkpty
fstat fstatat fsync ftruncate getcwd getdents getdents64 getegid geteuid getgid
getgroups getpeername getpgid getpgrp getpid getppid getrandom getrlimit
getrusage getsid getsockname getsockopt gettid getuid getxattr init_module
inotify_init ioctl ioperm iopl kexec_file_load kexec_load kill lchown lgetxattr
link listen llistxattr lock lseek lsetxattr lstat madvise memfd_create mkdir
mmap mount mprotect munmap name_to_handle_at nanosleep open openat open_by_handle_at
pipe pipe2 poll ppoll prctl pread pread64 prlimit64 ptrace pwrite pwrite64
quotactl read readlink readlinkat readv reboot recv recvfrom recvmmsg rename
renameat rmdir send sendmmsg sendmsg sendto setdomainname setgid setgroups
sethostname setitimer setns setpgid setpriority setregid setresgid setresuid
setreuid setrlimit setsid setsockopt setuid setxattr shutdown sigaction
signalfd socket socketpair splice swapoff swapon symlink symlinkat sync
sync_file_range syncfs tee tgkill timerfd_create timer_create timer_settime
tkill truncate umask umount umount2 uname unlink unlinkat unshare utimensat
vfork vmsplice wait3 wait4 waitid waitpid write writev
""".split())

CALL_RE = re.compile(r"libc::([a-z_0-9]+)\(")
LIBC_SYS_RE = re.compile(r"libc::(SYS_[a-z0-9_]+)")
CUSTOM_SYS_RE = re.compile(r"\b(SYS_[A-Z][A-Z0-9_]{2,})\b")


def _load_kernel_audit():
    """kernel_audit.py — источник истины стен (WALLS, NOT_OPTIONS, audit)."""
    path = Path(__file__).resolve().parent / "kernel_audit.py"
    spec = importlib.util.spec_from_file_location("kernel_audit", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_profile(root: Path) -> tuple[dict | None, list[str]]:
    """Профиль: (данные, проблемы). Отсутствие — RED fail-closed, не N/A."""
    path = root / PROFILE_REL
    if not path.is_file():
        return None, [f"нет профиля {PROFILE_REL} (fail-closed, не N/A)"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return None, [f"профиль {PROFILE_REL}: битая JSON ({exc})"]
    if not isinstance(data, dict) or data.get("schema") != 1:
        return None, [f"профиль {PROFILE_REL}: schema 1 обязательна"]
    return data, []


def _line(root: Path, rel: str) -> tuple[str | None, str]:
    """Строка кода по «file:line»; (текст, проблема)."""
    if ":" not in rel:
        return None, f"источник «{rel}»: не формат file:line"
    name, _, num = rel.rpartition(":")
    path = root / CODE_REL / name
    if not path.is_file():
        return None, f"источник «{rel}»: файла {name} нет в {CODE_REL}"
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    try:
        idx = int(num)
    except ValueError:
        return None, f"источник «{rel}»: строка не число"
    if idx < 1 or idx > len(lines):
        return None, f"источник «{rel}»: строки {num} нет в файле ({len(lines)} строк)"
    return lines[idx - 1], ""


def verify_call_sites(root: Path, profile: dict, problems: list[str]) -> int:
    """Сторона А: каждый call_site подтверждён (файл, строка, токен)."""
    syscalls = profile.get("syscalls")
    if not isinstance(syscalls, list) or not syscalls:
        problems.append("профиль пуст: syscall-алфавит отсутствует — FAIL (empty: FAIL, не N/A)")
        return 0
    names = [row.get("name") for row in syscalls if isinstance(row, dict)]
    if len(names) != len(syscalls) or any(not n for n in names):
        problems.append("syscalls: каждая запись обязана иметь непустое имя")
    if len(set(names)) != len(names):
        problems.append(f"syscalls: дубли имён: {sorted(n for n in names if names.count(n) > 1)}")
    if names != sorted(names):
        problems.append("syscalls: имена не сортированы (дисциплина профиля)")
    total = 0
    for row in syscalls:
        if not isinstance(row, dict):
            continue
        sites = row.get("call_sites")
        if not isinstance(sites, list) or not sites:
            problems.append(f"syscall {row.get('name')}: нет call_sites (источников)")
            continue
        for site in sites:
            total += 1
            if not isinstance(site, dict) or not site.get("loc") or not site.get("token"):
                problems.append(f"syscall {row.get('name')}: call_site без loc/token")
                continue
            text, problem = _line(root, site["loc"])
            if problem:
                problems.append(f"syscall {row.get('name')}: {problem}")
            elif site["token"] not in text:
                problems.append(f"syscall {row.get('name')}: {site['loc']} не содержит "
                                f"токен «{site['token']}» — источник без подтверждения")
    return total


def scan_code(root: Path, profile: dict, problems: list[str]) -> None:
    """Сторона Б: скан живого кода; каждая находка покрыта профилем, иначе RED."""
    covered: set[tuple[str, int]] = set()
    for row in profile.get("syscalls") or []:
        if not isinstance(row, dict):
            continue
        for site in row.get("call_sites") or []:
            if isinstance(site, dict) and site.get("loc") and ":" in site["loc"]:
                name, _, num = site["loc"].rpartition(":")
                try:
                    covered.add((name, int(num)))
                except ValueError:
                    pass
    code_dir = root / CODE_REL
    for path in sorted(code_dir.glob("*.rs")):
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        for idx, line in enumerate(lines, 1):
            for match in CALL_RE.finditer(line):
                name = match.group(1)
                if name == "syscall":
                    if (path.name, idx) not in covered:
                        problems.append(f"прямой libc::syscall в коде вне профиля "
                                        f"({path.name}:{idx}) — RED")
                elif name in KNOWN_SYSCALL_WRAPPERS:
                    if (path.name, idx) not in covered:
                        problems.append(f"syscall {name} в коде вне профиля "
                                        f"({path.name}:{idx}) — RED")
            for match in LIBC_SYS_RE.finditer(line):
                if (path.name, idx) not in covered:
                    problems.append(f"константа {match.group(1)} в коде вне профиля "
                                    f"({path.name}:{idx}) — RED")
            for match in CUSTOM_SYS_RE.finditer(line):
                if (path.name, idx) not in covered:
                    problems.append(f"прямая константа {match.group(1)} в коде вне "
                                    f"профиля ({path.name}:{idx}) — RED")


def verify_flags_and_ns(root: Path, profile: dict, problems: list[str]) -> None:
    """Флаги openat2 и namespaces: источник существует и содержит константу."""
    for section, label in (("openat2_flags", "флаг openat2"), ("namespaces", "namespace")):
        rows = profile.get(section)
        if not isinstance(rows, list) or not rows:
            problems.append(f"{section}: секция обязательна (пустая — RED)")
            continue
        names = [r.get("name") for r in rows if isinstance(r, dict)]
        if names != sorted(names):
            problems.append(f"{section}: имена не сортированы")
        for row in rows:
            if not isinstance(row, dict) or not row.get("name"):
                problems.append(f"{section}: запись без имени")
                continue
            sources = row.get("sources")
            if not isinstance(sources, list) or not sources:
                problems.append(f"{label} {row['name']}: нет источников")
                continue
            for loc in sources:
                text, problem = _line(root, loc)
                if problem:
                    problems.append(f"{label} {row['name']}: {problem}")
                elif f"libc::{row['name']}" not in text:
                    problems.append(f"{label} {row['name']}: {loc} не содержит "
                                   f"libc::{row['name']}")
    flt = profile.get("socket_filter")
    if not isinstance(flt, dict) or not flt.get("file") or not flt.get("rule") \
            or not isinstance(flt.get("sources"), list) or not flt["sources"]:
        problems.append("socket_filter: секция (file/rule/sources) обязательна")
    else:
        for loc in flt["sources"]:
            text, problem = _line(root, loc)
            if problem:
                problems.append(f"socket_filter: {problem}")
            elif "SYS_socket" not in text:
                problems.append(f"socket_filter: {loc} не содержит SYS_socket")


def verify_walls(root: Path, profile: dict, ka, problems: list[str]) -> None:
    """Стены: профиль <-> kernel_audit.WALLS (обе стороны) + эталонный конфиг."""
    walls = profile.get("walls")
    if not isinstance(walls, list) or not walls:
        problems.append("walls: секция стен обязательна (пустая — RED)")
        return
    truth = {name: expected for name, expected, _ in ka.WALLS}
    declared: dict[str, str] = {}
    for row in walls:
        if not isinstance(row, dict) or not row.get("name"):
            problems.append("walls: запись без имени")
            continue
        declared[row["name"]] = row.get("expected", "")
    for name in sorted(set(truth) - set(declared)):
        problems.append(f"стена {name} потеряна из профиля (есть в kernel_audit.WALLS) — RED")
    for name in sorted(set(declared) - set(truth)):
        problems.append(f"лишняя стена {name} в профиле (нет в kernel_audit.WALLS) — RED")
    for name in sorted(set(truth) & set(declared)):
        if declared[name] != truth[name]:
            problems.append(f"стена {name}: ожидание {declared[name]!r} != kernel_audit {truth[name]!r}")
    configs = profile.get("configs")
    if not isinstance(configs, list) or not configs:
        problems.append("configs: список конфигов обязателен")
        return
    for name in configs:
        if not (root / KERNEL_REL / name).is_file():
            problems.append(f"конфиг {name} не существует")
    ref = profile.get("reference_config")
    if ref not in configs:
        problems.append(f"reference_config {ref!r} отсутствует в configs")
        return
    ref_path = root / KERNEL_REL / ref
    if not ref_path.is_file():
        return
    values = ka.read_config(ref_path)
    for name, expected, _ in ka.WALLS:
        actual = values.get(name)
        if actual == expected:
            continue
        if name in ka.NOT_OPTIONS:
            continue
        problems.append(f"стена {name} в эталонном конфиге {ref}: "
                        f"{actual or 'нет'} (ожидалось {expected}) — RED")
    for name in configs:
        path = root / KERNEL_REL / name
        if path.is_file():
            vals = ka.read_config(path)
            if vals.get("MODULES") == "y":
                problems.append(f"конфиг {name}: CONFIG_MODULES=y — модули есть, "
                                 f"профиль без модулей нарушен — RED")


def verify_matrix(profile: dict, problems: list[str]) -> tuple[int, int]:
    """Матрица: каждый механизм имеет вердикт; (механизмов, непереносимых)."""
    rows = profile.get("swap_matrix")
    if not isinstance(rows, list) or not rows:
        problems.append("swap_matrix: секция матрицы обязательна (пустая — RED)")
        return 0, 0
    nonportable = 0
    for row in rows:
        if not isinstance(row, dict):
            problems.append("swap_matrix: запись не объект")
            continue
        for field in ("mechanism", "native", "guest", "replacement"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                problems.append(f"матрица: механизм без вердикта — поле {field} "
                                f"пусто ({row.get('mechanism') or 'без имени'}) — RED")
        if row.get("native") not in ("да", "нет"):
            problems.append(f"матрица: native {row.get('native')!r} не «да/нет» "
                            f"({row.get('mechanism')}) — RED")
        elif row["native"] == "нет":
            nonportable += 1
    return len(rows), nonportable


def generate_docs(profile: dict, ka) -> str:
    """Детерминированный текст docs/KERNEL-SWAP.md (без дат и живых чисел среды)."""
    calls = sum(len(r.get("call_sites") or []) for r in profile.get("syscalls") or [])
    rows, nonportable = verify_matrix(profile, [])
    flags = ", ".join(r["name"] for r in profile.get("openat2_flags") or [])
    ns = ", ".join(r["name"] for r in profile.get("namespaces") or [])
    not_opts = ", ".join(sorted(ka.NOT_OPTIONS))
    out: list[str] = []
    out.append("# KERNEL-SWAP — переносимость стен на seL4-native (генерируется прибором)")
    out.append("")
    out.append("Файл генерируется: `python3 bin/kernel_profile_probe.py --docs`.")
    out.append("Ручная правка красит `--check` (дрейф RED). Профиль `lab/kernel_profile.json` —")
    out.append("данные среза №80; обновляется в том же срезе, что и алфавит/стены.")
    out.append("")
    out.append("## Формулировка заменяемости (уточнение четвёртого аудита 08.12, P-K3)")
    out.append("")
    out.append("Ядро заменяемо В КЛАССЕ ядер, сохраняющих объявленный профиль интерфейса")
    out.append("(`lab/kernel_profile.json`); вне класса замена требует нового доказательства")
    out.append("совместимости (№74), не сборки. Заменяемость = существование доказательства")
    out.append("совместимости, не «можно вынуть и заменить».")
    out.append("")
    out.append("## Граница (честная)")
    out.append("")
    out.append("- профиль извлечён из СУЩЕСТВУЮЩИХ артефактов (код core-rs + конфиги ядра +")
    out.append("  bin/kernel_audit.py), БЕЗ загрузки VM; соответствие ЖИВОГО гостя профилю —")
    out.append("  допущение A-0002 реестра E-0153, этот срез его НЕ закрывает;")
    out.append("- ступень «ядро» = assumed (A-0004): вывод ядра не заявляется;")
    out.append("- вердикты матрицы — авторское решение по дайджесту B19")
    out.append("  (docs/PLAN-KERNEL-PROFILE-2026-12-08.md): seL4-native без")
    out.append("  POSIX/openat2/Landlock/seccomp; binary verification seL4 — Armv7-32 и")
    out.append("  RISC-V-64, БЕЗ x86; механизм без вердикта = RED (проверяет прибор);")
    out.append("- N/A не PASS: нет исходников/конфигов — rc=2 «N/A, не зелёный» с причиной.")
    out.append("")
    out.append("## Матрица переносимости: механизм → seL4-native / Linux-гость / чем заменяется")
    out.append("")
    out.append("| механизм | seL4-native | Linux-гость | чем заменяется |")
    out.append("|---|---|---|---|")
    for row in profile.get("swap_matrix") or []:
        out.append(f"| {row['mechanism']} | {row['native']} | {row['guest']} | {row['replacement']} |")
    out.append("")
    out.append(f"{nonportable} из {rows} стен непереносимы нативно: путь seL4-native означает "
               f"переписывание userland и потерю стен, проверяемых уровнями B/C;")
    out.append("путь B (seL4/Muen как гипервизор ПОД Linux-гостем) — отложенный лейн")
    out.append("(lab/deferred.jsonl), внутри комнаты остаётся наш Linux с объявленным")
    out.append("профилем.")
    out.append("")
    out.append("## Профиль (кратко)")
    out.append("")
    out.append(f"- syscall-алфавит: {len(profile.get('syscalls') or [])} имён, {calls} вызова "
               f"file:line (lab/kernel_profile.json);")
    out.append(f"- флаги openat2: {flags};")
    out.append(f"- namespaces: {ns}; сокет-фильтр seccomp-BPF (sandbox.rs: allowlist")
    out.append("  AF_UNIX любой тип; AF_INET/AF_INET6 только SOCK_STREAM; иначе EACCES);")
    out.append(f"- стены: {len(profile.get('walls') or [])} (kernel_audit.py WALLS; эталонный конфиг")
    out.append(f"  {profile.get('reference_config')}; {not_opts} — не применимы по NOT_OPTIONS);")
    out.append("- модули: MODULES отсутствует в конфигах (= n) — поверхность не растит.")
    out.append("")
    return "\n".join(out)


def check(root: Path) -> tuple[int, str]:
    """Полный прогон: профиль + обе стороны + стены + матрица + docs-сверка."""
    code_dir = root / CODE_REL
    kern_dir = root / KERNEL_REL
    if not code_dir.is_dir() or not kern_dir.is_dir():
        return 2, (f"нет исходников {CODE_REL} или конфигов {KERNEL_REL}: "
                   f"проверка не состоялась\n"
                   f"Вердикт: N/A, не зелёный (rc=2): нет предмета (исходники/конфиги)\n")
    ka = _load_kernel_audit()
    profile, problems = load_profile(root)
    if profile is None:
        text = "\n".join(f"[RED] {p}" for p in problems)
        text += f"\nВердикт: ОТКАЗ (rc=1): проблем {len(problems)}\n"
        return 1, text
    calls = verify_call_sites(root, profile, problems)
    scan_code(root, profile, problems)
    verify_flags_and_ns(root, profile, problems)
    verify_walls(root, profile, ka, problems)
    rows, nonportable = verify_matrix(profile, problems)
    docs_path = root / DOCS_REL
    docs_state = "нет"
    if docs_path.is_file():
        expected = generate_docs(profile, ka)
        actual = docs_path.read_text(encoding="utf-8")
        if actual != expected:
            problems.append(f"{DOCS_REL} дрейф: файл не равен регенерации (сверка байт-в-байт)")
            docs_state = "ДРЕЙФ"
        else:
            docs_state = "сверка ок"
    else:
        problems.append(f"нет {DOCS_REL} (генерируется --docs; отсутствие — RED, не N/A)")
        docs_state = "нет"
    summary = (f"syscall: {len(profile.get('syscalls') or [])}; источников: {calls}; "
               f"стен: {len(profile.get('walls') or [])}; "
               f"конфигов: {len(profile.get('configs') or [])}; "
               f"матрица: {rows} механизмов, непереносимых нативно {nonportable}; "
               f"docs: {docs_state}")
    if problems:
        text = "\n".join(f"[RED] {p}" for p in problems)
        text += f"\n{summary}\nВердикт: ОТКАЗ (rc=1): проблем {len(problems)}\n"
        return 1, text
    return 0, (f"{summary}\n"
               f"Вердикт: PASS (профиль под контрактом; границы — docs/KERNEL-SWAP.md)\n")


def docs(root: Path) -> tuple[int, str]:
    """Регенерация docs/KERNEL-SWAP.md — единственная пишущая команда."""
    code_dir = root / CODE_REL
    kern_dir = root / KERNEL_REL
    if not code_dir.is_dir() or not kern_dir.is_dir():
        return 2, f"нет исходников/конфигов\nВердикт: N/A, не зелёный (rc=2)\n"
    ka = _load_kernel_audit()
    profile, problems = load_profile(root)
    if profile is None:
        return 1, "\n".join(f"[RED] {p}" for p in problems) + "\nВердикт: ОТКАЗ (rc=1)\n"
    verify_call_sites(root, profile, problems)
    scan_code(root, profile, problems)
    verify_flags_and_ns(root, profile, problems)
    verify_walls(root, profile, ka, problems)
    verify_matrix(profile, problems)
    if problems:
        return 1, "\n".join(f"[RED] {p}" for p in problems) + "\nВердикт: ОТКАЗ (rc=1)\n"
    text = generate_docs(profile, ka)
    docs_path = root / DOCS_REL
    docs_path.parent.mkdir(parents=True, exist_ok=True)
    docs_path.write_text(text, encoding="utf-8")
    return 0, (f"{DOCS_REL} перезаписан ({len(text.splitlines())} строк)\n"
               f"Вердикт: PASS (docs регенерирован)\n")


def _sandbox(base: Path, corrupt: str | None = None) -> Path:
    """Мини-дерево для self-test: копия ЖИВОГО кода + профиль + синтез-конфиг.

    Мутант обязан попадать в проверяемое дерево (урок E-0153: вакуумная
    зелёность), поэтому код и профиль — копии живых артефактов среза.
    """
    ka = _load_kernel_audit()
    root = base / (corrupt or "green")
    for rel in ("lab", "docs", "core-rs/src", "core-rs/kernel"):
        (root / rel).mkdir(parents=True, exist_ok=True)
    for src in (ROOT / CODE_REL).glob("*.rs"):
        (root / CODE_REL / src.name).write_bytes(src.read_bytes())
    profile = json.loads((ROOT / PROFILE_REL).read_text(encoding="utf-8"))
    # эталонный мини-конфиг: все стены, кроме не применимых (NOT_OPTIONS);
    # MODULES отсутствует (= n) — как в живых конфигах
    lines = [f"CONFIG_{name}={expected}" for name, expected, _ in ka.WALLS
             if name not in ka.NOT_OPTIONS and name != "MODULES"]
    if corrupt == "config-wall":
        lines = [line for line in lines if line != "CONFIG_SECCOMP=y"]
    (root / KERNEL_REL / "config-mini").write_text("\n".join(lines) + "\n", encoding="utf-8")
    profile["configs"] = ["config-mini"]
    profile["reference_config"] = "config-mini"
    if corrupt == "stranger-syscall":
        main_path = root / CODE_REL / "main.rs"
        main_path.write_text(main_path.read_text(encoding="utf-8")
                             + "\nlet _ = libc::kexec_load(0);\n", encoding="utf-8")
    if corrupt == "source-lie" and profile.get("syscalls"):
        profile["syscalls"][0]["call_sites"][0]["loc"] = "clock.rs:999"
    if corrupt == "wall-lost":
        profile["walls"] = [w for w in profile.get("walls", []) if w.get("name") != "SECCOMP"]
    if corrupt == "wall-extra":
        profile["walls"] = list(profile.get("walls", [])) + [{"name": "KPROBE_ON", "expected": "y"}]
    if corrupt == "matrix-blank" and profile.get("swap_matrix"):
        profile["swap_matrix"][0]["native"] = ""
    if corrupt == "empty-profile":
        profile["syscalls"] = []
    if corrupt == "no-code":
        # N/A-кейс для suite: исходников нет, но лаб-структура есть
        import shutil
        shutil.rmtree(root / CODE_REL)
    if corrupt == "broken-json":
        (root / PROFILE_REL).write_text("{битая строка\n", encoding="utf-8")
        (root / DOCS_REL).write_text("# пустой docs\n", encoding="utf-8")
        return root
    (root / PROFILE_REL).write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    text = generate_docs(profile, ka)
    if corrupt == "docs-drift":
        text = text.replace("стен непереносимы нативно", "стен переносимы нативно")
    (root / DOCS_REL).write_text(text, encoding="utf-8")
    return root


def _run_check(root: Path) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, str(Path(__file__).resolve()),
                           "--check", "--root", str(root)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=180)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def self_test() -> tuple[int, str]:
    """10 кейсов: зелёный + повтор байт-в-байт, 9 мутантов; rc=0 только при 10/10."""
    results: list[tuple[bool, str]] = []
    with tempfile.TemporaryDirectory(prefix="kp-st-") as base0:
        base = Path(base0)
        rc1, out1 = _run_check(_sandbox(base))
        rc2, out2 = _run_check(_sandbox(base))
        results.append((rc1 == 0 and rc2 == 0 and out1 == out2 and "Вердикт: PASS" in out1,
                        f"зелёное мини-дерево rc=0 + повтор байт-в-байт (rc={rc1}/{rc2})"))
        for corrupt, label in (
            ("stranger-syscall", "подложенный syscall kexec_load в коде вне профиля → RED (P-K4)"),
            ("source-lie", "источник-враньё: строка без токена → RED"),
            ("wall-lost", "стена потеряна из профиля → RED (обе стороны)"),
            ("wall-extra", "лишняя стена KPROBE_ON в профиле → RED"),
            ("config-wall", "стена исчезла из эталонного конфига (не NOT_OPTIONS) → RED"),
            ("matrix-blank", "механизм матрицы без вердикта → RED"),
            ("docs-drift", "docs-дрейф (одно слово) → RED"),
            ("broken-json", "битая JSON профиля → RED"),
            ("empty-profile", "пустой профиль → FAIL (empty: FAIL, не N/A)"),
        ):
            rc, out = _run_check(_sandbox(base, corrupt))
            results.append((rc == 1 and "[RED]" in out, f"{label} (rc={rc})"))
    failed = sum(0 if flag else 1 for flag, _ in results)
    text = "\n".join(f"[{'ok' if flag else 'FAIL'}] {msg}" for flag, msg in results)
    text += f"\nмутантов: {len(results)}; провалов: {failed}\n"
    return (0 if failed == 0 else 1), text


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    root = ROOT
    if "--root" in argv:
        idx = argv.index("--root")
        root = Path(argv[idx + 1])
        del argv[idx:idx + 2]
    if "--self-test" in argv:
        rc, text = self_test()
        sys.stdout.write(text)
        return rc
    if "--docs" in argv:
        rc, text = docs(root)
        sys.stdout.write(text)
        return rc
    rc, text = check(root)
    sys.stdout.write(text)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
