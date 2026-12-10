"""E-0164 NONINTERFERENCE-R1: нетранзитивная ненаблюдаемость через
посредника (Rushby 1992; Greve, Wilding, Vanfleet для ядер разделения;
обе ссылки подтверждены B19) — intransitive noninterference «только через
посредника» на конечных трассах: Dom (cellA/mediator/cellB), Allowed
(прямые каналы между ячейками запрещены объявлением), purge, теорема
«наблюдение ячейки не зависит от скрытых событий другой» +
mediator_obligation_profile_only (аргумент необходимости посредника
зависит ТОЛЬКО от объявленного профиля, №80 KERNEL-PROFILE-R1, не от
конкретного Linux) + негативный контроль: прямое ребро в объявлении —
теорема ломается, witness-трасса готовая проба-дефект.

Задача №81 TASKS.md (блок М планов 08.12, центральный тезис ячейки,
волна 2, рядом с №74/№25):
proofs/Proofs/Noninterference.lean — NI1 purge (наблюдение cellA не
зависит от скрытых событий cellB при уважении объявленного профиля),
NI2 обязанность посредника только от объявления, NI3 нет прямого потока
(конъюнкция запретов B→A и A→B), NI4 негативный контроль decide
(directProfile + leakEvent: cellB видит утечку, purge cellA
вычёркивает), NI5 мост к №74 (ObsEquiv переносит ненаблюдаемость на
isSome-прогоны), NI6 инвариантность наблюдения от purge. Прибор
bin/noninterference.py зеркалит семантику вычислимо (двойная реализация
— суть среза), обязан отказывать fail-closed: битые события, прямое
влияние в профиле (включая легитимного посредника — не скрывается),
события вне профиля; вычислительная NI-проверка в глубину документируется
честно (при корректном порядке проверок недостижима — детектор строже
теоремы). Координация с №54 THREAT-MODEL: здесь что НЕ может течь,
что злоумышленник МОЖЕТ — отдельный срез, НЕ сливаются.

RED TOOL-ABSENT @ 6afd797 (research/outputs/NONINTERFERENCE-R1-RED.txt):
на baseline нет ни прибора, ни Noninterference.lean, ни entry манифеста —
прогноз 0/6 rc=1 честно по прецеденту №73/№74/№25 (RED ровно 0/6):
MOD_OK-гвард красит T5 отсутствием модуля без traceback; T1-T4 красят
отсутствием прибора (subprocess по несуществующему файлу — гвард exists,
не исключение); T6 — манифест baseline насчитывает меньше Python-тестов,
entry нет.

GREEN: T1 живое --check rc=0 (маркеры итога, пин тулчейна, примеров 6);
T2 мини-дерево без Noninterference.lean → красный «нет
proofs/Proofs/Noninterference.lean» (fail-closed); T3 агрегат без import
Proofs.Noninterference → красный «не импортирует» (сирота
check_lean_imports); T4 пример с прямым каналом при ожидании ok →
красный «не воспроизводит» (детектор не воспроизводит); T5 детектор
напрямую: прямой канал → отказ «разрешает прямое влияние», событие вне
профиля → отказ «вне профиля», битое событие → отказ «битое событие»;
T6 манифест + entry test_noninterference_r1.py (minimum_checks 6,
runner custom-main, после test_refinement_r1.py) + статика файла
прибора: нет socket/urllib/requests/http.client, нет хардкода путей
lake (HOME=/root объявлен дисциплиной блока М, lake из PATH).

Запуск: python tests/test_noninterference_r1.py
Windows и POSIX: без сети, без сборки (lake — батарея среза и CI-джоба
lean); мутации — temp-корни мини-деревьев; прибор вызывается subprocess
и importlib.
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
TOOL = ROOT / "bin" / "noninterference.py"
NIL = ROOT / "proofs" / "Proofs" / "Noninterference.lean"
MANIFEST = ROOT / "tests" / "test-manifest.json"
EXPECTED_MANIFEST_PYTHON = 144
ENTRY_ID = "test_noninterference_r1.py"

RESULTS: list[tuple[bool, str]] = []


def check(ok: bool, name: str) -> None:
    RESULTS.append((bool(ok), name))


def run_tool(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOL), "--check", str(root)],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)


FIXTURE_NIL = """import Proofs.Interchangeability
namespace Noninterference
public inductive Dom where
  | cellA : Dom
  | mediator : Dom
  | cellB : Dom
public structure Ev where
  src : Dom
  label : String
  dst : Dom
