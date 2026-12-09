"""E-0161 NORM-PRIORITY-R1: строгий ацикличный приоритет норм ⇒ детерминированное
разрешение конфликта; цикл (приоритетов или делегирования) ⇒ детектор обязан отказать.

Задача №73 TASKS.md (блок М планов 08.12, T3): proofs/Proofs/Norms.lean — конечная
NormBase, NP1 (тотальный транзитивный строгий приоритет + уникальность id + непустые
применимые ⇒ ровно один победитель), NP2 (3-цикл: тотальна, но победителей нет),
NP3 (цикл ломает транзитивность), DEL (цикл делегирования = цикл приоритетов после
перевода). Прибор bin/norms_priority.py зеркалит семантику вычислимо (двойная
реализация — суть среза), обязан отказывать fail-closed на циклах/ничьих/
дубликатах id (N/A ≠ PASS). lex superior/specialis/posterior — доктринальные
мета-правила, юридическая сила не заявляется.

RED TOOL-ABSENT @ bf43721 (research/outputs/NORM-PRIORITY-R1-RED.txt):
на baseline нет ни прибора, ни Norms.lean, ни entry манифеста —
прогноз 0/6 rc=1 честно по прецеденту E-0139/E-0146 (RED ровно 0/6): MOD_OK-гвард
красит T5 отсутствием модуля без traceback; T1-T4 красят отсутствием прибора
(subprocess по несуществующему файлу — гвард exists, не исключение); T6 — манифест
baseline насчитывает меньше Python-тестов, entry нет.

GREEN: T1 живое --check rc=0 (маркеры итога, пин тулчейна, примеров 6); T2
мини-дерево без Norms.lean → красный «нет proofs/Proofs/Norms.lean» (fail-closed);
T3 агрегат без import Proofs.Norms → красный «не импортирует» (сирота
check_lean_imports); T4 пример с дубликатом id при ожидании ok → красный
«дубликат» (детектор не воспроизводит); T5 детектор напрямую: cycle3 → отказ
«цикл», translated delCycle3 → отказ «цикл» (DEL тем же детектором), ацикличная
база → победители n-1; T6 манифест 141 + entry test_norms_priority_r1.py
(minimum_checks 6, runner custom-main, после test_monitor_selftest.py) + статика
файла прибора: нет socket/urllib/requests/http, нет хардкода путей lake
(HOME=/root объявлен дисциплиной блока М, lake из PATH).

Запуск: python tests/test_norms_priority_r1.py
Windows и POSIX: без сети, без сборки (lake — батарея среза и CI-джоба lean);
мутации — temp-корни мини-деревьев; прибор вызывается subprocess и importlib.
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "bin" / "norms_priority.py"
NORMS = ROOT / "proofs" / "Proofs" / "Norms.lean"
MANIFEST = ROOT / "tests" / "test-manifest.json"
EXPECTED_MANIFEST_PYTHON = 141
ENTRY_ID = "test_norms_priority_r1.py"

RESULTS: list[tuple[bool, str]] = []


def check(ok: bool, name: str) -> None:
    RESULTS.append((bool(ok), name))


def run_tool(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOL), "--check", str(root)],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)


FIXTURE_NORMS = """module
namespace Norms
public structure Norm where
  id : String
  applies : Bool
  higher : List String
  delegates : List String
public def beats (a b : Norm) : Bool :=
  a.applies && b.applies && a.higher.contains b.id
public def cycle3 : Base :=
  [ { id := "n-a", applies := true, higher := ["n-b"], delegates := [] },
    { id := "n-b", applies := true, higher := ["n-c"], delegates := [] },
    { id := "n-c", applies := true, higher := ["n-a"], delegates := [] } ]
public def delCycle3 : Base :=
  [ { id := "d-a", applies := true, higher := [], delegates := ["d-b"] },
    { id := "d-b", applies := true, higher := [], delegates := ["d-c"] },
    { id := "d-c", applies := true, higher := [], delegates := ["d-a"] } ]
