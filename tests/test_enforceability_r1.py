"""E-0166 ENFORCEABILITY-R1: границы принуждения норм монитором
allow/block (Schneider 2000 «Enforceable Security Policies»,
подтверждено B19). Задача №75 TASKS.md (блок М планов 08.12, T2
планов — главный отрицательный результат, волна 3, первый срез
волны): норма-обязанность (liveness на конечном горизонте)
НЕ обеспечивается монитором allow/block, одновременно sound
(допущенные полные трассы исполняют обязанность) и transparent
(не блокирует продолжимый префикс) — конечная версия для
произвольного bound, машино-проверяемый контрпример (EN1).
Классификация enforceability ∈ {safety, liveness, hybrid}
(EN3): норма-запрет обеспечима (EN2, канонический монитор
блокирует запрещённое событие), гибрид не обеспечим (EN4) —
безопасная часть не спасает. Обоснование разделения — характер
нарушения (EN5): нарушение запрета видно на префиксе, нарушение
обязанности не видно ни на одной точке решения.

T2-СПЛИТ (поправка третьего аудита 08.12, обязательна): НЕ
смешивать «обязательство не обеспечивается монитором
allow/block» (наш доказуемый результат, EN1) и «обязательство
не доказывается в модели протокола» (ложно как общая
формулировка: IronFleet доказывает живость при явных допущениях
справедливости в Dafny/Z3 — контраст из третьего аудита, детали
IronFleet НЕ сверялись B19, цитируется как позиция аудита).
Норма-обязанность ВЫПОЛНИМА в модели (EN6: прогон-свидетель
собирается: нейтральные события + обязанность в последней
позиции). Допущение справедливости среды — реестр №78 (A-0006).
Границы: монитор без вставки/задержки (edit automata — отдельная
граница); кандидат в публикацию — venue проверить (B19).

Прибор bin/norms_enforce.py зеркалит Enforceability.lean
вычислительно (двойная реализация — суть среза), обязан
отказывать fail-closed: битые нормы (BAD-NORM), обязанность →
NOT-ENFORCEABLE-LIVENESS, гибрид → NOT-ENFORCEABLE-HYBRID,
перевод обязанности в правило посредника → NOT-TRANSLATABLE-*
(отказ с кодом, не молчание — P-B), свидетель → ok (EN6),
норма-запрет → ok (EN2, перебор до длины min(горизонт, 8) —
вычислительное зеркало, НЕ доказательство).

RED TOOL-ABSENT @ d65dced (research/outputs/ENFORCEABILITY-R1-RED.txt):
на baseline нет ни прибора, ни Enforceability.lean, ни entry
манифеста — прогноз 0/6 rc=1 честно по прецеденту №73/№74/№81/
№25/№77 (RED ровно 0/6): MOD_OK-гвард красит T5 отсутствием
модуля без traceback; T1-T4 красят отсутствием прибора
(subprocess по несуществующему файлу — гвард exists, не
исключение); T6 — манифест baseline насчитывает 143 Python-теста
(≠ 144), entry нет.

GREEN: T1 живое --check rc=0 (маркеры итога, пин тулчейна,
примеров 6); T2 мини-дерево без Enforceability.lean → красный
«нет proofs/Proofs/Enforceability.lean» (fail-closed); T3
агрегат без import Proofs.Enforceability → красный «не
импортирует» (сирота check_lean_imports); T4 пример с
обязанностью при ожидании ok → красный «не воспроизводит»
(детектор не воспроизводит); T5 детектор напрямую: обязанность
→ отказ NOT-ENFORCEABLE-LIVENESS, гибрид → отказ
NOT-ENFORCEABLE-HYBRID, перевод в deny → отказ
NOT-TRANSLATABLE-LIVENESS, битая норма → отказ «битая норма»,
норма-запрет → ok, свидетель → ok; T6 манифест 144 + entry
test_enforceability_r1.py (minimum_checks 6, runner custom-main,
после test_interface_semantics_r1.py) + статика файла прибора:
нет socket/urllib/requests/http.client, нет хардкода путей lake
(HOME=/root объявлен дисциплиной блока М, lake из PATH).

Запуск: python tests/test_enforceability_r1.py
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
TOOL = ROOT / "bin" / "norms_enforce.py"
ENFL = ROOT / "proofs" / "Proofs" / "Enforceability.lean"
MANIFEST = ROOT / "tests" / "test-manifest.json"
EXPECTED_MANIFEST_PYTHON = 144
ENTRY_ID = "test_enforceability_r1.py"

RESULTS: list[tuple[bool, str]] = []


def check(ok: bool, name: str) -> None:
    RESULTS.append((bool(ok), name))


def run_tool(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOL), "--check", str(root)],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)


FIXTURE_ENFL = """namespace Enforceability
inductive Ev where
  | tick : Ev
  | doit : Ev
  | forbidden : Ev
