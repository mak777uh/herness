"""E-0126 CLAIM-REPLAY-R1: опора с токена на цитату, сверяемая по журналу.

RED на baseline e5c3f06 (research/outputs/CLAIM-REPLAY-R1-RED.txt):
опора — форма, а не значение: claim_anchor = пересечение токенов
(loopmod.rs:1822, F10 ревью 04.12), точная подстрока не проверяется
нигде, перевранная строка даёт anchored, метрики anchored/strict —
о полях, а не о значении цитаты. Здесь та же слепота обязана дать
предписанный исход: фильтрованный прогон cargo-тестов (claims_replay —
0 на baseline), полный прогон lib-тестов (старые зелёные — они и на
baseline зелёные, отрицательный контроль регресса), rule_genesis
(13 кодов на baseline — зелёный: misquoted/unanchored — статусы и
события, не коды), контракт манифеста и живой прибор bin/claims_replay.py
(на baseline нет ни claim_citation, ни sha256-хвоста, ни промпт-
требования цитаты — красный).

Запуск: python tests/test_claims_replay.py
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

EXPECTED_REPLAY_TESTS = 8
EXPECTED_CODES = 13  # срез не вводит новых кодов: misquoted/unanchored — статусы, не коды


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
    # 1. Фильтрованный прогон: ровно 8 claims_replay-тестов, 0 провалено.
    rc, out = run_cargo(ROOT, "test --release --lib claims_replay -- --test-threads=1")
    matched = re.search(r"test result: ok\. (\d+) passed", out)
    passed = int(matched.group(1)) if matched else 0
    check(rc == 0 and passed == EXPECTED_REPLAY_TESTS and failures_of(out) == 0,
          f"claims_replay-тестов {passed}/{EXPECTED_REPLAY_TESTS}, провалено {failures_of(out)} (rc={rc})")

    # 2. Полный lib-прогон: старые тесты не сломаны (на baseline этот же прогон зелёный —
    #    регрессия здесь была бы потерей, а не снятием лести). Сознательные смены
    #    ожиданий старых DONE-тестов (unverified → unanchored) раскрыты в POST-RED.
    rc, out = run_cargo(ROOT, "test --release --lib -- --test-threads=1")
    check(rc == 0 and failures_of(out) == 0,
          f"полный lib-прогон без провалов (rc={rc}, failed={failures_of(out)})")

    # 3. Интеграционные цели: 0 провалов.
    rc, out = run_cargo(ROOT, "test --release --tests -- --test-threads=1")
    check(rc == 0 and failures_of(out) == 0,
          f"интеграционный прогон без провалов (rc={rc}, failed={failures_of(out)})")

    # 4. Живой rule_genesis: новых кодов срез не вводит (misquoted/unanchored —
    #    статусы и события, не коды отказа), счёт не сдвинулся, PASS.
    rc, out = run_python("bin/rule_genesis.py")
    check(rc == 0 and f"кодов отказа: {EXPECTED_CODES}" in out and "Вердикт: PASS" in out,
          f"rule_genesis PASS с {EXPECTED_CODES} кодами (rc={rc})")

    # 5. Контракт манифеста: suite зарегистрирован, минимум проверок совпадает.
    data = json.loads((ROOT / "tests" / "test-manifest.json").read_text(encoding="utf-8"))
    entries = {e.get("id"): e for e in data.get("python", [])}
    entry = entries.get("test_claims_replay.py")
    check(entry is not None and entry.get("runner") == "custom-main"
          and entry.get("minimum_checks") == 6 and entry.get("path") == "tests/test_claims_replay.py",
          f"манифест знает suite (minimum_checks 6): {entry is not None}")

    # 6. Живой прибор: маркеры механизма + корпус citation-случаев +
    #    тройка anchored/strict/replay_verified_fraction с явными знаменателями.
    rc, out = run_python("bin/claims_replay.py")
    check(rc == 0 and "replay_verified_fraction=" in out
          and "Вердикт: PASS" in out,
          f"claims_replay-прибор PASS (rc={rc})")

    passed_count = sum(1 for ok_flag, _ in RESULTS if ok_flag)
    for ok_flag, message in RESULTS:
        print(f"[{'ok' if ok_flag else 'FAIL'}] {message}")
    print(f"итог: {passed_count}/{len(RESULTS)}")
    return 0 if passed_count == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
