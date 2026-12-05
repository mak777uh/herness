#!/usr/bin/env python3
"""allowlist_audit — учёт слепой зоны секретов (E-0104 ALLOWLIST-AUTOMATION-R1).

T-034 граница №1: allowlist gate_secrets (J-05b) гасит совпадения секрет-паттернов
в tests/, lab/fixtures/ и hn-корпусе безусловно — реальный секрет в слепом
квадранте невидим, «закрыт дисциплиной, не прибором». RED 05.12 (baseline
2e56ac4): bare-токен gh_token-класса в tests/ даёт 0 проблем, тот же токен в
docs/ — пойман. Прибор превращает дисциплину в данные: каждое подавленное
совпадение (path, pattern_id) обязано иметь строку-легализацию в
lab/secrets-allowlist.jsonl (поля path, pattern_id, reason, date); каждая строка
обязана соответствовать живому подавленному совпадению.

Fail-closed в обе стороны: нелегализованное подавление, устаревшая строка,
битая/дублирующая строка, неизвестный pattern_id, внезонный path, отсутствие
манифеста — провал. Зоны и паттерны берутся из живого bin/hs.py (SECRET_ALLOWLIST,
SECRET_PATTERNS, _allowlisted) — единственный источник истины, не вторая копия.

    python bin/allowlist_audit.py                          # живое дерево
    python bin/allowlist_audit.py --root TMP --hs HS       # мутанты на копиях

Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: N/A
(нет подавленных совпадений и пустой манифест → печатается явно как 0/0, N/A).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

MANIFEST_REL = "lab/secrets-allowlist.jsonl"
REQUIRED_KEYS = ("path", "pattern_id", "reason", "date")


def load_hs(hs_path: Path):
    """Загрузить bin/hs.py по явному пути (тот же паттерн, что instrument_domains.load_hs)."""
    hs_path = Path(hs_path).resolve()
    if not hs_path.exists():
        raise FileNotFoundError(f"нет {hs_path}")
    spec = importlib.util.spec_from_file_location("hs_allowlist_audit", hs_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("hs_allowlist_audit", module)
    spec.loader.exec_module(module)
    return module


def live_suppressions(hs, root: Path) -> dict[tuple[str, str], int]:
    """Живые подавленные совпадения: (rel, pattern_id) -> число матчей в файле.

    Совпадение считается подавленным тем же правилом, что в gate_secrets:
    SECRET_PATTERNS совпал И _allowlisted(rel, pattern_id) истинен. Совпадения
    вне зон (не подавленные) — не предмет прибора: их ловит сам gate_secrets.
    """
    root = Path(root).resolve()
    counts: dict[tuple[str, str], int] = {}
    for path in hs.iter_files(root):
        rel = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for pattern_id, pattern in hs.SECRET_PATTERNS.items():
            n = len(pattern.findall(text))
            if n and hs._allowlisted(rel, pattern_id):
                key = (rel, pattern_id)
                counts[key] = counts.get(key, 0) + n
    return counts


def load_manifest(path: Path) -> tuple[list[tuple[str, str]], list[str]]:
    """Строки манифеста -> ([(path, pattern_id), ...], проблемы парсинга)."""
    entries: list[tuple[str, str]] = []
    problems: list[str] = []
    seen: set[tuple[str, str]] = set()
    name = path.name
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            problems.append(f"{name}:{lineno}: битая строка манифеста: {exc.msg}")
            continue
        if not isinstance(obj, dict) or any(k not in obj or not str(obj[k]).strip() for k in REQUIRED_KEYS):
            problems.append(f"{name}:{lineno}: строка без обязательных непустых полей {REQUIRED_KEYS}")
            continue
        key = (obj["path"], obj["pattern_id"])
        if key in seen:
            problems.append(f"{name}:{lineno}: дублирующая строка ({obj['path']}, {obj['pattern_id']})")
            continue
        seen.add(key)
        entries.append(key)
    return entries, problems


def audit(root: Path, manifest_rel: str = MANIFEST_REL,
          hs_path: Path | None = None) -> tuple[list[str], dict]:
    """Проблемы соответствия манифеста живым подавлениям + отчёт со счётчиками."""
    root = Path(root).resolve()
    hs = load_hs(hs_path or (root / "bin" / "hs.py"))
    manifest_path = root / manifest_rel
    stats: dict = {"pairs": 0, "matches": 0, "entries": 0}
    if not manifest_path.exists():
        return ([f"{manifest_rel}: нет манифеста легализаций — "
                 f"подавленные совпадения не учтены (fail-closed)"], stats)
    declared, problems = load_manifest(manifest_path)
    stats["entries"] = len(declared)
    prefixes = {prefix for prefix, _pid in hs.SECRET_ALLOWLIST}
    for rel, pattern_id in declared:
        if pattern_id not in hs.SECRET_PATTERNS:
            problems.append(f"{manifest_rel}: неизвестный pattern_id {pattern_id} ({rel})")
        if not any(rel.startswith(prefix) for prefix in prefixes):
            problems.append(f"{manifest_rel}: внезонная строка {rel} — файл вне allowlist-зон, "
                            f"совпадение там не подавляется")
    live = live_suppressions(hs, root)
    stats["pairs"] = len(live)
    stats["matches"] = sum(live.values())
    for rel, pattern_id in sorted(set(live) - set(declared)):
        problems.append(f"нелегализованное подавление: {rel} ({pattern_id}) — "
                        f"совпадение в allowlist-зоне без строки манифеста")
    for rel, pattern_id in sorted(set(declared) - set(live)):
        problems.append(f"устаревшая строка манифеста: {rel} ({pattern_id}) — "
                        f"подавленного совпадения на дереве нет")
    return problems, stats


def problems(root: Path, manifest_rel: str = MANIFEST_REL) -> list[str]:
    """Гейт-поверхность: только список проблем (пустой = зелёный)."""
    probs, _stats = audit(root, manifest_rel)
    return probs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="аудит allowlist-легализаций секретов (E-0104)")
    parser.add_argument("--root", default=".", help="корень дерева (по умолчанию текущий)")
    parser.add_argument("--hs", default=None, help="путь к bin/hs.py (по умолчанию <root>/bin/hs.py)")
    parser.add_argument("--manifest", default=MANIFEST_REL, help="путь манифеста относительно root")
    args = parser.parse_args(argv)
    hs_path = Path(args.hs).resolve() if args.hs else None
    try:
        probs, stats = audit(Path(args.root), args.manifest, hs_path)
    except Exception as exc:  # noqa: BLE001
        print(f"аудит недоступен: {type(exc).__name__}: {exc}")
        print("вердикт: FAIL")
        return 1
    print(f"подавленных совпадений: {stats['pairs']} пар ({stats['matches']} матчей)")
    print(f"строк манифеста: {stats['entries']}")
    for line in probs:
        print(f"[FAIL] {line}")
    print("вердикт: FAIL" if probs else "вердикт: PASS")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
