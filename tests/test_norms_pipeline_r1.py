"""E-0168 NORMS-PIPELINE-R1: конвейер право→софт (№76, финальный
срез волны 3; Catala default logic [П], план 08.12 §2 таблица).
Задача №76 TASKS.md (блок М планов 08.12): ПОЛНОСТЬЮ ПРИБОРНЫЙ
конвейер 6 шагов право→софт с обязательными отказами на
непереводимом (НЕ гейты контура B — №56: гейтов 44 и проб 36 без
изменений): (1) source.jsonl — id/юрисдикция/статья/span/sha256/
версия, подделка хеша — RED; (2) rules.jsonl — deontic ∈
permission/prohibition/obligation, двустороннее соответствие
policy.json (GHOST-RULE/UNCLASSIFIED-RULE, allow↔permission,
deny↔prohibition); (3) исполнимость №75: obligation+liveness →
ТОЛЬКО refused с кодом; (4) priority.jsonl №73: цикл → PRIORITY-
CYCLE, конфликт без ребра → UNRESOLVED-CONFLICT; (5) translation:
двусторонняя трассируемость правило↔статья (ORPHAN-RULE/ORPHAN-
ARTICLE/GHOST-SOURCE); (6) порты (A,G) contracts.json + мост
A_peer ⊆ G_self — bin/bridge_contract.py: порты выводятся из
ЖИВЫХ атомов (контракты НЕ модифицируются), покрытие атома
политикой/замыканием/делегированием/честным отказом; положительная
обязанность агента (read.a2 cite) НЕПЕРЕВОДИМА в allow/deny (№75
EN1, №79 N-004, P-B) → отказ NOT-TRANSLATABLE-LIVENESS + живой
F-0095 (lab/failures/, прецедент rule_genesis). Границы
(NOT-CLAIMED NC-024): юридическая сила, авторитетная интерпретация
и полнота охвата закона НЕ заявляются; трассируемость структурная;
соответствие Rust-кода Lean-модели не заявляется (№74); N/A ≠ PASS.

RED TOOL-ABSENT @ 8e83364 (research/outputs/NORMS-PIPELINE-R1-
RED.txt): на baseline нет ни приборов (bin/norms_pipeline.py,
bin/bridge_contract.py), ни данных (lab/norms/), ни F-0095, ни
entry манифеста — прогноз 0/6 rc=1 честно по прецеденту №73/№74/
№81/№25/№77/№75/№79 (RED ровно 0/6): T1-T3 красят отсутствием
прибора (гвард exists, не исключение); T4/T5 — MOD_OK-гварды
красят отсутствием модуля без traceback; T6 — манифест baseline
насчитывает 145 Python-тестов (≠ 146), entry нет.

GREEN: T1 живое --check ОБОИХ приборов rc=0 (маркеры итога,
шаг 6 мост rc=0); T2 мини-дерево без данных → красный «нет
lab/norms/source.jsonl» (fail-closed); T3 порча sha256 →
BAD-PROVENANCE, подложный deontic → BAD-DEONTIC (коды в выводе);
T4 детектор напрямую: словарь кодов отказа полон (22 кода,
запечатан prereg E-0168); T5 мост напрямую: порты read A=2 G=2
R=1 из живых атомов, покрытие allow=6 deny=7 closure=2 runtime=9
refused=1 (25 атомов, 6 портов), отказ read.a2 код
NOT-TRANSLATABLE-LIVENESS + F-0095 живой, подложное снятие
отказа → UNCOVERED-ATOM (не молчание); T6 манифест 147 + entry
test_norms_pipeline_r1.py (minimum_checks 6, runner custom-main,
после test_adequacy_r1.py) + статика обоих приборов: нет socket/
urllib/requests/http.client (№76 без Lean — lake-путей нет).

Запуск: python tests/test_norms_pipeline_r1.py
Windows и POSIX: без сети, без сборки; мутации — temp-корни
мини-деревьев; приборы вызываются subprocess и importlib.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "bin" / "norms_pipeline.py"
BRIDGE = ROOT / "bin" / "bridge_contract.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"
EXPECTED_MANIFEST_PYTHON = 147
ENTRY_ID = "test_norms_pipeline_r1.py"

EXPECTED_REFUSAL_CODES = {
    "BAD-ENTRY", "MISSING-PROVENANCE", "MISSING-VERSION",
    "BAD-PROVENANCE", "MISSING-DEONTIC", "BAD-DEONTIC",
    "DEONTIC-EFFECT-MISMATCH", "GHOST-RULE", "UNCLASSIFIED-RULE",
    "OBLIGATION-MUST-REFUSE", "NOT-ENFORCEABLE-LIVENESS",
    "NOT-TRANSLATABLE-LIVENESS", "PRIORITY-CYCLE",
    "UNRESOLVED-CONFLICT", "NO-UNIQUE-WINNER", "ORPHAN-RULE",
    "ORPHAN-ARTICLE", "EMPTY-REASON", "UNKNOWN-REFUSAL-CODE",
    "GHOST-SOURCE", "GHOST-PRIORITY-RULE", "UNDECIDABLE-OVERLAP",
}

RESULTS: list[tuple[bool, str]] = []


def check(ok: bool, name: str) -> None:
    RESULTS.append((bool(ok), name))


def run_tool(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOL), "--check", str(root)],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def t1_live_check() -> None:
    if not TOOL.is_file() or not BRIDGE.is_file():
        check(False, "T1 живое --check обоих приборов: приборов нет "
                     "(baseline)")
        return
    p = run_tool(ROOT)
    ok_pipe = (p.returncode == 0
               and "итог: --check OK (конвейер 6 шагов право→софт "
                   "fail-closed)" in p.stdout
               and "шаг 6 мост: bridge_contract rc=0" in p.stdout)
    b = subprocess.run([sys.executable, str(BRIDGE), "--check", str(ROOT)],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=300)
    ok_bridge = (b.returncode == 0
                 and "итог: --check OK (порты (A,G), мост A_peer ⊆ "
                     "G_self, покрытия/делегирования/отказы честны)"
                 in b.stdout)
    check(ok_pipe and ok_bridge,
          f"T1 живое --check обоих приборов rc=0 "
          f"(pipeline rc={p.returncode}, bridge rc={b.returncode})")


def t2_no_data() -> None:
    if not TOOL.is_file():
        check(False, "T2 данные отсутствуют → красный: прибора нет "
                      "(baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="np-t2-") as td:
        root = Path(td)
        (root / "lab" / "norms").mkdir(parents=True)
        (root / "lab" / "tools").mkdir(parents=True)
        # мини-policy: конвейер обязан дойти до отчёта об отсутствии
        # данных шагов, а не остановиться на первой ошибке загрузки
        (root / "lab" / "tools" / "policy.json").write_text(json.dumps({
            "version": 1, "rules": []}, ensure_ascii=False),
            encoding="utf-8")
        p = run_tool(root)
        check(p.returncode != 0
              and "lab/norms/source.jsonl" in p.stdout
              and "итог: --check RED" in p.stdout,
              f"T2 мини-дерево без данных → красный fail-closed "
              f"(rc={p.returncode})")


def t3_corruption() -> None:
    if not TOOL.is_file():
        check(False, "T3 порча sha256/deontic → красные коды: "
                     "прибора нет (baseline)")
        return
    with tempfile.TemporaryDirectory(prefix="np-t3-") as td:
        root = Path(td)
        norms = root / "lab" / "norms"
        tools = root / "lab" / "tools"
        norms.mkdir(parents=True)
        tools.mkdir(parents=True)
        (norms / "source.jsonl").write_text(json.dumps({
            "id": "T-001", "jurisdiction": "model/test",
            "article": "TEST §1", "span": "тестовая статья",
            "sha256": "0" * 64, "version": 1}, ensure_ascii=False)
            + "\n", encoding="utf-8")
        (norms / "rules.jsonl").write_text(json.dumps({
            "id": "t-allow", "deontic": "must", "kind": "safety",
            "status": "classified", "reason": ""}, ensure_ascii=False)
            + "\n", encoding="utf-8")
        (tools / "policy.json").write_text(json.dumps({
            "version": 1, "rules": [
                {"id": "t-allow", "tool": "tt", "subject": "agent",
                 "action": "read", "resource": "file:/t/**",
                 "effect": "allow"}]}, ensure_ascii=False),
            encoding="utf-8")
        p = run_tool(root)
        check(p.returncode != 0
              and "BAD-PROVENANCE" in p.stdout
              and "BAD-DEONTIC" in p.stdout,
              f"T3 порча sha256 → BAD-PROVENANCE, подложный deontic "
              f"→ BAD-DEONTIC (rc={p.returncode})")


def t4_dictionary() -> None:
    try:
        mod = load_module(TOOL, "norms_pipeline_t4")
    except Exception:
        check(False, "T4 словарь кодов полон: модуль прибора не "
                     "загружается (baseline — прибора нет)")
        return
    codes = set(mod.REFUSAL_CODES)
    ok = (codes == EXPECTED_REFUSAL_CODES
          and len(mod.REFUSAL_CODES) == 22)
    missing = sorted(EXPECTED_REFUSAL_CODES - codes)
    extra = sorted(codes - EXPECTED_REFUSAL_CODES)
    check(ok, f"T4 словарь кодов отказа полон: 22 кода "
              f"(нет {missing} лишних {extra})")


def t5_bridge_ports() -> None:
    contracts = ROOT / "lab" / "tools" / "contracts.json"
    finding = ROOT / "lab" / "failures" / "F-0095.md"
    if not BRIDGE.is_file() or not contracts.is_file() \
            or not finding.is_file():
        check(False, "T5 порты/мост: прибора или живых contracts.json/"
                     "F-0095 нет (baseline)")
        return
    try:
        mod = load_module(BRIDGE, "bridge_contract_t5")
    except Exception:
        check(False, "T5 порты/мост: модуль прибора не загружается "
                     "(baseline)")
        return
    rc, problems, info = mod.check(ROOT)
    read_port = info["ports"]["read"]
    ok_ports = (rc == 0
                and set(read_port["A"]) == {"a2", "a4"}
                and set(read_port["G"]) == {"a3", "a5"}
                and set(read_port["R"]) == {"a1"}
                and len(info["tools"]) == 6)
    counters = info["counters"]
    ok_cover = (counters["policy-allow"] == 6
                and counters["policy-deny"] == 7
                and counters["closure"] == 2
                and counters["runtime-delegated"] == 9
                and counters["refused-liveness"] == 1
                and info["atoms_total"] == 25)
    cls, detail = info["coverage"]["read.a2"]
    ok_refused = (cls == "refused-liveness"
                  and detail == "NOT-TRANSLATABLE-LIVENESS")
    text = finding.read_text(encoding="utf-8", errors="replace")
    ok_finding = "id: F-0095" in text
    rc2, problems2, _ = mod.check(ROOT, refused={},
                                  delegated=mod.RUNTIME_DELEGATED)
    ok_planted = (rc2 != 0
                  and any(p.startswith("UNCOVERED-ATOM")
                          and "read.a2" in p for p in problems2))
    check(ok_ports and ok_cover and ok_refused and ok_finding
          and ok_planted,
          f"T5 мост: порты read A=2 G=2 R=1 ({ok_ports}), покрытие "
          f"allow=6 deny=7 closure=2 runtime=9 refused=1 из 25 "
          f"({ok_cover}), отказ read.a2 NOT-TRANSLATABLE-LIVENESS "
          f"({ok_refused}), F-0095 живой ({ok_finding}), подложное "
          f"снятие отказа → UNCOVERED-ATOM ({ok_planted})")


def t6_manifest_static() -> None:
    problems: list[str] = []
    if not MANIFEST.is_file():
        check(False, "T6 манифест: нет tests/test-manifest.json "
                     "(baseline?)")
        return
    data = json.loads(MANIFEST.read_text(encoding="utf-8",
                                         errors="replace"))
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
                     if e.get("id") == "test_adequacy_r1.py"), None)
    idx_ours = next((i for i, e in enumerate(py)
                     if e.get("id") == ENTRY_ID), None)
    if idx_prev is None or idx_ours is None or idx_ours != idx_prev + 1:
        problems.append("entry не сразу после test_adequacy_r1.py")
    for tool in (TOOL, BRIDGE):
        if not tool.is_file():
            problems.append(f"прибора {tool.name} нет (baseline)")
            continue
        src = tool.read_text(encoding="utf-8", errors="replace")
        for bad in ("socket", "urllib", "requests", "http.client"):
            if bad in src:
                problems.append(f"статика: {tool.name} несёт {bad}")
    check(not problems, "T6 манифест 147 + entry + статика приборов"
          + ("" if not problems else ": " + "; ".join(problems)))


def main() -> int:
    t1_live_check()
    t2_no_data()
    t3_corruption()
    t4_dictionary()
    t5_bridge_ports()
    t6_manifest_static()
    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, name in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {name}")
    print(f"итог: {len(RESULTS) - failed}/6")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
