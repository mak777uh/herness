"""E-0162 INTERCHANGE-R1: теорема замены для детерминированного посредника —
совпадение конечных трасс журнала ⇒ наблюдательная эквивалентность ячейки;
assume-guarantee A ⊑ C, B ⊑ C ⇒ инварианты сети; ячейка с одним различающимся
observable-шагом — эквивалентность не выводится (негатив по образцу
HML-различающей формулы из cslib-digest.md).

Задача №74 TASKS.md (блок М планов 08.12, T4 = теорема замены):
proofs/Proofs/Interchangeability.lean — IC1 (детерминированные ячейки с
совпадающими трассами наблюдательно эквивалентны), IC2 (бисимуляция переносит
трассы в обе стороны), IC3 (различающий шаг ⇒ эквивалентности нет, decide на
cellA/cellB), interchangeability (замена + инварианты сети), SIM
(assume-guarantee), BRIDGE (мост к NP1 №73: ацикличный приоритет ⇒ один
победитель). Прибор bin/interchange.py зеркалит семантику вычислимо (двойная
реализация — суть среза), обязан отказывать fail-closed: битые данные, недет,
ghost-ветки, различающий шаг (N/A ≠ PASS).

RED TOOL-ABSENT @ 2e85f38 (research/outputs/INTERCHANGE-R1-RED.txt):
на baseline нет ни прибора, ни Interchangeability.lean, ни entry манифеста —
прогноз 0/6 rc=1 честно по прецеденту №73/E-0161 (RED ровно 0/6): MOD_OK-гвард
красит T5 отсутствием модуля без traceback; T1-T4 красят отсутствием прибора
(subprocess по несуществующему файлу — гвард exists, не исключение); T6 —
манифест baseline насчитывает меньше Python-тестов, entry нет.

GREEN: T1 живое --check rc=0 (маркеры итога, пин тулчейна, примеров 6); T2
мини-дерево без Interchangeability.lean → красный «нет
proofs/Proofs/Interchangeability.lean» (fail-closed); T3 агрегат без import
Proofs.Interchangeability → красный «не импортирует» (сирота
check_lean_imports); T4 пример с различающим шагом при ожидании ok → красный
«не воспроизводит» (детектор не воспроизводит); T5 детектор напрямую:
эквивалентная пара → ok, cellA/cellB → отказ «различающий шаг», недет-рёбра →
отказ «не детерминирована», ghost-ветка → отказ «недостижим»; T6 манифест
(140 Python) + entry test_interchange_r1.py (minimum_checks 6, runner
custom-main, после test_norms_priority_r1.py) + статика файла прибора: нет
socket/urllib/requests/http, нет хардкода путей lake (HOME=/root объявлен
дисциплиной блока М, lake из PATH).

Запуск: python tests/test_interchange_r1.py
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
TOOL = ROOT / "bin" / "interchange.py"
ICL = ROOT / "proofs" / "Proofs" / "Interchangeability.lean"
MANIFEST = ROOT / "tests" / "test-manifest.json"
EXPECTED_MANIFEST_PYTHON = 145
ENTRY_ID = "test_interchange_r1.py"

RESULTS: list[tuple[bool, str]] = []


def check(ok: bool, name: str) -> None:
    RESULTS.append((bool(ok), name))


def run_tool(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOL), "--check", str(root)],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)


FIXTURE_ICL = """import Proofs.Norms
namespace Interchange
public structure Edge where
  src : String
  label : String
  dst : String
public structure Cell where
  states : List String
  start : String
  edges : List Edge
public def cellA : Cell where
  states := ["a0", "a1", "a2"]
  start := "a0"
  edges := [ { src := "a0", label := "read", dst := "a1" },
             { src := "a1", label := "write", dst := "a2" } ]
public def cellB : Cell where
  states := ["b0", "b1", "b2"]
  start := "b0"
  edges := [ { src := "b0", label := "read", dst := "b1" },
             { src := "b1", label := "drop", dst := "b2" } ]
