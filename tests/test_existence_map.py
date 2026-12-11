"""E-0139 EXISTENCE-MAP-R1 (№38, блок J, M1, P0): карта существования.

RED на baseline 2fdccde (прогноз prereg — 0/6): все шесть красные
отсутствием инструментации среза — прибора bin/existence_map.py нет,
записей lab/existence/ нет, манифест 118 не содержит suite.

GREEN 6/6: прибор в дереве (self-test 10/10, 8 негативных пойманы),
песочница --check (полная запись зелёная, отсутствие failure_scenario
красный — приёмка этапа 0), R2 (CLOSED без evidence → red,
восстановление негатива перед позитивом, DRAWN без evidence → зелёный),
R3 (пустые components → red), R4/R5 (вердикт-поле → red, поле прав →
red), манифест 120 (custom-main).

Структура: def main() + __main__-гейт — контракт custom-main манифеста тестов.

Запуск: python3 tests/test_existence_map.py (чистый Python, cargo не нужен).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "existence_map.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=str(cwd), capture_output=True,
                          text=True, timeout=300, encoding="utf-8", errors="replace")


def base_entry(eid: str = "EX-0001", closure: str = "CLOSED") -> dict:
    r: dict = {
        "entry_id": eid,
        "function": "критическая функция песочницы suite",
        "components": [
            {"name": "компонент suite 1", "ref": "bin/sequence_dataset.py"},
            {"name": "компонент suite 2", "ref": "lab/prereg/EXISTENCE-MAP-R1.json"},
        ],
        "mechanisms": [
            {"name": "механизм suite", "ref": "bin/seal.py verify-all"},
        ],
        "cycle_closure": closure,
        "failure_scenario": "сценарий отказа песочницы suite",
        "recovery_scenario": "сценарий восстановления песочницы suite",
        "limitations": ["оценка песочницы suite"],
    }
    if closure == "CLOSED":
        r["evidence"] = [{"kind": "test", "ref": "tests/sandbox",
                          "note": "прогон песочницы suite"}]
    return r


def put(d: Path, e: dict) -> Path:
    p = d / (str(e["entry_id"]) + ".json")
    p.write_text(json.dumps(e, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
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
        check(ok, f"прибор existence_map.py: self-test 10/10 rc=0 "
                  f"(rc={proc.returncode})")
    else:
        check(False, "прибор bin/existence_map.py существует (fail-closed)")

    # 2. песочница: полная запись зелёная, отсутствие failure_scenario красный (R1)
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="ex-suite-") as base:
            d = Path(base)
            put(d, base_entry())
            ok_full = probe(d).returncode == 0
        with tempfile.TemporaryDirectory(prefix="ex-suite-") as base:
            d = Path(base)
            e = base_entry()
            e.pop("failure_scenario")
            put(d, e)
            ok_missing = probe(d).returncode != 0
            check(ok_full and ok_missing,
                  f"песочница: полная запись зелёная ({ok_full}), "
                  f"отсутствие failure_scenario красный ({ok_missing})")
    else:
        check(False, "песочница --check: прибор существует (fail-closed)")

    # 3. R2: CLOSED без evidence → red; восстановление → DRAWN без evidence зелёный (урок №60)
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="ex-suite-") as base:
            d = Path(base)
            e = base_entry()
            e["evidence"] = []
            put(d, e)
            ok_closed_empty = probe(d).returncode != 0
            put(d, base_entry(closure="DRAWN"))
            ok_drawn = probe(d).returncode == 0
            check(ok_closed_empty and ok_drawn,
                  f"R2: CLOSED без evidence → red ({ok_closed_empty}); "
                  f"восстановлен, DRAWN без evidence → зелёный ({ok_drawn})")
    else:
        check(False, "правило R2: прибор существует (fail-closed)")

    # 4. R3: пустые components → red
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="ex-suite-") as base:
            d = Path(base)
            e = base_entry()
            e["components"] = []
            put(d, e)
            ok_empty = probe(d).returncode != 0
            check(ok_empty,
                  f"R3: components пуст → red ({ok_empty})")
    else:
        check(False, "правило R3: прибор существует (fail-closed)")

    # 5. R4/R5: вердикт-поле violation_absent → red; поле прав allowed → red
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="ex-suite-") as base:
            d = Path(base)
            e = base_entry()
            e["violation_absent"] = True
            put(d, e)
            ok_verdict = probe(d).returncode != 0
        with tempfile.TemporaryDirectory(prefix="ex-suite-") as base:
            d = Path(base)
            e = base_entry()
            e["allowed"] = True
            put(d, e)
            ok_rights = probe(d).returncode != 0
            check(ok_verdict and ok_rights,
                  f"R4: вердикт-поле violation_absent → red ({ok_verdict}); "
                  f"R5: поле прав allowed → red ({ok_rights})")
    else:
        check(False, "правила R4/R5: прибор существует (fail-closed)")

    # 6. манифест: suite зарегистрирован (custom-main), 120 Python
    entry = None
    count = None
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entry = next((row for row in data["python"]
                      if row.get("id") == "test_existence_map.py"), None)
        count = len(data["python"])
    except (json.JSONDecodeError, KeyError):
        pass
    check(entry is not None and entry.get("runner") == "custom-main"
          and entry.get("minimum_checks") == 6 and count == 147,
          f"манифест: test_existence_map.py custom-main minimum_checks 6, "
          f"Python {count}/147")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
