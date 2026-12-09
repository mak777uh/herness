"""E-0150 REFINEMENT-CLOSURE-R1 (№48, дополнение к №25): glob-матчинг
внутри Lean-ядра. Refinement gap (Policy.lean: точное совпадение; код
посредника: шаблоны **/star/!/схемы/dot-отказ) закрывается переносом
матчера в Lean-модель; точное совпадение остаётся частным случаем.

RED на baseline 31a3410 (прогноз prereg — 0/6): все шесть красные
отсутствием инструментации среза — прибора bin/match_gate.py нет,
Match.lean нет, манифест 129 не содержит suite.

GREEN 6/6: self-test прибора 11/11 (4 мутанта exact/bypass/implicit/
empty + 5 fail-closed пойманы), живое дерево --check rc=0 +
lean_ci_negative --check rc=0 (контур цикла 37 не сломан), --runs rc=0
с повтором байт-в-байт и строкой доли отсеянного 58/72 (мера фильтрации
публикуется, не только успех), мутационная гигиена (маркер вырезан в
НЕсовпадающую строку — урок цикла 38; sorry), инвариант негативов
(пятый негатив, импорт негатива в агрегат), манифест 130 + rename на
живом дереве (respond_body_eq в Bridge.lean и bin/bridge_lean.py,
token_not_in_body отсутствует в обоих).

Структура: def main() + __Main__-гейт — контракт custom-main манифеста
тестов.

Запуск: python3 tests/test_match_gate.py (чистый Python, cargo не нужен).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "match_gate.py"
LEAN_CI = ROOT / "bin" / "lean_ci_negative.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"
MATCH = ROOT / "proofs" / "Proofs" / "Match.lean"
AGG = ROOT / "proofs" / "Proofs.lean"
BRIDGE = ROOT / "proofs" / "Proofs" / "Bridge.lean"
BRIDGE_LEAN = ROOT / "bin" / "bridge_lean.py"
NEGATIVES = ["BridgeNegative.lean", "CompositionNegative.lean",
             "Negative.lean", "PartBridgeNegative.lean"]
MARKERS = [
    "import Proofs.Policy",
    "theorem glob_match_refl",
    "theorem deny_beats_allow_glob",
    "theorem no_allow_means_denied_glob",
    "theorem empty_policy_denies_glob",
]
FULL_MATCH = "\n".join(MARKERS) + "\n/- синтетический модуль песочницы -/\n"
FULL_BRIDGE = "theorem respond_body_eq (cfg : String) (body : String) : True := trivial\n"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def invoke(args, root=None, mut=None):
    env = dict(os.environ)
    env.pop("MATCH_GATE_MUT", None)
    if mut:
        env["MATCH_GATE_MUT"] = mut
    cmd = [sys.executable, str(INSTRUMENT), *args]
    if root is not None:
        cmd.append(str(root))
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=180, env=env)


def make_sandbox(root: Path, mod_text, aggregate: str,
                 extra_negative: bool = False) -> Path:
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    if mod_text is not None:
        (root / "proofs" / "Proofs" / "Match.lean").write_text(mod_text, encoding="utf-8")
    (root / "proofs" / "Proofs" / "Bridge.lean").write_text(FULL_BRIDGE, encoding="utf-8")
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
    # 1. прибор существует; --self-test 11/11 rc=0 (fail-closed)
    if INSTRUMENT.exists():
        proc = invoke(["--self-test"])
        ok = proc.returncode == 0 and "проверок: 11; провалов: 0" in proc.stdout
        check(ok, f"прибор match_gate.py: self-test 11/11 rc=0 (rc={proc.returncode})")
    else:
        check(False, "прибор bin/match_gate.py существует (fail-closed)")

    # 2. живое дерево: match_gate --check rc=0 + lean_ci_negative --check rc=0
    if INSTRUMENT.exists():
        rc1 = invoke(["--check"], ROOT).returncode
        rc2 = subprocess.run([sys.executable, str(LEAN_CI), "--check", str(ROOT)],
                             capture_output=True, text=True, timeout=300).returncode
        check(rc1 == 0 and rc2 == 0,
              f"живое дерево: match_gate --check rc=0 ({rc1 == 0}); "
              f"lean_ci_negative --check rc=0 — контур цикла 37 ({rc2 == 0})")
    else:
        check(False, "живое дерево: прибор существует (fail-closed)")

    # 3. матрица: --runs rc=0 + доля отсеянного + повтор байт-в-байт
    if INSTRUMENT.exists():
        a = invoke(["--runs"])
        b = invoke(["--runs"])
        check(a.returncode == 0 and "итог: законы OK" in a.stdout
              and "отсеяно: 58/72" in a.stdout and a.stdout == b.stdout,
              f"--runs rc=0 «итог: законы OK», отсеяно 58/72 публикуется "
              f"({a.returncode == 0}); повтор байт-в-байт ({a.stdout == b.stdout})")
    else:
        check(False, "матрица: прибор существует (fail-closed)")

    # 4. мутационная гигиена: маркер вырезан → красный; sorry → красный
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="match-suite-") as base:
            d = Path(base)
            broken = FULL_MATCH.replace("theorem glob_match_refl", "theorem removed_refl")
            sb = make_sandbox(d / "nomarker", broken, "import Proofs.Match\n")
            r1 = invoke(["--check"], sb)
            sorry = FULL_MATCH + "theorem broken_syn : True := sorry\n"
            sb2 = make_sandbox(d / "sorry", sorry, "import Proofs.Match\n")
            r2 = invoke(["--check"], sb2)
            check(r1.returncode != 0 and r2.returncode != 0,
                  f"мутационная гигиена: маркер вырезан → красный ({r1.returncode != 0}); "
                  f"sorry → красный ({r2.returncode != 0})")
    else:
        check(False, "мутационная гигиена: прибор существует (fail-closed)")

    # 5. инвариант негативов: пятый негатив → красный; импорт негатива → красный
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="match-suite-") as base:
            d = Path(base)
            sb = make_sandbox(d / "fifth", FULL_MATCH, "import Proofs.Match\n",
                              extra_negative=True)
            r3 = invoke(["--check"], sb)
            sb2 = make_sandbox(d / "negimp", FULL_MATCH,
                               "import Proofs.Match\nimport Proofs.Negative\n")
            r4 = invoke(["--check"], sb2)
            check(r3.returncode != 0 and r4.returncode != 0,
                  f"инвариант негативов: пятый негатив → красный ({r3.returncode != 0}); "
                  f"импорт негатива в агрегат → красный ({r4.returncode != 0})")
    else:
        check(False, "инвариант негативов: прибор существует (fail-closed)")

    # 6. манифест 130 + Match.lean в агрегате + rename на живом дереве
    entry = None
    count = 0
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entry = next((row for row in data["python"]
                      if row.get("id") == "test_match_gate.py"), None)
        count = len(data["python"])
    except (json.JSONDecodeError, KeyError, OSError):
        pass
    ok_manifest = (entry is not None and entry.get("runner") == "custom-main"
                   and entry.get("minimum_checks") == 6 and count == 141)
    agg = AGG.read_text(encoding="utf-8") if AGG.is_file() else ""
    ok_agg = MATCH.is_file() and "import Proofs.Match" in agg
    btext = BRIDGE.read_text(encoding="utf-8") if BRIDGE.is_file() else ""
    bltext = BRIDGE_LEAN.read_text(encoding="utf-8") if BRIDGE_LEAN.is_file() else ""
    ok_rename = ("respond_body_eq" in btext and "token_not_in_body" not in btext
                 and "respond_body_eq" in bltext
                 and "token_not_in_body" not in bltext)
    check(ok_manifest and ok_agg and ok_rename,
          f"манифест: test_match_gate.py custom-main minimum_checks 6, "
          f"Python {count}/141; Match.lean в агрегате ({ok_agg}); "
          f"rename на живом дереве: respond_body_eq, token_not_in_body "
          f"удалён ({ok_rename})")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
