"""T-130: owner-gated self-spawn сабагента — заявка, owner-auth, лимиты, аудит, state-брокер.

Helper (не отдельный suite, чтобы не менять manifest-пины 151): запускается из
tests/test_contracts.py. state пишется только host-брокером approve_spawn после
owner-auth; request/deny/отказы state не меняют.
"""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.owner_auth import OwnerAuthError, setup_owner_auth  # noqa: E402
from core.self_spawn import (  # noqa: E402
    SelfSpawnError, approve_spawn, deny_spawn, list_requests, request_from_markers,
    request_spawn,
)

CASES = []
PASS = "spawn-test-passphrase-42"


def check(name, cond, detail=""):
    CASES.append((name, bool(cond), detail))


def _now() -> str:
    return "2026-12-16T17:00:00+03:00"


def _state(subagents: int = 0) -> dict:
    cells = [{"id": "main", "name": "Главная", "role": "lead", "parent": None,
              "created_at": _now()}]
    sessions = [{"id": "main-default", "cell_id": "main", "title": "Главная",
                 "created_at": _now(), "updated_at": _now(),
                 "file": "@root-history", "goal": None, "archived": False}]
    for n in range(1, subagents + 1):
        cid = f"sub-{n}-aaaa"
        cells.append({"id": cid, "name": f"Старый {n}", "role": "subagent",
                      "parent": "main", "created_at": _now()})
        sessions.append({"id": f"{cid}-default", "cell_id": cid, "title": f"Старый {n}",
                         "created_at": _now(), "updated_at": _now(),
                         "file": f"chats/{cid}.jsonl", "goal": None, "archived": False})
    return {"version": 2, "settings": {}, "cells": cells, "active_cell": "main",
            "sessions": sessions, "active_sessions": {"main": "main-default"},
            "schedules": [], "continuous": {"enabled": False, "max_rounds": 10}}


