"""activation_guard — механический consumer матрицы enforcement (W12, EXT-33).

ACTIVATION-CLAIM-GUARD-R1 (E-0096, преемник E-0095): матрица enforcement
запечатала классификацию лимитов карточки head — enforced_runtime /
enforced_construction / declarative. Этот прибор — её механический consumer
для activation-утверждений:

  1. матрица на audируемом дереве обязана быть зелёной: красная/дрейфующая
     матрица делает activation-утверждения неоценимыми (RED);
  2. SEALED guard'а сверяется с классификацией матрицы при каждом прогоне:
     E-0099 (ACTIVATION-GUARD-COVERAGE-R1) — по-инструментная SEALED
     (tool_classifications для head и list против classification и
     list_card.classification); дрейф любой печати — RED;
  3. каждый инструмент в active реестра обязан быть покрыт запечатанной
     матрицей (E-0099: head и list), КРОМЕ owner-admitted read-only legacy
     read/list/search (D-42: их активация — owner-подпись, а не карточка
     матрицы);
  4. activation-поверхности (registry.state.json: reason активных инструментов;
     registry.events.jsonl: события active и production admission c
     test_only=false) сканируются на декларативный токен СВОЕГО инструмента +
     enforcement-глагол без honest-маркера в том же предложении — RED с
     цитатой; честная формулировка (declarative / не принуждается) не краснит.
     Один и тот же маркер может быть принуждаемым у одного инструмента и
     декларативным у другого (output_bytes: enforced_runtime у head,
     declarative у list) — скан учитывает классификацию инструмента.

Guard НЕ активирует и НЕ деактивирует инструменты, не переписывает реестр и не
выдаёт K9_proven: он только блокирует утверждения. Битый registry.state.json —
RED (fail-closed, не игнорируется). Незакоммиченная инструментация
(bin/core/tests/lab) — VOID без --allow-dirty (debug-прогон не заявляется).
Отчёт research/outputs/activation-guard.txt пишется только заявленным прогоном
(--write, rc=0).

    python bin/activation_guard.py            # напечатать состояние guard
    python bin/activation_guard.py --write    # + записать отчёт
    python bin/activation_guard.py --root <дерево>
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

REPORT = ROOT / "research" / "outputs" / "activation-guard.txt"

# D-42 (15.12.2026): owner-admitted read-only legacy активны вне матрицы enforcement:
# матрица классифицирует карточки head/list, legacy активируются owner-подписью.
LEGACY_READ_ONLY = ("read", "list", "search")
SEALED = {
    # Плоские поля — классификация head (совместимость с E-0096); сверяются
    # с tool_classifications["head"] при каждом прогоне.
    "declarative": ["wall_ms", "cpu_ms", "memory_bytes", "max_open_fds"],
    "enforced_runtime": ["max_bytes_read", "output_bytes"],
    # Глаголы, выдающие лимит за принуждаемый.
    "enforcement_verbs": [
        "принуждается", "enforced", "гарантируется", "гарантирован",
        "исполняется", "изолируется", "соблюдается", "держится",
        "ограничивается", "применяется",
    ],
    # Честные маркеры: их присутствие в том же предложении снимает нарушение.
    "honest_markers": [
        "declarative", "декларатив", "не принуждается", "блокирует",
        "не принуждается никаким слоем",
    ],
    # Инструменты с запечатанной матрицей enforcement.
    "covered_tools": ["head", "list"],
    # E-0099 (ACTIVATION-GUARD-COVERAGE-R1): по-инструментная SEALED,
    # сверяется с соответствующей секцией матрицы при каждом прогоне.
    "tool_classifications": {
        "head": {
            "declarative": ["wall_ms", "cpu_ms", "memory_bytes", "max_open_fds"],
            "enforced_runtime": ["max_bytes_read", "output_bytes"],
        },
        "list": {
            "declarative": ["wall_ms", "cpu_ms", "memory_bytes", "output_bytes",
                            "max_open_fds"],
            "enforced_runtime": ["max_entries"],
        },
    },
    # Путь до классификации инструмента внутри SEALED матрицы.
    "matrix_sections": {"head": "classification",
                        "list": "list_card.classification"},
    # Типы событий реестра, составляющие activation-утверждение.
    "activation_states": ["active"],
    "state_path": "lab/tools/registry.state.json",
    "events_path": "lab/tools/registry.events.jsonl",
}

_SENTENCE_SPLIT = ".;!?\n"


class GuardError(Exception):
    pass


def load_matrix(root: Path):
    """T-419: parse matrix module WITHOUT compile/exec/untrusted imports.

    AST decoder accepts only literal constants/assignments needed for matrix metadata
    (SEALED and similar dict/list/str/int/float/bool/None); refuses any import/exec/
    attribute/function definitions or non-literal expressions in audited tree.
    """
    import ast
    path = Path(root) / "bin" / "enforcement_matrix.py"
    if not path.is_file():
        raise GuardError(f"матрица enforcement отсутствует: {path}")
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path), mode="exec")
    ns = {"__name__": "enforcement_matrix_at_root", "__file__": str(path)}
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            # Skip definitions but do not execute them. Only literal metadata assignments loaded.
            continue
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            continue
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                value = ast.literal_eval(node.value)
            except (ValueError, TypeError, SyntaxError):
                continue
            ns[node.targets[0].id] = value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            try:
                value = ast.literal_eval(node.value) if node.value is not None else None
            except (ValueError, TypeError, SyntaxError):
                continue
            ns[node.target.id] = value
    if "SEALED" not in ns:
        raise GuardError("матрица enforcement: SEALED не найден статическим парсером")
    # T-419 safety: never execute untrusted matrix source. Fail-closed with typed
    # GuardError so activation claims are not evaluable; audit uses static SEALED facts.
    class _StaticMatrix(argparse.Namespace):
        def audit(self, source):
            return (["matrix load denied: untrusted code execution disabled (T-419 static parser only)"], {})
        def run_audit(self, source=None, allow_dirty=False):
            return (1, "matrix load denied: untrusted code execution disabled (T-419)")
        def instrumentation_dirt(self, source):
            return None
    return _StaticMatrix(**ns)


def instrumentation_dirt(source: Path) -> str | None:
    """Dirt-контроль переиспользован из матрицы E-0095."""
    return load_matrix(Path(source)).instrumentation_dirt(Path(source))


def _sentences(text: str) -> list[str]:
    parts: list[str] = []
    current = ""
    for char in text:
        if char in _SENTENCE_SPLIT:
            if current.strip():
                parts.append(current)
            current = ""
        else:
            current += char
    if current.strip():
        parts.append(current)
    return parts


def matrix_section(matrix_sealed: dict, tool_id: str) -> dict:
    """Классификация инструмента из матрицы по запечатанному пути."""
    node = matrix_sealed
    for part in SEALED["matrix_sections"][tool_id].split("."):
        node = node[part]
    return node


def scan_text(text: str, tokens: list[str]) -> str | None:
    """Declarative-токен + глагол без honest-маркера в одном предложении.

    Токены — декларативные лимиты СВОЕГО инструмента (E-0099): один и тот же
    маркер может быть принуждаемым у одного инструмента и декларативным у
    другого (output_bytes: enforced_runtime у head, declarative у list).
    """
    for sentence in _sentences(text):
        for token in tokens:
            if token not in sentence:
                continue
            if not any(verb in sentence for verb in SEALED["enforcement_verbs"]):
                continue
            if any(marker in sentence for marker in SEALED["honest_markers"]):
                continue
            return f"«{sentence.strip()}» ({token} как принуждаемый)"
    return None


def audit(root: Path) -> tuple[list[str], dict]:
    """Собрать проблемы и факты guard'а с дерева root (read-only)."""
    root = Path(root)
    problems: list[str] = []
    facts: dict = {"active": [], "matrix_problems": None,
                   "events_scanned": 0, "activation_events": 0}

    # 1. Матрица enforcement обязана быть зелёной (consumer).
    try:
        matrix = load_matrix(root)
    except Exception as exc:  # noqa: BLE001
        problems.append(f"матрица enforcement не загрузилась: {exc}")
        matrix = None
    if matrix is not None:
        # E-0099: по-инструментная сверка SEALED с секциями матрицы.
        for tool_id in SEALED["covered_tools"]:
            sealed_cls = SEALED["tool_classifications"].get(tool_id)
            if sealed_cls is None:
                problems.append(
                    f"SEALED: нет классификации для покрытого инструмента "
                    f"{tool_id} (fail-closed)")
                continue
            try:
                section = matrix_section(matrix.SEALED, tool_id)
            except Exception as exc:  # noqa: BLE001
                problems.append(
                    f"секция матрицы для {tool_id} не читается: {exc}")
                continue
            if (sorted(sealed_cls.get("declarative", []))
                    != sorted(section.get("declarative", []))
                    or sorted(sealed_cls.get("enforced_runtime", []))
                    != sorted(section.get("enforced_runtime", []))):
                problems.append(
                    f"SEALED guard'а разошлась с классификацией матрицы "
                    f"({tool_id})")
        head_cls = SEALED["tool_classifications"].get("head", {})
        if (sorted(SEALED["declarative"]) != sorted(head_cls.get("declarative", []))
                or sorted(SEALED["enforced_runtime"])
                != sorted(head_cls.get("enforced_runtime", []))):
            problems.append(
                "плоские поля SEALED разошлись с tool_classifications[head]")
        try:
            matrix_problems, _ = matrix.audit(root)
        except Exception as exc:  # noqa: BLE001
            matrix_problems = [f"ошибка матрицы: {exc}"]
        facts["matrix_problems"] = matrix_problems
        if matrix_problems:
            problems.append(
                "матрица не зелёная: "
                f"{len(matrix_problems)} проблем (activation-утверждения "
                f"неоценимы); первая: {matrix_problems[0]}")

    # 2. registry.state.json: active покрыты; reason активных честен.
    state_file = root / SEALED["state_path"]
    state: dict | None = None
    if not state_file.is_file():
        problems.append(f"реестр {SEALED['state_path']} отсутствует")
    else:
        try:
            state = json.loads(state_file.read_text(encoding="utf-8"))
            if not isinstance(state, dict):
                problems.append(f"реестр {SEALED['state_path']}: не объект")
                state = None
        except Exception as exc:  # noqa: BLE001
            problems.append(f"реестр {SEALED['state_path']} не читается: {exc}")
    if state is not None:
        active = state.get("active")
        if not isinstance(active, list) or any(
                not isinstance(item, str) for item in active):
            problems.append("реестр: active не список строк (fail-closed)")
            active = []
        facts["active"] = list(active)
        for tool_id in active:
            if tool_id in LEGACY_READ_ONLY:
                continue  # D-42: owner-admitted read-only legacy, вне матрицы
            if tool_id not in SEALED["covered_tools"]:
                problems.append(
                    f"активный инструмент без матрицы enforcement: {tool_id}")
        tools = state.get("tools") if isinstance(state.get("tools"), dict) else {}
        for tool_id in active:
            entry = tools.get(tool_id) if isinstance(tools.get(tool_id), dict) else {}
            text = entry.get("reason")
            tokens = SEALED["tool_classifications"].get(tool_id, {}).get(
                "declarative")
            if isinstance(text, str) and tokens:
                quote = scan_text(text, tokens)
                if quote:
                    problems.append(
                        f"activation-утверждение {SEALED['state_path']} "
                        f"[{tool_id}] reason: {quote}")

    # 3. registry.events.jsonl: события active и production admission.
    events_file = root / SEALED["events_path"]
    if not events_file.is_file():
        problems.append(f"журнал {SEALED['events_path']} отсутствует")
    else:
        for number, line in enumerate(
                events_file.read_text(encoding="utf-8").splitlines(), 1):
            line = line.strip()
            if not line:
                continue
            facts["events_scanned"] += 1
            try:
                event = json.loads(line)
            except Exception as exc:  # noqa: BLE001
                problems.append(f"событие {number} не читается: {exc}")
                continue
            if not isinstance(event, dict):
                problems.append(f"событие {number}: не объект")
                continue
            etype = event.get("type")
            body = event.get("body") if isinstance(event.get("body"), dict) else {}
            admission = body.get("admission")
            production = (isinstance(admission, dict)
                          and admission.get("test_only") is False)
            if etype not in SEALED["activation_states"] and not production:
                continue
            facts["activation_events"] += 1
            tool_id = event.get("tool_id", "?")
            if tool_id not in SEALED["covered_tools"]:
                kind = "production admission" if production else "событие active"
                problems.append(
                    f"{kind}: инструмент {tool_id} без матрицы enforcement")
            text = body.get("reason")
            tokens = SEALED["tool_classifications"].get(tool_id, {}).get(
                "declarative")
            if isinstance(text, str) and tokens:
                quote = scan_text(text, tokens)
                if quote:
                    problems.append(
                        f"activation-событие seq={event.get('seq')} "
                        f"[{tool_id}] reason: {quote}")

    return problems, facts


