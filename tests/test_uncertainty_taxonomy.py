"""E-0137 UNCERTAINTY-TAXONOMY-R1 (№65, EPI-09, блок Л): таксономия информационного состояния.

RED на baseline 1842370 (прогноз prereg — 0/6): все шесть красные отсутствием
инструментации среза — прибора bin/uncertainty_taxonomy.py нет, записей
lab/uncertainty/ нет, манифест 116 не содержит suite.

GREEN 6/6: прибор в дереве (self-test 10/10, 8 негативных пойманы), песочница
--check (полный набор полей зелёный, пропуск subject красный), статусная
матрица (KNOWN без evidence → red; ASSUMED с basis без evidence → зелёный —
честная предпосылка, не апгрейд), CONFLICTED (1 источник → red,
восстановление негатива перед позитивом, 2 источника → зелёный — урок №60),
правила R2/R4 (поле прав allowed → red; UNOBSERVABLE + violation_absent →
red), манифест 119 (custom-main).

Структура: def main() + __main__-гейт — контракт custom-main манифеста тестов.

Запуск: python3 tests/test_uncertainty_taxonomy.py (чистый Python, cargo не нужен).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "uncertainty_taxonomy.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=str(cwd), capture_output=True,
                          text=True, timeout=300, encoding="utf-8", errors="replace")


def rec(status: str = "KNOWN", **over) -> dict:
    r: dict = {
        "assessment_id": "UNC-0001",
        "subject": "мини-утверждение песочницы suite",
        "status": status,
        "uncertainty_type": "epistemic",
        "limitations": ["оценка песочницы suite"],
    }
    if status in ("KNOWN", "INFERRED"):
        r["evidence"] = [{"kind": "test", "ref": "tests/sandbox",
                          "note": "прогон песочницы"}]
    if status == "INFERRED":
        r["basis"] = "вывод из фактов песочницы"
    if status == "ASSUMED":
        r["basis"] = "явная предпосылка песочницы"
    if status == "CONFLICTED":
        r["sources"] = ["источник 1", "источник 2"]
        r["conflict"] = "противоречие песочницы"
    if status == "UNOBSERVABLE":
        r["observation_mechanism"] = "механизм наблюдения песочницы"
    r.update(over)
    return r


def put(d: Path, r: dict) -> Path:
    p = d / (str(r["assessment_id"]) + ".json")
    p.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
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
        check(ok, f"прибор uncertainty_taxonomy.py: self-test 10/10 rc=0 "
                  f"(rc={proc.returncode})")
    else:
        check(False, "прибор bin/uncertainty_taxonomy.py существует (fail-closed)")

    # 2. песочница: полный набор зелёный, пропуск subject красный
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="unc-suite-") as base:
            d = Path(base)
            put(d, rec())
            ok_full = probe(d).returncode == 0
            r = rec()
            r.pop("subject")
            put(d, r)
            ok_missing = probe(d).returncode != 0
            check(ok_full and ok_missing,
                  f"песочница: полный набор зелёный ({ok_full}), "
                  f"пропуск subject красный ({ok_missing})")
    else:
        check(False, "песочница --check: прибор существует (fail-closed)")

    # 3. матрица: KNOWN без evidence → red; ASSUMED с basis без evidence → зелёный
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="unc-suite-") as base:
            d = Path(base)
            put(d, rec("KNOWN", evidence=[]))
            ok_known = probe(d).returncode != 0
        with tempfile.TemporaryDirectory(prefix="unc-suite-") as base:
            d = Path(base)
            put(d, rec("ASSUMED"))
            ok_assumed = probe(d).returncode == 0
            check(ok_known and ok_assumed,
                  f"матрица: KNOWN без evidence → red ({ok_known}); "
                  f"ASSUMED с basis без evidence → зелёный ({ok_assumed})")
    else:
        check(False, "статусная матрица: прибор существует (fail-closed)")

    # 4. CONFLICTED: 1 источник → red; восстановление → 2 источника зелёный (урок №60)
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="unc-suite-") as base:
            d = Path(base)
            put(d, rec("CONFLICTED", sources=["источник 1"]))
            ok_one = probe(d).returncode != 0
            put(d, rec("CONFLICTED"))
            ok_two = probe(d).returncode == 0
            check(ok_one and ok_two,
                  f"CONFLICTED: 1 источник → red ({ok_one}); "
                  f"восстановлен, 2 источника → зелёный ({ok_two})")
    else:
        check(False, "CONFLICTED R3: прибор существует (fail-closed)")

    # 5. правила R2/R4: поле прав → red; UNOBSERVABLE + violation_absent → red
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="unc-suite-") as base:
            d = Path(base)
            put(d, rec("KNOWN", allowed=True))
            ok_rights = probe(d).returncode != 0
        with tempfile.TemporaryDirectory(prefix="unc-suite-") as base:
            d = Path(base)
            put(d, rec("UNOBSERVABLE", violation_absent=True))
            ok_verdict = probe(d).returncode != 0
            check(ok_rights and ok_verdict,
                  f"R2: поле прав allowed → red ({ok_rights}); "
                  f"R4: UNOBSERVABLE + violation_absent → red ({ok_verdict})")
    else:
        check(False, "правила R2/R4: прибор существует (fail-closed)")

    # 6. манифест: suite зарегистрирован (custom-main), 119 Python
    entry = None
    count = None
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entry = next((row for row in data["python"]
                      if row.get("id") == "test_uncertainty_taxonomy.py"), None)
        count = len(data["python"])
    except (json.JSONDecodeError, KeyError):
        pass
    check(entry is not None and entry.get("runner") == "custom-main"
          and entry.get("minimum_checks") == 6 and count == 119,
          f"манифест: test_uncertainty_taxonomy.py custom-main minimum_checks 6, "
          f"Python {count}/119")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
