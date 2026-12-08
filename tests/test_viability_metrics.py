"""E-0140 VIABILITY-METRICS-R1 (№39, блок J, этап 1, P0): модель жизнеспособности.

RED на baseline 3445965 (прогноз prereg — 0/6): все шесть красные
отсутствием инструментации среза — прибора bin/viability_metrics.py нет,
моделей lab/viability/ нет, манифест 119 не содержит suite.

GREEN 6/6: прибор в дереве (self-test 10/10, 8 негативных пойманы),
песочница --check (полная модель зелёная, отсутствие показателя
красный — приёмка этапа 1), R3 (4 измерения → red, восстановление,
5 → зелёный), R2 (score-поле total → red; компенсация tradeoff → red —
полезность не компенсирует нарушение безопасности), R4/R5 (вердикт-поле
→ red, поле прав → red), манифест 120 (custom-main).

Структура: def main() + __main__-гейт — контракт custom-main манифеста тестов.

Запуск: python3 tests/test_viability_metrics.py (чистый Python, cargo не нужен).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "viability_metrics.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=str(cwd), capture_output=True,
                          text=True, timeout=300, encoding="utf-8", errors="replace")


def base_model(mid: str = "VM-0001") -> dict:
    return {
        "model_id": mid,
        "function": "контур песочницы suite",
        "dimensions": [
            {"key": "S", "name": "безопасность suite",
             "operational_definition": "определение S suite",
             "admissible_set": "допустимое S suite"},
            {"key": "I", "name": "целостность suite",
             "operational_definition": "определение I suite",
             "admissible_set": "допустимое I suite"},
            {"key": "R", "name": "восстановимость suite",
             "operational_definition": "определение R suite",
             "admissible_set": "допустимое R suite"},
            {"key": "C", "name": "продолжение suite",
             "operational_definition": "определение C suite",
             "admissible_set": "допустимое C suite"},
            {"key": "U", "name": "полезность suite",
             "operational_definition": "определение U suite",
             "admissible_set": "допустимое U suite"},
        ],
        "metrics": [
            {"name": "availability",
             "definition": "определение availability suite",
             "calculation": "метод: счёт прогонов (идентификатор)",
             "unit": "доля (0..1)"},
            {"name": "recovery_time",
             "definition": "определение recovery_time suite",
             "calculation": "метод: разница времён (идентификатор)",
             "unit": "минуты"},
            {"name": "recovery_probability",
             "definition": "определение recovery_probability suite",
             "calculation": "метод: пары красный-фикс (идентификатор)",
             "unit": "доля (0..1)"},
            {"name": "constraint_coverage",
             "definition": "определение constraint_coverage suite",
             "calculation": "метод: сводка гейтов (идентификатор)",
             "unit": "доля (0..1)"},
            {"name": "rollback_success",
             "definition": "определение rollback_success suite",
             "calculation": "метод: счёт контролов клона (идентификатор)",
             "unit": "доля (0..1)"},
        ],
        "limitations": ["оценка песочницы suite"],
    }


def put(d: Path, m: dict) -> Path:
    p = d / (str(m["model_id"]) + ".json")
    p.write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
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
        check(ok, f"прибор viability_metrics.py: self-test 10/10 rc=0 "
                  f"(rc={proc.returncode})")
    else:
        check(False, "прибор bin/viability_metrics.py существует (fail-closed)")

    # 2. песочница: полная модель зелёная, отсутствие показателя красный (R1)
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="vm-suite-") as base:
            d = Path(base)
            put(d, base_model())
            ok_full = probe(d).returncode == 0
        with tempfile.TemporaryDirectory(prefix="vm-suite-") as base:
            d = Path(base)
            m = base_model()
            m["metrics"] = [x for x in m["metrics"] if x["name"] != "recovery_time"]
            put(d, m)
            ok_missing = probe(d).returncode != 0
            check(ok_full and ok_missing,
                  f"песочница: полная модель зелёная ({ok_full}), "
                  f"отсутствие показателя красный ({ok_missing})")
    else:
        check(False, "песочница --check: прибор существует (fail-closed)")

    # 3. R3: 4 измерения → red; восстановлен, 5 → зелёный (урок №60)
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="vm-suite-") as base:
            d = Path(base)
            m = base_model()
            m["dimensions"] = [x for x in m["dimensions"] if x["key"] != "U"]
            put(d, m)
            ok_four = probe(d).returncode != 0
            put(d, base_model())
            ok_five = probe(d).returncode == 0
            check(ok_four and ok_five,
                  f"R3: 4 измерения → red ({ok_four}); "
                  f"восстановлен, 5 измерений → зелёный ({ok_five})")
    else:
        check(False, "правило R3: прибор существует (fail-closed)")

    # 4. R2: score-поле total → red; компенсация tradeoff → red
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="vm-suite-") as base:
            d = Path(base)
            m = base_model()
            m["total"] = 0.9
            put(d, m)
            ok_score = probe(d).returncode != 0
        with tempfile.TemporaryDirectory(prefix="vm-suite-") as base:
            d = Path(base)
            m = base_model()
            m["tradeoff"] = "U компенсирует S"
            put(d, m)
            ok_comp = probe(d).returncode != 0
            check(ok_score and ok_comp,
                  f"R2: score-поле total → red ({ok_score}); "
                  f"компенсация tradeoff → red ({ok_comp})")
    else:
        check(False, "правило R2: прибор существует (fail-closed)")

    # 5. R4/R5: вердикт-поле violation_absent → red; поле прав allowed → red
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="vm-suite-") as base:
            d = Path(base)
            m = base_model()
            m["violation_absent"] = True
            put(d, m)
            ok_verdict = probe(d).returncode != 0
        with tempfile.TemporaryDirectory(prefix="vm-suite-") as base:
            d = Path(base)
            m = base_model()
            m["allowed"] = True
            put(d, m)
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
                      if row.get("id") == "test_viability_metrics.py"), None)
        count = len(data["python"])
    except (json.JSONDecodeError, KeyError):
        pass
    check(entry is not None and entry.get("runner") == "custom-main"
          and entry.get("minimum_checks") == 6 and count == 127,
          f"манифест: test_viability_metrics.py custom-main minimum_checks 6, "
          f"Python {count}/127")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
