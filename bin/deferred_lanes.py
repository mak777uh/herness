#!/usr/bin/env python3
"""deferred_lanes — реестр отложенного под прибором (E-0152 DEFERRED-REGISTRY-R1,
задача №72, блок М планов 08.12 §4; docs см. lab/prereg/RESOURCE-GUARD-R1.json).

Зачем: deferred-обязательства (CSLib probe, Mathlib-лейн, Verus+Z3, Kani/CBMC,
TLA+/TLC, Catala, seL4-предметы изучения и пр.) жили прозой в планах — правило
«взято = пин записан, отложено = ни один байт не скачан» не было машино-проверяемым.
Реестр lab/deferred.jsonl (append-only) превращает планы в данные: каждая строка
— один отложенный лейн с ЧЕТЫРЬМЯ обязательными полями:

  lane            — идентификатор лейна (уникален);
  pin             — обязательство-пин (версия/ревизия/состав; НЕ утверждение
                    об установке: «pin релиза при разблокировке» валиден, статус
                    «установлено» — смысловая ошибка реестра);
  unblock_trigger — условие разблокировки (ресурсы и/или явная команда владельца);
  cost_estimate   — оценка цены разблокировки.

Отсутствие любого поля, пустое значение, дубль lane, битая JSON-строка,
не-объект — RED (fail-closed, «не пропуск»). Пустой файл — FAIL, не N/A:
пустой реестр не бывает, минимальный состав лейнов фиксирован планами.
Прибор ничего не скачивает и не записывает в реестр (только читает).

Область прибора (J-01/ADR-0063): domain: registry; quantifier: ∀; empty: FAIL.
Что НЕ делает: append-only (отсутствие удалений/правок строк) — процессное
правило среза, прибор проверяет валидность полей и уникальность, НЕ историю
git; исторический аудит — вне среза; порог unblock_trigger НЕ вычисляется
(это условие для человека/владельца, данные, не код).

    python3 bin/deferred_lanes.py --check [--file PATH]   # rc=0/1
    python3 bin/deferred_lanes.py --self-test             # 10 мутантов
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FILE = ROOT / "lab" / "deferred.jsonl"
REQUIRED_FIELDS = ("lane", "pin", "unblock_trigger", "cost_estimate")


def problems(path: Path) -> tuple[list[str], int, int]:
    """Проверка реестра: (список проблем, число строк, строк с полностью валидными полями)."""
    found: list[str] = []
    if not path.exists():
        return [f"{path}: файла нет — реестр обязан существовать"], 0, 0
    text = path.read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return [f"{path}: пуст — empty: FAIL (минимальный состав лейнов фиксирован планами)"], 0, 0
    seen: set[str] = set()
    ok_lines = 0
    for index, line in enumerate(lines, start=1):
        line_ok = True
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            found.append(f"строка {index}: не JSON ({exc.msg})")
            continue
        if not isinstance(row, dict):
            found.append(f"строка {index}: не объект ({type(row).__name__})")
            continue
        for field in REQUIRED_FIELDS:
            value = row.get(field)
            if value is None:
                found.append(f"строка {index}: нет поля {field}")
                line_ok = False
            elif not isinstance(value, str) or not value.strip():
                found.append(f"строка {index}: поле {field} пустое или не строка")
                line_ok = False
        lane = row.get("lane")
        if isinstance(lane, str) and lane.strip():
            if lane in seen:
                found.append(f"строка {index}: дубль lane {lane!r}")
                line_ok = False
            seen.add(lane)
        if line_ok:
            ok_lines += 1
    return found, len(lines), ok_lines


def check(path: Path) -> int:
    found, count, ok_lines = problems(path)
    for problem in found:
        print(f"[FAIL] {problem}")
    dupl = sum(1 for p in found if "дубль" in p)
    print(f"лейнов: {count}; полей ок: {ok_lines}; дублей: {dupl}; проблем: {len(found)}")
    return 1 if found else 0


def _green_manifest(directory: Path) -> Path:
    path = directory / "deferred.jsonl"
    rows = [
        {"lane": "example-a", "pin": "rev=v1.2.3", "unblock_trigger": "RAM >= 4 GB", "cost_estimate": "сборка"},
        {"lane": "example-b", "pin": "pin релиза при разблокировке", "unblock_trigger": "команда владельца", "cost_estimate": "MB"},
        {"lane": "example-c", "pin": "rev=abc", "unblock_trigger": "диск >= 12 GB", "cost_estimate": "GB"},
    ]
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    return path


def self_test() -> int:
    """10 мутантов на tmp-песочнице; живое дерево не трогается. rc=0 iff 10/10."""
    results: list[tuple[bool, str]] = []

    def run_mutant(name: str, writer) -> None:
        with tempfile.TemporaryDirectory(prefix="dl-case-") as tmp:
            path = Path(tmp) / "deferred.jsonl"
            writer(path)
            found, _count, _ok = problems(path)
            results.append((bool(found), f"{name}: RED ({len(found)} проблем)"))

    # 1. зелёный манифест + детерминизм (problems стабильна)
    with tempfile.TemporaryDirectory(prefix="dl-green-") as tmp:
        green = _green_manifest(Path(tmp))
        found1, count1, ok1 = problems(green)
        found2, count2, ok2 = problems(green)
        results.append((not found1 and not found2 and count1 == count2 == 3 and ok1 == ok2 == 3,
                        f"зелёный 3 лейна + детерминизм: {count1}/3, полей ок {ok1}/3, проблем {len(found1)}"))

    # 2-5. нет каждого из четырёх полей
    for field in REQUIRED_FIELDS:
        def drop_field(path: Path, field=field) -> None:
            rows = [
                {"lane": "x1", "pin": "rev=1", "unblock_trigger": "t", "cost_estimate": "c"},
                {"lane": "x2", "pin": "rev=2", "unblock_trigger": "t", "cost_estimate": "c"},
            ]
            del rows[0][field]
            path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        run_mutant(f"нет-поля-{field}", drop_field)

    # 6. пустое значение поля
    def empty_value(path: Path) -> None:
        rows = [{"lane": "x", "pin": "   ", "unblock_trigger": "t", "cost_estimate": "c"}]
        path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    run_mutant("пустое-значение", empty_value)

    # 7. битая JSON-строка
    def bad_json(path: Path) -> None:
        path.write_text('{"lane": "x", "pin": "p"\n', encoding="utf-8")
    run_mutant("битая-JSON-строка", bad_json)

    # 8. дубль lane
    def dup_lane(path: Path) -> None:
        rows = [
            {"lane": "same", "pin": "rev=1", "unblock_trigger": "t", "cost_estimate": "c"},
            {"lane": "same", "pin": "rev=2", "unblock_trigger": "t", "cost_estimate": "c"},
        ]
        path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    run_mutant("дубль-lane", dup_lane)

    # 9. пустой файл — empty: FAIL
    def empty_file(path: Path) -> None:
        path.write_text("", encoding="utf-8")
    run_mutant("пустой-файл-FAIL", empty_file)

    # 10. не-объект JSON (массив)
    def not_object(path: Path) -> None:
        path.write_text('["lane", "pin"]\n', encoding="utf-8")
    run_mutant("не-объект-JSON", not_object)

    failed = sum(0 if flag else 1 for flag, _ in results)
    for flag, message in results:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(results)}; провалов: {failed}")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Реестр отложенного под прибором")
    parser.add_argument("--check", action="store_true", help="проверить lab/deferred.jsonl (rc=0/1)")
    parser.add_argument("--file", default=str(DEFAULT_FILE), help="путь к реестру (по умолчанию lab/deferred.jsonl)")
    parser.add_argument("--self-test", action="store_true", help="10 мутантов на песочнице")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.check:
        return check(Path(args.file))
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
