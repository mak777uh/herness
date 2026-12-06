#!/usr/bin/env python3
"""policy_hygiene — учёт асимметрий политики (E-0115 POLICY-HYGIENE-R1).

Согласованность политики с production-поверхностью не проверял никем:
правила, чья пара (tool, action) не запрашивается production-кодом
(policy_allows или посредник admit, ADMIT-R1) вне assert-строк, инструменты, диспетчеризуемые run_tool_g, но отсутствующие
в реестре, и инструменты, известные KNOWN_TOOLS и реестру, но не входящие
в диспетчер loopmod-цикла, — невидимы. Recon 05.12 (baseline db6f0ba):
12 правил из 23 не запрашиваются production-кодом, net вне реестра,
head вне диспетчера — 14 асимметрий, учёт 0 («дисциплина вместо прибора»,
тот же класс, что T-034 №1). Прибор превращает слепоту в данные: каждая
находка обязана иметь строку-легализацию {key, kind, reason, date} в
lab/policy-hygiene.jsonl; каждая строка обязана соответствовать живой
находке.

Источники (единственные, без второй копии списков):
  - core-rs/src/loopmod.rs: production call-сайты policy_allows(“…”)
    и посредника admit(“tool”, “action”, …) (ADMIT-R1: допуски идут через посредника)
    вне assert-строк; руки match name диспетчера run_tool_g; KNOWN_TOOLS;
  - lab/tools/registry.state.json: инструменты реестра;
  - lab/tools/policy.json: правила и делегирование.

Fail-closed в обе стороны: нелегализованная находка, устаревшая/битая/
дублирующая строка, неизвестный kind, отсутствие манифеста или политики —
провал; пустая политика — провал, не вакуумный PASS; счётчики печатаются
явно. Прибор судит учёт, не исполнение: семантику matcher (deny-wins,
parse fail-closed) держат policy.py, check_policy_parity и Rust-тесты.

    python bin/policy_hygiene.py                # живое дерево
    python bin/policy_hygiene.py --root TMP     # мутанты на копиях

Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: FAIL
(нет правил или нет источника — провал; знаменатель печатается явно).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MANIFEST_REL = "lab/policy-hygiene.jsonl"
POLICY_REL = "lab/tools/policy.json"
REGISTRY_REL = "lab/tools/registry.state.json"
LOOPMOD_REL = "core-rs/src/loopmod.rs"

REQUIRED_KEYS = ("key", "kind", "reason", "date")
KINDS = ("rule_not_queried", "tool_outside_registry", "registry_tool_uncovered",
         "tool_not_dispatched", "rule_tool_unknown", "delegation_unknown")

CALL_RE = re.compile(r'policy_allows\(\s*"([^"]+)"\s*,\s*"([^"]+)"')
# ADMIT-R1 (E-0129): допуск идёт через посредника admit("tool", "action", …) —
# это и есть production-запрос пары правил политики.
ADMIT_RE = re.compile(r'\badmit\(\s*"([^"]+)"\s*,\s*"([^"]+)"')
ARM_RE = re.compile(r'^\s*"(\w+)"\s*=>\s*tool_\w+\(')
KNOWN_RE = re.compile(r'pub\s+const\s+KNOWN_TOOLS[^=]*=\s*\[(.*?)\]', re.S)


def scan_loopmod(text: str) -> tuple[set[tuple[str, str]], set[str], set[str]]:
    """Production-поверхность loopmod: (call-сайты, диспетчер, KNOWN_TOOLS).

    Assert-строки — тестовая поверхность, production-запросом не считаются:
    правило, покрываемое только assert-ом, всё ещё требует легализации.
    """
    queried: set[tuple[str, str]] = set()
    dispatched: set[str] = set()
    known: set[str] = set()
    for line in text.splitlines():
        if not line.lstrip().startswith("assert"):
            for match in CALL_RE.finditer(line):
                queried.add((match.group(1), match.group(2)))
            for match in ADMIT_RE.finditer(line):
                queried.add((match.group(1), match.group(2)))
        arm = ARM_RE.match(line)
        if arm:
            dispatched.add(arm.group(1))
    block = KNOWN_RE.search(text)
    if block:
        known = set(re.findall(r'"(\w+)"', block.group(1)))
    return queried, dispatched, known


def load_manifest(path: Path) -> tuple[set[tuple[str, str]], list[str]]:
    """Строки манифеста -> ({(kind, key), …}, проблемы парсинга)."""
    entries: set[tuple[str, str]] = set()
    problems: list[str] = []
    name = path.name
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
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


def live_findings(policy: dict, registry: dict, loopmod_text: str) -> set[tuple[str, str]]:
    """Живые находки согласованности: {(kind, key), …}."""
    rules = policy.get("rules") or []
    delegation = policy.get("delegation") or []
    queried, dispatched, known = scan_loopmod(loopmod_text)
    registry_tools = set((registry.get("tools") or {}).keys())
    policy_tools = {str(rule.get("tool")) for rule in rules}
    subjects = {str(rule.get("subject")) for rule in rules}
    findings: set[tuple[str, str]] = set()
    for rule in rules:
        pair = (rule.get("tool"), rule.get("action"))
        if pair not in queried:
            findings.add(("rule_not_queried", str(rule.get("id") or "?")))
    for tool in sorted(policy_tools | dispatched):
        if tool in known and tool not in registry_tools:
            findings.add(("tool_outside_registry", tool))
    for tool in sorted(registry_tools):
        if tool not in policy_tools:
            findings.add(("registry_tool_uncovered", tool))
    for tool in sorted(known):
        if tool not in dispatched:
            findings.add(("tool_not_dispatched", tool))
    for tool in sorted(policy_tools):
        if tool not in known and tool not in dispatched:
            findings.add(("rule_tool_unknown", tool))
    for edge in delegation:
        for endpoint in (edge.get("from"), edge.get("to")):
            if endpoint not in subjects:
                findings.add(("delegation_unknown", str(endpoint)))
    return findings


def audit(root: Path, manifest_rel: str = MANIFEST_REL) -> tuple[list[str], dict]:
    """Проблемы соответствия манифеста живым находкам + отчёт со счётчиками."""
    root = Path(root).resolve()
    stats: dict = {"rules": 0, "queried_pairs": 0, "findings": 0, "entries": 0}
    problems: list[str] = []
    for rel in (POLICY_REL, REGISTRY_REL, LOOPMOD_REL):
        if not (root / rel).exists():
            problems.append(f"{rel}: источник отсутствует — прибор не может судить (fail-closed)")
    manifest_path = root / manifest_rel
    if not manifest_path.exists():
        problems.append(f"{manifest_rel}: нет манифеста легализаций — "
                        f"асимметрии политики не учтены (fail-closed)")
        return problems, stats
    if problems:
        return problems, stats
    try:
        policy = json.loads((root / POLICY_REL).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return ([f"{POLICY_REL}: политика не читается: {type(exc).__name__}: {exc}"], stats)
    try:
        registry = json.loads((root / REGISTRY_REL).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return ([f"{REGISTRY_REL}: реестр не читается: {type(exc).__name__}: {exc}"], stats)
    try:
        loopmod_text = (root / LOOPMOD_REL).read_text(encoding="utf-8")
    except OSError as exc:
        return ([f"{LOOPMOD_REL}: исходник рантайма не читается: {exc}"], stats)
    rules = policy.get("rules") or []
    stats["rules"] = len(rules)
    if not rules:
        problems.append(f"{POLICY_REL}: правил 0 — пустая политика не даёт вакуумный PASS")
    findings = live_findings(policy, registry, loopmod_text)
    stats["queried_pairs"] = len(scan_loopmod(loopmod_text)[0])
    stats["findings"] = len(findings)
    declared, manifest_problems = load_manifest(manifest_path)
    stats["entries"] = len(declared)
    problems += manifest_problems
    for kind, key in sorted(findings - declared):
        problems.append(f"нелегализованная находка: {kind} {key} — "
                        f"асимметрия политики без строки манифеста")
    for kind, key in sorted(declared - findings):
        problems.append(f"устаревшая строка манифеста: {kind} {key} — "
                        f"такой находки на дереве нет")
    return problems, stats


def problems(root: Path, manifest_rel: str = MANIFEST_REL) -> list[str]:
    """Гейт-поверхность: только список проблем (пустой = зелёный)."""
    probs, _stats = audit(root, manifest_rel)
    return probs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="аудит асимметрий политики (E-0115 POLICY-HYGIENE-R1)")
    parser.add_argument("--root", default=".", help="корень дерева (по умолчанию текущий)")
    parser.add_argument("--manifest", default=MANIFEST_REL, help="путь манифеста относительно root")
    args = parser.parse_args(argv)
    try:
        probs, stats = audit(Path(args.root), args.manifest)
    except Exception as exc:  # noqa: BLE001
        print(f"аудит недоступен: {type(exc).__name__}: {exc}")
        print("вердикт: FAIL")
        return 1
    print(f"правил политики: {stats['rules']}")
    print(f"production-пар (tool, action): {stats['queried_pairs']}")
    print(f"находок согласованности: {stats['findings']}")
    print(f"строк манифеста: {stats['entries']}")
    for line in probs:
        print(f"[FAIL] {line}")
    print("вердикт: FAIL" if probs else "вердикт: PASS")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