public theorem np1_deterministic : True := trivial
public theorem np2_cycle_no_unique_winner : True := trivial
public theorem np3_cycle_breaks_transitivity : True := trivial
public theorem del_cycle_no_unique_winner : True := trivial
public theorem cycle3_total : True := trivial
public theorem delCycle3_translated_total : True := trivial
end Norms
"""

FIXTURE_EXAMPLES = {
    "schema": "norms-priority-examples/1",
    "examples": [
        {"name": "acyclic-two",
         "base": [{"id": "n-1", "applies": True, "higher": ["n-2"], "delegates": []},
                  {"id": "n-2", "applies": True, "higher": [], "delegates": []}],
         "expect": {"verdict": "ok", "winners": ["n-1"]}},
        {"name": "cycle3",
         "base": [{"id": "n-a", "applies": True, "higher": ["n-b"], "delegates": []},
                  {"id": "n-b", "applies": True, "higher": ["n-c"], "delegates": []},
                  {"id": "n-c", "applies": True, "higher": ["n-a"], "delegates": []}],
         "expect": {"verdict": "refuse", "reason_contains": "цикл"}},
        {"name": "delCycle3-translated",
         "base": [{"id": "d-a", "applies": True, "higher": [], "delegates": ["d-b"]},
                  {"id": "d-b", "applies": True, "higher": [], "delegates": ["d-c"]},
                  {"id": "d-c", "applies": True, "higher": [], "delegates": ["d-a"]}],
         "translate": True,
         "expect": {"verdict": "refuse", "reason_contains": "цикл"}},
    ],
}

BROKEN_EXAMPLES = dict(FIXTURE_EXAMPLES)
BROKEN_EXAMPLES["examples"] = list(FIXTURE_EXAMPLES["examples"]) + [
    {"name": "dup-ok-expected",
     "base": [{"id": "n-dup", "applies": True, "higher": [], "delegates": []},
              {"id": "n-dup", "applies": True, "higher": [], "delegates": []}],
     "expect": {"verdict": "ok", "winners": ["n-dup"]}},
]


def make_root(tmp: Path, norms: str | None = FIXTURE_NORMS,
              agg_import: bool = True, examples: dict | None = None) -> Path:
    root = tmp / "root"
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    if norms is not None:
        (root / "proofs" / "Proofs" / "Norms.lean").write_text(norms, encoding="utf-8")
    agg = "import Proofs.Policy\n" + ("import Proofs.Norms\n" if agg_import else "")
    (root / "proofs" / "Proofs.lean").write_text(agg, encoding="utf-8")
    (root / "proofs" / "lakefile.toml").write_text(
        'name = "proofs"\ndefaultTargets = ["Proofs"]\n\n[[lean_lib]]\nname = "Proofs"\n',
        encoding="utf-8")
    (root / "proofs" / "lake-manifest.json").write_text(
        '{"version": "1.3.0", "packages": [], "name": "proofs"}\n', encoding="utf-8")
    (root / "proofs" / "lean-toolchain").write_text(
        "leanprover/lean4:v4.36.0-rc2\n", encoding="utf-8")
    (root / "lab" / "tools" / "norms-priority-examples.json").write_text(
        json.dumps(examples if examples is not None else FIXTURE_EXAMPLES,
                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return root


def t1_live_check() -> None:
    if not TOOL.is_file():
        check(False, "T1 живое --check: прибора bin/norms_priority.py нет (baseline)")
        return
    p = run_tool(ROOT)
    ok = (p.returncode == 0 and "итог: --check OK" in p.stdout
          and "пин тулчейна" in p.stdout)
    check(ok, f"T1 живое --check rc=0 (rc={p.returncode})")


def t2_no_norms() -> None:
    if not TOOL.is_file():
        check(False, "T2 Norms.lean отсутствует → красный: прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="npr-t2-") as td:
        root = make_root(Path(td), norms=None)
        p = run_tool(root)
        check(p.returncode != 0 and "нет proofs/Proofs/Norms.lean" in p.stdout,
              f"T2 Norms.lean отсутствует → красный fail-closed (rc={p.returncode})")


def t3_aggregate_no_import() -> None:
    if not TOOL.is_file():
        check(False, "T3 агрегат без импорта → красный: прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="npr-t3-") as td:
        root = make_root(Path(td), agg_import=False)
        p = run_tool(root)
        check(p.returncode != 0 and "не импортирует Proofs.Norms" in p.stdout,
              f"T3 агрегат без import Proofs.Norms → красный (rc={p.returncode})")


def t4_broken_examples() -> None:
    if not TOOL.is_file():
        check(False, "T4 дубликат id в примере → красный: прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="npr-t4-") as td:
        root = make_root(Path(td), examples=BROKEN_EXAMPLES)
        p = run_tool(root)
        check(p.returncode != 0 and "дубликат" in p.stdout,
              f"T4 пример с дубликатом id при ожидании ok → красный (rc={p.returncode})")


def t5_detector() -> None:
    try:
        spec = importlib.util.spec_from_file_location("norms_priority", TOOL)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception:
        check(False, "T5 детектор обязан отказать на цикле: модуль прибора не "
                     "загружается (baseline — прибора нет)")
        return
    cycle = FIXTURE_EXAMPLES["examples"][1]["base"]
    v1, d1 = mod.detect(cycle)
    ok_cycle = v1 == "refuse" and "цикл" in d1
    dele = FIXTURE_EXAMPLES["examples"][2]["base"]
    v2, d2 = mod.detect(mod.translated(dele))
    ok_del = v2 == "refuse" and "цикл" in d2
    acyclic = FIXTURE_EXAMPLES["examples"][0]["base"]
    ids = [n["id"] for n in mod.winners(acyclic)]
    check(ok_cycle and ok_del and ids == ["n-1"],
          f"T5 детектор: цикл приоритетов → отказ «цикл» ({ok_cycle}), "
          f"DEL-перевод → отказ того же детектора ({ok_del}), "
          f"ацикличная база → победители {ids}")


def t6_manifest_static() -> None:
    problems: list[str] = []
    if not MANIFEST.is_file():
        check(False, "T6 манифест: нет tests/test-manifest.json (baseline?)")
        return
    data = json.loads(MANIFEST.read_text(encoding="utf-8", errors="replace"))
    py = data.get("python", [])
    if len(py) != EXPECTED_MANIFEST_PYTHON:
        problems.append(f"python-entries {len(py)} ≠ {EXPECTED_MANIFEST_PYTHON}")
    entry = next((e for e in py if e.get("id") == ENTRY_ID), None)
    if entry is None:
        problems.append(f"нет entry {ENTRY_ID}")
    else:
        if entry.get("minimum_checks") != 6:
            problems.append(f"minimum_checks {entry.get('minimum_checks')} ≠ 6")
        if entry.get("runner") != "custom-main":
            problems.append(f"runner {entry.get('runner')} ≠ custom-main")
        if entry.get("path") != f"tests/{ENTRY_ID}":
            problems.append(f"path {entry.get('path')} неверен")
    idx_selftest = next((i for i, e in enumerate(py)
                         if e.get("id") == "test_monitor_selftest.py"), None)
    idx_ours = next((i for i, e in enumerate(py) if e.get("id") == ENTRY_ID), None)
    if idx_selftest is None or idx_ours is None or idx_ours != idx_selftest + 1:
        problems.append("entry не сразу после test_monitor_selftest.py")
    if TOOL.is_file():
        src = TOOL.read_text(encoding="utf-8", errors="replace")
        for bad in ("socket", "urllib", "requests", "http.client"):
            if bad in src:
                problems.append(f"статика: прибор несёт {bad}")
        if re.search(r"/root/\.elan|\.elan/toolchains", src):
            problems.append("статика: хардкод путей lake/elan в приборе (lake из PATH)")
    else:
        problems.append("прибора нет (baseline)")
    check(not problems, "T6 манифест 141 + entry + статика прибора"
          + ("" if not problems else ": " + "; ".join(problems)))


def main() -> int:
    t1_live_check()
    t2_no_norms()
    t3_aggregate_no_import()
    t4_broken_examples()
    t5_detector()
    t6_manifest_static()
    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, name in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {name}")
    print(f"итог: {len(RESULTS) - failed}/6")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
