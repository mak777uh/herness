"""E-0155 JOURNAL-USAGE-R1 (№9): числа структурой, не прозой.

RED на baseline c9757b9 (research/outputs/JOURNAL-USAGE-R1-RED.txt):
бюджет продолжения восстанавливался парсингом русской прозы —
split("потрачено ") внутри if let без else (loopmod.rs): смена
формулировки записи step давала молчаливый 0, и продолжение получало
удвоенный бюджет. Прогноз RED: ровно 2/7 rc=1 — зелёные на baseline
(3) регресс-контроль полного lib (его зелёность ДО правки и есть
предмет) и (6) типизация журнала (словарь писателя — core/*.py,
Rust-писатель вне контура E-0116); красные (1)(2) фильтры находят 0
новых тестов, (4) проза-парсер ещё в resume, (5) usage call-site нет,
(7) манифест 134 != 135.

GREEN: писатель кладёт ОБЕ записи на каждом шаге (проза — контракт
accept.py, F-MONEY-2; usage {\"step\":N,\"spent\":X} — типизированный
носитель), resume_state читает ТОЛЬКО usage и fail-closed (битый
JSON/нет полей/знак → Err «resume refused», не 0; шаги без usage →
Err — бюджет не удваивается молча), переименованная проза не меняет
resume (тест-дефект задачи №9). Плюс механика подписи кадра
owner-ключом core-rs/src/ownersig.rs (ed25519 без новых зависимостей;
ключ НЕ создаётся — №32 blocked, NC-019 остаётся правдой).

Запуск: python tests/test_journal_usage.py
Windows: Rust-контур через WSL (тот же контракт, что у manifest:
CLEAN из bin/rust_tests.py + CARGO_NET_OFFLINE + rustup run stable);
POSIX: cargo напрямую. Без QEMU, сети, сборки гостей. CLEAN выполняется
один раз перед первым cargo-вызовом (правки исходника между вызовами
suite не происходят); далее те же артефакты — DrvFs-ловушка (F-BUILD-1)
закрыта первым прогоном.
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

EXPECTED_USAGE_TESTS = 5   # journal_usage_r1_* в loopmod.rs (фильтр — счёт = контракт)
EXPECTED_OWNERSIG_TESTS = 3 # ownersig_r1_* в ownersig.rs
EXPECTED_MANIFEST_PYTHON = 139


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run_cargo(root: Path, args: str, clean: bool, timeout: int = 900) -> tuple[int, str]:
    """Единый Rust-контур: CLEAN (DrvFs mtime) один раз + offline + rustup, как manifest."""
    core_wsl = rust_tests.wsl_path(root / "core-rs")
    prefix = f"{rust_tests.CLEAN} && " if clean else ""
    script = f"cd '{core_wsl}' && {prefix}CARGO_NET_OFFLINE=true rustup run stable cargo {args}"
    if sys.platform == "win32":
        command = ["wsl", "-d", "Ubuntu", "--exec", "bash", "-lc", script]
    else:
        command = ["bash", "-lc", script]
    try:
        proc = subprocess.run(command, capture_output=True, timeout=timeout)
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


def passed_of(output: str) -> int:
    matched = re.search(r"test result: ok\. (\d+) passed", output)
    return int(matched.group(1)) if matched else 0


def main() -> int:
    loopmod = (ROOT / "core-rs" / "src" / "loopmod.rs").read_text(encoding="utf-8")

    # 1. Фильтрованный прогон: ровно 5 journal_usage_r1-тестов, 0 провалено.
    #    CLEAN здесь: первый cargo-вызов после правки исходника обязан пересобрать.
    rc, out = run_cargo(ROOT, "test --release --lib journal_usage_r1 -- --test-threads=1", clean=True)
    passed = passed_of(out)
    check(rc == 0 and passed == EXPECTED_USAGE_TESTS and failures_of(out) == 0,
          f"journal_usage_r1-тестов {passed}/{EXPECTED_USAGE_TESTS}, провалено {failures_of(out)} (rc={rc})")

    # 2. Механика подписи кадра: ровно 3 ownersig_r1-теста (тот же бинарь, без пересборки).
    rc, out = run_cargo(ROOT, "test --release --lib ownersig_r1 -- --test-threads=1", clean=False)
    passed = passed_of(out)
    check(rc == 0 and passed == EXPECTED_OWNERSIG_TESTS and failures_of(out) == 0,
          f"ownersig_r1-тестов {passed}/{EXPECTED_OWNERSIG_TESTS}, провалено {failures_of(out)} (rc={rc})")

    # 3. Полный lib-прогон: старые тесты не сломаны (на baseline этот же прогон зелёный —
    #    регрессия здесь была бы потерей). Существующие фикстуры обновлены по контракту.
    rc, out = run_cargo(ROOT, "test --release --lib -- --test-threads=1", clean=False, timeout=1200)
    check(rc == 0 and failures_of(out) == 0,
          f"полный lib-прогон без провалов (rc={rc}, failed={failures_of(out)})")

    # 4. Статика: проза больше не носитель — парсера split("потрачено ") в коде нет.
    check('split("потрачено ")' not in loopmod,
          "resume не парсит прозу: split(\"потрачено \") удалён из loopmod.rs")

    # 5. Статика: писатель кладёт ОБЕ записи (проза — контракт accept.py, F-MONEY-2),
    #    decode_event знает «usage» (иначе неизвестное событие ломает порядок журнала).
    check('record(&mut journal, &mut events, "usage"' in loopmod
          and '"usage" => "usage"' in loopmod
          and "потрачено {spent:.8}" in loopmod,
          "писатель: проза step + типизированная usage вместе, decode_event знает usage")

    # 6. Типизация журналов (E-0116): словарь писателя — call-сайты core/*.py;
    #    новый тип «usage» пишет Rust — прибор обязан оставаться зелёным без
    #    легализации (если увидит асимметрию — красный, решение отдельным срезом).
    rc, out = run_python("bin/journal_typed.py")
    check(rc == 0 and "вердикт: PASS" in out,
          f"типизация журналов PASS — Rust-писатель вне словаря core/*.py (rc={rc})")

    # 7. Контракт манифеста: suite зарегистрирован, минимум проверок совпадает,
    #    пин синхронен (count == 139; STALE_134=0 проверяется bump-ом среза).
    data = json.loads((ROOT / "tests" / "test-manifest.json").read_text(encoding="utf-8"))
    entries = {e.get("id"): e for e in data.get("python", [])}
    entry = entries.get("test_journal_usage.py")
    count = len(data.get("python", []))
    check(entry is not None and entry.get("runner") == "custom-main"
          and entry.get("minimum_checks") == 7 and entry.get("path") == "tests/test_journal_usage.py"
          and count == EXPECTED_MANIFEST_PYTHON,
          f"манифест знает suite (minimum_checks 7, python {count}/{EXPECTED_MANIFEST_PYTHON})")

    passed_count = sum(1 for ok_flag, _ in RESULTS if ok_flag)
    for ok_flag, message in RESULTS:
        print(f"[{'ok' if ok_flag else 'FAIL'}] {message}")
    print(f"итог: {passed_count}/{len(RESULTS)}")
    return 0 if passed_count == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
