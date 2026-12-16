"""T-133: self-spawn runtime/host hook — маркер главного → pending-заявка T-130.

Helper (не suite): проверяет, что хук читает только run/end ответа, вызывает
request_from_markers (лимиты/аудит T-130), не вызывает approve/deny, не пишет state
и не создаёт ячейку; мусор/злые маркеры/чужие события ничего не создают.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin.self_spawn_hook import process_journal  # noqa: E402
from core.self_spawn import list_requests  # noqa: E402

CASES = []


def check(name, cond, detail=""):
    CASES.append((name, bool(cond), detail))


def journal_bytes(events: list[str]) -> bytes:
    out = bytearray(b"HSJ3" + (3).to_bytes(4, "little"))
    records = [(1, text.encode("utf-8")) for text in events] + [(2, b"")]
    prev = b"\x00\x00\x00\x00"
    for seq, (kind, payload) in enumerate(records, start=1):
        head = len(payload).to_bytes(4, "little") + seq.to_bytes(8, "little")
        fragment = hashlib.sha256(head + prev + bytes([kind]) + payload).digest()
        crc = int.from_bytes(fragment[:4], "little")
        out += head + crc.to_bytes(4, "little") + bytes([kind]) + payload
        prev = crc.to_bytes(4, "little")
    return bytes(out)


def _now() -> str:
    return "2026-12-16T17:40:00+03:00"


def _state() -> dict:
    return {
        "version": 2, "settings": {},
        "cells": [{"id": "main", "name": "Главная", "role": "lead", "parent": None,
                   "created_at": _now()}],
        "active_cell": "main",
        "sessions": [{"id": "main-default", "cell_id": "main", "title": "Главная",
                      "created_at": _now(), "updated_at": _now(), "file": "@root-history",
                      "goal": None, "archived": False}],
        "active_sessions": {"main": "main-default"}, "schedules": [], "continuous": {},
    }


def _write_state(ui: Path) -> bytes:
    data = ui / "data" / "state.json"
    data.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(_state(), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    data.write_bytes(raw)
    return raw


def _audit(ui: Path) -> str:
    p = ui / "data" / "self-spawn" / "audit.jsonl"
    return p.read_text(encoding="utf-8") if p.is_file() else ""


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)

        # 1. валидный маркер в run/end → pending-заявка, state не изменён
        ui = root / "ui"
        raw = _write_state(ui)
        journal = root / "journal.bin"
        answer = "Готово. [[herness-spawn-subagent: name=\"Мой сабагент\"]]"
        journal.write_bytes(journal_bytes(["run/start task", "run/end " + answer]))
        res = process_journal(ui, journal)
        check("hook: маркер из run/end → pending-заявка",
              res["markers"] == 1 and len(res["requests"]) == 1
              and res["requests"][0]["status"] == "pending"
              and res["requests"][0]["name"] == "Мой сабагент", res)
        check("hook: state байт-в-байт не изменён", (ui / "data" / "state.json").read_bytes() == raw)
        check("hook: сабагент/сессия не созданы", len(json.loads(raw)["cells"]) == 1
              and len(json.loads(raw)["sessions"]) == 1)
        check("hook: audit request T-130", '"action": "request"' in _audit(ui)
              and '"result": "ok"' in _audit(ui))
        check("hook: заявка только pending, не approved/denied",
              list_requests(ui)[0]["status"] == "pending")
        check("hook: audit/заявка без текста ответа", "Готово." not in _audit(ui)
              and "Готово." not in (ui / "data" / "self-spawn" / "requests").glob("*.json").__next__().read_text(encoding="utf-8"))

        # 2. маркер в run/start/model/reply, но НЕ в run/end → ничего
        ui2 = root / "ui2"
        raw2 = _write_state(ui2)
        j2 = root / "journal2.bin"
        j2.write_bytes(journal_bytes([
            "run/start [[herness-spawn-subagent: name=\"Из промпта\"]]",
            "model/reply [[herness-spawn-subagent: name=\"Из мысли\"]]",
            "run/end обычный ответ без маркера",
        ]))
        r2 = process_journal(ui2, j2)
        check("hook: маркер вне run/end не создаёт заявку",
              r2["markers"] == 0 and r2["requests"] == []
              and list_requests(ui2) == [] and (ui2 / "data" / "state.json").read_bytes() == raw2)

        # 3. злые/битые маркеры: ничего не создают, state цел
        bad_answers = [
            "[[herness-spawn-subagent: name=\"bad/name\"]]",
            "[[herness-spawn-subagent: name=\"bad<script>\"]]",
            "[[herness-spawn-subagent: name=\"" + "x" * 65 + "\"]]",
            "[[herness-spawn-subagent: name=\"../escape\"]]",
            "[[herness-spawn-subagent: name=]]",
            "[[herness-spawn-subagent: name=\"\"]]",
            "[[herness-spawn-subagent: name=\"line\nbreak\"]]",
        ]
        ui3 = root / "ui3"
        raw3 = _write_state(ui3)
        j3 = root / "journal3.bin"
        for answer in bad_answers:
            j3.write_bytes(journal_bytes(["run/end " + answer]))
            rr = process_journal(ui3, j3)
            if rr["requests"] or list_requests(ui3):
                check("hook: злой маркер отвергнут", False, answer)
                break
        else:
            check("hook: злые/битые маркеры не создают заявку/ячейку",
                  list_requests(ui3) == [] and (ui3 / "data" / "state.json").read_bytes() == raw3)
        check("hook: audit содержит refused по злым маркерам", '"result": "refused"' in _audit(ui3))

        # 4. несколько маркеров: максимум 2, дубль отвергается лимитом T-130
        ui4 = root / "ui4"
        raw4 = _write_state(ui4)
        j4 = root / "journal4.bin"
        j4.write_bytes(journal_bytes([
            "run/end " + "[[herness-spawn-subagent: name=\"A\"]] "
            "[[herness-spawn-subagent: name=\"B\"]] "
            "[[herness-spawn-subagent: name=\"C\"]]"]))
        r4 = process_journal(ui4, j4, limit=2)
        check("hook: не больше 2 заявок за ответ", len(r4["requests"]) == 2
              and {x["name"] for x in r4["requests"]} == {"A", "B"}
              and (ui4 / "data" / "state.json").read_bytes() == raw4)
        ui5 = root / "ui5"
        raw5 = _write_state(ui5)
        j5 = root / "journal5.bin"
        j5.write_bytes(journal_bytes(["run/end [[herness-spawn-subagent: name=\"A\"]] "
                                      "[[herness-spawn-subagent: name=\"a\"]]"]))
        r5 = process_journal(ui5, j5)
        check("hook: дубль имени в одном ответе отвергнут", len(r5["requests"]) == 1
              and r5["refused"] == ["duplicate_name"]
              and (ui5 / "data" / "state.json").read_bytes() == raw5)

        # 5. лимит pending T-130 действует через хук (4 pending → 5-й refused)
        ui6 = root / "ui6"
        raw6 = _write_state(ui6)
        for i in range(4):
            jj = root / f"pending-{i}.bin"
            jj.write_bytes(journal_bytes([f"run/end [[herness-spawn-subagent: name=\"P{i}\"]]"]))
            process_journal(ui6, jj)
        j6 = root / "pending-4.bin"
        j6.write_bytes(journal_bytes(["run/end [[herness-spawn-subagent: name=\"P5\"]]"]))
        r6 = process_journal(ui6, j6)
        check("hook: лимит 4 pending T-130 соблюдён",
              r6["requests"] == [] and "limit_pending" in r6["refused"]
              and len(list_requests(ui6, status="pending")) == 4
              and (ui6 / "data" / "state.json").read_bytes() == raw6)

        # 6. нет/мусорный журнал — нет заявок/state
        ui7 = root / "ui7"
        raw7 = _write_state(ui7)
        r7 = process_journal(ui7, root / "missing.bin")
        badj = root / "garbage.bin"
        badj.write_bytes(b"not-a-journal")
        r8 = process_journal(ui7, badj)
        check("hook: отсутствует/битый журнал — no-op", r7["requests"] == [] and r8["requests"] == []
              and list_requests(ui7) == [] and (ui7 / "data" / "state.json").read_bytes() == raw7)
        check("hook: ошибка журнала отмечена, но не исключение",
              r7.get("error") == "journal_missing" and r8.get("requests") == [])

        # 7. CLI: rc=0, JSON, state не изменён; пароль/текст не нужны
        ui8 = root / "ui8"
        raw8 = _write_state(ui8)
        j8 = root / "journal8.bin"
        j8.write_bytes(journal_bytes(["run/end СекретВнеМаркера [[herness-spawn-subagent: name=\"CLI\"]]"]))
        proc = subprocess.run(
            [sys.executable, str(ROOT / "bin" / "self_spawn_hook.py"),
             "--journal", str(j8), "--ui-home", str(ui8), "--parent", "main"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        cli = json.loads(proc.stdout) if proc.stdout.strip().startswith("{") else {}
        check("CLI hook: rc=0, pending-заявка, state не изменён",
              proc.returncode == 0 and cli.get("markers") == 1
              and len(cli.get("requests", [])) == 1
              and (ui8 / "data" / "state.json").read_bytes() == raw8)
        check("CLI hook: сырой текст ответа не в выводе/аудите",
              "СекретВнеМаркера" not in proc.stdout and "СекретВнеМаркера" not in _audit(ui8))

        # 8. accept-run: хук встроен, но gated (активный root не включает по умолчанию)
        accept = (ROOT / "core-rs" / "accept-run.ps1").read_text(encoding="utf-8")
        hook_src = (ROOT / "bin" / "self_spawn_hook.py").read_text(encoding="utf-8")
        check("accept-run: hook gated env и вызов после ответа",
              "HERNESS_SELF_SPAWN_HOOK" in accept and "Invoke-SelfSpawnHook" in accept
              and "self_spawn_hook.py" in accept
              and accept.count("Invoke-SelfSpawnHook $") >= 2)
        check("hook: approve/deny не импортируются и не вызываются",
              "approve_spawn" not in hook_src and "deny_spawn" not in hook_src
              and "request_from_markers" in hook_src)

    failed = sum(1 for _, ok, _ in CASES if not ok)
    for name, ok, detail in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if not ok and detail else ""))
    print(f"\nT-133: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