public def mediatorProfile : List (Dom × Dom) :=
  [(Dom.cellA, Dom.cellA), (Dom.cellA, Dom.mediator),
   (Dom.mediator, Dom.cellA), (Dom.mediator, Dom.mediator),
   (Dom.mediator, Dom.cellB), (Dom.cellB, Dom.mediator),
   (Dom.cellB, Dom.cellB)]
public def directProfile : List (Dom × Dom) :=
  mediatorProfile ++ [(Dom.cellA, Dom.cellB)]
public def leakEvent : Ev where
  src := Dom.cellA
  label := "leak"
  dst := Dom.cellB
public theorem ni1_noninterference_purge : True := trivial
public theorem ni2_mediator_obligation_profile_only : True := trivial
public theorem ni3_no_direct_flow : True := trivial
public theorem ni4_negative : True := trivial
public theorem ni5_interchange_noninterference : True := trivial
public theorem ni6_view_invariance_purge : True := trivial
end Noninterference
"""

MEDIATOR_PROFILE = [["cellA", "cellA"], ["cellA", "mediator"],
                    ["mediator", "cellA"], ["mediator", "mediator"],
                    ["mediator", "cellB"], ["cellB", "mediator"],
                    ["cellB", "cellB"]]
DIRECT_PROFILE = MEDIATOR_PROFILE + [["cellA", "cellB"]]
LEAK_EVENT = {"src": "cellA", "label": "leak", "dst": "cellB"}

FIXTURE_EXAMPLES = {
    "schema": "noninterference-examples/1",
    "examples": [
        {"name": "ok-mediated-chain", "profile": MEDIATOR_PROFILE,
         "trace": [{"src": "cellA", "label": "req", "dst": "mediator"},
                   {"src": "cellB", "label": "note", "dst": "mediator"},
                   {"src": "mediator", "label": "resp", "dst": "cellA"},
                   {"src": "mediator", "label": "fwd", "dst": "cellB"}],
         "hidden": "cellB", "observed": "cellA",
         "expect": {"verdict": "ok"}},
        {"name": "refuse-direct-channel", "profile": DIRECT_PROFILE,
         "trace": [LEAK_EVENT],
         "hidden": "cellA", "observed": "cellB",
         "expect": {"verdict": "refuse",
                    "reason_contains": "разрешает прямое влияние"}},
    ],
}

PLANTED_EXAMPLES = {
    "schema": "noninterference-examples/1",
    "examples": [
        {"name": "direct-ok-expected", "profile": DIRECT_PROFILE,
         "trace": [LEAK_EVENT],
         "hidden": "cellA", "observed": "cellB",
         "expect": {"verdict": "ok"}},
    ],
}


def make_root(tmp: Path, nil: str | None = FIXTURE_NIL,
              agg_import: bool = True, examples: dict | None = None) -> Path:
    root = tmp / "root"
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    if nil is not None:
        (root / "proofs" / "Proofs" / "Noninterference.lean").write_text(
            nil, encoding="utf-8")
    agg = ("import Proofs.Policy\n" +
           ("import Proofs.Noninterference\n" if agg_import else ""))
    (root / "proofs" / "Proofs.lean").write_text(agg, encoding="utf-8")
    (root / "proofs" / "lakefile.toml").write_text(
        'name = "proofs"\ndefaultTargets = ["Proofs"]\n\n[[lean_lib]]\n'
        'name = "Proofs"\n', encoding="utf-8")
    (root / "proofs" / "lake-manifest.json").write_text(
        '{"version": "1.3.0", "packages": [], "name": "proofs"}\n',
        encoding="utf-8")
    (root / "proofs" / "lean-toolchain").write_text(
        "leanprover/lean4:v4.36.0-rc2\n", encoding="utf-8")
    (root / "lab" / "tools" / "noninterference-examples.json").write_text(
        json.dumps(examples if examples is not None else FIXTURE_EXAMPLES,
                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return root


def t1_live_check() -> None:
    if not TOOL.is_file():
        check(False, "T1 живое --check: прибора bin/noninterference.py нет "
                     "(baseline)")
        return
    p = run_tool(ROOT)
    ok = (p.returncode == 0 and "итог: --check OK" in p.stdout
          and "пин тулчейна" in p.stdout)
    check(ok, f"T1 живое --check rc=0 (rc={p.returncode})")


def t2_no_nil() -> None:
    if not TOOL.is_file():
        check(False, "T2 Noninterference.lean отсутствует → красный: "
                     "прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="nir-t2-") as td:
        root = make_root(Path(td), nil=None)
        p = run_tool(root)
        check(p.returncode != 0 and
              "нет proofs/Proofs/Noninterference.lean" in p.stdout,
              f"T2 Noninterference.lean отсутствует → красный fail-closed "
              f"(rc={p.returncode})")


def t3_aggregate_no_import() -> None:
    if not TOOL.is_file():
        check(False, "T3 агрегат без импорта → красный: прибора нет "
                     "(baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="nir-t3-") as td:
        root = make_root(Path(td), agg_import=False)
        p = run_tool(root)
        check(p.returncode != 0 and
              "не импортирует Proofs.Noninterference" in p.stdout,
              f"T3 агрегат без import Proofs.Noninterference → красный "
              f"(rc={p.returncode})")


def t4_planted_expectation() -> None:
    if not TOOL.is_file():
        check(False, "T4 прямой канал при ожидании ok → красный: "
                     "прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="nir-t4-") as td:
        root = make_root(Path(td), examples=PLANTED_EXAMPLES)
        p = run_tool(root)
        check(p.returncode != 0 and "не воспроизводит" in p.stdout,
              f"T4 пример с прямым каналом при ожидании ok → красный "
              f"(rc={p.returncode})")


def t5_detector() -> None:
    try:
        spec = importlib.util.spec_from_file_location("noninterference",
                                                     TOOL)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception:
        check(False, "T5 детектор напрямую: модуль прибора не загружается "
                     "(baseline — прибора нет)")
        return
    v_d, d_d = mod.detect_trace(DIRECT_PROFILE, [LEAK_EVENT],
                                "cellA", "cellB")
    ok_direct = v_d == "refuse" and "разрешает прямое влияние" in d_d
    v_o, d_o = mod.detect_trace(
        MEDIATOR_PROFILE,
        [{"src": "cellA", "label": "req", "dst": "mediator"},
         {"src": "cellA", "label": "x", "dst": "cellB"}],
        "cellB", "cellA")
    ok_out = v_o == "refuse" and "вне профиля" in d_o
    v_b, d_b = mod.detect_trace(
        MEDIATOR_PROFILE,
        [{"src": "cellA", "label": "", "dst": "mediator"}],
        "cellB", "cellA")
    ok_broken = v_b == "refuse" and "битое событие" in d_b
    v_ok, d_ok = mod.detect_trace(
        MEDIATOR_PROFILE,
        [{"src": "cellA", "label": "req", "dst": "mediator"},
         {"src": "cellB", "label": "note", "dst": "mediator"},
         {"src": "mediator", "label": "resp", "dst": "cellA"},
         {"src": "mediator", "label": "fwd", "dst": "cellB"}],
        "cellB", "cellA")
    ok_chain = v_ok == "ok"
    check(ok_direct and ok_out and ok_broken and ok_chain,
          f"T5 детектор: прямой канал → отказ «разрешает прямое влияние» "
          f"({ok_direct}), вне профиля → отказ «вне профиля» ({ok_out}), "
          f"битое → отказ «битое событие» ({ok_broken}), цепочка через "
          f"посредника → ok ({ok_chain})")


def t6_manifest_static() -> None:
    problems: list[str] = []
    if not MANIFEST.is_file():
        check(False, "T6 манифест: нет tests/test-manifest.json (baseline?)")
        return
    data = json.loads(MANIFEST.read_text(encoding="utf-8", errors="replace"))
    py = data.get("python", [])
    if len(py) != EXPECTED_MANIFEST_PYTHON:
        problems.append(f"python-entries {len(py)} "
                        f"≠ {EXPECTED_MANIFEST_PYTHON}")
    entry = next((e for e in py if e.get("id") == ENTRY_ID), None)
    if entry is None:
        problems.append(f"нет entry {ENTRY_ID}")
    else:
        if entry.get("minimum_checks") != 6:
            problems.append(f"minimum_checks {entry.get('minimum_checks')}"
                            " ≠ 6")
        if entry.get("runner") != "custom-main":
            problems.append(f"runner {entry.get('runner')} ≠ custom-main")
        if entry.get("path") != f"tests/{ENTRY_ID}":
            problems.append(f"path {entry.get('path')} неверен")
    idx_prev = next((i for i, e in enumerate(py)
                     if e.get("id") == "test_refinement_r1.py"), None)
    idx_ours = next((i for i, e in enumerate(py)
                     if e.get("id") == ENTRY_ID), None)
    if idx_prev is None or idx_ours is None or idx_ours != idx_prev + 1:
        problems.append("entry не сразу после test_refinement_r1.py")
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
    check(not problems, "T6 манифест + entry + статика прибора"
          + ("" if not problems else ": " + "; ".join(problems)))


def main() -> int:
    t1_live_check()
    t2_no_nil()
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
