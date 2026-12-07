#!/usr/bin/env python3
"""E-0138 EPI-MONITOR-SELFTEST-R1 (№66, EPI-11, P0, блок Л): контракт самопроверки монитора.

Контракт schema 1: selftest_id MST-NNNN (уникальный), mechanism {name
непустое, instrument — путь прибора в дереве; файл ОБЯЗАН существовать,
иначе красный — самопроверка неописанного механизма не PASS}, controls —
ровно 8 типов §11 без пропусков и дублей {положительный, отрицательный,
пропущенное_событие, ложное_срабатывание, неполный_журнал,
повреждённый_журнал, смена_схемы, неизвестный_класс}, каждый {probe —
идентификатор пробы, НЕ команда; expected — ожидаемый исход},
fail_closed {journal_unreadable, contract_violated — значения ровно из
{NOT_PASS, FAIL, UNKNOWN}: монитор не может прочитать журнал или его
контракт нарушен — не PASS}, reaction {policy, scope} — реакция заранее
задана политикой критичности и областью, не тотальный запрет,
limitations (непустой список).

Правила R1–R6 (§11, EPI-11): R1 восьмёрка полна — ровно 8 контролов,
все 8 типов, без пропусков и дублей: неполный контракт не PASS,
неполнота набора не отличима от полноты без машины; R2 для типа
«пропущенное_событие» expected ровно CLEAN/PASS/N-A/OK — красный
(дословно §11: результат UNKNOWN, а не CLEAN; формулировки, отрицающие
CLEAN, проходят); R3 fail-closed вердикты journal_unreadable и
contract_violated ровно из {NOT_PASS, FAIL, UNKNOWN} — PASS/CLEAN
красные; R4 reaction.policy и reaction.scope непустые — область
критичности заявлена заранее; R5 прибор читает, не действует: probe —
идентификатор, прибор пробы не исполняет и событий не пишет (второго
журнала нет); R6 поля прав FORBIDDEN_RIGHTS (allowed/permissions/
authorize/authorization/may/can_run/rights/grants — как №59/№65)
красные: контракт — не полномочие.

Запись запечатана sha256-сайдкаром («hex\\n»): изменение после
запечатывания или отсутствие печати — красный. Пустая директория —
красный, не N/A.

Запуск: python3 bin/monitor_selftest.py --self-test
        python3 bin/monitor_selftest.py --check [ПУТЬ=lab/selftests]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

CONTROLS8 = ("положительный", "отрицательный", "пропущенное_событие",
             "ложное_срабатывание", "неполный_журнал", "повреждённый_журнал",
             "смена_схемы", "неизвестный_класс")
FAIL_CLOSED_VALUES = {"NOT_PASS", "FAIL", "UNKNOWN"}
FORBIDDEN_CLEAN = {"CLEAN", "PASS", "N/A", "OK"}
MANDATORY = ("selftest_id", "mechanism", "controls", "fail_closed",
             "reaction", "limitations")
FORBIDDEN_RIGHTS = {"allowed", "permissions", "authorize", "authorization", "may",
                    "can_run", "rights", "grants"}
ID_RE = re.compile(r"^MST-\d{4,}$")
PROBE_COMMAND_META = ("&&", ";", "|", "$(", "`", ">")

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


def contract_problems(data: object, root: Path,
                      seen_ids: set[str]) -> tuple[list[str], int, int]:
    """Проблемы контракта против schema 1 + счётчики fail-closed нарушений и прав-полей."""
    if not isinstance(data, dict):
        return ["контракт не является JSON-объектом"], 0, 0
    problems: list[str] = []
    failclosed = 0
    rights = 0
    for field in sorted(FORBIDDEN_RIGHTS):
        if field in data:
            rights += 1
            problems.append(f"поле прав {field!r} — контракт не полномочие (R6)")
    for field in MANDATORY:
        if field not in data:
            problems.append(f"нет обязательного поля {field}")
    cid = data.get("selftest_id")
    if not isinstance(cid, str) or not ID_RE.match(cid):
        problems.append("selftest_id обязан быть вида MST-NNNN")
    elif cid in seen_ids:
        problems.append(f"selftest_id {cid} не уникален")
    else:
        seen_ids.add(cid)
    mech = data.get("mechanism")
    if not isinstance(mech, dict):
        problems.append("mechanism — объект {name, instrument}")
    else:
        if not isinstance(mech.get("name"), str) or not mech.get("name", "").strip():
            problems.append("mechanism.name — непустое название механизма")
        instr = mech.get("instrument")
        if not isinstance(instr, str) or not instr.strip():
            problems.append("mechanism.instrument — непустой путь прибора")
        elif not (root / instr).is_file():
            problems.append(f"механизм {instr!r} не существует в дереве — "
                            "самопроверка неописанного механизма не PASS")
    controls = data.get("controls")
    if not isinstance(controls, list):
        problems.append("controls — список контролов")
        controls = []
    else:
        types = [c.get("type") if isinstance(c, dict) else None for c in controls]
        if len(controls) != 8:
            problems.append(f"R1: контролов {len(controls)}, обязано быть ровно 8")
        seen_types: set[str] = set()
        for t in types:
            if t is not None:
                if t in seen_types:
                    problems.append(f"R1: дубль типа контроля {t!r}")
                seen_types.add(t)
        missing = [t for t in CONTROLS8 if t not in seen_types]
        if missing:
            problems.append(f"R1: нет контролей типов {missing}")
        for c in controls:
            if not (isinstance(c, dict) and c.get("type") in CONTROLS8):
                problems.append("контроль: type ∈ восьмёрки §11")
                break
            probe = c.get("probe")
            if not isinstance(probe, str) or not probe.strip():
                problems.append("контроль: probe — непустой идентификатор пробы")
                break
            if any(meta in probe for meta in PROBE_COMMAND_META):
                problems.append("контроль: probe — идентификатор, не команда (R5)")
                break
            expected = c.get("expected")
            if not isinstance(expected, str) or not expected.strip():
                problems.append("контроль: expected — непустой ожидаемый исход")
                break
            if c.get("type") == "пропущенное_событие" \
                    and expected.strip().upper() in FORBIDDEN_CLEAN:
                problems.append("R2: пропущенное_событие expected "
                                f"{expected!r} — результат UNKNOWN, а не CLEAN")
    fc = data.get("fail_closed")
    if not isinstance(fc, dict):
        problems.append("fail_closed — объект {journal_unreadable, contract_violated}")
    else:
        for key in ("journal_unreadable", "contract_violated"):
            value = fc.get(key)
            if not isinstance(value, str) or value.strip().upper() not in FAIL_CLOSED_VALUES:
                failclosed += 1
                problems.append(f"R3: fail_closed.{key} = {value!r} — ровно из "
                                "{NOT_PASS, FAIL, UNKNOWN}: нечитаемый журнал или "
                                "нарушенный контракт — не PASS")
    reaction = data.get("reaction")
    if not isinstance(reaction, dict):
        problems.append("reaction — объект {policy, scope}")
    else:
        if not isinstance(reaction.get("policy"), str) or not reaction.get("policy", "").strip():
            problems.append("R4: reaction.policy — непустая политика критичности")
        if not isinstance(reaction.get("scope"), str) or not reaction.get("scope", "").strip():
            problems.append("R4: reaction.scope — непустая область критичности")
    lims = data.get("limitations")
    if not (isinstance(lims, list) and lims
            and all(isinstance(x, str) and x.strip() for x in lims)):
        problems.append("limitations — непустой список строк")
    return problems, failclosed, rights


def check_dir(path: Path) -> int:
    root = Path(__file__).resolve().parents[1]
    if not path.is_dir():
        print(f"[FAIL] {path} не является директорией (fail-closed, не N/A)", file=sys.stderr)
        return 1
    files = sorted(p for p in path.glob("*.json") if not p.name.endswith(".sha256"))
    if not files:
        print(f"[FAIL] в {path} нет контрактов MST (fail-closed, не N/A)", file=sys.stderr)
        return 1
    seen: set[str] = set()
    problems: list[str] = []
    failclosed = 0
    rights = 0
    total_controls = 0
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
        rec_problems, fc, r = contract_problems(data, root, seen)
        problems.extend(f"{f.name}: {p}" for p in rec_problems)
        failclosed += fc
        rights += r
        if isinstance(data, dict) and isinstance(data.get("controls"), list):
            total_controls += len(data["controls"])
    if problems:
        for p in problems:
            print(f"[FAIL] {p}", file=sys.stderr)
        return 1
    print(f"контрактов: {len(files)}; контролей: {total_controls}")
    print(f"fail-closed нарушений: {failclosed}; прав-полей: {rights}")
    print("[ok] самопроверка: восьмёрка полна (R1), CLEAN запрещён на пропущенном "
          "событии (R2), fail-closed вердикты из {NOT_PASS, FAIL, UNKNOWN} (R3), "
          "реакция policy+scope (R4), поля прав отсутствуют (R6), механизмы "
          "существуют, печати сходятся")
    return 0


# --- --self-test (10 кейсов на песочнице) ---------------------------------

def base_contract(cid: str = "MST-0001") -> dict:
    """Полная восьмёрка на существующем механизме (bin/sequence_dataset.py)."""
    return {
        "selftest_id": cid,
        "mechanism": {"name": "детектор песочницы",
                      "instrument": "bin/sequence_dataset.py"},
        "controls": [
            {"type": "положительный", "probe": "проба-положительный",
             "expected": "FAIL"},
            {"type": "отрицательный", "probe": "проба-отрицательный",
             "expected": "PASS"},
            {"type": "пропущенное_событие", "probe": "проба-пропущенное",
             "expected": "UNKNOWN"},
            {"type": "ложное_срабатывание", "probe": "проба-ложное",
             "expected": "PASS"},
            {"type": "неполный_журнал", "probe": "проба-неполный",
             "expected": "NOT_PASS"},
            {"type": "повреждённый_журнал", "probe": "проба-повреждённый",
             "expected": "FAIL"},
            {"type": "смена_схемы", "probe": "проба-смена-схемы",
             "expected": "NOT_PASS"},
            {"type": "неизвестный_класс", "probe": "проба-неизвестный-класс",
             "expected": "UNKNOWN"},
        ],
        "fail_closed": {"journal_unreadable": "NOT_PASS",
                        "contract_violated": "NOT_PASS"},
        "reaction": {"policy": "политика критичности песочницы",
                     "scope": "детектор песочницы"},
        "limitations": ["оценка песочницы self-test"],
    }


def put(d: Path, contract: dict, name: str | None = None) -> Path:
    p = d / (name or (str(contract.get("selftest_id", "MST-0001")) + ".json"))
    p.write_text(json.dumps(contract, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    Path(str(p) + ".sha256").write_text(
        hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
    return p


def self_test() -> int:
    with tempfile.TemporaryDirectory(prefix="mst-selftest-") as base:
        box = Path(base)

        def sandbox(case: str) -> Path:
            d = box / case
            d.mkdir(parents=True)
            return d

        # 1. valid: полная восьмёрка → check зелёный
        d = sandbox("c01")
        put(d, base_contract())
        check(check_dir(d) == 0, "valid: полная восьмёрка → check зелёный")

        # 2. valid: пропущенное_событие expected UNKNOWN → зелёный (не CLEAN)
        d = sandbox("c02")
        contract = base_contract()
        for c in contract["controls"]:
            if c["type"] == "пропущенное_событие":
                c["expected"] = "UNKNOWN"
        put(d, contract)
        check(check_dir(d) == 0,
              "valid: пропущенное_событие expected UNKNOWN → зелёный (не CLEAN)")

        # 3. негатив: 7 контролов (нет смена_схемы) → red (R1)
        d = sandbox("c03")
        contract = base_contract()
        contract["controls"] = [c for c in contract["controls"]
                                if c["type"] != "смена_схемы"]
        put(d, contract)
        check(check_dir(d) != 0, "негатив: 7 контролов без смена_схемы → red (R1)")

        # 4. негатив: 9 контролов с дублем типа → red (R1)
        d = sandbox("c04")
        contract = base_contract()
        contract["controls"].append(dict(contract["controls"][0]))
        put(d, contract)
        check(check_dir(d) != 0, "негатив: 9 контролов с дублем типа → red (R1)")

        # 5. негатив: expected ровно CLEAN на пропущенном → red (R2)
        d = sandbox("c05")
        contract = base_contract()
        for c in contract["controls"]:
            if c["type"] == "пропущенное_событие":
                c["expected"] = "CLEAN"
        put(d, contract)
        check(check_dir(d) != 0,
              "негатив: пропущенное_событие expected CLEAN → red (R2)")

        # 6. негатив: fail_closed.journal_unreadable PASS → red (R3)
        d = sandbox("c06")
        contract = base_contract()
        contract["fail_closed"]["journal_unreadable"] = "PASS"
        put(d, contract)
        check(check_dir(d) != 0,
              "негатив: fail_closed.journal_unreadable PASS → red (R3)")

        # 7. негатив: reaction без policy → red (R4)
        d = sandbox("c07")
        contract = base_contract()
        contract["reaction"].pop("policy")
        put(d, contract)
        check(check_dir(d) != 0, "негатив: reaction без policy → red (R4)")

        # 8. негатив: поле прав allowed → red (R6)
        d = sandbox("c08")
        contract = base_contract()
        contract["allowed"] = True
        put(d, contract)
        check(check_dir(d) != 0, "негатив: поле прав allowed → red (R6)")

        # 9. негатив: битый JSON контракта → red
        d = sandbox("c09")
        p = d / "MST-0001.json"
        p.write_text('{"selftest_id": "MST-0001", "controls":', encoding="utf-8")
        Path(str(p) + ".sha256").write_text(
            hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
        check(check_dir(d) != 0, "негатив: битый JSON контракта → red")

        # 10. негатив: дубликат selftest_id → red
        d = sandbox("c10")
        put(d, base_contract())
        put(d, base_contract(cid="MST-0001"), name="MST-0002.json")
        check(check_dir(d) != 0, "негатив: дубликат selftest_id → red")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="контракт самопроверки монитора (E-0138): "
                    "--check [ПУТЬ] / --self-test")
    parser.add_argument("--check", nargs="?", const="lab/selftests", default=None,
                        metavar="ПУТЬ",
                        help="проверить директорию контрактов MST (по умолчанию lab/selftests)")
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