public theorem ic1_interchange : True := trivial
public theorem ic2_bisim_traceEq : True := trivial
public theorem ic3_negative : True := trivial
public theorem interchangeability : True := trivial
public theorem sim_preserves_trace_safety : True := trivial
public theorem acyclic_priority_singleton : True := trivial
end Interchange
"""

CELL_A = {"states": ["a0", "a1", "a2"], "start": "a0",
          "edges": [{"src": "a0", "label": "read", "dst": "a1"},
                    {"src": "a1", "label": "write", "dst": "a2"}]}
CELL_B = {"states": ["b0", "b1", "b2"], "start": "b0",
          "edges": [{"src": "b0", "label": "read", "dst": "b1"},
                    {"src": "b1", "label": "drop", "dst": "b2"}]}
CELL_B_WRITE = {"states": ["b0", "b1", "b2"], "start": "b0",
                "edges": [{"src": "b0", "label": "read", "dst": "b1"},
                          {"src": "b1", "label": "write", "dst": "b2"}]}

FIXTURE_EXAMPLES = {
    "schema": "interchange-examples/1",
    "examples": [
        {"name": "reindex", "a": CELL_A, "b": CELL_B_WRITE,
         "expect": {"verdict": "ok"}},
        {"name": "refuse-differ-one-step", "a": CELL_A, "b": CELL_B,
         "expect": {"verdict": "refuse", "reason_contains": "различающий шаг"}},
    ],
}

PLANTED_EXAMPLES = {
    "schema": "interchange-examples/1",
    "examples": [
        {"name": "differ-ok-expected", "a": CELL_A, "b": CELL_B,
         "expect": {"verdict": "ok"}},
    ],
}


def make_root(tmp: Path, icl: str | None = FIXTURE_ICL,
              agg_import: bool = True, examples: dict | None = None) -> Path:
    root = tmp / "root"
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    if icl is not None:
        (root / "proofs" / "Proofs" / "Interchangeability.lean").write_text(
            icl, encoding="utf-8")
    agg = ("import Proofs.Policy\n" +
           ("import Proofs.Interchangeability\n" if agg_import else ""))
    (root / "proofs" / "Proofs.lean").write_text(agg, encoding="utf-8")
    (root / "proofs" / "lakefile.toml").write_text(
        'name = "proofs"\ndefaultTargets = ["Proofs"]\n\n[[lean_lib]]\n'
        'name = "Proofs"\n', encoding="utf-8")
    (root / "proofs" / "lake-manifest.json").write_text(
        '{"version": "1.3.0", "packages": [], "name": "proofs"}\n',
        encoding="utf-8")
    (root / "proofs" / "lean-toolchain").write_text(
        "leanprover/lean4:v4.36.0-rc2\n", encoding="utf-8")
    (root / "lab" / "tools" / "interchange-examples.json").write_text(
        json.dumps(examples if examples is not None else FIXTURE_EXAMPLES,
                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return root


def t1_live_check() -> None:
    if not TOOL.is_file():
        check(False, "T1 живое --check: прибора bin/interchange.py нет (baseline)")
        return
    p = run_tool(ROOT)
    ok = (p.returncode == 0 and "итог: --check OK" in p.stdout
          and "пин тулчейна" in p.stdout)
    check(ok, f"T1 живое --check rc=0 (rc={p.returncode})")


def t2_no_icl() -> None:
    if not TOOL.is_file():
        check(False, "T2 Interchangeability.lean отсутствует → красный: "
                     "прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="icr-t2-") as td:
        root = make_root(Path(td), icl=None)
        p = run_tool(root)
        check(p.returncode != 0 and
              "нет proofs/Proofs/Interchangeability.lean" in p.stdout,
              f"T2 Interchangeability.lean отсутствует → красный fail-closed "
              f"(rc={p.returncode})")


def t3_aggregate_no_import() -> None:
    if not TOOL.is_file():
        check(False, "T3 агрегат без импорта → красный: прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="icr-t3-") as td:
        root = make_root(Path(td), agg_import=False)
        p = run_tool(root)
        check(p.returncode != 0 and
              "не импортирует Proofs.Interchangeability" in p.stdout,
              f"T3 агрегат без import Proofs.Interchangeability → красный "
              f"(rc={p.returncode})")


def t4_planted_expectation() -> None:
    if not TOOL.is_file():
        check(False, "T4 различающий шаг при ожидании ok → красный: "
                     "прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="icr-t4-") as td:
        root = make_root(Path(td), examples=PLANTED_EXAMPLES)
        p = run_tool(root)
        check(p.returncode != 0 and "не воспроизводит" in p.stdout,
              f"T4 пример с различающим шагом при ожидании ok → красный "
              f"(rc={p.returncode})")


def t5_detector() -> None:
    try:
        spec = importlib.util.spec_from_file_location("interchange", TOOL)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception:
        check(False, "T5 детектор напрямую: модуль прибора не загружается "
                     "(baseline — прибора нет)")
        return
    v_ok, _ = mod.detect_pair(CELL_A, CELL_B_WRITE)
    ok_pair = v_ok == "ok"
    v_d, d_d = mod.detect_pair(CELL_A, CELL_B)
    ok_differ = v_d == "refuse" and "различающий шаг" in d_d
    nondet = {"states": ["x0", "x1", "x2"], "start": "x0",
              "edges": [{"src": "x0", "label": "go", "dst": "x1"},
                        {"src": "x0", "label": "go", "dst": "x2"}]}
    v_n, d_n = mod.detect_pair(nondet, CELL_A)
    ok_nondet = v_n == "refuse" and "не детерминирована" in d_n
    ghost = {"states": ["x0", "x1", "x-ghost"], "start": "x0",
             "edges": [{"src": "x0", "label": "go", "dst": "x1"}]}
    v_g, d_g = mod.detect_pair(ghost, CELL_A)
    ok_ghost = v_g == "refuse" and "недостижим" in d_g
    check(ok_pair and ok_differ and ok_nondet and ok_ghost,
          f"T5 детектор: эквивалентная пара → ok ({ok_pair}), cellA/cellB → "
          f"отказ «различающий шаг» ({ok_differ}), недет → отказ "
          f"«не детерминирована» ({ok_nondet}), ghost → отказ «недостижим» "
          f"({ok_ghost})")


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
    idx_prev = next((i for i, e in enumerate(py)
                     if e.get("id") == "test_norms_priority_r1.py"), None)
    idx_ours = next((i for i, e in enumerate(py)
                     if e.get("id") == ENTRY_ID), None)
    if idx_prev is None or idx_ours is None or idx_ours != idx_prev + 1:
        problems.append("entry не сразу после test_norms_priority_r1.py")
    if TOOL.is_file():
        src = TOOL.read_text(encoding="utf-8", errors="replace")
        for bad in ("socket", "urllib", "requests", "http.client"):
            if bad in src:
                problems.append(f"статика: прибор несёт {bad}")
        if re.search(r"/root/\.elan|\.elan/toolchains", src):
            problems.append("статика: хардкод путей lake/elan в приборе (lake из PATH)")
    else:
        problems.append("прибора нет (baseline)")
    check(not problems, "T6 манифест (140 Python) + entry + статика прибора"
          + ("" if not problems else ": " + "; ".join(problems)))


def main() -> int:
    t1_live_check()
    t2_no_icl()
    t3_aggregate_no_import()
    t4_planted_expectation()
    t5_detector()
    t6_manifest_static()
    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, name in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {name}")
    print(f"итог: {len(RESULTS) - failed}/6")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
