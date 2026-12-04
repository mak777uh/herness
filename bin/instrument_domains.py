#!/usr/bin/env python3
"""Матрица областей приборов (J-01 INSTRUMENT-DOMAIN-MATRIX-R1, ADR-0063).

Класс дефекта «область прибора ≠ область предмета» (cross-audit 04.12.2026): прибор,
перечисляющий собственные следы, получает неподвижную точку «пустая область → вакуумный
зелёный». Лечение: каждый гейт обязан объявить в docstring три поля —

    domain: git|fs|registry|self-traces   (откуда берётся множество предметов)
    quantifier: ∀|∃                        (квантор проверки)
    empty: N/A|FAIL                        (поведение на пустой области; PASS запрещён)

Знаменатель матрицы — список гейтов из gate_circuits() самого bin/hs.py (источник
предмета — код контуров, а не следы этого парсера). Дрейф между закоммиченной
матрицей research/instrument-domains.json и живым пересчётом красит проверку
(тот же паттерн, что gate_coverage).
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import inspect
import json
import re
import sys
import unicodedata
from pathlib import Path

DOMAINS = ("git", "fs", "registry", "self-traces")
QUANTIFIERS = ("∀", "∃")
EMPTY_VALUES = ("N/A", "FAIL")
# empty: PASS запрещён классом дефекта: пустая область не имеет права быть успехом.
FORBIDDEN_EMPTY = ("PASS",)

DOMAIN_RE = re.compile(r"domain:\s*\*?\*?(git|fs|registry|self-traces)\b")
QUANT_RE = re.compile(r"quantifier:\s*(∀|∃)")
EMPTY_RE = re.compile(r"empty:\s*(N/A|FAIL|PASS)\b")

MATRIX_REL = "research/instrument-domains.json"
METHODS_REL = "docs/VERIFICATION-METHODS.md"
MARK_BEGIN = "<!-- instrument-domains:begin (генерируется bin/instrument_domains.py --write) -->"
MARK_END = "<!-- instrument-domains:end -->"


def parse_docstring(text: str) -> dict:
    """Извлечь три поля из докстринга; отсутствие поля — пустая строка."""
    return {
        "domain": (DOMAIN_RE.search(text) or [None, ""])[1],
        "quantifier": (QUANT_RE.search(text) or [None, ""])[1],
        "empty": (EMPTY_RE.search(text) or [None, ""])[1],
    }


def load_hs(root: Path):
    """Загрузить bin/hs.py именно из root (тот же паттерн, что load_gate_module в hs.py)."""
    path = (root / "bin" / "hs.py").resolve()
    if not path.exists():
        raise FileNotFoundError(f"нет {path}")
    spec = importlib.util.spec_from_file_location("hs_domains_probe", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("hs_domains_probe", module)
    spec.loader.exec_module(module)
    return module


def circuit_gates(root: Path) -> list[dict]:
    """[(имя, функция, контур)] из gate_circuits(): знаменатель — код контуров."""
    hs = load_hs(root)
    circuit_a, circuit_b = hs.gate_circuits()
    entries = [{"name": name, "fn": fn, "circuit": "A"} for name, fn in circuit_a]
    entries += [{"name": name, "fn": fn, "circuit": "B"} for name, fn in circuit_b]
    return entries


def collect(root: Path) -> tuple[list[dict], list[str]]:
    """Живой пересчёт матрицы + проблемы (не объявлено / неверный словарь / empty:PASS)."""
    entries, problems = [], []
    for item in circuit_gates(root):
        name, fn, circuit = item["name"], item["fn"], item["circuit"]
        doc = inspect.getdoc(fn) or ""
        fields = parse_docstring(doc)
        row = {"name": name, "circuit": circuit, **fields}
        entries.append(row)
        for key, vocab in (("domain", DOMAINS), ("quantifier", QUANTIFIERS), ("empty", EMPTY_VALUES)):
            if not fields[key]:
                problems.append(f"гейт «{name}» ({circuit}): не объявлено {key}:")
            elif fields[key] not in vocab:
                problems.append(f"гейт «{name}» ({circuit}): {key}: {fields[key]} вне словаря {vocab}")
        if fields["empty"] in FORBIDDEN_EMPTY:
            problems.append(f"гейт «{name}» ({circuit}): empty: PASS запрещён (пустая область — не успех)")
    names = [row["name"] for row in entries]
    for dup in sorted({n for n in names if names.count(n) > 1}):
        problems.append(f"гейт «{dup}» встречается в контурах более одного раза")
    return entries, problems


def drift_problems(root: Path, entries: list[dict]) -> list[str]:
    """Матрица в research/ обязана совпадать с живым пересчётом (если она уже писалась)."""
    matrix_path = root / MATRIX_REL
    if not matrix_path.exists():
        return []
    try:
        committed = json.loads(matrix_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [f"{MATRIX_REL} не читается: {type(exc).__name__}: {exc}"]
    committed_rows = committed.get("gates", [])
    by_name = {row.get("name"): row for row in committed_rows}
    problems = []
    for row in entries:
        old = by_name.get(row["name"])
        if old is None:
            problems.append(f"{MATRIX_REL}: нет гейта «{row['name']}» — матрица устарела")
            continue
        for key in ("domain", "quantifier", "empty", "circuit"):
            if old.get(key) != row[key]:
                problems.append(
                    f"{MATRIX_REL}: гейт «{row['name']}»: {key} {old.get(key)!r} != живой пересчёт {row[key]!r}")
    extra = set(by_name) - {row["name"] for row in entries}
    for name in sorted(extra):
        problems.append(f"{MATRIX_REL}: лишний гейт «{name}» — в контурах его нет")
    return problems


def problems(root: Path) -> list[str]:
    entries, found = collect(root)
    return found + drift_problems(root, entries)


def build_table(entries: list[dict]) -> str:
    header = (
        "\n## Области приборов (J-01 INSTRUMENT-DOMAIN-MATRIX-R1, ADR-0063)\n\n"
        "Каждый гейт объявляет: `domain:` (откуда множество предметов: git/fs/registry/self-traces),\n"
        "`quantifier:` (∀/∃), `empty:` (N/A/FAIL; PASS запрещён). Знаменатель — gate_circuits() в\n"
        "bin/hs.py. Машиночитаемая матрица: research/instrument-domains.json. Гейт «области\n"
        "приборов» красит дрейф матрицы относительно живого пересчёта.\n\n"
        "| Гейт | Контур | domain | quantifier | empty |\n|---|---|---|---|---|\n"
    )
    rows = "".join(
        f"| {row['name']} | {row['circuit']} | {row['domain'] or '—'} | "
        f"{row['quantifier'] or '—'} | {row['empty'] or '—'} |\n"
        for row in entries
    )
    return header + rows + "\n"


def write_matrix(root: Path) -> int:
    entries, found = collect(root)
    if found:
        print("матрица не пишется: живой пересчёт не зелёный:")
        for p in found:
            print(f"   - {p}")
        return 1
    matrix = {
        "generated_by": "bin/instrument_domains.py",
        "experiment": "E-0105",
        "note": "области/кванторы/empty-семантика всех гейтов; знаменатель — gate_circuits()",
        "gates": entries,
    }
    matrix_path = root / MATRIX_REL
    matrix_path.parent.mkdir(parents=True, exist_ok=True)
    matrix_path.write_text(json.dumps(matrix, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"пись: {MATRIX_REL} ({len(entries)} гейтов)")

    methods_path = root / METHODS_REL
    text = methods_path.read_text(encoding="utf-8")
    block = f"{MARK_BEGIN}\n{build_table(entries).rstrip()}\n{MARK_END}"
    pattern = re.compile(re.escape(MARK_BEGIN) + r".*?" + re.escape(MARK_END), re.DOTALL)
    if pattern.search(text):
        text = pattern.sub(block.replace("\\", "\\\\"), text)
        action = "обновлён"
    else:
        text = text.rstrip("\n") + "\n\n" + block + "\n"
        action = "добавлен"
    methods_path.write_text(text, encoding="utf-8")
    print(f"{action}: секция в {METHODS_REL}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Матрица областей приборов (J-01)")
    parser.add_argument("--root", default=".", help="корень проверяемого дерева")
    parser.add_argument("--check", action="store_true", help="живой пересчёт + дрейф; rc=1 при проблемах")
    parser.add_argument("--write", action="store_true", help="писать матрицу и таблицу (только на зелёном)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    if args.write:
        return write_matrix(root)
    found = problems(root)
    entries, _ = collect(root)
    declared = sum(1 for row in entries if row["domain"] and row["quantifier"] and row["empty"])
    print(f"гейтов: {len(entries)}; объявлено полностью: {declared}/{len(entries)}; проблем: {len(found)}")
    for p in found[:40]:
        print(f"   - {p}")
    return 0 if not found else 1


if __name__ == "__main__":
    sys.exit(main())