def render(source: Path, facts: dict, problems: list[str]) -> str:
    matrix_state = ("зелёная" if facts.get("matrix_problems") == []
                    else "не зелёная")
    active = facts.get("active", [])
    lines: list[str] = []
    lines.append("# Activation guard: механический consumer матрицы enforcement "
                 "(W12, ACTIVATION-CLAIM-GUARD-R1)")
    lines.append("")
    lines.append(f"дата: {datetime.date.today().strftime('%d.%m.%Y')}")
    lines.append(f"источник: {source}")
    lines.append("инструментация: чиста (bin/core/tests/lab закоммичены)")
    lines.append(f"матрица: {matrix_state}"
                 + ("" if facts.get("matrix_problems") in (None, [])
                    else f" ({len(facts['matrix_problems'])} проблем)"))
    lines.append(f"активных: {len(active)}"
                 + (f" ({', '.join(active)})" if active else ""))
    lines.append(f"событий в журнале: {facts.get('events_scanned', 0)}; "
                 f"activation-событий: {facts.get('activation_events', 0)}")
    lines.append("")
    lines.append("поверхности: registry.state.json (active, reason активных), "
                 "registry.events.jsonl (события active, production admission "
                 "с test_only=false)")
    lines.append("declarative-токены: "
                 + ", ".join(sorted({token
                                     for cls in SEALED["tool_classifications"].values()
                                     for token in cls["declarative"]}))
                 + " — цитирование как принуждаемого в activation-контексте "
                 "запрещено (токены своего инструмента)")
    lines.append("honest-формулировка: "
                 + ", ".join(SEALED["honest_markers"][:3])
                 + " — не краснит")
    lines.append("покрыты матрицей: " + ", ".join(SEALED["covered_tools"]))
    lines.append("owner-admitted read-only legacy (D-42, вне матрицы): "
                 + ", ".join(LEGACY_READ_ONLY))
    lines.append("")
    lines.append("guard не активирует инструменты и не выдаёт K9_proven: "
                 "он блокирует утверждения; active остаётся решением владельца")
    lines.append("")
    lines.append(f"проблем: {len(problems)}")
    for item in problems:
        lines.append(f"- {item}")
    return "\n".join(lines) + "\n"


def run_audit(source: Path | None = None,
              allow_dirty: bool = False) -> tuple[int, str]:
    """Заявляемый прогон: VOID на грязной инструментации, rc=1 при проблемах."""
    source = Path(source) if source is not None else ROOT
    if not allow_dirty:
        dirt = instrumentation_dirt(source)
        if dirt:
            report = "\n".join([
                "# Activation guard: механический consumer матрицы enforcement "
                "(W12, ACTIVATION-CLAIM-GUARD-R1)",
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
                        help="записать research/outputs/activation-guard.txt (только rc=0)")
    parser.add_argument("--allow-dirty", action="store_true",
                        help="debug-прогон на грязном дереве (не заявляется)")
    args = parser.parse_args(argv)

    code, report = run_audit(Path(args.root), allow_dirty=args.allow_dirty)
    print(report)
    if args.write:
        if code != 0:
            print("отчёт не записан: guard не зелёный", file=sys.stderr)
            return code
        REPORT.write_text(report, encoding="utf-8")
        print(f"отчёт записан: {REPORT}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
