"""E-0163 LEAN-RUST-EQUIVALENCE-R1 (№25): лестница refinement
норма-спека → policy.json → Rust-посредник → бинарник (статусы
proved/measured/absent на каждой ступени, ступень без статуса — RED)
+ forward simulation моста Impl↔Spec на конечных трассах
(proofs/Proofs/Simulation.lean, словарь №74) и негативный контроль:
одно отличающееся observable-поле (метка audit/write) — симуляция
не выводится (FS3 контрапозиция FS1 + FS4 decide-пара implCell/
specCell; машиностроимый негатив по образцу HML-различающей
формулы из cslib-digest.md).

Задача №25 TASKS.md (расширение третьего аудита 08.12,
docs/PLAN-ADEQUACY-REFINEMENT-LOWMEM-2026-12-08.md): доктрина seL4
(лестница refinement) + CompCert (forward simulation). Прибор
bin/refinement_registry.py — реестр лестницы (docs/REFINEMENT.md:
ровно 4 ступени, у каждой ровно один статус из
{proved, measured, absent} и ровно одна команда; proved/measured
обязаны ссылаться на существующий прибор, absent честно «нет
прибора») и детектор пары (свидетель симуляции проверяем
вычислимо; различающая трасса — отказ), обязан отказывать
fail-closed (N/A ≠ PASS): битые данные, недет, ghost-ветки,
свидетель не покрывает шаг, различающий observable-шаг.

RED TOOL-ABSENT @ f12713c (research/outputs/LEAN-RUST-EQUIVALENCE-
R1-RED.txt): на baseline нет ни прибора, ни Simulation.lean, ни
лестницы, ни entry манифеста — прогноз 0/6 rc=1 честно по прецеденту
№73/№74 (RED ровно 0/6): MOD_OK-гвард красит T5 отсутствием модуля
без traceback; T1-T4 красят отсутствием прибора (subprocess по
несуществующему файлу — гвард exists, не исключение); T6 — манифест
baseline насчитывает меньше Python-тестов, entry нет.

GREEN: T1 живое --check rc=0 (маркеры итога, пин тулчейна, ступеней
4, примеров 6); T2 мини-дерево без Simulation.lean → красный «нет
proofs/Proofs/Simulation.lean» (fail-closed); T3 агрегат без import
Proofs.Simulation → красный «не импортирует» (сирота
check_lean_imports); T4 лестница со ступенью без статуса → красный
«без статуса» (требование третьего аудита); T5 детектор напрямую:
свидетель → ok, одно отличающееся observable-поле → отказ
«различающий observable», недет-рёбра → отказ «не детерминирована»,
ghost-ветка → отказ «недостижим», неполный свидетель → отказ «не
покрывает шаг»; T6 манифест (143 Python) + entry
test_refinement_r1.py (minimum_checks 6, runner custom-main, после
test_interchange_r1.py) + статика файла прибора: нет socket/urllib/
requests/http, нет хардкода путей lake (HOME=/root объявлен
дисциплиной блока М, lake из PATH).

Запуск: python tests/test_refinement_r1.py
Windows и POSIX: без сети, без сборки (lake — батарея среза и
CI-джоба lean); мутации — temp-корни мини-деревьев; прибор
вызывается subprocess и importlib.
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
TOOL = ROOT / "bin" / "refinement_registry.py"
SIM = ROOT / "proofs" / "Proofs" / "Simulation.lean"
MANIFEST = ROOT / "tests" / "test-manifest.json"
EXPECTED_MANIFEST_PYTHON = 143
ENTRY_ID = "test_refinement_r1.py"
PREV_ENTRY_ID = "test_interchange_r1.py"

RESULTS: list[tuple[bool, str]] = []


def check(ok: bool, name: str) -> None:
    RESULTS.append((bool(ok), name))


def run_tool(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOL), "--check", str(root)],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)


FIXTURE_SIM = """import Proofs.Interchangeability
namespace Simulation
open Interchange (Cell Edge det step runTo Sim BisimTransfer ObsEquiv)
public def implCell : Cell where
  states := ["i0", "i1", "i2"]
  start := "i0"
  edges := [ { src := "i0", label := "read", dst := "i1" },
             { src := "i1", label := "audit", dst := "i2" } ]
public def specCell : Cell where
  states := ["s0", "s1", "s2"]
  start := "s0"
  edges := [ { src := "s0", label := "read", dst := "s1" },
             { src := "s1", label := "write", dst := "s2" } ]
public theorem fs1_sim_trace_incl : True := trivial
public theorem fs2_sim_trans : True := trivial
public theorem fs3_no_sim_of_trace_diff : True := trivial
public theorem fs4_negative : True := trivial
public theorem fs5_interchange_refinement : True := trivial
public theorem fs6_refine_after_interchange : True := trivial
end Simulation
"""

FIXTURE_LADDER = """# REFINEMENT (фикстура)

