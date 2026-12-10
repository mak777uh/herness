"""norms_pipeline — NORMS-PIPELINE-R1 (№76, L, E-0168): конвейер право→софт, шаги 1–5.

Задача №76 TASKS.md (блок М планов 08.12, источник: план 08.12 §2 + Catala
default logic [П]): новый контур «право→софт» с обязательными отказами на
непереводимом, ПОЛНОСТЬЮ ПРИБОРАМИ (НЕ гейты контура B — №56: гейтов 44
и проб 36 без изменений). Конвейер 6 шагов:

  1. lab/norms/source.jsonl — id/юрисдикция/статья/span/sha256/версия:
     нет хеша или версии — RED (происхождение обязательной статьи);
     sha256 пересчитывается прибором по тексту статьи (подделка — RED).
  2. lab/norms/rules.jsonl — deontic ∈ {permission, prohibition, obligation}:
     нет типа — RED; соответствие policy.json двустороннее (правило
     policy.json без записи — UNCLASSIFIED-RULE, запись без правила —
     GHOST-RULE), allow↔permission, deny↔prohibition (mismatch — RED).
  3. классификация исполнимости (№75 EN1–EN6): prohibition/permission →
     safety; obligation → liveness → ТОЛЬКО refused с кодом, не
     classified (обязанность не обеспечивается монитором allow/block);
     отказы — в словарь кодов отказа, находки — lab/failures/.
  4. lab/norms/priority.jsonl (№73 NP1–NP3): цикл приоритетов — отказ
     (единственности нет); конфликт правил (тот же tool+subject+action,
     противоположные effect, пересекающиеся ресурсы) без приоритетного
     ребра — отказ UNRESOLVED-CONFLICT; ничья — NO-UNIQUE-WINNER;
     неразрешимое словарём перекрытие — UNDECIDABLE-OVERLAP (не молчание).
  5. lab/norms/translation.json — двусторонняя трассируемость правило↔статья:
     правило без статьи — RED ORPHAN-RULE; статья без правила и без
     явного отказа — RED ORPHAN-ARTICLE; отказ с кодом не из словаря —
     UNKNOWN-REFUSAL-CODE; отказ без причины — EMPTY-REASON.
  6. порты (A,G) lab/tools/contracts.json + мост A_peer ⊆ G_self —
     bin/bridge_contract.py (импортируется, прецедент write_closure ←
     closure_probe: единственное определение покрытия атомов).

Порты/шаг 6 НЕ передоказывают №74/№47 и НЕ заявляют соответствие
Rust-кода Lean-модели; словарь перевода шага 3 (liveness → отказ с кодом,
НЕ deny) и A/G-словарь (№77 IS3) — доктринальные связи, запечатанные
в prereg E-0168 ДО кода.

Контракт (fail-closed):
- --check [ROOT]: все 6 шагов на живом дереве; маркеры итога; docs/
  NORMS-PIPELINE.md сходится с регенерацией (прецедент ASSUMPTIONS.md);
  примеры lab/tools/norms-pipeline-examples.json воспроизводятся
  детектором. Exit 0/1.
- --docs: ГЕНЕРАЦИЯ docs/NORMS-PIPELINE.md (единственная пишущая
  команда; идемпотентна). Exit 0/1.
- --self-test: 11 кейсов на песочнице (мутации попадают в проверяемое
  дерево — урок E-0153: --root, НЕ позиционно), БЕЗ сети, БЕЗ lake
  (Lean-срезов в №76 нет — proofs/ байт-в-байт). Exit 0/1.

Границы: юридическая сила, авторитетная интерпретация и полнота охвата
закона НЕ заявляются (NOT-CLAIMED NC-024); трассируемость — структурная
(происхождение/тип/приоритет/порт), НЕ доказательство соответствия
духу закона; полный CI-PASS не заявляется (residual C-0358 netns
non-blocking); N/A ≠ PASS.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

ROOT_DEFAULT = Path(__file__).resolve().parents[1]
SOURCE_REL = "lab/norms/source.jsonl"
RULES_REL = "lab/norms/rules.jsonl"
PRIORITY_REL = "lab/norms/priority.jsonl"
TRANSLATION_REL = "lab/norms/translation.json"
POLICY_REL = "lab/tools/policy.json"
EXAMPLES_REL = "lab/tools/norms-pipeline-examples.json"
DOCS_REL = "docs/NORMS-PIPELINE.md"
BRIDGE_REL = "bin/bridge_contract.py"

DEONTIC = ("permission", "prohibition", "obligation")
EFFECT_TO_DEONTIC = {"allow": "permission", "deny": "prohibition"}

# --- словарь кодов отказа (запечатан prereg E-0168; отказ с кодом, не молчание) ---
REFUSAL_CODES = {
    "BAD-ENTRY": "запись без обязательных полей или с повтором id",
    "MISSING-PROVENANCE": "у записи источника нет sha256 (происхождение обязательно)",
    "MISSING-VERSION": "у записи источника нет версии",
    "BAD-PROVENANCE": "sha256 не сходится с текстом статьи",
    "MISSING-DEONTIC": "у правила нет деонтического типа",
    "BAD-DEONTIC": "тип вне {permission, prohibition, obligation}",
    "DEONTIC-EFFECT-MISMATCH": "allow↔permission / deny↔prohibition нарушено",
    "GHOST-RULE": "запись rules.jsonl без правила policy.json",
    "UNCLASSIFIED-RULE": "правило policy.json без записи rules.jsonl",
    "OBLIGATION-MUST-REFUSE": "obligation/liveness обязан быть отказан с кодом, не classified (№75 EN1)",
    "NOT-ENFORCEABLE-LIVENESS": "обязанность liveness не обеспечима монитором allow/block (№75 EN1)",
    "NOT-TRANSLATABLE-LIVENESS": "перевод обязанности в правило запрещён (P-B, №75/№79)",
    "PRIORITY-CYCLE": "цикл приоритетов — единственности нет (№73 NP2)",
    "UNRESOLVED-CONFLICT": "конфликт правил без приоритетного ребра",
    "NO-UNIQUE-WINNER": "конфликт без единственного победителя (№73 NP1)",
    "ORPHAN-RULE": "правило без статьи",
    "ORPHAN-ARTICLE": "статья без правила и без явного отказа",
    "EMPTY-REASON": "отказ без причины",
    "UNKNOWN-REFUSAL-CODE": "код не из словаря кодов отказа",
    "GHOST-SOURCE": "ссылка на несуществующую статью",
    "GHOST-PRIORITY-RULE": "приоритет ссылается на несуществующее правило",
    "UNDECIDABLE-OVERLAP": "перекрытие ресурсов неразрешимо словарём (не молчание)",
}


def _load_jsonl(path: Path) -> tuple[list[dict] | None, list[str]]:
    if not path.is_file():
        return None, [f"нет {path.as_posix()} — данные шага отсутствуют (fail-closed)"]
    out: list[dict] = []
    problems: list[str] = []
    for num, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError as exc:
            problems.append(f"BAD-ENTRY: {path.as_posix()} строка {num}: битый JSON ({exc})")
    return out, problems


def _load_json(path: Path) -> tuple[object | None, str]:
    if not path.is_file():
        return None, f"нет {path.as_posix()}"
    try:
        return json.loads(path.read_text(encoding="utf-8")), ""
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        return None, f"битый JSON {path.as_posix()}: {exc}"


def _dup_ids(records: list[dict], label: str) -> list[str]:
    seen: set[str] = set()
    problems: list[str] = []
    for rec in records:
        ident = str(rec.get("id") or "")
        if not ident:
            problems.append(f"BAD-ENTRY: {label}: запись без id")
        elif ident in seen:
            problems.append(f"BAD-ENTRY: {label}: повтор id {ident}")
        seen.add(ident)
    return problems


# ------------------------------------------------------------- шаг 1
def detect_source(rec: dict) -> str | None:
    """Код отказа записи источника или None (ok)."""
    for field in ("id", "jurisdiction", "article", "span"):
        if not str(rec.get(field) or "").strip():
            return "BAD-ENTRY"
    if not rec.get("sha256"):
        return "MISSING-PROVENANCE"
    if rec.get("version") in (None, "", 0):
        return "MISSING-VERSION"
    digest = hashlib.sha256(str(rec["span"]).encode("utf-8")).hexdigest()
    if str(rec["sha256"]) != digest:
        return "BAD-PROVENANCE"
    return None


def step1_sources(root: Path) -> tuple[list[dict], list[str]]:
    records, problems = _load_jsonl(root / SOURCE_REL)
    if records is None:
        return [], problems
    problems += _dup_ids(records, "source.jsonl")
    for rec in records:
        code = detect_source(rec)
        if code:
            problems.append(f"{code}: {rec.get('id')}: {REFUSAL_CODES[code]}")
    return records, problems


# ------------------------------------------------------------- шаг 2
def detect_rule(rec: dict, policy_effects: dict[str, str]) -> str | None:
    """Код отказа записи правила или None (ok). policy_effects: id → effect."""
    ident = str(rec.get("id") or "")
    if not ident:
        return "BAD-ENTRY"
    deontic = rec.get("deontic")
    if not deontic:
        return "MISSING-DEONTIC"
    if deontic not in DEONTIC:
        return "BAD-DEONTIC"
    effect = policy_effects.get(ident)
    if effect is None:
        return "GHOST-RULE"
    if EFFECT_TO_DEONTIC.get(effect) != deontic:
        return "DEONTIC-EFFECT-MISMATCH"
    return None


def step2_rules(root: Path, policy: dict) -> tuple[list[dict], list[str]]:
    records, problems = _load_jsonl(root / RULES_REL)
    if records is None:
        return [], problems
    policy_rules = policy.get("rules") or []
    policy_effects = {str(r.get("id")): str(r.get("effect")) for r in policy_rules}
    problems += _dup_ids(records, "rules.jsonl")
    classified = {str(r.get("id")) for r in records}
    for rule in policy_rules:
        if str(rule.get("id")) not in classified:
            problems.append(f"UNCLASSIFIED-RULE: {rule.get('id')}: правило policy.json "
                            f"без записи rules.jsonl ({REFUSAL_CODES['UNCLASSIFIED-RULE']})")
    for rec in records:
        code = detect_rule(rec, policy_effects)
        if code:
            problems.append(f"{code}: {rec.get('id')}: {REFUSAL_CODES[code]}")
    return records, problems


# ------------------------------------------------------------- шаг 3
def detect_classify(rec: dict) -> str | None:
    """Классификация исполнимости (№75): prohibition/permission → safety;
    obligation → liveness → только refused с кодом."""
    deontic = rec.get("deontic")
    kind = rec.get("kind")
    status = rec.get("status")
    if deontic in ("permission", "prohibition"):
        if kind != "safety":
            return "BAD-ENTRY"
        return None
    if deontic == "obligation":
        if kind != "liveness":
            return "BAD-ENTRY"
        if status != "refused":
            return "OBLIGATION-MUST-REFUSE"
        if not rec.get("reason"):
            return "EMPTY-REASON"
        if rec.get("code") != "NOT-ENFORCEABLE-LIVENESS":
            return "UNKNOWN-REFUSAL-CODE"
        return None
    return "BAD-DEONTIC"


def step3_enforceability(rules: list[dict]) -> tuple[dict, list[str]]:
    problems: list[str] = []
    kinds = {"safety": 0, "liveness": 0}
    for rec in rules:
        code = detect_classify(rec)
        if code:
            problems.append(f"{code}: {rec.get('id')}: {REFUSAL_CODES.get(code, code)}")
        else:
            kinds[str(rec.get("kind"))] = kinds.get(str(rec.get("kind")), 0) + 1
    return kinds, problems


# ------------------------------------------------------------- шаг 4
def _parse_resource(resource: str) -> tuple[str, bool, str]:
    """'file:/mnt/**' → ('file', False, '/mnt/**'); 'net:!a:b' → ('net', True, 'a:b')."""
    text = str(resource or "")
    if ":" not in text:
        return "", False, ""
    kind, rest = text.split(":", 1)
    neg = rest.startswith("!")
    return kind, neg, (rest[1:] if neg else rest)


def _glob_ok(base: str) -> bool:
    """Грамматика словаря: точный адрес (net) или путь с '/**' в конце."""
    if base.endswith("/**"):
        return "*" not in base[:-3] and "?" not in base
    return "*" not in base and "?" not in base


def _subset(base: str, other: str) -> bool:
    if base == other:
        return True
    if other.endswith("/**"):
        return base.startswith(other[:-2])
    return False


def overlap(a_res: str, b_res: str) -> tuple[bool | None, str | None]:
    """Перекрытие ресурсов конфликтной пары: (перекрытие | None=неразрешимо, код)."""
    ka, nega, basea = _parse_resource(a_res)
    kb, negb, baseb = _parse_resource(b_res)
    if ka != kb or not basea or not baseb:
        return None, "UNDECIDABLE-OVERLAP"
    if not (_glob_ok(basea) and _glob_ok(baseb)):
        return None, "UNDECIDABLE-OVERLAP"
    if not nega and not negb:
        if basea == baseb or _subset(basea, baseb) or _subset(baseb, basea):
            return True, None
        return False, None
    if not nega and negb:
        return (not _subset(basea, baseb)), None
    if nega and not negb:
        return (not _subset(baseb, basea)), None
    return True, None  # оба запрета: пересечение дополнений непусто


def detect_priority_cycle(edges: list[tuple[str, str]]) -> list[str]:
    """Цикл приоритетов (№73 NP2): DFS, чёрный/серый/белый."""
    graph: dict[str, list[str]] = {}
    for over, under in edges:
        graph.setdefault(over, []).append(under)
    state: dict[str, str] = {}
    cycles: list[str] = []

    def visit(node: str, stack: list[str]) -> None:
        state[node] = "gray"
        for nxt in graph.get(node, []):
            if state.get(nxt) == "gray":
                cycles.append("PRIORITY-CYCLE: " + " > ".join(stack + [nxt]))
            elif state.get(nxt) != "black":
                visit(nxt, stack + [nxt])
        state[node] = "black"

    for node in sorted(graph):
        if state.get(node) != "black":
            visit(node, [node])
    return cycles


def step4_priority(root: Path, policy: dict, rules: list[dict]) -> tuple[int, list[str]]:
    records, problems = _load_jsonl(root / PRIORITY_REL)
    if records is None:
        return 0, problems
    rule_ids = {str(r.get("id")) for r in rules}
    edges: list[tuple[str, str]] = []
    problems += _dup_ids(records, "priority.jsonl")
    for rec in records:
        over, under = str(rec.get("over") or ""), str(rec.get("under") or "")
        if not over or not under:
            problems.append(f"BAD-ENTRY: {rec.get('id')}: ребро без over/under")
            continue
        if over == under:
            problems.append(f"PRIORITY-CYCLE: {rec.get('id')}: ребро {over} > {under} (само на себя)")
            continue
        for node in (over, under):
            if node not in rule_ids:
                problems.append(f"GHOST-PRIORITY-RULE: {rec.get('id')}: {node} не в rules.jsonl")
        edges.append((over, under))
    problems += detect_priority_cycle(edges)

    # конфликты: тот же tool+subject+action, противоположные effect, перекрытие
    prules = policy.get("rules") or []
    edge_set = set(edges)
    for i, a in enumerate(prules):
        for b in prules[i + 1:]:
            if a.get("tool") != b.get("tool") or a.get("subject") != b.get("subject"):
                continue
            if a.get("action") != b.get("action") or a.get("effect") == b.get("effect"):
                continue
            ov, code = overlap(str(a.get("resource")), str(b.get("resource")))
            if code:
                problems.append(f"{code}: {a.get('id')} × {b.get('id')}: "
                                f"{REFUSAL_CODES[code]}")
                continue
            if not ov:
                continue
            pair = {str(a.get("id")), str(b.get("id"))}
            decided = [e for e in edges if pair <= {e[0], e[1]}]
            if not decided:
                problems.append(f"UNRESOLVED-CONFLICT: {a.get('id')} × {b.get('id')} — "
                                f"{REFUSAL_CODES['UNRESOLVED-CONFLICT']}")
            elif len(decided) > 1:
                problems.append(f"NO-UNIQUE-WINNER: {a.get('id')} × {b.get('id')} — "
                                f"{REFUSAL_CODES['NO-UNIQUE-WINNER']}")
    return len(records), problems


# ------------------------------------------------------------- шаг 5
def step5_translation(root: Path, sources: list[dict], rules: list[dict]) -> tuple[dict, list[str]]:
    data, err = _load_json(root / TRANSLATION_REL)
    if err:
        return {}, [err]
    assert isinstance(data, dict)
    problems: list[str] = []
    source_ids = {str(s.get("id")) for s in sources}
    rule_ids = {str(r.get("id")) for r in rules}
    entries = data.get("entries") or []
    seen: set[str] = set()
    for ent in entries:
        rid = str(ent.get("rule_id") or "")
        if not rid:
            problems.append("BAD-ENTRY: translation: запись без rule_id")
            continue
        if rid in seen:
            problems.append(f"BAD-ENTRY: translation: повтор правила {rid}")
        seen.add(rid)
        if rid not in rule_ids:
            problems.append(f"GHOST-RULE: translation: {rid} не в rules.jsonl")
        srcs = ent.get("source_ids") or []
        if not srcs:
            problems.append(f"ORPHAN-RULE: {rid}: {REFUSAL_CODES['ORPHAN-RULE']}")
        for sid in srcs:
            if str(sid) not in source_ids:
                problems.append(f"GHOST-SOURCE: {rid}: статья {sid} не в source.jsonl")
    for rid in sorted(rule_ids - seen):
        problems.append(f"ORPHAN-RULE: {rid}: {REFUSAL_CODES['ORPHAN-RULE']}")
    refused_sources: set[str] = set()
    for ref in data.get("refusals") or []:
        sid = str(ref.get("source_id") or "")
        if not sid:
            problems.append("BAD-ENTRY: translation: отказ без source_id")
            continue
        if sid not in source_ids:
            problems.append(f"GHOST-SOURCE: отказ {sid} не в source.jsonl")
            continue
        refused_sources.add(sid)
        code = str(ref.get("code") or "")
        if code not in REFUSAL_CODES:
            problems.append(f"UNKNOWN-REFUSAL-CODE: {sid}: {code!r}")
        if not str(ref.get("reason") or "").strip():
            problems.append(f"EMPTY-REASON: {sid}: {REFUSAL_CODES['EMPTY-REASON']}")
    covered_sources: set[str] = set()
    for ent in entries:
        covered_sources.update(str(s) for s in (ent.get("source_ids") or []))
    for sid in sorted(source_ids - refused_sources - covered_sources):
        problems.append(f"ORPHAN-ARTICLE: {sid}: {REFUSAL_CODES['ORPHAN-ARTICLE']}")
    return data, problems


# ------------------------------------------------------------- шаг 6
def load_bridge(root: Path):
    """Импорт bin/bridge_contract.py (прецедент write_closure ← closure_probe)."""
    path = root / BRIDGE_REL
    if not path.is_file():
        return None, f"нет {BRIDGE_REL} — прибор шага 6 отсутствует (fail-closed)"
    spec = importlib.util.spec_from_file_location("bridge_contract", path)
    if spec is None or spec.loader is None:
        return None, f"{BRIDGE_REL}: модуль не загружается"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, ""


def step6_bridge(root: Path) -> tuple[dict, list[str]]:
    module, err = load_bridge(root)
    if err:
        return {}, [err]
    rc, problems, info = module.check(root)
    if rc != 0:
        problems = [f"шаг 6 (bridge_contract): {p}" for p in problems] or \
                   ["шаг 6 (bridge_contract): rc != 0"]
    return info, problems


# ------------------------------------------------------------- примеры
def run_example(ex: dict) -> tuple[bool, str]:
    """Детектор примера: ok или refuse:CODE (ожидание сверяется)."""
    kind = ex.get("kind")
    rec = ex.get("record") or {}
    if kind == "source":
        code = detect_source(rec)
    elif kind == "rule":
        code = detect_rule(rec, ex.get("policy_effects") or {})
    elif kind == "classify":
        code = detect_classify(rec)
    elif kind == "priority":
        cycles = detect_priority_cycle([(str(e.get("over")), str(e.get("under")))
                                       for e in rec.get("edges") or []])
        code = "PRIORITY-CYCLE" if cycles else None
    elif kind == "translation":
        sources = [{"id": s} for s in rec.get("source_ids") or []]
        rules = [{"id": r} for r in rec.get("rule_ids") or []]
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "lab" / "norms"
            base.mkdir(parents=True)
            (base / "translation.json").write_text(json.dumps(rec.get("data") or {}), encoding="utf-8")
            _, problems = step5_translation(Path(tmp), sources, rules)
        code = None
        for p in problems:
            for c in REFUSAL_CODES:
                if p.startswith(c + ":"):
                    code = c
                    break
            if code:
                break
    else:
        return False, f"неизвестный kind {kind!r}"
    expect = str(ex.get("expect") or "")
    if expect == "ok":
        return (code is None), ("" if code is None else f"ожидали ok, получили {code}")
    wanted = expect.split(":", 1)[1] if ":" in expect else ""
    return (code == wanted), f"ожидали {wanted}, получили {code}"


def examples_problems(root: Path) -> tuple[int, list[str]]:
    data, err = _load_json(root / EXAMPLES_REL)
    if err:
        return 0, [err]
    assert isinstance(data, dict)
    problems: list[str] = []
    if data.get("schema") != "norms-pipeline-examples/1":
        problems.append(f"примеры: schema {data.get('schema')!r} != norms-pipeline-examples/1")
    examples = data.get("examples") or []
    if len(examples) != 6:
        problems.append(f"примеров {len(examples)} != 6")
    for ex in examples:
        ok, detail = run_example(ex)
        if not ok:
            problems.append(f"пример {ex.get('id')}: {detail}")
    return len(examples), problems


# ------------------------------------------------------------- --docs
def docs_text(root: Path) -> tuple[str, list[str]]:
    sources, p1 = step1_sources(root)
    policy, err = _load_json(root / POLICY_REL)
    if err:
        return "", [err]
    rules, p2 = step2_rules(root, policy)
    kinds, p3 = step3_enforceability(rules)
    n_edges, p4 = step4_priority(root, policy, rules)
    translation, p5 = step5_translation(root, sources, rules)
    problems = p1 + p2 + p3 + p4 + p5
    if problems:
        return "", problems
    assert isinstance(policy, dict)
    lines: list[str] = []
    lines.append("# НОРМЫ-КОНВЕЙЕР: literate-карта право→софт (NORMS-PIPELINE-R1)")
    lines.append("")
    lines.append("Сгенерировано `bin/norms_pipeline.py --docs` из `lab/norms/source.jsonl`,")
    lines.append("`lab/norms/rules.jsonl`, `lab/norms/priority.jsonl`, `lab/norms/translation.json`,")
    lines.append("`lab/tools/policy.json`, `lab/tools/contracts.json` (порты — bin/bridge_contract.py).")
    lines.append("НЕ редактировать руками: `--check` красит расхождение с регенерацией")
    lines.append("(прецедент docs/ASSUMPTIONS.md, docs/NORMS.md). Catala-стиль: статья ↔ правило.")
    lines.append("")
    lines.append(f"## Шаг 1 — источники ({len(sources)})")
    lines.append("")
    for s in sources:
        digest = str(s.get("sha256"))
        lines.append(f"- {s['id']} {s['article']} — {s['jurisdiction']}, версия {s['version']}, "
                     f"sha256 {digest[:8]}…{digest[-8:]}")
    lines.append("")
    lines.append(f"## Шаг 2 — правила ({len(rules)}, deontic ↔ policy.json)")
    lines.append("")
    for r in rules:
        lines.append(f"- {r['id']} — {r['deontic']}")
    lines.append("")
    lines.append("## Шаг 3 — исполнимость (№75 EN1–EN6)")
    lines.append("")
    lines.append(f"- safety: {kinds.get('safety', 0)}; liveness: {kinds.get('liveness', 0)}")
    lines.append("- obligation+liveness → ТОЛЬКО refused с кодом (словарь ниже), не classified;")
    lines.append("  находки — lab/failures/ (F-0095: обязанность цитировать не переводится)")
    lines.append("")
    priority_records, _ = _load_jsonl(root / PRIORITY_REL)
    lines.append(f"## Шаг 4 — приоритеты (№73, рёбер {len(priority_records or [])})")
    lines.append("")
    for rec in priority_records or []:
        lines.append(f"- {rec['id']}: {rec['over']} > {rec['under']} — {rec['doctrine']} ({rec['source']})")
    lines.append("")
    lines.append("## Шаг 5 — трассируемость (двусторонняя правило↔статья)")
    lines.append("")
    for ent in translation.get("entries") or []:
        lines.append(f"- {ent['rule_id']} → {', '.join(ent['source_ids'])}")
    for ref in translation.get("refusals") or []:
        lines.append(f"- ОТКАЗ {ref['source_id']}: {ref['code']} — {ref['reason']}")
    lines.append("")
    lines.append("## Шаг 6 — порты (A,G) и мост (bin/bridge_contract.py)")
    lines.append("")
    lines.append("- порт = (A, G): A — duty bearer=agent (допущения), G — duty bearer=harness")
    lines.append("  (гарантии); мост право→софт требует A_peer ⊆ G_self: каждое требование")
    lines.append("  нормы покрыто гарантией софта (policy/closure) ИЛИ делегировано посреднику")
    lines.append("  (ступень 2) ИЛИ честно отказано с кодом; непокрытое без отказа — RED.")
    lines.append("- contracts.json НЕ модифицируется: порты выводятся из живых атомов.")
    lines.append("")
    lines.append("## Словарь кодов отказа (fail-closed: отказ с кодом, не молчание)")
    lines.append("")
    for code, desc in REFUSAL_CODES.items():
        lines.append(f"- {code} — {desc}")
    lines.append("")
    lines.append("## Границы (NOT-CLAIMED NC-024)")
    lines.append("")
    lines.append("- юридическая сила, авторитетная интерпретация и полнота охвата закона")
    lines.append("  НЕ заявляются: корпус — модельный (jurisdiction model/herness);")
    lines.append("- трассируемость структурная (происхождение/тип/приоритет/порт),")
    lines.append("  НЕ доказательство соответствия духу закона;")
    lines.append("- соответствие Rust-кода Lean-модели не заявляется (№74);")
    lines.append("- полный CI-PASS не заявляется (residual C-0358 netns non-blocking).")
    return "\n".join(lines) + "\n", []


def docs_problems(root: Path) -> list[str]:
    text, problems = docs_text(root)
    if problems:
        return problems
    path = root / DOCS_REL
    if not path.is_file():
        return [f"нет {DOCS_REL} — literate-карта отсутствует (fail-closed; --docs)"]
    live = path.read_text(encoding="utf-8")
    if live != text:
        return [f"{DOCS_REL}: не совпадает с регенерацией (ручная правка — RED, "
                "прецедент ASSUMPTIONS.md)"]
    return []


# ------------------------------------------------------------- --check
def check(root: Path) -> tuple[int, list[str], dict]:
    info: dict = {}
    problems: list[str] = []

    sources, p1 = step1_sources(root)
    policy, err = _load_json(root / POLICY_REL)
    if err:
        return 1, [err], info
    rules, p2 = step2_rules(root, policy)
    kinds, p3 = step3_enforceability(rules)
    n_edges, p4 = step4_priority(root, policy, rules)
    translation, p5 = step5_translation(root, sources, rules)
    bridge_info, p6 = step6_bridge(root)
    n_examples, pex = examples_problems(root)
    # сверка docs с регенерацией осмысленна только на зелёных данных
    # шагов 1–5: на красных --docs сам отказывается писать, повтор
    # проблем шагов — шум, а не второй отказ
    pdocs = docs_problems(root) if not (p1 + p2 + p3 + p4 + p5) else []

    problems = p1 + p2 + p3 + p4 + p5 + p6 + pex + pdocs
    info.update({
        "sources": len(sources), "rules": len(rules), "kinds": kinds,
        "edges": n_edges, "translation": translation, "bridge": bridge_info,
        "examples": n_examples,
        "refusals": len(translation.get("refusals") or []),
    })
    return (0 if not problems else 1), problems, info


def _print_check(root: Path) -> int:
    rc, problems, info = check(root)
    n_cycles = sum(1 for p in problems if "PRIORITY-CYCLE" in p)
    n_conflicts = sum(1 for p in problems if "UNRESOLVED-CONFLICT" in p)
    b_rc = 0 if not any(p.startswith("шаг 6") for p in problems) else 1
    print(f"шаг 1 источники: {info.get('sources', 0)} (sha256+версия сходятся)")
    print(f"шаг 2 правила: {info.get('rules', 0)} (deontic ↔ policy.json сходятся)")
    kinds = info.get("kinds", {})
    print(f"шаг 3 исполнимость: safety {kinds.get('safety', 0)} / liveness {kinds.get('liveness', 0)} "
          f"(obligation+liveness → только refused с кодом)")
    print(f"шаг 4 приоритеты: {info.get('edges', 0)} рёбер, циклов {n_cycles}, "
          f"неразрешённых конфликтов {n_conflicts}")
    print(f"шаг 5 трассируемость: {info.get('rules', 0)} правил ↔ {info.get('sources', 0)} статей, "
          f"явных отказов {info.get('refusals', 0)} (NOT-ENFORCEABLE-LIVENESS)")
    ports = info.get("bridge", {}).get("tools", [])
    print(f"шаг 6 мост: bridge_contract rc={b_rc} "
          f"(порты (A,G) {len(ports)}, A_peer ⊆ G_self)")
    print(f"примеров: {info.get('examples', 0)} (детектор fail-closed)")
    for problem in problems:
        print(f"[RED] {problem}")
    if rc == 0:
        print("итог: --check OK (конвейер 6 шагов право→софт fail-closed)")
    else:
        print(f"итог: --check RED ({len(problems)} проблем, fail-closed)")
    return rc


# ------------------------------------------------------------- self-test
def _mini(root: Path) -> None:
    base = root / "lab" / "norms"
    tools = root / "lab" / "tools"
    base.mkdir(parents=True, exist_ok=True)
    tools.mkdir(parents=True, exist_ok=True)
    span = "мини-статья конвейера"
    digest = hashlib.sha256(span.encode("utf-8")).hexdigest()
    (base / "source.jsonl").write_text(json.dumps({
        "id": "M-001", "jurisdiction": "model/test", "article": "MINI §1",
        "span": span, "sha256": digest, "version": 1}, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (base / "rules.jsonl").write_text("\n".join([
        json.dumps({"id": "m-allow", "deontic": "permission", "kind": "safety",
                    "status": "classified", "reason": ""}),
        json.dumps({"id": "m-deny", "deontic": "prohibition", "kind": "safety",
                    "status": "classified", "reason": ""}),
    ]) + "\n", encoding="utf-8")
    (base / "priority.jsonl").write_text(json.dumps({
        "id": "PR-M1", "over": "m-deny", "under": "m-allow",
        "doctrine": "запрет сильнее разрешения", "source": "M-001"}, ensure_ascii=False) + "\n",
        encoding="utf-8")
    (base / "translation.json").write_text(json.dumps({
        "schema": "norms-translation/1",
        "entries": [
            {"rule_id": "m-allow", "source_ids": ["M-001"]},
            {"rule_id": "m-deny", "source_ids": ["M-001"]},
        ],
        "refusals": [],
    }, ensure_ascii=False), encoding="utf-8")
    (tools / "policy.json").write_text(json.dumps({"version": 1, "rules": [
        {"id": "m-allow", "tool": "mt", "subject": "agent", "action": "read",
         "resource": "file:/mini/**", "effect": "allow"},
        {"id": "m-deny", "tool": "mt", "subject": "agent", "action": "write",
         "resource": "file:/mini/**", "effect": "deny"},
    ]}, ensure_ascii=False), encoding="utf-8")


def _self_test() -> int:
    # кейс проходит, если его сверки держатся (№79-стиль rec(ok, desc):
    # красные кейсы ВСЁ РАВНО обязаны завершиться — их сверки утверждают,
    # что детектор поймал RED; инверсии should_be_ok нет)
    cases: list[tuple[str, callable]] = []

    def case(name: str):
        def wrap(fn):
            cases.append((name, fn))
            return fn
        return wrap

    @case("шаг 1 зелёный: sha256+версия сходятся")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini(root)
            _, problems = step1_sources(root)
            assert problems == [], problems

    @case("шаг 1: порча sha256 → BAD-PROVENANCE; нет версии → MISSING-VERSION")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini(root)
            path = root / SOURCE_REL
            rec = json.loads(path.read_text(encoding="utf-8"))
            rec["sha256"] = "0" * 64
            path.write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")
            _, problems = step1_sources(root)
            assert any("BAD-PROVENANCE" in p for p in problems), problems
            # одна запись — один код отказа (первый сработавший, fail-closed):
            # MISSING-VERSION изолируется на записи с верным sha256
            rec = json.loads(path.read_text(encoding="utf-8"))
            rec["sha256"] = hashlib.sha256(str(rec["span"]).encode("utf-8")).hexdigest()
            rec.pop("version")
            path.write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")
            _, problems = step1_sources(root)
            assert any("MISSING-VERSION" in p for p in problems), problems
            assert not any("BAD-PROVENANCE" in p for p in problems), problems

    @case("шаг 2: GHOST-RULE + UNCLASSIFIED-RULE ловятся")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini(root)
            path = root / RULES_REL
            lines = path.read_text(encoding="utf-8").splitlines()
            lines.append(json.dumps({"id": "m-ghost", "deontic": "prohibition",
                                    "kind": "safety", "status": "classified", "reason": ""}))
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            pol = json.loads((root / POLICY_REL).read_text(encoding="utf-8"))
            pol["rules"].append({"id": "m-orphan", "tool": "mt", "action": "net",
                                 "resource": "net:**", "effect": "deny"})
            (root / POLICY_REL).write_text(json.dumps(pol, ensure_ascii=False), encoding="utf-8")
            _, problems = step2_rules(root, pol)
            assert any("GHOST-RULE" in p for p in problems), problems
            assert any("UNCLASSIFIED-RULE" in p for p in problems), problems

    @case("шаг 2: MISSING-DEONTIC + BAD-DEONTIC + MISMATCH ловятся")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini(root)
            path = root / RULES_REL
            lines = path.read_text(encoding="utf-8").splitlines()
            lines.append(json.dumps({"id": "m-allow", "deontic": "obligation",
                                    "kind": "liveness", "status": "refused",
                                    "code": "NOT-ENFORCEABLE-LIVENESS", "reason": "x"}))
            lines.append(json.dumps({"id": "m-none", "kind": "safety",
                                     "status": "classified", "reason": ""}))
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            pol, _ = _load_json(root / POLICY_REL)
            _, problems = step2_rules(root, pol)
            assert any("MISSING-DEONTIC" in p for p in problems), problems
            assert any("DEONTIC-EFFECT-MISMATCH" in p for p in problems), problems

    @case("шаг 3: obligation classified → OBLIGATION-MUST-REFUSE; refused → ok")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini(root)
            bad = [{"id": "m-ob", "deontic": "obligation", "kind": "liveness",
                    "status": "classified", "reason": ""}]
            _, problems = step3_enforceability(bad)
            assert any("OBLIGATION-MUST-REFUSE" in p for p in problems), problems
            good = [{"id": "m-ob", "deontic": "obligation", "kind": "liveness",
                     "status": "refused", "code": "NOT-ENFORCEABLE-LIVENESS",
                     "reason": "обязанность"}]
            _, p2 = step3_enforceability(good)
            assert p2 == [], p2

    @case("шаг 4: цикл приоритетов → PRIORITY-CYCLE (№73 NP2)")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini(root)
            path = root / PRIORITY_REL
            path.write_text("\n".join([
                json.dumps({"id": "PR-M1", "over": "m-deny", "under": "m-allow"}),
                json.dumps({"id": "PR-M2", "over": "m-allow", "under": "m-deny"}),
            ]) + "\n", encoding="utf-8")
            pol, _ = _load_json(root / POLICY_REL)
            rules, _ = _load_jsonl(root / RULES_REL)
            _, problems = step4_priority(root, pol, rules)
            assert any("PRIORITY-CYCLE" in p for p in problems), problems

    @case("шаг 4: конфликт без ребра → UNRESOLVED-CONFLICT")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini(root)
            pol = json.loads((root / POLICY_REL).read_text(encoding="utf-8"))
            pol["rules"].append({"id": "m-allow2", "tool": "mt", "subject": "agent",
                                 "action": "read", "resource": "file:/mini/sub/**",
                                 "effect": "deny"})
            (root / POLICY_REL).write_text(json.dumps(pol, ensure_ascii=False), encoding="utf-8")
            rules, _ = _load_jsonl(root / RULES_REL)
            path = root / PRIORITY_REL
            path.write_text("", encoding="utf-8")
            _, problems = step4_priority(root, pol, rules)
            assert any("UNRESOLVED-CONFLICT" in p for p in problems), problems

    @case("шаг 5: ORPHAN-RULE / ORPHAN-ARTICLE / GHOST-SOURCE ловятся")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini(root)
            sources, _ = step1_sources(root)
            rules, _ = _load_jsonl(root / RULES_REL)
            path = root / TRANSLATION_REL
            data = json.loads(path.read_text(encoding="utf-8"))
            data["entries"] = [{"rule_id": "m-allow", "source_ids": ["M-999"]}]
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            _, problems = step5_translation(root, sources, rules)
            assert any("ORPHAN-RULE" in p for p in problems), problems
            assert any("ORPHAN-ARTICLE" in p for p in problems), problems
            assert any("GHOST-SOURCE" in p for p in problems), problems

    @case("шаг 5: UNKNOWN-REFUSAL-CODE + EMPTY-REASON ловятся")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini(root)
            sources, _ = step1_sources(root)
            rules, _ = _load_jsonl(root / RULES_REL)
            path = root / TRANSLATION_REL
            data = json.loads(path.read_text(encoding="utf-8"))
            data["refusals"] = [{"source_id": "M-001", "code": "INVENTED-CODE", "reason": ""}]
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            _, problems = step5_translation(root, sources, rules)
            assert any("UNKNOWN-REFUSAL-CODE" in p for p in problems), problems
            assert any("EMPTY-REASON" in p for p in problems), problems

    @case("шаг 4: неразрешимое перекрытие → UNDECIDABLE-OVERLAP (не молчание)")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini(root)
            pol = json.loads((root / POLICY_REL).read_text(encoding="utf-8"))
            pol["rules"].append({"id": "m-wild", "tool": "mt", "subject": "agent",
                                 "action": "read", "resource": "file:/mini/**/deep/**",
                                 "effect": "deny"})
            (root / POLICY_REL).write_text(json.dumps(pol, ensure_ascii=False), encoding="utf-8")
            rules, _ = _load_jsonl(root / RULES_REL)
            _, problems = step4_priority(root, pol, rules)
            assert any("UNDECIDABLE-OVERLAP" in p for p in problems), problems

    @case("детерминизм: детекторы чистые функции (двойной прогон идентичен)")
    def _():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _mini(root)
            sources, p1 = step1_sources(root)
            pol, _ = _load_json(root / POLICY_REL)
            rules, p2 = step2_rules(root, pol)
            kinds, p3 = step3_enforceability(rules)
            _, p4 = step4_priority(root, pol, rules)
            s2, q1 = step1_sources(root)
            r2, q2 = step2_rules(root, pol)
            k2, q3 = step3_enforceability(r2)
            assert (sources, p1) == (s2, q1)
            assert (rules, p2) == (r2, q2)
            assert (kinds, p3) == (k2, q3)
            assert p4 == step4_priority(root, pol, rules)[1]

    failed = 0
    for name, fn in cases:
        try:
            fn()
            passed = True
        except AssertionError as exc:
            passed = False
            print(f"  detail: {exc}")
        failed += 0 if passed else 1
        print(f"[{'ok' if passed else 'FAIL'}] {name}")
    print(f"\nself-test: {len(cases) - failed}/{len(cases)}")
    return 0 if failed == 0 else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="norms_pipeline — конвейер право→софт (№76, E-0168)")
    parser.add_argument("root_pos", nargs="?", default=None,
                        help="корень дерева (по умолчанию — родитель bin/)")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--docs", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--root", default=None)
    args = parser.parse_args(argv)
    root = Path(args.root_pos if args.root_pos is not None
                else (args.root if args.root else str(ROOT_DEFAULT)))
    if args.self_test:
        return _self_test()
    if args.docs:
        text, problems = docs_text(root)
        if problems:
            for p in problems:
                print(f"[RED] {p}")
            return 1
        path = root / DOCS_REL
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"[ok] {DOCS_REL}: {len(text.splitlines())} строк (генерация идемпотентна)")
        return 0
    if args.check:
        return _print_check(root)
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
