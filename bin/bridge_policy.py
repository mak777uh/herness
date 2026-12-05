#!/usr/bin/env python3
"""bridge_policy — учёт копий адреса моста и нелегализованных адресов (E-0117 BRIDGE-POLICY-R1).

Политика сети (lab/tools/policy.json) разрешает ровно один адрес — мост
net:10.0.2.2:8790 (net-allow-bridge, netprobe-allow), но сам адрес
размножен копиями по production-дереву без прибора сверки:
core-rs/src/loopmod.rs (default env-фолбэком net/journal-контуров,
hard-coded tool_netprobe), core-rs/src/main.rs (default хоста),
bin/check_net_policy.py (константа BRIDGE), фикстуры и черновики карточек
(bin/build_registry.py, bin/check_policy_parity.py, bin/contract.py,
bin/make_initramfs.py, bin/policy_diff.py); restrict-гость 10.0.2.15
упомянут в коде, но политикой не разрешён. Recon 05.12 (baseline
87baf40, research/outputs/BRIDGE-POLICY-R1-RED.txt): 11 асимметрий
(8 копий + 3 нелегализованных адреса), учёт 0 («дисциплина вместо
прибора», класс E-0115/E-0116). Прибор превращает слепоту в данные:
каждая находка обязана иметь строку-легализацию {key, kind, reason,
date} в lab/bridge-policy.jsonl; каждая строка обязана соответствовать
живой находке.

Источники (единственные, без второй копии списков):
  - lab/tools/policy.json: net-правила — ресурсы «net:ADDR:PORT»
    (effect allow) дают разрешённые хосты, «net:!ADDR:PORT» подтверждают
    семейство; /24-семейство моста выводится из этих адресов;
  - production-поверхность: файлы .py/.rs под root, исключая .git,
    docs/ (проза), runs/ (untracked данные), research/ (свидетельства
    и зонды), evidence/ (байт-в-байт тела), target/, __pycache__
    (сборки), и сам policy.json (единственная легальная копия адреса);
    строки, содержащие «assert» (py assert / rs assert!), исключены —
    тестовая поверхность; IPv4 вне /24-семейства моста (loopback
    127.0.0.1, внешние адреса) вне домена прибора — их держит
    validate_upstream (core/http_boundary.py) и свои гейты.

Fail-closed в обе стороны: нелегализованная находка, устаревшая/битая/
дублирующая строка, неизвестный kind, отсутствие манифеста или
policy.json, отсутствие net-правил в политике, пустая поверхность —
провал, не вакуумный PASS; счётчики печатаются явно. Прибор судит учёт
копий, не исполнение: поведение сети на прогоне держат гейты политики
(gate_policy_parity, gate_policy_hygiene) и netns-джобы CI.

    python bin/bridge_policy.py                # живое дерево
    python bin/bridge_policy.py --root TMP     # мутанты на копиях

Область прибора (J-01/ADR-0063): domain: git; quantifier: ∀; empty: FAIL
(нет policy.json, нет net-правил или пустая поверхность — провал;
знаменатель печатается явно; множество предметов — вхождения адресов
в git-дереве, политика и поверхность — файлы дерева).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MANIFEST_REL = "lab/bridge-policy.jsonl"
POLICY_REL = "lab/tools/policy.json"
REQUIRED_KEYS = ("key", "kind", "reason", "date")
KINDS = ("address_copy", "address_not_allowed")

PROD_SUFFIXES = (".py", ".rs")
EXCLUDED_DIRS = {".git", "docs", "runs", "research", "evidence",
                 "target", "__pycache__", "trash"}

NET_RES_RE = re.compile(r"^net:(!?)([0-9.]+):(\d+)$")
IPV4_RE = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b")
KEY_SEP = "|"


def load_policy(policy_path: Path) -> tuple[set[str], set[str]]:
    """(разрешённые хосты, все хосты net-правил) из policy.json — единственный источник."""
    data = json.loads(policy_path.read_text(encoding="utf-8", errors="replace"))
    if not isinstance(data, dict) or not isinstance(data.get("rules"), list):
        raise ValueError("policy.json: нет списка rules")
    allowed: set[str] = set()
    seen: set[str] = set()
    for rule in data["rules"]:
        if not isinstance(rule, dict):
            continue
        resource = rule.get("resource")
        if not isinstance(resource, str):
            continue
        match = NET_RES_RE.match(resource)
        if not match:
            continue
        negated, host = match.group(1) == "!", match.group(2)
        seen.add(host)
        if not negated and rule.get("effect") == "allow":
            allowed.add(host)
    return allowed, seen


def families_of(hosts: set[str]) -> set[str]:
    """/24-семейства (первые три октета) net-адресов политики."""
    return {".".join(host.split(".")[:3]) + "." for host in hosts if host.count(".") == 3}


def iter_surface(root: Path):
    """Production-поверхность: .py/.rs вне исключённых каталогов и вне policy.json."""
    root = root.resolve()
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in PROD_SUFFIXES:
            continue
        rel_parts = path.relative_to(root).parts
        if any(part in EXCLUDED_DIRS for part in rel_parts[:-1]):
            continue
        if "/".join(rel_parts) == POLICY_REL:
            continue
        yield path, "/".join(rel_parts)


def scan_findings(root: Path, allowed: set[str],
                  families: set[str]) -> tuple[set[tuple[str, str]], int]:
    """Живые находки: {(kind, «relpath|host»), …} и число просмотренных файлов."""
    findings: set[tuple[str, str]] = set()
    files = 0
    for _path, rel in iter_surface(root):
        files += 1
        text = Path(root, rel).read_text(encoding="utf-8", errors="replace")
        for line in text.splitlines():
            if "assert" in line:
                continue
            for match in IPV4_RE.finditer(line):
                host = match.group(1)
                if not any(host.startswith(fam) for fam in families):
                    continue
                kind = "address_copy" if host in allowed else "address_not_allowed"
                findings.add((kind, f"{rel}{KEY_SEP}{host}"))
    return findings, files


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


def audit(root: Path, manifest_rel: str = MANIFEST_REL) -> tuple[list[str], dict]:
    """Проблемы соответствия манифеста живым находкам + отчёт со счётчиками."""
    root = Path(root).resolve()
    stats: dict = {"allowed_hosts": 0, "policy_hosts": 0, "families": 0,
                   "files": 0, "findings": 0, "entries": 0}
    problems: list[str] = []
    manifest_path = root / manifest_rel
    if not manifest_path.exists():
        problems.append(f"{manifest_rel}: нет манифеста легализаций — "
                        f"копии адреса моста не учтены (fail-closed)")
    if not (root / POLICY_REL).exists():
        problems.append(f"{POLICY_REL}: политика отсутствует — прибор не может "
                        f"вывести семейство и разрешения (fail-closed)")
    if problems:
        return problems, stats
    try:
        allowed, policy_hosts = load_policy(root / POLICY_REL)
    except Exception as exc:  # noqa: BLE001
        problems.append(f"{POLICY_REL}: политика не читается: {type(exc).__name__}: {exc}")
        return problems, stats
    families = families_of(policy_hosts)
    stats["allowed_hosts"] = len(allowed)
    stats["policy_hosts"] = len(policy_hosts)
    stats["families"] = len(families)
    if not policy_hosts or not allowed:
        problems.append(f"{POLICY_REL}: нет разрешённых net-адресов — прибор "
                        f"не может судить (fail-closed)")
        return problems, stats
    findings, files = scan_findings(root, allowed, families)
    stats["files"] = files
    stats["findings"] = len(findings)
    if not files:
        problems.append("production-поверхность пуста (нет .py/.rs вне исключений) — "
                        "прибор не может судить (fail-closed)")
        return problems, stats
    declared, manifest_problems = load_manifest(manifest_path)
    stats["entries"] = len(declared)
    problems += manifest_problems
    for kind, key in sorted(findings - declared):
        problems.append(f"нелегализованная находка: {kind} {key} — "
                        f"копия/адрес моста без строки манифеста")
    for kind, key in sorted(declared - findings):
        problems.append(f"устаревшая строка манифеста: {kind} {key} — "
                        f"такой находки на дереве нет")
    return problems, stats


def problems(root: Path, manifest_rel: str = MANIFEST_REL) -> list[str]:
    """Гейт-поверхность: только список проблем (пустой = зелёный)."""
    probs, _stats = audit(root, manifest_rel)
    return probs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="аудит копий адреса моста и нелегализованных адресов (E-0117 BRIDGE-POLICY-R1)")
    parser.add_argument("--root", default=".", help="корень дерева (по умолчанию текущий)")
    parser.add_argument("--manifest", default=MANIFEST_REL, help="путь манифеста относительно root")
    args = parser.parse_args(argv)
    try:
        probs, stats = audit(Path(args.root), args.manifest)
    except Exception as exc:  # noqa: BLE001
        print(f"аудит недоступен: {type(exc).__name__}: {exc}")
        print("вердикт: FAIL")
        return 1
    print(f"разрешённых net-хостов политики: {stats['allowed_hosts']}")
    print(f"net-хостов в правилах (включая запреты): {stats['policy_hosts']}")
    print(f"/24-семейств моста: {stats['families']}")
    print(f"файлов production-поверхности: {stats['files']}")
    print(f"находок копий/адресов: {stats['findings']}")
    print(f"строк манифеста: {stats['entries']}")
    for line in probs:
        print(f"[FAIL] {line}")
    print("вердикт: FAIL" if probs else "вердикт: PASS")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