## Ступень 1: норма-спека → policy.json
- статус: absent
- команда: нет прибора (№79 ADEQUACY-R1 — todo, TASKS.md)

## Ступень 2: policy.json → Rust-посредник (core-rs)
- статус: measured
- команда: python3 bin/policy_diff.py --templates

## Ступень 3: Rust-посредник ↔ Lean-модель (мост Impl↔Spec)
- статус: proved
- команда: python3 bin/refinement_registry.py --runs

## Ступень 4: Rust-посредник → бинарник
- статус: measured
- команда: cargo build --release --manifest-path core-rs/Cargo.toml (CI-джоба)
"""

NO_STATUS_LADDER = FIXTURE_LADDER.replace("- статус: measured\n",
                                         "- сводка: нет\n", 1)

IMPL_CELL = {"states": ["i0", "i1", "i2"], "start": "i0",
             "edges": [{"src": "i0", "label": "read", "dst": "i1"},
                       {"src": "i1", "label": "audit", "dst": "i2"}]}
SPEC_CELL = {"states": ["s0", "s1", "s2"], "start": "s0",
             "edges": [{"src": "s0", "label": "read", "dst": "s1"},
                       {"src": "s1", "label": "write", "dst": "s2"}]}
IMPL_RENAME = {"states": ["x0", "x1", "x2"], "start": "x0",
               "edges": [{"src": "x0", "label": "read", "dst": "x1"},
                         {"src": "x1", "label": "audit", "dst": "x2"}]}
SPEC_RENAME = {"states": ["y0", "y1", "y2"], "start": "y0",
               "edges": [{"src": "y0", "label": "read", "dst": "y1"},
                         {"src": "y1", "label": "audit", "dst": "y2"}]}

FIXTURE_EXAMPLES = {
    "schema": "refinement-examples/1",
    "examples": [
        {"name": "ok-witness-reindex",
         "impl": IMPL_RENAME, "spec": SPEC_RENAME,
         "witness": [["x0", "y0"], ["x1", "y1"], ["x2", "y2"]],
         "expect": {"verdict": "ok"}},
        {"name": "refuse-differ-one-field",
         "impl": IMPL_CELL, "spec": SPEC_CELL,
         "trace": ["read", "audit"],
         "expect": {"verdict": "refuse",
                    "reason_contains": "различающий observable"}},
    ],
}

PLANTED_EXAMPLES = {
    "schema": "refinement-examples/1",
    "examples": [
        {"name": "differ-expected-ok",
         "impl": IMPL_CELL, "spec": SPEC_CELL,
         "expect": {"verdict": "ok"}},
    ],
}


def make_root(tmp: Path, sim: str | None = FIXTURE_SIM,
              agg_import: bool = True, ladder: str | None = None,
              examples: dict | None = None) -> Path:
    root = tmp / "root"
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    (root / "bin").mkdir(parents=True, exist_ok=True)
    (root / "core-rs").mkdir(parents=True, exist_ok=True)
    if sim is not None:
        (root / "proofs" / "Proofs" / "Simulation.lean").write_text(
            sim, encoding="utf-8")
    agg = ("import Proofs.Policy\n" +
           ("import Proofs.Simulation\n" if agg_import else ""))
    (root / "proofs" / "Proofs.lean").write_text(agg, encoding="utf-8")
    (root / "proofs" / "lakefile.toml").write_text(
        'name = "proofs"\ndefaultTargets = ["Proofs"]\n\n[[lean_lib]]\n'
        'name = "Proofs"\n', encoding="utf-8")
    (root / "proofs" / "lake-manifest.json").write_text(
        '{"version": "1.3.0", "packages": [], "name": "proofs"}\n',
        encoding="utf-8")
    (root / "proofs" / "lean-toolchain").write_text(
        "leanprover/lean4:v4.36.0-rc2\n", encoding="utf-8")
    (root / "docs" / "REFINEMENT.md").write_text(
        ladder if ladder is not None else FIXTURE_LADDER, encoding="utf-8")
    (root / "lab" / "tools" / "refinement-examples.json").write_text(
        json.dumps(examples if examples is not None else FIXTURE_EXAMPLES,
                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (root / "bin" / "policy_diff.py").write_text("# заглушка\n", encoding="utf-8")
    (root / "bin" / "refinement_registry.py").write_text("# заглушка\n",
                                                         encoding="utf-8")
    (root / "core-rs" / "Cargo.toml").write_text("# заглушка\n", encoding="utf-8")
    return root


def t1_live_check() -> None:
    if not TOOL.is_file():
        check(False, "T1 живое --check: прибора bin/refinement_registry.py нет "
                     "(baseline)")
        return
    p = run_tool(ROOT)
    ok = (p.returncode == 0 and "итог: --check OK" in p.stdout
          and "пин тулчейна" in p.stdout and "ступеней: 4" in p.stdout)
    check(ok, f"T1 живое --check rc=0 (rc={p.returncode})")


def t2_no_sim() -> None:
    if not TOOL.is_file():
        check(False, "T2 Simulation.lean отсутствует → красный: "
                     "прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="lr-t2-") as td:
        root = make_root(Path(td), sim=None)
        p = run_tool(root)
        check(p.returncode != 0 and
              "нет proofs/Proofs/Simulation.lean" in p.stdout,
              f"T2 Simulation.lean отсутствует → красный fail-closed "
              f"(rc={p.returncode})")


def t3_aggregate_no_import() -> None:
    if not TOOL.is_file():
        check(False, "T3 агрегат без импорта → красный: прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="lr-t3-") as td:
        root = make_root(Path(td), agg_import=False)
        p = run_tool(root)
        check(p.returncode != 0 and
              "не импортирует Proofs.Simulation" in p.stdout,
              f"T3 агрегат без import Proofs.Simulation → красный "
              f"(rc={p.returncode})")


def t4_ladder_no_status() -> None:
    if not TOOL.is_file():
        check(False, "T4 ступень без статуса → красный: прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="lr-t4-") as td:
        root = make_root(Path(td), ladder=NO_STATUS_LADDER)
        p = run_tool(root)
        check(p.returncode != 0 and "без статуса" in p.stdout,
              f"T4 лестница со ступенью без статуса → красный "
              f"(rc={p.returncode})")


def t5_detector() -> None:
    try:
        spec = importlib.util.spec_from_file_location("refinement_registry", TOOL)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception:
        check(False, "T5 детектор напрямую: модуль прибора не загружается "
                     "(baseline — прибора нет)")
        return
    v_ok, _ = mod.detect_pair(IMPL_RENAME, SPEC_RENAME,
                              witness=[["x0", "y0"], ["x1", "y1"],
                                       ["x2", "y2"]])
    ok_witness = v_ok == "ok"
    v_d, d_d = mod.detect_pair(IMPL_CELL, SPEC_CELL, trace=["read", "audit"])
    ok_differ = v_d == "refuse" and "различающий observable" in d_d
    nondet = {"states": ["x0", "x1", "x2"], "start": "x0",
              "edges": [{"src": "x0", "label": "go", "dst": "x1"},
                        {"src": "x0", "label": "go", "dst": "x2"}]}
    v_n, d_n = mod.detect_pair(nondet, IMPL_CELL, witness=[["x0", "i0"]])
    ok_nondet = v_n == "refuse" and "не детерминирована" in d_n
    ghost = {"states": ["x0", "x1", "x-ghost"], "start": "x0",
             "edges": [{"src": "x0", "label": "go", "dst": "x1"}]}
    v_g, d_g = mod.detect_pair(ghost, IMPL_CELL, witness=[["x0", "i0"]])
    ok_ghost = v_g == "refuse" and "недостижим" in d_g
    v_w, d_w = mod.detect_pair(IMPL_RENAME, SPEC_RENAME,
                               witness=[["x0", "y0"], ["x1", "y1"]])
    ok_wrong = v_w == "refuse" and "не покрывает шаг" in d_w
    check(ok_witness and ok_differ and ok_nondet and ok_ghost and ok_wrong,
          f"T5 детектор: свидетель → ok ({ok_witness}), одно "
          f"отличающееся observable-поле → отказ «различающий observable» "
          f"({ok_differ}), недет → отказ «не детерминирована» ({ok_nondet}), "
          f"ghost → отказ «недостижим» ({ok_ghost}), неполный свидетель → "
          f"отказ «не покрывает шаг» ({ok_wrong})")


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
                     if e.get("id") == PREV_ENTRY_ID), None)
    idx_ours = next((i for i, e in enumerate(py)
                     if e.get("id") == ENTRY_ID), None)
    if idx_prev is None or idx_ours is None or idx_ours != idx_prev + 1:
        problems.append(f"entry не сразу после {PREV_ENTRY_ID}")
    if TOOL.is_file():
        src = TOOL.read_text(encoding="utf-8", errors="replace")
        for bad in ("socket", "urllib", "requests", "http.client"):
            if bad in src:
                problems.append(f"статика: прибор несёт {bad}")
        if re.search(r"/root/\.elan|\.elan/toolchains", src):
            problems.append("статика: хардкод путей lake/elan в приборе "
                            "(lake из PATH)")
    else:
        problems.append("прибора нет (baseline)")
    check(not problems, "T6 манифест (143 Python) + entry + статика прибора"
          + ("" if not problems else ": " + "; ".join(problems)))


def main() -> int:
    t1_live_check()
    t2_no_sim()
    t3_aggregate_no_import()
    t4_ladder_no_status()
    t5_detector()
    t6_manifest_static()
    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, name in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {name}")
    print(f"итог: {len(RESULTS) - failed}/6")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
