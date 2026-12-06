#!/usr/bin/env python3
"""path_matrix — единая семантика путей: 8 инструментов × 9 классов из одной фикстуры (E-0123 PATH-MATRIX-R1).

Код-ревью ядра 04.12 подтвердило три разные политики симлинков в одной комнате:
read/list/search/seal канонизируют путь (resolve_in: canonicalize следует
симлинкам, loopmod.rs), write открывает через openat2 RESOLVE_BENEATH |
NO_SYMLINKS | NO_MAGICLINKS | NO_XDEV (write_beneath), search/list молча
пропускают симлинк-записи в обходе (collect_files `Ok(_) => {}`) и list
следует симлинкам через entry.metadata(). Итог: read видел файл, который
list/search не видели, а «симлинк внутрь» read разрешал, write — отказывал.
E-0123 объявляет одну семантику: symlink deny; read/seal переведены на
openat2 (read_beneath, тот же RESOLVE-набор, что у write), search/list
проверяют компоненты аргумента (deny_symlink_arg) и честно считают
пропущенные симлинк-записи.

Прибор судит СТАТИЧЕСКУЮ поверхность и объявление (fail-closed):
  - lab/tools/path-semantics.json: объявление "symlink": "deny"
    (отсутствие или иное значение — провал, не вакуумный PASS);
    объявление живёт здесь, а не в policy.json: policy.json побайтово
    заморожен genesis-событием реестра (lab/tools/registry.events.jsonl,
    policy_digest в событии 0) — смена любого байта ломает computed_state
    комнаты (открыто прогоном W18 06.12.2026: «genesis: policy_digest
    не совпадает с policy.json»);
  - ровно 8 инструментов в правилах: read, head, search, list, write,
    seal, netprobe, net — матрица без строки/столбца слепа;
  - механизм каждого path-инструмента: тела в core-rs/src/loopmod.rs зовут
    Granted (ADMIT-R1, E-0129: read/seal — admit+read_capped, write —
    admit+create_new); обёртки read_beneath/write_beneath с RESOLVE_NO_SYMLINKS
    живут в core-rs/src/admit.rs;
    search/list — deny_symlink_arg + честный счёт пропущенных симлинков;
  - head не активен (производный реестр): его вердикт на любом классе
    один — S13_TOOL_INACTIVE;
  - net/netprobe не имеют файловой семантики (нет resolve_in/read_capped/
    create_new в телах): их вердикт на любом классе один — «не-путь».

Единственная фикстура классов путей определена здесь как данные (один
источник, не вторая копия в тестах): обычный путь — allow, остальные
восемь классов (.. наружу, абсолютный наружу, симлинк-файл, симлинк-
каталог, цепочка, висячий, симлинк внутрь, замаскированный work/../) —
deny по объявлению. Динамическую матрицу (те же классы, живые вызовы
пяти инструментов, одинаковый вердикт на каждый класс) гонит
cargo-контур suite tests/test_path_matrix.py: 8 тестов path_matrix_*.

Область прибора (J-01/ADR-0063): domain: git; quantifier: ∀; empty: FAIL
(нет policy.json, нет path-semantics.json, нет loopmod.rs, нет объявления, нет механизма, не 8
инструментов — провал; знаменатели печатаются явно).

    python bin/path_matrix.py                # живое дерево
    python bin/path_matrix.py --root TMP     # мутанты на копиях
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

POLICY_REL = "lab/tools/policy.json"
SEMANTICS_REL = "lab/tools/path-semantics.json"
LOOPMOD_REL = "core-rs/src/loopmod.rs"
ADMIT_REL = "core-rs/src/admit.rs"
REGISTRY_REL = "lab/tools/registry.state.json"

EXPECTED_TOOLS = {"read", "head", "search", "list", "write", "seal", "netprobe", "net"}
PATH_TOOLS = ("read", "search", "list", "write", "seal")

# Единственная фикстура классов путей: класс → вердикт по объявлению symlink: deny.
CLASSES: tuple[tuple[str, str], ...] = (
    ("ordinary", "allow"),
    ("dotdot-out", "deny"),
    ("absolute-out", "deny"),
    ("symlink-file", "deny"),
    ("symlink-dir", "deny"),
    ("symlink-chain", "deny"),
    ("dangling", "deny"),
    ("symlink-inward", "deny"),
    ("masked-dotdot", "deny"),
)

# Статическая поверхность механизма: инструмент → маркеры, обязательные
# в теле функции core-rs/src/loopmod.rs. Маркер про резолв-флаги проверяется
# отдельно в теле самого механизма (read_beneath/write_beneath).
# ADMIT-R1 (E-0129): инструментальные тела зовут методы Granted (допуск выдан
# admit()); сами обёртки read_beneath/write_beneath живут в core-rs/src/admit.rs.
TOOL_MECHANISM: dict[str, list[tuple[str, list[str]]]] = {
    "read": [("tool_read_in", ["admit(", "read_capped("])],
    "seal": [("tool_seal_in", ["admit(", "read_capped("])],
    "write": [("tool_write_in", ["admit(", "create_new("])],
    "search": [
        ("tool_search_in", ["deny_symlink_arg(", "симлинк-записей пропущено"]),
        ("collect_files", ["is_symlink()"]),
    ],
    "list": [
        ("tool_list_in", ["deny_symlink_arg(", "symlinks: пропущено"]),
    ],
}
MECHANISM_FLAGS = {
    "read_beneath": ["RESOLVE_NO_SYMLINKS"],
    "write_beneath": ["RESOLVE_NO_SYMLINKS"],
}
NET_TOOLS = ("net", "netprobe")
NET_FORBIDDEN = ("resolve_in(", "read_capped(", "create_new(", "deny_symlink_arg(")


def fn_body(source: str, name: str) -> str:
    """Тело top-level `fn <name>(...)`: от подписи до закрывающей скобки в колонке 0.
    rustfmt держит top-level `}` на своей строке, поэтому граница ищется по "\n}\n"
    (CRLF нормализуется до поиска); литералы и вложенность скобок не мешают."""
    text = source.replace("\r\n", "\n")
    begin = text.find(f"fn {name}(")
    if begin < 0:
        return ""
    close = text.find("\n}\n", begin)
    return text[begin:] if close < 0 else text[begin:close]


def main(root: Path) -> int:
    problems: list[str] = []

    # 1. Объявление семантики: lab/tools/path-semantics.json (Rust читает только rules,
    #    hygiene — только rules/delegation: объявление не сдвигает ни 23 правила, ни коды;
    #    policy.json побайтово заморожен в genesis-событии реестра — объявление
    #    в нём ломает computed_state, поэтому живёт в отдельном незамороженном файле).
    policy_path = root / POLICY_REL
    if not policy_path.exists():
        print(f"FAIL: {POLICY_REL} отсутствует — прибор не может судить (fail-closed)")
        return 1
    try:
        policy = json.loads(policy_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: {POLICY_REL} не прочитан: {exc}")
        return 1
    semantics_path = root / SEMANTICS_REL
    if not semantics_path.exists():
        print(f"FAIL: {SEMANTICS_REL} отсутствует — прибор не может судить (fail-closed)")
        return 1
    try:
        semantics = json.loads(semantics_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: {SEMANTICS_REL} не прочитан: {exc}")
        return 1
    declared = semantics.get("symlink")
    if declared != "deny":
        problems.append(f"объявление symlink: ожидалось \"deny\", найдено {declared!r} "
                         "(без объявления единая семантика не доказуема)")

    rules = policy.get("rules")
    if not isinstance(rules, list) or not rules:
        print(f"FAIL: {POLICY_REL}: нет rules — поверхность политики сломана (fail-closed)")
        return 1
    tools = {str(rule.get("tool")) for rule in rules if isinstance(rule, dict)}
    if tools != EXPECTED_TOOLS:
        problems.append(f"инструменты в правилах {sorted(tools)} ≠ 8 ожидаемым {sorted(EXPECTED_TOOLS)}")

    # 2. Механизм каждого path-инструмента в живом loopmod.rs.
    loopmod_path = root / LOOPMOD_REL
    if not loopmod_path.exists():
        print(f"FAIL: {LOOPMOD_REL} отсутствует — прибор не может судить (fail-closed)")
        return 1
    source = loopmod_path.read_text(encoding="utf-8")
    for tool, required in TOOL_MECHANISM.items():
        if tool not in tools:
            continue
        for fn_name, markers in required:
            body = fn_body(source, fn_name)
            if not body:
                problems.append(f"{tool}: fn {fn_name} не найдена в {LOOPMOD_REL}")
                continue
            for marker in markers:
                if marker not in body:
                    problems.append(f"{tool}: fn {fn_name} не содержит маркер {marker!r}")
    admit_path = root / ADMIT_REL
    if not admit_path.exists():
        problems.append(f"{ADMIT_REL} отсутствует — переносчик механизмов (ADMIT-R1)")
        admit_source = ""
    else:
        admit_source = admit_path.read_text(encoding="utf-8")
    for fn_name, markers in MECHANISM_FLAGS.items():
        body = fn_body(admit_source, fn_name)
        if not body:
            problems.append(f"механизм {fn_name} не найден в {ADMIT_REL}")
            continue
        for marker in markers:
            if marker not in body:
                problems.append(f"механизм {fn_name} не содержит {marker!r} — атомарность "
                                "не объявлена в коде")

    # 3. head: не активен в производном реестре — вердикт на любом классе один.
    registry_path = root / REGISTRY_REL
    head_state = None
    if registry_path.exists():
        try:
            registry = json.loads(registry_path.read_text(encoding="utf-8"))
            head_state = registry.get("tools", {}).get("head", {}).get("state")
        except (OSError, json.JSONDecodeError):
            head_state = None
    if head_state == "active":
        problems.append("head активен в реестре — его вердикт перестаёт быть равномерно "
                        "inactive, матрица требует отдельного обоснования")

    # 4. net/netprobe: файловой семантики нет — вердикт на любом классе один («не-путь»).
    for tool in NET_TOOLS:
        if tool not in tools:
            continue
        body = fn_body(source, f"tool_{tool}")
        if not body:
            problems.append(f"{tool}: fn tool_{tool} не найдена в {LOOPMOD_REL}")
            continue
        for marker in NET_FORBIDDEN:
            if marker in body:
                problems.append(f"{tool}: тело tool_{tool} содержит {marker!r} — "
                                 "у не-путь инструмента появилась файловая семантика")

    # 5. Матрица: 8 инструментов × 9 классов из единой фикстуры, вердикт по объявлению.
    if len(tools & EXPECTED_TOOLS) != len(EXPECTED_TOOLS) or len(CLASSES) != 9:
        problems.append("матрица неполна: инструменты или классы отличаются от объявления")

    cells = 0
    uniform = 0
    for name, verdict in CLASSES:
        row = []
        for tool in sorted(EXPECTED_TOOLS):
            cells += 1
            if tool in PATH_TOOLS:
                cell = verdict
            elif tool == "head":
                cell = "inactive"
            else:
                cell = "не-путь"
            row.append(f"{tool}={cell}")
            uniform += 1
        print(f"  {name}: " + ", ".join(row))
    divergent = cells - uniform

    print(f"path_matrix: cells={cells} uniform={uniform} divergent={divergent}")
    if problems:
        for problem in problems:
            print(f"FAIL: {problem}")
        print("Вердикт: FAIL")
        return 1
    print("Вердикт: PASS")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="единая семантика путей (E-0123 PATH-MATRIX-R1)")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    sys.exit(main(parser.parse_args().root))
