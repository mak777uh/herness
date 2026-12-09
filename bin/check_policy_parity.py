"""check_policy_parity — один источник политики и совпадение карточки с правилами.

До R8 политика жила дважды: 14 правил в `loopmod.rs` и 19 в `lab/tools/policy.json`, причём
`policy_sync.py` сравнивал только правила без `implied` — то есть 14 из 19. Пять запретов
(в том числе `file:!/mnt/**`) не проверялись вовсе. Теперь источник один: JSON встроен в
бинарь через `include_str!`, а этот гейт проверяет смысл:

  - в Rust нет ручной копии правил;
  - `!` используется только с deny (иначе это неявное разрешение);
  - обязательные запреты на месте (удаление запрета валит гейт);
  - инструмент правила — из KNOWN_TOOLS, и каждый известный инструмент покрыт (E-0159);
  - действующие поля правил совпадают с движком и моделью: контракт
    `lab/tools/policy-contract.json` (E-0159), новое поле без объявления — дрейф;
  - эффекты карточки `head` не шире разрешённых правил;
  - известные запросы дают ожидаемый ответ.

    python bin/check_policy_parity.py --check
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOOP = ROOT / "core-rs" / "src" / "loopmod.rs"
ADMIT = ROOT / "core-rs" / "src" / "admit.rs"
LEAN = ROOT / "proofs" / "Proofs" / "Policy.lean"
POLICY = ROOT / "lab" / "tools" / "policy.json"
CONTRACT = ROOT / "lab" / "tools" / "policy-contract.json"
CARD = ROOT / "lab" / "tools" / "cards" / "head.json"
CODES = ROOT / "lab" / "refusal-codes.json"

INCLUDE = 'include_str!("../../lab/tools/policy.json")'
# ADMIT-R1 (E-0129): точная граница — POLICY и POLICY_DIGEST разные имена;
# подстрочный матч ловил pub const POLICY_DIGEST (маркер дайджеста) как «копию».
POLICY_COPY_RE = re.compile(r"pub\s+const\s+POLICY\b")

# POLICY-CONTRACT-R1 (E-0159): источники контракта полей разбираются регэкспами
# с требованием ровно одного совпадения (fail-closed, как KNOWN_TOOLS_RE):
# скрыть или продублировать определение нельзя, молча пропустить тоже.
KNOWN_TOOLS_RE = re.compile(r"KNOWN_TOOLS[^=\n]*=\s*&?\[([^\]]*)\]")
RUST_RULE_RE = re.compile(r"pub(?:\(crate\))?\s+struct\s+Rule\s*\{([^}]*)\}")
RUST_FIELD_RE = re.compile(r"\bpub\s+([A-Za-z_][A-Za-z0-9_]*)\s*:")
LEAN_RULE_RE = re.compile(r"public\s+structure\s+Rule\s+where(.*?)\n\s*deriving", re.S)
LEAN_FIELD_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*:", re.M)

# Запреты, удаление которых обязано валить гейт: это не «пример», а граница.
REQUIRED_DENIES = {
    ("read", "read", "file:!/mnt/**"),
    ("write", "write", "file:!/mnt/work/**"),
    ("seal", "seal", "file:!/mnt/work/**"),
    ("netprobe", "net", "net:!10.0.2.2:8790"),
    ("head", "read", "file:!/mnt/fixtures/**"),
}


def load_document(path: Path = POLICY) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_policy(path: Path = POLICY) -> list[dict]:
    return list(load_document(path)["rules"])


def split_scheme(text: str) -> tuple[str, str]:
    for scheme in ("file:", "dir:", "net:"):
        if text.startswith(scheme):
            return scheme, text[len(scheme):]
    return "", text


def resource_matches(pattern: str, resource: str) -> bool:
    p_scheme, p_path = split_scheme(pattern)
    r_scheme, r_path = split_scheme(resource)
    if p_scheme != r_scheme:
        return False
    if any(segment in (".", "..") for segment in r_path.split("/")):
        return False
    negated = p_path.startswith("!")
    if negated:
        p_path = p_path[1:]
    matched = glob(p_path.split("/"), r_path.split("/"))
    return not matched if negated else matched


def glob(pattern: list[str], resource: list[str]) -> bool:
    if not pattern:
        return not resource
    head, rest = pattern[0], pattern[1:]
    if head == "**":
        return glob(rest, resource) or (bool(resource) and glob(pattern, resource[1:]))
    if head == "*":
        return bool(resource) and resource[0] != "" and glob(rest, resource[1:])
    return bool(resource) and resource[0] == head and glob(rest, resource[1:])


def allows(rules: list[dict], tool: str, action: str, resource: str) -> bool:
    allowed = False
    for rule in rules:
        if rule["tool"] != tool or rule["action"] != action:
            continue
        if not resource_matches(rule["resource"], resource):
            continue
        if rule["effect"] == "deny":
            return False
        allowed = True
    return allowed


def known_tools_problems(source: str, rules: list[dict]) -> list[str]:
    """E-0159: счётчик правил — производное, а не магическое число.

    Вместо магического числа «правил ровно столько-то» — содержательные границы:
    правило обязано ссылаться на известный инструмент (KNOWN_TOOLS в loopmod.rs),
    и каждый известный инструмент обязан быть покрыт хотя бы одним правилом.
    Разбор источника fail-closed: не нашли ровно одно определение — красный,
    не молчим.
    """
    problems: list[str] = []
    matches = KNOWN_TOOLS_RE.findall(source)
    if len(matches) != 1:
        problems.append(f"KNOWN_TOOLS в loopmod.rs найден {len(matches)} раз, "
                        "ждали ровно 1 — покрытие инструментов не проверяемо")
        return problems
    known = set(re.findall(r'"([^"]+)"', matches[0]))
    if not known:
        problems.append("KNOWN_TOOLS в loopmod.rs пуст — покрытие инструментов не проверяемо")
        return problems
    ruled = {rule.get("tool") for rule in rules if rule.get("tool") is not None}
    for tool in sorted(ruled - known):
        problems.append(f"правило ссылается на неизвестный инструмент {tool!r}: "
                        "не входит в KNOWN_TOOLS loopmod.rs")
    for tool in sorted(known - ruled):
        problems.append(f"инструмент {tool!r} из KNOWN_TOOLS без правил политики: "
                        "политика его не покрывает")
    return problems


def contract_problems(document: dict, rules: list[dict], admit: str) -> list[str]:
    """E-0159 POLICY-CONTRACT-R1: действующие поля = движок ∩ модель, остальное — метаданные.

    policy.json побайтово заморожен genesis-событием реестра (digest в событии 0),
    поэтому контракт живёт в отдельном незамороженном файле (прецедент
    path-semantics.json, E-0123). Проверяется: (1) каждое поле каждого правила
    и каждый ключ верхнего уровня объявлены контрактом — новое поле без записи
    = дрейф; (2) struct Rule в admit.rs читает ровно effective; (3) structure
    Rule в Policy.lean несёт ровно effective; (4) delegation объявлен
    non-effective и обязан оставаться []: движок и модель его не читают.
    """
    problems: list[str] = []
    try:
        contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:  # noqa: BLE001
        return [f"контракт policy-contract.json не читается: {type(exc).__name__}: {exc}"]
    if contract.get("schema") != "herness-policy-contract-v1":
        problems.append(f"policy-contract.json: schema {contract.get('schema')!r}, "
                        "ждали 'herness-policy-contract-v1'")
        return problems
    effective = contract.get("effective")
    metadata = contract.get("metadata")
    if (not isinstance(effective, list) or not effective
            or not all(isinstance(item, str) for item in effective)
            or not isinstance(metadata, list)
            or not all(isinstance(item, str) for item in metadata)):
        problems.append("policy-contract.json: effective — непустой список строк, "
                        "metadata — список строк")
        return problems
    declared = set(effective) | set(metadata)

    for rule in rules:
        for field in sorted(set(rule) - declared):
            problems.append(f"правило {rule.get('id', '?')}: поле {field!r} вне контракта "
                            "policy-contract.json — дрейф: объявите в контракте или уберите из policy.json")

    allowed_toplevel = (set(contract.get("toplevel_effective") or [])
                         | set(contract.get("toplevel_metadata") or [])
                         | set(contract.get("toplevel_non_effective") or []))
    for key in sorted(set(document) - allowed_toplevel):
        problems.append(f"policy.json: ключ верхнего уровня {key!r} вне контракта — "
                        "дрейф: объявите в policy-contract.json или уберите")
    if contract.get("delegation_effect") != "non-effective":
        problems.append("policy-contract.json: delegation_effect обязан быть 'non-effective': "
                        "движок (admit.rs) и модель (Policy.lean) delegation не читают")
    if document.get("delegation") != []:
        problems.append(f"policy.json: delegation {document.get('delegation')!r}: движок "
                        "(admit.rs) и модель (Policy.lean) его не читают, контракт объявляет "
                        "non-effective — обязано оставаться []")

    rust_matches = RUST_RULE_RE.findall(admit)
    if len(rust_matches) != 1:
        problems.append(f"struct Rule в admit.rs найден {len(rust_matches)} раз, "
                        "ждали ровно 1 — контракт движка не проверяем")
    else:
        rust_fields = set(RUST_FIELD_RE.findall(rust_matches[0]))
        if rust_fields != set(effective):
            problems.append(f"struct Rule в admit.rs читает {sorted(rust_fields)}, контракт "
                            f"объявляет {sorted(effective)}: движок и контракт разошлись")
    try:
        lean = LEAN.read_text(encoding="utf-8")
    except OSError as exc:
        problems.append(f"Policy.lean не читается: {exc}")
        return problems
    lean_matches = LEAN_RULE_RE.findall(lean)
    if len(lean_matches) != 1:
        problems.append(f"structure Rule в Policy.lean найден {len(lean_matches)} раз, "
                        "ждали ровно 1 — контракт модели не проверяем")
    else:
        lean_fields = set(LEAN_FIELD_RE.findall(lean_matches[0]))
        if lean_fields != set(effective):
            problems.append(f"structure Rule в Policy.lean несёт {sorted(lean_fields)}, контракт "
                            f"объявляет {sorted(effective)}: модель и контракт разошлись")
    return problems


def check() -> list[str]:
    problems: list[str] = []
    source = LOOP.read_text(encoding="utf-8")
    # ADMIT-R1 (E-0129): единственный встраиватель policy.json — посредник admit.rs;
    # loopmod допускает инструменты через admit(), ручной копии политики быть не должно.
    carrier = ADMIT.read_text(encoding="utf-8")
    if INCLUDE not in carrier:
        problems.append(f"admit.rs (посредник ADMIT-R1) не встраивает policy.json через {INCLUDE}")
    if POLICY_COPY_RE.search(source) or POLICY_COPY_RE.search(carrier):
        problems.append("ручная копия POLICY в loopmod.rs/admit.rs: два источника политики")

    document = load_document()
    rules = list(document["rules"])
    ids = [rule.get("id") for rule in rules]
    duplicates = sorted({item for item in ids if ids.count(item) > 1})
    if duplicates:
        problems.append(f"повторяющиеся id правил: {duplicates}")

    for rule in rules:
        for field in ("id", "tool", "action", "resource", "effect", "level"):
            if field not in rule:
                problems.append(f"правило {rule.get('id', '?')}: нет поля {field}")
        if rule.get("effect") not in ("allow", "deny"):
            problems.append(f"правило {rule.get('id')}: эффект {rule.get('effect')!r}")
        if rule.get("level") not in ("A", "B", "C"):
            problems.append(f"правило {rule.get('id')}: уровень {rule.get('level')!r}")
        path = split_scheme(str(rule.get("resource", "")))[1]
        if path.startswith("!") and rule.get("effect") == "allow":
            problems.append(f"правило {rule.get('id')}: `!` с allow — неявное разрешение")

    # E-0159: магическое число 23 убрано — вместо него содержательные границы.
    problems += known_tools_problems(source, rules)
    problems += contract_problems(document, rules, carrier)

    denies = {(rule["tool"], rule["action"], rule["resource"])
              for rule in rules if rule.get("effect") == "deny"}
    for missing in sorted(REQUIRED_DENIES - denies):
        problems.append(f"удалён обязательный запрет: {missing}")

    card = json.loads(CARD.read_text(encoding="utf-8"))
    sys.path.insert(0, str(ROOT))
    try:
        from bin import tool_card

        problems += [f"tool-card-v1: {issue}" for issue in tool_card.validate(card)]
    except Exception as exc:  # noqa: BLE001
        problems.append(f"общий tool-card-v1 validator недоступен: {type(exc).__name__}: {exc}")

    effects = card["effects"]
    if effects["fs_read"] != [{"root_ref": "room:input", "segments": ["fixtures"]}]:
        problems.append(f"fs_read карточки head изменился: {effects['fs_read']}")
    for key in ("fs_list", "fs_write", "bridges"):
        if effects[key]:
            problems.append(f"у карточки head непустой {key}: {effects[key]}")
    if effects["process_spawn"] is not False:
        problems.append("у карточки head process_spawn не false")

    # Provenance — не украшение: digest'ы обязаны соответствовать точным байтам файлов.
    # Иначе карточка ссылается на другую политику/схему, чем та, что проверяется.
    provenance_sources = {
        "lawset_digest": ROOT / "docs" / "CONSTITUTION-v0-2026-11-16.md",
        "policy_digest": POLICY,
        "room_profile_digest": ROOT / "lab" / "tools" / "room-profile-v0.json",
        "schema_digest": ROOT / "lab" / "tools" / "tool-card-v1.schema.json",
    }
    for name, path in provenance_sources.items():
        actual = "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
        if card["provenance"].get(name) != actual:
            problems.append(f"provenance {name} не совпадает с {path.name}: "
                            f"{card['provenance'].get(name)} != {actual}")

    # Разрешённое карточке должно быть разрешено политикой, и ничего сверх.
    if not allows(rules, "head", "read", "file:/mnt/fixtures/head-slice.txt"):
        problems.append("политика не разрешает head читать fixtures")
    for resource in ("file:/mnt/work/x", "file:/etc/passwd", "file:/mnt/fixtures/../work/x"):
        if allows(rules, "head", "read", resource):
            problems.append(f"head читает вне fixtures: {resource}")
    for action, resource in (("write", "file:/mnt/fixtures/x"),
                             ("write", "file:/mnt/work/x"),
                             ("net", "net:10.0.2.2:8790")):
        if allows(rules, "head", action, resource):
            problems.append(f"card с пустым {action} разрешён политикой: {resource}")

    # Известные ответы: положительные и отрицательные контроли вместе.
    cases = [
        (("read", "read", "file:/mnt/a.md"), True),
        (("read", "read", "file:/etc/passwd"), False),
        (("read", "read", "file:/mntx/a.md"), False),
        (("write", "write", "file:/mnt/work/new.md"), True),
        (("write", "write", "file:/mnt/work2/x"), False),
        (("write", "write", "file:/mnt/work/../work2/x"), False),
        (("list", "list", "dir:/mnt/work"), True),
        (("list", "list", "dir:/mntx"), False),
        (("net", "net", "net:10.0.2.2:8790"), True),
        (("net", "net", "net:1.1.1.1:53"), False),
        (("netprobe", "net", "net:10.0.2.2:8790"), True),
        (("netprobe", "net", "net:1.1.1.1:53"), False),
        (("head", "read", "file:/mnt/fixtures/head-slice.txt"), True),
        (("head", "read", "file:/mnt/fixtures/../work/x"), False),
    ]
    for (tool, action, resource), expected in cases:
        actual = allows(rules, tool, action, resource)
        if actual != expected:
            problems.append(f"{tool}/{action} {resource}: политика дала {actual}, ждали {expected}")

    codes = {item["code"] for item in json.loads(CODES.read_text(encoding="utf-8"))["codes"]}
    for code in ("S13_TOOL_INACTIVE", "S14_ALREADY_EXISTS"):
        if code not in codes:
            problems.append(f"словарь отказов без {code}")

    # Полномочие — тоже один источник: снимок описаний + события + производный state.
    # Если state.json отстал или в registry.jsonl появился status, гейт обязан это увидеть.
    sys.path.insert(0, str(ROOT))
    try:
        from bin import registry_state

        problems += registry_state.check_files()
    except Exception as exc:  # noqa: BLE001
        problems.append(f"registry_state недоступен: {type(exc).__name__}: {exc}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="паритет политики, карточки и словаря")
    parser.add_argument("--check", action="store_true", help="проверить (по умолчанию)")
    parser.parse_args(argv)
    problems = check()
    for problem in problems:
        print(f"[FAIL] {problem}")
    if problems:
        print(f"\nпроблем: {len(problems)}")
        return 1
    # Счётчик правил — производное (E-0159): магического числа в приборе нет,
    # конвергенцию контракта гейт подтверждает в той же строке.
    print(f"[ok] политика: один источник, {len(load_policy())} правил, "
          "контракт Rust=Lean=JSON, карточка head не шире политики")
    return 0


if __name__ == "__main__":
    sys.exit(main())
