"""Тесты контрактов. Без pytest: stdlib-only (ADR-0005).

Запуск: python tests/test_contracts.py
Правило: на каждый запрет — посаженное нарушение. Иначе запрет декоративен (P10).
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.contracts import Artifact, Boundary, Claim, ContractError, Event, Report, Request, verdict  # noqa: E402
from core.task_protocol import (  # noqa: E402
    AttemptLog, Evidence, QuestionQueue, Task, TaskBoard, TaskProtocolError,
    archive_board, block_task, ensure_questions, import_legacy, load_stuck, load_task_archive,
    record_attempt,
    render_agent_state, render_worklist, unblock_task,
)
from core.task_dispatch import dispatch  # noqa: E402
from core.task_loop import LoopError, LoopPaths, run_loop  # noqa: E402
from core.rescue import (  # noqa: E402
    RescueError, disable_ui_extension, rescue_destructive, rescue_export, rescue_last_error,
    rescue_list_lkg, rescue_logs, rescue_safe_mode, rescue_safe_mode_off, rescue_status,
    restore_image_lkg, restore_ui_state,
)
from core.owner_auth import (  # noqa: E402
    OwnerAuthError, owner_auth_status, owner_auth_path, setup_owner_auth, verify_owner_auth,
)
from core.cell_forge import (  # noqa: E402
    CellForgeError, approve_cell, list_cells, propose_cell, revoke_cell, validate_cell_spec,
)
from core.lead_cycle import Check, render_markdown, summarize  # noqa: E402

CASES: list[tuple[str, bool, callable]] = []


def case(name: str, should_raise: bool):
    def wrap(fn):
        CASES.append((name, should_raise, fn))
        return fn
    return wrap


@case("валидное наблюдение проходит", False)
def _():
    Claim(
        id="C-0001",
        text="холодный старт headless p50 = 0,46 с",
        type="observation",
        origin="observed",
        evidence=("runs/bench-1/meta.json",),
        not_claimed=("что так же на другой машине",),
    ).validate()


@case("«доказано» при observation отбивается (P3)", True)
def _():
    Claim(
        id="C-0002",
        text="это доказано прогоном",
        type="observation",
        origin="observed",
        evidence=("runs/x",),
        not_claimed=("ничего",),
    ).validate()


@case("утверждение без границы отбивается (P5)", True)
def _():
    Claim(id="C-0003", text="файл записан", type="observation", origin="observed", evidence=("a",)).validate()


@case("тип test без свидетельства отбивается (P2)", True)
def _():
    Claim(id="C-0004", text="тест прошёл", type="test", origin="observed",
          not_claimed=("ничего",)).validate()


@case("origin=model не может быть proof (P16)", True)
def _():
    Claim(id="C-0005", text="теорема верна", type="proof", origin="model",
          evidence=("lemma.md",), not_claimed=("формализация",)).validate()


@case("плохой sha артефакта отбивается", True)
def _():
    Artifact(sha256="deadbeef", path="a.txt", bytes=3).validate()


@case("событие без домена в типе отбивается", True)
def _():
    Event(seq=1, run_id="r1", type="step", payload={}).validate()


@case("отчёт без границы не создаётся (P5)", True)
def _():
    Report(run_id="r1", task="проверить", claims=(), boundaries=()).validate()


@case("вердикт в закрытом словаре (P6)", False)
def _():
    text = verdict("кодировку", "корпус", "R-2026-10", 91.5)
    assert "покрытие 91.5%" in text, text


@case("вердикт с покрытием вне диапазона отбивается", True)
def _():
    verdict("кодировку", "корпус", "R", 120)

@case("валидная граница проходит", False)
def _():
    Boundary(id="B-0001", owner="ed25519:aaa", version=1, scope="обмен артефактами",
             allow=("read", "propose"), deny=("publish",),
             not_claimed=("платежи", "передачу прав")).validate()


@case("разрешено и запрещено одновременно — отказ", True)
def _():
    Boundary(id="B-0002", owner="ed25519:aaa", version=1, scope="x",
             allow=("read",), deny=("read",), not_claimed=("ничего",)).validate()


@case("граница без not_claimed — отказ", True)
def _():
    Boundary(id="B-0003", owner="ed25519:aaa", version=1, scope="x", allow=("read",)).validate()


@case("пустая граница — отказ", True)
def _():
    Boundary(id="B-0004", owner="ed25519:aaa", version=1, scope="x",
             not_claimed=("ничего",)).validate()


@case("версия меньше единицы — отказ", True)
def _():
    Boundary(id="B-0005", owner="ed25519:aaa", version=0, scope="x",
             allow=("read",), not_claimed=("ничего",)).validate()


@case("плохой срок действия — отказ", True)
def _():
    Boundary(id="B-0006", owner="ed25519:aaa", version=1, scope="x",
             allow=("read",), not_claimed=("ничего",), expires="31.12.2026").validate()
@case("разбор запроса с закрытой неопределённостью проходит", False)
def _():
    Request(
        goal="построить ядро M1",
        defined=("нужен журнал", "нужен артефакт"),
        undefined=("что делать при обрыве", "какой провайдер"),
        questions=("какой провайдер?",),
        experiments=("E-0002",),
        assumptions=("обрыв — отдельная задача",),
        closures=("ask", "experiment"),
        next_actions=("написать журнал",),
    ).validate()


@case("разбор без цели — отказ", True)
def _():
    Request(goal="", next_actions=("x",)).validate()


@case("разбор без действий — отказ", True)
def _():
    Request(goal="что-то").validate()


@case("неопределённость без закрытия — отказ", True)
def _():
    Request(goal="x", undefined=("a", "b", "c"), questions=("a?",), next_actions=("y",)).validate()


def _task(**overrides):
    values = {
        "id": "T-001",
        "title": "проверить контракт",
        "kind": "build",
        "goal": "D-101 / M34",
        "acceptance": "validate() и тест дают rc=0",
        "created_at": "2026-12-15T20:00:00Z",
        # D-136: fixture predates the UI-impact policy; keep it legacy so it
        # remains a valid pre-policy task under the T-417 unknown gate.
        "ui_impact": "legacy",
    }
    values.update(overrides)
    return Task(**values)


@case("task: открытая задача с критерием проходит", False)
def _():
    _task().validate()


@case("task: без acceptance — отказ", True)
def _():
    _task(acceptance="").validate()


@case("task: done без вердикта — отказ", True)
def _():
    _task(
        status="done",
        owner="lead",
        claimed_at="2026-12-15T20:01:00Z",
        finished_at="2026-12-15T20:02:00Z",
        limitations="только синтетический fixture",
        evidence=(Evidence(kind="command", ref="python -c pass", rc=0),),
    ).validate()


@case("task: PASS без limitations — отказ", True)
def _():
    _task(
        status="done",
        owner="lead",
        claimed_at="2026-12-15T20:01:00Z",
        finished_at="2026-12-15T20:02:00Z",
        verdict="PASS",
        evidence=(Evidence(kind="command", ref="python -c pass", rc=0),),
    ).validate()


@case("task: PASS с rc=0 и limitations — проходит", False)
def _():
    _task(
        status="done",
        owner="lead",
        claimed_at="2026-12-15T20:01:00Z",
        finished_at="2026-12-15T20:02:00Z",
        verdict="PASS",
        evidence=(Evidence(kind="command", ref="python -c pass", rc=0),),
        limitations="только синтетический fixture",
    ).validate()


@case("task: PASS только с файлом без sha256 — отказ", True)
def _():
    _task(
        status="done",
        owner="lead",
        claimed_at="2026-12-15T20:01:00Z",
        finished_at="2026-12-15T20:02:00Z",
        verdict="PASS",
        evidence=(Evidence(kind="file", ref="runs/x.txt"),),
        limitations="нет",
    ).validate()


@case("task: VOID без reason — отказ", True)
def _():
    _task(
        status="done",
        owner="lead",
        claimed_at="2026-12-15T20:01:00Z",
        finished_at="2026-12-15T20:02:00Z",
        verdict="VOID",
        evidence=(Evidence(kind="command", ref="python -c fail", rc=1),),
        limitations="инструмент не откалиброван",
    ).validate()


@case("task: N-A без reason — отказ", True)
def _():
    _task(
        status="done",
        owner="lead",
        claimed_at="2026-12-15T20:01:00Z",
        finished_at="2026-12-15T20:02:00Z",
        verdict="N-A",
        evidence=(Evidence(kind="file", ref="docs/search.txt", sha256="0" * 64),),
        limitations="нет носителя в этом окне",
    ).validate()


@case("task: UNKNOWN не закрывает задачу", True)
def _():
    _task(
        status="done",
        owner="lead",
        claimed_at="2026-12-15T20:01:00Z",
        finished_at="2026-12-15T20:02:00Z",
        verdict="UNKNOWN",
        evidence=(Evidence(kind="command", ref="python -c pass", rc=0),),
        limitations="не измерено",
    ).validate()


@case("task: experiment требует prereg до работы", True)
def _():
    _task(kind="experiment", status="claimed", owner="lead",
          claimed_at="2026-12-15T20:01:00Z").validate()


@case("task: experiment done требует controls fires/silent/specific", True)
def _():
    _task(
        kind="experiment",
        status="done",
        owner="lead",
        claimed_at="2026-12-15T20:01:00Z",
        finished_at="2026-12-15T20:02:00Z",
        prereg="lab/prereg/E-1.json",
        verdict="PASS",
        evidence=(Evidence(kind="command", ref="python tests/exp.py", rc=0),),
        limitations="только fixture",
        controls={"fires": "bad input", "silent": "good input"},
    ).validate()


@case("task: evidence command без rc — отказ", True)
def _():
    Evidence(kind="command", ref="python -c pass").validate()


@case("board: дубль id — отказ", True)
def _():
    board = TaskBoard(tasks=[_task(), _task()])
    board.validate()


@case("board: next берёт impact/cost/tie и пропускает blocker", False)
def _():
    board = TaskBoard(tasks=[
        _task(id="T-001", impact=4, cost="M", tie=0),
        _task(id="T-002", impact=5, cost="L", tie=0),
        _task(id="T-003", impact=5, cost="M", tie=-1),
        _task(id="T-004", impact=5, cost="M", tie=2),
        _task(id="T-005", impact=5, cost="S", tie=0, blocked_by=("T-007",)),
        _task(id="T-006", status="done", owner="lead", impact=1, cost="L",
              claimed_at="2026-12-15T20:01:00Z", finished_at="2026-12-15T20:02:00Z",
              verdict="PASS", evidence=(Evidence(kind="command", ref="true", rc=0),),
              limitations="fixture"),
    ])
    board.validate()
    assert board.next_task() is not None and board.next_task().id == "T-004"


@case("board: claim/finish проходит и требует владельца", False)
def _():
    board = TaskBoard(tasks=[_task()])
    board.claim("T-001", "lead")
    assert board.task("T-001").status == "claimed"
    board.finish("T-001", "lead", {
        "verdict": "PASS",
        "evidence": [{"kind": "command", "ref": "python -c pass", "rc": 0}],
        "limitations": "только синтетический fixture",
        "agent_impact": "no",
        "agent_note": "не влияет",
    })
    board.validate()
    assert board.task("T-001").status == "done"


@case("board: finish чужим владельцем — отказ", True)
def _():
    board = TaskBoard(tasks=[_task()])
    board.claim("T-001", "lead")
    board.finish("T-001", "other", {
        "verdict": "PASS",
        "evidence": [{"kind": "command", "ref": "true", "rc": 0}],
        "limitations": "fixture",
    })


@case("board: blocked без question — отказ", True)
def _():
    _task(status="blocked").validate()


@case("T-102: активные legacy → blocked-триаж; legacy не переписан; completed не импортирован", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        queue_path = Path(td) / "queue.json"
        map_path = Path(td) / "legacy-map.json"
        queue = {
            "schema": "lab.queue.v1",
            "updated": "2026-12-15T20:00:00+03:00",
            "items": [
                {"id": "task-10", "title": "legacy in progress", "status": "in_progress",
                 "impact": 5, "cost": "M", "tie": -2, "owner": "herness-dev", "why": "старый контекст"},
                {"id": "task-2", "title": "legacy pending", "status": "pending",
                 "impact": 4, "cost": "S", "tie": 1, "owner": "room-ui", "why": "ожидает"},
                {"id": "owner-q1", "title": "legacy owner gate", "status": "owner_gated",
                 "impact": 3, "cost": "L", "tie": 0, "owner": "owner", "why": "Q-1"},
                {"id": "task-1", "title": "legacy completed", "status": "completed",
                 "impact": 5, "cost": "S", "tie": 0, "why": "уже закрыто"},
            ],
        }
        queue_path.write_text(json.dumps(queue, ensure_ascii=False), encoding="utf-8")
        original = queue_path.read_bytes()
        board = TaskBoard(tasks=[_task(id="T-101")])
        result = import_legacy(board, queue_path, map_path, now="2026-12-15T20:10:00Z")
        assert result["counts"]["active"] == 3
        assert result["counts"]["imported"] == 3
        assert result["counts"]["skipped_completed"] == 1
        assert queue_path.read_bytes() == original, "legacy queue не должен меняться"
        assert board.task("T-201").id == "T-201"
        assert board.task("T-201").status == "blocked"
        assert board.task("T-201").question and board.task("T-201").verdict is None
        assert board.task("T-201").trace_id == "legacy:task-2"
        assert board.task("T-202").trace_id == "legacy:task-10"
        assert board.task("T-203").trace_id == "legacy:owner-q1"
        assert all("legacy:task-1" != (task.trace_id or "") for task in board.tasks)
        board.validate()
        again = import_legacy(board, queue_path, map_path, now="2026-12-15T20:11:00Z")
        assert again["counts"]["imported"] == 0
        assert again["counts"]["already_present"] == 3
        assert len(board.tasks) == 4
        saved = json.loads(map_path.read_text(encoding="utf-8"))
        assert saved["schema"] == "herness.legacy-migration.v1"
        assert saved["source_sha256"] == result["source_sha256"]
        assert saved["items"]["task-2"]["task_id"] == "T-201"
        assert saved["counts"]["skipped_completed"] == 1


@case("T-103: вопрос сохраняется, ответ не удаляет запись, unblock только после ответа", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        board = TaskBoard(tasks=[_task(id="T-101")])
        board.claim("T-101", "lead")
        qpath = Path(td) / "questions.jsonl"
        queue = QuestionQueue(path=qpath)
        task, q = block_task(board, queue, "T-101", "lead", "Какой критерий приёмки?")
        assert task.status == "blocked" and task.question
        assert q.status == "open" and q.owner == "owner"
        assert qpath.exists()
        assert ensure_questions(board, queue) == [], "открытый вопрос не дублируется"
        try:
            unblock_task(board, queue, "T-101", "lead")
            raise AssertionError("unblock с открытым вопросом должен быть отказом")
        except TaskProtocolError:
            pass
        queue.answer(q.id, "Критерий: тест зелёный.", "owner")
        reopened = QuestionQueue.load(qpath)
        record = reopened.by_id(q.id)
        assert record.status == "answered" and record.answer == "Критерий: тест зелёный."
        assert record.answered_by == "owner" and record.answered_at
        task = unblock_task(board, reopened, "T-101", "lead")
        assert task.status == "open" and task.question is None
        assert reopened.by_id(q.id).status == "answered", "ответ не теряется после unblock"


@case("T-103: 3 одинаковых FAIL/measure — stuck-guard, вопрос и разбор; 2 — нет", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        board = TaskBoard(tasks=[_task(id="T-102")])
        board.claim("T-102", "lead")
        qpath = Path(td) / "questions.jsonl"
        apath = Path(td) / "attempts.jsonl"
        spath = Path(td) / "stuck.jsonl"
        queue = QuestionQueue(path=qpath)
        attempts = AttemptLog(path=apath)
        first = record_attempt(board, attempts, queue, spath, "T-102", "lead", "FAIL", measure="0", at="2026-12-15T20:20:00Z")
        second = record_attempt(board, attempts, queue, spath, "T-102", "lead", "FAIL", measure="0", at="2026-12-15T20:21:00Z")
        assert not first["stuck"] and not second["stuck"]
        assert board.task("T-102").status == "claimed"
        third = record_attempt(board, attempts, queue, spath, "T-102", "lead", "FAIL", measure="0", at="2026-12-15T20:22:00Z")
        assert third["stuck"]
        assert board.task("T-102").status == "blocked"
        assert board.task("T-102").question and "Stuck-guard" in board.task("T-102").question
        assert queue.open_for_task("T-102")
        assert len(load_stuck(spath)) == 1
        assert load_stuck(spath)[0]["outcome"] == "FAIL"
        assert board.next_task() is None, "stuck-задача не должна выбираться next"
        reloaded = AttemptLog.load(apath)
        assert len(reloaded.for_task("T-102")) == 3
        assert queue.by_id(third["question"]["id"]).status == "open"


@case("T-103: worklist/AGENT_STATE генерируются детерминированно и показывают next/вопросы", False)
def _():
    board = TaskBoard(tasks=[_task(id="T-101"), _task(id="T-102", status="blocked", question="Нужен критерий?")])
    queue = QuestionQueue()
    ensure_questions(board, queue, asked_at="2026-12-15T20:30:00Z")
    work = render_worklist(board, queue)
    state = render_agent_state(board, queue)
    assert "WORKLIST" in work and "Следующая задача" in work
    assert "Нужен критерий?" in work and "T-102" in work
    assert "AGENT_STATE" in state and "T-101" in state
    assert "T-102" in state and "Нужен критерий?" in state
    assert work == render_worklist(board, queue)
    assert state == render_agent_state(board, queue)
    assert queue.open_questions()[0].owner == "owner"


@case("T-125: автодиспетчер — round-robin open→двум агентам, не более max/агента, blocked не назначается, dry-run", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        board_path = Path(td) / "board.json"
        board = TaskBoard(tasks=[
            Task(id="T-301", title="A", kind="build", goal="g", acceptance="a", impact=5, cost="S", tie=1,
                 ui_impact="no", ui_note="test: no UI"),
            Task(id="T-302", title="B", kind="build", goal="g", acceptance="a", impact=4, cost="S", tie=1,
                 ui_impact="no", ui_note="test: no UI"),
            Task(id="T-303", title="C", kind="build", goal="g", acceptance="a", impact=3, cost="S", tie=1,
                 ui_impact="no", ui_note="test: no UI"),
            Task(id="T-304", title="blocked", kind="build", goal="g", acceptance="a", status="blocked",
                 question="нужен ответ владельца"),
        ])
        board.validate()
        board.save(board_path)
        result = dispatch(board_path, max_per_agent=1)
        assert [a["task_id"] for a in result["assignments"]] == ["T-301", "T-302"]
        assert [a["agent"] for a in result["assignments"]] == ["herness-dev", "room-ui"]
        assert result["remaining_open"] == 1
        assert (Path(td) / "dispatch.json").is_file()
        assert "finish lab/tasks/board.json T-301" in result["assignments"][0]["prompt"]
        reloaded = TaskBoard.load(board_path)
        assert reloaded.task("T-301").owner == "herness-dev"
        assert reloaded.task("T-302").owner == "room-ui"
        assert reloaded.task("T-303").status == "open"
        assert reloaded.task("T-304").status == "blocked"
        second = dispatch(board_path, max_per_agent=1)
        assert second["assignments"] == [], "лимит 1 активной на агента должен блокировать новые"
        assert second["remaining_open"] == 1

        dry_path = Path(td) / "dry.json"
        dry = TaskBoard(tasks=[
            Task(id="T-305", title="D", kind="build", goal="g", acceptance="a", impact=2, cost="S",
                 ui_impact="no", ui_note="test: no UI"),
        ])
        dry.save(dry_path)
        preview = dispatch(dry_path, write=False)
        assert [a["task_id"] for a in preview["assignments"]] == ["T-305"]
        assert TaskBoard.load(dry_path).task("T-305").status == "open", "dry-run не меняет доску"


@case("T-104/T-347: раннер сам берёт next, submit, пишет видимость и соблюдает бюджет", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        board_path = root / "board.json"
        board = TaskBoard(tasks=[_task(id="T-001"), _task(id="T-002", impact=1)])
        board.save(board_path)
        paths = LoopPaths(
            board=board_path, questions=root / "questions.jsonl",
            attempts=root / "attempts.jsonl", stuck=root / "stuck.jsonl",
            out_dir=root, lock=root / "loop.lock",
        )
        seen = {}

        def executor(context):
            seen["task"] = context["task"]["id"]
            return {"verdict": "PASS", "evidence": [{"kind": "command", "ref": "fake", "rc": 0}],
                    "limitations": "fake executor"}

        report = run_loop(paths, "lead", executor, max_tasks=1, max_attempts=3)
        assert report.stop_reason == "max_tasks"
        assert report.finished and report.finished[0]["task"] == "T-001"
        assert seen["task"] == "T-001"
        assert TaskBoard.load(board_path).task("T-001").status == "submitted"
        assert not paths.lock.exists(), "lock должен освобождаться"
        assert (root / "WORKLIST.md").exists() and (root / "AGENT_STATE.md").exists()
        assert "T-002" in (root / "AGENT_STATE.md").read_text(encoding="utf-8")


@case("T-104: вопрос executor блокирует задачу и останавливает цикл, ответ не выдумывается", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        board_path = root / "board.json"
        TaskBoard(tasks=[_task(id="T-003")]).save(board_path)
        paths = LoopPaths(
            board=board_path, questions=root / "questions.jsonl",
            attempts=root / "attempts.jsonl", stuck=root / "stuck.jsonl",
            out_dir=root, lock=root / "loop.lock",
        )
        report = run_loop(paths, "lead", lambda _: {"action": "block", "question": "Какой критерий?"},
                          max_tasks=2, max_attempts=3)
        assert report.stop_reason == "question"
        assert len(report.questions) == 1
        assert TaskBoard.load(board_path).task("T-003").status == "blocked"
        questions = QuestionQueue.load(paths.questions)
        assert len(questions.open_questions()) == 1
        assert questions.open_questions()[0].answer is None
        assert not paths.lock.exists()


@case("T-104: три одинаковых attempt → stuck; цикл останавливается, вопрос/разбор записаны", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        board_path = root / "board.json"
        TaskBoard(tasks=[_task(id="T-004")]).save(board_path)
        paths = LoopPaths(
            board=board_path, questions=root / "questions.jsonl",
            attempts=root / "attempts.jsonl", stuck=root / "stuck.jsonl",
            out_dir=root, lock=root / "loop.lock",
        )
        report = run_loop(paths, "lead",
                          lambda _: {"action": "attempt", "outcome": "FAIL", "measure": "0"},
                          max_tasks=1, max_attempts=3)
        assert report.stop_reason == "stuck"
        assert len(report.attempts) == 3
        assert len(report.questions) == 1
        assert TaskBoard.load(board_path).task("T-004").status == "blocked"
        assert len(load_stuck(paths.stuck)) == 1
        assert len(AttemptLog.load(paths.attempts).for_task("T-004")) == 3
        assert not paths.lock.exists()


@case("T-104: активные задачи и занятый lock — отказ, без дублирования", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        board_path = root / "board.json"
        board = TaskBoard(tasks=[_task(id="T-005")])
        board.claim("T-005", "lead")
        board.save(board_path)
        paths = LoopPaths(
            board=board_path, questions=root / "questions.jsonl",
            attempts=root / "attempts.jsonl", stuck=root / "stuck.jsonl",
            out_dir=root, lock=root / "loop.lock",
        )
        try:
            run_loop(paths, "lead", lambda _: {"action": "error"}, max_tasks=1, max_attempts=1)
            raise AssertionError("active-задача должна остановить запуск")
        except LoopError:
            pass
        # отдельная открытая доска + занятый lock
        board2_path = root / "board2.json"
        TaskBoard(tasks=[_task(id="T-006")]).save(board2_path)
        paths.board = board2_path
        paths.lock.write_text("other\n", encoding="utf-8")
        try:
            run_loop(paths, "lead", lambda _: {"verdict": "PASS"}, max_tasks=1, max_attempts=1)
            raise AssertionError("занятый lock должен остановить запуск")
        except LoopError:
            pass
        assert TaskBoard.load(board2_path).task("T-006").status == "open"


@case("T-105: rescue read-only — статус/логи без секретов, экспорт, destructive отказ", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        root = base / "root"
        (root / "intake").mkdir(parents=True)
        (root / "runs" / "accept").mkdir(parents=True)
        (root / "core-rs" / "boot").mkdir(parents=True)
        (root / "lab").mkdir(parents=True)
        (root / "core-rs" / "acc.img").write_bytes(b"image")
        (root / "core-rs" / "boot" / "vmlinuz-own-hardened2").write_bytes(b"kernel")
        (root / "lab" / "room.json").write_text("{}", encoding="utf-8")
        pending = root / "intake" / "T-old.json"
        pending.write_text('{"task":"шалом"}', encoding="utf-8")
        (root / "intake" / "history.jsonl").write_text('{"task":"x"}\n', encoding="utf-8")
        ui_home = base / "ui-home"
        ui_home.mkdir()
        (ui_home / "state.json").write_text('{"cells":[]}', encoding="utf-8")
        (ui_home / "state.json.lkg").write_text('{"cells":[{"id":"main"}]}', encoding="utf-8")
        secret_log = (
            "sk-REALSECRET12345\nBearer abc.def.ghi\napi_key=supersecret\n"
            "token=anothersecret\nERROR: provider failed\n"
        )
        (root / "runs" / "accept" / "accept-debug.log").write_text(secret_log, encoding="utf-8")
        (root / "runs" / "accept" / "stream.jsonl").write_text(
            '{"type":"done","verdict":"FAIL","seconds":1.2}\n', encoding="utf-8")
        before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}

        status = rescue_status(root, ui_home=ui_home)
        assert status["read_only"] is True
        assert status["pending_intake"] == ["T-old.json"]
        assert status["stream_last"]["verdict"] == "FAIL"
        assert status["image"]["exists"] and status["kernel"]["exists"]
        assert status["lkg"] == []
        assert status["ui_state"]["lkg_available"] is True
        assert status["ui_state"]["state"]["exists"] is True
        assert "cells" not in json.dumps(status["ui_state"]), "содержимое state не читается/не выводится"
        logs = rescue_logs(root, tail=20)
        text = "\n".join(line for item in logs for line in item["lines"])
        assert "[REDACTED]" in text
        for secret in ("REALSECRET12345", "abc.def.ghi", "supersecret", "anothersecret"):
            assert secret not in text, secret
        errors = rescue_last_error(root)
        assert any("ERROR" in hit["text"] for hit in errors)
        assert all("supersecret" not in hit["text"] for hit in errors)
        out = base / "diag.json"
        rescue_export(root, out, ui_home=ui_home)
        payload = out.read_text(encoding="utf-8")
        assert "read_only_root" in payload and "REALSECRET12345" not in payload
        after = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
        assert after == before, "read-only команды не меняют root"
        for command in ("rollback", "restore-lkg"):
            try:
                rescue_destructive(command, root)
                raise AssertionError(f"{command} должен отказывать")
            except RescueError as error:
                assert error.exit_code == 2
        assert rescue_list_lkg(root) == []


@case("T-117: safe-mode — флаг UI пишется/снимается rescue; root не меняется", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        ui_home = base / "ui-home"
        flag = ui_home / "data" / "safe-mode"
        rescue_safe_mode(ui_home, True, "token=secretreason")
        payload = json.loads(flag.read_text(encoding="utf-8"))
        assert payload["enabled"] is True
        assert "secretreason" not in payload["reason"], "reason редактируется"
        rescue_safe_mode(ui_home, False)
        assert not flag.exists()
        try:
            rescue_safe_mode(None, True)
            raise AssertionError("safe-mode без ui-home должен отказывать")
        except RescueError:
            pass


@case("T-118: owner-auth primitive — PBKDF2 без plaintext; verify; status; короткий/повтор", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        ui_home = Path(td) / "ui-home"
        password = "correct horse battery staple"
        path = setup_owner_auth(ui_home, password)
        assert path == owner_auth_path(ui_home)
        text = path.read_text(encoding="utf-8")
        assert password not in text, "пароль не должен храниться"
        assert json.loads(text)["kdf"] == "pbkdf2-sha256"
        assert verify_owner_auth(ui_home, password) is True
        assert verify_owner_auth(ui_home, password + "x") is False
        status = owner_auth_status(ui_home)
        assert status["configured"] is True
        status_text = json.dumps(status, ensure_ascii=False)
        for secret in (password, json.loads(text)["hash"], json.loads(text)["salt"]):
            assert secret not in status_text
        try:
            setup_owner_auth(ui_home, "another long password")
            raise AssertionError("повторный setup без force должен отказывать")
        except OwnerAuthError:
            pass
        try:
            setup_owner_auth(ui_home, "short")
            raise AssertionError("короткий пароль должен отказывать")
        except OwnerAuthError:
            pass
        setup_owner_auth(ui_home, "another long password", force=True)
        assert verify_owner_auth(ui_home, password) is False
        assert verify_owner_auth(ui_home, "another long password") is True


@case("T-120: owner-auth-gated restore-ui-state — backup, аудит, без пароля/при неверном пароле state не меняется", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        ui_home = Path(td) / "ui-home"
        data = ui_home / "data"
        data.mkdir(parents=True)
        state = data / "state.json"
        lkg = data / "state.json.lkg"
        state.write_text('{"cells":[{"id":"new"}]}\n', encoding="utf-8")
        lkg.write_text('{"cells":[{"id":"old"}]}\n', encoding="utf-8")
        try:
            restore_ui_state(ui_home, "not configured")
            raise AssertionError("без owner-auth restore должен отказывать")
        except RescueError:
            pass
        assert state.read_text(encoding="utf-8").startswith('{"cells":[{"id":"new"}]')
        password = "correct horse battery staple"
        setup_owner_auth(ui_home, password)
        try:
            restore_ui_state(ui_home, "wrong password")
            raise AssertionError("неверный пароль должен отказывать")
        except RescueError:
            pass
        assert state.read_text(encoding="utf-8").startswith('{"cells":[{"id":"new"}]')
        result = restore_ui_state(ui_home, password)
        assert state.read_text(encoding="utf-8").startswith('{"cells":[{"id":"old"}]')
        backup = Path(result["backup"])
        assert backup.is_file()
        assert backup.read_text(encoding="utf-8").startswith('{"cells":[{"id":"new"}]')
        audit = (data / "rescue-audit.jsonl").read_text(encoding="utf-8")
        assert '"action": "restore-ui-state"' in audit
        assert password not in audit


@case("T-124: cell forge slice 1 — строгий read-only манифест, propose/owner-approve/revoke, аудит, без исполнения", False)
def _():
    spec = {
        "schema": "herness.cell-spec.v1",
        "id": "read-summary",
        "name": "Read summary",
        "version": "1.0.0",
        "description": "Краткая сводка по файлам комнаты",
        "prompt": "Прочитай указанные файлы и дай краткую сводку.",
        "capabilities": {"tools": ["read", "list"], "write": False, "shell": False, "network": False},
        "budget": {"max_calls": 2},
    }
    validate_cell_spec(spec)
    for mutate in (
        lambda s: s["capabilities"].__setitem__("write", True),
        lambda s: s["capabilities"].__setitem__("shell", True),
        lambda s: s["capabilities"].__setitem__("network", True),
        lambda s: s["capabilities"].__setitem__("tools", ["read", "shell"]),
        lambda s: s["capabilities"].__setitem__("tools", ["read", "read"]),
        lambda s: s.__setitem__("budget", {"max_calls": 0}),
        lambda s: s.__setitem__("entry", "run.sh"),
        lambda s: s.__setitem__("id", "../evil"),
        lambda s: s.__setitem__("prompt", "x" * 4001),
    ):
        bad = json.loads(json.dumps(spec))
        mutate(bad)
        try:
            validate_cell_spec(bad)
            raise AssertionError(f"негатив должен отвергаться: {bad}")
        except CellForgeError:
            pass
    with tempfile.TemporaryDirectory() as td:
        ui_home = Path(td) / "ui-home"
        pending = propose_cell(ui_home, spec)
        assert pending.is_file()
        assert list_cells(ui_home)["pending"] == ["read-summary@1.0.0"]
        try:
            propose_cell(ui_home, spec)
            raise AssertionError("дубль предложения должен отвергаться")
        except CellForgeError:
            pass
        password = "correct horse battery staple"
        try:
            approve_cell(ui_home, "read-summary", password)
            raise AssertionError("approve без owner-auth должен отверждать")
        except CellForgeError:
            pass
        setup_owner_auth(ui_home, password)
        try:
            approve_cell(ui_home, "read-summary", "wrong password")
            raise AssertionError("approve с неверным паролем должен отказывать")
        except CellForgeError:
            pass
        assert pending.is_file()
        approved = approve_cell(ui_home, "read-summary", password)
        assert approved.is_file() and not pending.exists()
        revoked = revoke_cell(ui_home, "read-summary", password)
        assert revoked.is_file()
        listed = list_cells(ui_home)
        assert listed == {"pending": [], "approved": [], "revoked": ["read-summary@1.0.0"]}
        audit = (ui_home / "data" / "cell-forge" / "audit.jsonl").read_text(encoding="utf-8")
        assert '"action": "approve"' in audit and '"action": "revoke"' in audit
        assert password not in audit and "Прочитай указанные" not in audit


@case("T-121: safe-mode --off owner-gated — без/неверный пароль флаг остаётся; верный снимает", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        ui_home = Path(td) / "ui-home"
        flag = ui_home / "data" / "safe-mode"
        rescue_safe_mode(ui_home, True, "test")
        assert flag.exists()
        password = "correct horse battery staple"
        try:
            rescue_safe_mode_off(ui_home, password)
            raise AssertionError("без настроенного owner-auth off должен отказывать")
        except RescueError:
            pass
        assert flag.exists()
        setup_owner_auth(ui_home, password)
        try:
            rescue_safe_mode_off(ui_home, "wrong password")
            raise AssertionError("неверный пароль должен отказывать")
        except RescueError:
            pass
        assert flag.exists()
        rescue_safe_mode_off(ui_home, password)
        assert not flag.exists()


@case("T-122: owner-auth restore-image — lkg→img, backup, снятие readiness-штампа, аудит; без пароля отказ", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        root = base / "root"
        (root / "core-rs").mkdir(parents=True)
        (root / "runs" / "accept").mkdir(parents=True)
        image = root / "core-rs" / "acc.img"
        lkg = root / "core-rs" / "acc.img.lkg"
        image.write_bytes(b"new-image")
        lkg.write_bytes(b"old-image")
        stamp = root / "runs" / "accept" / "room-check.ok"
        stamp.write_text("stamp", encoding="ascii")
        ui_home = base / "ui-home"
        try:
            restore_image_lkg(root, ui_home, "not configured")
            raise AssertionError("без owner-auth restore-image должен отказывать")
        except RescueError:
            pass
        assert image.read_bytes() == b"new-image"
        assert stamp.exists()
        password = "correct horse battery staple"
        setup_owner_auth(ui_home, password)
        try:
            restore_image_lkg(root, ui_home, "wrong password")
            raise AssertionError("неверный пароль должен отказывать")
        except RescueError:
            pass
        assert image.read_bytes() == b"new-image"
        result = restore_image_lkg(root, ui_home, password)
        assert image.read_bytes() == b"old-image"
        assert lkg.read_bytes() == b"old-image", "LKG не удаляется"
        assert Path(result["backup"]).read_bytes() == b"new-image"
        assert not stamp.exists()
        audit = (ui_home / "data" / "rescue-audit.jsonl").read_text(encoding="utf-8")
        assert '"action": "restore-image"' in audit
        assert password not in audit


@case("T-123: disable-extension — owner-auth, удаление id из enabled, LKG, аудит; манифест не трогается", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        ui_home = Path(td) / "ui-home"
        data = ui_home / "data"
        data.mkdir(parents=True)
        enabled = data / "ui-modules-enabled.json"
        enabled.write_text('["quick-actions", "other"]\n', encoding="utf-8")
        manifest = data / "ui-modules" / "quick-actions.json"
        manifest.parent.mkdir()
        manifest.write_text('{"keep":true}\n', encoding="utf-8")
        password = "correct horse battery staple"
        try:
            disable_ui_extension(ui_home, "quick-actions", password)
            raise AssertionError("без owner-auth disable должен отказывать")
        except RescueError:
            pass
        setup_owner_auth(ui_home, password)
        try:
            disable_ui_extension(ui_home, "quick-actions", "wrong password")
            raise AssertionError("неверный пароль должен отказывать")
        except RescueError:
            pass
        assert json.loads(enabled.read_text(encoding="utf-8")) == ["quick-actions", "other"]
        result = disable_ui_extension(ui_home, "quick-actions", password)
        assert result["changed"] is True
        assert json.loads(enabled.read_text(encoding="utf-8")) == ["other"]
        assert json.loads((data / "ui-modules-enabled.json.lkg").read_text(encoding="utf-8")) == ["quick-actions", "other"]
        assert manifest.exists(), "манифест не удаляется"
        noop = disable_ui_extension(ui_home, "missing", password)
        assert noop["changed"] is False
        audit = (data / "rescue-audit.jsonl").read_text(encoding="utf-8")
        assert '"action": "disable-extension"' in audit
        assert password not in audit


@case("T-108: rescue видит LKG-образ acc.img.lkg; статус не читает содержимое", False)
def _():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "core-rs").mkdir()
        (root / "core-rs" / "acc.img").write_bytes(b"new-image")
        (root / "core-rs" / "acc.img.lkg").write_bytes(b"old-image")
        status = rescue_status(root)
        assert status["image"]["exists"] is True
        assert status["image_lkg"]["exists"] is True
        assert status["image_lkg"]["size"] == 9
        lkg = rescue_list_lkg(root)
        assert any(item["path"] == "core-rs/acc.img.lkg" for item in lkg)


@case("T-126: cell_forge run — read-only sandbox, запреты write/shell/network, timeout/max_calls, audit/очистка", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("cell_forge_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-235: recovery core — break-glass/watchdog/rescue-agent R1–R10, LKG/restore, отказы auth/active-guard", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("recovery_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-130: self-spawn сабагента — owner-gated заявка/owner-auth/лимиты/аудит/state-брокер", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("self_spawn_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-133: self-spawn runtime/host hook — маркер главного → pending-заявка, state не меняется", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("self_spawn_hook_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-141: herness.provider.v1 v0 — read-only law-aware API provider, capability, fail-closed", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("provider_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-142: citizen-cell law→bridge pilot — lexspec/nomos/norms/bridge_contract/provider/deed", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("law_bridge_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=360)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-143: GAS/GOS compatibility kit — black-box fixtures, our verifier ↔ gnu.*, drafts", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("gas_compat_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-140: herness-gas-bridge P1 — owner-signed capability, read-only cell forge, artifact/deed verify, negatives", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("gas_bridge_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-152: plan/todo checklist — DSH whole-list contract, todo/write, history/stream, no Plan mode", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("plan_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-138: crypto/key hierarchy — AEAD/HKDF/Argon2id/PQ hybrid/key broker/negative tests", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("crypto_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-157: big read-only tasks — R16 content-новизна/честная причина, W03/W18 пины, 24-шаговый default", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t157_big_task_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-160: ask_user — async карточки/ответы с callId, recommended не согласие, owner-only, prompt/tool", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("ask_user_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-161: UI ask-user owner answers readable by Python backend/CLI (history-only, custom/skip)", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("ask_user_ui_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-172: OPT-021 path B host-side task decomposition/scope guard — opt-in, provenance, synthesis, negatives", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("task_scope_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-175: prestart preflight moves existing room stamp check out of first ask; freshness negative controls", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t175_speed_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-182: fast host-only room-check stamp freshness — Python helper same inputs, negative controls", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t182_stamp_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-183: merged accept-run postprocess — same stream/user_message/telemetry order and argv", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t183_finish_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-185: room_ui warm preflight token only on fresh stamp/warm enabled; fail-safe negative controls", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t185_preask_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-188: r-missing-file-only rubric — honest blocked accepted; empty/stall/UNKNOWN/false content rejected", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t188_missing_file_rubric_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-189: in-process stream start (no Python subprocess); run_start/phase JSONL contract", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t189_stream_start_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-196: canonical count-question instruction E-0197 (only h-count-not-claimed; criteria unchanged)", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t196_count_instruction_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-254: warm send outcomes not_sent/possibly_sent/completed; no cold retry after possibly-sent; PS code 10 allowlist", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t254_send_outcome_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-259: strict numeric-only answer + separate evidence metadata; saved rows honest", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t259_strict_number_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-263: e2e-headless strict count projection — raw answer/evidence separate, runtime verdict preserved", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t263_e2e_headless_strict_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-264: strict-only-number prompt exception vs DONE citation conflict; no answer extraction", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t264_strict_count_prompt_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-265: task_scope opaque null/non-string answer and duplicate subtask_id cannot PASS", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t265_task_scope_fix_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-266: opt-in B1 5+5 source slots — host validator E1..E10, legacy string path preserved", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t266_b1_slots_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-272: update_status explicit release families and CI gates head_sha match (offline)", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t272_update_status_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-273: read-only rescue check — recovery verdict/read-only fixtures (offline)", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t273_recovery_check_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-276/T-277: build_room check mounts ro,noload (dirty warm journal), leaves strictly newer stamp on repeated checks", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t276_stamp_ro_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-279: opt-in B1 slot prompt contract + host raw-answer adapter (default unchanged)", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t279_b1_slot_contract_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-280: BUG-014 orphan recovery backend (complete/incomplete/active guard/once-only, no LLM)", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t280_orphan_recovery_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-281: opt-in room_ui orphan-recovery startup hook (default off, env/flag, active guard, ordering)", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t281_orphan_recovery_hook_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-286: recovery launcher foundation (L0/L1/L2, broken state/extension/watchdog, safe-mode, no bypass)", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t286_recovery_launcher_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-290: BUG-024 protocol/tool fragments not false-ready (U03/U04), valid U01/U05 preserved", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t290_protocol_fragment_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-295: BUG-026 calls metric counts stalled U09/U06 true tool rounds (21/12), normal rows unchanged", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t295_calls_metric_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-334: OPT-026 safe BLOCKED refusal is shown (not generic) and refusal-only calls=1, no forbidden leak", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t334_refusal_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-335: HP-42 calls semantics audited — normal rows count tool rounds; refusal-only exception; llm_start=model/reply", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t335_calls_semantics_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-336: /ask response path uses guarded BLOCKED refusal (resp.user_message == user-message.json), raw/verdict/no-leak intact", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t336_ask_response_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-346: board lifecycle — optimistic conflict, interprocess lock, concurrent claims, crash-safe save/retry", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t346_lifecycle_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-347: staged independent acceptance — submit/verify/accept, no self-acceptance, authority, legacy finish compat", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t347_acceptance_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-350: task comments — append-only contract, voice/text source, unknown task, executor context pack", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t350_comments_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-352: transactional dispatch outbox — deterministic events, idempotent ack, crash/lost-wake probe, stale writer", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t352_outbox_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-353: optional leases — controlled clock claim/heartbeat, read-only expiry probe, explicit lead/owner reap audit + generation guard", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t353_lease_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-355: unified goal/task history — all entry kinds, receipts, legacy comments migration, unread-first context + ack gate", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t355_history_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-360: task/goal ↔ knowledge refs — explicit both sides, deterministic tag/alias matches, backlinks, executor context + CLI", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t360_knowledge_refs_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-402: host anchor — owner-signed Merkle head, prereg digests, external verify, HSJ3 pre/post, rewritten CRC negative", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t402_host_anchor_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-417: task protocol reject-path integrity — full rollback, strict from_dict, unknown ui_impact gate, visible rejected/requeue, packet+cancellation", False)
def _():
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("t417_protocol_cases.py"))],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    assert proc.returncode == 0, (proc.stdout or "") + (proc.stderr or "")


@case("T-131: lead_cycle — fail делает цикл красным, warn не валит, отчёт содержит итог", False)
def _():
    red = summarize([
        Check("root", True, "info", "ok"),
        Check("lab", False, "fail", "сломан check_lab"),
        Check("e2e", False, "warn", "старый E2E"),
    ])
    assert red["ok"] is False
    assert [c["id"] for c in red["failures"]] == ["lab"]
    assert [c["id"] for c in red["warnings"]] == ["e2e"]
    green = summarize([Check("root", True, "info", "ok")])
    assert green["ok"] is True
    report = render_markdown(red, "2026-12-16T17:00:00+03:00", "C:/root", "C:/lab")
    assert "FAIL" in report and "сломан check_lab" in report


@case("D-136: отсутствие ui_impact — legacy только до cutoff, после него unknown", False)
def _():
    common = {
        "id": "T-901", "title": "UI classification", "kind": "build",
        "goal": "g", "acceptance": "a", "status": "open",
    }
    old = Task.from_dict({**common, "created_at": "2026-12-18T15:54:59Z"})
    new = Task.from_dict({**common, "created_at": "2026-12-18T15:55:01Z"})
    assert old.ui_impact == "legacy"
    assert new.ui_impact == "unknown"
    old.validate()
    new.validate()


@case("D-136: новая задача не может самоназначить ui_impact=legacy", True)
def _():
    task = Task.from_dict({
        "id": "T-902", "title": "Bypass", "kind": "build", "goal": "g",
        "acceptance": "a", "status": "open", "created_at": "2026-12-18T16:00:00Z",
        "ui_impact": "legacy",
    })
    task.validate()


@case("D-136: PASS UI-задачи требует ui_evidence, связанный с хешированным отчётом", True)
def _():
    task = Task(
        id="T-903", title="UI change", kind="build", goal="g", acceptance="a",
        status="claimed", owner="lead", claimed_at="2026-12-18T16:00:00Z",
        ui_impact="yes", ui_note="Изменён видимый экран",
    )
    board = TaskBoard(tasks=[task])
    board.finish("T-903", "lead", {
        "verdict": "PASS",
        "evidence": [
            {"kind": "test", "ref": "cargo test --release", "rc": 0},
            {"kind": "report", "ref": "lab/reports/T-903-UI.md", "sha256": "a" * 64},
        ],
        "limitations": "Ограничения перечислены в отчёте",
        "ui_evidence": "CUA: кнопка нажата, результат виден; скриншоты в lab/tasks/T-903-evidence/",
    })


@case("D-136: PASS UI-задачи принимает ссылку на конкретный хешированный отчёт", False)
def _():
    task = Task(
        id="T-904", title="UI change", kind="build", goal="g", acceptance="a",
        status="claimed", owner="lead", claimed_at="2026-12-18T16:00:00Z",
        ui_impact="yes", ui_note="Изменён видимый экран",
    )
    board = TaskBoard(tasks=[task])
    board.finish("T-904", "lead", {
        "verdict": "PASS",
        "evidence": [
            {"kind": "test", "ref": "cargo test --release", "rc": 0},
            {"kind": "report", "ref": "lab/reports/T-904-UI.md", "sha256": "b" * 64},
        ],
        "limitations": "Только один экран",
        "ui_evidence": "CUA: проверен сценарий; подробности: lab/reports/T-904-UI.md",
    })
    assert task.status == "done"


@case("T-379: board archive lossless, hashed, lookup resolves and referenced blocker stays", False)
def _():
    import hashlib
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "board.json"
        done = _task(
            id="T-900", status="done", owner="lead",
            claimed_at="2026-12-15T20:01:00Z", finished_at="2026-12-15T20:02:00Z",
            verdict="PASS", limitations="synthetic fixture",
            evidence=(Evidence(kind="command", ref="python -c pass", rc=0),),
        )
        blocker = _task(
            id="T-901", status="done", owner="lead",
            claimed_at="2026-12-15T20:01:00Z", finished_at="2026-12-15T20:02:00Z",
            verdict="PASS", limitations="synthetic fixture",
            evidence=(Evidence(kind="command", ref="python -c pass", rc=0),),
        )
        open_task = _task(id="T-902", blocked_by=["T-901"])
        TaskBoard(tasks=[done, blocker, open_task]).save(path)
        original = {t["id"]: t for t in json.loads(path.read_text(encoding="utf-8"))["tasks"]}
        result = archive_board(path)
        assert result["archived"] == 1 and result["remaining"] == 2, result
        board = TaskBoard.load(path)
        board.validate()
        assert board.task("T-900").status == "done"
        assert board.task("T-901").id in {t.id for t in board.tasks}
        assert board.next_task().id == "T-902", board.next_task().id
        assert [t.id for t in load_task_archive(path)] == ["T-900"]
        shard = next((Path(td) / "archive").glob("board-*.json"))
        wrapped = json.loads(shard.read_text(encoding="utf-8"))["tasks"][0]
        assert wrapped["task"] == original["T-900"]
        assert wrapped["sha256"] == hashlib.sha256(json.dumps(
            wrapped["task"], ensure_ascii=False, sort_keys=True,
            separators=(",", ":")).encode("utf-8")).hexdigest()
        assert archive_board(path)["archived"] == 0


@case("T-426: audit watcher detects/registers external audit idempotently", False)
def _():
    import subprocess
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "docs/external-audits").mkdir(parents=True)
        (root / "lab/tasks").mkdir(parents=True)
        (root / "docs/external-audits/README.md").write_text("rules", encoding="utf-8")
        TaskBoard(tasks=[]).save(root / "lab/tasks/board.json")
        script = Path(__file__).resolve().parents[1] / "bin" / "audit_watch.py"
        cmd = [sys.executable, str(script), "register", "--root", str(root)]
        assert subprocess.run(cmd, capture_output=True).returncode == 0
        assert TaskBoard.load(root / "lab/tasks/board.json").tasks == []
        (root / "docs/external-audits/NEW.md").write_text("# Audit\nF-01 test\n", encoding="utf-8")
        assert subprocess.run(cmd, capture_output=True).returncode == 0
        b = TaskBoard.load(root / "lab/tasks/board.json")
        assert len(b.tasks) == 1 and b.tasks[0].title.startswith("External audit intake:")
        assert b.tasks[0].status == "open" and b.tasks[0].impact == 5
        assert subprocess.run(cmd, capture_output=True).returncode == 0
        assert len(TaskBoard.load(root / "lab/tasks/board.json").tasks) == 1


def main() -> int:
    failed = 0
    for name, should_raise, fn in CASES:
        try:
            fn()
            raised = False
        except (ContractError, TaskProtocolError):
            raised = True
        ok = raised == should_raise
        failed += 0 if ok else 1
        mark = "ok" if ok else "FAIL"
        print(f"[{mark}] {name}")
    print(f"\nконтракты: {len(CASES) - failed}/{len(CASES)} ok")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
