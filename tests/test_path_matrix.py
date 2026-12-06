"""E-0123 PATH-MATRIX-R1: единая семантика путей (8 инструментов × 9 классов).

RED на baseline 4d8e25d (research/outputs/PATH-MATRIX-R1-RED.txt):
три политики симлинков в одной комнате — read/list/search/seal канонизируют
(resolve_in: canonicalize следует симлинкам), write открывает через openat2
RESOLVE_NO_SYMLINKS, search/list молча пропускают симлинк-записи. Итог:
read разрешал «симлинк внутрь», write отказывал; list следовал симлинкам,
скан их молча не видел. Здесь та же слепота обязана дать предписанный исход:
фильтрованный прогон cargo-тестов (path_matrix — 0 на baseline), полный
прогон lib-тестов (старые зелёные — отрицательный контроль регресса),
rule_genesis (13 кодов — на baseline зелёный: новых кодов срез не вводит),
контракт манифеста и живой прибор bin/path_matrix.py (на baseline нет ни
объявления symlink: deny, ни механизма — красный).

Запуск: python tests/test_path_matrix.py
Windows: Rust-контур через WSL (тот же контракт, что у manifest:
CLEAN из bin/rust_tests.py + CARGO_NET_OFFLINE + rustup run stable);
POSIX: cargo напрямую. Без QEMU, сети, сборки гостей.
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

EXPECTED_PATH_TESTS = 8
EXPECTED_CODES = 13  # срез не вводит новых кодов: S6-семейство переиспользуется


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run_cargo(root: Path, args: str) -> tuple[int, str]:
    """Единый Rust-контур: CLEAN (DrvFs mtime) + offline + rustup, как manifest."""
    core_wsl = rust_tests.wsl_path(root / "core-rs")
    script = (f"cd '{core_wsl}' && {rust_tests.CLEAN} && "
              f"CARGO_NET_OFFLINE=true rustup run stable cargo {args}")
    if sys.platform == "win32":
        command = ["wsl", "-d", "Ubuntu", "--exec", "bash", "-lc", script]
    else:
        command = ["bash", "-lc", script]
    try:
        proc = subprocess.run(command, capture_output=True, timeout=850)
        return proc.returncode, (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, f"CARGO-ABSENT/ошибка запуска: {type(exc).__name__}: {exc}"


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
    # 1. Фильтрованный прогон: ровно 8 path_matrix-тестов, 0 провалено.
    rc, out = run_cargo(ROOT, "test --release --lib path_matrix -- --test-threads=1")
    matched = re.search(r"test result: ok\. (\d+) passed", out)
    passed = int(matched.group(1)) if matched else 0
    check(rc == 0 and passed == EXPECTED_PATH_TESTS and failures_of(out) == 0,
          f"path_matrix-тестов {passed}/{EXPECTED_PATH_TESTS}, провалено {failures_of(out)} (rc={rc})")

    # 2. Полный lib-прогон: старые тесты не сломаны (на baseline этот же прогон зелёный —
    # регрессия здесь была бы потерей, а не снятием лести).
    rc, out = run_cargo(ROOT, "test --release --lib -- --test-threads=1")
    check(rc == 0 and failures_of(out) == 0,
          f"полный lib-прогон без провалов (rc={rc}, failed={failures_of(out)})")

    # 3. Интеграционные цели: 0 провалов.
    rc, out = run_cargo(ROOT, "test --release --tests -- --test-threads=1")
    check(rc == 0 and failures_of(out) == 0,
          f"интеграционный прогон без провалов (rc={rc}, failed={failures_of(out)})")

    # 4. Живой rule_genesis: новых кодов срез не вводит (S6-семейство переиспользуется),
    #    счёт не сдвинулся, PASS.
    rc, out = run_python("bin/rule_genesis.py")
    check(rc == 0 and f"кодов отказа: {EXPECTED_CODES}" in out and "Вердикт: PASS" in out,
          f"rule_genesis PASS с {EXPECTED_CODES} кодами (rc={rc})")

    # 5. Контракт манифеста: suite зарегистрирован, минимум проверок совпадает.
    data = json.loads((ROOT / "tests" / "test-manifest.json").read_text(encoding="utf-8"))
    entries = {e.get("id"): e for e in data.get("python", [])}
    entry = entries.get("test_path_matrix.py")
    check(entry is not None and entry.get("runner") == "custom-main"
          and entry.get("minimum_checks") == 6 and entry.get("path") == "tests/test_path_matrix.py",
          f"манифест знает suite (minimum_checks 6): {entry is not None}")

    # 6. Живой прибор: объявление symlink: deny + механизм 8 инструментов + матрица 72/72.
    rc, out = run_python("bin/path_matrix.py")
    check(rc == 0 and "path_matrix: cells=72 uniform=72 divergent=0" in out
          and "Вердикт: PASS" in out,
          f"path_matrix-прибор PASS 72/72 (rc={rc})")

    passed_count = sum(1 for ok_flag, _ in RESULTS if ok_flag)
    for ok_flag, message in RESULTS:
        print(f"[{'ok' if ok_flag else 'FAIL'}] {message}")
    print(f"итог: {passed_count}/{len(RESULTS)}")
    return 0 if passed_count == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
