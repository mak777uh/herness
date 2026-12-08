#!/usr/bin/env python3
"""E-0145 EVSI-QUEUE-R1 (№44, M2/долг NC-011): очередь по ценности информации.

Контракт schema 1: task_id EVSI-NNNN (уникальный), task {name непустое,
description непустое}, unknown_removed (непустое — какое неизвестное
устраняет), decision_enabled (непустое — какое решение станет возможным),
p_flip (число 0 < x <= 1 — оценка вероятности изменить решение, запечатана
ДО калибровки), impact > 0, cost > 0, hard_constraint ∈ {none, safety,
owner, mandatory_debt}, result_source (строка: непустая = результат уже
получаем из существующего артефакта → задача не создаётся → запись красная),
calibration {observed_decision_changed ∈ {yes, no, pending}} — факт
калибровки рядом с оценкой, НЕ свёртка, limitations (непустой список).

Priority = p_flip × impact / cost — КАЛЬКУЛЯЦИЯ прибора (--rank), не поле
записи: hand-written priority красный (R6). Жёсткие ограничения —
ОГРАНИЧЕНИЯ очереди, НЕ слагаемые score (R2): запись с hard_constraint ≠
none ОБЯЗАНА идти без p_flip/impact/cost (blocking, не ранжируется),
порядок печати: safety → owner → mandatory_debt, внутри по task_id,
затем ранжируемые по убыванию priority, tie-break по task_id.

Правила: R1 приёмка (поля, диапазоны, перечисления, уникальность id);
R2 антигейминг (принцип 10) — score-поля FORBIDDEN_SCORES
(score/total/aggregate/index/composite/weighted_sum/rating) и компенсации
FORBIDDEN_COMPENSATION (compensation/compensate/tradeoff/offset/substitute)
красные: низкая стоимость НЕ компенсирует потерю ограничения, калибровка
НЕ подгонка (p_flip запечатан, факт рядом); R3 прибор читает, не действует —
записи не пишет, ссылки не исполняет (result_source — идентификатор, не
команда), command substitution в текстовых полях красная; R4 вердикт-поля
FORBIDDEN_VERDICTS (violation_absent/proven_absent/absence_proven/
no_violation/verdict_pass) красные — запись не вердикт о ценности; R5 поля
прав FORBIDDEN_RIGHTS (allowed/permissions/authorize/authorization/may/
can_run/rights/grants) красные; R6 калькуляция одна и детерминированная —
priority считается из запечатанных полей, повторный --rank того же входа
даёт тот же порядок, прибор файлы не модифицирует, пустая директория
красная, не N/A.

Запись запечатана sha256-сайдкаром: изменение после запечатывания или
отсутствие печати — красный.

Запуск: python3 bin/evsi_queue.py --self-test
        python3 bin/evsi_queue.py --check [ПУТЬ=lab/evsi]
        python3 bin/evsi_queue.py --rank [ПУТЬ=lab/evsi]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

CONSTRAINTS = ("none", "safety", "owner", "mandatory_debt")
BLOCKING_ORDER = ("safety", "owner", "mandatory_debt")
CALIBRATION = ("yes", "no", "pending")
SCORE_FIELDS = ("score", "total", "aggregate", "index", "composite",
                "weighted_sum", "rating", "priority")
FORBIDDEN_COMPENSATION = {"compensation", "compensate", "tradeoff", "offset",
                          "substitute"}
FORBIDDEN_RIGHTS = {"allowed", "permissions", "authorize", "authorization",
                    "may", "can_run", "rights", "grants"}
FORBIDDEN_VERDICTS = {"violation_absent", "proven_absent", "absence_proven",
                      "no_violation", "verdict_pass"}
ID_RE = re.compile(r"^EVSI-\d{4,}$")
CMD_SUB_RE = re.compile(r"\$\(|`")
TEXT_FIELDS = ("name", "description", "unknown_removed", "decision_enabled",
               "result_source")

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def seal_of(path: Path) -> str | None:
    """sha256-печать из сайдкара <file>.sha256 (hex + newline) или None."""
    sidecar = path.parent / (path.name + ".sha256")
    if not sidecar.is_file():
        return None
    text = sidecar.read_text(encoding="utf-8", errors="replace").strip()
    return text or None


def _num(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def record_problems(data: object, seen_ids: set[str]) -> tuple[list[str], int, int, int]:
    """Проблемы записи против контракта + счётчики полей."""
    if not isinstance(data, dict):
        return ["запись не является JSON-объектом"], 0, 0, 0
    problems: list[str] = []
    scores = 0
    rights = 0
    verdicts = 0
    for field in SCORE_FIELDS:
        if field in data:
            scores += 1
            problems.append(f"score-поле {field!r} — калькуляция прибором на --rank, "
                            "не поле записи (R2/R6)")
    for field in sorted(FORBIDDEN_COMPENSATION):
        if field in data:
            scores += 1
            problems.append(f"компенсация {field!r} — низкая стоимость не "
                            "компенсирует потерю ограничения (R2)")
    for field in sorted(FORBIDDEN_RIGHTS):
        if field in data:
            rights += 1
            problems.append(f"поле прав {field!r} — запись не полномочие (R5)")
    for field in sorted(FORBIDDEN_VERDICTS):
        if field in data:
            verdicts += 1
            problems.append(f"вердикт-поле {field!r} — запись не вердикт о "
                            "ценности (R4)")
    tid = data.get("task_id")
    if not isinstance(tid, str) or not ID_RE.match(tid):
        problems.append("task_id обязан быть вида EVSI-NNNN")
    elif tid in seen_ids:
        problems.append(f"task_id {tid} не уникален")
    else:
        seen_ids.add(tid)
    task = data.get("task")
    if not (isinstance(task, dict) and isinstance(task.get("name"), str)
            and task.get("name", "").strip()
            and isinstance(task.get("description"), str)
            and task.get("description", "").strip()):
        problems.append("task: name и description — непустые строки")
    for field in ("unknown_removed", "decision_enabled"):
        if not isinstance(data.get(field), str) or not data.get(field, "").strip():
            problems.append(f"{field} — непустая строка (док §6: задача обязана "
                            "объяснять неизвестное и решение)")
    constraint = data.get("hard_constraint")
    if constraint not in CONSTRAINTS:
        problems.append("hard_constraint ∈ {none, safety, owner, mandatory_debt}")
    p_flip = _num(data.get("p_flip"))
    impact = _num(data.get("impact"))
    cost = _num(data.get("cost"))
    if isinstance(constraint, str) and constraint in BLOCKING_ORDER:
        if p_flip is not None or impact is not None or cost is not None:
            problems.append("blocking-запись (hard_constraint ≠ none) с "
                            "p_flip/impact/cost — жёсткие ограничения не "
                            "слагаемые score (R2)")
    else:
        if p_flip is None:
            problems.append("ранжируемая запись без p_flip (R1)")
        elif not (0 < p_flip <= 1):
            problems.append("p_flip ∈ (0, 1] — оценка вероятности изменить решение")
        if impact is None or impact <= 0:
            problems.append("impact > 0 (R1)")
        if cost is None or cost <= 0:
            problems.append("cost > 0 (R1)")
    source = data.get("result_source", "")
    if not isinstance(source, str):
        problems.append("result_source — строка")
        source = ""
    elif source.strip():
        problems.append("result_source непустое — результат уже получаем из "
                         "существующего артефакта, задача не создаётся (док §6)")
    calibration = data.get("calibration")
    if not (isinstance(calibration, dict)
            and calibration.get("observed_decision_changed") in CALIBRATION):
        problems.append("calibration.observed_decision_changed ∈ {yes, no, pending}")
    lims = data.get("limitations")
    if not (isinstance(lims, list) and lims
            and all(isinstance(x, str) and x.strip() for x in lims)):
        problems.append("limitations — непустой список строк")
    for field in TEXT_FIELDS:
        value = data.get(field)
        if field == "result_source":
            continue
        if isinstance(value, str) and CMD_SUB_RE.search(value):
            problems.append(f"command substitution в {field!r} — прибор читает, "
                            "не действует (R3)")
    if isinstance(task, dict):
        for key, value in task.items():
            if isinstance(value, str) and CMD_SUB_RE.search(value):
                problems.append(f"command substitution в task.{key!r} (R3)")
    return problems, scores, rights, verdicts


def _load_dir(path: Path) -> list[tuple[Path, dict]] | int:
    if not path.is_dir():
        print(f"[FAIL] {path} не является директорией (fail-closed, не N/A)",
              file=sys.stderr)
        return 1
    files = sorted(p for p in path.glob("*.json") if not p.name.endswith(".sha256"))
    if not files:
        print(f"[FAIL] в {path} нет записей EVSI (fail-closed, не N/A)",
              file=sys.stderr)
        return 1
    seen: set[str] = set()
    problems: list[str] = []
    records: list[tuple[Path, dict]] = []
    for f in files:
        digest = seal_of(f)
        if digest is None:
            problems.append(f"{f.name}: нет sha256-печати (не запечатан)")
        elif digest != hashlib.sha256(f.read_bytes()).hexdigest():
            problems.append(f"{f.name}: файл изменён после запечатывания "
                            "(печать не сходится)")
        try:
            data = json.loads(f.read_text(encoding="utf-8", errors="replace"))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            problems.append(f"{f.name}: битый JSON ({error})")
            continue
        rec_problems, _s, _r, _v = record_problems(data, seen)
        problems.extend(f"{f.name}: {p}" for p in rec_problems)
        if isinstance(data, dict) and rec_problems == []:
            records.append((f, data))
    if problems:
        for p in problems:
            print(f"[FAIL] {p}", file=sys.stderr)
        return 1
    return records


def check_dir(path: Path) -> int:
    loaded = _load_dir(path)
    if isinstance(loaded, int):
        return loaded
    records = loaded
    blocking = {c: 0 for c in BLOCKING_ORDER}
    ranked = 0
    for _f, data in records:
        constraint = data.get("hard_constraint")
        if constraint in blocking:
            blocking[constraint] += 1
        else:
            ranked += 1
    blocking_text = "; ".join(f"{c}={blocking[c]}" for c in BLOCKING_ORDER
                             if blocking[c])
    print(f"записей: {len(records)}; blocking: {blocking_text or '0'}; "
          f"ранжируемых: {ranked}")
    print("score-полей: 0; компенсаций: 0; прав-полей: 0; вердикт-полей: 0")
    print("[ok] очередь по ценности информации: записи валидны, ограничения "
          "вне score, печати сходятся")
    return 0


def priority_of(data: dict) -> float:
    return round(float(data["p_flip"]) * float(data["impact"]) / float(data["cost"]), 6)


def rank_dir(path: Path) -> int:
    loaded = _load_dir(path)
    if isinstance(loaded, int):
        return loaded
    records = loaded
    blocking: list[tuple[str, str, dict]] = []
    ranked: list[tuple[float, str, dict]] = []
    for _f, data in records:
        constraint = data.get("hard_constraint")
        if constraint in BLOCKING_ORDER:
            blocking.append((constraint, str(data["task_id"]), data))
        else:
            ranked.append((priority_of(data), str(data["task_id"]), data))
    queue: list[tuple[str, str, float | None]] = []
    for constraint in BLOCKING_ORDER:
        for _c, tid, _d in sorted((b for b in blocking if b[0] == constraint),
                                  key=lambda b: b[1]):
            queue.append((tid, constraint, None))
    for priority, tid, _d in sorted(ranked, key=lambda r: (-r[0], r[1])):
        queue.append((tid, "none", priority))
    print(f"очередь: записей {len(records)}, blocking {len(blocking)}, "
          f"ранжируемых {len(ranked)}")
    for position, (tid, constraint, priority) in enumerate(queue, start=1):
        if priority is None:
            print(f"{position}. {tid} [blocking: {constraint}]")
        else:
            print(f"{position}. {tid} priority={priority:.6f}")
    print("[ok] --rank: порядок вычислен из запечатанных полей, файлы не "
          "изменены (R6: детерминированная калькуляция)")
    return 0


# --- --self-test (10 кейсов на песочнице) ---------------------------------

def base_record(tid: str = "EVSI-0001") -> dict:
    return {
        "task_id": tid,
        "task": {
            "name": "задача песочницы",
            "description": "описание задачи песочницы self-test",
        },
        "unknown_removed": "неизвестное песочницы",
        "decision_enabled": "решение песочницы",
        "p_flip": 0.5,
        "impact": 2.0,
        "cost": 1.0,
        "hard_constraint": "none",
        "result_source": "",
        "calibration": {"observed_decision_changed": "pending"},
        "limitations": ["оценка песочницы self-test"],
    }


def blocking_record(tid: str = "EVSI-0009") -> dict:
    r = base_record(tid)
    r.pop("p_flip")
    r.pop("impact")
    r.pop("cost")
    r["hard_constraint"] = "safety"
    return r


def write_record(d: Path, record: dict) -> Path:
    p = d / (str(record.get("task_id", "EVSI-0001")) + ".json")
    p.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n",
                 encoding="utf-8")
    Path(str(p) + ".sha256").write_text(
        hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
    return p


def self_test() -> int:
    with tempfile.TemporaryDirectory(prefix="evsi-selftest-") as base:
        box = Path(base)

        def sandbox(case: str) -> Path:
            d = box / case
            d.mkdir(parents=True)
            return d

        # 1. valid: ранжируемая + blocking записи → check зелёный
        d = sandbox("c01")
        write_record(d, base_record())
        write_record(d, blocking_record())
        check(check_dir(d) == 0,
              "valid: ранжируемая + blocking записи → check зелёный")

        # 2. valid: --rank детерминирован (blocking вперёд, priority считен)
        d = sandbox("c02")
        write_record(d, base_record())
        write_record(d, blocking_record())
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = rank_dir(d)
        out = buf.getvalue()
        ok = (rc == 0 and "1. EVSI-0009 [blocking: safety]" in out
              and "2. EVSI-0001 priority=1.000000" in out)
        check(ok, "valid: --rank blocking вперёд, priority=1.000000, "
                  "детерминирован (R6)")

        # 3. негатив: blocking-запись с p_flip → red (R2: ограничения не слагаемые)
        d = sandbox("c03")
        record = blocking_record()
        record["p_flip"] = 0.5
        write_record(d, record)
        check(check_dir(d) != 0,
              "негатив: blocking-запись с p_flip → red (R2)")

        # 4. негатив: hand-written поле priority → red (R6)
        d = sandbox("c04")
        record = base_record()
        record["priority"] = 1.05
        write_record(d, record)
        check(check_dir(d) != 0, "негатив: hand-written priority → red (R6)")

        # 5. негатив: компенсация tradeoff → red (R2)
        d = sandbox("c05")
        record = base_record()
        record["tradeoff"] = "низкая стоимость компенсирует"
        write_record(d, record)
        check(check_dir(d) != 0, "негатив: компенсация tradeoff → red (R2)")

        # 6. негатив: result_source непустое → red (задача не создаётся, док §6)
        d = sandbox("c06")
        record = base_record()
        record["result_source"] = "research/outputs/существующий-артефакт"
        write_record(d, record)
        check(check_dir(d) != 0,
              "негатив: result_source непустое → red (дубликат ценности)")

        # 7. негатив: вердикт-поле violation_absent → red (R4)
        d = sandbox("c07")
        record = base_record()
        record["violation_absent"] = True
        write_record(d, record)
        check(check_dir(d) != 0, "негатив: вердикт-поле → red (R4)")

        # 8. негатив: поле прав allowed → red (R5)
        d = sandbox("c08")
        record = base_record()
        record["allowed"] = True
        write_record(d, record)
        check(check_dir(d) != 0, "негатив: поле прав allowed → red (R5)")

        # 9. негатив: битый JSON записи → red
        d = sandbox("c09")
        p = d / "EVSI-0001.json"
        p.write_text('{"task_id": "EVSI-0001", "task":', encoding="utf-8")
        Path(str(p) + ".sha256").write_text(
            hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
        check(check_dir(d) != 0, "негатив: битый JSON записи → red")

        # 10. негатив: дубль task_id → red (R1)
        d = sandbox("c10")
        write_record(d, base_record())
        p = d / "EVSI-0002.json"
        p.write_text(json.dumps(base_record(), ensure_ascii=False, indent=1)
                     + "\n", encoding="utf-8")
        Path(str(p) + ".sha256").write_text(
            hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
        check(check_dir(d) != 0, "негатив: дубль task_id → red (R1)")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="очередь по ценности информации (E-0145): "
                    "--check/--rank [ПУТЬ] / --self-test")
    parser.add_argument("--check", nargs="?", const="lab/evsi", default=None,
                        metavar="ПУТЬ",
                        help="проверить директорию записей EVSI (по умолчанию lab/evsi)")
    parser.add_argument("--rank", nargs="?", const="lab/evsi", default=None,
                        metavar="ПУТЬ",
                        help="напечатать очередь (по умолчанию lab/evsi); "
                             "файлы не изменяются")
    parser.add_argument("--self-test", action="store_true",
                        help="10 кейсов на песочнице (2 позитивных + 8 негативных)")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.check is not None:
        return check_dir(Path(args.check))
    if args.rank is not None:
        return rank_dir(Path(args.rank))
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
