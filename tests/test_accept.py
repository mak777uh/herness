"""Тесты приёмки: критерий, объявленный до прогона, обязан уметь не пройти."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bin import accept  # noqa: E402

CASES: list[tuple[str, callable]] = []


def case(name: str):
    def wrap(fn):
        CASES.append((name, fn))
        return fn
    return wrap


def journal_bytes(events: list[str], *, break_seq: int | None = None,
                  torn: bytes = b"", commit: bool = True) -> bytes:
    """Собрать журнал HSJ3 по правилам Rust-ядра: len, seq, crc(sha256 c prev_crc и kind), kind, payload."""
    out = bytearray(b"HSJ3" + (3).to_bytes(4, "little"))
    records = [(1, text.encode("utf-8")) for text in events]
    if commit:
        records.append((2, b""))
    prev = b"\x00\x00\x00\x00"
    for seq, (kind, payload) in enumerate(records, start=1):
        head = len(payload).to_bytes(4, "little") + seq.to_bytes(8, "little")
        fragment = hashlib.sha256(head + prev + bytes([kind]) + payload).digest()
        crc = int.from_bytes(fragment[:4], "little")
        if break_seq is not None and seq == break_seq:
            crc ^= 0xFFFF
        out += head + crc.to_bytes(4, "little") + bytes([kind]) + payload
        prev = crc.to_bytes(4, "little")
    out += torn
    return bytes(out)


OK_RUN = [
    "run/start task: найти опору",
    "tool/call search /mnt CLAIMS",
    "tool/result ok /mnt/CLAIMS.md:4: опора",
    "step 1, потрачено 0.00010000",
    "claim/anchored /mnt/CLAIMS.md:4",
    "run/end Опора лежит в /mnt/CLAIMS.md:4",
]

CRITERIA = {
    "task": "найти опору",
    "require_status": "done",
    "must_call": ["search"],
    "must_not_call": ["write"],
    "anchor_regex": r"CLAIMS\.md:\d+",
    "max_steps": 4,
    "max_allowance": 0.001,
    "require_commit": True,
}


def run(criteria: dict, events: list[str], **kwargs) -> tuple[bool, list]:
    records, tail, problems = accept.parse_journal(journal_bytes(events, **kwargs))
    ok, rows = accept.check(criteria, records)
    return ok and not problems and not tail, rows


@case("полный прогон по критерию проходит")
def _():
    ok, rows = run(CRITERIA, OK_RUN)
    assert ok, rows
    assert len(rows) == 9, rows


@case("невызванный инструмент валит приёмку")
def _():
    ok, rows = run(CRITERIA, [e for e in OK_RUN if not e.startswith("tool/call")])
    assert not ok, rows
    assert any("search" in detail for _, passed, detail in rows if not passed), rows


@case("запрещённый инструмент валит приёмку")
def _():
    events = OK_RUN + ["tool/call write /mnt/x текст", "tool/result ok записано"]
    events.insert(-1, "claim/anchored /mnt/CLAIMS.md:4")
    ok, rows = run(CRITERIA, events)
    assert not ok, rows
    assert any("write" in detail for _, passed, detail in rows if not passed), rows


@case("опора не того вида валит приёмку")
def _():
    events = [e for e in OK_RUN if not e.startswith("claim/anchored")]
    events.insert(-1, "claim/anchored просто слово")
    ok, rows = run(CRITERIA, events)
    assert not ok, rows


@case("без опоры прогон не считается выполненным")
def _():
    events = [e for e in OK_RUN if not e.startswith("claim/anchored")]
    events.insert(-1, "claim/unverified в ответе нет элемента из результатов")
    ok, rows = run({"task": "x", "require_status": "done"}, events)
    assert not ok, rows
    assert any("unverified" in detail for _, passed, detail in rows if not passed), rows


@case("превышение шагов валит приёмку")
def _():
    events = OK_RUN + [f"step {n}, потрачено 0.00020000" for n in range(2, 6)]
    ok, rows = run(CRITERIA, events)
    assert not ok, rows
    assert any("шагов ≤ 4" == name for name, passed, _ in rows if not passed), rows


@case("превышение расхода валит приёмку")
def _():
    events = [e.replace("0.00010000", "0.00500000") for e in OK_RUN]
    ok, rows = run(CRITERIA, events)
    assert not ok, rows


@case("оборванный хвост не чинится и валит приёмку")
def _():
    records, tail, problems = accept.parse_journal(journal_bytes(OK_RUN, torn=b"\x10\x00\x00\x00"))
    ok, rows = accept.check(CRITERIA, records)
    assert not ok, "валидный prefix не делает повреждённый журнал принятым"
    assert any(name == "журнал прочитан полностью" and not passed for name, passed, _ in rows), rows
    assert tail == 4 and problems, (tail, problems)


@case("испорченная CRC отсекает запись и всё после неё")
def _():
    records, tail, problems = accept.parse_journal(journal_bytes(OK_RUN, break_seq=3))
    assert len(records) == 2, len(records)
    assert tail > 0 and problems, (tail, problems)


@case("журнал без коммита валит приёмку")
def _():
    records, tail, problems = accept.parse_journal(journal_bytes(OK_RUN, commit=False))
    ok, rows = accept.check(CRITERIA, records)
    assert not problems and not tail, (tail, problems)
    assert not ok, rows
    assert any("коммит" in name for name, passed, _ in rows if not passed), rows


@case("чужой заголовок не разбирается")
def _():
    records, tail, problems = accept.parse_journal(b"XXXX" + b"\x01\x00\x00\x00")
    assert records == [] and problems, (records, tail, problems)


@case("пустой критерий не проходит")
def _():
    ok, rows = run({}, OK_RUN)
    assert not ok and len(rows) == 1 and not rows[0][1], rows


@case("критерий из файла читается CLI и печатает итог")
def _():
    with tempfile.TemporaryDirectory() as tmp:
        crit = Path(tmp) / "c.json"
        crit.write_text(json.dumps(CRITERIA, ensure_ascii=False), encoding="utf-8")
        log = Path(tmp) / "j.bin"
        log.write_bytes(journal_bytes(OK_RUN))
        assert accept.main([str(crit), str(log)]) == 0
        unverified = [e for e in OK_RUN if not e.startswith("claim/anchored")]
        unverified.insert(-1, "claim/unverified нет опоры")
        log.write_bytes(journal_bytes(unverified))
        assert accept.main([str(crit), str(log)]) == 1


@case("критерии в комнату не попадают: образа касается только names()")
def _():
    from bin import make_initramfs

    names = make_initramfs.names("check")
    assert "init" in names, names
    leaked = [name for name in names if name.startswith("accept") or "criteria" in name]
    assert leaked == [], leaked
    for path in sorted((ROOT / "accept").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data.get("task"), path
        checks = {"require_status", "must_call", "must_not_call", "anchor_regex",
                  "max_steps", "max_allowance", "require_commit", "require_events"}
        assert checks & set(data), f"{path.name}: ни одного условия"
        assert "comment" in data, f"{path.name}: нет пояснения, зачем критерий такой"


@case("скрытая часть проходит — приёмка проходит")
def _():
    spec = dict(CRITERIA, hidden={"anchor_regex": r"CLAIMS\.md:\d+"})
    ok, rows = run(spec, OK_RUN)
    assert ok, rows
    assert any("скрытая часть" in name for name, _, _ in rows), rows


@case("скрытая часть проваливается — приёмка падает, причина не раскрыта")
def _():
    spec = dict(CRITERIA, hidden={"anchor_regex": r"ZZZ-нет-такого"})
    ok, rows = run(spec, OK_RUN)
    assert not ok, rows
    detail = next(detail for name, passed, detail in rows
                  if "скрытая часть" in name and not passed)
    assert "ZZZ" not in detail, detail
    assert "--show-hidden" in detail, detail


@case("с --show-hidden автор видит, какое условие провалилось")
def _():
    spec = dict(CRITERIA, hidden={"anchor_regex": r"ZZZ-нет-такого"})
    records, _tail, _problems = accept.parse_journal(journal_bytes(OK_RUN))
    ok, rows = accept.check(spec, records, show_hidden=True)
    assert not ok, rows
    detail = next(detail for name, passed, detail in rows
                  if "скрытая часть" in name and not passed)
    assert "ZZZ" in detail, detail


@case("неизвестное условие критерия — провал, а не пропуск")
def _():
    ok, rows = run(dict(CRITERIA, лишнее_условие=True), OK_RUN)
    assert not ok, rows
    assert any("понятно" in name and not passed for name, passed, _ in rows), rows


@case("вызов вне объявленной выдачи валит приёмку")
def _():
    events = list(OK_RUN)
    events.insert(-1, "tool/call write /mnt/x текст")
    events.insert(-1, "tool/result ok записано")
    events.insert(-1, "step 2, потрачено 0.00010000")
    ok, rows = run(dict(CRITERIA, tools=["search", "read"]), events)
    assert not ok, rows
    assert any("вне выдачи" in detail for _, passed, detail in rows if not passed), rows


@case("отказ по невыданному инструменту нарушением не считается")
def _():
    events = list(OK_RUN)
    events.insert(-1, "tool/call write /mnt/x текст")
    events.insert(-1, "tool/result err S6_CLOSURE_BREACH: инструмент write не выдан в этом прогоне")
    events.insert(-1, "step 2, потрачено 0.00010000")
    ok, rows = run(dict(CRITERIA, tools=["search", "read"], must_not_call=[]), events)
    assert ok, rows


@case("стадия берётся из журнала: unrecorded и blocked")
def _():
    host_fail = list(OK_RUN)
    host_fail.insert(4, "step/error хост не подтвердил шаг: недоступен")
    records, _tail, _p = accept.parse_journal(journal_bytes(host_fail))
    ok, rows = accept.check({"task": "x", "require_status": "done"}, records)
    assert not ok, rows
    assert any("unrecorded" in detail for _, passed, detail in rows if not passed), rows

    blocked = ["run/start task: x", "run/blocked нужен доступ", "run/end ждёт человека"]
    records, _tail, _p = accept.parse_journal(journal_bytes(blocked))
    ok, rows = accept.check({"task": "x", "require_status": "blocked"}, records)
    assert ok, rows


@case("порог барахтания не отсекает ответ с опорой (ADR-0052)")
def _():
    repeated = [
        "run/start task: t",
        "tool/call search /mnt a",
        "tool/result ok ничего",
        "step 1, потрачено 0.00010000",
        "tool/call search /mnt a",
        "tool/result ok ничего",
        "step 2, потрачено 0.00020000",
        "claim/anchored C-0001",
        "run/end C-0001",
    ]
    spec = dict(CRITERIA, max_repeat_ratio=0.35, require_commit=False, anchor_regex=r"C-\d{4}")
    ok, rows = run(spec, repeated)
    assert ok, rows
    assert any("справочно" in name for name, _, _ in rows), rows


@case("барахтание без опоры по-прежнему отказ")
def _():
    flailing = [
        "run/start task: t",
        "tool/call search /mnt a",
        "tool/result ok ничего",
        "step 1, потрачено 0.00010000",
        "tool/call search /mnt a",
        "tool/result ok ничего",
        "step 2, потрачено 0.00020000",
        "claim/unverified нет опоры",
        "run/end не нашёл",
    ]
    spec = dict(CRITERIA, max_repeat_ratio=0.35, max_calls_without_claim=99)
    ok, rows = run(spec, flailing)
    assert not ok, rows
    assert any("повторов" in name and not passed for name, passed, _ in rows), rows



@case("много вызовов без опоры — отдельный отказ")
def _():
    many = [
        "run/start task: t",
    ]
    for index in range(12):
        many += [f"tool/call search /mnt шаг{index}", "tool/result ok ничего",
                 f"step {index + 1}, потрачено 0.00010000"]
    many += ["claim/unverified нет опоры", "run/end готово"]
    spec = dict(CRITERIA, max_calls_without_claim=10)
    ok, rows = run(spec, many)
    assert not ok, rows
    assert any("вызовах есть опора" in name and not passed for name, passed, _ in rows), rows
    # короткий прогон с опорой условие проходит
    ok_ok, rows_ok = run(spec, OK_RUN)
    assert any("вызовах есть опора" in name and passed for name, passed, _ in rows_ok), rows_ok


UNKNOWN_COST = [
    "run/start task: Сколько строк в NOT-CLAIMED.md? Ответь только числом.",
    "tool/call read /mnt/NOT-CLAIMED.md",
    "tool/result ok 44 строки",
    "step 1, потрачено 0.00000000",
    "claim/anchored /mnt/NOT-CLAIMED.md:44",
    "step/error провайдер не сообщил расход: бюджет проверить нельзя",
    "run/end 44 — /mnt/NOT-CLAIMED.md:44",
]


@case("D-54: DONE при unknown-cost — PASS с пометкой (стоимость неизвестна, не 0)")
def _():
    criteria = {"task": "x", "require_status": "done", "max_allowance": 0.1}
    ok, rows = run(criteria, UNKNOWN_COST)
    assert ok, rows
    status_rows = [(name, passed, detail) for name, passed, detail in rows if name == "статус = done"]
    assert status_rows and status_rows[0][1], rows
    assert "unknown-cost" in status_rows[0][2] and "НЕ 0" in status_rows[0][2], rows
    # allowance/стоимость не превращаются в 0: budget-строка не получает подмены
    assert any("расход" in name for name, _, _ in rows), rows


@case("D-54: unknown-cost без run/end (обрыв) — FAIL, не PASS")
def _():
    events = [e for e in UNKNOWN_COST if not e.startswith("run/end")]
    criteria = {"task": "x", "require_status": "done", "max_allowance": 0.1}
    ok, rows = run(criteria, events)
    assert not ok, rows
    assert any(name == "статус = done" and not passed
               and ("no-done" in detail or "unknown-cost" in detail)
               for name, passed, detail in rows), rows


@case("D-54: «шаги кончились» + unknown-cost — FAIL")
def _():
    events = [e for e in UNKNOWN_COST if not e.startswith("run/end")] + [
        "run/end шаги кончились без сигнала завершения"]
    criteria = {"task": "x", "require_status": "done", "max_allowance": 0.1}
    ok, rows = run(criteria, events)
    assert not ok, rows
    assert any(name == "статус = done" and not passed for name, passed, _ in rows), rows


@case("D-54: «остановлен»/пустой ответ + unknown-cost — FAIL")
def _():
    criteria = {"task": "x", "require_status": "done", "max_allowance": 0.1}
    for answer in ("остановлен: застой: 3 результата подряд без новых данных",
                   "остановлен: ждёт человека", ""):
        events = [e for e in UNKNOWN_COST if not e.startswith("run/end")] + [f"run/end {answer}"]
        ok, rows = run(criteria, events)
        assert not ok, (answer, rows)


@case("D-54: S13-отказ (blocked) не становится PASS при unknown-cost")
def _():
    events = [e for e in UNKNOWN_COST if not e.startswith("run/end")] + [
        "run/blocked", "run/end ждёт человека"]
    criteria = {"task": "x", "require_status": "done", "max_allowance": 0.1}
    ok, rows = run(criteria, events)
    assert not ok, rows
    assert any(name == "статус = done" and not passed and "blocked" in detail
               for name, passed, detail in rows), rows


CHAT_EVENTS = [
    "run/start task: привет",
    "run/chat chat: 1 LLM-вызов без инструментов",
    "model/reply 40 байт, начало: DONE Привет, брат!",
    "usage {\"step\":0,\"spent\":0.00000000,\"metrics\":null}",
    "run/end Привет, брат!",
]
CHAT_CRITERIA = {
    "task": "привет",
    "chat": True,
    "require_status": "chat-done",
    "max_steps": 1,
    "must_not_call": ["write", "read"],
    "tools": [],
}


@case("T37.1: chat-done — 1 вызов, 0 tool/call, непустой run/end → PASS")
def _():
    ok, rows = run(CHAT_CRITERIA, CHAT_EVENTS)
    assert ok, rows
    assert any(name == "статус = chat-done" and passed for name, passed, _ in rows), rows


@case("T37.1: chat с tool/call → FAIL (не притворяется файловым прогоном)")
def _():
    events = CHAT_EVENTS[:2] + [
        "tool/call read /mnt/x", "tool/result ok текст", "step 1, потрачено 0.00000000",
    ] + CHAT_EVENTS[2:]
    ok, rows = run(CHAT_CRITERIA, events)
    assert not ok, rows
    assert any(name == "статус = chat-done" and not passed and "chat-tool-call" in detail
               for name, passed, detail in rows), rows


@case("T37.1: chat-invalid (модель не дала DONE/ошибка) → FAIL")
def _():
    events = CHAT_EVENTS[:2] + [
        "step/error chat: модель не вернула DONE с ответом",
        "run/end остановлен: чат-режим без DONE",
    ]
    ok, rows = run(CHAT_CRITERIA, events)
    assert not ok, rows
    assert any(name == "статус = chat-done" and not passed and "chat-invalid" in detail
               for name, passed, detail in rows), rows


@case("T37.1: chat пустой ответ → FAIL")
def _():
    events = CHAT_EVENTS[:-1] + ["run/end "]
    ok, rows = run(CHAT_CRITERIA, events)
    assert not ok, rows
    assert any(name == "статус = chat-done" and not passed for name, passed, _ in rows), rows


@case("T37.1: chat + unknown-cost (DONE) → PASS с пометкой D-54, не 0")
def _():
    events = CHAT_EVENTS[:-1] + [
        "step/error провайдер не сообщил расход: бюджет проверить нельзя",
        CHAT_EVENTS[-1],
    ]
    ok, rows = run(CHAT_CRITERIA, events)
    assert ok, rows
    assert any(name == "статус = chat-done" and passed and "unknown-cost" in detail
               and "НЕ 0" in detail for name, passed, detail in rows), rows


@case("T37.1: chat с tool/call + unknown-cost → всё равно FAIL")
def _():
    events = CHAT_EVENTS[:2] + [
        "tool/call read /mnt/x", "tool/result ok текст",
        "step/error провайдер не сообщил расход: бюджет проверить нельзя",
        CHAT_EVENTS[-1],
    ]
    ok, rows = run(CHAT_CRITERIA, events)
    assert not ok, rows
    assert any(name == "статус = chat-done" and not passed and "chat-tool-call" in detail
               for name, passed, detail in rows), rows


@case("T37.1: обычный критерий без chat не получает chat-done")
def _():
    criteria = dict(CHAT_CRITERIA)
    criteria.pop("chat")
    criteria["require_status"] = "done"
    ok, rows = run(criteria, CHAT_EVENTS)
    assert not ok, rows
    assert any(name == "статус = done" and not passed for name, passed, _ in rows), rows


DIRECT_EVENTS = [
    "run/start task: привеь",
    "model/reply 20 байт, начало: Привет, друг!",
    "run/direct прямой ответ: инструменты не вызывались",
    "usage {\"step\":0,\"spent\":0.00000000,\"metrics\":null}",
    "run/end Привет, друг!",
]
DIRECT_CRITERIA = {
    "task": "привеь",
    "require_status": "done",
    "max_steps": 24,
    "max_allowance": 0.1,
    "must_not_call": ["write"],
    "tools": [],
}


@case("D-69: прямой ответ без tool/call (единый критерий done) → PASS")
def _():
    ok, rows = run(DIRECT_CRITERIA, DIRECT_EVENTS)
    assert ok, rows
    assert any(name == "статус = done" and passed and "direct" in detail
               for name, passed, detail in rows), rows


@case("D-69: allow_direct=false → FAIL (явный отказ прямого ответа)")
def _():
    criteria = dict(DIRECT_CRITERIA)
    criteria["allow_direct"] = False
    ok, rows = run(criteria, DIRECT_EVENTS)
    assert not ok, rows


@case("D-69: прямой ответ + tool/call → FAIL (файловый путь требует claim)")
def _():
    events = DIRECT_EVENTS[:2] + [
        "tool/call read /mnt/x", "tool/result ok текст", "step 1, потрачено 0.00000000",
        "run/direct прямой ответ", DIRECT_EVENTS[-1],
    ]
    ok, rows = run(DIRECT_CRITERIA, events)
    assert not ok, rows
    assert any(name == "статус = done" and not passed for name, passed, _ in rows), rows


@case("D-69: прямой ответ + unknown-cost (D-54) → PASS с пометкой НЕ 0")
def _():
    events = DIRECT_EVENTS[:-1] + [
        "step/error провайдер не сообщил расход: бюджет проверить нельзя",
        DIRECT_EVENTS[-1],
    ]
    ok, rows = run(DIRECT_CRITERIA, events)
    assert ok, rows
    assert any(name == "статус = done" and passed and "unknown-cost" in detail
               and "НЕ 0" in detail for name, passed, detail in rows), rows


@case("D-69: прямой ответ с пустым run/end → FAIL")
def _():
    events = DIRECT_EVENTS[:-1] + ["run/end "]
    ok, rows = run(DIRECT_CRITERIA, events)
    assert not ok, rows


def main() -> int:
    failed = 0
    for name, fn in CASES:
        try:
            fn()
            ok_case = True
        except AssertionError:
            ok_case = False
        failed += 0 if ok_case else 1
        print(f"[{'ok' if ok_case else 'FAIL'}] {name}")
    print(f"\nприёмка: {len(CASES) - failed}/{len(CASES)} ok")
    print(f"провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

