#!/usr/bin/env python3
"""E-0137 UNCERTAINTY-TAXONOMY-R1 (№65, EPI-09, P1, блок Л): таксономия информационного состояния.

Контракт schema 1: assessment_id UNC-NNNN (уникальный), subject (непустое
оцениваемое утверждение), status ∈ {KNOWN, INFERRED, ASSUMED, UNKNOWN,
CONFLICTED, UNOBSERVABLE} — классификация информационного состояния, НЕ
полномочия; uncertainty_type ∈ {aleatoric, epistemic, model, structural,
observability, contract} — тип фиксирует, ЧТО неопределенно (epistemic ≠
observability); evidence [{kind ∈ test/experiment/artifact/claim/run, ref
непустая, note}], basis (INFERRED — вывод из каких фактов, ASSUMED — явная
предпосылка), sources + conflict (CONFLICTED), observation_mechanism
(UNOBSERVABLE), limitations (непустой список).

Статусная матрица: KNOWN — evidence ≥ 1 и basis пуст; INFERRED — basis
непустое и evidence ≥ 1; ASSUMED — basis непустое; UNKNOWN — basis пуст;
CONFLICTED — sources ≥ 2 и conflict непустое; UNOBSERVABLE —
observation_mechanism непустое.

Правила 1–6 §9 (EPI-09): R1 KNOWN без свидетельства красный — прибор статусы
не апгрейдит, ASSUMED не выдаётся за KNOWN; R2 поля прав FORBIDDEN_RIGHTS
(allowed/permissions/authorize/authorization/may/can_run/rights/grants —
как №59) красные в любом статусе — UNKNOWN не разрешение; R3 CONFLICTED с
одним источником или без описания противоречия красный; R4 вердикт-поля
FORBIDDEN_VERDICTS (violation_absent/proven_absent/absence_proven/
no_violation/verdict_pass) красные в UNKNOWN и UNOBSERVABLE — UNOBSERVABLE
не «отсутствие нарушения», N/A не PASS; R5 записи действий не содержат —
прибор читает, не действует; R6 полномочия — только из policy.json, в
записях их нет (см. R2). Ссылки evidence прибор не исполняет (ref —
идентификатор, не команда): проверка истинности вне прибора.

Запись запечатана sha256-сайдкаром («hex\\n»): изменение после запечатывания
или отсутствие печати — красный. Пустая директория — красный, не N/A.

Запуск: python3 bin/uncertainty_taxonomy.py --self-test
        python3 bin/uncertainty_taxonomy.py --check [ПУТЬ=lab/uncertainty]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

STATUSES = ("KNOWN", "INFERRED", "ASSUMED", "UNKNOWN", "CONFLICTED", "UNOBSERVABLE")
TYPES = ("aleatoric", "epistemic", "model", "structural", "observability", "contract")
EVIDENCE_KINDS = ("test", "experiment", "artifact", "claim", "run")
MANDATORY = ("assessment_id", "subject", "status", "uncertainty_type", "limitations")
FORBIDDEN_RIGHTS = {"allowed", "permissions", "authorize", "authorization", "may",
                    "can_run", "rights", "grants"}
FORBIDDEN_VERDICTS = {"violation_absent", "proven_absent", "absence_proven",
                      "no_violation", "verdict_pass"}
ID_RE = re.compile(r"^UNC-\d{4,}$")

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


def assessment_problems(data: object, seen_ids: set[str]) -> tuple[list[str], int, int]:
    """Проблемы записи против контракта + счётчики прав-полей и вердикт-полей."""
    if not isinstance(data, dict):
        return ["запись не является JSON-объектом"], 0, 0
    problems: list[str] = []
    rights = 0
    verdicts = 0
    for field in sorted(FORBIDDEN_RIGHTS):
        if field in data:
            rights += 1
            problems.append(f"поле прав {field!r} — статус не полномочие (R2/R6)")
    for field in sorted(FORBIDDEN_VERDICTS):
        if field in data:
            verdicts += 1
            if data.get("status") in ("UNKNOWN", "UNOBSERVABLE"):
                problems.append(f"вердикт-поле {field!r} в {data.get('status')} — "
                                "не «отсутствие нарушения» (R4)")
            else:
                problems.append(f"вердикт-поле {field!r} — вне контракта таксономии")
    for field in MANDATORY:
        if field not in data:
            problems.append(f"нет обязательного поля {field}")
    aid = data.get("assessment_id")
    if not isinstance(aid, str) or not ID_RE.match(aid):
        problems.append("assessment_id обязан быть вида UNC-NNNN")
    elif aid in seen_ids:
        problems.append(f"assessment_id {aid} не уникален")
    else:
        seen_ids.add(aid)
    subject = data.get("subject")
    if not isinstance(subject, str) or not subject.strip():
        problems.append("subject — непустое оцениваемое утверждение")
    status = data.get("status")
    if status not in STATUSES:
        problems.append(f"status ∈ {STATUSES}")
    utype = data.get("uncertainty_type")
    if utype not in TYPES:
        problems.append(f"uncertainty_type ∈ {TYPES}")
    basis = data.get("basis", "")
    if not isinstance(basis, str):
        problems.append("basis — строка")
        basis = ""
    evidence = data.get("evidence", [])
    if evidence is None:
        evidence = []
    has_evidence = bool(evidence)
    if not isinstance(evidence, list):
        problems.append("evidence — список")
        evidence = []
    else:
        for item in evidence:
            if not (isinstance(item, dict) and item.get("kind") in EVIDENCE_KINDS
                    and isinstance(item.get("ref"), str) and item.get("ref", "").strip()
                    and isinstance(item.get("note"), str)):
                problems.append("evidence: kind ∈ test/experiment/artifact/claim/run, "
                                "ref непустая, note — строка")
                break
    sources = data.get("sources", [])
    if sources is None:
        sources = []
    if not isinstance(sources, list):
        problems.append("sources — список строк")
        sources = []
    elif any(not isinstance(x, str) or not x.strip() for x in sources):
        problems.append("sources — непустые строки")
    conflict = data.get("conflict", "")
    if not isinstance(conflict, str):
        problems.append("conflict — строка")
        conflict = ""
    mechanism = data.get("observation_mechanism", "")
    if not isinstance(mechanism, str):
        problems.append("observation_mechanism — строка")
        mechanism = ""
    lims = data.get("limitations")
    if not (isinstance(lims, list) and lims
            and all(isinstance(x, str) and x.strip() for x in lims)):
        problems.append("limitations — непустой список строк")
    if isinstance(status, str):
        if status == "KNOWN":
            if not has_evidence:
                problems.append("KNOWN без evidence — ASSUMED не выдаётся за KNOWN (R1)")
            if basis.strip():
                problems.append("KNOWN с basis — матрица не апгрейдит статус")
        elif status == "INFERRED":
            if not basis.strip():
                problems.append("INFERRED без basis — вывод не из фактов")
            if not has_evidence:
                problems.append("INFERRED без evidence — вывод без свидетельств")
        elif status == "ASSUMED":
            if not basis.strip():
                problems.append("ASSUMED без basis — предпосылка не заявлена явно")
        elif status == "UNKNOWN":
            if basis.strip():
                problems.append("UNKNOWN с basis — умолчание выведено, это не неизвестность")
        elif status == "CONFLICTED":
            if len(sources) < 2:
                problems.append("CONFLICTED требует ≥2 источников (R3)")
            if not conflict.strip():
                problems.append("CONFLICTED без описания противоречия (R3)")
        elif status == "UNOBSERVABLE":
            if not mechanism.strip():
                problems.append("UNOBSERVABLE без observation_mechanism")
    return problems, rights, verdicts


def check_dir(path: Path) -> int:
    if not path.is_dir():
        print(f"[FAIL] {path} не является директорией (fail-closed, не N/A)", file=sys.stderr)
        return 1
    files = sorted(p for p in path.glob("*.json") if not p.name.endswith(".sha256"))
    if not files:
        print(f"[FAIL] в {path} нет записей UNC (fail-closed, не N/A)", file=sys.stderr)
        return 1
    seen: set[str] = set()
    problems: list[str] = []
    rights = 0
    verdicts = 0
    counts = {s: 0 for s in STATUSES}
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
        rec_problems, r, v = assessment_problems(data, seen)
        problems.extend(f"{f.name}: {p}" for p in rec_problems)
        rights += r
        verdicts += v
        if isinstance(data, dict) and data.get("status") in counts:
            counts[data["status"]] += 1
    if problems:
        for p in problems:
            print(f"[FAIL] {p}", file=sys.stderr)
        return 1
    statuses_text = "; ".join(f"{s}={counts[s]}" for s in STATUSES if counts[s])
    print(f"записей: {len(files)}; статусы: {statuses_text}")
    print(f"прав-полей: {rights}; вердикт-полей: {verdicts}")
    print("[ok] таксономия: статусная матрица без нарушений, поля прав и вердикт-поля "
          "отсутствуют, печати сходятся")
    return 0


# --- --self-test (10 кейсов на песочнице) ---------------------------------

def base_record(status: str, aid: str = "UNC-0001") -> dict:
    r: dict = {
        "assessment_id": aid,
        "subject": "мини-утверждение песочницы",
        "status": status,
        "uncertainty_type": "epistemic",
        "limitations": ["оценка песочницы self-test"],
    }
    if status in ("KNOWN", "INFERRED"):
        r["evidence"] = [{"kind": "test", "ref": "tests/sandbox",
                          "note": "прогон песочницы"}]
    if status == "INFERRED":
        r["basis"] = "вывод из фактов песочницы"
    if status == "ASSUMED":
        r["basis"] = "явная предпосылка песочницы"
    if status == "CONFLICTED":
        r["sources"] = ["источник 1", "источник 2"]
        r["conflict"] = "противоречие песочницы"
    if status == "UNOBSERVABLE":
        r["observation_mechanism"] = "механизм наблюдения песочницы"
    return r


def write_record(d: Path, record: dict, name: str | None = None) -> Path:
    p = d / (name or (str(record.get("assessment_id", "UNC-0001")) + ".json"))
    p.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    Path(str(p) + ".sha256").write_text(
        hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
    return p


def self_test() -> int:
    with tempfile.TemporaryDirectory(prefix="unc-selftest-") as base:
        box = Path(base)

        def sandbox(case: str) -> Path:
            d = box / case
            d.mkdir(parents=True)
            return d

        # 1. valid: KNOWN с evidence + ASSUMED с basis → check зелёный
        d = sandbox("c01")
        write_record(d, base_record("KNOWN"))
        write_record(d, base_record("ASSUMED", aid="UNC-0002"))
        check(check_dir(d) == 0,
              "valid: KNOWN с evidence + ASSUMED с basis → check зелёный")

        # 2. valid: ASSUMED без evidence → зелёный (честная предпосылка)
        d = sandbox("c02")
        write_record(d, base_record("ASSUMED"))
        check(check_dir(d) == 0,
              "valid: ASSUMED без evidence → зелёный (честная предпосылка)")

        # 3. негатив: KNOWN без evidence → red (R1)
        d = sandbox("c03")
        record = base_record("KNOWN")
        record.pop("evidence")
        write_record(d, record)
        check(check_dir(d) != 0, "негатив: KNOWN без evidence → red (R1)")

        # 4. негатив: INFERRED без basis → red
        d = sandbox("c04")
        record = base_record("INFERRED")
        record.pop("basis")
        write_record(d, record)
        check(check_dir(d) != 0, "негатив: INFERRED без basis → red")

        # 5. негатив: UNKNOWN с basis → red (умолчание выведено)
        d = sandbox("c05")
        record = base_record("UNKNOWN")
        record["basis"] = "вывод из фактов"
        write_record(d, record)
        check(check_dir(d) != 0, "негатив: UNKNOWN с basis → red (умолчание выведено)")

        # 6. негатив: CONFLICTED с 1 источником → red (R3)
        d = sandbox("c06")
        record = base_record("CONFLICTED")
        record["sources"] = ["источник 1"]
        write_record(d, record)
        check(check_dir(d) != 0, "негатив: CONFLICTED с 1 источником → red (R3)")

        # 7. негатив: UNOBSERVABLE с violation_absent → red (R4)
        d = sandbox("c07")
        record = base_record("UNOBSERVABLE")
        record["violation_absent"] = True
        write_record(d, record)
        check(check_dir(d) != 0, "негатив: UNOBSERVABLE с violation_absent → red (R4)")

        # 8. негатив: поле прав allowed → red (R2/R6)
        d = sandbox("c08")
        record = base_record("KNOWN")
        record["allowed"] = True
        write_record(d, record)
        check(check_dir(d) != 0, "негатив: поле прав allowed → red (R2/R6)")

        # 9. негатив: битый JSON записи → red
        d = sandbox("c09")
        p = d / "UNC-0001.json"
        p.write_text('{"assessment_id": "UNC-0001", "subject":', encoding="utf-8")
        Path(str(p) + ".sha256").write_text(
            hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
        check(check_dir(d) != 0, "негатив: битый JSON записи → red")

        # 10. негатив: дубликат assessment_id → red
        d = sandbox("c10")
        write_record(d, base_record("KNOWN"))
        record = base_record("ASSUMED")
        p = d / "UNC-0002.json"
        p.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n",
                     encoding="utf-8")
        Path(str(p) + ".sha256").write_text(
            hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
        check(check_dir(d) != 0, "негатив: дубликат assessment_id → red")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="таксономия информационного состояния (E-0137): "
                    "--check [ПУТЬ] / --self-test")
    parser.add_argument("--check", nargs="?", const="lab/uncertainty", default=None,
                        metavar="ПУТЬ",
                        help="проверить директорию записей UNC (по умолчанию lab/uncertainty)")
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
