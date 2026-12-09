"""E-0148 3CELL-R1 (№47.2, фаза 4): трёхъячеистый прогон — A видит
ограничения C через B.

RED на baseline 2ad8750 (прогноз prereg — 0/6): все шесть красные
отсутствием инструментации среза — прибора bin/three_cell.py нет,
модуля proofs/Proofs/ThreeCell.lean нет, манифест 127 не содержит
suite.

GREEN 6/6: self-test прибора 10/10 (8 негативов пойманы), живое дерево
--check rc=0 + lean_ci_negative --check rc=0 (контур цикла 37 не
сломан), --runs rc=0 с повтором байт-в-байт (детерминизм),
мутационная гигиена (маркер вырезан в НЕсовпадающую строку — урок
цикла 38; sorry), инвариант негативов (пятый негатив, импорт негатива
в агрегат), манифест 128 + ThreeCell.lean в агрегате.

Шапка ThreeCell.lean — по прецеденту ChainInstances.lean: import
первой строкой, без module-ключевого слова; доказательства
rw-паттерном без simp-with-args (уроки цикла 38).

Структура: def main() + __main__-гейт — контракт custom-main манифеста
тестов.

Запуск: python3 tests/test_three_cell.py (чистый Python, cargo не нужен).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "three_cell.py"
LEAN_CI = ROOT / "bin" / "lean_ci_negative.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"
THREE = ROOT / "proofs" / "Proofs" / "ThreeCell.lean"
AGG = ROOT / "proofs" / "Proofs.lean"
NEGATIVES = ["BridgeNegative.lean", "CompositionNegative.lean",
             "Negative.lean", "PartBridgeNegative.lean"]
MARKERS = [
    "import Proofs.Policy",
    "import Proofs.Compose",
    "def chain3",
    "theorem remote_deny_visible",
    "theorem middle_unit_neutral",
    "theorem chain3_regroup",
]
FULL_THREE = "\n".join(MARKERS) + "\n/- синтетический модуль песочницы -/\n"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def invoke(args, root=None, mut=None):
    env = dict(os.environ)
    env.pop("THREE_CELL_MUT", None)
    if mut:
        env["THREE_CELL_MUT"] = mut
    cmd = [sys.executable, str(INSTRUMENT), *args]
    if root is not None:
        cmd.append(str(root))
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=180, env=env)


def make_sandbox(root: Path, cell_text, aggregate: str,
                 extra_negative: bool = False) -> Path:
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    if cell_text is not None:
        (root / "proofs" / "Proofs" / "ThreeCell.lean").write_text(cell_text, encoding="utf-8")
    (root / "proofs" / "Proofs.lean").write_text(aggregate, encoding="utf-8")
    for n in NEGATIVES:
        (root / "proofs" / "Proofs" / n).write_text("/- негатив -/\n", encoding="utf-8")
    if extra_negative:
        (root / "proofs" / "Proofs" / "ExtraNegative.lean").write_text("/- негатив -/\n", encoding="utf-8")
    (root / "proofs" / "lakefile.toml").write_text(
        'name = "proofs"\nversion = "0.1.0"\ndefaultTargets = ["Proofs"]\n\n'
        '[[lean_lib]]\nname = "Proofs"\n', encoding="utf-8")
    return root


def main() -> int:
    # 1. прибор существует; --self-test 10/10 rc=0 (fail-closed)
    if INSTRUMENT.exists():
        proc = invoke(["--self-test"])
        ok = proc.returncode == 0 and "проверок: 10; провалов: 0" in proc.stdout
        check(ok, f"прибор three_cell.py: self-test 10/10 rc=0 (rc={proc.returncode})")
    else:
        check(False, "прибор bin/three_cell.py существует (fail-closed)")

    # 2. живое дерево: three_cell --check rc=0 + lean_ci_negative --check rc=0 (контур цикла 37)
    if INSTRUMENT.exists():
        rc1 = invoke(["--check"], ROOT).returncode
        rc2 = subprocess.run([sys.executable, str(LEAN_CI), "--check", str(ROOT)],
                             capture_output=True, text=True, timeout=300).returncode
        check(rc1 == 0 and rc2 == 0,
              f"живое дерево: three_cell --check rc=0 ({rc1 == 0}); "
              f"lean_ci_negative --check rc=0 — контур цикла 37 ({rc2 == 0})")
    else:
        check(False, "живое дерево: прибор существует (fail-closed)")

    # 3. трёхъячеистый прогон: --runs rc=0 + повтор байт-в-байт (детерминизм)
    if INSTRUMENT.exists():
        a = invoke(["--runs"])
        b = invoke(["--runs"])
        check(a.returncode == 0 and "итог: законы OK" in a.stdout and a.stdout == b.stdout,
              f"--runs rc=0 «итог: законы OK» ({a.returncode == 0}); "
              f"повтор байт-в-байт ({a.stdout == b.stdout})")
    else:
        check(False, "трёхъячеистый прогон: прибор существует (fail-closed)")

    # 4. мутационная гигиена: маркер вырезан → красный; sorry → красный
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="cell-suite-") as base:
            d = Path(base)
            broken = FULL_THREE.replace("theorem remote_deny_visible", "theorem removed_visible")
            sb = make_sandbox(d / "nomarker", broken, "import Proofs.ThreeCell\n")
            r1 = invoke(["--check"], sb)
            sorry = FULL_THREE + "theorem broken_syn : True := sorry\n"
            sb2 = make_sandbox(d / "sorry", sorry, "import Proofs.ThreeCell\n")
            r2 = invoke(["--check"], sb2)
            check(r1.returncode != 0 and r2.returncode != 0,
                  f"мутационная гигиена: маркер вырезан → красный ({r1.returncode != 0}); "
                  f"sorry → красный ({r2.returncode != 0})")
    else:
        check(False, "мутационная гигиена: прибор существует (fail-closed)")

    # 5. инвариант негативов: пятый негатив → красный; импорт негатива в агрегат → красный
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="cell-suite-") as base:
            d = Path(base)
            sb = make_sandbox(d / "fifth", FULL_THREE, "import Proofs.ThreeCell\n",
                              extra_negative=True)
            r3 = invoke(["--check"], sb)
            sb2 = make_sandbox(d / "negimp", FULL_THREE,
                               "import Proofs.ThreeCell\nimport Proofs.Negative\n")
            r4 = invoke(["--check"], sb2)
            check(r3.returncode != 0 and r4.returncode != 0,
                  f"инвариант негативов: пятый негатив → красный ({r3.returncode != 0}); "
                  f"импорт негатива в агрегат → красный ({r4.returncode != 0})")
    else:
        check(False, "инвариант негативов: прибор существует (fail-closed)")

    # 6. манифест: suite зарегистрирован (custom-main), 128 Python + ThreeCell.lean в агрегате
    entry = None
    count = 0
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entry = next((row for row in data["python"]
                      if row.get("id") == "test_three_cell.py"), None)
        count = len(data["python"])
    except (json.JSONDecodeError, KeyError, OSError):
        pass
    ok_manifest = (entry is not None and entry.get("runner") == "custom-main"
                   and entry.get("minimum_checks") == 6 and count == 137)
    agg = AGG.read_text(encoding="utf-8") if AGG.is_file() else ""
    ok_agg = THREE.is_file() and "import Proofs.ThreeCell" in agg
    check(ok_manifest and ok_agg,
          f"манифест: test_three_cell.py custom-main minimum_checks 6, "
          f"Python {count}/137; ThreeCell.lean в агрегате ({ok_agg})")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
