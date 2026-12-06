"""E-0132 CALLGRAPH-R1: замыкание как достижимость.

RED на baseline 5ac044d (research/outputs/CALLGRAPH-R1-RED.txt; прогноз
запечатан в lab/prereg/CALLGRAPH-R1.json ДО кода): 3/6 — крейт отсутствует
(0 из 8 callgraph-тестов), манифест не знает suite, живой прибор fail-closed;
зелёные на baseline: полный lib (регресс старых тестов был бы потерей),
--tests, rule_genesis (13 кодов — срез не вводит кодов отказа). GREEN:
suite 6/6, 8 тестов крейта, прибор PASS на 7 корнях с 0 нарушений.

Слепая зона ADMIT-R1 закрывается здесь предписанным исходом: обход через
in-tree обёртку или трейт-метод обязан красить прибор, построенный на
syn-AST (подстроки больше не источник истины).

Запуск: python tests/test_callgraph.py
Windows: Rust-контур через WSL (тот же контракт, что у manifest: wsl_path из
bin/rust_tests.py + CARGO_NET_OFFLINE + rustup run stable; крейт tools/callgraph
отдельный, CLEAN ядра его не касается). Крейт-команды offline-first: при
сетевой ошибке ретрай без --offline (CI). Без QEMU, сборки гостей.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bin import rust_tests  # noqa: E402 — CLEAN и wsl_path: единственный источник

RESULTS: list[tuple[bool, str]] = []

EXPECTED_CRATE_TESTS = 8   # ровно 8 тестов крейта tools/callgraph
EXPECTED_ROOTS = 7         # инструментальные входы loopmod на 5ac044d
EXPECTED_CODES = 13        # срез не вводит новых кодов отказа


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def _shell(script: str) -> tuple[int, str]:
    if sys.platform == "win32":
        command = ["wsl", "-d", "Ubuntu", "--exec", "bash", "-lc", script]
    else:
        command = ["bash", "-lc", script]
    try:
        proc = subprocess.run(command, capture_output=True, timeout=850)
        return proc.returncode, (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, f"CARGO-ABSENT/ошибка запуска: {type(exc).__name__}: {exc}"


def run_cargo(root: Path, args: str) -> tuple[int, str]:
    """Ядро core-rs: CLEAN (DrvFs mtime) + offline + rustup, как manifest."""
    core_wsl = rust_tests.wsl_path(root / "core-rs")
    script = (f"cd '{core_wsl}' && {rust_tests.CLEAN} && "
              f"CARGO_NET_OFFLINE=true rustup run stable cargo {args}")
    return _shell(script)


def _offline_blocked(out: str) -> bool:
    low = out.lower()
    return "offline" in low and ("failed" in low or "error" in low)


def run_crate(args: str) -> tuple[int, str]:
    """Крейт tools/callgraph: fail-closed на отсутствие каталога, offline-first
    с ретраем без --offline (в CI registry пуст, сеть доступна)."""
    crate_wsl = rust_tests.wsl_path(ROOT / "tools" / "callgraph")
    guard = (f"test -d '{crate_wsl}' || {{ echo 'крейт отсутствует' >&2; exit 3; }}; ")

    def build(offline: bool) -> str:
        env = "CARGO_NET_OFFLINE=true " if offline else ""
        # touch: на DrvFs cargo может не заметить правок и исполнить старый бинарь
        return (f"cd '{crate_wsl}' && touch src/main.rs && "
                f"{env}rustup run stable cargo {args}")

    rc, out = _shell(guard + build(True))
    if rc != 0 and rc != 3 and _offline_blocked(out):
        rc, out = _shell(guard + build(False))
    return rc, out


def run_python(script: str) -> tuple[int, str]:
    try:
        proc = subprocess.run([sys.executable, script], cwd=ROOT, capture_output=True,
                              timeout=200)
        return proc.returncode, (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, f"ошибка запуска: {type(exc).__name__}: {exc}"


def failures_of(output: str) -> int:
    """Сумма failed по всем строкам «test result:»."""
    return sum(int(m.group(1)) for m in re.finditer(r"test result: .*?(\d+) failed", output))


def main() -> int:
    # 1. Тесты крейта: ровно 8, 0 провалено (RED: крейт отсутствует — 0/8).
    rc, out = run_crate("test --offline")
    matched = re.search(r"test result: ok\. (\d+) passed", out)
    passed = int(matched.group(1)) if matched else 0
    check(rc == 0 and passed == EXPECTED_CRATE_TESTS and failures_of(out) == 0,
          f"callgraph-тестов {passed}/{EXPECTED_CRATE_TESTS}, провалено {failures_of(out)} (rc={rc})")

    # 2. Полный lib ядра: старые тесты не сломаны (на baseline этот же прогон зелёный —
    #    регрессия здесь была бы потерей, а не снятием лести). core-rs не менялся ни на байт.
    rc, out = run_cargo(ROOT, "test --release --lib -- --test-threads=1")
    check(rc == 0 and failures_of(out) == 0,
          f"полный lib-прогон без провалов (rc={rc}, failed={failures_of(out)})")

    # 3. Интеграционные цели ядра: 0 провалов.
    rc, out = run_cargo(ROOT, "test --release --tests -- --test-threads=1")
    check(rc == 0 and failures_of(out) == 0,
          f"интеграционный прогон без провалов (rc={rc}, failed={failures_of(out)})")

    # 4. Живой rule_genesis: срез не вводит кодов (замыкание — форма достижимости,
    #    не семантика отказа), счёт не сдвинулся, PASS.
    rc, out = run_python("bin/rule_genesis.py")
    check(rc == 0 and f"кодов отказа: {EXPECTED_CODES}" in out and "Вердикт: PASS" in out,
          f"rule_genesis PASS с {EXPECTED_CODES} кодами (rc={rc})")

    # 5. Контракт манифеста: suite зарегистрирован, минимум проверок совпадает.
    data = json.loads((ROOT / "tests" / "test-manifest.json").read_text(encoding="utf-8"))
    entries = {e.get("id"): e for e in data.get("python", [])}
    entry = entries.get("test_callgraph.py")
    check(entry is not None and entry.get("runner") == "custom-main"
          and entry.get("minimum_checks") == 6 and entry.get("path") == "tests/test_callgraph.py",
          f"манифест знает suite (minimum_checks 6): {entry is not None}")

    # 6. Живой прибор на дереве: PASS на 7 корнях, 0 нарушений (RED: fail-closed,
    #    крейт отсутствует). Отчёт обновляется здесь же — рэтчет сверяет гейт «граф».
    rc, out = run_crate("run --offline -- --src ../../core-rs/src "
                        "--clippy ../../core-rs/clippy.toml "
                        "--out ../../research/outputs/callgraph-report.json")
    roots = re.search(r"корней (\d+), нарушений (\d+)", out)
    check(rc == 0 and "Вердикт: PASS" in out and roots is not None
          and int(roots.group(1)) == EXPECTED_ROOTS and int(roots.group(2)) == 0,
          f"прибор PASS: корней {roots.group(1) if roots else '?'}/{EXPECTED_ROOTS}, "
          f"нарушений {roots.group(2) if roots else '?'} (rc={rc})")

    passed_count = sum(1 for ok_flag, _ in RESULTS if ok_flag)
    for ok_flag, message in RESULTS:
        print(f"[{'ok' if ok_flag else 'FAIL'}] {message}")
    print(f"итог: {passed_count}/{len(RESULTS)}")
    return 0 if passed_count == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
