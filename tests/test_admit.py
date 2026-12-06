"""E-0129 ADMIT-R1: посредник как тип, а не соглашение.

RED на baseline b9425da (research/outputs/ADMIT-R1-RED.txt):
policy_allows — pub-функция, вызываемая вручную в 7 инструментах
(loopmod.rs:676); девятый инструмент мог забыть спросить политику, прямой
std::fs::read собирался где угодно, и ни один гейт это не ловил. Здесь та
же слепота обязана дать предписанный исход: фильтрованный прогон
admit_r1-тестов (0 на baseline), полный lib (зелёный — регресс старых
тестов был бы потерей), --tests (зелёный), rule_genesis (13 кодов —
срез не вводит кодов), контракт манифеста (suite неизвестен baseline)
и прибор bin/admit_allowlist.py (нет admit.rs, нет allow-зоны данных —
fail-closed красный) плюс clippy --all-targets (на baseline нет
clippy.toml и [lints], но и 0 предупреждений — зеленый; красный здесь
даёт прибор, а clippy встаёт в пару на GREEN).

Запуск: python tests/test_admit.py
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

EXPECTED_ADMIT_TESTS = 8  # admit_r1_* в admit.rs (фильтр admit_r1 не цепляет admission-тесты)
EXPECTED_CODES = 13  # срез не вводит новых кодов: посредник — форма, не коды отказа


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
    # 1. Фильтрованный прогон: ровно 8 admit_r1-тестов, 0 провалено.
    rc, out = run_cargo(ROOT, "test --release --lib admit_r1 -- --test-threads=1")
    matched = re.search(r"test result: ok\. (\d+) passed", out)
    passed = int(matched.group(1)) if matched else 0
    check(rc == 0 and passed == EXPECTED_ADMIT_TESTS and failures_of(out) == 0,
          f"admit_r1-тестов {passed}/{EXPECTED_ADMIT_TESTS}, провалено {failures_of(out)} (rc={rc})")

    # 2. Полный lib-прогон: старые тесты не сломаны (на baseline этот же прогон зелёный —
    #    регрессия здесь была бы потерей, а не снятием лести). Сознательные смены
    #    старых тестов на admit() раскрыты в POST-RED.
    rc, out = run_cargo(ROOT, "test --release --lib -- --test-threads=1")
    check(rc == 0 and failures_of(out) == 0,
          f"полный lib-прогон без провалов (rc={rc}, failed={failures_of(out)})")

    # 3. Интеграционные цели: 0 провалов.
    rc, out = run_cargo(ROOT, "test --release --tests -- --test-threads=1")
    check(rc == 0 and failures_of(out) == 0,
          f"интеграционный прогон без провалов (rc={rc}, failed={failures_of(out)})")

    # 4. Живой rule_genesis: новых кодов срез не вводит (посредник — форма
    #    доступа, не семантика отказа), счёт не сдвинулся, PASS.
    rc, out = run_python("bin/rule_genesis.py")
    check(rc == 0 and f"кодов отказа: {EXPECTED_CODES}" in out and "Вердикт: PASS" in out,
          f"rule_genesis PASS с {EXPECTED_CODES} кодами (rc={rc})")

    # 5. Контракт манифеста: suite зарегистрирован, минимум проверок совпадает.
    data = json.loads((ROOT / "tests" / "test-manifest.json").read_text(encoding="utf-8"))
    entries = {e.get("id"): e for e in data.get("python", [])}
    entry = entries.get("test_admit.py")
    check(entry is not None and entry.get("runner") == "custom-main"
          and entry.get("minimum_checks") == 6 and entry.get("path") == "tests/test_admit.py",
          f"манифест знает suite (minimum_checks 6): {entry is not None}")

    # 6. Посредник по коду: прибор (маркеры + allow-зоны + храповик) PASS
    #    и clippy --all-targets без deny-предупреждений (пара: прибор судит
    #    исходник, clippy судит сборку).
    rc_instr, out_instr = run_python("bin/admit_allowlist.py")
    rc_clippy, out_clippy = run_cargo(ROOT, "clippy --release --all-targets")
    check(rc_instr == 0 and "[ok] посредник" in out_instr and rc_clippy == 0,
          f"прибор посредника PASS + clippy без deny-предупреждений (rc_instr={rc_instr}, rc_clippy={rc_clippy})")

    passed_count = sum(1 for ok_flag, _ in RESULTS if ok_flag)
    for ok_flag, message in RESULTS:
        print(f"[{'ok' if ok_flag else 'FAIL'}] {message}")
    print(f"итог: {passed_count}/{len(RESULTS)}")
    return 0 if passed_count == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
