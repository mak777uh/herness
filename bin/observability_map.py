#!/usr/bin/env python3
"""Прибор наблюдаемости E-0134 OBSERVABILITY-MAP-R1 (№58, EPI-01, блок Л).

Карта «событие × (генерируется / попадает в журнал / проверяется / есть
отрицательная проба)» — lab/tools/observability-map.json. Прибор не верит
тексту карты: каждую ссылку разрешает по живому дереву.

Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: FAIL.
Fail-closed: нет карты / словаря / прибора = красный, не N/A и не пропуск.

Правила блока Л (эпистемический аудит 06.12), зашитые в прибор:
- второй журнал событий не создаётся: события — HSJ3, аналитика — карта;
- пустая ячейка — только объявленный MonitoringGap {reason, source},
  молчаливый null = красный (область неизвестного обязана быть явной);
- epistemic gap ≠ observability gap: карта фиксирует, ЧТО наблюдаемо и чем
  проверено, а не что истинно.

--check [--root PATH]: словарь decode_event == строкам journal-event
  (обе стороны: нет пропущенных и нет чужих); все ссылки разрешимы; множество
  refusal-кодов карты == grep-множеству S-кодов core-rs; молчаливых null нет;
  печать: строк всего / с полными колонками / MonitoringGap-список.
--self-test: 10 кейсов на синтетическом мини-дереве (8 негативных + 2
  положительных), rc=0 только при 10/10.

Запуск: python3 bin/observability_map.py --check (чистый Python, cargo не нужен).
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = Path("lab/tools/observability-map.json")
LOOPMOD = Path("core-rs/src/loopmod.rs")
COLUMNS = ("generated", "journal", "checked", "negative_probe")
KINDS = ("code", "test", "bin", "experiment", "claim")


def load_map(root: Path) -> dict:
    """Загрузить карту; любой отказ — исключение (fail-closed, не пустой успех)."""
    path = root / MAP_PATH
    if not path.exists():
        raise FileNotFoundError(f"нет карты {MAP_PATH}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != 1 or "rows" not in data:
        raise ValueError("карта: schema 1 и rows обязательны")
    if not isinstance(data["rows"], list) or not data["rows"]:
        raise ValueError("карта: rows пуст или не список")
    return data


def vocabulary(root: Path) -> set[str]:
    """Живой словарь событий decode_event из core-rs/src/loopmod.rs."""
    path = root / LOOPMOD
    if not path.exists():
        raise FileNotFoundError(f"нет {LOOPMOD}")
    src = path.read_text(encoding="utf-8", errors="replace")
    # re.S: тело decode_event многострочное (реальный loopmod.rs и мини-деревья);
    # без него «.» не пересекает \n и словарь не извлекается никогда.
    match = re.search(r"fn decode_event\(.*?\n}", src, re.S)
    if not match:
        raise ValueError("decode_event не найден в loopmod.rs")
    body = match.group(0)
    kinds = set(re.findall(r'"([a-z]+(?:/[a-z-]+)?)" => "\1"', body))
    if not kinds:
        raise ValueError("словарь decode_event пуст")
    return kinds


def refusal_codes(root: Path) -> set[str]:
    """Живое множество S-кодов (S1_SCHEMA и т.п.) из core-rs/src/*.rs."""
    core = root / "core-rs" / "src"
    if not core.exists():
        raise FileNotFoundError("нет core-rs/src")
    found: set[str] = set()
    for path in sorted(core.glob("*.rs")):
        found.update(re.findall(r"\bS\d+_[A-Z_]+", path.read_text(encoding="utf-8", errors="replace")))
    if not found:
        raise ValueError("S-коды не найдены в core-rs")
    return found


def resolve_ref(root: Path, ref: object) -> str | None:
    """Разрешить одну ссылку по дереву; вернуть текст проблемы или None."""
    if not isinstance(ref, dict) or "kind" not in ref or "file" not in ref:
        return "ссылка без kind/file"
    kind, file = ref["kind"], ref["file"]
    if kind not in KINDS:
        return f"неизвестный kind {kind!r}"
    path = root / file
    if kind == "code":
        marker = ref.get("marker")
        if not isinstance(marker, str) or not marker:
            return "code-ссылка без marker"
        if not path.exists():
            return f"нет файла {file}"
        if marker not in path.read_text(encoding="utf-8", errors="replace"):
            return f"маркер не найден в {file}"
        return None
    if kind == "test":
        return None if (root / "tests" / Path(file).name).exists() else f"нет теста tests/{Path(file).name}"
    if kind == "bin":
        return None if (root / "bin" / Path(file).name).exists() else f"нет прибора bin/{Path(file).name}"
    if kind == "experiment":
        registry = root / "lab" / "registry.json"
        if not registry.exists():
            return "нет lab/registry.json"
        ids = {row.get("id") for row in json.loads(registry.read_text(encoding="utf-8"))["experiments"]}
        return None if file in ids else f"эксперимента {file} нет в реестре"
    if kind == "claim":
        claims = root / "CLAIMS.md"
        if not claims.exists():
            return "нет CLAIMS.md"
        return None if f"| {file} |" in claims.read_text(encoding="utf-8", errors="replace") else f"claim {file} не найден"
    return "недостижимо"


def column_state(column: object) -> str:
    """Классифицировать значение колонки: refs | gap | silent."""
    if isinstance(column, list) and column:
        return "refs" if all(isinstance(item, dict) for item in column) else "bad"
    if isinstance(column, dict) and column.get("gap") is True and column.get("reason") and column.get("source"):
        return "gap"
    return "silent"


def check_map(root: Path) -> tuple[list[str], dict]:
    """Полная проверка карты; возвращает (проблемы, сводка)."""
    problems: list[str] = []
    try:
        data = load_map(root)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as error:
        return [f"карта: {error}"], {}
    rows = data["rows"]
    summary = {"rows": len(rows), "full": 0, "gaps": []}

    vocab: set[str] = set()
    codes: set[str] = set()
    try:
        vocab = vocabulary(root)
        codes = refusal_codes(root)
    except (FileNotFoundError, ValueError) as error:
        problems.append(f"живое дерево: {error}")
    map_vocab_ids = {row["id"] for row in rows if row.get("category") == "journal-event"}
    map_code_ids = {row["id"] for row in rows if row.get("category") == "refusal-code"}

    for missing in sorted(vocab - map_vocab_ids):
        problems.append(f"словарь: событие {missing} есть в decode_event, нет строки в карте")
    for extra in sorted(map_vocab_ids - vocab):
        problems.append(f"словарь: строка {extra} не в decode_event (чужой id)")
    for code in sorted(codes - map_code_ids):
        problems.append(f"S-код: {code} в core-rs, нет строки в карте")
    for extra in sorted(map_code_ids - codes):
        problems.append(f"S-код: строка {extra} не в core-rs (чужой код)")

    seen_ids: set[str] = set()
    for row in rows:
        row_id = row.get("id")
        if not row_id or row_id in seen_ids:
            problems.append(f"строка без id или дубль: {row_id!r}")
            continue
        seen_ids.add(row_id)
        full = True
        for column in COLUMNS:
            state = column_state(row.get(column))
            if state == "silent":
                problems.append(f"{row_id}: колонка {column} молчаливо пуста (null/[] — только объявленный gap)")
                full = False
            elif state == "bad":
                problems.append(f"{row_id}: колонка {column} содержит не-ссылки")
                full = False
            elif state == "gap":
                summary["gaps"].append({"event": row_id, "column": column,
                                        "reason": row[column]["reason"], "source": row[column]["source"]})
                full = False
            else:
                for ref in row[column]:
                    issue = resolve_ref(root, ref)
                    if issue:
                        problems.append(f"{row_id}: колонка {column}: {issue}")
                        full = False
        if full:
            summary["full"] += 1
    return problems, summary


def cmd_check(root: Path) -> int:
    """--check: проверка карты живого дерева."""
    problems, summary = check_map(root)
    if summary:
        for gap in summary["gaps"]:
            print(f"[gap] {gap['event']} / {gap['column']}: {gap['reason']} (источник: {gap['source']})")
        print(f"строк: {summary['rows']}; с 4/4 колонками: {summary['full']}; "
              f"MonitoringGap: {len(summary['gaps'])}")
    for problem in problems:
        print(f"[FAIL] {problem}")
    if not problems and summary:
        print(f"[ok] карта наблюдаемости: словарь сверен, ссылки разрешимы, разрывы объявлены ({len(summary['gaps'])})")
    return 1 if problems else 0


def mini_tree(base: Path) -> Path:
    """Синтетическое мини-дерево для --self-test: словарь 2 события, 1 S-код, 1 тест, 1 прибор."""
    root = base / "mini"
    (root / "core-rs" / "src").mkdir(parents=True)
    (root / "lab" / "tools").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "bin").mkdir()
    (root / "core-rs" / "src" / "loopmod.rs").write_text(
        'fn decode_event() {\n    match raw {\n        "run/start" => "run/start",\n'
        '        "tool/call" => "tool/call",\n        "step" => "step",\n        _ => "?",\n    }\n}\n',
        encoding="utf-8")
    (root / "core-rs" / "src" / "head.rs").write_text(
        '// мини\nconst X: &str = "S1_SCHEMA: mini";\n', encoding="utf-8")
    (root / "tests" / "test_mini.py").write_text("# мини-тест\n", encoding="utf-8")
    (root / "bin" / "mini_tool.py").write_text("# мини-прибор\n", encoding="utf-8")
    (root / "lab" / "registry.json").write_text(
        '{"experiments": [{"id": "E-0001"}]}', encoding="utf-8")
    (root / "CLAIMS.md").write_text("| C-0001 | мини |\n", encoding="utf-8")
    return root


def mini_map(root: Path, mutate: str | None = None) -> None:
    """Записать мини-карту; мутации ломают её контролируемым образом."""
    good = {
        "schema": 1,
        "rows": [
            {"id": "run/start", "category": "journal-event",
             "generated": [{"kind": "code", "file": "core-rs/src/loopmod.rs", "marker": '"run/start" => "run/start"'}],
             "journal": [{"kind": "code", "file": "core-rs/src/loopmod.rs", "marker": "fn decode_event"}],
             "checked": [{"kind": "test", "file": "tests/test_mini.py"}, {"kind": "experiment", "file": "E-0001"}],
             "negative_probe": {"gap": True, "reason": "мини: пробы нет", "source": "self-test"}},
            {"id": "tool/call", "category": "journal-event",
             "generated": [{"kind": "code", "file": "core-rs/src/loopmod.rs", "marker": '"tool/call" => "tool/call"'}],
             "journal": [{"kind": "code", "file": "core-rs/src/loopmod.rs", "marker": "fn decode_event"}],
             "checked": [{"kind": "bin", "file": "bin/mini_tool.py"}, {"kind": "claim", "file": "C-0001"}],
             "negative_probe": [{"kind": "test", "file": "tests/test_mini.py"}]},
            {"id": "step", "category": "journal-event",
             "generated": [{"kind": "code", "file": "core-rs/src/loopmod.rs", "marker": '"step" => "step"'}],
             "journal": [{"kind": "code", "file": "core-rs/src/loopmod.rs", "marker": "fn decode_event"}],
             "checked": [{"kind": "test", "file": "tests/test_mini.py"}],
             "negative_probe": {"gap": True, "reason": "мини: пробы нет", "source": "self-test"}},
            {"id": "S1_SCHEMA", "category": "refusal-code",
             "generated": [{"kind": "code", "file": "core-rs/src/head.rs", "marker": "S1_SCHEMA"}],
             "journal": [{"kind": "code", "file": "core-rs/src/head.rs", "marker": "S1_SCHEMA"}],
             "checked": [{"kind": "test", "file": "tests/test_mini.py"}],
             "negative_probe": {"gap": True, "reason": "мини: пробы нет", "source": "self-test"}},
        ],
    }
    if mutate == "missing-event":
        good["rows"] = [row for row in good["rows"] if row["id"] != "step"]
    elif mutate == "foreign-id":
        good["rows"].append({**good["rows"][0], "id": "run/ghost"})
    elif mutate == "bad-code":
        good["rows"][0]["generated"][0]["file"] = "core-rs/src/ghost.rs"
        good["rows"][1]["generated"][0]["marker"] = "маркера нет"
    elif mutate == "bad-test":
        good["rows"][1]["checked"][0]["file"] = "tests/test_ghost.py"
    elif mutate == "silent-null":
        good["rows"][0]["checked"] = []
    elif mutate == "missing-scode":
        good["rows"] = [row for row in good["rows"] if row["id"] != "S1_SCHEMA"]
    path = root / MAP_PATH
    if mutate == "no-map":
        path.unlink(missing_ok=True)
    elif mutate == "broken-json":
        path.write_text("{ rows: [", encoding="utf-8")
    else:
        path.write_text(json.dumps(good, ensure_ascii=False, indent=1), encoding="utf-8")


def cmd_self_test() -> int:
    """--self-test: 10 кейсов (8 негативных + 2 положительных) на мини-дереве."""
    results: list[tuple[bool, str]] = []

    def run(mutate: str | None) -> tuple[list[str], dict]:
        with tempfile.TemporaryDirectory(prefix="obs-map-") as base:
            root = mini_tree(Path(base))
            mini_map(root, mutate=mutate)
            return check_map(root)

    # 2 положительных: валидная мини-карта зелёная (объявленные gaps приняты и посчитаны)
    problems, summary = run(None)
    results.append((not problems, "valid: валидная мини-карта зелёная (словарь, S-коды, ссылки)"))
    results.append((not problems and len(summary.get("gaps", [])) == 3,
                    "valid: объявленные gaps приняты и посчитаны (3)"))
    # 8 негативных
    for red_label, mutate in (
            ("негатив: событие словаря пропало из карты", "missing-event"),
            ("негатив: чужой id", "foreign-id"),
            ("негатив: битая код-ссылка (файла нет и маркер не найден)", "bad-code"),
            ("негатив: тест-ссылка на несуществующий файл", "bad-test"),
            ("негатив: молчаливая пустая колонка", "silent-null"),
            ("негатив: S-код core-rs не покрыт картой", "missing-scode"),
            ("негатив: файл карты отсутствует", "no-map"),
            ("негатив: битый JSON карты", "broken-json")):
        problems, _ = run(mutate)
        results.append((bool(problems), red_label))

    failed = 0
    for flag, label in results:
        print(f"[{'ok' if flag else 'FAIL'}] {label}")
        failed += 0 if flag else 1
    print(f"проверок: {len(results)}; провалов: {failed}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    argv = list(argv if argv is not None else sys.argv[1:])
    root = ROOT
    if "--root" in argv:
        index = argv.index("--root")
        root = Path(argv[index + 1])
        del argv[index:index + 2]
    if "--self-test" in argv:
        return cmd_self_test()
    return cmd_check(root)


if __name__ == "__main__":
    sys.exit(main())
