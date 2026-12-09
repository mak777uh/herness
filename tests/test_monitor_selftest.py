"""E-0138 EPI-MONITOR-SELFTEST-R1 (№66, EPI-11, P0, блок Л): контракт самопроверки монитора.

RED на baseline 075264d (прогноз prereg — 0/6): все шесть красные
отсутствием инструментации среза — прибора bin/monitor_selftest.py нет,
контрактов lab/selftests/ нет, манифест 117 не содержит suite.

GREEN 6/6: прибор в дереве (self-test 10/10, 8 негативных пойманы),
песочница --check (полный контракт зелёный, несуществующий instrument
красный — fail-closed по существованию), восьмёрка (7 типов → red,
восстановление негатива перед позитивом → зелёный, урок №60), R2 (CLEAN
на пропущенном событии → red), R3/R4 (PASS на journal_unreadable → red,
reaction без scope → red), манифест 120 (custom-main).

Структура: def main() + __main__-гейт — контракт custom-main манифеста тестов.

Запуск: python3 tests/test_monitor_selftest.py (чистый Python, cargo не нужен).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "monitor_selftest.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=str(cwd), capture_output=True,
                          text=True, timeout=300, encoding="utf-8", errors="replace")


def base_contract(cid: str = "MST-0001", instrument: str = "bin/sequence_dataset.py") -> dict:
    return {
        "selftest_id": cid,
        "mechanism": {"name": "детектор песочницы suite",
                      "instrument": instrument},
        "controls": [
            {"type": "положительный", "probe": "проба-положительный",
             "expected": "FAIL"},
            {"type": "отрицательный", "probe": "проба-отрицательный",
             "expected": "PASS"},
            {"type": "пропущенное_событие", "probe": "проба-пропущенное",
             "expected": "UNKNOWN"},
            {"type": "ложное_срабатывание", "probe": "проба-ложное",
             "expected": "PASS"},
            {"type": "неполный_журнал", "probe": "проба-неполный",
             "expected": "NOT_PASS"},
            {"type": "повреждённый_журнал", "probe": "проба-повреждённый",
             "expected": "FAIL"},
            {"type": "смена_схемы", "probe": "проба-смена-схемы",
             "expected": "NOT_PASS"},
            {"type": "неизвестный_класс", "probe": "проба-неизвестный-класс",
             "expected": "UNKNOWN"},
        ],
        "fail_closed": {"journal_unreadable": "NOT_PASS",
                        "contract_violated": "NOT_PASS"},
        "reaction": {"policy": "политика критичности песочницы suite",
                     "scope": "детектор песочницы suite"},
        "limitations": ["оценка песочницы suite"],
    }


def put(d: Path, c: dict) -> Path:
    p = d / (str(c["selftest_id"]) + ".json")
    p.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    reseal(p)
    return p


def reseal(p: Path) -> None:
    Path(str(p) + ".sha256").write_text(
        hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")


def probe(d: Path) -> subprocess.CompletedProcess:
    return run([str(INSTRUMENT), "--check", str(d)], ROOT)


def main() -> int:
    # 1. прибор существует; --self-test 10/10 rc=0 (fail-closed)
    if INSTRUMENT.exists():
        proc = run([str(INSTRUMENT), "--self-test"], ROOT)
        ok = proc.returncode == 0 and "проверок: 10; провалов: 0" in proc.stdout
        check(ok, f"прибор monitor_selftest.py: self-test 10/10 rc=0 "
                  f"(rc={proc.returncode})")
    else:
        check(False, "прибор bin/monitor_selftest.py существует (fail-closed)")

    # 2. песочница: полный контракт зелёный, несуществующий instrument красный
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="mst-suite-") as base:
            d = Path(base)
            put(d, base_contract())
            ok_full = probe(d).returncode == 0
        with tempfile.TemporaryDirectory(prefix="mst-suite-") as base:
            d = Path(base)
            put(d, base_contract(instrument="bin/otsutstvuyet.py"))
            ok_missing = probe(d).returncode != 0
            check(ok_full and ok_missing,
                  f"песочница: полный контракт зелёный ({ok_full}), "
                  f"несуществующий instrument красный ({ok_missing})")
    else:
        check(False, "песочница --check: прибор существует (fail-closed)")

    # 3. восьмёрка: 7 типов → red; восстановление → зелёный (урок №60)
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="mst-suite-") as base:
            d = Path(base)
            c = base_contract()
            c["controls"] = [x for x in c["controls"] if x["type"] != "смена_схемы"]
            put(d, c)
            ok_seven = probe(d).returncode != 0
            full = base_contract()
            put(d, full)
            ok_restored = probe(d).returncode == 0
            check(ok_seven and ok_restored,
                  f"восьмёрка: 7 типов → red ({ok_seven}); "
                  f"восстановлен, 8 типов → зелёный ({ok_restored})")
    else:
        check(False, "восьмёрка R1: прибор существует (fail-closed)")

    # 4. R2: expected ровно CLEAN на пропущенном событии → red
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="mst-suite-") as base:
            d = Path(base)
            c = base_contract()
            for x in c["controls"]:
                if x["type"] == "пропущенное_событие":
                    x["expected"] = "CLEAN"
            put(d, c)
            ok_clean = probe(d).returncode != 0
            check(ok_clean,
                  f"R2: пропущенное_событие expected CLEAN → red ({ok_clean})")
    else:
        check(False, "правило R2: прибор существует (fail-closed)")

    # 5. R3/R4: PASS на journal_unreadable → red; reaction без scope → red
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="mst-suite-") as base:
            d = Path(base)
            c = base_contract()
            c["fail_closed"]["journal_unreadable"] = "PASS"
            put(d, c)
            ok_fc = probe(d).returncode != 0
        with tempfile.TemporaryDirectory(prefix="mst-suite-") as base:
            d = Path(base)
            c = base_contract()
            c["reaction"].pop("scope")
            put(d, c)
            ok_scope = probe(d).returncode != 0
            check(ok_fc and ok_scope,
                  f"R3: journal_unreadable PASS → red ({ok_fc}); "
                  f"R4: reaction без scope → red ({ok_scope})")
    else:
        check(False, "правила R3/R4: прибор существует (fail-closed)")

    # 6. манифест: suite зарегистрирован (custom-main), 120 Python
    entry = None
    count = None
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entry = next((row for row in data["python"]
                      if row.get("id") == "test_monitor_selftest.py"), None)
        count = len(data["python"])
    except (json.JSONDecodeError, KeyError):
        pass
    check(entry is not None and entry.get("runner") == "custom-main"
          and entry.get("minimum_checks") == 6 and count == 140,
          f"манифест: test_monitor_selftest.py custom-main minimum_checks 6, "
          f"Python {count}/140")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
