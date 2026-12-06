"""E-0120 SCAN-COVERAGE-R1: sound отрицательный ответ search/list на живом Rust.

RED на baseline e6a6f9c (research/outputs/SCAN-COVERAGE-R1-RED.txt):
покрытие скана не измеряется никем — collect_files обрезает выдачу молча
(MAX_FILES=500/MAX_DEPTH=4, ранний return), «найдено 0» неотличимо от
«нет в просмотренном подмножестве», статуса partial-scan и маркера
S15_SCAN_PARTIAL не существует, claim_anchor опирается на обрезанный
отрицательный скан как на полноценное свидетельство, словарь кодов
core-rs не знает S15_SCAN_PARTIAL. Здесь та же слепота обязана дать
предписанный исход: фильтрованный прогон cargo-тестов (scan_coverage —
0 на baseline), полный прогон lib-тестов (старые зелёные — они и на
baseline зелёные), rule_genesis (12 кодов на baseline — красный),
контракт манифеста и строка генезиса S15_SCAN_PARTIAL (нет — красный).

Запуск: python tests/test_scan_coverage.py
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

EXPECTED_SCAN_TESTS = 8
EXPECTED_CODES = 13  # 12 baseline + S15_SCAN_PARTIAL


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
    # 1. Фильтрованный прогон: ровно 8 scan_coverage-тестов, 0 провалено.
    rc, out = run_cargo(ROOT, "test --release --lib scan_coverage -- --test-threads=1")
    matched = re.search(r"test result: ok\. (\d+) passed", out)
    passed = int(matched.group(1)) if matched else 0
    check(rc == 0 and passed == EXPECTED_SCAN_TESTS and failures_of(out) == 0,
          f"scan_coverage-тестов {passed}/{EXPECTED_SCAN_TESTS}, провалено {failures_of(out)} (rc={rc})")

    # 2. Полный lib-прогон: старые тесты не сломаны (на baseline этот же прогон зелёный —
    # регрессия здесь была бы потерей, а не снятием лести).
    rc, out = run_cargo(ROOT, "test --release --lib -- --test-threads=1")
    check(rc == 0 and failures_of(out) == 0,
          f"полный lib-прогон без провалов (rc={rc}, failed={failures_of(out)})")

    # 3. Интеграционные цели: 0 провалов.
    rc, out = run_cargo(ROOT, "test --release --tests -- --test-threads=1")
    check(rc == 0 and failures_of(out) == 0,
          f"интеграционный прогон без провалов (rc={rc}, failed={failures_of(out)})")

    # 4. Живой rule_genesis: новый код отказа легализован, счёт 12→13.
    rc, out = run_python("bin/rule_genesis.py")
    check(rc == 0 and f"кодов отказа: {EXPECTED_CODES}" in out and "Вердикт: PASS" in out,
          f"rule_genesis PASS с {EXPECTED_CODES} кодами (rc={rc})")

    # 5. Контракт манифеста: suite зарегистрирован, минимум проверок совпадает.
    data = json.loads((ROOT / "tests" / "test-manifest.json").read_text(encoding="utf-8"))
    entries = {e.get("id"): e for e in data.get("python", [])}
    entry = entries.get("test_scan_coverage.py")
    check(entry is not None and entry.get("runner") == "custom-main"
          and entry.get("minimum_checks") == 6 and entry.get("path") == "tests/test_scan_coverage.py",
          f"манифест знает suite (minimum_checks 6): {entry is not None}")

    # 6. Генезис нового кода: ровно одна строка S15_SCAN_PARTIAL, конструктивная,
    #    origin не F-случай (исток — объявленная спека, не страх после отказа).
    lines = [json.loads(line) for line in
             (ROOT / "lab" / "rule-genesis.jsonl").read_text(encoding="utf-8").splitlines()
             if line.strip()]
    s15 = [obj for obj in lines if obj.get("key") == "S15_SCAN_PARTIAL"]
    ok = (len(s15) == 1 and s15[0].get("subject") == "code"
          and s15[0].get("genesis") == "constructive"
          and not re.match(r"^F-\d{4}$", str(s15[0].get("origin", ""))))
    check(ok, f"S15_SCAN_PARTIAL: одна конструктивная строка генезиса (найдено {len(s15)})")

    passed_count = sum(1 for ok_flag, _ in RESULTS if ok_flag)
    for ok_flag, message in RESULTS:
        print(f"[{'ok' if ok_flag else 'FAIL'}] {message}")
    print(f"итог: {passed_count}/{len(RESULTS)}")
    return 0 if passed_count == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
