#!/usr/bin/env python3
"""rule_genesis — учёт генезиса правил политики и кодов отказа (E-0119 RULE-GENESIS-R1).

Спека (TASKS.md п.12): каждое правило и каждый код отказа обязан иметь
размеченный генезис — реактивное («стена из страха»: исток трассируется
к конкретной F-XXXX корпуса отказов lab/failures) или конструктивное
(«граница из понимания»: выведено из объявленной функции ячейки).
Recon 05.12 (baseline 02a02bc): 23 правила policy.json + 12 кодов
отказа core-rs = 35 субъектов, разметка 0 (класс E-0115 —
«дисциплина вместо прибора»). Прибор превращает слепоту в данные:
каждый субъект обязан иметь строку {key, subject, genesis, origin,
reason, date} в lab/rule-genesis.jsonl; каждая строка обязана
соответствовать живому субъекту; классификация обязана быть
непротиворечивой (реактивный исток — живой F-случай; конструктивный
исток — НЕ F-случай).

Источники (единственные, без второй копии списков):
  - lab/tools/policy.json: правила (fail: нет файла, битый JSON,
    нет rules, 0 правил);
  - core-rs/src/*.rs: коды отказа, сырой регэксп
    \\b[SKW]\\d{1,2}_[A-Z][A-Z_]+\\b — коды живут в строковых
    литералах (format!/map_err), поэтому ищутся в сырых строках;
  - bin/write_closure.py: конвенции тест-регионов — TEST_MARKER_RE,
    _strip_literals, _brace_delta, _literal_span (импорт модуля,
    отсутствие файла — провал, без второй копии регэкспов);
  - lab/failures/F-*.md: корпус отказов — валидация реактивных
    истоков (файл существует + строка «id: <origin>»);
  - lab/rule-genesis.jsonl: манифест генезиса.

Тест-регионы (#[cfg(test)] и mod tests — обе конвенции дерева,
head.rs держит mod tests без атрибута) исключаются: код в тесте —
не живой отказ комнаты. Автомат вырезания литералов/комментариев
заимствуется из write_closure (E-0118, инциденты GREEN цикла 15),
но с сохранением переводов строк — вырезанный спан заменяется
пробелами, кроме \\n: пары (сырая, чистая) строк выровнены по
индексу, состояние тест-региона считается по чистым строкам,
коды ищутся в сырых.

Fail-closed в обе стороны: нелегализованный субъект,
устаревшая/битая/дублирующая строка, неизвестный subject/genesis,
реактивный исток без живого F-случая, конструктивный с F-origin,
отсутствие манифеста, policy.json, core-rs/src, write_closure,
0 правил или 0 кодов на всей поверхности — провал, не вакуумный
PASS; счётчики и доли печатаются явно. Прибор судит разметку
генезиса в git-дереве, не runtime: метрики живых срабатываний
(«мёртвая толщина», «живой отказ») требуют трекнутого корпуса
прогонов runs/**, который в git-дерево не входит — открытый
вопрос владельцу (ГРАНИЦА).

    python bin/rule_genesis.py                # живое дерево
    python bin/rule_genesis.py --root TMP     # мутанты на копиях

Область прибора (J-01/ADR-0063): domain: git; quantifier: ∀; empty: FAIL
(нет policy.json, нет core-rs/src, нет write_closure, 0 правил или
0 кодов — провал; знаменатели печатаются явно).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

POLICY_REL = "lab/tools/policy.json"
CORE_REL = "core-rs/src"
FAILURES_REL = "lab/failures"
MANIFEST_REL = "lab/rule-genesis.jsonl"
CONV_REL = "bin/write_closure.py"

CODE_RE = re.compile(r"\b[SKW]\d{1,2}_[A-Z][A-Z_]+\b")
F_ID_RE = re.compile(r"^F-\d{4}$")
SUBJECTS = ("rule", "code")
GENESES = ("reactive", "constructive")
REQUIRED_KEYS = ("key", "subject", "genesis", "origin", "reason", "date")


def load_conventions(root: Path):
    """Конвенции тест-регионов из bin/write_closure.py — единственный источник."""
    src = root / CONV_REL
    if not src.exists():
        raise FileNotFoundError(f"{CONV_REL}: источник конвенций тест-регионов отсутствует (fail-closed)")
    spec = importlib.util.spec_from_file_location("rg_wc_conv", src)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"{CONV_REL}: модуль не загружается")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for name in ("TEST_MARKER_RE", "_brace_delta", "_literal_span"):
        if not hasattr(mod, name):
            raise AttributeError(f"{CONV_REL} не экспортирует {name} — конвенции не читаются")
    return mod


def _clean_keep_lines(text: str, conv) -> str:
    """Код без литералов/комментариев, переводы строк сохранены.

    Отличие от write_closure._strip_literals: вырезанный спан
    заменяется пробелами, кроме \\n внутри спана, — чистый текст имеет
    то же число строк, что и сырой, и строки выровнены по индексу
    (автомат _literal_span заимствуется, без второй копии).
    """
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            j = text.find("\n", i)
            if j == -1:
                break
            out.append("\n")
            i = j + 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "*":
            j = text.find("*/", i + 2)
            end = n if j == -1 else j + 2
            out.append("".join(ch if ch == "\n" else " " for ch in text[i:end]))
            i = end
            continue
        prev = text[i - 1] if i else ""
        if not (prev.isalnum() or prev == "_"):
            end = conv._literal_span(text, i)
            if end is not None:
                out.append("".join(ch if ch == "\n" else " " for ch in text[i:end]))
                i = end
                continue
        out.append(c)
        i += 1
    return "".join(out)


def load_rules(root: Path) -> set[str]:
    """Живые правила политики: id из lab/tools/policy.json."""
    path = root / POLICY_REL
    if not path.exists():
        raise FileNotFoundError(f"{POLICY_REL}: политика отсутствует — прибор не может судить (fail-closed)")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{POLICY_REL}: битый JSON: {exc.msg}") from exc
    rules = data.get("rules") if isinstance(data, dict) else None
    if not isinstance(rules, list) or not rules:
        raise ValueError(f"{POLICY_REL}: нет rules или 0 правил — поверхность правил сломана (fail-closed)")
    ids: set[str] = set()
    for rule in rules:
        rid = rule.get("id") if isinstance(rule, dict) else None
        if not isinstance(rid, str) or not rid.strip():
            raise ValueError(f"{POLICY_REL}: правило без id — поверхность правил сломана (fail-closed)")
        ids.add(rid)
    return ids


def scan_codes(root: Path, conv) -> tuple[set[str], dict]:
    """Живые коды отказа: сырой регэксп вне тест-регионов + счётчики."""
    src_dir = root / CORE_REL
    if not src_dir.is_dir() or not list(src_dir.rglob("*.rs")):
        raise FileNotFoundError(f"{CORE_REL}: исходники комнаты отсутствуют — прибор не может судить (fail-closed)")
    codes: set[str] = set()
    stats: dict = {"files": 0, "code_lines": 0, "excluded_test": 0, "test_regions": 0}
    for path in sorted(src_dir.rglob("*.rs")):
        stats["files"] += 1
        raw_lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        clean_lines = _clean_keep_lines("\n".join(raw_lines), conv).splitlines()
        # _clean_keep_lines сохраняет переводы строк: выравнивание по индексу
        in_test = False
        test_depth = 0
        test_pending = False
        for raw, clean in zip(raw_lines, clean_lines):
            if in_test:
                stats["excluded_test"] += 1
                test_depth += conv._brace_delta(clean)
                if test_depth > 0:
                    continue
                in_test = False
                continue
            if test_pending:
                if "{" in clean:
                    stats["test_regions"] += 1
                    in_test = True
                    test_depth = conv._brace_delta(clean)
                    test_pending = False
                    if test_depth > 0:
                        continue
                    in_test = False
                elif conv.TEST_MARKER_RE.search(clean):
                    continue  # последовательные атрибуты
                else:
                    test_pending = False
            if conv.TEST_MARKER_RE.search(clean):
                test_pending = True
                continue
            found = CODE_RE.findall(raw)
            if found:
                stats["code_lines"] += 1
                codes.update(found)
    return codes, stats


def failure_alive(root: Path, fid: str) -> bool:
    """Живой F-случай: файл lab/failures/<fid>.md со строкой «id: <fid>»."""
    path = root / FAILURES_REL / f"{fid}.md"
    if not path.exists():
        return False
    return f"id: {fid}" in path.read_text(encoding="utf-8", errors="replace")


def load_manifest(path: Path, root: Path) -> tuple[set[tuple[str, str]], dict, list[str]]:
    """Строки манифеста -> ({(subject, key)}, генезис-карта, проблемы)."""
    entries: set[tuple[str, str]] = set()
    genesis_map: dict[tuple[str, str], str] = {}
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
        if obj["subject"] not in SUBJECTS:
            problems.append(f"{name}:{lineno}: неизвестный subject {obj['subject']!r} (ожидаются {SUBJECTS})")
            continue
        if obj["genesis"] not in GENESES:
            problems.append(f"{name}:{lineno}: неизвестный genesis {obj['genesis']!r} (ожидаются {GENESES})")
            continue
        key = (obj["subject"], obj["key"])
        if key in entries:
            problems.append(f"{name}:{lineno}: дублирующая строка ({obj['subject']}, {obj['key']})")
            continue
        origin = str(obj["origin"]).strip()
        if obj["genesis"] == "reactive":
            if not F_ID_RE.match(origin):
                problems.append(f"{name}:{lineno}: реактивный исток без живого F-случая: "
                                f"{origin!r} не матчит ^F-\\d{{4}}$")
                continue
            if not failure_alive(root, origin):
                problems.append(f"{name}:{lineno}: реактивный исток без живого F-случая: "
                                f"{FAILURES_REL}/{origin}.md отсутствует или без строки «id: {origin}»")
                continue
        else:  # constructive
            if F_ID_RE.match(origin):
                problems.append(f"{name}:{lineno}: конструктивное с F-origin: {origin!r} — "
                                f"исток-F-случай требует genesis reactive (непротиворечивость)")
                continue
        entries.add(key)
        genesis_map[key] = obj["genesis"]
    return entries, genesis_map, problems


def audit(root: Path, manifest_rel: str = MANIFEST_REL) -> tuple[list[str], dict]:
    """Проблемы соответствия манифеста поверхностям + отчёт со счётчиками."""
    root = Path(root).resolve()
    stats: dict = {"rules": 0, "codes": 0, "files": 0, "code_lines": 0,
                   "excluded_test": 0, "test_regions": 0, "entries": 0,
                   "rules_reactive": 0, "codes_reactive": 0}
    problems: list[str] = []
    manifest_path = root / manifest_rel
    if not manifest_path.exists():
        problems.append(f"{manifest_rel}: нет манифеста генезиса — правила и коды отказа не учтены (fail-closed)")
    if not (root / CONV_REL).exists():
        problems.append(f"{CONV_REL}: источник конвенций тест-регионов отсутствует (fail-closed)")
    if problems:
        return problems, stats
    try:
        conv = load_conventions(root)
        rules = load_rules(root)
        codes, scan_stats = scan_codes(root, conv)
    except Exception as exc:  # noqa: BLE001
        problems.append(f"поверхности не читаются: {type(exc).__name__}: {exc}")
        return problems, stats
    stats.update(scan_stats)
    stats["rules"] = len(rules)
    stats["codes"] = len(codes)
    if not rules:
        problems.append(f"{POLICY_REL}: 0 правил — поверхность правил сломана (fail-closed)")
    if not codes:
        problems.append(f"{CORE_REL}: 0 кодов отказа на всей поверхности — определение сломано (fail-closed)")
        return problems, stats
    declared, genesis_map, manifest_problems = load_manifest(manifest_path, root)
    stats["entries"] = len(declared)
    problems += manifest_problems
    findings = {("rule", rid) for rid in rules} | {("code", code) for code in codes}
    for subject, key in sorted(findings - declared):
        problems.append(f"нелегализованный субъект: {subject} {key} — "
                        f"{'правило' if subject == 'rule' else 'код отказа'} без строки манифеста")
    for subject, key in sorted(declared - findings):
        problems.append(f"устаревшая строка манифеста: {subject} {key} — "
                        f"такого субъекта на дереве нет")
    stats["rules_reactive"] = sum(1 for (s, _), g in genesis_map.items()
                                  if s == "rule" and g == "reactive")
    stats["codes_reactive"] = sum(1 for (s, _), g in genesis_map.items()
                                  if s == "code" and g == "reactive")
    return problems, stats


def problems(root: Path, manifest_rel: str = MANIFEST_REL) -> list[str]:
    """Гейт-поверхность: только список проблем (пустой = зелёный)."""
    probs, _stats = audit(root, manifest_rel)
    return probs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="аудит генезиса правил и кодов отказа (E-0119 RULE-GENESIS-R1)")
    parser.add_argument("--root", default=".", help="корень дерева (по умолчанию текущий)")
    parser.add_argument("--manifest", default=MANIFEST_REL,
                        help="путь манифеста относительно root")
    args = parser.parse_args(argv)
    try:
        probs, stats = audit(Path(args.root), args.manifest)
    except Exception as exc:  # noqa: BLE001
        print(f"аудит недоступен: {type(exc).__name__}: {exc}")
        return 2
    rules_c = stats["rules"] - stats["rules_reactive"]
    codes_c = stats["codes"] - stats["codes_reactive"]
    print(f"правил: {stats['rules']} (реактивных {stats['rules_reactive']}, "
          f"конструктивных {rules_c}, доля реактивных "
          f"{stats['rules_reactive'] / stats['rules']:.2f})" if stats["rules"] else "правил: 0")
    print(f"кодов отказа: {stats['codes']} (реактивных {stats['codes_reactive']}, "
          f"конструктивных {codes_c}, доля реактивных "
          f"{stats['codes_reactive'] / stats['codes']:.2f})" if stats["codes"] else "кодов отказа: 0")
    print(f"файлов core-rs: {stats['files']}, строк с кодами: {stats['code_lines']}, "
          f"строк в тест-регионах: {stats['excluded_test']}, тест-регионов: {stats['test_regions']}")
    print(f"строк манифеста: {stats['entries']}")
    if probs:
        for line in probs:
            print(f"[FAIL] {line}")
        print(f"Вердикт: FAIL ({len(probs)} проблем)")
        return 1
    print("Вердикт: PASS — генезис каждого правила и каждого кода отказа учтён")
    return 0


if __name__ == "__main__":
    sys.exit(main())
