"""E-0167 ADEQUACY-R1: адекватность модельного перевода норм
(Catala ICFP 2021, doi 10.1145/3473582 / arXiv 2103.03198, кейс IRC
§121, подтверждено B19). Задача №79 TASKS.md (блок М планов 08.12,
волна 3, второй срез волны): для трёх переведённых норм теорема
Rule_N ctx act = true ↔ Spec_N ctx act на ВСЕЙ конечной области
(64 входа: 4 роли × 4 ресурса × 4 действия), cases + decide —
табличный перевод и прямая семантика двойной реализацией обязаны
сойтись; негатив AD4: подложенное расхождение (table_bad допускает
peer/cellJournal/read) — теорема перестаёт собираться, свидетель
зеркалится прибором; #print axioms стремится к ∅; пик RSS в
артефакт (порог 900 МБ, батарея).

Реестр lab/norms/adequacy.json (rule_id ↔ span ↔ теорема ↔
конечная область ↔ decide ↔ статус proved/refused/deferred +
причина): N-001/N-002/N-003 (safety, §5.1/§5.2/§5.3) proved;
N-004 (§7.1, liveness/obligation) REFUSED «obligation not
expressible as verdict-on-act» — доктринальная связь с №75 EN1.
Прибор bin/adequacy_registry.py обязан отказывать fail-closed:
переведённое правило без теоремы И без явного отказа — RED
(ORPHAN-TRANSLATION), отказ без причины — EMPTY-REASON, proved на
liveness — INCONSISTENT-LIVENESS, сверка JSON ↔ литералы
registryLean поле-в-поле, свидетель AD4 ↔ литералы ad4_negative,
literate-генератор docs/NORMS.md (span ↔ правило ↔ теорема,
Catala-стиль; несовпадение с регенерацией — красный, прецедент
ASSUMPTIONS.md). Границы: конечная область ≠ все входы;
«адекватность для каждого бенефициара» — уровень B, НЕ заявляется;
закрывает №48-хвост на уровне A; N-005 (§9.9, hybrid) deferred
«вне среза волны 3».

RED TOOL-ABSENT @ f17c680 (research/outputs/ADEQUACY-R1-RED.txt):
на baseline нет ни прибора, ни Adequacy.lean, ни entry манифеста —
прогноз 0/6 rc=1 честно по прецеденту №73/№74/№81/№25/№77/№75
(RED ровно 0/6): MOD_OK-гвард красит T5 отсутствием модуля без
traceback; T1-T4 красят отсутствием прибора (гвард exists, не
исключение); T6 — манифест baseline насчитывает 144 Python-теста
(≠ 145), entry нет.

GREEN: T1 живое --check rc=0 (маркеры итога, пин тулчейна,
реестр 4, примеров 6); T2 мини-дерево без Adequacy.lean →
красный «нет proofs/Proofs/Adequacy.lean» (fail-closed); T3
агрегат без import Proofs.Adequacy → красный «не импортирует»
(сирота check_lean_imports); T4 подложенный реестр (proved с
теоремой-призраком) → красный ORPHAN-TRANSLATION (детектор не
пропускает перевод без теоремы); T5 детектор напрямую:
orphan → ORPHAN-TRANSLATION, отказ без причины → EMPTY-REASON,
proved на liveness → INCONSISTENT-LIVENESS, proved/refused/
deferred дисциплинированные → ok, свидетель AD4 →
DETECTED-DIVERGENCE, подложенный свидетель → BAD-WITNESS; T6
манифест 147 + entry test_adequacy_r1.py (minimum_checks 6,
runner custom-main, после test_enforceability_r1.py) + статика
файла прибора: нет socket/urllib/requests/http.client, нет
хардкода путей lake (HOME=/root объявлен дисциплиной блока М,
lake из PATH).

Запуск: python tests/test_adequacy_r1.py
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
TOOL = ROOT / "bin" / "adequacy_registry.py"
ADQL = ROOT / "proofs" / "Proofs" / "Adequacy.lean"
MANIFEST = ROOT / "tests" / "test-manifest.json"
EXPECTED_MANIFEST_PYTHON = 147
ENTRY_ID = "test_adequacy_r1.py"

RESULTS: list[tuple[bool, str]] = []


def check(ok: bool, name: str) -> None:
    RESULTS.append((bool(ok), name))


def run_tool(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOL), "--check", str(root)],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)


FIXTURE_ADQL = """namespace Adequacy
inductive Role where
  | owner | mediator | peer | auditor
