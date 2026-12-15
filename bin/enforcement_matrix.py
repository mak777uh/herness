"""enforcement_matrix — единая матрица enforcement: карточка head ↔ слои ↔ runtime.

W12 / EXT-33 (research/EXTERNAL-AUDIT-NOTES.md): каждый лимит карточки либо
реально принуждается и измеряется слоем (runtime-константа head.rs + негативный
контроль — sealed имя Rust-теста), либо помечен declarative и блокирует
activation-утверждения, цитирующие его как принуждаемый. Общий timeout
инструмента не выдаётся за wall_ms карточки: wall_ms/cpu_ms/max_open_fds не
принуждаются никаким слоем сегодня, и матрица говорит это прямо; упоминание этих
токенов в bin/ вне allowlist — RED (подделка enforcement).

Слои матрицы: карточка (закон, declarative) → schema tool-card-v1 (наличие/типы)
→ runtime head.rs (константы + негативные контроли) → OS/launcher (отсутствует:
setrlimit/RLIMIT_ в core-rs нет; prctl/seccomp в sandbox.rs — сетевой фильтр
моста, не лимиты карточки).

Fail-closed:
  - неизвестный лимит в карточке — RED (не игнорируется);
  - отсутствующий лимит — RED;
  - дрейф значения карточки или runtime-константы — RED;
  - привязка карточка↔runtime разошлась — RED;
  - потолок MAX_HASH_BYTES не укладывается в memory_bytes — RED;
  - негативный контроль (sealed имя Rust-теста) исчез из head.rs — RED;
  - wall_ms/cpu_ms/max_open_fds в bin/ вне allowlist — RED;
  - OS-принуждение (setrlimit/RLIMIT_) появилось в core-rs — RED:
    классификация declarative устарела;
  - незакоммиченная инструментация (bin/core/tests/lab) — VOID без
    --allow-dirty (debug-прогон не заявляется).

Отчёт research/outputs/enforcement-matrix.txt пишется только заявленным
прогоном (--write, rc=0).

E-0098 (W12-LIST-CARD-MATRIX-R1): секция list_card — второй инструмент.
Аудируется только при наличии карточки lab/tools/cards/list.json: head-only
дерево остаётся валидным (контракт мини-дерева suite E-0095); отсутствие
карточки не краснит матрицу — граница задокументирована в closure E-0098,
наличие карточки на живом дереве запечатано в suite E-0098 точными байтами.

    python bin/enforcement_matrix.py            # напечатать матрицу
    python bin/enforcement_matrix.py --write    # + записать отчёт
    python bin/enforcement_matrix.py --list
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

REPORT = ROOT / "research" / "outputs" / "enforcement-matrix.txt"
CARD_REL = "lab/tools/cards/head.json"
HEAD_REL = "core-rs/src/head.rs"

# Пути инструментации: незакоммиченные изменения здесь делают прогон не
# заявляемым (прецедент gate_recall: отчёт честен только на закоммиченной
# инструментации).
INSTRUMENTATION = ("bin", "core", "tests", "lab")

SEALED = {
    # Ожидаемые значения блока limits канонической карточки head.
    "card_limits": {
        "wall_ms": 2000,
        "cpu_ms": 1000,
        "memory_bytes": 67108864,
        "output_bytes": 8192,
        "max_bytes_read": 65536,
        "max_files": 1,
        "max_depth": 0,
        "max_open_fds": 16,
        "max_processes": 1,
        "write_bytes": 0,
        "broker_requests": 0,
    },
    # Границы входов карточки: обязаны совпадать с runtime-константами.
    "input_bounds": {"line_count": [1, 200], "max_bytes_read": [1, 65536]},
    # Константы head.rs (source bytes, не сборка): дрейф — RED.
    "runtime_consts": {
        "MIN_LINES": 1,
        "MAX_LINES": 200,
        "MIN_MAX_BYTES": 1,
        "MAX_MAX_BYTES": 65536,
        "OUTPUT_BYTES": 8192,
        "MAX_HASH_BYTES": 8388608,
    },
    # Привязки: значение карточки == значение runtime-константы.
    "bindings": [
        ("limits.output_bytes", "OUTPUT_BYTES"),
        ("limits.max_bytes_read", "MAX_MAX_BYTES"),
        ("inputs.line_count.max", "MAX_LINES"),
        ("inputs.max_bytes_read.max", "MAX_MAX_BYTES"),
    ],
    # Физический потолок сверки обязан укладываться в memory_bytes карточки.
    "ceiling": ("MAX_HASH_BYTES", "limits.memory_bytes"),
    # Классификация по слоям: разбиение 11 лимитов без пересечений.
    "classification": {
        "enforced_runtime": ["max_bytes_read", "output_bytes"],
        "enforced_construction": ["max_files", "max_depth", "max_processes",
                                  "write_bytes", "broker_requests"],
        "declarative": ["wall_ms", "cpu_ms", "memory_bytes", "max_open_fds"],
    },
    # Негативные контроли: sealed имена Rust-тестов в head.rs. Исчезновение — RED.
    "negative_controls": {
        "max_bytes_read": ["byte_cap_never_exceeds_limit",
                           "cap_below_first_line_is_k4",
                           "line_count_and_max_are_schema_checked_before_path"],
        "output_bytes": ["output_cap_stops_without_exceeding_and_without_k4",
                         "huge_line_is_output_cap_not_k4",
                         "line_exactly_output_cap_is_emitted"],
        "MAX_HASH_BYTES": ["fixture_above_hash_cap_is_k4_without_reading"],
        "max_depth": ["outside_root_and_dotdot_are_s6",
                      "symlink_outside_and_inside_are_s6"],
    },
    # Строение кода (enforced_construction): sealed свидетельства для отчёта;
    # верифицируются ревью кода, отдельного негативного контроля нет.
    "construction_evidence": {
        "max_files": "один path_ref → один openat2",
        "max_depth": "RESOLVE_BENEATH|NO_SYMLINKS|NO_MAGICLINKS|NO_XDEV",
        "max_processes": "spawn в head.rs отсутствует (grep Command/exec: 0)",
        "write_bytes": "O_RDONLY; write-пути отсутствуют",
        "broker_requests": "bridge-вызовов в head.rs нет",
    },
    # wall_ms/cpu_ms/max_open_fds разрешены только здесь: генераторы карточки,
    # сама матрица и activation_guard (E-0096) — декларативный контекст:
    # guard цитирует declarative-токены для сканирования activation-утверждений
    # (SEALED guard'а обязан равняться классификации матрицы), но не заявляет
    # принуждение. Поправка внесена в срезе E-0096, раскрыта в
    # ACTIVATION-CLAIM-GUARD-R1-FINAL-REVIEW.txt.
    "wall_ms_allowlist": ["new_tool.py", "tool_card.py", "enforcement_matrix.py",
                          "activation_guard.py", "telemetry.py"],
    "fake_tokens": ["wall_ms", "cpu_ms", "max_open_fds"],
    # Появление OS-принуждения делает declarative-классификацию устаревшей.
    "os_tokens": ["setrlimit", "RLIMIT_"],
    # E-0098: второй инструмент — list. Аудируется только при наличии карточки
    # (head-only дерево валидно — контракт suite E-0095); значения запечатаны
    # в prereg W12-LIST-CARD-MATRIX-R1 до заявленного прогона.
    "list_card": {
        "card_rel": "lab/tools/cards/list.json",
        "runtime_rel": "core-rs/src/loopmod.rs",
        "card_limits": {
            "wall_ms": 200,
            "cpu_ms": 200,
            "memory_bytes": 8388608,
            "output_bytes": 8000,
            "max_bytes_read": 0,
            "max_files": 1,
            "max_depth": 0,
            "max_open_fds": 16,
            "max_processes": 1,
            "write_bytes": 0,
            "broker_requests": 0,
        },
        "output_bounds": {"entries": 100},
        "runtime_consts": {"LIST_LIMIT": 100},
        "bindings": [("outputs.entries.max", "LIST_LIMIT")],
        "classification": {
            "enforced_runtime": ["max_entries"],
            "enforced_construction": ["max_bytes_read", "max_files", "max_depth",
                                      "max_processes", "write_bytes",
                                      "broker_requests"],
            "declarative": ["wall_ms", "cpu_ms", "memory_bytes", "output_bytes",
                            "max_open_fds"],
        },
        "negative_controls": {
            "max_entries": [
                "w12_list_empty_has_no_marker",
                "w12_list_99_has_no_marker",
                "w12_list_100_has_no_marker",
                "w12_list_101_reports_remainder_one",
                "w12_list_200_reports_remainder_one_hundred",
                "w12_list_201_reports_remainder_one_hundred_one",
                "w12_list_is_identical_under_creation_permutation",
                "w12_list_selects_sorted_dirs_then_files",
            ],
        },
        "construction_evidence": {
            "max_bytes_read": "содержимое файлов не открывается: только dirent и metadata",
            "max_files": "один resolve_in -> один read_dir",
            "max_depth": "рекурсии нет: один уровень вглубь",
            "max_processes": "spawn в tool_list_in отсутствует",
            "write_bytes": "write-пути отсутствуют",
            "broker_requests": "bridge-вызовов в tool_list_in нет",
        },
    },
}

CONST_RE = re.compile(r"pub const ([A-Z_]+): (?:usize|u64) = ([^;]+);")


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _card_value(card: dict, dotted: str):
    """Точка в пути: dict-ключ или элемент списка по полю name (inputs)."""
    node = card
    for part in dotted.split("."):
        if isinstance(node, list):
            node = next((item for item in node
                         if isinstance(item, dict) and item.get("name") == part),
                        None)
        elif isinstance(node, dict):
            node = node.get(part)
        else:
            return None
        if node is None:
            return None
    return node


def _consts(head_text: str) -> tuple[dict, list[str]]:
    """Константы head.rs; выражение из цифр/скобок/* — иначе fail-closed."""
    values: dict[str, int] = {}
    problems: list[str] = []
    for match in CONST_RE.finditer(head_text):
        name, expression = match.group(1), match.group(2).strip()
        if not re.fullmatch(r"[0-9 \*\(\)]+", expression):
            problems.append(f"константа {name}: неподдерживаемое выражение {expression!r}")
            continue
        values[name] = int(eval(expression, {"__builtins__": {}}, {}))  # noqa: S307
    return values, problems


LIST_CONST_RE = re.compile(r"const LIST_LIMIT: usize = ([0-9]+);")


def audit_list(root: Path, problems: list[str]) -> dict | None:
    """Карточка list (E-0098) <-> runtime loopmod.rs; только при наличии карточки.

    Отсутствие карточки — не проблема (head-only дерево валидно, контракт
    suite E-0095); отсутствие runtime при наличии карточки — RED.
    """
    sealed = SEALED["list_card"]
    card_path = root / sealed["card_rel"]
    if not card_path.is_file():
        return None
    runtime_path = root / sealed["runtime_rel"]
    if not runtime_path.is_file():
        problems.append("list: runtime loopmod.rs отсутствует при наличии "
                        "карточки (fail-closed)")
        return None
    card = json.loads(card_path.read_text(encoding="utf-8"))
    runtime = runtime_path.read_text(encoding="utf-8")

    limits = card.get("limits") if isinstance(card, dict) else None
    if not isinstance(limits, dict):
        problems.append("list: в карточке нет блока limits")
        return {"card": card, "consts": {}}
    sealed_limits = sealed["card_limits"]
    for name in sorted(set(limits) - set(sealed_limits)):
        problems.append(f"list: неизвестный лимит карточки: {name} (fail-closed)")
    for name in sorted(set(sealed_limits) - set(limits)):
        problems.append(f"list: лимит карточки отсутствует: {name}")
    for name, value in sealed_limits.items():
        if name in limits and limits[name] != value:
            problems.append(
                f"list: дрейф карточки: {name}={limits[name]!r}, "
                f"запечатано {value!r}")

    outputs = {item.get("name"): item for item in card.get("outputs", [])
               if isinstance(item, dict)}
    for name, expected in sealed["output_bounds"].items():
        item = outputs.get(name)
        if item is None:
            problems.append(f"list: выход {name} отсутствует в карточке")
        elif item.get("max") != expected:
            problems.append(
                f"list: дрейф выхода {name}: max={item.get('max')!r}, "
                f"запечатано {expected!r}")

    consts: dict[str, int] = {}
    for name, expected in sealed["runtime_consts"].items():
        match = LIST_CONST_RE.search(runtime)
        if match is None:
            problems.append(f"list: константа runtime {name} не найдена в loopmod.rs")
        else:
            consts[name] = int(match.group(1))
            if consts[name] != expected:
                problems.append(
                    f"list: дрейф runtime: {name}={consts[name]}, "
                    f"запечатано {expected}")

    for dotted, const in sealed["bindings"]:
        card_side = _card_value(card, dotted)
        runtime_side = consts.get(const)
        if card_side is None:
            problems.append(f"list: привязка {dotted}: нет значения в карточке")
        elif runtime_side is None:
            problems.append(f"list: привязка {dotted}: константа {const} не найдена")
        elif card_side != runtime_side:
            problems.append(
                f"list: привязка разошлась: {dotted}={card_side}, "
                f"{const}={runtime_side}")

    for limit, names in sealed["negative_controls"].items():
        for name in names:
            if f"fn {name}(" not in runtime:
                problems.append(
                    f"list: негативный контроль исчез из runtime: {name} ({limit})")

    union = [item for group in sealed["classification"].values() for item in group]
    expected_union = sorted(set(sealed_limits) | {"max_entries"})
    if sorted(union) != expected_union or len(union) != len(set(union)):
        problems.append("list: классификация не покрывает лимиты без пересечений")

    return {"card": card, "consts": consts}


def render_list(lines: list[str], facts: dict) -> None:
    """Секция list в отчёт матрицы (E-0098); только при наличии карточки."""
    sealed = SEALED["list_card"]
    card = facts.get("card", {})
    consts = facts.get("consts", {})
    limits = card.get("limits", {})
    lines.append("## Матрица enforcement: карточка list (E-0098, W12-LIST-CARD-MATRIX-R1)")
    lines.append("")
    lines.append(f"карточка: {sealed['card_rel']}; runtime: {sealed['runtime_rel']} (tool_list_in)")
    lines.append("слои: карточка (закон) -> schema tool-card-v1 -> runtime loopmod.rs -> OS/launcher")
    lines.append("")
    lines.append("| лимит | карточка | runtime | OS/launcher | статус | негативный контроль |")
    lines.append("|---|---|---|---|---|---|")
    controls = sealed["negative_controls"]
    for name in sorted(sealed["card_limits"]):
        value = limits.get(name, "—")
        status = next(key for key, group in sealed["classification"].items()
                      if name in group)
        if status == "enforced_runtime":
            runtime = ", ".join(controls.get(name, [])) or "—"
            control = runtime
        elif status == "enforced_construction":
            runtime = sealed["construction_evidence"].get(name, "строение кода")
            control = "— (строение кода; ревью)"
        else:
            runtime = "—"
            control = "—"
        lines.append(f"| {name} | {value} | {runtime} | нет | {status} | {control} |")
    lines.append(
        f"| max_entries (выход entries) | <= {sealed['output_bounds']['entries']} "
        f"| LIST_LIMIT={consts.get('LIST_LIMIT', '—')} | нет | enforced_runtime "
        f"| {', '.join(controls['max_entries'])} |")
    lines.append("")
    lines.append("по статусам (list):")
    for status, group in sealed["classification"].items():
        lines.append(f"- list {status}: {len(group)} ({', '.join(group)})")
    lines.append("")
    lines.append("привязки list: " + "; ".join(
        f"{dotted}={const}" for dotted, const in sealed["bindings"]))
    lines.append(
        "list declarative: wall_ms, cpu_ms, memory_bytes, output_bytes, max_open_fds — "
        "не принуждаются никаким слоем; activation-утверждения, цитирующие их как "
        "принуждаемые, блокируются этой матрицей; max_entries принуждается runtime "
        "(LIST_LIMIT) и измеряется негативными контролями")


def instrumentation_dirt(source: Path) -> str | None:
    """Незакоммиченная инструментация (bin/core/tests/lab) — прогон не заявляется."""
    if not (source / ".git").exists():
        return "нет .git: dirt-контроль невозможен"
    done = subprocess.run(
        ["git", "status", "--porcelain", "--", *INSTRUMENTATION],
        cwd=str(source), capture_output=True, text=True,
    )
    if done.returncode != 0:
        return f"git status rc={done.returncode}"
    stripped = done.stdout.strip()
    return stripped if stripped else None


def audit(root: Path) -> tuple[list[str], dict]:
    """Собрать проблемы и факты матрицы с дерева root (read-only)."""
    problems: list[str] = []
    card_path = root / CARD_REL
    head_path = root / HEAD_REL
    if not card_path.is_file():
        return [f"карточка {CARD_REL} отсутствует"], {}
    if not head_path.is_file():
        return [f"runtime {HEAD_REL} отсутствует"], {}
    card = json.loads(card_path.read_text(encoding="utf-8"))
    head = head_path.read_text(encoding="utf-8")

    limits = card.get("limits") if isinstance(card, dict) else None
    if not isinstance(limits, dict):
        return ["в карточке нет блока limits"], {"card": card, "consts": {}}

    sealed = SEALED["card_limits"]
    for name in sorted(set(limits) - set(sealed)):
        problems.append(f"неизвестный лимит карточки: {name} (fail-closed)")
    for name in sorted(set(sealed) - set(limits)):
        problems.append(f"лимит карточки отсутствует: {name}")
    for name, value in sealed.items():
        if name in limits and limits[name] != value:
            problems.append(
                f"дрейф карточки: {name}={limits[name]!r}, запечатано {value!r}")

    inputs = {item.get("name"): item for item in card.get("inputs", [])
              if isinstance(item, dict)}
    for name, (low, high) in SEALED["input_bounds"].items():
        item = inputs.get(name)
        if item is None:
            problems.append(f"вход {name} отсутствует в карточке")
        elif item.get("min") != low or item.get("max") != high:
            problems.append(
                f"дрейф входа {name}: [{item.get('min')}, {item.get('max')}] "
                f"против [{low}, {high}]")

    consts, const_problems = _consts(head)
    problems.extend(const_problems)
    for name, value in SEALED["runtime_consts"].items():
        if name not in consts:
            problems.append(f"константа runtime отсутствует: {name}")
        elif consts[name] != value:
            problems.append(f"дрейф runtime: {name}={consts[name]}, запечатано {value}")

    for dotted, const in SEALED["bindings"]:
        card_side = _card_value(card, dotted)
        runtime_side = consts.get(const)
        if card_side is None:
            problems.append(f"привязка {dotted}: нет значения в карточке")
        elif runtime_side is None:
            problems.append(f"привязка {dotted}: константа {const} не найдена")
        elif card_side != runtime_side:
            problems.append(
                f"привязка разошлась: {dotted}={card_side}, {const}={runtime_side}")

    ceiling_const, ceiling_card = SEALED["ceiling"]
    runtime_ceiling = consts.get(ceiling_const)
    card_ceiling = _card_value(card, ceiling_card)
    if runtime_ceiling is None or card_ceiling is None:
        problems.append(f"потолок {ceiling_const}/{ceiling_card}: значений нет")
    elif runtime_ceiling > card_ceiling:
        problems.append(
            f"потолок пробит: {ceiling_const}={runtime_ceiling} > {ceiling_card}={card_ceiling}")

    for limit, names in SEALED["negative_controls"].items():
        for name in names:
            if f"fn {name}(" not in head:
                problems.append(f"негативный контроль исчез из runtime: {name} ({limit})")

    union = [item for group in SEALED["classification"].values() for item in group]
    if sorted(union) != sorted(sealed) or len(union) != len(set(union)):
        problems.append("классификация не покрывает лимиты без пересечений")

    allow = set(SEALED["wall_ms_allowlist"])
    for path in sorted((root / "bin").glob("*.py")):
        if path.name in allow:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        hits = [token for token in SEALED["fake_tokens"] if token in text]
        if hits:
            problems.append(
                f"подделка enforcement: {path.name} упоминает {hits} вне allowlist")

    os_hits: list[str] = []
    for path in sorted((root / "core-rs" / "src").glob("*.rs")):
        text = path.read_text(encoding="utf-8", errors="replace")
        for token in SEALED["os_tokens"]:
            if token in text:
                os_hits.append(f"{path.name}:{token}")
    if os_hits:
        problems.append(
            f"OS-принуждение появилось, классификация declarative устарела: {os_hits}")

    facts = {"card": card, "consts": consts, "os_hits": os_hits,
             "list": audit_list(root, problems)}
    return problems, facts


def render(source: Path, facts: dict, problems: list[str]) -> str:
    card = facts.get("card", {})
    consts = facts.get("consts", {})
    limits = card.get("limits", {})
    lines: list[str] = []
    lines.append("# Матрица enforcement: карточка head ↔ слои (W12, EXT-33)")
    lines.append("")
    lines.append(f"дата: {datetime.date.today().strftime('%d.%m.%Y')}")
    lines.append(f"источник: {source}")
    lines.append("инструментация: чиста (bin/core/tests/lab закоммичены)")
    card_path = source / CARD_REL
    head_path = source / HEAD_REL
    if card_path.is_file():
        lines.append(f"карточка: {CARD_REL} (sha256 {_digest(card_path)[:16]}…)")
    if head_path.is_file():
        lines.append(f"runtime: {HEAD_REL} (sha256 {_digest(head_path)[:16]}…)")
    lines.append("слои: карточка (закон) → schema tool-card-v1 → runtime head.rs → OS/launcher")
    lines.append("")
    lines.append("| лимит | карточка | runtime | OS/launcher | статус | негативный контроль |")
    lines.append("|---|---|---|---|---|---|")
    controls = SEALED["negative_controls"]
    for name in sorted(SEALED["card_limits"]):
        value = limits.get(name, "—")
        status = next(key for key, group in SEALED["classification"].items()
                      if name in group)
        if status == "enforced_runtime":
            runtime = ",".join(controls.get(name, [])) or "—"
            control = ", ".join(controls.get(name, [])) or "—"
        elif status == "enforced_construction":
            runtime = SEALED["construction_evidence"].get(name, "строение кода")
            control = "— (строение кода; ревью)"
        else:
            runtime = "—"
            control = "—"
        lines.append(
            f"| {name} | {value} | {runtime} | нет | {status} | {control} |")
    for name, (low, high) in SEALED["input_bounds"].items():
        const = "MAX_LINES" if name == "line_count" else "MAX_MAX_BYTES"
        lines.append(
            f"| вход {name} | {low}..{high} | {const}={consts.get(const, '—')}, S1_SCHEMA "
            f"| нет | enforced_runtime | {', '.join(controls.get('max_bytes_read', []) if name == 'max_bytes_read' else ['line_count_and_max_are_schema_checked_before_path'])} |")
    ceiling_const, ceiling_card = SEALED["ceiling"]
    lines.append(
        f"| {ceiling_const} (потолок сверки) | ≤ {limits.get('memory_bytes', '—')} "
        f"({ceiling_card}) | K4_RESOURCE_LIMIT | нет | enforced_runtime "
        f"| {', '.join(controls.get(ceiling_const, []))} |")
    lines.append("")
    lines.append("по статусам:")
    for status, group in SEALED["classification"].items():
        lines.append(f"- {status}: {len(group)} ({', '.join(group)})")
    lines.append("- входы line_count/max_bytes_read и потолок MAX_HASH_BYTES: enforced_runtime")
    lines.append("")
    lines.append("привязки: " + "; ".join(
        f"{dotted}={const}" for dotted, const in SEALED["bindings"]))
    lines.append(
        f"потолок: {ceiling_const} {consts.get(ceiling_const, '—')} ≤ "
        f"{ceiling_card} {limits.get('memory_bytes', '—')}")
    if facts.get("os_hits"):
        lines.append(f"OS-принуждение: {facts['os_hits']} — классификация устарела")
    else:
        lines.append("OS-принуждение: setrlimit/RLIMIT_ в core-rs не найдены "
                     "(prctl/seccomp в sandbox.rs — сетевой фильтр моста, не лимиты карточки)")
    lines.append(
        "wall_ms-подделка: wall_ms/cpu_ms/max_open_fds в bin/ только в "
        + ", ".join(SEALED["wall_ms_allowlist"])
        + " (декларативный контекст); общий timeout инструмента за wall_ms не выдаётся")
    lines.append("")
    lines.append(
        "declarative: wall_ms, cpu_ms, memory_bytes, max_open_fds — не принуждаются "
        "никаким слоем; activation-утверждения, цитирующие их как принуждаемые, "
        "блокируются этой матрицей")
    list_facts = facts.get("list")
    if list_facts:
        lines.append("")
        render_list(lines, list_facts)
    lines.append("")
    lines.append(f"проблем: {len(problems)}")
    for item in problems:
        lines.append(f"- {item}")
    return "\n".join(lines) + "\n"


def run_audit(source: Path | None = None, allow_dirty: bool = False) -> tuple[int, str]:
    """Заявляемый прогон: VOID на грязной инструментации, rc=1 при проблемах."""
    source = Path(source) if source is not None else ROOT
    if not allow_dirty:
        dirt = instrumentation_dirt(source)
        if dirt:
            report = "\n".join([
                "# Матрица enforcement: карточка head ↔ слои (W12, EXT-33)",
                "",
                "VOID: незакоммиченная инструментация "
                f"({dirt.strip().splitlines()[0] if dirt.strip() else dirt}); "
                "заявленный прогон — только на чистом дереве (--allow-dirty "
                "не заявляется)",
                "",
            ])
            return 2, report
    problems, facts = audit(source)
    report = render(source, facts, problems)
    return (0 if not problems else 1), report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=str(ROOT), help="корень дерева (по умолчанию репо)")
    parser.add_argument("--write", action="store_true",
                        help="записать research/outputs/enforcement-matrix.txt (только rc=0)")
    parser.add_argument("--allow-dirty", action="store_true",
                        help="debug-прогон на грязном дереве (не заявляется)")
    parser.add_argument("--list", action="store_true", help="перечислить запечатанную матрицу")
    args = parser.parse_args(argv)

    if args.list:
        print(json.dumps({key: value for key, value in SEALED.items()
                          if key != "construction_evidence"},
                         ensure_ascii=False, indent=1))
        return 0

    code, report = run_audit(Path(args.root), allow_dirty=args.allow_dirty)
    print(report)
    if args.write:
        if code != 0:
            print("отчёт не записан: матрица не зелёная", file=sys.stderr)
            return code
        REPORT.write_text(report, encoding="utf-8")
        print(f"отчёт записан: {REPORT}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
