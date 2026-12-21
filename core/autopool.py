"""D-140 / T-351 S3: autopool eligibility + claim (Python mirror of
herness-ui/src/autopool.rs rules).

Deterministic only — no LLM, no network, no agent launch. The controller
(`bin/autopool.py`) scans data/*.json, evaluates fail-closed eligibility per
slot and performs atomic claims into `data/autopool-run.json` +
`data/taskqueue.json`. Real execution stays on the existing executor/lead
machinery (subagent_pulse / executor-autodispatch / task_loop); this module
never spawns agents itself (D-63/QF-hold respected).

Owner decisions 2026-12-20 (docs/AUTO-POOL-R1.md §10):
- subtree scope selectable as include-self OR strict-descendants;
- scope `manual` = only explicitly assigned tasks;
- ACTIVE D-144 assignments (data/assignments.json) grant a task to their
  agent regardless of the slot's subtree scope — any task to any agent;
- passport auto-appears on task add (skeleton, still fail-closed incomplete);
- S3 activation approved by owner.
"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

AUTOPPOOL_SCHEMA = "herness.autopool.r1"
RUN_SCHEMA = "herness.autopool-run.r1"
EXECUTOR_OUTBOX = "executor-autodispatch.jsonl"  # under repo lab/tasks/
AUTOPPOOL_FILE = "autopool.json"
RUN_FILE = "autopool-run.json"
QUEUE_FILE = "taskqueue.json"
PASSPORTS_FILE = "taskpassports.json"
ASSIGNMENTS_FILE = "assignments.json"
GOALMAP_FILE = "goalmap.json"
SLOT_IDS = ("slot-1", "slot-2")
DEFAULT_LEASE_TTL = 3600


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def atomic_write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp", prefix=path.name + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


class AutopoolError(RuntimeError):
    """Fail-closed refusal: bad file, bad claim, lost race."""


# ---------------------------------------------------------------------------
# goalmap view (mirror of herness_ui::goal_map::GoalView for one project)
# ---------------------------------------------------------------------------

def goal_view(goalmap: dict, project: str) -> dict:
    """Return {goal_id: {"revision": int, "parent": str|None}} for `project`.

    Latest revision per goal wins; parent comes from that same revision.
    """
    projects = goalmap.get("projects") or {}
    proj = projects.get(project)
    if not isinstance(proj, dict):
        raise AutopoolError(f"goalmap: нет проекта {project!r}")
    view: dict[str, dict] = {}
    for rev in proj.get("revisions") or []:
        gid = rev.get("goal_id")
        if not gid:
            continue
        cur = view.get(gid)
        if cur is None or int(rev.get("revision") or 0) >= cur["revision"]:
            view[gid] = {
                "revision": int(rev.get("revision") or 0),
                "parent": rev.get("parent_id"),
            }
    return view


def goal_subtree(view: dict, root: str) -> set[str]:
    children: dict[str, list[str]] = {}
    for gid, node in view.items():
        parent = node.get("parent")
        if parent:
            children.setdefault(parent, []).append(gid)
    out: set[str] = set()
    stack = [root]
    while stack:
        gid = stack.pop()
        if gid in out or gid not in view:
            continue
        out.add(gid)
        stack.extend(children.get(gid, []))
    return out


# ---------------------------------------------------------------------------
# «Авто» tri-state (mirror of autopool.rs effective_auto_*)
# ---------------------------------------------------------------------------

def _latest_rule(rules: list, kind: str, target: str):
    for rule in reversed(rules):
        if rule.get("target_kind") == kind and rule.get("target_id") == target:
            return rule
    return None


def effective_auto(autopool: dict, view: dict, task_id: str, goal_id: str):
    """-> (value 'on'|'off'|'inherit', source str|None). Default off."""
    rules = autopool.get("rules") or []
    rule = _latest_rule(rules, "task", task_id)
    if rule and rule.get("value") != "inherit":
        return rule["value"], f"задача {task_id} (правило {rule.get('id')})"
    cursor, hops = goal_id, 0
    while cursor and cursor in view:
        hops += 1
        if hops > len(view) + 1:
            break
        rule = _latest_rule(rules, "goal", cursor)
        if rule and rule.get("value") != "inherit":
            return rule["value"], f"цель {cursor} (правило {rule.get('id')})"
        cursor = view[cursor].get("parent")
    return "off", None


# ---------------------------------------------------------------------------
# scope + assignments
# ---------------------------------------------------------------------------

def scope_covers(slot: dict, view: dict, goal_id: str) -> bool:
    scope = slot.get("scope")
    if scope == "manual":
        return False  # only explicit assignments grant (slot_may_take)
    if scope == "global":
        return goal_id in view
    if scope == "subtree":
        root = slot.get("goal_id")
        if not root or root not in view:
            return False
        include_self = slot.get("include_self", True)
        if goal_id == root:
            return include_self
        # walk up parents looking for root
        cursor, hops = view.get(goal_id, {}).get("parent"), 0
        while cursor and cursor in view:
            hops += 1
            if hops > len(view) + 1:
                return False
            if cursor == root:
                return True
            cursor = view[cursor].get("parent")
        return False
    return False


def assigned_agent(assignments: dict | None, view: dict, task_id: str, goal_id: str):
    """Agent granted by the latest ACTIVE assignment covering this task."""
    if not assignments:
        return None
    for a in reversed(assignments.get("assignments") or []):
        if a.get("state") != "active":
            continue
        if a.get("scope_kind") == "task":
            if a.get("task_id") == task_id:
                return a.get("agent")
        elif a.get("scope_kind") == "goal":
            root = a.get("root_goal_id")
            if root and goal_id in goal_subtree(view, root):
                return a.get("agent")
    return None


def slot_may_take(slot: dict, view: dict, task_id: str, goal_id: str,
                  assignments: dict | None) -> bool:
    if slot.get("enabled", True) is False:
        return False  # disabled slot is paused: takes nothing
    agent = assigned_agent(assignments, view, task_id, goal_id)
    assigned = agent == slot.get("id")
    if slot.get("scope") == "manual":
        return assigned
    return scope_covers(slot, view, goal_id) or assigned


# ---------------------------------------------------------------------------
# passport readiness (mirror of taskpassports.rs passport_readiness)
# ---------------------------------------------------------------------------

def passport_gap(passport: dict | None, task_goal_id: str, view: dict):
    """-> None if ready else gap string (same vocabulary as Rust)."""
    if passport is None:
        return "нет паспорта"
    if passport.get("goal_id") != task_goal_id:
        return "паспорт: goal_id не совпадает с задачей"
    node = view.get(passport.get("goal_id") or "")
    if node is None:
        return "паспорт: goal_id не совпадает с задачей"
    current = int(node.get("revision") or 0)
    preg = int(passport.get("goal_revision") or 0)
    if preg != current:
        return f"устаревший паспорт: ревизия цели {preg} < текущей {current}"
    for field in ("title", "summary", "why", "role", "deliverable"):
        if not str(passport.get(field) or "").strip():
            return f"неполный паспорт: {field}"
    for field in ("context", "done_when", "constraints", "evidence_required"):
        vals = passport.get(field) or []
        if not vals or all(not str(v).strip() for v in vals):
            return f"неполный паспорт: {field}"
    if not str(passport.get("board_task_id") or "").strip():
        return "нет board_task_id (связь с T-347)"
    return None


def current_passport(passports: dict | None, task_id: str):
    if not passports:
        return None
    for thread in passports.get("tasks") or []:
        if thread.get("task_id") == task_id:
            revs = thread.get("revisions") or []
            if not revs:
                return None
            return max(revs, key=lambda r: int(r.get("revision") or 0))
    return None


# ---------------------------------------------------------------------------
# evaluate (mirror of autopool.rs evaluate_task, fail-closed order)
# ---------------------------------------------------------------------------

def evaluate(task: dict, view: dict, autopool: dict, passports: dict | None,
             slot: dict | None = None, assignments: dict | None = None) -> dict:
    """-> {"eligible": bool, "refusal": str|None}."""
    state = task.get("state")
    if state in ("blocked", "waiting_owner"):
        return {"eligible": False, "refusal": f"задача не в очереди: {state}"}
    if state != "queued":
        return {"eligible": False, "refusal": f"состояние очереди: {state}"}
    value, source = effective_auto(autopool, view, task["id"], task.get("goal_id") or "")
    gap = passport_gap(current_passport(passports, task["id"]),
                       task.get("goal_id") or "", view)
    if value != "on":
        src = f", источник: {source}" if source else " (по умолчанию)"
        return {"eligible": False, "refusal": f"авто выключено ({value}{src})"}
    goal_id = task.get("goal_id") or ""
    if goal_id not in view:
        return {"eligible": False, "refusal": "цель задачи отсутствует в goalmap"}
    if slot is not None and slot.get("enabled", True) is False:
        return {"eligible": False, "refusal": "слот выключен"}
    if slot is not None and not slot_may_take(slot, view, task["id"], goal_id, assignments):
        return {"eligible": False, "refusal": "вне области слота"}
    if gap:
        return {"eligible": False, "refusal": gap}
    return {"eligible": True, "refusal": None}


# ---------------------------------------------------------------------------
# scan / claim
# ---------------------------------------------------------------------------

def load_context(data_dir: Path, project: str = "main"):
    data_dir = Path(data_dir)
    autopool_path = data_dir / AUTOPPOOL_FILE
    autopool = load_json(autopool_path) if autopool_path.exists() else {
        "schema": AUTOPPOOL_SCHEMA, "revision": 0, "updated_at": "",
        "updated_by": "owner", "rules": [],
        "slots": [{"id": "slot-1", "scope": "global", "goal_id": None, "include_self": True},
                  {"id": "slot-2", "scope": "global", "goal_id": None, "include_self": True}],
    }
    queue = load_json(data_dir / QUEUE_FILE)
    passports_path = data_dir / PASSPORTS_FILE
    passports = load_json(passports_path) if passports_path.exists() else {"tasks": []}
    assign_path = data_dir / ASSIGNMENTS_FILE
    assignments = load_json(assign_path) if assign_path.exists() else None
    goalmap = load_json(data_dir / GOALMAP_FILE)
    view = goal_view(goalmap, project)
    return autopool, queue, passports, assignments, view


def scan(data_dir: Path, project: str = "main") -> dict:
    """Read-only eligibility report per slot."""
    autopool, queue, passports, assignments, view = load_context(data_dir, project)
    slots = {s["id"]: s for s in autopool.get("slots") or [] if s.get("id") in SLOT_IDS}
    out = {}
    for slot_id in SLOT_IDS:
        slot = slots.get(slot_id)
        rows = []
        for task in queue.get("tasks") or []:
            res = evaluate(task, view, autopool, passports, slot, assignments)
            rows.append({
                "task_id": task["id"],
                "title": task.get("title"),
                "eligible": res["eligible"],
                "refusal": res["refusal"],
            })
        out[slot_id] = {
            "scope": (slot or {}).get("scope"),
            "goal_id": (slot or {}).get("goal_id"),
            "include_self": (slot or {}).get("include_self", True),
            "enabled": (slot or {}).get("enabled", True),
            "eligible": [r["task_id"] for r in rows if r["eligible"]],
            "rows": rows,
        }
    return out


def _runs_path(data_dir: Path) -> Path:
    return Path(data_dir) / RUN_FILE


def load_runs(data_dir: Path) -> dict:
    path = _runs_path(data_dir)
    if path.exists():
        data = load_json(path)
        if data.get("schema") == RUN_SCHEMA:
            return data
    return {"schema": RUN_SCHEMA, "revision": 0, "updated_at": "",
            "updated_by": "agent", "runs": []}


def active_run_for(runs: dict, task_id: str):
    for run in runs.get("runs") or []:
        if run.get("task_id") == task_id and run.get("stage") in ("claimed", "running"):
            return run
    return None


def slot_busy(runs: dict, slot_id: str, now: str | None = None) -> bool:
    """Слот занят, только если активный run с НЕпротухшим lease.
    Протухший lease (executor умер) слот не держит — иначе слот клинился бы
    навсегда до ручного finish. Run без lease_until считается занятым
    (fail-closed: неизвестное состояние не освобождаем)."""
    stamp = utc_now() if now is None else now
    for r in runs.get("runs") or []:
        if r.get("slot_id") != slot_id or r.get("stage") not in ("claimed", "running"):
            continue
        lease = r.get("lease_until") or ""
        if not lease or lease >= stamp:
            return True
    return False


def sweep_expired(data_dir: Path, now: str | None = None) -> set:
    """Протухшие lease → run stage=expired, queue-задача возвращается в queued.

    Без этого упавший executor оставлял бы задачу в running навсегда: слот
    освобождался (slot_busy), а задача — нет. Идемпотентно; вызывается в начале
    claim. Run без lease_until не трогаем (fail-closed)."""
    data_dir = Path(data_dir)
    stamp = utc_now() if now is None else now
    runs = load_runs(data_dir)
    qpath = data_dir / QUEUE_FILE
    queue = load_json(qpath)
    expired_ids = set()
    changed = False
    for r in runs.get("runs") or []:
        if r.get("stage") not in ("claimed", "running"):
            continue
        lease = r.get("lease_until") or ""
        if lease and lease < stamp:
            r["stage"] = "expired"
            r["updated_at"] = stamp
            expired_ids.add(r.get("task_id"))
            changed = True
    if expired_ids:
        for t in queue.get("tasks") or []:
            if t.get("id") in expired_ids and t.get("state") == "running":
                t["state"] = "queued"
                t["worker"] = None
                t["updated_at"] = stamp
                changed = True
    if changed:
        runs["revision"] = int(runs.get("revision") or 0) + 1
        runs["updated_at"] = stamp
        runs["updated_by"] = "agent"
        atomic_write_json(_runs_path(data_dir), runs)
        queue["revision"] = int(queue.get("revision") or 0) + 1
        queue["updated_at"] = stamp
        queue["updated_by"] = "agent"
        atomic_write_json(qpath, queue)
    return expired_ids


def claim(data_dir: Path, slot_id: str, project: str = "main",
          task_id: str | None = None, lease_ttl: int = DEFAULT_LEASE_TTL,
          now: str | None = None) -> dict:
    """Atomic claim: re-read everything fresh, re-evaluate, then write
    autopool-run.json + taskqueue.json (state=running, worker=slot-N).

    Single-writer assumption: callers must not run two claims concurrently on
    the same data dir (lead pulse is sequential). Fresh-read + immediate write
    keeps the window tiny; a lost update is detected by the queue `revision`
    check below and retried once.
    """
    if slot_id not in SLOT_IDS:
        raise AutopoolError(f"неизвестный слот: {slot_id}")
    data_dir = Path(data_dir)
    stamp = utc_now() if now is None else now
    sweep_expired(data_dir, stamp)
    last_err = None
    for _attempt in range(3):
        autopool, queue, passports, assignments, view = load_context(data_dir, project)
        runs = load_runs(data_dir)
        slot = next((s for s in autopool.get("slots") or [] if s.get("id") == slot_id), None)
        if slot is None:
            raise AutopoolError(f"слот {slot_id} отсутствует в autopool.json")
        if slot_busy(runs, slot_id, stamp):
            raise AutopoolError(f"слот {slot_id} уже занят активным run")
        candidates = []
        for task in queue.get("tasks") or []:
            if task_id and task.get("id") != task_id:
                continue
            res = evaluate(task, view, autopool, passports, slot, assignments)
            if res["eligible"]:
                candidates.append(task)
            elif task_id:
                raise AutopoolError(f"{task_id}: {res['refusal']}")
        if task_id:
            if not candidates:
                raise AutopoolError(f"{task_id}: не eligible")
            chosen = candidates[0]
        else:
            if not candidates:
                return {"claimed": False, "reason": "нет eligible задач"}
            chosen = candidates[0]  # queue order = priority order (owner reorder)
        def live_run(task_id: str):
            """Активный run с непротухшим lease; протухший не блокирует re-claim."""
            r = active_run_for(runs, task_id)
            if r is None:
                return None
            lease = r.get("lease_until") or ""
            if lease and lease < stamp:
                return None
            return r
        if live_run(chosen["id"]):
            if task_id:
                raise AutopoolError(f"{chosen['id']}: уже есть активный run")
            # skip tasks already claimed by the other slot
            remaining = [t for t in candidates if not live_run(t["id"])]
            if not remaining:
                return {"claimed": False, "reason": "все eligible уже заняты"}
            chosen = remaining[0]
        passport = current_passport(passports, chosen["id"]) or {}
        lease_until = _lease_deadline(stamp, lease_ttl)
        # Lost-update guard ДО любых записей: queue могла измениться
        # (owner reorder/state) между load_context и сейчас — тогда retry.
        qpath = data_dir / QUEUE_FILE
        queue2 = load_json(qpath)
        if int(queue2.get("revision") or 0) != int(queue.get("revision") or 0):
            last_err = "queue revision изменилась во время claim"
            continue
        run = {
            "run_id": f"{chosen['id']}:{slot_id}:{stamp}",
            "task_id": chosen["id"],
            "slot_id": slot_id,
            "board_task_id": passport.get("board_task_id") or None,
            "stage": "claimed",
            "claimed_at": stamp,
            "lease_until": lease_until,
            "heartbeat_at": stamp,
            "updated_at": stamp,
        }
        runs["runs"].append(run)
        runs["revision"] = int(runs.get("revision") or 0) + 1
        runs["updated_at"] = stamp
        runs["updated_by"] = "agent"
        atomic_write_json(_runs_path(data_dir), runs)
        # queue projection: running + worker
        for t in queue2.get("tasks") or []:
            if t.get("id") == chosen["id"]:
                t["state"] = "running"
                t["worker"] = slot_id
                t["updated_at"] = stamp
        queue2["revision"] = int(queue2.get("revision") or 0) + 1
        queue2["updated_at"] = stamp
        queue2["updated_by"] = "agent"
        atomic_write_json(qpath, queue2)
        return {"claimed": True, "run": run, "task": chosen}
    raise AutopoolError(f"claim не удался после повторов: {last_err}")


def _lease_deadline(now: str, ttl: int) -> str:
    try:
        dt = datetime.strptime(now, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        dt = datetime.now(timezone.utc)
    return datetime.fromtimestamp(
        dt.timestamp() + ttl, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def finish(data_dir: Path, task_id: str, state: str, note: str = "",
           now: str | None = None) -> dict:
    """Close an autopool run: queue state done|blocked, run stage finished.

    `done` is only written by the caller AFTER T-347 accepted the board task —
    this function does not accept work itself.
    """
    if state not in ("done", "blocked"):
        raise AutopoolError("finish: state должен быть done|blocked")
    data_dir = Path(data_dir)
    stamp = utc_now() if now is None else now
    runs = load_runs(data_dir)
    run = active_run_for(runs, task_id)
    if run is None:
        raise AutopoolError(f"{task_id}: нет активного autopool run")
    run["stage"] = "finished"
    run["finished_state"] = state
    run["finished_at"] = stamp
    run["updated_at"] = stamp
    if note:
        run["note"] = note[:500]
    runs["revision"] = int(runs.get("revision") or 0) + 1
    runs["updated_at"] = stamp
    atomic_write_json(_runs_path(data_dir), runs)
    qpath = data_dir / QUEUE_FILE
    queue = load_json(qpath)
    for t in queue.get("tasks") or []:
        if t.get("id") == task_id:
            t["state"] = state
            t["worker"] = None
            t["note"] = (t.get("note") or "")
            t["updated_at"] = stamp
            if note:
                t["note"] = ((t.get("note") or "") + f" | autopool: {note[:300]}").strip(" |")
    queue["revision"] = int(queue.get("revision") or 0) + 1
    queue["updated_at"] = stamp
    queue["updated_by"] = "agent"
    atomic_write_json(qpath, queue)
    return {"task_id": task_id, "state": state, "run": run}


def emit_claim_events(data_dir: Path, repo_root: Path, results: list[dict],
                      now: str | None = None) -> int:
    """Append autopool claim events to the executor outbox so the lead wake
    cycle routes the linked board_task_id to a real executor via the existing
    send_message machinery. Event type `autopool_claimed` is ignored by
    subagent_executor parsers (they filter claimed/assigned/closed/released).
    Returns number of events written."""
    stamp = utc_now() if now is None else now
    outbox = Path(repo_root) / "lab" / "tasks" / EXECUTOR_OUTBOX
    written = 0
    rows = []
    for res in results:
        if not res.get("claimed"):
            continue
        run = res["run"]
        rows.append({
            "at": stamp,
            "event": "autopool_claimed",
            "slot_id": run["slot_id"],
            "task_id": run["task_id"],
            "board_task_id": run.get("board_task_id"),
            "lease_until": run.get("lease_until"),
            "needs_lead_route": True,
            "note": "queue-задача claimed автопулом; board_task_id ждёт исполнителя "
                    "(subagent_pulse/task_loop); паспорт — data/taskpassports.json",
        })
    if rows:
        written = append_jsonl_rotated(outbox, rows)
    return written


OUTBOX_MAX_BYTES = 512 * 1024
OUTBOX_KEEP_BYTES = 256 * 1024


def append_jsonl_rotated(path: Path, rows: list) -> int:
    """Append JSONL-строк в outbox; при размере > OUTBOX_MAX_BYTES оставляет
    хвост OUTBOX_KEEP_BYTES (по границе строки). Ротация до append — читатели
    всегда видят целые строки."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        if path.exists() and path.stat().st_size > OUTBOX_MAX_BYTES:
            data = path.read_bytes()
            tail = data[-OUTBOX_KEEP_BYTES:]
            nl = tail.find(b"\n")
            path.write_bytes(tail[nl + 1:] if nl >= 0 else tail)
    except OSError:
        pass
    with path.open("a", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return len(rows)


def status(data_dir: Path) -> dict:
    data_dir = Path(data_dir)
    runs = load_runs(data_dir)
    queue = load_json(data_dir / QUEUE_FILE) if (data_dir / QUEUE_FILE).exists() else {"tasks": []}
    by_id = {t.get("id"): t for t in queue.get("tasks") or []}
    rows = []
    for run in runs.get("runs") or []:
        t = by_id.get(run.get("task_id")) or {}
        rows.append({
            "run_id": run.get("run_id"),
            "task_id": run.get("task_id"),
            "slot_id": run.get("slot_id"),
            "stage": run.get("stage"),
            "queue_state": t.get("state"),
            "claimed_at": run.get("claimed_at"),
            "lease_until": run.get("lease_until"),
            "expired": bool(
                run.get("stage") in ("claimed", "running")
                and run.get("lease_until")
                and run["lease_until"] < utc_now()
            ),
        })
    return {"runs": rows, "revision": runs.get("revision")}


# ---------------------------------------------------------------------------
# reconcile: mirror accepted board outcomes into active autopool runs.
# ---------------------------------------------------------------------------

# board status -> queue finish state. Only terminal-positive outcomes close a
# run as done; explicit rejection closes it as blocked. Everything else
# (submitted/verified/needs_revision/open/claimed/running) keeps the run
# active — the executor contour is still working.
_BOARD_DONE = {"accepted", "done"}
_BOARD_BLOCKED = {"rejected"}


def _board_statuses(board_path: Path) -> dict:
    """{task_id: status} from lab/tasks/board.json (read-only, tolerant)."""
    try:
        data = load_json(Path(board_path))
    except (OSError, json.JSONDecodeError):
        return {}
    out = {}
    for task in data.get("tasks") or []:
        tid = task.get("id")
        if tid:
            out[tid] = task.get("status")
    return out


def reconcile(data_dir: Path, board_path: Path, now: str | None = None) -> dict:
    """Close active autopool runs whose linked board task reached a terminal
    state. Returns {"finished": [...], "still_active": n, "skipped": n,
    "skipped_tasks": [{"task_id","run_id","reason"}, ...], "at": stamp}.

    `skipped` counts active runs whose board outcome is unknown; each is
    also listed in `skipped_tasks` with reason "no_board_link" (run has no
    board_task_id) or "board_unreadable" (board task missing / board file
    unreadable). `skipped` is kept for backward compatibility.

    `done` is only written for board statuses accepted/done — i.e. AFTER the
    T-347 staged contour accepted the work, same contract as `finish()`.
    """
    data_dir = Path(data_dir)
    stamp = utc_now() if now is None else now
    runs = load_runs(data_dir)
    statuses = _board_statuses(board_path)
    finished, still, skipped = [], 0, 0
    skipped_tasks = []
    for run in runs.get("runs") or []:
        if run.get("stage") not in ("claimed", "running"):
            continue
        board_id = run.get("board_task_id")
        status = statuses.get(board_id) if board_id else None
        if status in _BOARD_DONE:
            res = finish(data_dir, run["task_id"], "done",
                         note=f"reconcile: board {board_id} = {status}", now=stamp)
            finished.append({"task_id": run["task_id"], "state": "done",
                             "board_task_id": board_id, "board_status": status})
        elif status in _BOARD_BLOCKED:
            res = finish(data_dir, run["task_id"], "blocked",
                         note=f"reconcile: board {board_id} = {status}", now=stamp)
            finished.append({"task_id": run["task_id"], "state": "blocked",
                             "board_task_id": board_id, "board_status": status})
        elif status is None:
            skipped += 1  # board task missing/unreadable — keep run, do not guess
            skipped_tasks.append({
                "task_id": run["task_id"],
                "run_id": run.get("run_id"),
                "reason": "no_board_link" if not board_id else "board_unreadable",
            })
        else:
            still += 1
    return {"finished": finished, "still_active": still, "skipped": skipped,
            "skipped_tasks": skipped_tasks, "at": stamp}
