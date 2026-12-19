"""T-431: постоянные субагенты-исполнители разбирают очередь board.json.

    python bin/subagent_executor.py --list
    python bin/subagent_executor.py --list --family ui
    python bin/subagent_executor.py --next --executor executor-code [--json]
    python bin/subagent_executor.py --record-result T-425 --executor executor-code --result lab/tasks/T-425-result.json
    python bin/subagent_executor.py --run-one --executor executor-code [--json]
    python bin/subagent_pulse.py --all

Протокол-аналог herness-ui (tick_schedules -> launch_board_task):
  * plan     — детерминированный выбор задачи по фильтру исполнителя (браузер, не меняет доску);
  * claim    — атомарно через TaskBoard.mutate (lock board.json.lock): фильтр + status == open
               + все blocked_by закрыты + ui_impact != unknown + нет открытого question + не T-361
               + нет активной assignment у этого исполнителя; повторный вызов идемпотентен
               (возвращает существующую assignment с duplicate=false);
  * assignment — append-only lab/tasks/executor-assignments.jsonl (lock .lock рядом), без дублей;
  * prompt   — готовый текст исполнителю (стиль bin/task_dispatch.py --json);
  * wait     — ожидание результата: finish (verdict + evidence[]) через bin/task_protocol.py;
               finish без evidence отвергается fail-closed (evidence required);
  * run-one  — claim -> prompt -> ожидание результата (если включён внешний раннер) -> итог.

Фонового демона нет: импульсы даёт wake-цикл lead (LEAD-CYCLE-PLAYBOOK) или schedule,
который явно включит владелец. Этот скрипт ничего не запускает и никому не пишет сам.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_protocol import (  # noqa: E402
    COST_ORDER, TaskBoard, TaskProtocolError, _board_lock,
)

DEFAULT_BOARD = "lab/tasks/board.json"
DEFAULT_EXECUTORS = "lab/tasks/executors.json"
DEFAULT_ASSIGNMENTS = "lab/tasks/executor-assignments.jsonl"
DEFAULT_PROMPTS = "lab/tasks/executor-prompts"
EXCLUDED_IDS = frozenset({"T-361"})
ACTIVE = ("claimed", "running")
RESULT_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{1,40}$")


class ExecutorError(RuntimeError):
    """Ошибка протокола исполнителей (отказ, а не замечание)."""


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_executors(path: str | Path) -> dict:
    data = json.loads(_read_text(Path(path)))
    executors = data.get("executors") if isinstance(data, dict) else None
    if not isinstance(executors, list) or not executors:
        raise ExecutorError("executors.json: нужен непустой список executors")
    seen: set[str] = set()
    for item in executors:
        name = item.get("name")
        if not isinstance(name, str) or not RESULT_NAME.match(name):
            raise ExecutorError(f"executors.json: недопустимое имя {name!r}")
        if name in seen:
            raise ExecutorError(f"executors.json: дубль {name}")
        seen.add(name)
        if not isinstance(item.get("families"), list) or not item["families"]:
            raise ExecutorError(f"{name}: нужен непустой список families")
    return data


def get_executor(config: dict, name: str) -> dict:
    for item in config["executors"]:
        if item["name"] == name:
            return item
    raise ExecutorError(f"неизвестный исполнитель {name!r}")


def _task_family(task: dict) -> str:
    """Семейство задачи по title/goal/acceptance (word-boundary, без учёта регистра).

    Приоритет: ui -> research -> security -> code. Слова подобраны так, чтобы
    backend-задачи ("evidence", "screen" в acceptance) не уходили в ui.
    """
    text = f"{task.get('title', '')} {task.get('goal', '')} {task.get('acceptance', '')}".lower()
    if re.search(r"\b(ui|gui|herness-ui|herness-ui-rs|rust|css|html|galley|inspector|widgets?|buttons?|sidebar|accessibility|wcag|contrast|viewport|chip)\b", text):
        return "ui"
    if re.search(r"\b(research|triad|prereg|hypothes[ie]s|hypothesis|survey|literature|paper)\b", text) or task.get("kind") == "research":
        return "research"
    if re.search(r"\b(security|hardening|trust|auth|policy|gate|parity|invariant|provenance)\b", text):
        return "security"
    return "code"


def eligible(task, *, done_ids: set[str], family: str | None = None) -> tuple[bool, str]:
    """(можно ли брать, причина отказа)."""
    if task.id in EXCLUDED_IDS:
        return False, "excluded:T-361"
    if task.status != "open":
        return False, f"status:{task.status}"
    # T-498: explicit auto dispatch consent. Tasks marked auto=False are manual-only
    # (owner-gated/risky); default None keeps legacy behaviour for old tasks.
    if getattr(task, "auto", None) is False:
        return False, "auto:manual_only"
    if task.ui_impact == "unknown":
        return False, "ui_impact:unknown"
    if task.question:
        return False, "open_question"
    if any(blocker not in done_ids for blocker in task.blocked_by):
        return False, "blocked_by"
    if family and family != "all" and _task_family(task.as_dict()) != family:
        return False, f"family:{_task_family(task.as_dict())}"
    return True, "ok"


def _done_ids(board: TaskBoard) -> set[str]:
    ids = {t.id for t in board.tasks if t.status in ("done", "accepted")}
    ids.update(t.id for t in board._archive_tasks if t.status in ("done", "accepted"))
    return ids


def _priority_key(task) -> tuple:
    # impact desc, cost S<M<L, tie desc, id asc (как TaskBoard.next_task)
    return (-task.impact, COST_ORDER[task.cost], -task.tie, task.id)


def read_assignments(path: str | Path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    out = []
    for line in _read_text(path).splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def _active_for(assignments: list[dict], executor: str) -> list[dict]:
    """Активные (не закрытые) assignment конкретного исполнителя."""
    closed = {(a.get("task_id"), a.get("executor")) for a in assignments
              if a.get("event") in ("closed", "released")}
    active = []
    seen = set()
    for a in assignments:
        if a.get("event") != "claimed":
            continue
        key = (a.get("task_id"), a.get("executor"))
        if key in closed or key in seen:
            continue
        seen.add(key)
        if a.get("executor") == executor:
            active.append(a)
    return active


def _is_active(task, executor: str) -> bool:
    return task.status in ACTIVE and task.owner == executor


def _parse_utc(stamp: str | None) -> float | None:
    if not stamp:
        return None
    try:
        return datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except (ValueError, TypeError):
        return None


def release_stale(board_path: str | Path = DEFAULT_BOARD, *,
                  stale_seconds: int = 5400, assignments_path: str | Path = DEFAULT_ASSIGNMENTS,
                  now: str | None = None, only_owner: str | None = None) -> dict:
    """Return old claimed/running tasks (no finish/done/artifact) to 'open'.

    Only tasks whose claimed_at is older than stale_seconds are considered. T-361 is
    never released (legacy/owner-excluded). Appends a 'released' assignment event so
    _active_for() stops treating the old claim as active; never marks done/accepted.
    """
    now_ts = _parse_utc(now) if now else time.time()
    if now_ts is None:
        now_ts = time.time()
    assignments_path = Path(assignments_path)
    released: list[dict] = []
    lock_path = Path(board_path).with_name(Path(board_path).name + ".lock")
    board_fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        _lock(board_fd)
        board = TaskBoard.load(board_path)
        board.validate()
        now_stamp = now or now_utc()
        for task in board.tasks:
            if task.status not in ACTIVE or task.id in EXCLUDED_IDS:
                continue
            owner = task.owner or ""
            if only_owner and owner != only_owner:
                continue
            claimed = _parse_utc(task.claimed_at)
            if claimed is None or (now_ts - claimed) < stale_seconds:
                continue
            prior = task.status
            old_claimed = task.claimed_at
            task.status = "open"
            task.owner = None
            task.claimed_at = None
            board.updated_at = now_stamp
            released.append({"task_id": task.id, "executor": owner, "status_before": prior,
                             "claimed_at": old_claimed, "at": now_stamp})
            _append_assignment(assignments_path, {
                "event": "released", "task_id": task.id, "executor": owner,
                "previous_status": prior, "released_at": now_stamp,
            })
        if released:
            board.save_locked(board_path)
        return {"at": now_stamp, "released": released, "count": len(released)}
    finally:
        try:
            _unlock(board_fd)
        finally:
            os.close(board_fd)


def _append_assignment(path: Path, payload: dict) -> bool:
    """Append-only с межпроцессной блокировкой; False если точный дубль уже есть."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_name(path.name + ".lock")
    fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        _lock(fd)
        existing = read_assignments(path)
        fingerprint = (payload.get("event"), payload.get("task_id"), payload.get("executor"))
        if any((a.get("event"), a.get("task_id"), a.get("executor")) == fingerprint for a in existing):
            return False
        line = json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n"
        with open(path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(line)
        return True
    finally:
        try:
            _unlock(fd)
        finally:
            os.close(fd)


def _lock(fd: int) -> None:
    if os.name == "nt":
        import msvcrt  # noqa: PLC0415
        if os.fstat(fd).st_size == 0:
            os.write(fd, b"\0")
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
    else:
        import fcntl  # noqa: PLC0415
        fcntl.flock(fd, fcntl.LOCK_EX)


def _unlock(fd: int) -> None:
    if os.name == "nt":
        import msvcrt  # noqa: PLC0415
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    else:
        import fcntl  # noqa: PLC0415
        fcntl.flock(fd, fcntl.LOCK_UN)


def build_prompt(executor: dict, task, assignment_id: str, *, board_label: str = "lab/tasks/board.json") -> str:
    """Готовый промпт исполнителю (передаётся lead'ом через send_message/возобновление)."""
    name = executor["name"]
    task_id = task.id
    data = task.as_dict()
    lines = [
        f"# executor_pulse -> {name}",
        f"assignment_id: {assignment_id}",
        f"task_id: {task_id} | owner: {name} | status: {data.get('status')}",
        f"title: {data.get('title')}",
        f"kind: {data.get('kind')} | impact: {data.get('impact')} | cost: {data.get('cost')} | tie: {data.get('tie')}",
        f"family: {executor['families']} | role: {executor.get('role', '')}",
        "",
        "goal:",
        str(data.get("goal", "")),
        "",
        "acceptance:",
        str(data.get("acceptance", "")),
        "",
        "## Обязательный цикл",
        "1. Сделай срез задачи в своём семействе; не трогай чужие файлы, sealed loopmod/accept/gates, ключи и active root/GUI без owner-разрешения.",
        "2. Реальные тесты/проверка: команды с rc и путями; evidence — артефакты/логи/файлы с sha256.",
        f"3. Отчёт: lab/reports/{task_id}-<slug>.md, evidence: lab/tasks/{task_id}-evidence/, result: lab/tasks/{task_id}-result.json",
        "   (verdict PASS|FAIL|PARTIAL|VOID|N-A|UNKNOWN, evidence[{kind,ref,rc?,sha256?}], limitations, reason).",
        "   Нет evidence — finish запрещён (fail-closed). Честный FAIL/PARTIAL лучше ложного PASS.",
        f"4. Закрой задачу: python bin/task_protocol.py finish {board_label} {task_id} --owner {name} --result lab/tasks/{task_id}-result.json",
        f"   (или --record-result {task_id} --executor {name} --result lab/tasks/{task_id}-result.json — закроет assignment).",
        f"5. Обнови worklist: python bin/task_protocol.py worklist {board_label} --write",
        "6. Затем возьми следующую: python bin/subagent_executor.py --next --executor "
        f"{name} --json (или дождись следующего импульса lead).",
        "7. Если заблокирован — не выдумывай: зафиксируй вопрос через task_protocol block/attempt, верни PARTIAL/UNKNOWN с границей.",
    ]
    return "\n".join(lines)


def list_candidates(board_path: str | Path, *, family: str | None = None, executor: str | None = None,
                    assignments_path: str | Path | None = None) -> dict:
    board = TaskBoard.load(board_path)
    board.validate()
    done = _done_ids(board)
    taken = set()
    if assignments_path is not None:
        for a in read_assignments(assignments_path):
            if a.get("event") in ("claimed", "assigned") and a.get("task_id"):
                # задача, уже назначенная любому исполнителю и ещё не закрытая
                taken.add(a["task_id"])
        closed = {a.get("task_id") for a in read_assignments(assignments_path) if a.get("event") == "closed"}
        taken -= closed
    out, skipped = [], []
    for task in board.tasks:
        ok, why = eligible(task, done_ids=done, family=family)
        if task.id in taken:
            ok, why = False, "already_assigned"
        if executor and _active_for(read_assignments(assignments_path), executor) and task.id in {a["task_id"] for a in _active_for(read_assignments(assignments_path), executor)}:
            ok, why = False, "active_assignment"
        if ok:
            out.append({"id": task.id, "title": task.title, "impact": task.impact, "cost": task.cost,
                        "tie": task.tie, "family": _task_family(task.as_dict()), "ui_impact": task.ui_impact})
        elif why not in ("status:done", "status:accepted"):
            skipped.append({"id": task.id, "reason": why})
    out.sort(key=lambda t: (-t["impact"], COST_ORDER[t["cost"]], -t["tie"], t["id"]))
    return {"family": family or "all", "candidates": out, "skipped": skipped}


def claim_next(board_path: str | Path, executor: dict, *, assignments_path: str | Path,
               config: dict | None = None) -> dict:
    """Атомарно (lock) подобрать и заклеймить следующую задачу за исполнителем.

    Один исполнитель держит не более одной активной задачи: если у него есть
    активная assignment ИЛИ claimed/running-задача на доске, возвращается она же
    (duplicate=true, доска и assignments не меняются).
    """
    name = executor["name"]
    families = set(executor["families"])
    assignments_path = Path(assignments_path)
    lock_path = assignments_path.with_name(assignments_path.name + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    board_fd = os.open(str(Path(board_path).with_name(Path(board_path).name + ".lock")), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        # один общий порядок захвата: сначала lock доски (как _board_lock), затем lock assignments
        _lock(board_fd)
        assignments = read_assignments(assignments_path)
        board = TaskBoard.load(board_path)
        board.validate()
        existing = None
        for a in _active_for(assignments, name):
            existing = a
            break
        if existing is None:
            for task in board.tasks:
                if _is_active(task, name):
                    existing = {"task_id": task.id, "assignment_id": None, "prompt": None}
                    break
        if existing is not None:
            task = board.task(existing["task_id"])
            return {"assigned": False, "duplicate": True, "reason": "already_active",
                    "executor": name, "assignment_id": existing.get("assignment_id"),
                    "task_id": task.id, "task": task.as_dict(),
                    "prompt": existing.get("prompt") or build_prompt(
                        executor, task, existing.get("assignment_id") or "", board_label=str(board_path))}
        done = _done_ids(board)
        closed = {a.get("task_id") for a in assignments if a.get("event") in ("closed", "released")}
        taken = {a.get("task_id") for a in assignments
                 if a.get("event") in ("claimed", "assigned") and a.get("task_id")} - closed
        candidates = []
        for task in board.tasks:
            ok, _ = eligible(task, done_ids=done, family=None)
            if not ok or task.id in taken:
                continue
            if _task_family(task.as_dict()) not in families:
                continue
            candidates.append(task)
        # T-431 fallback: an idle executor whose own family queue is empty takes any
        # eligible open task (owner wants idle executors to keep working; no family starvation).
        fallback = False
        # T-431 fallback kept for compatibility; optional strict_family config
        # prevents cross-family drift (e.g. UI worker getting a research task when
        # its queue is empty) at the expense of reporting no_eligible_task.
        strict_families = bool(executor.get("strict_family") or (config or {}).get("strict_family"))
        if not candidates and not strict_families:
            for task in board.tasks:
                ok, _ = eligible(task, done_ids=done, family=None)
                if ok and task.id not in taken:
                    candidates.append(task)
            fallback = bool(candidates)
        if not candidates:
            return {"assigned": False, "duplicate": False, "reason": "no_eligible_task", "executor": name}
        candidates.sort(key=_priority_key)
        chosen = candidates[0]
        board.claim(chosen.id, name)
        board.updated_at = board.tasks[[t.id for t in board.tasks].index(chosen.id)].claimed_at or board.updated_at
        board.save_locked(board_path)
        task = board.task(chosen.id)
        stamp = task.claimed_at or now_utc()
        assignment_id = f"A-{chosen.id}-{name}-{stamp.replace(':', '').replace('-', '')}"
        prompt = build_prompt(executor, task, assignment_id, board_label=str(board_path))
        record = {
            "event": "claimed", "assignment_id": assignment_id, "task_id": chosen.id, "executor": name,
            "assigned_at": now_utc(), "claimed_at": stamp, "status": "claimed",
            "families": executor["families"], "provider": executor.get("provider"), "model": executor.get("model"),
            "fallback": fallback,
            "prompt": prompt,
        }
        line = json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
        with open(assignments_path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(line)
            handle.flush()
            os.fsync(handle.fileno())
        return {"assigned": True, "duplicate": False, "reason": "claimed", "executor": name, "fallback": fallback,
                "assignment_id": assignment_id, "task_id": chosen.id, "task": task.as_dict(), "prompt": prompt}
    finally:
        try:
            _unlock(board_fd)
        finally:
            os.close(board_fd)


def is_idle(executor_name: str, board_path: str | Path, assignments_path: str | Path) -> bool:
    if _active_for(read_assignments(assignments_path), executor_name):
        return False
    try:
        board = TaskBoard.load(board_path)
    except Exception:
        return False
    for t in board.tasks:
        if t.status in ACTIVE and t.owner == executor_name:
            return False
    return True


def pulse_all(board_path: str | Path, config: dict, *, assignments_path: str | Path,
              only: str | None = None, now: str | None = None) -> dict:
    """Один импульс: каждому idle-исполнителю — до одной следующей задачи по приоритету."""
    results = []
    for executor in config["executors"]:
        name = executor["name"]
        if only and name != only:
            continue
        if not is_idle(name, board_path, assignments_path):
            results.append({"executor": name, "assigned": False, "reason": "busy"})
            continue
        res = claim_next(board_path, executor, assignments_path=assignments_path, config=config)
        res["executor"] = name
        if res.get("assigned"):
            res["send_to"] = executor.get("send_to", name)
            res["message"] = res["prompt"]
        results.append(res)
    return {"at": now or now_utc(), "executors": results,
            "assigned": sum(1 for r in results if r.get("assigned"))}


def validate_result_evidence(result: dict) -> tuple[bool, str]:
    """evidence required: минимум одна запись evidence с непустым ref; test/command — с rc."""
    evidence = result.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        return False, "evidence required: result.evidence пуст"
    if not isinstance(result.get("verdict"), str) or not result["verdict"]:
        return False, "verdict required"
    for idx, item in enumerate(evidence):
        if not isinstance(item, dict) or not str(item.get("ref", "")).strip():
            return False, f"evidence[{idx}]: пустой ref"
        if item.get("kind") in ("command", "test", "ci") and not isinstance(item.get("rc"), int):
            return False, f"evidence[{idx}]: для {item.get('kind')} обязателен rc"
    return True, "ok"


def record_result(board_path: str | Path, task_id: str, executor: str, result: dict, *,
                  assignments_path: str | Path) -> dict:
    """Закрыть задачу через TaskBoard.finish с проверкой evidence; пометить assignment closed."""
    ok, why = validate_result_evidence(result)
    if not ok:
        raise ExecutorError(why)
    task = TaskBoard.mutate(board_path, lambda board: board.finish(task_id, executor, result))
    closed = _append_assignment(Path(assignments_path), {
        "event": "closed", "task_id": task_id, "executor": executor, "closed_at": now_utc(),
        "status": task.status, "verdict": task.verdict,
        "evidence_count": len(task.evidence),
    })
    return {"task_id": task.id, "status": task.status, "verdict": task.verdict,
            "evidence_count": len(task.evidence), "assignment_closed": closed}


def wait_for_result(board_path: str | Path, assignments_path: str | Path, task_id: str, executor: str, *,
                    timeout: float, poll: float = 0.5) -> dict:
    """Ожидание finish: задача done/accepted или assignment closed; таймаут -> timeout."""
    deadline = time.monotonic() + max(0.0, timeout)
    while True:
        board = TaskBoard.load(board_path)
        task = board.task(task_id)
        closed = any(a.get("event") == "closed" and a.get("task_id") == task_id and a.get("executor") == executor
                     for a in read_assignments(assignments_path))
        if task.status in ("done", "accepted") or closed:
            return {"state": "finished", "task_id": task_id, "status": task.status,
                    "verdict": task.verdict, "evidence_count": len(task.evidence)}
        if task.status in ("blocked",):
            return {"state": "blocked", "task_id": task_id, "status": task.status}
        if time.monotonic() >= deadline:
            return {"state": "timeout", "task_id": task_id, "status": task.status,
                    "next": "lead: send_message/возобновление исполнителю или повторить ожидание"}
        time.sleep(poll)


def run_one(board_path: str | Path, executor_name: str, *, config_path: str | Path,
            assignments_path: str | Path, wait: bool = True, timeout: float = 120.0,
            runner: list[str] | None = None) -> dict:
    """claim -> prompt -> (опционально внешний раннер) -> wait -> итог.

    Без runner этот вызов только выдаёт assignment+prompt (lead передаст исполнителю);
    wait успешен, если задача уже закрыта/закроется за timeout. Внешний раннер (если задан)
    получает путь к JSON-файлу assignment в argv[1] и работает в cwd=ROOT.
    """
    config = load_executors(config_path)
    executor = get_executor(config, executor_name)
    res = claim_next(board_path, executor, assignments_path=assignments_path, config=config)
    if not res.get("assigned"):
        return {"ok": True, "state": "duplicate" if res.get("duplicate") else "idle",
                "assignment": res}
    out = {"ok": True, "state": "assigned", "assignment": res}
    if runner:
        tmp = Path(assignments_path).parent / f".assignment-{res['assignment_id']}.json"
        tmp.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        try:
            proc = subprocess.run([*runner, str(tmp)], cwd=str(ROOT), timeout=max(1, timeout),
                                  capture_output=True, text=True, encoding="utf-8", errors="replace")
            out["runner_rc"] = proc.returncode
        except subprocess.TimeoutExpired:
            out["runner_rc"] = None
            out["runner_timeout"] = True
    if wait:
        out["wait"] = wait_for_result(board_path, assignments_path, res["task_id"], executor_name,
                                      timeout=timeout)
        out["state"] = out["wait"]["state"]
    return out


def _hash_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-431: исполнители очереди board.json")
    parser.add_argument("--board", default=DEFAULT_BOARD)
    parser.add_argument("--executors", default=DEFAULT_EXECUTORS)
    parser.add_argument("--assignments", default=DEFAULT_ASSIGNMENTS)
    parser.add_argument("--list", action="store_true", help="показать кандидатов (не меняет доску)")
    parser.add_argument("--family", default=None, help="фильтр family: code|ui|research|security|all")
    parser.add_argument("--executor", default=None)
    parser.add_argument("--next", action="store_true", help="атомарный claim следующей задачи")
    parser.add_argument("--pulse", action="store_true", help="как --next, но только если исполнитель idle")
    parser.add_argument("--record-result", default=None, metavar="TASK_ID", help="finish задачи с evidence")
    parser.add_argument("--result", default=None, help="JSON-файл результата для --record-result")
    parser.add_argument("--run-one", action="store_true", help="claim -> prompt -> wait")
    parser.add_argument("--wait", action="store_true", default=False)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--runner", nargs=argparse.REMAINDER, default=None,
                        help="внешний раннер: <cmd...> получает файл assignment (argv[1])")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.list:
            data = list_candidates(args.board, family=args.family, executor=args.executor,
                                   assignments_path=args.assignments)
            if args.json:
                print(json.dumps(data, ensure_ascii=False, indent=2))
            else:
                print(f"кандидатов {len(data['candidates'])} (family {data['family']})")
                for c in data["candidates"]:
                    print(f"  {c['id']} · impact {c['impact']} · {c['cost']} · tie {c['tie']} · {c['family']} · {c['title'][:70]}")
            return 0
        if args.record_result:
            if not args.executor or not args.result:
                raise ExecutorError("--record-result требует --executor и --result")
            result = json.loads(_read_text(Path(args.result)))
            out = record_result(args.board, args.record_result, args.executor, result,
                                assignments_path=args.assignments)
            print(json.dumps(out, ensure_ascii=False, indent=2) if args.json else
                  f"done {out['task_id']}: {out['verdict']}; evidence {out['evidence_count']}; assignment_closed={out['assignment_closed']}")
            return 0
        if args.run_one or args.next or args.pulse:
            if not args.executor:
                raise ExecutorError("нужен --executor <name>")
            config = load_executors(args.executors)
            executor = get_executor(config, args.executor)
            if args.pulse and not is_idle(args.executor, args.board, args.assignments):
                print(json.dumps({"executor": args.executor, "assigned": False, "reason": "busy"}, ensure_ascii=False)
                      if args.json else f"{args.executor}: busy")
                return 0
            if args.run_one:
                out = run_one(args.board, args.executor, config_path=args.executors,
                              assignments_path=args.assignments, wait=bool(args.wait),
                              timeout=args.timeout, runner=args.runner)
                print(json.dumps(out, ensure_ascii=False, indent=2))
                return 0
            res = claim_next(args.board, executor, assignments_path=args.assignments, config=config)
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            elif res.get("assigned"):
                print(f"claimed {res['task_id']} -> {args.executor} ({res['assignment_id']})")
                print(res["prompt"])
            else:
                print(f"{args.executor}: {res.get('reason')}" + (f" ({res.get('task_id')})" if res.get("task_id") else ""))
            return 0
        parser.print_help()
        return 0
    except (ExecutorError, TaskProtocolError, OSError, json.JSONDecodeError, ValueError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
