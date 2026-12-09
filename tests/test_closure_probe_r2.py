"""E-0114 CLOSURE-PROBE-R2: fail-closed семантика closure_probe на мутантах.

RED @ 3a0df0c (research/outputs/CLOSURE-PROBE-R2-RED.txt): старый прибор давал
rc=0 при переименованных телах (M1), пустом реестре (M2) и write-маркере в
impl-теле tool_read_in (M5 — body_of брал только обёртку); M3/M4 падали
traceback'ом без имени причины. Здесь те же мутанты на минимальных корнях
обязаны дать предписанный rc.

E-0158 (CLOSURE-PROBE-R3) сменил контракт отсутствия предмета: нет
loopmod.rs / реестра — вердикт CLOSURE_NOT_VERIFIABLE, rc=2 «N/A, не
зелёный» (раньше rc=1); M3/M4 ниже обновлены под новый контракт,
M0/M1/M2/M5/M6 — регрессия без изменений.

Запуск: python tests/test_closure_probe_r2.py
Windows и POSIX: без QEMU, сети, секретов. Минимальный корень:
bin/{closure_probe.py,build_registry.py} + lab/tools/registry.jsonl +
core-rs/src/loopmod.rs (namespace-package bin работает без __init__.py).
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "bin" / "closure_probe.py"
REGISTRY = ROOT / "lab" / "tools" / "registry.jsonl"
LOOPMOD = ROOT / "core-rs" / "src" / "loopmod.rs"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def make_root(mutate) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="cprobe-r2-"))
    for rel in ("bin", "lab/tools", "core-rs/src", "research/outputs"):
        (tmp / rel).mkdir(parents=True, exist_ok=True)
    for name in ("closure_probe.py", "build_registry.py"):
        shutil.copy2(ROOT / "bin" / name, tmp / "bin" / name)
    shutil.copy2(LOOPMOD, tmp / "core-rs" / "src" / "loopmod.rs")
    shutil.copy2(REGISTRY, tmp / "lab" / "tools" / "registry.jsonl")
    mutate(tmp)
    return tmp


def run_probe(tmp: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, "bin/closure_probe.py"], cwd=tmp,
        capture_output=True, timeout=120)
    return proc.returncode, proc.stdout.decode("utf-8", "replace") + proc.stderr.decode("utf-8", "replace")


def m_rename_bodies(tmp: Path) -> None:
    path = tmp / "core-rs" / "src" / "loopmod.rs"
    text = path.read_text(encoding="utf-8")
    assert text.count("fn tool_search") == 2
    path.write_text(text.replace("fn tool_search", "fn tool_s4rch"), encoding="utf-8")


def m_empty_registry(tmp: Path) -> None:
    (tmp / "lab" / "tools" / "registry.jsonl").write_text("", encoding="utf-8")


def m_missing_loopmod(tmp: Path) -> None:
    (tmp / "core-rs" / "src" / "loopmod.rs").unlink()


def m_missing_registry(tmp: Path) -> None:
    (tmp / "lab" / "tools" / "registry.jsonl").unlink()


def m_write_in_impl(tmp: Path) -> None:
    path = tmp / "core-rs" / "src" / "loopmod.rs"
    text = path.read_text(encoding="utf-8")
    i = text.index("fn tool_read_in")
    j = text.index("{", i)
    path.write_text(text[:j + 1] + '\n    let _f = fs::write("/mnt/x", b"");\n' + text[j + 1:],
                    encoding="utf-8")


def m_write_in_wrapper(tmp: Path) -> None:
    path = tmp / "core-rs" / "src" / "loopmod.rs"
    text = path.read_text(encoding="utf-8")
    i = text.index("fn tool_read(")
    j = text.index("{", i)
    path.write_text(text[:j + 1] + '\n    let _f = File::create("/mnt/x");\n' + text[j + 1:],
                    encoding="utf-8")


def main() -> int:
    # M0: честное дерево — rc=0, покрытие 6/6.
    rc, out = run_probe(make_root(lambda t: None))
    check(rc == 0 and "покрытие: 6/6" in out, f"M0 honest: rc={rc}, ожидалось 0 и покрытие 6/6")

    # M1: тела search переименованы — покрытие потеряно → rc=1, причина названа.
    rc, out = run_probe(make_root(m_rename_bodies))
    check(rc == 1 and "search" in out and ("не найдено" in out or "покрытие" in out),
          f"M1 rename bodies: rc={rc}, ожидалось 1 с именем search")

    # M2: пустой реестр → rc=1.
    rc, out = run_probe(make_root(m_empty_registry))
    check(rc == 1 and "пуст" in out, f"M2 empty registry: rc={rc}, ожидалось 1 с причиной")

    # M3: нет loopmod.rs → rc=2 CLOSURE_NOT_VERIFIABLE (контракт E-0158:
    #     предмета нет — «N/A, не зелёный»), без traceback.
    rc, out = run_probe(make_root(m_missing_loopmod))
    check(rc == 2 and "CLOSURE_NOT_VERIFIABLE" in out and "Traceback" not in out,
          f"M3 missing loopmod: rc={rc}, ожидалось 2 CLOSURE_NOT_VERIFIABLE без traceback")

    # M4: нет реестра → rc=2 CLOSURE_NOT_VERIFIABLE (тот же контракт E-0158).
    rc, out = run_probe(make_root(m_missing_registry))
    check(rc == 2 and "CLOSURE_NOT_VERIFIABLE" in out and "Traceback" not in out,
          f"M4 missing registry: rc={rc}, ожидалось 2 CLOSURE_NOT_VERIFIABLE без traceback")

    # M5: write-маркер в impl-теле tool_read_in → rc=1, нарушение названо.
    rc, out = run_probe(make_root(m_write_in_impl))
    check(rc == 1 and "read" in out and "запись" in out,
          f"M5 write in impl body: rc={rc}, ожидалось 1 с нарушением read")

    # M6: write-маркер в обёртке tool_read → rc=1 (регрессия R1-поимки).
    rc, out = run_probe(make_root(m_write_in_wrapper))
    check(rc == 1 and "read" in out and "запись" in out,
          f"M6 write in wrapper: rc={rc}, ожидалось 1 с нарушением read")

    failed = [name for ok, name in RESULTS if not ok]
    for ok, name in RESULTS:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"итог: {len(RESULTS) - len(failed)}/{len(RESULTS)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