def tickTrace : Nat -> List Ev
  | 0 => []
  | n + 1 => Ev.tick :: tickTrace n
public theorem en1_no_sound_transparent_monitor : True := trivial
public theorem en2_safety_enforceable : True := trivial
public theorem en3_classification : (tickTrace 3).length = 3 := trivial
public def en3_witness_literal : List Ev := tickTrace 2 ++ [Ev.doit]
public theorem en4_hybrid_not_enforceable : True := trivial
public theorem en5_liveness_character : True := trivial
public theorem en6_model_fulfilling_run : True := trivial
end Enforceability
"""

NORM_SAFETY = {"kind": "safety", "horizon": 3,
               "obliged": "doit", "forbidden": "forbidden"}
NORM_LIVENESS = {"kind": "liveness", "horizon": 4,
                 "obliged": "doit", "forbidden": "forbidden"}
NORM_HYBRID = {"kind": "hybrid", "horizon": 3,
               "obliged": "doit", "forbidden": "forbidden"}
NORM_LIVENESS_DENY = {"kind": "liveness", "horizon": 3,
                      "translate_to": "deny",
                      "obliged": "doit", "forbidden": "forbidden"}
NORM_BROKEN = {"kind": "liveness", "horizon": 0,
               "obliged": "doit", "forbidden": "forbidden"}
NORM_WITNESS = {"kind": "liveness", "horizon": 3,
                "witness_run": ["tick", "tick", "doit"],
                "obliged": "doit", "forbidden": "forbidden"}

FIXTURE_EXAMPLES = {
    "schema": "enforceability-examples/1",
    "examples": [
        {"name": "ok-safety-enforceable", **NORM_SAFETY,
         "expect": {"verdict": "ok", "reason_contains": "safety"}},
        {"name": "refuse-liveness-not-enforceable", **NORM_LIVENESS,
         "expect": {"verdict": "refuse",
                    "reason_contains": "NOT-ENFORCEABLE-LIVENESS"}},
        {"name": "refuse-hybrid-not-enforceable", **NORM_HYBRID,
         "expect": {"verdict": "refuse",
                    "reason_contains": "NOT-ENFORCEABLE-HYBRID"}},
        {"name": "refuse-translation-to-deny", **NORM_LIVENESS_DENY,
         "expect": {"verdict": "refuse",
                    "reason_contains": "NOT-TRANSLATABLE-LIVENESS"}},
        {"name": "refuse-broken-norm", **NORM_BROKEN,
         "expect": {"verdict": "refuse",
                    "reason_contains": "BAD-NORM"}},
        {"name": "ok-model-fulfilling-run", **NORM_WITNESS,
         "expect": {"verdict": "ok", "reason_contains": "EN6"}},
    ],
}

PLANTED_EXAMPLES = {
    "schema": "enforceability-examples/1",
    "examples": [
        {"name": "ok-model-fulfilling-run", **NORM_WITNESS,
         "expect": {"verdict": "ok", "reason_contains": "EN6"}},
        {"name": "liveness-ok-expected", **NORM_LIVENESS,
         "expect": {"verdict": "ok"}},
    ],
}


def make_root(tmp: Path, enfl: str | None = FIXTURE_ENFL,
              agg_import: bool = True,
              examples: dict | None = None) -> Path:
    root = tmp / "root"
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    if enfl is not None:
        (root / "proofs" / "Proofs" / "Enforceability.lean").write_text(
            enfl, encoding="utf-8")
    agg = ("import Proofs.Policy\n" +
           ("import Proofs.Enforceability\n" if agg_import else ""))
    (root / "proofs" / "Proofs.lean").write_text(agg, encoding="utf-8")
    (root / "proofs" / "lakefile.toml").write_text(
        'name = "proofs"\ndefaultTargets = ["Proofs"]\n\n[[lean_lib]]\n'
        'name = "Proofs"\n', encoding="utf-8")
    (root / "proofs" / "lake-manifest.json").write_text(
        '{"version": "1.3.0", "packages": [], "name": "proofs"}\n',
        encoding="utf-8")
    (root / "proofs" / "lean-toolchain").write_text(
        "leanprover/lean4:v4.36.0-rc2\n", encoding="utf-8")
    (root / "lab" / "tools" / "enforceability-examples.json").write_text(
        json.dumps(examples if examples is not None else FIXTURE_EXAMPLES,
                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return root


def t1_live_check() -> None:
    if not TOOL.is_file():
        check(False, "T1 живое --check: прибора bin/norms_enforce.py "
                     "нет (baseline)")
        return
    p = run_tool(ROOT)
    ok = (p.returncode == 0 and "итог: --check OK" in p.stdout
          and "пин тулчейна" in p.stdout)
    check(ok, f"T1 живое --check rc=0 (rc={p.returncode})")


def t2_no_enfl() -> None:
    if not TOOL.is_file():
        check(False, "T2 Enforceability.lean отсутствует → красный: "
                     "прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="enr-t2-") as td:
        root = make_root(Path(td), enfl=None)
        p = run_tool(root)
        check(p.returncode != 0 and
              "нет proofs/Proofs/Enforceability.lean" in p.stdout,
              f"T2 Enforceability.lean отсутствует → красный "
              f"fail-closed (rc={p.returncode})")


def t3_aggregate_no_import() -> None:
    if not TOOL.is_file():
        check(False, "T3 агрегат без импорта → красный: прибора нет "
                     "(baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="enr-t3-") as td:
        root = make_root(Path(td), agg_import=False)
        p = run_tool(root)
        check(p.returncode != 0 and
              "не импортирует Proofs.Enforceability" in p.stdout,
              f"T3 агрегат без import Proofs.Enforceability → красный "
              f"(rc={p.returncode})")


def t4_planted_expectation() -> None:
    if not TOOL.is_file():
        check(False, "T4 обязанность при ожидании ok → красный: "
                     "прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="enr-t4-") as td:
        root = make_root(Path(td), examples=PLANTED_EXAMPLES)
        p = run_tool(root)
        check(p.returncode != 0 and "не воспроизводит" in p.stdout,
              f"T4 пример с обязанностью при ожидании ok → красный "
              f"(rc={p.returncode})")


def t5_detector() -> None:
    try:
        spec = importlib.util.spec_from_file_location("norms_enforce",
                                                      TOOL)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception:
        check(False, "T5 детектор напрямую: модуль прибора не "
                     "загружается (baseline — прибора нет)")
        return
    v_l, d_l = mod.detect_enforceability(NORM_LIVENESS)
    ok_liv = v_l == "refuse" and "NOT-ENFORCEABLE-LIVENESS" in d_l
    v_h, d_h = mod.detect_enforceability(NORM_HYBRID)
    ok_hyb = v_h == "refuse" and "NOT-ENFORCEABLE-HYBRID" in d_h
    v_t, d_t = mod.detect_enforceability(NORM_LIVENESS_DENY)
    ok_tr = v_t == "refuse" and "NOT-TRANSLATABLE-LIVENESS" in d_t
    v_b, d_b = mod.detect_enforceability(NORM_BROKEN)
    ok_broken = v_b == "refuse" and "битая норма" in d_b
    v_s, d_s = mod.detect_enforceability(NORM_SAFETY)
    ok_safety = v_s == "ok"
    v_w, d_w = mod.detect_enforceability(NORM_WITNESS)
    ok_witness = v_w == "ok" and "EN6" in d_w
    check(ok_liv and ok_hyb and ok_tr and ok_broken and ok_safety
          and ok_witness,
          f"T5 детектор: обязанность → отказ NOT-ENFORCEABLE-LIVENESS "
          f"({ok_liv}), гибрид → отказ NOT-ENFORCEABLE-HYBRID "
          f"({ok_hyb}), перевод в deny → отказ "
          f"NOT-TRANSLATABLE-LIVENESS ({ok_tr}), битая → отказ «битая "
          f"норма» ({ok_broken}), норма-запрет → ok ({ok_safety}), "
          f"свидетель → ok ({ok_witness})")


def t6_manifest_static() -> None:
    problems: list[str] = []
    if not MANIFEST.is_file():
        check(False, "T6 манифест: нет tests/test-manifest.json (baseline?)")
        return
    data = MANIFEST.read_text(encoding="utf-8", errors="replace")
    data = json.loads(data)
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
                     if e.get("id") == "test_interface_semantics_r1.py"),
                    None)
    idx_ours = next((i for i, e in enumerate(py)
                     if e.get("id") == ENTRY_ID), None)
    if idx_prev is None or idx_ours is None or idx_ours != idx_prev + 1:
        problems.append("entry не сразу после "
                        "test_interface_semantics_r1.py")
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
    t2_no_enfl()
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
