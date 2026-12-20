"""T-104: ограниченный автономный исполнитель task-цикла.

Раннер — контроллер, а не новая модель: он сам берёт `next`, делает `claim`,
вызывает внешний executor, пишет `attempt`/`finish`/`block`, соблюдает
stuck-guard и бюджеты, не отвечает на вопросы владельца и не меняет правила.
Работу выполняет переданная команда/агент; без executor раннер ничего не делает.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from core.task_protocol import (
    ACTIVE_STATUSES, WIP_STATUSES, AttemptLog, QuestionQueue, Task, TaskBoard, TaskProtocolError,
    block_task, ensure_questions, load_stuck, record_attempt, render_agent_state,
    render_worklist, utc_now,
)
from core.task_comments import TaskCommentsError, TaskCommentsStore, build_context_pack
from core.task_history import (
    TaskHistoryError, TaskHistoryStore, build_context_pack as build_history_context_pack,
)
from core.knowledge_refs import (
    KnowledgeCatalog, KnowledgeRefsError, KnowledgeRefsStore, explicit_refs, suggestions,
)


class LoopError(ValueError):
    """Цикл не может стартовать/продолжаться: отказ, а не тихая работа."""

    def __init__(self, message: str, exit_code: int = 2):
        super().__init__(message)
        self.exit_code = exit_code


@dataclass
class LoopPaths:
    board: Path
    questions: Path
    attempts: Path
    stuck: Path
    out_dir: Path
    lock: Path | None = None
    comments: Path | None = None
    history: Path | None = None
    knowledge: Path | None = None
    knowledge_refs: Path | None = None


Executor = Callable[[dict], dict]


@dataclass
class LoopReport:
    stop_reason: str
    owner: str
    cycles: int = 0
    tasks: list[str] = field(default_factory=list)
    finished: list[dict] = field(default_factory=list)
    attempts: list[dict] = field(default_factory=list)
    questions: list[dict] = field(default_factory=list)
    open_questions_before: int = 0
    open_questions_after: int = 0
    visibility: list[str] = field(default_factory=list)
    lock: str | None = None

    def as_dict(self) -> dict:
        return {
            "stop_reason": self.stop_reason, "owner": self.owner, "cycles": self.cycles,
            "tasks": self.tasks, "finished": self.finished, "attempts": self.attempts,
            "questions": self.questions, "open_questions_before": self.open_questions_before,
            "open_questions_after": self.open_questions_after, "visibility": self.visibility,
            "lock": self.lock,
        }

    @property
    def exit_code(self) -> int:
        if self.stop_reason == "stuck":
            return 3
        if self.stop_reason in ("question", "attempt_budget"):
            return 2
        return 0


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _acquire_lock(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as error:
        raise LoopError(f"lock занят: {path}; параллельный цикл не запускаю") from error
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(json.dumps({"pid": os.getpid(), "at": utc_now()}, ensure_ascii=False) + "\n")


def _release_lock(path: Path | None) -> None:
    if path is not None:
        try:
            path.unlink()
        except FileNotFoundError:
            pass


def _call_executor(executor: Executor, context: dict) -> dict:
    try:
        response = executor(context)
    except Exception as error:  # executor — внешняя граница; ошибка становится попыткой
        return {"action": "error", "error": f"{type(error).__name__}: {error}"}
    if not isinstance(response, dict):
        return {"action": "error", "error": "executor вернул не JSON-объект"}
    return response


def _write_visibility(board: TaskBoard, questions: QuestionQueue, attempts: AttemptLog,
                      stuck_path: Path, out_dir: Path) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    work = render_worklist(board, questions, attempts, load_stuck(stuck_path))
    state = render_agent_state(board, questions, attempts, load_stuck(stuck_path))
    work_path = out_dir / "WORKLIST.md"
    state_path = out_dir / "AGENT_STATE.md"
    work_path.write_text(work, encoding="utf-8")
    state_path.write_text(state, encoding="utf-8")
    return [str(work_path), str(state_path)]


def run_loop(paths: LoopPaths, owner: str, executor: Executor, max_tasks: int = 1,
             max_attempts: int = 3) -> LoopReport:
    """Один ограниченный цикл: next → claim → executor → attempt/finish/block.

    Условия отказа: пустой owner, недопустимые бюджеты, занятый lock, уже есть
    активные задачи. Вопросы/блокировки останавливают цикл; ответы не выдумываются.
    """
    if not isinstance(owner, str) or not owner.strip():
        raise LoopError("owner обязателен")
    if not isinstance(max_tasks, int) or isinstance(max_tasks, bool) or not (1 <= max_tasks <= 20):
        raise LoopError("max_tasks: целое 1..20")
    if not isinstance(max_attempts, int) or isinstance(max_attempts, bool) or not (1 <= max_attempts <= 10):
        raise LoopError("max_attempts: целое 1..10")
    lock_acquired = False
    try:
        if paths.lock is not None:
            _acquire_lock(paths.lock)
            lock_acquired = True
        board = TaskBoard.load(paths.board)
        board.validate()
        active = [task.id for task in board.tasks if task.status in WIP_STATUSES]
        if active:
            raise LoopError(f"уже есть активные задачи: {', '.join(active)}; не дублирую цикл")
        questions = QuestionQueue.load(paths.questions)
        attempts = AttemptLog.load(paths.attempts)
        comments_path = paths.comments if paths.comments is not None else paths.board.parent / "taskcomments.json"
        try:
            TaskCommentsStore.load(comments_path)
        except TaskCommentsError as error:
            raise LoopError(f"taskcomments: {error}") from error
        history_path = paths.history if paths.history is not None else paths.board.parent / "taskhistory.json"
        history_active = history_path.exists() or paths.history is not None
        if history_active:
            try:
                TaskHistoryStore.load(history_path)
            except TaskHistoryError as error:
                raise LoopError(f"taskhistory: {error}") from error
        knowledge_path = paths.knowledge if paths.knowledge is not None else paths.board.parent / "knowledge.json"
        refs_path = (paths.knowledge_refs if paths.knowledge_refs is not None
                     else paths.board.parent / "knowledgerefs.json")
        knowledge_active = knowledge_path.exists() or paths.knowledge is not None
        if knowledge_active:
            try:
                KnowledgeCatalog.load(knowledge_path)
                KnowledgeRefsStore.load(refs_path)
            except KnowledgeRefsError as error:
                raise LoopError(f"knowledge_refs: {error}") from error
        added = ensure_questions(board, questions)
        if added:
            questions.save(paths.questions)
        report = LoopReport(
            stop_reason="max_tasks", owner=owner, lock=str(paths.lock) if paths.lock else None,
            open_questions_before=len(questions.open_questions()),
        )
        if added:
            report.questions.extend(q.as_dict() for q in added)
        for cycle in range(max_tasks):
            task = board.next_task()
            if task is None:
                report.stop_reason = "no_ready_tasks"
                break
            board.claim(task.id, owner)
            board.save(paths.board)
            report.cycles += 1
            report.tasks.append(task.id)
            task_finished = False
            task_stopped = False

            def fail_attempt(attempt_no: int, outcome: str, measure: str | None, note: str | None) -> bool:
                """Record one attempt; return True if cycle must stop."""
                result = record_attempt(
                    board, attempts, questions, paths.stuck, task.id, owner, outcome,
                    measure=measure, note=note, question_owner="owner",
                )
                report.attempts.append({
                    "task": task.id, "attempt": attempt_no, "outcome": outcome,
                    "measure": measure, "stuck": bool(result.get("stuck")),
                })
                board.save(paths.board)
                if result.get("stuck"):
                    report.questions.append(result["question"])
                    report.stop_reason = "stuck"
                    return True
                return False

            for attempt_no in range(1, max_attempts + 1):
                try:
                    comments_now = TaskCommentsStore.load(comments_path).comments_for(task.id)
                except TaskCommentsError as error:
                    raise LoopError(f"taskcomments: {error}") from error
                task_dict = task.as_dict()
                history_entries = []
                unread_entries = []
                if history_active:
                    try:
                        history_now = TaskHistoryStore.load(history_path)
                    except TaskHistoryError as error:
                        raise LoopError(f"taskhistory: {error}") from error
                    history_entries = history_now.entries_for(task.id)
                    unread_entries = history_now.unread_comments(task.id, owner)
                    context_pack = build_history_context_pack(
                        task_dict, history_entries=history_entries, unread_entries=unread_entries,
                        legacy_comments=comments_now, history_file=str(history_path),
                    )
                else:
                    context_pack = build_context_pack(task_dict, comments_now)
                # Dict order is intentional: unread comments come FIRST, then all
                # task fields, then the complete timeline/comments.
                context = {"unread_comments": context_pack.get("unread_comments", [])}
                context.update({
                    "task": task_dict, "attempt": attempt_no, "max_attempts": max_attempts,
                    "owner": owner, "board": str(paths.board), "questions": str(paths.questions),
                    "comments": context_pack["comments"], "context_pack": context_pack,
                    "comments_file": str(comments_path),
                })
                if history_active:
                    context.update({"history": history_entries, "history_file": str(history_path),
                                    "unread_comment_ids": context_pack.get("unread_comment_ids", [])})
                if knowledge_active:
                    try:
                        catalog = KnowledgeCatalog.load(knowledge_path)
                        refs_store = KnowledgeRefsStore.load(refs_path)
                        text = " ".join(str(task_dict.get(k, "") or "") for k in
                                        ("id", "title", "goal", "acceptance", "ui_note", "kind"))
                        knowledge_rows = [r.as_dict() for r in explicit_refs(
                            catalog, refs_store, task.id, object_type="task")]
                        suggestion_rows = [r.as_dict() for r in suggestions(
                            catalog, refs_store, task.id, text, object_type="task")]
                    except KnowledgeRefsError as error:
                        raise LoopError(f"knowledge_refs: {error}") from error
                    context_pack["knowledge_refs"] = knowledge_rows
                    context["knowledge_refs"] = knowledge_rows
                    # Audit rule: auto matches are optional hints, never confirmed refs.
                    context_pack["knowledge_suggestions"] = suggestion_rows
                    context["knowledge_suggestions"] = suggestion_rows
                response = _call_executor(executor, context)
                action = response.get("action")
                if action is None:
                    if "verdict" in response:
                        action = "finish"
                    elif "outcome" in response:
                        action = "attempt"
                unread_ids = context_pack.get("unread_comment_ids", []) if history_active else []
                if history_active and unread_ids and action != "error":
                    raw_ack = response.get("acknowledged_comment_ids")
                    acked = {x for x in raw_ack if isinstance(x, str)} if isinstance(raw_ack, list) else set()
                    missing_ack = [entry_id for entry_id in unread_ids if entry_id not in acked]
                    if missing_ack:
                        if fail_attempt(
                            attempt_no, "FAIL", "comment-ack-required",
                            "непрочитанные комментарии требуют acknowledged_comment_ids до работы: "
                            + ", ".join(missing_ack),
                        ):
                            task_stopped = True
                            break
                        continue
                    try:
                        marked = TaskHistoryStore.load(history_path)
                        receipts = marked.mark_read(owner, list(unread_ids))
                        if receipts:
                            marked.save(history_path)
                    except TaskHistoryError as error:
                        raise LoopError(f"taskhistory: {error}") from error
                if action == "error":
                    note = str(response.get("error", "executor error"))[:2000]
                    if fail_attempt(attempt_no, "FAIL", "executor-error", note):
                        task_stopped = True
                        break
                elif action == "finish":
                    result = {key: value for key, value in response.items() if key != "action"}
                    verdict = result.get("verdict")
                    if verdict == "UNKNOWN":
                        # UNKNOWN — не финал; это попытка. Не закрываем задачу.
                        if fail_attempt(attempt_no, "UNKNOWN", result.get("measure"), "executor вернул UNKNOWN"):
                            task_stopped = True
                            break
                    else:
                        try:
                            board.finish(task.id, owner, result)
                            board.save(paths.board)
                        except TaskProtocolError as error:
                            if fail_attempt(attempt_no, "FAIL", "finish-error", str(error)[:2000]):
                                task_stopped = True
                                break
                        else:
                            report.finished.append({
                                "task": task.id, "verdict": result.get("verdict"),
                                "evidence": len(result.get("evidence") or []),
                            })
                            task_finished = True
                            break
                elif action == "attempt":
                    outcome = response.get("outcome")
                    if outcome not in ("FAIL", "UNKNOWN", "ABORTED", "PASS"):
                        note = f"invalid attempt outcome: {outcome!r}"
                        if fail_attempt(attempt_no, "FAIL", "invalid-executor", note):
                            task_stopped = True
                            break
                    else:
                        raw_note = response.get("note")
                        note = (str(raw_note)[:2000] if raw_note not in (None, "") else None)
                        if fail_attempt(attempt_no, str(outcome), response.get("measure"), note):
                            task_stopped = True
                            break
                elif action in ("block", "question"):
                    question = response.get("question")
                    if not isinstance(question, str) or not question.strip():
                        if fail_attempt(attempt_no, "FAIL", "invalid-executor",
                                        "block/question без question"):
                            task_stopped = True
                            break
                    else:
                        try:
                            _, queued = block_task(
                                board, questions, task.id, owner, question,
                                question_owner=str(response.get("question_owner", "owner")),
                            )
                            board.save(paths.board)
                        except TaskProtocolError as error:
                            raise LoopError(f"block не выполнен: {error}") from error
                        report.questions.append(queued.as_dict())
                        report.stop_reason = "question"
                        task_stopped = True
                        break
                else:
                    if fail_attempt(attempt_no, "FAIL", "invalid-executor",
                                    f"неизвестное действие executor: {action!r}"):
                        task_stopped = True
                        break
                # Attempt did not finish/block; stop when the per-task budget is spent.
                if attempt_no >= max_attempts:
                    question = (
                        f"Автономный цикл: бюджет {max_attempts} попыток для {task.id} исчерпан "
                        "без финального вердикта; нужен следующий шаг/подтверждение владельца."
                    )
                    try:
                        _, queued = block_task(board, questions, task.id, owner, question)
                        board.save(paths.board)
                    except TaskProtocolError as error:
                        raise LoopError(f"бюджет попыток: block не выполнен: {error}") from error
                    report.questions.append(queued.as_dict())
                    report.stop_reason = "attempt_budget"
                    task_stopped = True
            if task_finished:
                if cycle + 1 >= max_tasks:
                    report.stop_reason = "max_tasks"
                    break
                continue
            if task_stopped:
                # A question/stuck stop ends the round; no auto-answer, no next task.
                break
        report.open_questions_after = len(questions.open_questions())
        report.visibility = _write_visibility(board, questions, attempts, paths.stuck, paths.out_dir)
        return report
    finally:
        if lock_acquired:
            _release_lock(paths.lock)


class SubprocessExecutor:
    """Executor для CLI: внешняя команда получает задачу через env и пишет JSON.

    Контракт: команда должна записать JSON-объект в файл `HERNESS_RESULT_JSON`
    (или напечатать его в stdout). Это не даёт ей прав на вопросы/ответы: только
    раннер решает, как применить ответ, и только в пределах контракта.
    """

    def __init__(self, command: list[str], workdir: Path | None = None, timeout: int = 600):
        if not command:
            raise LoopError("executor: пустая команда")
        self.command = command
        self.workdir = workdir
        self.timeout = timeout
        self.result_path: Path | None = None

    def __call__(self, context: dict) -> dict:
        import subprocess
        import tempfile

        with tempfile.TemporaryDirectory(prefix="herness-loop-") as tmp:
            result_path = Path(tmp) / "result.json"
            env = os.environ.copy()
            task = context.get("task") or {}
            env.update({
                "HERNESS_TASK_ID": str(task.get("id", "")),
                "HERNESS_TASK_JSON": json.dumps(task, ensure_ascii=False),
                "HERNESS_OWNER": str(context.get("owner", "")),
                "HERNESS_ATTEMPT": str(context.get("attempt", 1)),
                "HERNESS_MAX_ATTEMPTS": str(context.get("max_attempts", 1)),
                "HERNESS_RESULT_JSON": str(result_path),
                "HERNESS_TASK_COMMENTS_JSON": json.dumps(context.get("comments") or [], ensure_ascii=False),
                "HERNESS_CONTEXT_PACK_JSON": json.dumps(context.get("context_pack") or {}, ensure_ascii=False),
                "HERNESS_UNREAD_COMMENTS_JSON": json.dumps(context.get("unread_comments") or [], ensure_ascii=False),
                "HERNESS_TASK_HISTORY_JSON": json.dumps(
                    [e.as_dict() if hasattr(e, "as_dict") else e
                     for e in (context.get("history") or [])],
                    ensure_ascii=False,
                ),
                "HERNESS_KNOWLEDGE_REFS_JSON": json.dumps(context.get("knowledge_refs") or [], ensure_ascii=False),
                "HERNESS_KNOWLEDGE_SUGGESTIONS_JSON": json.dumps(context.get("knowledge_suggestions") or [], ensure_ascii=False),
            })
            proc = subprocess.run(
                self.command, cwd=self.workdir, env=env, capture_output=True, text=True,
                timeout=self.timeout,
            )
            if proc.returncode != 0:
                return {
                    "action": "error",
                    "error": f"executor exit {proc.returncode}: {(proc.stderr or proc.stdout)[-2000:]}",
                }
            if result_path.exists():
                try:
                    return json.loads(result_path.read_text(encoding="utf-8"))
                except json.JSONDecodeError as error:
                    return {"action": "error", "error": f"result JSON invalid: {error}"}
            if proc.stdout.strip():
                try:
                    return json.loads(proc.stdout)
                except json.JSONDecodeError as error:
                    return {"action": "error", "error": f"stdout JSON invalid: {error}"}
            return {"action": "error", "error": "executor не оставил result JSON"}
