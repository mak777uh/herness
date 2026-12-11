"""assurance_graph — ASSURANCE-GRAPH-R1 (№18, E-0169): граф свидетельств
с рёбрами INVALIDATED_BY, fail-closed.

Задача №18 TASKS.md (строка 250): граф свидетельств с рёбрами
INVALIDATED_BY: изменение компонента → механическая инвалидация
зависимых свидетельств; ось «применимость/свежесть» — компонент X на
версии v, свидетельство выдано на v. Строится поверх №3 (паспорт
verification-record-v1, E-0102: REQUIRED_KEYS, self-seal канонического
JSON). Метрика «долг свидетельств» — СЧЁТЧИК, не единый score
(антигейминг, принцип 10): число инвалидированных зарегистрированных
свидетелей, не мера риска и не агрегат.

Данные (lab/assurance/, LF, jsonl по записи на строку):
- components.jsonl: id, kind ∈ {instrument, data}, path. Живая версия
  компонента НИКОГДА не хранится в данных — прибор пересчитывает sha256
  по каноническим байтам файла дерева (CRLF→LF, дисциплина репо
  .gitattributes eol=lf; подделка бессмысленна: сравнивать не с чем,
  кроме живого файла).
- witnesses.jsonl: id, kind=verification-record, artifact (путь
  паспорта в дереве), claim, issued, deps {COMPONENT: версия при
  выдаче, sha256:64hex}. Свидетель = РЕ-АФФИРМАЦИЯ: паспорт живёт в
  дереве (№3), свидетель регистрирует версии зависимостей, на которых
  паспорт применим. issued — дата регистрации, НЕ дата паспорта.

Граф: узлы = компоненты ∪ свидетели; ребро DEPENDS_ON (свидетель →
компонент) выводится из deps; ребро INVALIDATED_BY выводится
механически: версия dep ≠ живой sha256 файла → свидетель инвалидирован
(долг +1 на свидетеля, рёбра считаются отдельно). Никакой
инвалидации «по понятию» — только байтовое равенство версий.

Паспортная ветка (поверх №3): artifact свидетеля обязан быть валидным
паспортом verification-record-v1: schema, 10 обязательных ключей,
self-seal sha256 канонического JSON, claim паспорта == claim
свидетеля. Инструмент НЕ передоказывает №3: commit-привязка и controls
паспорта не пересчитываются (граница честно).

Контракт (fail-closed, словарь кодов отказа запечатан prereg E-0169):
- --check [ROOT] (плюс --root): все проверки; маркеры итога; примеры
  lab/tools/assurance-graph-examples.json воспроизводятся детектором
  на изолированных деревьях; docs/ASSURANCE-GRAPH.md сверяется с
  регенерацией ТОЛЬКО на зелёных данных (прецедент №76: сверка
  осмысленна на зелёных). Exit 0/1; ROOT не найден — exit 2.
- --docs [ROOT]: ГЕНЕРАЦИЯ docs/ASSURANCE-GRAPH.md (единственная
  пишущая команда; идемпотентна; на красных данных отказывается
  писать). Exit 0/1.
- --self-test: 11 кейсов на песочнице (мутации попадают в проверяемое
  дерево — урок E-0153: --root, НЕ позиционно). Exit 0/1.

Границы (NOT-CLAIMED NC-025): набор компонент и свидетелей —
зарегистрированные списки (5 и 6), НЕ инвентаризация репозитория;
неперечисленные компоненты не заявляются ни свежими, ни безопасными;
долг — счётчик зарегистрированных свидетелей, не мера риска;
свежесть ≠ истинность: инвалидированный свидетель не обязан быть
ложным, а валидный — пере-подтверждённым содержательно; полный
CI-PASS не заявляется (residual C-0358 netns non-blocking); N/A ≠
PASS. БЕЗ сети (импорт сетевых модулей запрещён статикой suite T6);
БЕЗ Lean.
Near-collision: assumptions_registry.py / assumptions-map.json —
«карта допущений», ДРУГОЙ концепт; гварды среза по ТОЧНЫМ путям
(bin/assurance_graph.py, lab/assurance/components.jsonl,
lab/assurance/witnesses.jsonl, tests/test_assurance_graph_r1.py,
docs/ASSURANCE-GRAPH.md).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT_DEFAULT = Path(__file__).resolve().parents[1]
COMPONENTS_REL = "lab/assurance/components.jsonl"
WITNESSES_REL = "lab/assurance/witnesses.jsonl"
EXAMPLES_REL = "lab/tools/assurance-graph-examples.json"
DOCS_REL = "docs/ASSURANCE-GRAPH.md"
RECORD_SCHEMA = "verification-record-v1"
RECORD_KEYS = ("schema", "artifact", "claim", "experiment", "commit",
               "generated_at", "interpreter", "toolchain", "controls",
               "record_sha256")
COMPONENT_KINDS = ("instrument", "data")
WITNESS_KINDS = ("verification-record",)
SHA_RE = re.compile(r"^sha256:[0-9a-f]{64}$")

# --- словарь кодов отказа (запечатан prereg E-0169; отказ с кодом, не молчание) ---
REFUSAL_CODES = {
    "MISSING-DATA": "нет lab/assurance/components.jsonl или witnesses.jsonl (fail-closed, не молчание)",
    "BAD-ENTRY": "строка jsonl не парсится как JSON или без id",
    "DUPLICATE-ID": "повтор id в components.jsonl или witnesses.jsonl",
    "MISSING-PATH": "у компонента нет path",
    "GHOST-PATH": "path компонента не существует в дереве",
    "BAD-KIND": "kind компонента вне {instrument, data}",
    "BAD-WITNESS": "у свидетеля нет artifact/claim/issued, kind вне {verification-record} или deps не словарь",
    "EMPTY-DEPS": "свидетель без deps: без зависимостей ось свежести не определена",
    "GHOST-DEP": "dep ссылается на неизвестный компонент",
    "EMPTY-VERSION": "пустая версия dep",
    "BAD-SHA": "версия dep не sha256:64hex",
    "MISSING-ARTIFACT": "артефакт свидетеля (паспорт) не найден в дереве",
    "BAD-RECORD": "паспорт невалиден: schema, 10 ключей или self-seal не сходится (№3)",
    "CLAIM-MISMATCH": "claim паспорта не равен claim свидетеля",
    "INVALIDATED-BY": "версия dep не равна живой версии компонента: свидетель инвалидирован",
    "MISSING-DOCS": "docs/ASSURANCE-GRAPH.md отсутствует или не совпадает с регенерацией",
}


def canonical(obj: object) -> bytes:
    """Канонический JSON: отсортированные ключи, без пробелов, UTF-8 (№3)."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    """Версия компонента: sha256 КАНОНИЧЕСКИХ байтов файла (CRLF→LF,
    дисциплина репо .gitattributes: *.json/*.py text eol=lf). Версия
    инвариантна к переносам строк checkout (CRLF-рабочая копия и
    LF-clean-clone/git archive — одна версия) и чувствительна к любому
    изменению содержимого. Дефект (6) доводки: пин COMP-005, посчитанный
    по CRLF-байтам рабочего дерева, не совпал с LF-байтами git archive —
    разведка 3436 ABORT по INVALIDATED-BY честно; пин пересчитан."""
    return sha256_hex(path.read_bytes().replace(b"\r\n", b"\n"))


def code(key: str) -> str:
    return f"{key}: {REFUSAL_CODES[key]}"


def read_jsonl(path: Path, what: str, problems: list[str]):
    """jsonl по записи на строку; None = файла нет (вызов решает код)."""
    if not path.is_file():
        return None
    records: list[tuple[int, dict]] = []
    text = path.read_text(encoding="utf-8")
    for i, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s:
            continue
        try:
            obj = json.loads(s)
        except ValueError as exc:
            problems.append(f"{what} строка {i}: {code('BAD-ENTRY')} ({exc})")
            continue
        if not isinstance(obj, dict) or not obj.get("id"):
            problems.append(f"{what} строка {i}: {code('BAD-ENTRY')}")
            continue
        records.append((i, obj))
    return records


def validate_record(path: Path) -> list[str]:
    """Паспорт verification-record-v1: schema, ключи, self-seal (№3)."""
    try:
        rec = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        return [f"{code('BAD-RECORD')} (не JSON: {exc})"]
    if not isinstance(rec, dict):
        return [f"{code('BAD-RECORD')} (не объект)"]
    msgs: list[str] = []
    if rec.get("schema") != RECORD_SCHEMA:
        msgs.append(f"{code('BAD-RECORD')} (schema {rec.get('schema')!r} != {RECORD_SCHEMA})")
    missing = [k for k in RECORD_KEYS if k not in rec]
    if missing:
        msgs.append(f"{code('BAD-RECORD')} (нет ключей: {', '.join(missing)})")
    seal = rec.get("record_sha256")
    if not isinstance(seal, str):
        msgs.append(f"{code('BAD-RECORD')} (record_sha256 не строка)")
    else:
        digest = sha256_hex(canonical(
            {k: v for k, v in rec.items() if k != "record_sha256"}))
        if digest != seal:
            msgs.append(f"{code('BAD-RECORD')} (self-seal не сходится: паспорт изменён после запечатывания)")
    return msgs


def load_components(root: Path, problems: list[str]) -> dict[str, dict]:
    """Компоненты графа; живая версия = sha256 канонических байтов файла (CRLF→LF, не хранится в данных)."""
    path = root.joinpath(*COMPONENTS_REL.split("/"))
    data = read_jsonl(path, "компонент", problems)
    if data is None:
        return {}
    comps: dict[str, dict] = {}
    for i, obj in data:
        cid = obj["id"]
        if cid in comps:
            problems.append(f"компонент {cid} строка {i}: {code('DUPLICATE-ID')}")
            continue
        p = obj.get("path")
        if not isinstance(p, str) or not p:
            problems.append(f"компонент {cid} строка {i}: {code('MISSING-PATH')}")
            comps[cid] = {"id": cid, "kind": None, "path": None,
                          "live": None, "line": i}
            continue
        f = root.joinpath(*p.split("/"))
        if not f.is_file():
            problems.append(f"компонент {cid} ({p}): {code('GHOST-PATH')}")
            comps[cid] = {"id": cid, "kind": None, "path": p,
                          "live": None, "line": i}
            continue
        kind = obj.get("kind")
        if kind not in COMPONENT_KINDS:
            problems.append(f"компонент {cid} ({p}): {code('BAD-KIND')}")
            comps[cid] = {"id": cid, "kind": kind, "path": p,
                          "live": None, "line": i}
            continue
        comps[cid] = {"id": cid, "kind": kind, "path": p,
                      "live": sha256_file(f), "line": i}
    return comps


def load_witnesses(root: Path, comps: dict[str, dict],
                    problems: list[str]) -> tuple[dict[str, dict], int]:
    """Свидетели: структура, паспорт, deps, механическая инвалидация."""
    path = root.joinpath(*WITNESSES_REL.split("/"))
    data = read_jsonl(path, "свидетель", problems)
    if data is None:
        return {}, 0
    wits: dict[str, dict] = {}
    edges = 0
    for i, obj in data:
        wid = obj["id"]
        if wid in wits:
            problems.append(f"свидетель {wid} строка {i}: {code('DUPLICATE-ID')}")
            continue
        artifact = obj.get("artifact")
        claim = obj.get("claim")
        issued = obj.get("issued")
        kind = obj.get("kind")
        deps = obj.get("deps")
        if (not isinstance(artifact, str) or not artifact
                or not isinstance(claim, str) or not claim
                or not isinstance(issued, str) or not issued
                or kind not in WITNESS_KINDS
                or not isinstance(deps, dict)):
            problems.append(f"свидетель {wid} строка {i}: {code('BAD-WITNESS')}")
            continue
        if not deps:
            problems.append(f"свидетель {wid}: {code('EMPTY-DEPS')}")
            continue
        structural = False
        for dep in sorted(deps):
            if dep not in comps:
                problems.append(f"свидетель {wid}: dep {dep}: {code('GHOST-DEP')}")
                structural = True
                continue
            ver = deps[dep]
            if not isinstance(ver, str) or not ver:
                problems.append(f"свидетель {wid}: dep {dep}: {code('EMPTY-VERSION')}")
                structural = True
                continue
            if not SHA_RE.match(ver):
                problems.append(f"свидетель {wid}: dep {dep}: {code('BAD-SHA')}")
                structural = True
        rec_path = root.joinpath(*artifact.split("/"))
        if not rec_path.is_file():
            problems.append(f"свидетель {wid}: {artifact}: {code('MISSING-ARTIFACT')}")
            structural = True
        else:
            rec_problems = validate_record(rec_path)
            for rp in rec_problems:
                problems.append(f"свидетель {wid}: {artifact}: {rp}")
                structural = True
            if not rec_problems:
                rec = json.loads(rec_path.read_text(encoding="utf-8"))
                if rec.get("claim") != claim:
                    problems.append(
                        f"свидетель {wid}: {artifact}: {code('CLAIM-MISMATCH')} "
                        f"(паспорт {rec.get('claim')}, свидетель {claim})")
                    structural = True
        if structural:
            wits[wid] = {"id": wid, "claim": claim, "artifact": artifact,
                         "issued": issued, "deps": deps,
                         "invalidated": [], "structural": True}
            continue
        # INVALIDATED_BY: версия dep ≠ живой версии файла (механика, не семантика)
        inv = [dep for dep in sorted(deps)
               if comps[dep].get("live") is not None
               and deps[dep] != comps[dep]["live"]]
        edges += len(deps)
        if inv:
            problems.append(
                f"свидетель {wid}: {', '.join(inv)}: {code('INVALIDATED-BY')} "
                f"(свидетель выдан на старых версиях, файлы дерева ушли)")
        wits[wid] = {"id": wid, "claim": claim, "artifact": artifact,
                     "issued": issued, "deps": deps,
                     "invalidated": inv, "structural": False}
    return wits, edges


def graph_core(root: Path) -> tuple[dict, list[str]]:
    """Ядро графа без docs/примеров: данные + живые версии + инвалидация."""
    problems: list[str] = []
    comps_path = root.joinpath(*COMPONENTS_REL.split("/"))
    wits_path = root.joinpath(*WITNESSES_REL.split("/"))
    if not comps_path.is_file() or not wits_path.is_file():
        missing = [rel for rel, p in ((COMPONENTS_REL, comps_path),
                                      (WITNESSES_REL, wits_path))
                   if not p.is_file()]
        problems.append(f"{code('MISSING-DATA')} (нет: {', '.join(missing)})")
        return {"components": 0, "witnesses": 0, "edges": 0, "debt": 0,
                "inv_edges": 0, "comps_map": {}, "wits_map": {}}, problems
    comps = load_components(root, problems)
    wits, edges = load_witnesses(root, comps, problems)
    debt = sum(1 for w in wits.values() if w["invalidated"])
    inv_edges = sum(len(w["invalidated"]) for w in wits.values())
    return {"components": len(comps), "witnesses": len(wits),
            "edges": edges, "debt": debt, "inv_edges": inv_edges,
            "comps_map": comps, "wits_map": wits}, problems


def load_examples(root: Path):
    path = root.joinpath(*EXAMPLES_REL.split("/"))
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("examples", [])


def replay_example(ex: dict) -> tuple[bool, list[str]]:
    """Пример воспроизводится детектором на изолированном дереве."""
    with tempfile.TemporaryDirectory() as td:
        tree = Path(td)
        (tree / "lab" / "assurance").mkdir(parents=True)
        comp_lines = [json.dumps(c, ensure_ascii=False, sort_keys=True)
                      for c in ex.get("components", [])]
        wit_lines = [json.dumps(w, ensure_ascii=False, sort_keys=True)
                     for w in ex.get("witnesses", [])]
        (tree / "lab" / "assurance" / "components.jsonl").write_text(
            "\n".join(comp_lines) + "\n", encoding="utf-8")
        (tree / "lab" / "assurance" / "witnesses.jsonl").write_text(
            "\n".join(wit_lines) + "\n", encoding="utf-8")
        for rel, content in ex.get("files", {}).items():
            f = tree.joinpath(*rel.split("/"))
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(content, encoding="utf-8")
        for rel, rec in ex.get("records", {}).items():
            f = tree.joinpath(*rel.split("/"))
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n",
                         encoding="utf-8")
        stats, problems = graph_core(tree)
        expect = ex.get("expect", "")
        if expect == "ok":
            return (not problems and stats["debt"] == 0), problems
        if expect.startswith("refuse:"):
            want = expect.split(":", 1)[1]
            return any(want in pr for pr in problems), problems
        return False, [f"пример {ex.get('id')}: неизвестное ожидание {expect!r}"]


def docs_text(root: Path, stats: dict) -> str:
    """Literate-карта графа: механика, компоненты, свидетели, долг, границы."""
    comps = stats["comps_map"]
    wits = stats["wits_map"]
    L: list[str] = []
    L.append("# ASSURANCE-GRAPH — граф свидетельств (№18, E-0169)")
    L.append("")
    L.append("Сгенерировано: python3 bin/assurance_graph.py --docs. Файл НЕ")
    L.append("правится руками: --check сверяет его с регенерацией, рукописная")
    L.append("правка — RED MISSING-DOCS (прецедент ASSUMPTIONS.md,")
    L.append("docs/NORMS-PIPELINE.md).")
    L.append("")
    L.append("## Механика (fail-closed)")
    L.append("")
    L.append("- узлы: компоненты (lab/assurance/components.jsonl) и свидетели")
    L.append("  (lab/assurance/witnesses.jsonl); живая версия компонента —")
    L.append("  sha256 канонических байтов файла дерева (CRLF→LF),")
    L.append("  пересчитывается прибором и НИКОГДА не")
    L.append("  хранится в данных;")
    L.append("- ребро DEPENDS_ON: свидетель → компонент из deps свидетеля;")
    L.append("- ребро INVALIDATED_BY: версия dep ≠ живой sha256 файла →")
    L.append("  свидетель инвалидирован механически (изменение компонента")
    L.append("  инвалидирует зависимые свидетельства без человеческого суждения);")
    L.append("- свидетель — ре-аффирмация поверх паспорта №3 (verification-")
    L.append("record-v1): schema, 10 ключей, self-seal, claim паспорта ==")
    L.append("  claim свидетеля;")
    L.append("- отказ с кодом, не молчание: словарь кодов запечатан в prereg")
    L.append("  E-0169; N/A ≠ PASS.")
    L.append("")
    L.append(f"## Компоненты ({len(comps)})")
    L.append("")
    for cid in sorted(comps):
        c = comps[cid]
        if c.get("live"):
            L.append(f"- {cid} ({c['kind']}) {c['path']} — {c['live']}")
        else:
            L.append(f"- {cid} {c.get('path') or 'БЕЗ-PATH'} — версия недоступна")
    L.append("")
    L.append(f"## Свидетели ({len(wits)})")
    L.append("")
    for wid in sorted(wits):
        w = wits[wid]
        deps = ", ".join(sorted(w["deps"]))
        state = "инвалидирован" if w["invalidated"] else "жив"
        L.append(f"- {wid} ({w['issued']}) claim {w['claim']}: {w['artifact']}")
        L.append(f"  deps: {deps} — {state}")
        if w["invalidated"]:
            L.append(f"  INVALIDATED_BY: {', '.join(w['invalidated'])}")
    L.append("")
    L.append("## Долг свидетельств")
    L.append("")
    L.append(f"- долг свидетельств: {stats['debt']} (счётчик, не score);")
    L.append(f"- рёбер DEPENDS_ON: {stats['edges']};")
    L.append(f"- рёбер INVALIDATED_BY: {stats['inv_edges']};")
    L.append("- долг — число инвалидированных зарегистрированных свидетелей;")
    L.append("  ликвидируется пере-регистрацией свидетеля на живых версиях")
    L.append("  (новая строка witnesses.jsonl, история не переписывается).")
    L.append("")
    L.append("## Границы (NOT-CLAIMED NC-025)")
    L.append("")
    L.append("- набор компонент и свидетелей — зарегистрированные списки, НЕ")
    L.append("  инвентаризация репозитория; неперечисленные компоненты не")
    L.append("  заявляются ни свежими, ни безопасными;")
    L.append("- долг — счётчик, не мера риска и не единый score (принцип 10);")
    L.append("- свежесть ≠ истинность: инвалидированный свидетель не обязан")
    L.append("  быть ложным, валидный — не пере-подтверждён содержательно;")
    L.append("- commit-привязка и controls паспортов не пересчитываются (№3);")
    L.append("- полный CI-PASS не заявляется (residual C-0358 netns")
    L.append("  non-blocking).")
    L.append("")
    return "\n".join(L)


def run_check(root: Path) -> tuple[int, list[str]]:
    stats, problems = graph_core(root)
    core_green = not problems
    lines: list[str] = []
    examples = load_examples(root)
    ex_count = 0
    examples_ok = True
    if examples is None:
        problems.append(f"{code('MISSING-DATA')} (нет {EXAMPLES_REL})")
        examples_ok = False
    else:
        for ex in examples:
            ex_count += 1
            ok, probs = replay_example(ex)
            if not ok:
                examples_ok = False
                detail = "; ".join(probs)[:200] if probs else "ожидался отказ, получен ok"
                problems.append(f"пример {ex.get('id')}: не воспроизводится ({detail})")
    if core_green and stats["debt"] == 0 and examples_ok:
        docs_path = root.joinpath(*DOCS_REL.split("/"))
        expected = docs_text(root, stats)
        if not docs_path.is_file():
            problems.append(f"{code('MISSING-DOCS')} (нет {DOCS_REL})")
        elif docs_path.read_text(encoding="utf-8") != expected:
            problems.append(f"{code('MISSING-DOCS')} (не совпадает с регенерацией --docs)")
    lines.append(f"компонентов: {stats['components']}")
    lines.append(f"свидетелей: {stats['witnesses']}")
    lines.append(f"рёбер DEPENDS_ON: {stats['edges']}")
    lines.append(f"долг свидетельств: {stats['debt']} (счётчик, не score)")
    if stats["inv_edges"]:
        lines.append(f"рёбер INVALIDATED_BY: {stats['inv_edges']}")
    lines.append(f"примеров: {ex_count}")
    if problems:
        lines.extend(problems)
        lines.append("итог: --check RED")
        return 1, lines
    lines.append("итог: --check OK (граф свидетельств fail-closed: "
                 "INVALIDATED_BY механический, долг 0, паспорта живы)")
    return 0, lines


def run_docs(root: Path) -> tuple[int, list[str]]:
    stats, problems = graph_core(root)
    lines: list[str] = []
    if problems or stats["debt"]:
        lines.extend(problems)
        lines.append("данные графа красные — --docs отказывается писать (fail-closed)")
        return 1, lines
    examples = load_examples(root)
    if examples is None:
        lines.append(f"{code('MISSING-DATA')} (нет {EXAMPLES_REL}) — --docs отказывается писать")
        return 1, lines
    for ex in examples:
        ok, probs = replay_example(ex)
        if not ok:
            detail = "; ".join(probs)[:200] if probs else "ожидался отказ, получен ok"
            lines.append(f"пример {ex.get('id')}: не воспроизводится ({detail}) — --docs отказывается писать")
            return 1, lines
    text = docs_text(root, stats)
    docs_path = root.joinpath(*DOCS_REL.split("/"))
    docs_path.parent.mkdir(parents=True, exist_ok=True)
    docs_path.write_text(text, encoding="utf-8", newline="\n")
    lines.append(f"docs: {len(text.splitlines())} строк ({DOCS_REL})")
    return 0, lines


# --- self-test: 11 кейсов, мутации в проверяемое дерево (урок E-0153) ---

FIXTURE_TOOL = "print('fixture')\n"


def _fixture_record(claim: str = "C-9001",
                    artifact: str = "research/outputs/EX-OK-CLOSURE.verification-record.json",
                    experiment: str = "E-9001",
                    broken_seal: bool = False) -> dict:
    rec = {
        "schema": RECORD_SCHEMA,
        "artifact": "research/outputs/EX-OK-CLOSURE.txt",
        "claim": claim,
        "experiment": experiment,
        "commit": "0" * 40,
        "generated_at": "2026-12-11T00:00:00Z",
        "interpreter": {"implementation": "CPython",
                        "version": "3.14.0",
                        "platform": "test"},
        "toolchain": {"git": "git version test"},
        "controls": {"claims_total": 1},
    }
    seal = sha256_hex(canonical(rec))
    if broken_seal:
        seal = "sha256:" + "0" * 64
    rec["record_sha256"] = seal
    return rec


def _fixture_tree(base: Path, *, dep_version: str | None = None,
                  comp_id: str = "C-EX",
                  witnesses: list[dict] | None = None,
                  components: list[dict] | None = None,
                  record: dict | None = None,
                  witness_claim: str = "C-9001",
                  artifact: str | None = None,
                  missing_artifact: bool = False,
                  raw_witnesses: str | None = None) -> Path:
    """Зелёное мини-дерево по умолчанию; мутации — параметрами."""
    tree = base / "tree"
    (tree / "lab" / "assurance").mkdir(parents=True)
    (tree / "bin").mkdir()
    (tree / "research" / "outputs").mkdir(parents=True)
    (tree / "bin" / "fake_tool.py").write_text(FIXTURE_TOOL, encoding="utf-8")
    tool_sha = sha256_hex(FIXTURE_TOOL.encode("utf-8"))
    comp_lines = components if components is not None else [
        {"id": comp_id, "kind": "instrument", "path": "bin/fake_tool.py"}]
    (tree / "lab" / "assurance" / "components.jsonl").write_text(
        "\n".join(json.dumps(c, ensure_ascii=False) for c in comp_lines) + "\n",
        encoding="utf-8")
    art = artifact or "research/outputs/EX-OK-CLOSURE.verification-record.json"
    wits = witnesses if witnesses is not None else [{
        "id": "W-EX", "kind": "verification-record", "artifact": art,
        "claim": witness_claim, "issued": "2026-12-11",
        "deps": {comp_id: tool_sha if dep_version is None else dep_version}}]
    if raw_witnesses is not None:
        (tree / "lab" / "assurance" / "witnesses.jsonl").write_text(
            raw_witnesses, encoding="utf-8")
    else:
        (tree / "lab" / "assurance" / "witnesses.jsonl").write_text(
            "\n".join(json.dumps(w, ensure_ascii=False) for w in wits) + "\n",
            encoding="utf-8")
    rec = record if record is not None else _fixture_record()
    if not missing_artifact:
        rec_path = tree.joinpath(*art.split("/"))
        rec_path.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n",
                            encoding="utf-8")
    return tree


def _mini_examples(tree: Path) -> None:
    """Мини-файл примеров для полного --check на мини-дереве."""
    ex = {"schema": "assurance-graph-examples/1",
          "examples": [{
              "id": "ok-mini", "kind": "graph", "expect": "ok",
              "files": {"bin/t.py": "print(1)\n"},
              "components": [{"id": "C-1", "kind": "instrument",
                              "path": "bin/t.py"}],
              "records": {"research/outputs/MINI.verification-record.json":
                          _fixture_record(claim="C-9001",
                                          artifact="research/outputs/MINI.verification-record.json")},
              "witnesses": [{
                  "id": "W-1", "kind": "verification-record",
                  "artifact": "research/outputs/MINI.verification-record.json",
                  "claim": "C-9001", "issued": "2026-12-11",
                  "deps": {"C-1": sha256_hex(b"print(1)\n")}}]}]}
    path = tree.joinpath(*EXAMPLES_REL.split("/"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ex, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")


def self_test() -> int:
    results: list[tuple[bool, str]] = []

    def rec(ok: bool, desc: str) -> None:
        results.append((bool(ok), desc))
        print(f"{'[ok]' if ok else '[FAIL]'} {desc}")

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)

        # 1. ok: зелёное мини-дерево, полный --check (docs + примеры)
        t1 = _fixture_tree(base / "c1")
        _mini_examples(t1)
        rc_d, _ = run_docs(t1)
        rc_c, lines_c = run_check(t1)
        rec(rc_d == 0 and rc_c == 0
            and any(l == "долг свидетельств: 0 (счётчик, не score)" for l in lines_c)
            and any(l.startswith("итог: --check OK") for l in lines_c),
            "1 ok: зелёное мини-дерево rc=0, долг 0, итог OK")

        # 2. нет данных → красный fail-closed (не молчание)
        t2 = base / "c2"
        t2.mkdir()
        rc, lines = run_check(t2)
        rec(rc == 1 and any("MISSING-DATA" in l for l in lines),
            "2 no-data: пустое дерево → MISSING-DATA красный, не молчание")

        # 3. INVALIDATED-BY: версия dep ≠ живой версии → долг 1
        t3 = _fixture_tree(base / "c3", dep_version="sha256:" + "0" * 64)
        rc, lines = run_check(t3)
        rec(rc == 1
            and any("INVALIDATED-BY" in l for l in lines)
            and any(l == "долг свидетельств: 1 (счётчик, не score)" for l in lines),
            "3 invalidated: версия dep разошлась → INVALIDATED-BY, долг 1")

        # 4. GHOST-DEP: dep на неизвестный компонент
        t4 = _fixture_tree(base / "c4",
                           witnesses=[{"id": "W-EX", "kind": "verification-record",
                                       "artifact": "research/outputs/EX-OK-CLOSURE.verification-record.json",
                                       "claim": "C-9001", "issued": "2026-12-11",
                                       "deps": {"C-GHOST": "sha256:" + "0" * 64}}])
        _, problems = graph_core(t4)
        rec(any("GHOST-DEP" in p for p in problems),
            "4 ghost-dep: dep на неизвестный компонент → GHOST-DEP")

        # 5. версии: пустая → EMPTY-VERSION; не sha256:64hex → BAD-SHA
        t5a = _fixture_tree(base / "c5a", dep_version="")
        _, problems_a = graph_core(t5a)
        t5b = _fixture_tree(base / "c5b", dep_version="deadbeef")
        _, problems_b = graph_core(t5b)
        rec(any("EMPTY-VERSION" in p for p in problems_a)
            and any("BAD-SHA" in p for p in problems_b),
            "5 versions: пустая версия → EMPTY-VERSION, мусорная → BAD-SHA")

        # 6. BAD-RECORD: битый self-seal паспорта
        t6 = _fixture_tree(base / "c6", record=_fixture_record(broken_seal=True))
        _, problems = graph_core(t6)
        rec(any("BAD-RECORD" in p and "self-seal" in p for p in problems),
            "6 bad-record: битый self-seal паспорта → BAD-RECORD")

        # 7. CLAIM-MISMATCH: claim паспорта ≠ claim свидетеля
        t7 = _fixture_tree(base / "c7", witness_claim="C-9002")
        _, problems = graph_core(t7)
        rec(any("CLAIM-MISMATCH" in p for p in problems),
            "7 claim-mismatch: claim паспорта ≠ свидетеля → CLAIM-MISMATCH")

        # 8. компонентно-артефактная ветка: MISSING-PATH/GHOST-PATH/
        #    BAD-KIND/MISSING-ARTIFACT
        t8a = _fixture_tree(base / "c8a",
                            components=[{"id": "C-EX", "kind": "instrument"}])
        _, problems = graph_core(t8a)
        has_mp = any("MISSING-PATH" in p for p in problems)
        t8b = _fixture_tree(base / "c8b",
                            components=[{"id": "C-EX", "kind": "instrument",
                                        "path": "bin/nope.py"}])
        _, problems = graph_core(t8b)
        has_gp = any("GHOST-PATH" in p for p in problems)
        t8c = _fixture_tree(base / "c8c",
                            components=[{"id": "C-EX", "kind": "ghost",
                                         "path": "bin/fake_tool.py"}])
        _, problems = graph_core(t8c)
        has_bk = any("BAD-KIND" in p for p in problems)
        t8d = _fixture_tree(base / "c8d",
                            artifact="research/outputs/GONE.verification-record.json",
                            missing_artifact=True)
        _, problems = graph_core(t8d)
        has_ma = any("MISSING-ARTIFACT" in p for p in problems)
        rec(has_mp and has_gp and has_bk and has_ma,
            "8 ветка структуры: MISSING-PATH/GHOST-PATH/BAD-KIND/MISSING-ARTIFACT")

        # 9. docs: рукописная правка → MISSING-DOCS; регенерация чинит,
        #    идемпотентна
        t9 = _fixture_tree(base / "c9")
        _mini_examples(t9)
        run_docs(t9)
        docs_path = t9.joinpath(*DOCS_REL.split("/"))
        docs_path.write_text(docs_path.read_text(encoding="utf-8")
                             + "рукописная строка\n", encoding="utf-8")
        rc, lines = run_check(t9)
        has_red = rc == 1 and any("MISSING-DOCS" in l for l in lines)
        rc_d, _ = run_docs(t9)
        first = docs_path.read_bytes()
        rc_d2, _ = run_docs(t9)
        second = docs_path.read_bytes()
        rc_c2, lines_c2 = run_check(t9)
        rec(has_red and rc_d == 0 and rc_d2 == 0 and first == second
            and rc_c2 == 0 and any(l.startswith("итог: --check OK") for l in lines_c2),
            "9 docs: правка → MISSING-DOCS, --docs чинит и идемпотентен")

        # 10. детерминизм: двойной прогон идентичен
        t10 = _fixture_tree(base / "c10")
        _mini_examples(t10)
        run_docs(t10)
        r1, l1 = run_check(t10)
        r2, l2 = run_check(t10)
        rec(r1 == r2 and l1 == l2,
            "10 детерминизм: двойной прогон идентичен")

        # 11. изоляция кодов: DUPLICATE-ID/EMPTY-DEPS/BAD-WITNESS/BAD-ENTRY
        #     + словарь кодов полон (16)
        raw = "\n".join([
            json.dumps({"id": "W-EX", "kind": "verification-record",
                        "artifact": "research/outputs/EX-OK-CLOSURE.verification-record.json",
                        "claim": "C-9001", "issued": "2026-12-11",
                        "deps": {"C-EX": sha256_hex(FIXTURE_TOOL.encode("utf-8"))}},
                       ensure_ascii=False),
            json.dumps({"id": "W-EX", "kind": "verification-record",
                        "artifact": "research/outputs/EX-OK-CLOSURE.verification-record.json",
                        "claim": "C-9001", "issued": "2026-12-11",
                        "deps": {"C-EX": sha256_hex(FIXTURE_TOOL.encode("utf-8"))}},
                       ensure_ascii=False),
            json.dumps({"id": "W-EMPTY", "kind": "verification-record",
                        "artifact": "research/outputs/EX-OK-CLOSURE.verification-record.json",
                        "claim": "C-9001", "issued": "2026-12-11", "deps": {}},
                       ensure_ascii=False),
            json.dumps({"id": "W-NOISSUE", "kind": "verification-record",
                        "artifact": "research/outputs/EX-OK-CLOSURE.verification-record.json",
                        "claim": "C-9001", "deps": {"C-EX": "x"}},
                       ensure_ascii=False),
            "{битая строка",
        ]) + "\n"
        t11 = _fixture_tree(base / "c11", raw_witnesses=raw)
        _, problems = graph_core(t11)
        has_dup = any("DUPLICATE-ID" in p for p in problems)
        has_ed = any("EMPTY-DEPS" in p for p in problems)
        has_bw = any("BAD-WITNESS" in p for p in problems)
        has_be = any("BAD-ENTRY" in p for p in problems)
        rec(has_dup and has_ed and has_bw and has_be
            and len(REFUSAL_CODES) == 16,
            "11 изоляция: DUPLICATE-ID/EMPTY-DEPS/BAD-WITNESS/BAD-ENTRY, словарь 16")

    n_ok = sum(1 for ok, _ in results if ok)
    print(f"self-test: {n_ok}/{len(results)}")
    return 0 if n_ok == len(results) else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="assurance_graph.py",
        description="ASSURANCE-GRAPH-R1 (№18, E-0169): граф свидетельств "
                    "с рёбрами INVALIDATED_BY (fail-closed)")
    ap.add_argument("--check", action="store_true",
                    help="все проверки на живом дереве")
    ap.add_argument("--docs", action="store_true",
                    help="генерация docs/ASSURANCE-GRAPH.md (идемпотентна)")
    ap.add_argument("--self-test", action="store_true",
                    help="11 кейсов на песочнице")
    ap.add_argument("--root", default=None, help="корень дерева (или позиционно)")
    ap.add_argument("root_pos", nargs="?", default=None,
                    help="корень дерева (позиционно)")
    args = ap.parse_args(argv)
    modes = [args.check, args.docs, args.self_test]
    if sum(bool(m) for m in modes) != 1:
        print("нужен ровно один режим: --check, --docs или --self-test")
        return 2
    if args.self_test:
        return self_test()
    root_arg = args.root or args.root_pos
    root = Path(root_arg).resolve() if root_arg else ROOT_DEFAULT
    if not root.is_dir():
        print(f"ROOT не найден: {root}")
        return 2
    if args.check:
        rc, lines = run_check(root)
    else:
        rc, lines = run_docs(root)
    for line in lines:
        print(line)
    return rc


if __name__ == "__main__":
    sys.exit(main())
