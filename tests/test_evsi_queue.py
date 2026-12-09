"""E-0145 EVSI-QUEUE-R1 (№44, M2/долг NC-011): очередь по ценности информации.

RED на baseline 1974e86a (прогноз prereg — 0/6): все шесть красные отсутствием
инструментации среза — прибора bin/evsi_queue.py нет, записей lab/evsi/ нет,
манифест 124 не содержит suite.

GREEN 6/6: прибор в дереве (self-test 10/10, 8 негативных пойманы), песочница
--check (полный набор полей зелёный, пропуск unknown_removed красный), R2
blocking (hard_constraint safety с p_flip → red; восстановление без
p_flip/impact/cost → зелёный — урок №60: восстановление негатива перед
позитивом), R2 score (hand-written priority → red; компенсация tradeoff →
red), R4/R5/R3 (вердикт-поле → red; поле прав → red; command substitution в
result_source → red), манифест 125 + живая EVSI-0001: --rank priority =
1.050000 (0.7 × 3.0 / 2.0), детерминирован.

Структура: def main() + __main__-гейт — контракт custom-main манифеста тестов.

Запуск: python3 tests/test_evsi_queue.py (чистый Python, cargo не нужен).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "evsi_queue.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=str(cwd), capture_output=True,
                          text=True, timeout=300, encoding="utf-8", errors="replace")


def rec(**over) -> dict:
    r: dict = {
        "task_id": "EVSI-0001",
        "task": {
            "name": "задача песочницы suite",
            "description": "описание задачи песочницы suite",
        },
        "unknown_removed": "неизвестное песочницы suite",
        "decision_enabled": "решение песочницы suite",
        "p_flip": 0.5,
        "impact": 2.0,
        "cost": 1.0,
        "hard_constraint": "none",
        "result_source": "",
        "calibration": {"observed_decision_changed": "pending"},
        "limitations": ["оценка песочницы suite"],
    }
    r.update(over)
    return r


def put(d: Path, r: dict) -> Path:
    p = d / (str(r["task_id"]) + ".json")
    p.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    reseal(p)
    return p


def reseal(p: Path) -> None:
    Path(str(p) + ".sha256").write_text(
        hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")


def probe(d: Path, mode: str = "--check") -> subprocess.CompletedProcess:
    return run([str(INSTRUMENT), mode, str(d)], ROOT)


def main() -> int:
    # 1. прибор существует; --self-test 10/10 rc=0 (fail-closed)
    if INSTRUMENT.exists():
        proc = run([str(INSTRUMENT), "--self-test"], ROOT)
        ok = proc.returncode == 0 and "проверок: 10; провалов: 0" in proc.stdout
        check(ok, f"прибор evsi_queue.py: self-test 10/10 rc=0 (rc={proc.returncode})")
    else:
        check(False, "прибор bin/evsi_queue.py существует (fail-closed)")

    # 2. песочница: полный набор зелёный, пропуск unknown_removed красный
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="evsi-suite-") as base:
            d = Path(base)
            put(d, rec())
            ok_full = probe(d).returncode == 0
            r = rec()
            r.pop("unknown_removed")
            put(d, r)
            ok_missing = probe(d).returncode != 0
            check(ok_full and ok_missing,
                  f"песочница: полный набор зелёный ({ok_full}), "
                  f"пропуск unknown_removed красный ({ok_missing})")
    else:
        check(False, "песочница --check: прибор существует (fail-closed)")

    # 3. R2 blocking: safety с p_flip → red; восстановление без полей → зелёный (урок №60)
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="evsi-suite-") as base:
            d = Path(base)
            r = rec()
            r["hard_constraint"] = "safety"
            put(d, r)
            ok_score_in_blocking = probe(d).returncode != 0
            r2 = rec()
            for f in ("p_flip", "impact", "cost"):
                r2.pop(f)
            r2["hard_constraint"] = "safety"
            put(d, r2)
            ok_restored = probe(d).returncode == 0
            check(ok_score_in_blocking and ok_restored,
                  f"R2: blocking с p_flip → red ({ok_score_in_blocking}); "
                  f"восстановлен, без полей → зелёный ({ok_restored})")
    else:
        check(False, "R2 blocking: прибор существует (fail-closed)")

    # 4. R2 score: hand-written priority → red; компенсация tradeoff → red
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="evsi-suite-") as base:
            d = Path(base)
            put(d, rec(priority=1.05))
            ok_priority = probe(d).returncode != 0
        with tempfile.TemporaryDirectory(prefix="evsi-suite-") as base:
            d = Path(base)
            put(d, rec(tradeoff="низкая стоимость компенсирует"))
            ok_comp = probe(d).returncode != 0
            check(ok_priority and ok_comp,
                  f"R2/R6: hand-written priority → red ({ok_priority}); "
                  f"компенсация tradeoff → red ({ok_comp})")
    else:
        check(False, "R2 score: прибор существует (fail-closed)")

    # 5. R4/R5/R3: вердикт-поле → red; поле прав → red; command substitution → red
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="evsi-suite-") as base:
            d = Path(base)
            put(d, rec(violation_absent=True))
            ok_verdict = probe(d).returncode != 0
        with tempfile.TemporaryDirectory(prefix="evsi-suite-") as base:
            d = Path(base)
            put(d, rec(allowed=True))
            ok_rights = probe(d).returncode != 0
        with tempfile.TemporaryDirectory(prefix="evsi-suite-") as base:
            d = Path(base)
            put(d, rec(result_source="$(cat /etc/passwd)"))
            ok_cmdsub = probe(d).returncode != 0
            check(ok_verdict and ok_rights and ok_cmdsub,
                  f"R4: вердикт-поле → red ({ok_verdict}); R5: поле прав → "
                  f"red ({ok_rights}); R3: command substitution → red ({ok_cmdsub})")
    else:
        check(False, "R4/R5/R3: прибор существует (fail-closed)")

    # 6. манифест: suite зарегистрирован (custom-main), 125 Python + живая EVSI-0001 --rank
    entry = None
    count = None
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entry = next((row for row in data["python"]
                      if row.get("id") == "test_evsi_queue.py"), None)
        count = len(data["python"])
    except (json.JSONDecodeError, KeyError):
        pass
    ok_manifest = (entry is not None and entry.get("runner") == "custom-main"
                   and entry.get("minimum_checks") == 6 and count == 135)
    ok_rank = False
    if INSTRUMENT.exists() and (ROOT / "lab" / "evsi" / "EVSI-0001.json").is_file():
        proc = run([str(INSTRUMENT), "--rank"], ROOT)
        ok_rank = (proc.returncode == 0
                   and "1. EVSI-0001 priority=1.050000" in proc.stdout)
    check(ok_manifest and ok_rank,
          f"манифест: test_evsi_queue.py custom-main minimum_checks 6, "
          f"Python {count}/135; живая EVSI-0001 --rank priority=1.050000 ({ok_rank})")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
