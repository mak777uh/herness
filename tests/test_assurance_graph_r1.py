"""E-0169 ASSURANCE-GRAPH-R1: граф свидетельств с рёбрами INVALIDATED_BY
(№18, волна 4 по решению владельца 11.12.2026 об автономии).

Задача №18 TASKS.md (строка 250): граф свидетельств с рёбрами
INVALIDATED_BY: изменение компонента → механическая инвалидация
зависимых свидетельств; ось «применимость/свежесть» (компонент X на
версии v, свидетельство выдано на v); строится поверх №3 (паспорт
verification-record-v1, E-0102); метрика «долг свидетельств» —
СЧЁТЧИК, не единый score (антигейминг, принцип 10).

Прибор bin/assurance_graph.py (LF): --check/--docs/--self-test,
позиционный [ROOT] и --root; живая версия компонента пересчитывается
sha256 канонических байтов файла (CRLF→LF, НЕ хранится в данных);
свидетель = ре-аффирмация
поверх паспорта №3 (schema, 10 ключей, self-seal, claim паспорта ==
claim свидетеля); словарь кодов отказа 16 кодов запечатан prereg
E-0169; БЕЗ сети; БЕЗ Lean; БЕЗ нового гейта (№56).

Данные: lab/assurance/components.jsonl (5: 3 прибора цепи свидетельств
+ policy.json + contracts.json), lab/assurance/witnesses.jsonl
(6 ре-аффирмаций: E-0102/E-0149/E-0152/E-0166/E-0167/E-0168),
lab/tools/assurance-graph-examples.json (6 примеров),
docs/ASSURANCE-GRAPH.md (генерируется --docs, идемпотентен).

RED TOOL-ABSENT @ 906b33f (research/outputs/ASSURANCE-GRAPH-R1-RED.txt):
на baseline нет ни прибора, ни данных, ни entry манифеста — прогноз
0/6 rc=1 честно по прецеденту №73/№74/№81/№25/№77/№75/№79/№76:
T1 красит отсутствием прибора (exists-гвард, не исключение); T2 —
подача отсутствующего скрипта ловится гвардом; T3-T5 — MOD_OK-гварды
красят отсутствием модуля без traceback; T6 — манифест baseline
насчитывает 146 Python-тестов (не 147), entry нет.

GREEN: T1 живое --check rc=0 (маркеры: компонентов 5, свидетелей 6,
рёбер DEPENDS_ON 20, долг 0, примеров 6, итог OK); T2 мини-дерево без
данных → красный MISSING-DATA (fail-closed, не молчание); T3 порча
версии dep → INVALIDATED-BY (долг 1), dep на неизвестный компонент →
GHOST-DEP; T4 словарь кодов полон (ровно 16 запечатанных кодов);
T5 паспортная ветка: битый self-seal → BAD-RECORD, claim паспорта не
равен claim свидетеля → CLAIM-MISMATCH, артефакт не найден →
MISSING-ARTIFACT; рукописная правка docs → MISSING-DOCS красный,
--docs чинит и идемпотентен; T6 манифест 147 + entry
test_assurance_graph_r1.py (minimum_checks 6, runner custom-main,
после test_norms_pipeline_r1.py) + статика прибора: нет socket/urllib/
requests/http.client.

Границы (NOT-CLAIMED NC-025): набор компонент и свидетелей —
зарегистрированные списки, НЕ инвентаризация; долг — счётчик, не мера
риска; свежесть не равна истинности; commit-привязка и controls
паспортов не пересчитываются (№3); полный CI-PASS не заявляется
(residual C-0358 netns non-blocking); N/A не PASS.

Запуск: python tests/test_assurance_graph_r1.py
Windows и POSIX: без сети, без сборки; мутации — temp-корни
мини-деревьев; прибор вызывается subprocess и importlib.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
INSTRUMENT = ROOT / "bin" / "assurance_graph.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"

SEALED_CODES = {
    "MISSING-DATA", "BAD-ENTRY", "DUPLICATE-ID", "MISSING-PATH",
    "GHOST-PATH", "BAD-KIND", "BAD-WITNESS", "EMPTY-DEPS", "GHOST-DEP",
    "EMPTY-VERSION", "BAD-SHA", "MISSING-ARTIFACT", "BAD-RECORD",
    "CLAIM-MISMATCH", "INVALIDATED-BY", "MISSING-DOCS",
}

RESULTS: list[tuple[bool, str]] = []


def rec(ok: bool, desc: str) -> None:
    RESULTS.append((bool(ok), desc))
    print(f"{'[ok]' if ok else '[FAIL]'} {desc}")


def load_module():
    """MOD_OK-гвард: на baseline прибора нет — красим без traceback."""
    if not INSTRUMENT.is_file():
        return None
    spec = importlib.util.spec_from_file_location("ag_mod", INSTRUMENT)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_1_live() -> None:
    if not INSTRUMENT.is_file():
        rec(False, "T1 прибор bin/assurance_graph.py отсутствует на baseline (TOOL-ABSENT)")
        return
    p = subprocess.run([PY, str(INSTRUMENT), "--check"],
                        capture_output=True, text=True, timeout=300)
    out = p.stdout
    ok = (p.returncode == 0
          and "компонентов: 5" in out
          and "свидетелей: 6" in out
          and "рёбер DEPENDS_ON: 20" in out
          and "долг свидетельств: 0 (счётчик, не score)" in out
          and "примеров: 6" in out
          and "итог: --check OK (граф свидетельств fail-closed: "
              "INVALIDATED_BY механический, долг 0, паспорта живы)" in out)
    rec(ok, "T1 живое --check rc=0: 5 компонентов, 6 свидетелей, "
            "20 рёбер DEPENDS_ON, долг 0, 6 примеров, итог OK")


def check_2_no_data() -> None:
    if not INSTRUMENT.is_file():
        rec(False, "T2 прибор отсутствует на baseline (TOOL-ABSENT)")
        return
    with tempfile.TemporaryDirectory() as td:
        tree = Path(td)
        try:
            p = subprocess.run([PY, str(INSTRUMENT), "--check", str(tree)],
                               capture_output=True, text=True, timeout=300)
        except OSError as exc:
            rec(False, f"T2 подача прибора сломана: {exc}")
            return
        ok = p.returncode == 1 and "MISSING-DATA" in p.stdout
        rec(ok, "T2 мини-дерево без данных → MISSING-DATA красный "
                "(fail-closed, не молчание)")


def check_3_mutations() -> None:
    mod = load_module()
    if mod is None:
        rec(False, "T3 модуль прибора не загружается на baseline (TOOL-ABSENT)")
        return
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        t_a = mod._fixture_tree(base / "a", dep_version="sha256:" + "0" * 64)
        stats, problems = mod.graph_core(t_a)
        has_inv = (any("INVALIDATED-BY" in p for p in problems)
                   and stats["debt"] == 1)
        t_b = mod._fixture_tree(
            base / "b",
            witnesses=[{"id": "W-EX", "kind": "verification-record",
                        "artifact": "research/outputs/EX-OK-CLOSURE.verification-record.json",
                        "claim": "C-9001", "issued": "2026-12-11",
                        "deps": {"C-GHOST": "sha256:" + "0" * 64}}])
        _, problems_b = mod.graph_core(t_b)
        has_ghost = any("GHOST-DEP" in p for p in problems_b)
        rec(has_inv and has_ghost,
            "T3 порча версии dep → INVALIDATED-BY (долг 1); "
            "dep на неизвестный компонент → GHOST-DEP")


def check_4_codes() -> None:
    mod = load_module()
    if mod is None:
        rec(False, "T4 модуль прибора не загружается на baseline (TOOL-ABSENT)")
        return
    codes = set(mod.REFUSAL_CODES)
    ok = (codes == SEALED_CODES
          and len(mod.REFUSAL_CODES) == 16
          and all(str(v).strip() for v in mod.REFUSAL_CODES.values()))
    rec(ok, "T4 словарь кодов полон: ровно 16 запечатанных кодов, "
            "описания непустые")


def check_5_records_and_docs() -> None:
    mod = load_module()
    if mod is None:
        rec(False, "T5 модуль прибора не загружается на baseline (TOOL-ABSENT)")
        return
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        t_seal = mod._fixture_tree(base / "seal",
                                   record=mod._fixture_record(broken_seal=True))
        _, problems = mod.graph_core(t_seal)
        has_bad = any("BAD-RECORD" in p and "self-seal" in p for p in problems)
        t_claim = mod._fixture_tree(base / "claim", witness_claim="C-9002")
        _, problems = mod.graph_core(t_claim)
        has_mm = any("CLAIM-MISMATCH" in p for p in problems)
        t_art = mod._fixture_tree(
            base / "art",
            artifact="research/outputs/GONE.verification-record.json",
            missing_artifact=True)
        _, problems = mod.graph_core(t_art)
        has_missing = any("MISSING-ARTIFACT" in p for p in problems)
        t_docs = mod._fixture_tree(base / "docs")
        mod._mini_examples(t_docs)
        rc_d, _ = mod.run_docs(t_docs)
        docs_path = t_docs.joinpath(*mod.DOCS_REL.split("/"))
        docs_path.write_text(docs_path.read_text(encoding="utf-8")
                             + "рукописная строка\n", encoding="utf-8")
        rc_c, lines = mod.run_check(t_docs)
        has_red = rc_c == 1 and any("MISSING-DOCS" in l for l in lines)
        rc_d2, _ = mod.run_docs(t_docs)
        first = docs_path.read_bytes()
        rc_d3, _ = mod.run_docs(t_docs)
        second = docs_path.read_bytes()
        rc_c2, lines2 = mod.run_check(t_docs)
        docs_ok = (rc_d == 0 and has_red and rc_d2 == 0 and rc_d3 == 0
                   and first == second and rc_c2 == 0
                   and any(l.startswith("итог: --check OK") for l in lines2))
        rec(has_bad and has_mm and has_missing and docs_ok,
            "T5 битый self-seal → BAD-RECORD; claim mismatch → "
            "CLAIM-MISMATCH; нет артефакта → MISSING-ARTIFACT; "
            "рукописная правка docs → MISSING-DOCS, --docs чинит и "
            "идемпотентен")


def check_6_manifest_static() -> None:
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entries = data["python"]
        count = len(entries)
    except (OSError, ValueError, KeyError):
        rec(False, "T6 манифест не читается")
        return
    ids = [e.get("id") for e in entries]
    ok_count = count == 147 and "test_assurance_graph_r1.py" in ids
    entry_ok = False
    if "test_assurance_graph_r1.py" in ids:
        i = ids.index("test_assurance_graph_r1.py")
        e = entries[i]
        entry_ok = (e.get("minimum_checks") == 6
                    and e.get("runner") == "custom-main"
                    and e.get("path") == "tests/test_assurance_graph_r1.py"
                    and i > 0 and ids[i - 1] == "test_norms_pipeline_r1.py")
    static_ok = False
    if INSTRUMENT.is_file():
        src = INSTRUMENT.read_text(encoding="utf-8")
        static_ok = all(t not in src for t in
                        ("import socket", "urllib", "requests", "http.client"))
    rec(ok_count and entry_ok and static_ok,
        "T6 манифест 147 + entry (custom-main, minimum_checks 6, после "
        "test_norms_pipeline_r1.py) + статика прибора: нет socket/urllib/"
        "requests/http.client")


def main() -> int:
    check_1_live()
    check_2_no_data()
    check_3_mutations()
    check_4_codes()
    check_5_records_and_docs()
    check_6_manifest_static()
    failed = sum(1 for ok, _ in RESULTS if not ok)
    print(f"итог: {len(RESULTS) - failed}/6")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
