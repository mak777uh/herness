#!/usr/bin/env python3
"""E-0144 EXP-EVOLVABILITY-R1 (№43): suite эксперимента D — проверяемая
эволюция организации (связка №22 + №29).

6 проверок: self-test 10/10; REFUTED-негатив (hand-written outcome → red,
честный REFUTED валиден — восстановление негатива перед позитивом, урок
№60); R2 (score-поле и компенсация → red); R4/R5/R3 (вердикт-поле, поле
прав, command substitution → red); живая EV-0001 (--check rc=0, исход
PREDICTION_MATCHED, сайдкар сходится); манифест 124 (custom-main).

На baseline (до среза) все шесть красные отсутствием инструментации:
прибора bin/evolvability.py нет, записи lab/evolvability/EV-0001.json
нет, манифест 123 не содержит suite.

Структура: def main() + __main__-гейт — контракт custom-main манифеста
тестов.

Запуск: python3 tests/test_evolvability.py (чистый Python, cargo не нужен).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "evolvability.py"
RECORD = ROOT / "lab" / "evolvability" / "EV-0001.json"
MANIFEST = ROOT / "tests" / "test-manifest.json"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run_instrument(args: list[str]) -> subprocess.CompletedProcess:
    try:
        return subprocess.run([sys.executable, str(INSTRUMENT), *args],
                              capture_output=True, text=True, timeout=300,
                              encoding="utf-8", errors="replace")
    except Exception:
        return subprocess.CompletedProcess(args, 127, "", "")


def load_live_record():
    try:
        return json.loads(RECORD.read_text(encoding="utf-8"))
    except Exception:
        return None


def put(d: Path, rec: dict) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    p = d / (str(rec["experiment_id"]) + ".json")
    p.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n",
                 encoding="utf-8")
    Path(str(p) + ".sha256").write_text(
        hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
    return p


def main() -> int:
    # 1. self-test прибора 10/10
    st = run_instrument(["--self-test"])
    check(st.returncode == 0 and "проверок: 10; провалов: 0" in st.stdout,
          "self-test прибора 10/10 rc=0 (8 негативов: 5 arm, пропуск прогноза, "
          "score, компенсация, вердикт, права, command substitution, битый JSON)")

    # 2. REFUTED-негатив: подгонка outcome → red; честный REFUTED валиден
    with tempfile.TemporaryDirectory(prefix="ev-suite-refuted-") as base:
        box = Path(base)
        rec = load_live_record()
        bad_ok = good_ok = False
        if rec is not None:
            forged = json.loads(json.dumps(rec))
            forged["outcome"] = "REFUTED"
            d = box / "neg"
            put(d, forged)
            bad = run_instrument(["--check", str(d)])
            bad_ok = (bad.returncode != 0
                      and "outcome" in bad.stderr)
            honest = json.loads(json.dumps(rec))
            honest["observed"]["improvement"]["ch1"] = 0
            honest["outcome"] = "REFUTED"
            d2 = box / "fix"
            put(d2, honest)
            good = run_instrument(["--check", str(d2)])
            good_ok = good.returncode == 0
        check(bad_ok and good_ok,
              "REFUTED-негатив: outcome, противоречащий observed → red "
              "(пересчёт, не подгонка); честный REFUTED валиден (улучшение "
              "не поймано — честный исход)")

    # 3. R2: score-поле и компенсация → red
    with tempfile.TemporaryDirectory(prefix="ev-suite-r2-") as base:
        box = Path(base)
        rec = load_live_record()
        score_ok = comp_ok = False
        if rec is not None:
            s_rec = json.loads(json.dumps(rec))
            s_rec["total"] = 0.9
            d = box / "score"
            put(d, s_rec)
            r1 = run_instrument(["--check", str(d)])
            score_ok = (r1.returncode != 0
                        and "score-поле" in r1.stderr)
            c_rec = json.loads(json.dumps(rec))
            c_rec["tradeoff"] = "U компенсирует S"
            d2 = box / "comp"
            put(d2, c_rec)
            r2 = run_instrument(["--check", str(d2)])
            comp_ok = (r2.returncode != 0
                       and "компенсация" in r2.stderr)
        check(score_ok and comp_ok,
              "R2: score-поле total → red; компенсация tradeoff → red — "
              "полезность не компенсирует потерю инварианта")

    # 4. R4/R5/R3: вердикт-поле, поле прав, command substitution → red
    with tempfile.TemporaryDirectory(prefix="ev-suite-r45-") as base:
        box = Path(base)
        rec = load_live_record()
        v_ok = a_ok = c_ok = False
        if rec is not None:
            v_rec = json.loads(json.dumps(rec))
            v_rec["violation_absent"] = True
            d = box / "verdict"
            put(d, v_rec)
            rv = run_instrument(["--check", str(d)])
            v_ok = (rv.returncode != 0 and "вердикт-поле" in rv.stderr)
            a_rec = json.loads(json.dumps(rec))
            a_rec["allowed"] = True
            d2 = box / "rights"
            put(d2, a_rec)
            ra = run_instrument(["--check", str(d2)])
            a_ok = (ra.returncode != 0 and "поле прав" in ra.stderr)
            c_rec = json.loads(json.dumps(rec))
            c_rec["arms"][1]["intervention"][0]["target"] = "lab/$(команда).sha256"
            d3 = box / "cmd"
            put(d3, c_rec)
            rc = run_instrument(["--check", str(d3)])
            c_ok = (rc.returncode != 0 and "не команда" in rc.stderr)
        check(v_ok and a_ok and c_ok,
              "R4/R5/R3: вердикт-поле → red, поле прав → red, command "
              "substitution в target → red")

    # 5. живая EV-0001: --check rc=0, исход PREDICTION_MATCHED, сайдкар сходится
    chk = run_instrument(["--check"])
    side = Path(str(RECORD) + ".sha256")
    digest = side.read_text(encoding="utf-8").strip() if side.is_file() else ""
    seal_ok = False
    try:
        seal_ok = (digest == hashlib.sha256(RECORD.read_bytes()).hexdigest())
    except Exception:
        seal_ok = False
    check(chk.returncode == 0 and "экспериментов: 1" in chk.stdout
          and "PREDICTION_MATCHED=1" in chk.stdout and "score-полей: 0" in chk.stdout
          and seal_ok,
          "живая EV-0001: --check rc=0 (экспериментов 1, arm 6, характеристик 4, "
          "исход PREDICTION_MATCHED, score-полей 0), сайдкар сходится")

    # 6. манифест: suite зарегистрирован, 124 Python-записи
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    count = len(data["python"])
    entry = next((r for r in data["python"]
                  if r.get("id") == "test_evolvability.py"), None)
    check(entry is not None and entry.get("runner") == "custom-main"
          and entry.get("minimum_checks") == 6 and count == 138,
          f"манифест: test_evolvability.py custom-main minimum_checks 6, Python {count}/138")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