def _write_state(ui_home: Path, state: dict) -> bytes:
    data = ui_home / "data" / "state.json"
    data.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(state, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    data.write_bytes(raw)
    return raw


def _state_bytes(ui_home: Path) -> bytes:
    return (ui_home / "data" / "state.json").read_bytes()


def _audit(ui_home: Path) -> str:
    return (ui_home / "data" / "self-spawn" / "audit.jsonl").read_text(encoding="utf-8")


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)

        # 1. request: только заявка, state не меняется; агент не пишет state
        ui = root / "ui1"
        raw = _write_state(ui, _state())
        req = request_spawn(ui, "main", "Мой саботажник", requester="agent-main",
                            trace_id="4bf92f3577b34da6a3ce929d0e0e4736")
        check("request: pending-заявка создана", req["status"] == "pending"
              and req["parent_id"] == "main" and req["name"] == "Мой саботажник")
        check("request: state байт-в-байт не изменён", _state_bytes(ui) == raw)
        check("request: сабагент НЕ создан", len(json.loads(raw)["cells"]) == 1)
        check("request: audit request ok", '"action": "request"' in _audit(ui)
              and '"result": "ok"' in _audit(ui))
        check("request: audit без пароля/промпта", PASS not in _audit(ui))

        # 2. approve без/неверный owner-auth — отказ, state/заявка не изменены
        before = _state_bytes(ui)
        try:
            setup_owner_auth(ui, PASS)
        except OwnerAuthError:
            pass
        try:
            approve_spawn(ui, req["id"], "wrong-passphrase")
            wrong_ok = False
        except SelfSpawnError as error:
            wrong_ok = error.code == "owner_auth"
        check("approve: неверный owner-auth отвергнут", wrong_ok and _state_bytes(ui) == before)
        check("approve: заявка осталась pending",
              list_requests(ui, status="pending")[0]["id"] == req["id"])
        check("approve: audit refused без пароля",
              '"result": "refused"' in _audit(ui) and PASS not in _audit(ui))

        # 3. approve с owner-auth: host-брокер создаёт сабагента, LKG, сессия, аудит
        result = approve_spawn(ui, req["id"], PASS)
        created = result["created"]
        state = json.loads(_state_bytes(ui))
        sub = [c for c in state["cells"] if c["id"] == created["id"]]
        sess = [s for s in state["sessions"] if s["cell_id"] == created["id"]]
        check("approve: сабагент создан с role=subagent/parent=main",
              len(sub) == 1 and sub[0]["role"] == "subagent" and sub[0]["parent"] == "main"
              and sub[0]["name"] == "Мой саботажник")
        check("approve: default-сессия и active_sessions добавлены",
              len(sess) == 1 and sess[0]["id"] == created["session_id"]
              and state["active_sessions"].get(created["id"]) == created["session_id"])
        check("approve: active_cell не перехвачен", state["active_cell"] == "main")
        check("approve: LKG сохранён", (ui / "data" / "state.json.lkg").read_bytes() == before)
        check("approve: заявка approved+created_id", result["request"]["status"] == "approved"
              and result["request"]["created_id"] == created["id"])
        check("approve: audit ok и без пароля", '"action": "approve"' in _audit(ui)
              and '"created_id"' in _audit(ui) and PASS not in _audit(ui))
        cells_after = len(state["cells"])
        before2 = _state_bytes(ui)
        try:
            approve_spawn(ui, req["id"], PASS)
            dbl = False
        except SelfSpawnError as error:
            dbl = error.code == "not_pending"
        check("approve: повторная заявка не создаёт второго", dbl and _state_bytes(ui) == before2
              and len(json.loads(before2)["cells"]) == cells_after)

        # 4. deny: owner отклоняет, state не меняется
        ui2 = root / "ui2"
        raw2 = _write_state(ui2, _state())
        try:
            setup_owner_auth(ui2, PASS)
        except OwnerAuthError:
            pass
        req2 = request_spawn(ui2, "main", "Отклонённый")
        denied = deny_spawn(ui2, req2["id"], PASS, "owner_denied")
        check("deny: status denied, state не изменён",
              denied["status"] == "denied" and _state_bytes(ui2) == raw2
              and len(json.loads(raw2)["cells"]) == 1)
        check("deny: audit deny", '"action": "deny"' in _audit(ui2))

        # 5. невалидные имена/родитель — отказ без заявки/state
        for bad_name in ("", "a" * 65, "bad/name", "line\nbreak", ".."):
            try:
                request_spawn(ui2, "main", bad_name)
                bad_ok = False
            except SelfSpawnError as error:
                bad_ok = error.code == "invalid_name"
            check(f"refuse: имя {bad_name[:8]!r} отвергнуто", bad_ok
                  and _state_bytes(ui2) == raw2)
        for parent in ("missing", "sub-1-aaaa"):
            state_bad = _state(subagents=1)
            ui_bad = root / f"ui-parent-{parent}"
            _write_state(ui_bad, state_bad)
            try:
                request_spawn(ui_bad, parent, "X")
                parent_ok = False
            except SelfSpawnError as error:
                parent_ok = error.code == "invalid_parent"
            check(f"refuse: parent={parent} отвергнут", parent_ok
                  and len(json.loads(_state_bytes(ui_bad))["cells"]) == 2)

        # 6. дубли имени и лимиты
        try:
            request_spawn(ui, "main", "мой саботажник")
            dup_ok = False
        except SelfSpawnError as error:
            dup_ok = error.code == "duplicate_name"
        check("refuse: дубль имени (casefold) отвергнут", dup_ok and _state_bytes(ui) == before2)
        ui_lim = root / "ui-lim"
        raw_lim = _write_state(ui_lim, _state(subagents=8))
        try:
            request_spawn(ui_lim, "main", "Девятый")
            lim_ok = False
        except SelfSpawnError as error:
            lim_ok = error.code == "limit_per_parent"
        check("refuse: лимит 8 сабагентов у parent", lim_ok and _state_bytes(ui_lim) == raw_lim)
        ui_pending = root / "ui-pending"
        raw_pending = _write_state(ui_pending, _state())
        for n in range(4):
            request_spawn(ui_pending, "main", f"Pending {n}")
        try:
            request_spawn(ui_pending, "main", "Pending 5")
            pending_ok = False
        except SelfSpawnError as error:
            pending_ok = error.code == "limit_pending"
        check("refuse: лимит 4 pending-заявок", pending_ok
              and _state_bytes(ui_pending) == raw_pending
              and len(list_requests(ui_pending, status="pending")) == 4)

        # 7. нет/битый state — отказ, state не создаётся
        ui_none = root / "ui-none"
        try:
            request_spawn(ui_none, "main", "No state")
            none_ok = False
        except SelfSpawnError as error:
            none_ok = error.code == "no_state"
        check("refuse: нет state.json — заявка не создаётся", none_ok
              and not (ui_none / "data" / "state.json").exists())
        ui_corrupt = root / "ui-corrupt"
        (ui_corrupt / "data").mkdir(parents=True)
        (ui_corrupt / "data" / "state.json").write_text("{broken", encoding="utf-8")
        try:
            request_spawn(ui_corrupt, "main", "Corrupt")
            corrupt_ok = False
        except SelfSpawnError as error:
            corrupt_ok = error.code == "state_invalid"
        check("refuse: битый state — заявка не создаётся", corrupt_ok
              and (ui_corrupt / "data" / "state.json").read_text(encoding="utf-8") == "{broken")

        # 8. CLI: request/list/approve через owner-auth env; ошибки rc=2
        ui_cli = root / "ui-cli"
        _write_state(ui_cli, _state())
        try:
            setup_owner_auth(ui_cli, PASS)
        except OwnerAuthError:
            pass
        env = os.environ.copy()
        env["HERNESS_OWNER_PASSPHRASE"] = PASS
        env["PYTHONIOENCODING"] = "utf-8"
        proc_req = subprocess.run(
            [sys.executable, str(ROOT / "bin" / "self_spawn.py"), "request",
             "--parent", "main", "--name", "CLI сабагент", "--ui-home", str(ui_cli)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, env=env)
        cli_req = json.loads(proc_req.stdout) if proc_req.stdout.strip().startswith("{") else {}
        proc_approve = subprocess.run(
            [sys.executable, str(ROOT / "bin" / "self_spawn.py"), "approve",
             "--request", cli_req.get("id", ""), "--ui-home", str(ui_cli)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, env=env)
        cli_state = json.loads(_state_bytes(ui_cli))
        check("CLI: request+approve rc=0 и сабагент в state",
              proc_req.returncode == 0 and proc_approve.returncode == 0
              and any(c.get("name") == "CLI сабагент" for c in cli_state["cells"]),
              proc_req.stderr + proc_approve.stderr)
        check("CLI: пароль не попал в stdout/stderr/audit",
              PASS not in (proc_req.stdout + proc_req.stderr + proc_approve.stdout + proc_approve.stderr + _audit(ui_cli)))
        proc_bad = subprocess.run(
            [sys.executable, str(ROOT / "bin" / "self_spawn.py"), "request",
             "--parent", "main", "--name", "bad/name", "--ui-home", str(ui_cli)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, env=env)
        check("CLI: плохое имя → rc=2, state не меняется",
              proc_bad.returncode == 2 and any(c.get("name") == "CLI сабагент" for c in json.loads(_state_bytes(ui_cli))["cells"]))

        # 9. маркер из ответа главного: только pending-заявка, state не меняется
        ui_marker = root / "ui-marker"
        raw_marker = _write_state(ui_marker, _state())
        marker_result = request_from_markers(
            ui_marker, "main", 'Готово. [[herness-spawn-subagent: name="Маркерный"]]', limit=2)
        check("marker: pending-заявка из маркера, state не изменён",
              len(marker_result["requests"]) == 1
              and marker_result["requests"][0]["status"] == "pending"
              and _state_bytes(ui_marker) == raw_marker
              and len(json.loads(raw_marker)["cells"]) == 1)
        bad_marker = request_from_markers(ui_marker, "main",
                                          "[[herness-spawn-subagent: name=bad/name]]")
        check("marker: плохое имя отвергнуто, заявка не создана",
              bad_marker["refused"] == ["invalid_name"] and len(list_requests(ui_marker)) == 1)

    failed = sum(1 for _, ok, _ in CASES if not ok)
    for name, ok, detail in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if not ok and detail else ""))
    print(f"\nT-130: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