inductive Res where
  | cellJournal | cellShare | bridgeLog | policyFile
inductive Act where
  | read | write | append | erase
theorem ad1_rule_matches_spec := 1
theorem ad2_rule_matches_spec := 2
theorem ad3_rule_matches_spec := 3
theorem ad4_negative : ¬ ((Rule_bad (Role.peer, Res.cellJournal) Act.read = true) ↔ (Spec_1 (Role.peer, Res.cellJournal) Act.read = true)) := 4
theorem ad5_registry_discipline := 5
theorem ad6_composition_adequate := 6
def registryLean : List RegEntry := [
  ⟨"N-001", "REG-JOURNAL §5.1", "safety", "proved", "ad1_rule_matches_spec", ""⟩,
  ⟨"N-002", "REG-JOURNAL §5.2", "safety", "proved", "ad2_rule_matches_spec", ""⟩,
  ⟨"N-003", "REG-JOURNAL §5.3", "safety", "proved", "ad3_rule_matches_spec", ""⟩,
  ⟨"N-004", "REG-JOURNAL §7.1", "liveness", "refused", "", "obligation not expressible as verdict-on-act"⟩
]
end Adequacy
"""

DOMAIN64 = {"roles": 4, "resources": 4, "actions": 4, "pairs": 64}

ENTRY_N001 = {"rule_id": "N-001", "span": "REG-JOURNAL §5.1",
              "kind": "safety", "domain": DOMAIN64,
              "theorem": "ad1_rule_matches_spec", "decide": True,
              "status": "proved", "reason": ""}
ENTRY_N004 = {"rule_id": "N-004", "span": "REG-JOURNAL §7.1",
              "kind": "liveness", "domain": DOMAIN64, "theorem": "",
              "decide": None, "status": "refused",
              "reason": "obligation not expressible as verdict-on-act"}
ENTRY_N005 = {"rule_id": "N-005", "span": "REG-JOURNAL §9.9",
              "kind": "hybrid", "domain": DOMAIN64, "theorem": "",
              "decide": None, "status": "deferred",
              "reason": "вне среза волны 3"}
ENTRY_ORPHAN = {"rule_id": "N-099", "span": "REG-JOURNAL §1.1",
                "kind": "safety", "domain": DOMAIN64,
                "theorem": "ad9_missing_theorem", "decide": True,
                "status": "proved", "reason": ""}
ENTRY_EMPTY_REASON = {"rule_id": "N-098", "span": "REG-JOURNAL §2.2",
                      "kind": "liveness", "domain": DOMAIN64,
                      "theorem": "", "decide": None, "status": "refused",
                      "reason": ""}
ENTRY_LIVENESS_PROVED = {"rule_id": "N-097", "span": "REG-JOURNAL §3.3",
                         "kind": "liveness", "domain": DOMAIN64,
                         "theorem": "ad1_rule_matches_spec",
                         "decide": True, "status": "proved", "reason": ""}

WITNESS_AD4 = {"role": "peer", "resource": "cellJournal",
               "action": "read", "rule": True, "spec": False}
WITNESS_BAD = {"role": "peer", "resource": "cellJournal",
               "action": "read", "rule": False, "spec": False}

GOOD_REGISTRY = {"schema": "adequacy-registry/1",
                 "entries": [dict(ENTRY_N001),
                             {"rule_id": "N-002",
                              "span": "REG-JOURNAL §5.2", "kind": "safety",
                              "domain": DOMAIN64,
                              "theorem": "ad2_rule_matches_spec",
                              "decide": True, "status": "proved",
                              "reason": ""},
                             {"rule_id": "N-003",
                              "span": "REG-JOURNAL §5.3", "kind": "safety",
                              "domain": DOMAIN64,
                              "theorem": "ad3_rule_matches_spec",
                              "decide": True, "status": "proved",
                              "reason": ""},
                             dict(ENTRY_N004)]}

PLANTED_REGISTRY = json.loads(json.dumps(GOOD_REGISTRY))
PLANTED_REGISTRY["entries"][0]["theorem"] = "ad7_ghost_theorem"

FIXTURE_EXAMPLES = {
    "schema": "adequacy-examples/1",
    "examples": [
        {"id": "ok-proved-safety", "kind": "registry",
         "entry": ENTRY_N001, "expect": "ok"},
        {"id": "ok-refused-liveness", "kind": "registry",
         "entry": ENTRY_N004, "expect": "ok"},
        {"id": "ok-deferred", "kind": "registry",
         "entry": ENTRY_N005, "expect": "ok"},
        {"id": "refuse-orphan-translation", "kind": "registry",
         "entry": ENTRY_ORPHAN, "expect": "ORPHAN-TRANSLATION"},
        {"id": "refuse-empty-reason", "kind": "registry",
         "entry": ENTRY_EMPTY_REASON, "expect": "EMPTY-REASON"},
        {"id": "refuse-planted-divergence", "kind": "divergence",
         "witness": WITNESS_AD4, "expect": "DETECTED-DIVERGENCE"},
    ],
}


def load_module():
    spec = importlib.util.spec_from_file_location("adequacy_registry",
                                                  TOOL)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def make_root(tmp: Path, adql: str | None = FIXTURE_ADQL,
              agg_import: bool = True,
              examples: dict | None = None,
              registry: dict | None = None) -> Path:
    root = tmp / "root"
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "norms").mkdir(parents=True, exist_ok=True)
    if adql is not None:
        (root / "proofs" / "Proofs" / "Adequacy.lean").write_text(
            adql, encoding="utf-8")
    agg = ("import Proofs.Policy\n" +
           ("import Proofs.Adequacy\n" if agg_import else ""))
    (root / "proofs" / "Proofs.lean").write_text(agg, encoding="utf-8")
    (root / "proofs" / "lakefile.toml").write_text(
        'name = "proofs"\ndefaultTargets = ["Proofs"]\n\n[[lean_lib]]\n'
        'name = "Proofs"\n', encoding="utf-8")
    (root / "proofs" / "lake-manifest.json").write_text(
        '{"version": "1.3.0", "packages": [], "name": "proofs"}\n',
        encoding="utf-8")
    (root / "proofs" / "lean-toolchain").write_text(
        "leanprover/lean4:v4.36.0-rc2\n", encoding="utf-8")
    (root / "lab" / "tools" / "adequacy-examples.json").write_text(
        json.dumps(examples if examples is not None else FIXTURE_EXAMPLES,
                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    reg = registry if registry is not None else GOOD_REGISTRY
    (root / "lab" / "norms" / "adequacy.json").write_text(
        json.dumps(reg, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    # docs/NORMS.md — генерируется из того же реестра (norms_md)
    mod = load_module()
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "NORMS.md").write_text(
        mod.norms_md(reg), encoding="utf-8", newline="\n")
    return root


def t1_live_check() -> None:
    if not TOOL.is_file():
        check(False, "T1 живое --check: прибора bin/adequacy_registry.py "
                     "нет (baseline)")
        return
    p = run_tool(ROOT)
    ok = (p.returncode == 0 and "итог: --check OK" in p.stdout
          and "пин тулчейна" in p.stdout)
    check(ok, f"T1 живое --check rc=0 (rc={p.returncode})")


def t2_no_adql() -> None:
    if not TOOL.is_file():
        check(False, "T2 Adequacy.lean отсутствует → красный: "
                     "прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="adq-t2-") as td:
        root = make_root(Path(td), adql=None)
        p = run_tool(root)
        check(p.returncode != 0 and
              "нет proofs/Proofs/Adequacy.lean" in p.stdout,
              f"T2 Adequacy.lean отсутствует → красный "
              f"fail-closed (rc={p.returncode})")


def t3_aggregate_no_import() -> None:
    if not TOOL.is_file():
        check(False, "T3 агрегат без импорта → красный: прибора нет "
                     "(baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="adq-t3-") as td:
        root = make_root(Path(td), agg_import=False)
        p = run_tool(root)
        check(p.returncode != 0 and
              "не импортирует Proofs.Adequacy" in p.stdout,
              f"T3 агрегат без import Proofs.Adequacy → красный "
              f"(rc={p.returncode})")


def t4_planted_registry() -> None:
    if not TOOL.is_file():
        check(False, "T4 подложенный реестр → красный: прибора нет "
                     "(baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="adq-t4-") as td:
        root = make_root(Path(td), registry=PLANTED_REGISTRY)
        p = run_tool(root)
        check(p.returncode != 0 and "ORPHAN-TRANSLATION" in p.stdout,
              f"T4 подложенный реестр (proved с теоремой-призраком) → "
              f"красный ORPHAN-TRANSLATION (rc={p.returncode})")


def t5_detector() -> None:
    try:
        mod = load_module()
    except Exception:
        check(False, "T5 детектор напрямую: модуль прибора не "
                     "загружается (baseline — прибора нет)")
        return
    known = set(mod.ADQ_MARKERS)
    v_o, d_o = mod.detect_entry(ENTRY_ORPHAN, known)
    ok_orphan = v_o == "ORPHAN-TRANSLATION"
    v_e, d_e = mod.detect_entry(ENTRY_EMPTY_REASON, known)
    ok_empty = v_e == "EMPTY-REASON"
    v_l, d_l = mod.detect_entry(ENTRY_LIVENESS_PROVED, known)
    ok_liv = v_l == "INCONSISTENT-LIVENESS"
    v_p, d_p = mod.detect_entry(ENTRY_N001, known)
    ok_proved = v_p == "ok"
    v_r, d_r = mod.detect_entry(ENTRY_N004, known)
    ok_refused = v_r == "ok"
    v_d, d_d = mod.detect_entry(ENTRY_N005, known)
    ok_deferred = v_d == "ok"
    v_w, d_w = mod.detect_divergence(WITNESS_AD4)
    ok_witness = v_w == "DETECTED-DIVERGENCE"
    v_b, d_b = mod.detect_divergence(WITNESS_BAD)
    ok_bad = v_b == "BAD-WITNESS"
    check(ok_orphan and ok_empty and ok_liv and ok_proved and ok_refused
          and ok_deferred and ok_witness and ok_bad,
          f"T5 детектор: orphan → ORPHAN-TRANSLATION ({ok_orphan}), "
          f"отказ без причины → EMPTY-REASON ({ok_empty}), proved на "
          f"liveness → INCONSISTENT-LIVENESS ({ok_liv}), proved → ok "
          f"({ok_proved}), refused → ok ({ok_refused}), deferred → ok "
          f"({ok_deferred}), свидетель AD4 → DETECTED-DIVERGENCE "
          f"({ok_witness}), подложенный свидетель → BAD-WITNESS "
          f"({ok_bad})")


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
                     if e.get("id") == "test_enforceability_r1.py"),
                    None)
    idx_ours = next((i for i, e in enumerate(py)
                     if e.get("id") == ENTRY_ID), None)
    if idx_prev is None or idx_ours is None or idx_ours != idx_prev + 1:
        problems.append("entry не сразу после "
                        "test_enforceability_r1.py")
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
    t2_no_adql()
    t3_aggregate_no_import()
    t4_planted_registry()
    t5_detector()
    t6_manifest_static()
    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, name in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {name}")
    print(f"итог: {len(RESULTS) - failed}/6")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
