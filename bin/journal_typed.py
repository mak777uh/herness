#!/usr/bin/env python3
"""journal_typed — учёт асимметрий типизации журналов (E-0116 JOURNAL-TYPED-R1).

Согласованность словарей типов событий с production-поверхностью не
проверял никем: писатель прогонного журнала (core/journal.py, core/loop.py)
производит литералы kind без словаря (fail-open), потребитель-проекция
bin/journal_event.py держит закрытый TYPES, не знающий производимых типов
и содержащий вакансии, поле event хост-журнала v2 — произвольная строка,
словарь EVENT_TYPES реестра держит неиспользуемые типы. Recon 05.12
(baseline ed4c4ad): 4 производимых типа вне словаря проекции, 7 вакансий
словаря, 3 вакансии реестра, нетипизированный event хост-журнала —
15 асимметрий, учёт 0 («дисциплина вместо прибора», класс E-0115).
Прибор превращает слепоту в данные: каждая находка обязана иметь
строку-легализацию {key, kind, reason, date} в lab/journal-typed.jsonl;
каждая строка обязана соответствовать живой находке.

Источники (единственные, без второй копии списков):
  - core/*.py: production-типы писателя = литералы call-сайтов
    self._append("…") и journal.event("…"); данные runs/**/events.jsonl
    untracked и поверхностью не считаются;
  - bin/journal_event.py: словарь TYPES host-проекции W07B;
  - bin/registry_state.py: словарь EVENT_TYPES;
  - lab/tools/registry.events.jsonl: фактические события реестра;
  - bin/host_journal.py: наличие словаря допустимых значений event.

Fail-closed в обе стороны: нелегализованная находка, устаревшая/битая/
дублирующая строка, неизвестный kind, отсутствие манифеста или любого
источника, пустые словари или пустое производство — провал, не вакуумный
PASS; счётчики печатаются явно. Прибор судит учёт, не исполнение:
целостность цепочек держат verify_journal, host_journal.verify,
registry validate_events и HSJ2-кадры.

    python bin/journal_typed.py                # живое дерево
    python bin/journal_typed.py --root TMP     # мутанты на копиях

Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL
(нет источников или пустые словари — провал; знаменатель печатается явно).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MANIFEST_REL = "lab/journal-typed.jsonl"
CORE_REL = "core"
JOURNAL_EVENT_REL = "bin/journal_event.py"
REGISTRY_STATE_REL = "bin/registry_state.py"
REGISTRY_EVENTS_REL = "lab/tools/registry.events.jsonl"
HOST_JOURNAL_REL = "bin/host_journal.py"

REQUIRED_KEYS = ("key", "kind", "reason", "date")
KINDS = ("run_type_untyped", "dictionary_type_never_produced",
         "registry_type_never_used", "host_event_untyped")

# Production call-сайты писателя: оба паттерна обязательны, остальное
# (payload, комментарии) литералом типа не считается.
APPEND_RE = re.compile(r'self\._append\(\s*"([^"]+)"')
EVENT_RE = re.compile(r'journal\.event\(\s*"([^"]+)"')
TYPES_RE = re.compile(r'TYPES\s*=\s*frozenset\(\s*\{(.*?)\}\s*\)', re.S)
EVENT_TYPES_RE = re.compile(r'EVENT_TYPES\s*=\s*\((.*?)\)', re.S)
QUOTED_RE = re.compile(r'"([^"]+)"')


def scan_produced(core_dir: Path) -> set[str]:
    """Production-поверхность писателя: литералы kind в call-сайтах core/*.py."""
    produced: set[str] = set()
    for path in sorted(core_dir.glob("*.py")):
        text = path.read_text(encoding="utf-8", errors="replace")
        produced.update(APPEND_RE.findall(text))
        produced.update(EVENT_RE.findall(text))
    return produced


def parse_dictionary(text: str, pattern: re.Pattern) -> set[str]:
    """Словарь из исходника (TYPES frozenset или EVENT_TYPES tuple): без второй копии."""
    match = pattern.search(text)
    if not match:
        return set()
    return set(QUOTED_RE.findall(match.group(1)))


def registry_used(events_path: Path) -> set[str]:
    """Фактические типы событий реестра."""
    used: set[str] = set()
    for line in events_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict) and isinstance(value.get("type"), str):
            used.add(value["type"])
    return used


def load_manifest(path: Path) -> tuple[set[tuple[str, str]], list[str]]:
    """Строки манифеста -> ({(kind, key), …}, проблемы парсинга)."""
    entries: set[tuple[str, str]] = set()
    problems: list[str] = []
    name = path.name
    for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="replace")
                                  .splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            problems.append(f"{name}:{lineno}: битая строка манифеста: {exc.msg}")
            continue
        if not isinstance(obj, dict) or any(k not in obj or not str(obj[k]).strip()
                                            for k in REQUIRED_KEYS):
            problems.append(f"{name}:{lineno}: строка без обязательных непустых полей {REQUIRED_KEYS}")
            continue
        if obj["kind"] not in KINDS:
            problems.append(f"{name}:{lineno}: неизвестный kind {obj['kind']!r}")
            continue
        key = (obj["kind"], obj["key"])
        if key in entries:
            problems.append(f"{name}:{lineno}: дублирующая строка ({obj['kind']}, {obj['key']})")
            continue
        entries.add(key)
    return entries, problems


def live_findings(produced: set[str], types_dict: set[str],
                  reg_dict: set[str], reg_used: set[str],
                  host_untyped: bool) -> set[tuple[str, str]]:
    """Живые находки типизации: {(kind, key), …}."""
    findings: set[tuple[str, str]] = set()
    for kind_key in sorted(produced - types_dict):
        findings.add(("run_type_untyped", kind_key))
    for kind_key in sorted(types_dict - produced):
        findings.add(("dictionary_type_never_produced", kind_key))
    for kind_key in sorted(reg_dict - reg_used):
        findings.add(("registry_type_never_used", kind_key))
    if host_untyped:
        findings.add(("host_event_untyped", "host-journal-v2"))
    return findings


def audit(root: Path, manifest_rel: str = MANIFEST_REL) -> tuple[list[str], dict]:
    """Проблемы соответствия манифеста живым находкам + отчёт со счётчиками."""
    root = Path(root).resolve()
    stats: dict = {"produced": 0, "types_dict": 0, "reg_dict": 0,
                   "reg_used": 0, "findings": 0, "entries": 0}
    problems: list[str] = []
    core_dir = root / CORE_REL
    sources = (CORE_REL, JOURNAL_EVENT_REL, REGISTRY_STATE_REL,
               REGISTRY_EVENTS_REL, HOST_JOURNAL_REL)
    for rel in sources:
        if rel == CORE_REL:
            if not core_dir.is_dir() or not list(core_dir.glob("*.py")):
                problems.append(f"{CORE_REL}: писатель прогонного журнала "
                                f"отсутствует — прибор не может судить (fail-closed)")
        elif not (root / rel).exists():
            problems.append(f"{rel}: источник отсутствует — прибор не может судить (fail-closed)")
    manifest_path = root / manifest_rel
    if not manifest_path.exists():
        problems.append(f"{manifest_rel}: нет манифеста легализаций — "
                        f"асимметрии типизации не учтены (fail-closed)")
    if problems:
        return problems, stats
    produced = scan_produced(core_dir)
    types_dict = parse_dictionary((root / JOURNAL_EVENT_REL).read_text(
        encoding="utf-8", errors="replace"), TYPES_RE)
    reg_dict = parse_dictionary((root / REGISTRY_STATE_REL).read_text(
        encoding="utf-8", errors="replace"), EVENT_TYPES_RE)
    reg_used = registry_used(root / REGISTRY_EVENTS_REL)
    host_untyped = "TYPES" not in (root / HOST_JOURNAL_REL).read_text(
        encoding="utf-8", errors="replace")
    stats["produced"] = len(produced)
    stats["types_dict"] = len(types_dict)
    stats["reg_dict"] = len(reg_dict)
    stats["reg_used"] = len(reg_used)
    if not produced:
        problems.append("core/*.py: писатель не производит ни одного типа — "
                        "пустая поверхность не даёт вакуумный PASS")
    if not types_dict:
        problems.append(f"{JOURNAL_EVENT_REL}: словарь TYPES пуст/не найден — "
                        f"прибор не может судить (fail-closed)")
    if not reg_dict:
        problems.append(f"{REGISTRY_STATE_REL}: словарь EVENT_TYPES пуст/не найден — "
                        f"прибор не может судить (fail-closed)")
    if not reg_used:
        problems.append(f"{REGISTRY_EVENTS_REL}: событий реестра 0 — "
                        f"пустой журнал не даёт вакуумный PASS")
    if problems:
        return problems, stats
    findings = live_findings(produced, types_dict, reg_dict, reg_used, host_untyped)
    stats["findings"] = len(findings)
    declared, manifest_problems = load_manifest(manifest_path)
    stats["entries"] = len(declared)
    problems += manifest_problems
    for kind, key in sorted(findings - declared):
        problems.append(f"нелегализованная находка: {kind} {key} — "
                        f"асимметрия типизации без строки манифеста")
    for kind, key in sorted(declared - findings):
        problems.append(f"устаревшая строка манифеста: {kind} {key} — "
                        f"такой находки на дереве нет")
    return problems, stats


def problems(root: Path, manifest_rel: str = MANIFEST_REL) -> list[str]:
    """Гейт-поверхность: только список проблем (пустой = зелёный)."""
    probs, _stats = audit(root, manifest_rel)
    return probs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="аудит асимметрий типизации журналов (E-0116 JOURNAL-TYPED-R1)")
    parser.add_argument("--root", default=".", help="корень дерева (по умолчанию текущий)")
    parser.add_argument("--manifest", default=MANIFEST_REL, help="путь манифеста относительно root")
    args = parser.parse_args(argv)
    try:
        probs, stats = audit(Path(args.root), args.manifest)
    except Exception as exc:  # noqa: BLE001
        print(f"аудит недоступен: {type(exc).__name__}: {exc}")
        print("вердикт: FAIL")
        return 1
    print(f"production-типов писателя: {stats['produced']}")
    print(f"типов в словаре проекции TYPES: {stats['types_dict']}")
    print(f"типов в словаре реестра EVENT_TYPES: {stats['reg_dict']}")
    print(f"фактических типов событий реестра: {stats['reg_used']}")
    print(f"находок типизации: {stats['findings']}")
    print(f"строк манифеста: {stats['entries']}")
    for line in probs:
        print(f"[FAIL] {line}")
    print("вердикт: FAIL" if probs else "вердикт: PASS")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
