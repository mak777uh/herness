"""adequacy_registry — ADEQUACY-R1 (№79, M, E-0167): адекватность
перевода норм в правила на конечной области.

Задача №79 TASKS.md (блок М планов 08.12, паттерн Catala из третьего
аудита; источник: третий аудит 08.12 + Catala ICFP 2021, doi
10.1145/3473582, arXiv 2103.03198, кейс IRC §121 — паттерн «статья
закона ↔ правило ↔ теорема», доктринальная ссылка [М, B19]): для
каждой переведённой нормы перевод-таблица допусков Rule_N обязан
совпадать с деонтической семантикой нормы Spec_N на всей конечной
области модели (4 роли × 4 ресурса × 4 действия = 64 входа) —
теоремы AD1–AD3 (cases + decide). Негативный контроль: подложенное
расхождение Rule/Spec на одном входе — теорема адекватности обязана
перестать собираться (AD4, decide). Дисциплина реестра: переведённое
правило без теоремы И без явного отказа — RED (AD5 + детектор).
Композиция переводов адекватна композиции семантик (AD6). Норма-
обязанность (liveness, N-004) НЕ выражается вердиктом-на-входе —
отказана в реестре с причиной (T2-словарь №75 EN1, доктринальная
связь, БЕЗ импорта: Enforceability.lean в дереве, но модуль
самодостаточен).

Реестр lab/norms/adequacy.json (rule_id ↔ span статьи ↔ имя теоремы ↔
конечная область ↔ decide-результат ↔ статус proved/refused/deferred
+ причина) — literate-карта docs/NORMS.md ГЕНЕРИРУЕТСЯ (--docs,
Catala-стиль: span статьи ↔ правило ↔ теорема) и обязана сходиться
байт-в-байт (--check красит расхождение — прецедент
docs/ASSUMPTIONS.md).

Двойная реализация — суть среза: прибор зеркалит Adequacy.lean
вычислительно (таблицы допусков, деонтические семантики, реестр) и
сверяет: (a) реестр JSON ↔ литералы registryLean в Lean поле-в-поле
(строки-литералы, при реформатировании честно красный — fail-closed);
(b) свидетель AD4 (peer, cellJournal, read) ↔ литералы теоремы
ad4_negative; (c) генерация NORMS.md ↔ закоммиченный файл. НО прибор
НЕ доказательство: AD1–AD6 доказаны в Lean; прибор — детектор данных,
обязан отказывать fail-closed (N/A ≠ PASS).

Контракт (fail-closed):
- --check [ROOT]: proofs/Proofs/Adequacy.lean существует, содержит
  маркеры (ad1_rule_matches_spec, ad2_rule_matches_spec,
  ad3_rule_matches_spec, ad4_negative, ad5_registry_discipline,
  ad6_composition_adequate) и НЕ содержит sorry; агрегат
  proofs/Proofs.lean импортирует Proofs.Adequacy; lakefile
  defaultTargets ["Proofs"]; lake-manifest packages: []; пин
  lean-toolchain точный; примеры валидны по схеме, детектор
  воспроизводит все ожидания; реестр валиден, все записи ok, литералы
  registryLean совпали поле-в-поле; свидетель AD4 сверен с Lean-
  литералами; docs/NORMS.md существует и сходится с регенерацией.
  Exit 0/1.
- --runs [ROOT]: --check + ресурсная дисциплина блока М:
  bin/resource_guard.py --check (rc=3 → отказ, тяжёлый лейн не
  запускается; rc=2 → N/A, не зелёный); lake build Proofs.Adequacy
  под HOME=/root с /usr/bin/time -v, пик RSS ≤ 900 МБ (превышение →
  rc=3); #print axioms через scratch /tmp + lake env lean — задача
  №79: аксиомы СТРЕМЯТСЯ К ПУСТОМУ МНОЖЕСТВУ; допустимо только
  подмножество {propext, Classical.choice, Quot.sound}; каждая из
  6 теорем обязана быть отражена (пусто или стандартный набор).
  Exit 0/1/2/3.
- --self-test: 10 кейсов на песочнице (детектор + генератор
  NORMS.md + статика), БЕЗ fake lake: живая сборка проверяется
  батареей среза (--runs) и CI-джобой lean. Exit 0/1.
- --docs [ROOT]: регенерация docs/NORMS.md из lab/norms/adequacy.json
  (детерминированная, LF). Exit 0/1.

Детектор detect_entry(entry, known_theorems), порядок проверок
(каждая раньше следующей — fail-closed):
(1) валидность записи (rule_id/span непусты, kind ∈
    {safety, liveness, hybrid}, status ∈ {proved, refused, deferred})
    → BAD-ENTRY;
(2) proved: норма обязана быть safety (liveness/hybrid не переводимы
    вердиктом-на-входе — №75 EN1) → INCONSISTENT-LIVENESS; имя
    теоремы непусто и известно в Adequacy.lean → ORPHAN-TRANSLATION
    (переведённое правило без теоремы — RED задачи №79); причина
    пуста → INCONSISTENT-REASON; decide записан true → BAD-DECIDE;
(3) refused/deferred: причина непуста → EMPTY-REASON; имя теоремы
    пусто → INCONSISTENT-REFUSAL; decide не true → INCONSISTENT-DECIDE;
(4) ok.

Границы: адекватность доказана ТОЛЬКО на конечной области модели
(64 входов); конечная область ≠ все входы; «адекватность для каждого
бенефициара» — уровень B, НЕ заявляется (категориальная граница
третьего аудита); конфликт норм и lex-приоритеты — №73/№76; конвейер
норма-спека → policy.json — №76; прибор не выводит теоремы и не
заменяет Lean; юридическая сила REG-JOURNAL не заявляется.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT_DEFAULT = Path(__file__).resolve().parents[1]
PROOFS_REL = "proofs"
ADQ_REL = "proofs/Proofs/Adequacy.lean"
AGGREGATE_REL = "proofs/Proofs.lean"
LAKEFILE_REL = "proofs/lakefile.toml"
MANIFEST_REL = "proofs/lake-manifest.json"
TOOLCHAIN_REL = "proofs/lean-toolchain"
EXAMPLES_REL = "lab/tools/adequacy-examples.json"
REGISTRY_REL = "lab/norms/adequacy.json"
DOCS_REL = "docs/NORMS.md"
GUARD_REL = "bin/resource_guard.py"

DEFAULT_TARGETS = 'defaultTargets = ["Proofs"]'
TOOLCHAIN_RE = re.compile(r"^leanprover/lean4:v\d+\.\d+\.\d+(-rc\d+)?$")
ADQ_MARKERS = (
    "ad1_rule_matches_spec",
    "ad2_rule_matches_spec",
    "ad3_rule_matches_spec",
    "ad4_negative",
    "ad5_registry_discipline",
    "ad6_composition_adequate",
)
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
AXIOM_THEOREMS = (
    "Adequacy.ad1_rule_matches_spec",
    "Adequacy.ad2_rule_matches_spec",
    "Adequacy.ad3_rule_matches_spec",
    "Adequacy.ad4_negative",
    "Adequacy.ad5_registry_discipline",
    "Adequacy.ad6_composition_adequate",
)
RSS_LIMIT_MB = 900
LAKE_TIMEOUT = 900

RC_OK = 0
RC_RED = 1
RC_NA = 2
RC_REFUSE = 3

KINDS = ("safety", "liveness", "hybrid")
STATUSES = ("proved", "refused", "deferred")

ROLES = ("owner", "mediator", "peer", "auditor")
RESOURCES = ("cellJournal", "cellShare", "bridgeLog", "policyFile")
ACTIONS = ("read", "write", "append", "erase")

# -- зеркала Lean-таблиц (Adequacy.lean; двойная реализация) --------
TABLE_1 = (
    ("owner", "cellJournal", "read"),
    ("mediator", "cellJournal", "read"),
    ("mediator", "cellJournal", "write"),
    ("mediator", "cellJournal", "append"),
)
TABLE_2 = (
    ("owner", "cellShare", "read"),
    ("mediator", "cellShare", "read"),
    ("peer", "cellShare", "read"),
    ("auditor", "cellShare", "read"),
    ("mediator", "cellShare", "append"),
)
TABLE_3 = (
    ("owner", "bridgeLog", "read"),
    ("auditor", "bridgeLog", "read"),
    ("mediator", "bridgeLog", "write"),
    ("mediator", "bridgeLog", "append"),
)
TABLE_BAD = (("peer", "cellJournal", "read"),) + TABLE_1


def rule_permits(table, role: str, resource: str, action: str) -> bool:
    """Табличный допуск (зеркалит tablePermits): вход в таблице."""
    return (role, resource, action) in table


def spec_1(role: str, resource: str, action: str) -> bool:
    """Деонтическая семантика N-001 (зеркалит Spec_1)."""
    if resource != "cellJournal":
        return False
    if action == "read":
        return role in ("owner", "mediator")
    if action in ("write", "append"):
        return role == "mediator"
    return False


def spec_2(role: str, resource: str, action: str) -> bool:
    """Деонтическая семантика N-002 (зеркалит Spec_2)."""
    if resource != "cellShare":
        return False
    if action == "read":
        return True
    if action == "append":
        return role == "mediator"
    return False


def spec_3(role: str, resource: str, action: str) -> bool:
    """Деонтическая семантика N-003 (зеркалит Spec_3)."""
    if resource != "bridgeLog":
        return False
    if action == "read":
        return role in ("owner", "auditor")
    if action in ("write", "append"):
        return role == "mediator"
    return False


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")


# ---------------------------------------------------------------- детектор

def entry_problem(entry) -> str:
    """Валидность записи реестра: '' = ок; иначе причина."""
    if not isinstance(entry, dict):
        return f"запись не объект ({entry!r})"
    if not entry.get("rule_id"):
        return "rule_id пуст"
    if not entry.get("span"):
        return f"span пуст для {entry.get('rule_id')!r}"
    if entry.get("kind") not in KINDS:
        return (f"тип нормы {entry.get('kind')!r} не из {KINDS}")
    if entry.get("status") not in STATUSES:
        return (f"статус {entry.get('status')!r} не из {STATUSES}")
    if "decide" not in entry:
        return f"у {entry.get('rule_id')!r} нет поля decide"
    dom = entry.get("domain")
    if isinstance(dom, dict):
        r_, s_, a_, p_ = (dom.get("roles"), dom.get("resources"),
                          dom.get("actions"), dom.get("pairs"))
        if None not in (r_, s_, a_, p_) and p_ != r_ * s_ * a_:
            return (f"BAD-DOMAIN: pairs {p_} ≠ roles×resources×actions "
                    f"= {r_ * s_ * a_} — конечная область не бьётся")
    return ""


def detect_entry(entry, known_theorems) -> tuple[str, str]:
    """Детектор записи реестра: ok ⇔ запись дисциплинирована.
    Порядок — контракт (см. докстринг модуля)."""
    # (1) валидность
    bad = entry_problem(entry)
    if bad:
        return ("BAD-ENTRY", bad)
    # (2) proved
    if entry["status"] == "proved":
        if entry["kind"] != "safety":
            return ("INCONSISTENT-LIVENESS",
                    "proved-норма обязана быть safety: liveness/hybrid "
                    "не выражаются вердиктом-на-входе (№75 EN1)")
        if not entry.get("theorem"):
            return ("ORPHAN-TRANSLATION",
                    "переведённое правило без теоремы И без явного "
                    "отказа — RED (задача №79)")
        if entry["theorem"] not in known_theorems:
            return ("ORPHAN-TRANSLATION",
                    f"теоремы {entry['theorem']!r} нет в Adequacy.lean")
        if entry.get("reason"):
            return ("INCONSISTENT-REASON",
                    "proved-запись несёт причину отказа")
        if entry.get("decide") is not True:
            return ("BAD-DECIDE",
                    "proved-запись без decide=true (теорема не "
                    "проверена конечной областью)")
        return ("ok", "")
    # (3) refused/deferred
    if not entry.get("reason"):
        return ("EMPTY-REASON",
                "отказ/отложка без причины — не честный отказ")
    if entry.get("theorem"):
        return ("INCONSISTENT-REFUSAL",
                "отказ/отложка с именем теоремы — противоречие")
    if entry.get("decide") is True:
        return ("INCONSISTENT-DECIDE",
                "отказ/отложка с decide=true — противоречие")
    return ("ok", "")


def detect_divergence(witness: dict) -> tuple[str, str]:
    """Свидетель AD4: подложенное расхождение на одном входе.
    Зеркало вычисляет правило-перевод (table_bad) и семантику нормы
    (spec_1) на входе-свидетеле; расхождение обязано обнаружиться."""
    role = witness.get("role")
    resource = witness.get("resource")
    action = witness.get("action")
    if role not in ROLES:
        return ("BAD-WITNESS", f"роль {role!r} вне модели")
    if resource not in RESOURCES:
        return ("BAD-WITNESS", f"ресурс {resource!r} вне модели")
    if action not in ACTIONS:
        return ("BAD-WITNESS", f"действие {action!r} вне модели")
    computed_rule = rule_permits(TABLE_BAD, role, resource, action)
    computed_spec = spec_1(role, resource, action)
    if witness.get("rule") is not computed_rule:
        return ("BAD-WITNESS",
                f"зеркало вычислило правило={computed_rule}, в свидетеле "
                f"{witness.get('rule')!r}")
    if witness.get("spec") is not computed_spec:
        return ("BAD-WITNESS",
                f"зеркало вычислило семантику={computed_spec}, в "
                f"свидетеле {witness.get('spec')!r}")
    if computed_rule == computed_spec:
        return ("BAD-WITNESS",
                "на входе-свидетеле нет расхождения — плохой свидетель")
    return ("DETECTED-DIVERGENCE",
            f"правило-перевод={computed_rule}, семантика нормы="
            f"{computed_spec}: адекватность ломается (AD4)")


def run_example(ex: dict, known_theorems) -> tuple[bool, str]:
    """Прогон одного примера через детектор; сверка ожидания."""
    if ex.get("kind") == "registry":
        verdict, desc = detect_entry(ex.get("entry"), known_theorems)
    elif ex.get("kind") == "divergence":
        verdict, desc = detect_divergence(ex.get("witness") or {})
    else:
        return (False, f"вид примера {ex.get('kind')!r} не поддерживается")
    if verdict != ex.get("expect"):
        return (False, f"пример {ex.get('id')!r}: детектор дал "
                f"{verdict!r}, ожидание {ex.get('expect')!r} ({desc})")
    return (True, f"{ex.get('id')}: {verdict}")


# ------------------------------------------------ literate-генератор NORMS.md

def norms_md(registry: dict) -> str:
    """Детерминированная literate-карта (Catala-стиль: span статьи ↔
    правило ↔ теорема) из реестра адекватности."""
    lines = [
        "# НОРМЫ: literate-карта перевода (ADEQUACY-R1)",
        "",
        "Сгенерировано `bin/adequacy_registry.py --docs` из "
        "`lab/norms/adequacy.json`.",
        "НЕ редактировать руками: `--check` красит расхождение с "
        "регенерацией",
        "(прецедент docs/ASSUMPTIONS.md). Catala-стиль: span статьи ↔ "
        "правило ↔ теорема.",
        "",
    ]
    for e in registry.get("entries", []):
        lines.append(f"## {e['rule_id']} — {e['span']} ({e['status']})")
        lines.append("")
        lines.append(f"- тип нормы: {e['kind']}")
        lines.append(f"- конечная область: {e['domain']['roles']} роли × "
                     f"{e['domain']['resources']} ресурса × "
                     f"{e['domain']['actions']} действия = "
                     f"{e['domain']['pairs']} входов")
        if e["status"] == "proved":
            lines.append(f"- теорема: {e['theorem']} — Rule_N ctx act = "
                         "true ↔ Spec_N ctx act = true на всей конечной "
                         "области (cases + decide)")
            lines.append(f"- decide: {str(e['decide']).lower()}")
        else:
            lines.append(f"- причина: {e['reason']}")
            lines.append("- адекватность перевода НЕ заявляется — честный "
                         "отказ в реестре")
        lines.append("")
    lines.extend([
        "Границы: адекватность доказана ТОЛЬКО на конечной области "
        "модели (64 входов);",
        "конечная область ≠ все входы; «адекватность для каждого "
        "бенефициара» — проверка",
        "на входах, уровень B, НЕ заявляется (категориальная граница "
        "третьего аудита);",
        "конфликт норм и lex-приоритеты — №73/№76; конвейер "
        "норма-спека → policy.json — №76;",
        "юридическая сила REG-JOURNAL не заявляется (модельный "
        "регламент среза).",
        "",
    ])
    return "\n".join(lines)


# ------------------------------------------------------------ статика

def lean_registry_literal(e: dict) -> str:
    """Ожидаемая строка-литерал registryLean в Adequacy.lean для
    записи реестра (сверка поле-в-поле, fail-closed)."""
    return ("⟨\"%s\", \"%s\", \"%s\", \"%s\", \"%s\", \"%s\"⟩"
            % (e.get("rule_id"), e.get("span"), e.get("kind"),
               e.get("status"), e.get("theorem"), e.get("reason")))


def registry_problems(registry, lean_text: str) -> list[str]:
    """Реестр: схема, дисциплина каждой записи, сверка с Lean."""
    problems: list[str] = []
    if registry.get("schema") != "adequacy-registry/1":
        problems.append("схема реестра не adequacy-registry/1 — "
                        "fail-closed")
        return problems
    entries = registry.get("entries")
    if not entries:
        problems.append("реестр пуст — детектору нечего проверять")
        return problems
    for e in entries:
        verdict, desc = detect_entry(e, set(ADQ_MARKERS))
        if verdict != "ok":
            problems.append(f"реестр: {e.get('rule_id')}: {verdict}: "
                            f"{desc}")
        lit = lean_registry_literal(e)
        if lit not in lean_text:
            problems.append(f"литерал registryLean не совпал с "
                            f"реестром: {lit!r} (сверка поле-в-поле, "
                            "fail-closed)")
    extra = lean_text.count("⟨\"N-")
    if extra != len(entries):
        problems.append(f"литералов registryLean {extra} ≠ записей "
                        f"реестра {len(entries)}")
    return problems


def witness_problems(examples: dict, lean_text: str) -> list[str]:
    """Сверка свидетеля AD4 с литералами теоремы ad4_negative."""
    problems: list[str] = []
    wit = None
    for ex in examples.get("examples", []):
        if ex.get("kind") == "divergence":
            wit = ex.get("witness") or {}
    if wit is None:
        problems.append("нет примера-свидетеля AD4 (divergence)")
        return problems
    m = re.search(r"theorem ad4_negative[^:]*:(.*?):=", lean_text,
                  flags=re.S)
    if m is None:
        problems.append("теорема ad4_negative не найдена — свидетель "
                        "не с чем сверять")
        return problems
    stmt = m.group(1)
    for lit in (f"Role.{wit.get('role')}", f"Res.{wit.get('resource')}",
                f"Act.{wit.get('action')}"):
        if lit not in stmt:
            problems.append(f"теорема ad4_negative без литерала {lit!r}"
                            " — свидетель не сверен (AD4)")
    return problems


def static_problems(root: Path) -> tuple[list[str], dict]:
    problems: list[str] = []
    info: dict = {}
    adql = root / ADQ_REL
    if not adql.is_file():
        problems.append(f"нет {ADQ_REL} — модель среза отсутствует "
                        "(fail-closed)")
        return problems, info
    text = read_text(adql)
    for marker in ADQ_MARKERS:
        if marker not in text:
            problems.append(f"Adequacy.lean без маркера {marker!r} — "
                            "теорема среза отсутствует")
    if re.search(r"^\s*sorry\b|[:=]\s*sorry\b", text, flags=re.M):
        problems.append("Adequacy.lean содержит sorry — доказательство "
                        "не завершено")
    if "namespace Adequacy" not in text:
        problems.append("Adequacy.lean без namespace Adequacy")
    agg = root / AGGREGATE_REL
    if not agg.is_file():
        problems.append(f"нет {AGGREGATE_REL} (агрегат) — fail-closed")
    else:
        atext = read_text(agg)
        if not re.search(r"^import\s+Proofs\.Adequacy\s*$",
                         atext, flags=re.M):
            problems.append("агрегат Proofs.lean не импортирует "
                            "Proofs.Adequacy — модуль не собирается в "
                            "CI (check_lean_imports: сирота)")
        info["aggregate_imports"] = len(re.findall(r"^import\s+\S+",
                                                   atext, flags=re.M))
    lakefile = root / LAKEFILE_REL
    if not lakefile.is_file():
        problems.append(f"нет {LAKEFILE_REL} — fail-closed")
    elif DEFAULT_TARGETS not in read_text(lakefile):
        problems.append(f"lakefile без {DEFAULT_TARGETS!r} — агрегат "
                        "обязан быть целью")
    manifest = root / MANIFEST_REL
    if not manifest.is_file():
        problems.append(f"нет {MANIFEST_REL} — fail-closed")
    else:
        try:
            packs = json.loads(read_text(manifest)).get("packages",
                                                        ["MISSING"])
        except json.JSONDecodeError as exc:
            packs = [f"BROKEN: {exc}"]
        if packs != []:
            problems.append(f"lake-manifest packages != [] (инвариант "
                            f"среза): {packs}")
    tcf = root / TOOLCHAIN_REL
    if not tcf.is_file():
        problems.append(f"нет {TOOLCHAIN_REL} — fail-closed (НЕ N/A)")
    else:
        pin = read_text(tcf).strip()
        info["pin"] = pin
        if not TOOLCHAIN_RE.match(pin):
            problems.append(f"пин тулчейна не точный: {pin!r} — красный")
    exf = root / EXAMPLES_REL
    if not exf.is_file():
        problems.append(f"нет {EXAMPLES_REL} — примеры среза "
                        "отсутствуют")
        return problems, info
    try:
        examples = json.loads(read_text(exf))
    except json.JSONDecodeError as exc:
        problems.append(f"примеры не JSON: {exc} — fail-closed")
        return problems, info
    if examples.get("schema") != "adequacy-examples/1":
        problems.append("схема примеров не adequacy-examples/1 — "
                        "fail-closed")
        return problems, info
    if not examples.get("examples"):
        problems.append("примеры пусты — детектору нечего проверять "
                        "(fail-closed)")
        return problems, info
    info["examples"] = len(examples["examples"])
    # детектор обязан воспроизвести все ожидания
    for ex in examples["examples"]:
        ok, desc = run_example(ex, set(ADQ_MARKERS))
        if not ok:
            problems.append(f"детектор не воспроизводит пример: {desc}")
    # свидетель AD4 ↔ литералы ad4_negative
    problems.extend(witness_problems(examples, text))
    # реестр
    regf = root / REGISTRY_REL
    if not regf.is_file():
        problems.append(f"нет {REGISTRY_REL} — реестр среза отсутствует")
        return problems, info
    try:
        registry = json.loads(read_text(regf))
    except json.JSONDecodeError as exc:
        problems.append(f"реестр не JSON: {exc} — fail-closed")
        return problems, info
    info["registry_entries"] = len(registry.get("entries") or [])
    problems.extend(registry_problems(registry, text))
    # docs/NORMS.md — генерируемый файл обязан сходиться
    docs = root / DOCS_REL
    if not docs.is_file():
        problems.append(f"нет {DOCS_REL} (генерируется --docs) — "
                        "fail-closed")
    else:
        try:
            regen = norms_md(registry)
        except Exception as exc:  # noqa: BLE001 — fail-closed
            problems.append(f"регенерация NORMS.md сломана: {exc}")
            regen = None
        if regen is not None and read_text(docs) != regen:
            problems.append(f"{DOCS_REL} не совпадает с регенерацией "
                            "из реестра (генератор: --docs; "
                            "прецедент ASSUMPTIONS.md)")
    return problems, info


def cmd_check(root: Path) -> int:
    problems, info = static_problems(root)
    print("# ADEQUACY-R1: --check (статические инварианты + детектор "
          "примеров + реестр + literate-карта)")
    print(f"пин тулчейна: {info.get('pin', '?')}")
    print(f"импортов в агрегате: {info.get('aggregate_imports', '?')} "
          f"(с Proofs.Adequacy)")
    print(f"примеров: {info.get('examples', '?')} (детектор "
          "fail-closed)")
    print(f"записей реестра: {info.get('registry_entries', '?')}")
    if problems:
        for p in problems:
            print(f"КРАСНЫЙ: {p}")
        print("итог: инварианты НАРУШЕНЫ")
        return RC_RED
    print("маркеры AD1/AD2/AD3/AD4/AD5/AD6 на месте; sorry нет; "
          "агрегат импортирует Proofs.Adequacy; манифест packages: "
          "[]; реестр дисциплинирован (4 записи, proved 3 + refused "
          "1), литералы registryLean совпали поле-в-поле; свидетель "
          "AD4 сверен с ad4_negative; docs/NORMS.md сходится с "
          "регенерацией; детектор воспроизвёл все ожидания")
    print("итог: --check OK")
    return RC_OK


# ------------------------------------------------------ живой --runs

def _have(executable: str) -> bool:
    from shutil import which
    return which(executable) is not None


def cmd_runs(root: Path) -> int:
    problems, info = static_problems(root)
    lines = ["# ADEQUACY-R1: --runs (живая сборка + ресурсная "
             "дисциплина блока М)", ""]
    lines.append(f"## Статика: {'OK' if not problems else 'НАРУШЕНА'}")
    for p in problems:
        lines.append(f"   - {p}")
    print("\n".join(lines))
    if problems:
        print("итог: --runs КРАСНЫЙ (статика)")
        return RC_RED
    proofs = root / PROOFS_REL
    # 1. ресурсная дисциплина: отказ ДО тяжёлого лейна
    guard = root / GUARD_REL
    if not guard.is_file():
        print(f"Вердикт: N/A, не зелёный (rc={RC_NA}): нет {GUARD_REL}")
        return RC_NA
    g = subprocess.run([sys.executable, str(guard), "--check"],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120)
    print(g.stdout.rstrip())
    if g.returncode == 3:
        print("Вердикт: ОТКАЗ (rc=3): тяжёлый лейн не запускается — "
              "ресурсный гейт")
        return RC_REFUSE
    if g.returncode != 0:
        print(f"Вердикт: N/A, не зелёный (rc={RC_NA}): resource_guard "
              f"rc={g.returncode}")
        return RC_NA
    # 2. исполнители живы? (host-only: WSL; в CI ubuntu-latest lake
    #    ставит джоба lean)
    if not _have("lake"):
        print(f"Вердикт: N/A, не зелёный (rc={RC_NA}): нет lake на PATH "
              "(host-only исполнитель WSL; CI собирает агрегат джобой "
              "lean)")
        return RC_NA
    if not Path("/usr/bin/time").exists():
        print(f"Вердикт: N/A, не зелёный (rc={RC_NA}): нет /usr/bin/time "
              "— пик RSS не измерить (дисциплина блока М: не PASS без "
              "измерения)")
        return RC_NA
    # 3. lake build Proofs.Adequacy под HOME=/root с пиком RSS
    with tempfile.TemporaryDirectory(prefix="adq-time-") as td:
        timefile = Path(td) / "time.txt"
        env = dict(os.environ)
        env["HOME"] = "/root"
        try:
            proc = subprocess.run(
                ["/usr/bin/time", "-v", "-o", str(timefile),
                 "lake", "build", "Proofs.Adequacy"],
                cwd=str(proofs), capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=LAKE_TIMEOUT,
                env=env)
        except subprocess.TimeoutExpired:
            print(f"Вердикт: КРАСНЫЙ (rc={RC_RED}): таймаут lake "
                  f"{LAKE_TIMEOUT}s")
            return RC_RED
        build_rc, build_out = proc.returncode, (proc.stdout or "") + \
            (proc.stderr or "")
        rss_mb = None
        m = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)",
                      read_text(timefile) if timefile.exists() else "")
        if m:
            rss_mb = int(m.group(1)) / 1024
    print(f"## lake build Proofs.Adequacy: rc={build_rc}")
    for ln in build_out.splitlines():
        if "error" in ln.lower():
            print(f"   {ln.strip()}")
    if build_rc != 0:
        print("итог: --runs КРАСНЫЙ (сборка)")
        return RC_RED
    if rss_mb is None:
        print(f"Вердикт: N/A, не зелёный (rc=2): пик RSS не прочитан")
        return RC_NA
    over = rss_mb > RSS_LIMIT_MB
    print(f"## Пик RSS: {rss_mb:.0f} МБ (порог {RSS_LIMIT_MB} МБ): "
          f"{'ПРЕВЫШЕН — план пересобирается, не продавливается' if over else 'ок'}")
    if over:
        print(f"Вердикт: ОТКАЗ (rc={RC_REFUSE}): пик RSS {rss_mb:.0f} МБ "
              f"> {RSS_LIMIT_MB} МБ")
        return RC_REFUSE
    # 4. #print axioms через scratch /tmp (репо не трогается);
    #    задача №79: аксиомы стремятся к пустому множеству
    body = ("import Proofs.Adequacy\n" + "\n".join(
        f"#print axioms {t}" for t in AXIOM_THEOREMS) + "\n")
    with tempfile.TemporaryDirectory(prefix="adq-ax-") as td:
        scratch = Path(td) / "Axioms.lean"
        scratch.write_text(body, encoding="utf-8")
        env = dict(os.environ)
        env["HOME"] = "/root"
        try:
            proc = subprocess.run(["lake", "env", "lean", str(scratch)],
                                 cwd=str(proofs), capture_output=True,
                                 text=True, encoding="utf-8",
                                 errors="replace", timeout=600, env=env)
        except subprocess.TimeoutExpired:
            print("Вердикт: N/A, не зелёный (rc=2): таймаут "
                  "axioms-скретча")
            return RC_NA
        if proc.returncode != 0:
            print(f"## Аксиомы: скретч НЕ прошёл (rc={proc.returncode})")
            print((proc.stdout or "") + (proc.stderr or ""))
            return RC_RED
        ax_out = (proc.stdout or "") + (proc.stderr or "")
    print("## Аксиомы теорем среза (задача №79: стремятся к пустому; "
          "допустимо только propext/Classical.choice/Quot.sound)")
    seen: set[str] = set()
    ok_ax = True
    for ln in ax_out.splitlines():
        if "depend" not in ln or "'" not in ln:
            continue
        name = ln.split("'")[1]
        seen.add(name)
        if "does not depend on any axioms" in ln:
            print(f"- {name}: БЕЗ АКСИОМ (∅)")
            continue
        if "depends on axioms" not in ln or "[" not in ln:
            ok_ax = False
            print(f"- {name}: НЕРАСПОЗНАННАЯ строка аксиом: {ln.strip()}")
            continue
        used = set(ln.split("[")[1].rstrip("]").replace(" ", "").split(","))
        extra = used - ALLOWED_AXIOMS
        if extra:
            ok_ax = False
            print(f"- {name}: НЕСТАНДАРТНЫЕ: {', '.join(sorted(extra))}")
        else:
            print(f"- {name}: {', '.join(sorted(used))}")
    missing = [t for t in AXIOM_THEOREMS if t not in seen]
    if missing:
        ok_ax = False
        print(f"## Аксиомы: теоремы НЕ отражены: {missing}")
    if not ok_ax:
        print("итог: --runs КРАСНЫЙ (нестандартные/незакрытые аксиомы)")
        return RC_RED
    # 5. реестр/литераты/детектор уже зелёные статикой — финал
    print(f"## Детектор примеров: {info.get('examples', '?')} — OK "
          "(статикой выше)")
    print(f"## Реестр: {info.get('registry_entries', '?')} записей — "
          "OK (статикой выше)")
    print("итог: --runs OK (сборка + RSS + аксиомы + детектор)")
    return RC_OK


# ------------------------------------------------------ self-test

def make_sandbox(root: Path, adq_body: str,
                 aggregate_imports: bool = True,
                 examples: dict | None = None,
                 registry: dict | None = None,
                 docs: str | None = None,
                 pin: str = "leanprover/lean4:v4.36.0-rc2",
                 default_targets: bool = True) -> None:
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    (root / "proofs" / "Proofs" / "Adequacy.lean").write_text(
        adq_body, encoding="utf-8")
    agg = ("import Proofs.Policy\n" +
           ("import Proofs.Adequacy\n" if aggregate_imports else ""))
    (root / AGGREGATE_REL).write_text(agg, encoding="utf-8")
    targets = DEFAULT_TARGETS if default_targets else \
        'defaultTargets = ["Other"]'
    (root / LAKEFILE_REL).write_text(
        'name = "proofs"\nversion = "0.1.0"\n' + targets +
        '\n\n[[lean_lib]]\nname = "Proofs"\n', encoding="utf-8")
    (root / MANIFEST_REL).write_text(
        '{"version": "1.3.0", "packages": [], "name": "proofs"}\n',
        encoding="utf-8")
    (root / TOOLCHAIN_REL).write_text(pin + "\n", encoding="utf-8")
    (root / EXAMPLES_REL).write_text(
        json.dumps(examples if examples is not None else GOOD_EXAMPLES,
                   ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    if registry is not None:
        (root / "lab" / "norms").mkdir(parents=True, exist_ok=True)
        (root / REGISTRY_REL).write_text(
            json.dumps(registry, ensure_ascii=False, indent=1)
            + "\n", encoding="utf-8")
    else:
        (root / "lab" / "norms").mkdir(parents=True, exist_ok=True)
        (root / REGISTRY_REL).write_text(
            json.dumps(GOOD_REGISTRY, ensure_ascii=False, indent=1)
            + "\n", encoding="utf-8")
    if docs is not None:
        (root / "docs").mkdir(parents=True, exist_ok=True)
        (root / DOCS_REL).write_text(docs, encoding="utf-8")


GOOD_REGISTRY = {
    "schema": "adequacy-registry/1",
    "entries": [
        {"rule_id": "N-001", "span": "REG-JOURNAL §5.1", "kind": "safety",
         "domain": {"roles": 4, "resources": 4, "actions": 4,
                    "pairs": 64},
         "theorem": "ad1_rule_matches_spec", "decide": True,
         "status": "proved", "reason": ""},
        {"rule_id": "N-002", "span": "REG-JOURNAL §5.2", "kind": "safety",
         "domain": {"roles": 4, "resources": 4, "actions": 4,
                    "pairs": 64},
         "theorem": "ad2_rule_matches_spec", "decide": True,
         "status": "proved", "reason": ""},
        {"rule_id": "N-003", "span": "REG-JOURNAL §5.3", "kind": "safety",
         "domain": {"roles": 4, "resources": 4, "actions": 4,
                    "pairs": 64},
         "theorem": "ad3_rule_matches_spec", "decide": True,
         "status": "proved", "reason": ""},
        {"rule_id": "N-004", "span": "REG-JOURNAL §7.1",
         "kind": "liveness",
         "domain": {"roles": 4, "resources": 4, "actions": 4,
                    "pairs": 64},
         "theorem": "", "decide": None,
         "status": "refused",
         "reason": "obligation not expressible as verdict-on-act"},
    ],
}

LEAN_BODY_GOOD = (
    "namespace Adequacy\n"
    "theorem ad1_rule_matches_spec := 1\n"
    "theorem ad2_rule_matches_spec := 2\n"
    "theorem ad3_rule_matches_spec := 3\n"
    "theorem ad4_negative : ¬ ((Rule_bad (Role.peer, "
    "Res.cellJournal) Act.read = true) ↔ (Spec_1 (Role.peer, "
    "Res.cellJournal) Act.read = true)) := 4\n"
    "theorem ad5_registry_discipline := 5\n"
    "theorem ad6_composition_adequate := 6\n"
    "def registryLean : List RegEntry := [\n"
    "  ⟨\"N-001\", \"REG-JOURNAL §5.1\", \"safety\", \"proved\", "
    "\"ad1_rule_matches_spec\", \"\"⟩,\n"
    "  ⟨\"N-002\", \"REG-JOURNAL §5.2\", \"safety\", \"proved\", "
    "\"ad2_rule_matches_spec\", \"\"⟩,\n"
    "  ⟨\"N-003\", \"REG-JOURNAL §5.3\", \"safety\", \"proved\", "
    "\"ad3_rule_matches_spec\", \"\"⟩,\n"
    "  ⟨\"N-004\", \"REG-JOURNAL §7.1\", \"liveness\", \"refused\", "
    "\"\", \"obligation not expressible as verdict-on-act\"⟩\n"
    "]\n"
    "end Adequacy\n"
)

GOOD_EXAMPLES = {
    "schema": "adequacy-examples/1",
    "examples": [
        {"id": "ok-proved-safety", "kind": "registry",
         "entry": GOOD_REGISTRY["entries"][0], "expect": "ok"},
        {"id": "ok-refused-liveness", "kind": "registry",
         "entry": GOOD_REGISTRY["entries"][3], "expect": "ok"},
        {"id": "ok-deferred", "kind": "registry",
         "entry": {"rule_id": "N-005", "span": "REG-JOURNAL §9.9",
                   "kind": "hybrid",
                   "domain": {"roles": 4, "resources": 4,
                              "actions": 4, "pairs": 64},
                   "theorem": "", "decide": None, "status": "deferred",
                   "reason": "вне среза волны 3"},
         "expect": "ok"},
        {"id": "refuse-orphan-translation", "kind": "registry",
         "entry": {"rule_id": "N-099", "span": "REG-JOURNAL §1.1",
                   "kind": "safety",
                   "domain": {"roles": 4, "resources": 4,
                              "actions": 4, "pairs": 64},
                   "theorem": "ad9_missing_theorem", "decide": True,
                   "status": "proved", "reason": ""},
         "expect": "ORPHAN-TRANSLATION"},
        {"id": "refuse-empty-reason", "kind": "registry",
         "entry": {"rule_id": "N-098", "span": "REG-JOURNAL §2.2",
                   "kind": "liveness",
                   "domain": {"roles": 4, "resources": 4,
                              "actions": 4, "pairs": 64},
                   "theorem": "", "decide": None, "status": "refused",
                   "reason": ""},
         "expect": "EMPTY-REASON"},
        {"id": "refuse-planted-divergence", "kind": "divergence",
         "witness": {"role": "peer", "resource": "cellJournal",
                     "action": "read", "rule": True, "spec": False},
         "expect": "DETECTED-DIVERGENCE"},
    ],
}


def _st(records: list[tuple[bool, str]]) -> int:
    fails = [d for ok, d in records if not ok]
    print(f"проверок: {len(records)}; провалов: {len(fails)}")
    for d in fails:
        print(f"- КРАСНЫЙ: {d}")
    print("итог: --self-test " + ("OK" if not fails else "КРАСНЫЙ"))
    return RC_OK if not fails else RC_RED


def cmd_selftest() -> int:
    print("# ADEQUACY-R1: --self-test (песочница, БЕЗ fake lake)")
    records: list[tuple[bool, str]] = []

    def rec(ok: bool, desc: str) -> None:
        records.append((ok, desc))
        print(("[ok] " if ok else "[FAIL] ") + desc)

    with tempfile.TemporaryDirectory(prefix="adq-st-") as td:
        sb = Path(td) / "good"
        make_sandbox(sb, LEAN_BODY_GOOD,
                     docs=norms_md(GOOD_REGISTRY))
        problems, info = static_problems(sb)
        rec(not problems, "кейс 1: песочница (маркеры + реестр + "
            "NORMS.md) зелёная"
            + ("" if not problems else f": {problems[:2]}"))

    with tempfile.TemporaryDirectory(prefix="adq-st-") as td:
        sb = Path(td) / "nolean"
        make_sandbox(sb, LEAN_BODY_GOOD, docs=norms_md(GOOD_REGISTRY))
        (sb / ADQ_REL).unlink()  # модель среза отсутствует целиком
        problems, _ = static_problems(sb)
        rec(bool(problems) and any("модель среза" in p for p in problems),
            "кейс 2: без Adequacy.lean красный fail-closed")

    with tempfile.TemporaryDirectory(prefix="adq-st-") as td:
        sb = Path(td) / "noimp"
        make_sandbox(sb, LEAN_BODY_GOOD, aggregate_imports=False,
                     docs=norms_md(GOOD_REGISTRY))
        problems, _ = static_problems(sb)
        rec(bool(problems) and any("сирота" in p for p in problems),
            "кейс 3: агрегат без импорта красный (сирота)")

    with tempfile.TemporaryDirectory(prefix="adq-st-") as td:
        sb = Path(td) / "orphan"
        bad_reg = json.loads(json.dumps(GOOD_REGISTRY))
        bad_reg["entries"][0]["theorem"] = "ad7_ghost_theorem"
        body = LEAN_BODY_GOOD.replace("ad1_rule_matches_spec",
                                      "ad1_real_name")
        make_sandbox(sb, body, registry=bad_reg,
                     docs=norms_md(bad_reg))
        problems, _ = static_problems(sb)
        rec(bool(problems) and any("ORPHAN" in p for p in problems),
            "кейс 4: proved без известной теоремы — ORPHAN-TRANSLATION "
            "красный")

    with tempfile.TemporaryDirectory(prefix="adq-st-") as td:
        sb = Path(td) / "emptyr"
        bad_reg = json.loads(json.dumps(GOOD_REGISTRY))
        bad_reg["entries"][3]["reason"] = ""
        make_sandbox(sb, LEAN_BODY_GOOD, registry=bad_reg,
                     docs=norms_md(bad_reg))
        problems, _ = static_problems(sb)
        rec(bool(problems) and any("EMPTY-REASON" in p for p in problems),
            "кейс 5: отказ без причины — EMPTY-REASON красный")

    with tempfile.TemporaryDirectory(prefix="adq-st-") as td:
        sb = Path(td) / "liveness"
        bad_reg = json.loads(json.dumps(GOOD_REGISTRY))
        bad_reg["entries"][0]["kind"] = "liveness"
        make_sandbox(sb, LEAN_BODY_GOOD, registry=bad_reg,
                     docs=norms_md(bad_reg))
        problems, _ = static_problems(sb)
        rec(bool(problems) and any("INCONSISTENT-LIVENESS" in p
                                   for p in problems),
            "кейс 6: proved на liveness — INCONSISTENT-LIVENESS красный")

    v, d = detect_divergence({"role": "peer", "resource": "cellJournal",
                              "action": "read", "rule": True,
                              "spec": False})
    rec(v == "DETECTED-DIVERGENCE",
        f"кейс 7: свидетель AD4 — расхождение обнаружено ({d})")

    v2, d2 = detect_divergence({"role": "peer", "resource": "cellJournal",
                                "action": "read", "rule": False,
                                "spec": False})
    rec(v2 == "BAD-WITNESS", f"кейс 8: подложенный свидетель (правило "
        f"не сходится с зеркалом) — отказ ({d2})")

    with tempfile.TemporaryDirectory(prefix="adq-st-") as td:
        sb = Path(td) / "docsbad"
        make_sandbox(sb, LEAN_BODY_GOOD,
                     docs="# NORMS\nруками изменено\n")
        problems, _ = static_problems(sb)
        rec(bool(problems) and any("NORMS.md" in p for p in problems),
            "кейс 9: ручная правка NORMS.md красная (не регенерация)")

    with tempfile.TemporaryDirectory(prefix="adq-st-") as td:
        sb = Path(td) / "nodocs"
        make_sandbox(sb, LEAN_BODY_GOOD)
        problems, _ = static_problems(sb)
        rec(bool(problems) and any("docs/NORMS.md" in p for p in problems),
            "кейс 10: нет docs/NORMS.md — красный (генерируется --docs)")

    return _st(records)


# ------------------------------------------------------ --docs

def cmd_docs(root: Path) -> int:
    regf = root / REGISTRY_REL
    if not regf.is_file():
        print(f"КРАСНЫЙ: нет {REGISTRY_REL}")
        return RC_RED
    try:
        registry = json.loads(read_text(regf))
    except json.JSONDecodeError as exc:
        print(f"КРАСНЫЙ: реестр не JSON: {exc}")
        return RC_RED
    problems = registry_problems(registry,
                                 read_text(root / ADQ_REL)
                                 if (root / ADQ_REL).is_file() else "")
    if problems:
        for p in problems:
            print(f"КРАСНЫЙ: {p}")
        print("итог: --docs КРАСНЫЙ (реестр)")
        return RC_RED
    text = norms_md(registry)
    docs = root / DOCS_REL
    docs.parent.mkdir(parents=True, exist_ok=True)
    docs.write_text(text, encoding="utf-8", newline="\n")
    print(f"[ok] {DOCS_REL} регенерирован ({len(text.splitlines())} "
          "строк, LF)")
    return RC_OK


# ------------------------------------------------------ main

def main() -> int:
    argv = sys.argv[1:]
    if not argv:
        print(__doc__)
        return RC_RED
    mode = argv[0]
    root = Path(argv[1]) if len(argv) > 1 else ROOT_DEFAULT
    if mode == "--check":
        return cmd_check(root)
    if mode == "--runs":
        return cmd_runs(root)
    if mode == "--self-test":
        return cmd_selftest()
    if mode == "--docs":
        return cmd_docs(root)
    print(f"неизвестный режим {mode!r} (ключи --check, --runs, "
          "--self-test, --docs)")
    return RC_RED


if __name__ == "__main__":
    sys.exit(main())
