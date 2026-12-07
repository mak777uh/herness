#!/usr/bin/env python3
"""E-0139 EXISTENCE-MAP-R1 (№38, блок J, M1, P0): карта существования.

Контракт schema 1: entry_id EX-NNNN (уникальный), function (непустое —
критическая функция), components [{name, ref}] — непустой список
необходимых компонентов, mechanisms [{name, ref}] — непустой список
поддерживающих механизмов, evidence [{kind ∈ test/experiment/artifact/
claim/run, ref, note}], cycle_closure ∈ {CLOSED, DRAWN} — какие циклы
реально замкнуты (CLOSED: свидетельства есть), какие только нарисованы
(DRAWN: честно без свидетельств), failure_scenario и recovery_scenario —
проверяемые сценарии отказа и восстановления, обязательны и непусты
(приёмка этапа 0), limitations (непустой список).

Правила R1–R6 (этап 0 программы J): R1 приёмка — у каждой критической
функции проверяемый сценарий отказа и восстановления: отсутствие или
пустое failure_scenario/recovery_scenario — красный; R2 доказанное
отделено от предположений: CLOSED без evidence красный (нарисованный
цикл не выдаётся за замкнутый), DRAWN с evidence красный (свидетельства
есть — «только нарисован» ложен); R3 components и mechanisms непустые,
каждый ref — идентификатор, не команда (command substitution красные): функция без
компонентов — не карта существования; R4 вердикт-поля FORBIDDEN_VERDICTS
(violation_absent/proven_absent/absence_proven/no_violation/verdict_pass)
красные — карта классифицирует существование, не выносит вердикт о
нарушениях; R5 поля прав FORBIDDEN_RIGHTS (allowed/permissions/authorize/
authorization/may/can_run/rights/grants) красные — карта не полномочие;
R6 прибор читает, не действует: сценарии и refs — идентификаторы, прибор
их не исполняет и записей не пишет (второго журнала нет).

Запись запечатана sha256-сайдкаром («hex\\n»): изменение после
запечатывания или отсутствие печати — красный. Пустая директория —
красный, не N/A.

Запуск: python3 bin/existence_map.py --self-test
        python3 bin/existence_map.py --check [ПУТЬ=lab/existence]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

CLOSURES = ("CLOSED", "DRAWN")
EVIDENCE_KINDS = ("test", "experiment", "artifact", "claim", "run")
MANDATORY = ("entry_id", "function", "components", "mechanisms",
             "cycle_closure", "failure_scenario", "recovery_scenario",
             "limitations")
FORBIDDEN_RIGHTS = {"allowed", "permissions", "authorize", "authorization", "may",
                    "can_run", "rights", "grants"}
FORBIDDEN_VERDICTS = {"violation_absent", "proven_absent", "absence_proven",
                      "no_violation", "verdict_pass"}
ID_RE = re.compile(r"^EX-\d{4,}$")
COMMAND_META = ("$(", "`")

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def seal_of(path: Path) -> str | None:
    """sha256-печать из сайдкара <file>.sha256 (hex + \\n) или None."""
    sidecar = path.parent / (path.name + ".sha256")
    if not sidecar.is_file():
        return None
    text = sidecar.read_text(encoding="utf-8", errors="replace").strip()
    return text or None


def _ref_list_problems(data: dict, field: str, problems: list[str]) -> None:
    """components/mechanisms: непустой список {name, ref}; ref — идентификатор, не команда (R3)."""
    items = data.get(field)
    if not isinstance(items, list) or not items:
        problems.append(f"{field} — непустой список (R3): функция без компонентов/механизмов — не карта")
        return
    for item in items:
        if not (isinstance(item, dict)
                and isinstance(item.get("name"), str) and item.get("name", "").strip()
                and isinstance(item.get("ref"), str) and item.get("ref", "").strip()):
            problems.append(f"{field}: каждый элемент {name+ref} — name и ref непустые (R3)")
            return
        ref = item["ref"]
        if any(meta in ref for meta in COMMAND_META):
            problems.append(f"{field}: ref — идентификатор, не команда (R6)")
            return


def entry_problems(data: object, seen_ids: set[str]) -> tuple[list[str], int, int, int]:
    """Проблемы записи против schema 1 + счётчики прав-полей, вердикт-полей, нарушений приёмки."""
    if not isinstance(data, dict):
        return ["запись не является JSON-объектом"], 0, 0, 0
    problems: list[str] = []
    rights = 0
    verdicts = 0
    acceptance = 0
    for field in sorted(FORBIDDEN_RIGHTS):
        if field in data:
            rights += 1
            problems.append(f"поле прав {field!r} — карта не полномочие (R5)")
    for field in sorted(FORBIDDEN_VERDICTS):
        if field in data:
            verdicts += 1
            problems.append(f"вердикт-поле {field!r} — карта классифицирует существование, "
                            "не вердикт о нарушениях (R4)")
    for field in MANDATORY:
        if field not in data:
            problems.append(f"нет обязательного поля {field}")
    eid = data.get("entry_id")
    if not isinstance(eid, str) or not ID_RE.match(eid):
        problems.append("entry_id обязан быть вида EX-NNNN")
    elif eid in seen_ids:
        problems.append(f"entry_id {eid} не уникален")
    else:
        seen_ids.add(eid)
    fn = data.get("function")
    if not isinstance(fn, str) or not fn.strip():
        problems.append("function — непустая критическая функция")
    _ref_list_problems(data, "components", problems)
    _ref_list_problems(data, "mechanisms", problems)
    evidence = data.get("evidence", [])
    if evidence is None:
        evidence = []
    if not isinstance(evidence, list):
        problems.append("evidence — список свидетельств")
        evidence = []
    else:
        for item in evidence:
            if not (isinstance(item, dict) and item.get("kind") in EVIDENCE_KINDS
                    and isinstance(item.get("ref"), str) and item.get("ref", "").strip()
                    and isinstance(item.get("note"), str)):
                problems.append("evidence: kind ∈ test/experiment/artifact/claim/run, "
                                "ref непустая, note — строка")
                break
    closure = data.get("cycle_closure")
    if closure not in CLOSURES:
        problems.append(f"cycle_closure ∈ {CLOSURES} — какие циклы реально замкнуты, "
                        "какие только нарисованы")
    elif closure == "CLOSED":
        if not evidence:
            problems.append("R2: CLOSED без evidence — нарисованный цикл не выдаётся "
                            "за замкнутый")
    elif closure == "DRAWN":
        if evidence:
            problems.append("R2: DRAWN с evidence — свидетельства есть, «только нарисован» "
                            "ложен: перекрась в CLOSED или убери свидетельства")
    for field in ("failure_scenario", "recovery_scenario"):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            acceptance += 1
            problems.append(f"R1: {field} — проверяемый сценарий "
                            f"{'отказа' if field == 'failure_scenario' else 'восстановления'} "
                            "обязателен (приёмка этапа 0)")
        elif any(meta in value for meta in COMMAND_META):
            acceptance += 1
            problems.append(f"R1: {field} — идентификатор/описание пробы, не команда (R6)")
    lims = data.get("limitations")
    if not (isinstance(lims, list) and lims
            and all(isinstance(x, str) and x.strip() for x in lims)):
        problems.append("limitations — непустой список строк")
    return problems, rights, verdicts, acceptance


def check_dir(path: Path) -> int:
    if not path.is_dir():
        print(f"[FAIL] {path} не является директорией (fail-closed, не N/A)", file=sys.stderr)
        return 1
    files = sorted(p for p in path.glob("*.json") if not p.name.endswith(".sha256"))
    if not files:
        print(f"[FAIL] в {path} нет записей EX (fail-closed, не N/A)", file=sys.stderr)
        return 1
    seen: set[str] = set()
    problems: list[str] = []
    rights = 0
    verdicts = 0
    acceptance = 0
    counts = {c: 0 for c in CLOSURES}
    for f in files:
        digest = seal_of(f)
        if digest is None:
            problems.append(f"{f.name}: нет sha256-печати (не запечатан)")
        elif digest != hashlib.sha256(f.read_bytes()).hexdigest():
            problems.append(f"{f.name}: файл изменён после запечатывания (печать не сходится)")
        try:
            data = json.loads(f.read_text(encoding="utf-8", errors="replace"))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            problems.append(f"{f.name}: битый JSON ({error})")
            continue
        rec_problems, r, v, a = entry_problems(data, seen)
        problems.extend(f"{f.name}: {p}" for p in rec_problems)
        rights += r
        verdicts += v
        acceptance += a
        if isinstance(data, dict) and data.get("cycle_closure") in counts:
            counts[data["cycle_closure"]] += 1
    if problems:
        for p in problems:
            print(f"[FAIL] {p}", file=sys.stderr)
        return 1
    print(f"записей: {len(files)}; замкнутость: CLOSED={counts['CLOSED']}, DRAWN={counts['DRAWN']}")
    print(f"нарушений приёмки (R1): {acceptance}; прав-полей: {rights}; вердикт-полей: {verdicts}")
    print("[ok] карта существования: приёмка этапа 0 выполнена (failure/recovery сценарии "
          "у каждой функции), CLOSED с evidence, DRAWN честно пуст (R2), components/"
          "mechanisms непустые (R3), поля прав и вердикт-поля отсутствуют (R4/R5), "
          "печати сходятся")
    return 0


# --- --self-test (10 кейсов на песочнице) ---------------------------------

def base_entry(eid: str = "EX-0001", closure: str = "CLOSED") -> dict:
    r: dict = {
        "entry_id": eid,
        "function": "критическая функция песочницы",
        "components": [
            {"name": "компонент песочницы 1", "ref": "bin/sequence_dataset.py"},
            {"name": "компонент песочницы 2", "ref": "lab/prereg/UNCERTAINTY-TAXONOMY-R1.json"},
        ],
        "mechanisms": [
            {"name": "механизм песочницы", "ref": "bin/seal.py verify-all"},
        ],
        "cycle_closure": closure,
        "failure_scenario": "сценарий отказа песочницы: инвариант ловится негативной пробой",
        "recovery_scenario": "сценарий восстановления песочницы: reseal по контенту + прогон",
        "limitations": ["оценка песочницы self-test"],
    }
    if closure == "CLOSED":
        r["evidence"] = [
            {"kind": "test", "ref": "tests/sandbox",
             "note": "прогон песочницы"},
        ]
    return r


def put(d: Path, entry: dict, name: str | None = None) -> Path:
    p = d / (name or (str(entry.get("entry_id", "EX-0001")) + ".json"))
    p.write_text(json.dumps(entry, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    Path(str(p) + ".sha256").write_text(
        hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
    return p


def self_test() -> int:
    with tempfile.TemporaryDirectory(prefix="ex-selftest-") as base:
        box = Path(base)

        def sandbox(case: str) -> Path:
            d = box / case
            d.mkdir(parents=True)
            return d

        # 1. valid: полная запись CLOSED с evidence → check зелёный
        d = sandbox("c01")
        put(d, base_entry())
        check(check_dir(d) == 0, "valid: полная запись CLOSED с evidence → check зелёный")

        # 2. valid: DRAWN без evidence → зелёный (честно нарисованный цикл)
        d = sandbox("c02")
        put(d, base_entry(closure="DRAWN"))
        check(check_dir(d) == 0,
              "valid: DRAWN без evidence → зелёный (честно нарисованный цикл)")

        # 3. негатив: CLOSED без evidence → red (R2)
        d = sandbox("c03")
        entry = base_entry()
        entry["evidence"] = []
        put(d, entry)
        check(check_dir(d) != 0, "негатив: CLOSED без evidence → red (R2)")

        # 4. негатив: DRAWN с evidence → red (R2)
        d = sandbox("c04")
        entry = base_entry(closure="DRAWN")
        entry["evidence"] = [{"kind": "test", "ref": "tests/sandbox",
                              "note": "прогон песочницы"}]
        put(d, entry)
        check(check_dir(d) != 0, "негатив: DRAWN с evidence → red (R2)")

        # 5. негатив: нет failure_scenario → red (R1)
        d = sandbox("c05")
        entry = base_entry()
        entry.pop("failure_scenario")
        put(d, entry)
        check(check_dir(d) != 0, "негатив: нет failure_scenario → red (R1)")

        # 6. негатив: нет recovery_scenario → red (R1)
        d = sandbox("c06")
        entry = base_entry()
        entry.pop("recovery_scenario")
        put(d, entry)
        check(check_dir(d) != 0, "негатив: нет recovery_scenario → red (R1)")

        # 7. негатив: components пуст → red (R3)
        d = sandbox("c07")
        entry = base_entry()
        entry["components"] = []
        put(d, entry)
        check(check_dir(d) != 0, "негатив: components пуст → red (R3)")

        # 8. негатив: поле прав allowed → red (R5)
        d = sandbox("c08")
        entry = base_entry()
        entry["allowed"] = True
        put(d, entry)
        check(check_dir(d) != 0, "негатив: поле прав allowed → red (R5)")

        # 9. негатив: битый JSON записи → red
        d = sandbox("c09")
        p = d / "EX-0001.json"
        p.write_text('{"entry_id": "EX-0001", "components":', encoding="utf-8")
        Path(str(p) + ".sha256").write_text(
            hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
        check(check_dir(d) != 0, "негатив: битый JSON записи → red")

        # 10. негатив: дубликат entry_id → red
        d = sandbox("c10")
        put(d, base_entry())
        put(d, base_entry(eid="EX-0001"), name="EX-0002.json")
        check(check_dir(d) != 0, "негатив: дубликат entry_id → red")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="карта существования (E-0139): --check [ПУТЬ] / --self-test")
    parser.add_argument("--check", nargs="?", const="lab/existence", default=None,
                        metavar="ПУТЬ",
                        help="проверить директорию записей EX (по умолчанию lab/existence)")
    parser.add_argument("--self-test", action="store_true",
                        help="10 кейсов на песочнице (2 позитивных + 8 негативных)")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.check is not None:
        return check_dir(Path(args.check))
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
