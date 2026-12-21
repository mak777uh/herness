"""T-351 S3: autopool controller (core/autopool.py + bin/autopool.py +
bin/task_add.py) — eligibility mirror, atomic claim, queue projection,
fail-closed refusals, canonical intake creating queue+board+passport.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import autopool  # noqa: E402
from bin import task_add  # noqa: E402

CASES = []


def check(name, ok):
    CASES.append((name, bool(ok)))


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def fixture_dir(td: Path) -> Path:
    """Minimal data dir: goalmap g-root→g-child, queue with 3 tasks,
    autopool default (2 global slots), one full passport."""
    data = Path(td)
    write_json(data / "goalmap.json", {
        "schema": "herness.goalmap.r1",
        "projects": {"main": {"title": "p", "revisions": [
            {"goal_id": "g-root", "revision": 1, "parent_id": None},
            {"goal_id": "g-child", "revision": 2, "parent_id": "g-root"},
        ]}},
    })
    write_json(data / "taskqueue.json", {
        "schema": "herness.taskqueue.r1", "revision": 1,
        "updated_at": "2026-12-20T00:00:00Z", "updated_by": "agent",
        "tasks": [
            {"id": "tq-1", "goal_id": "g-child", "title": "ready", "state": "queued",
             "worker": None, "note": "", "updated_at": "2026-12-20T00:00:00Z"},
            {"id": "tq-2", "goal_id": "g-child", "title": "no-auto", "state": "queued",
             "worker": None, "note": "", "updated_at": "2026-12-20T00:00:00Z"},
            {"id": "tq-3", "goal_id": "g-child", "title": "running", "state": "running",
             "worker": "lead", "note": "", "updated_at": "2026-12-20T00:00:00Z"},
        ],
    })
    write_json(data / "autopool.json", {
        "schema": "herness.autopool.r1", "revision": 1,
        "updated_at": "2026-12-20T00:00:00Z", "updated_by": "owner",
        "rules": [
            {"id": "ap-1", "target_kind": "goal", "target_id": "g-root",
             "value": "on", "author": "owner", "at": "2026-12-20T00:00:00Z",
             "why": "включить ветку"},
            {"id": "ap-2", "target_kind": "task", "target_id": "tq-2",
             "value": "off", "author": "owner", "at": "2026-12-20T00:01:00Z",
             "why": "эту не надо"},
        ],
        "slots": [
            {"id": "slot-1", "scope": "global", "goal_id": None, "include_self": True},
            {"id": "slot-2", "scope": "subtree", "goal_id": "g-root",
             "include_self": False},
        ],
    })
    write_json(data / "taskpassports.json", {
        "schema": "herness.taskpassport.r1", "revision": 1,
        "updated_at": "2026-12-20T00:00:00Z", "updated_by": "agent",
        "tasks": [{"task_id": "tq-1", "revisions": [{
            "revision": 1, "task_id": "tq-1", "goal_id": "g-child",
            "goal_revision": 2, "board_task_id": "T-900",
            "role": "исследователь", "title": "ready", "summary": "s",
            "why": "w", "context": ["c1", "c2"], "deliverable": "d",
            "done_when": ["k1"], "constraints": ["no net"],
            "evidence_required": ["cmd→rc"],
            "updated_by": "agent", "updated_at": "2026-12-20T00:00:00Z",
            "why_changed": "init"}]}],
    })
    return data


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        data = fixture_dir(Path(td))

        # --- scan: tq-1 eligible for both slots; tq-2 auto-off; tq-3 not queued
        report = autopool.scan(data)
        check("scan slot-1 eligible == [tq-1]",
              report["slot-1"]["eligible"] == ["tq-1"])
        check("scan slot-2 eligible == [tq-1] (strict subtree still covers g-child)",
              report["slot-2"]["eligible"] == ["tq-1"])
        rows = {r["task_id"]: r for r in report["slot-1"]["rows"]}
        check("tq-2 refusal is auto-off", "авто выключено" in (rows["tq-2"]["refusal"] or ""))
        check("tq-3 refusal is state", "состояние очереди" in (rows["tq-3"]["refusal"] or ""))

        # --- manual scope: only assigned tasks
        ap = json.loads((data / "autopool.json").read_text(encoding="utf-8"))
        ap["slots"][1]["scope"] = "manual"
        ap["slots"][1]["goal_id"] = None
        write_json(data / "autopool.json", ap)
        report = autopool.scan(data)
        check("manual slot-2 sees nothing without assignment",
              report["slot-2"]["eligible"] == [])
        write_json(data / "assignments.json", {
            "schema": "herness.assignments.r1", "revision": 1,
            "updated_at": "2026-12-20T00:00:00Z", "updated_by": "owner",
            "assignments": [{
                "id": "as-1", "scope_kind": "task", "root_goal_id": "g-child",
                "task_id": "tq-1", "include_self": True, "agent": "slot-2",
                "state": "active", "created_by": "owner",
                "created_at": "2026-12-20T00:00:00Z",
                "updated_at": "2026-12-20T00:00:00Z", "revision": 1}]})
        report = autopool.scan(data)
        check("manual slot-2 takes assigned tq-1", report["slot-2"]["eligible"] == ["tq-1"])
        check("global slot-1 still takes tq-1", report["slot-1"]["eligible"] == ["tq-1"])
        # paused assignment does not grant
        af = json.loads((data / "assignments.json").read_text(encoding="utf-8"))
        af["assignments"][0]["state"] = "paused"
        write_json(data / "assignments.json", af)
        report = autopool.scan(data)
        check("paused assignment grants nothing", report["slot-2"]["eligible"] == [])
        (data / "assignments.json").unlink()

        # --- restore slots, claim flow
        ap = json.loads((data / "autopool.json").read_text(encoding="utf-8"))
        ap["slots"][1]["scope"] = "subtree"
        ap["slots"][1]["goal_id"] = "g-root"
        ap["slots"][1]["include_self"] = False
        write_json(data / "autopool.json", ap)

        res = autopool.claim(data, "slot-1", lease_ttl=600,
                             now="2026-12-20T10:00:00Z")
        check("claim slot-1 -> tq-1", res.get("claimed") and res["run"]["task_id"] == "tq-1")
        queue = json.loads((data / "taskqueue.json").read_text(encoding="utf-8"))
        t1 = next(t for t in queue["tasks"] if t["id"] == "tq-1")
        check("queue projection running+worker", t1["state"] == "running" and t1["worker"] == "slot-1")
        runs = json.loads((data / "autopool-run.json").read_text(encoding="utf-8"))
        check("run record written", runs["runs"][0]["board_task_id"] == "T-900")
        check("lease_until set", runs["runs"][0]["lease_until"] == "2026-12-20T10:10:00Z")

        # second claim same slot refused (busy)
        try:
            autopool.claim(data, "slot-1", now="2026-12-20T10:01:00Z")
            check("busy slot refused", False)
        except autopool.AutopoolError:
            check("busy slot refused", True)

        # other slot cannot take the same task (no other eligible anyway)
        res2 = autopool.claim(data, "slot-2", now="2026-12-20T10:01:00Z")
        check("slot-2 finds nothing (tq-1 claimed, tq-2 off, tq-3 running)",
              not res2.get("claimed"))

        # explicit task claim of non-eligible refused
        try:
            autopool.claim(data, "slot-2", task_id="tq-2",
                           now="2026-12-20T10:01:00Z")
            check("explicit non-eligible claim refused", False)
        except autopool.AutopoolError:
            check("explicit non-eligible claim refused", True)

        # finish -> done
        fin = autopool.finish(data, "tq-1", "done", note="accepted by lead",
                              now="2026-12-20T11:00:00Z")
        check("finish done", fin["state"] == "done")
        queue = json.loads((data / "taskqueue.json").read_text(encoding="utf-8"))
        t1 = next(t for t in queue["tasks"] if t["id"] == "tq-1")
        check("queue done + worker cleared", t1["state"] == "done" and t1["worker"] is None)
        st = autopool.status(data)
        check("status shows finished run", st["runs"][0]["stage"] == "finished")

        # emit_claim_events writes executor outbox rows
        repo = Path(td) / "repo"
        (repo / "lab" / "tasks").mkdir(parents=True)
        n = autopool.emit_claim_events(
            data, repo,
            [{"claimed": True, "run": {"task_id": "tq-9", "slot_id": "slot-2",
                                      "board_task_id": "T-901", "lease_until": "x"}},
             {"claimed": False, "reason": "no"}],
            now="2026-12-20T12:00:00Z")
        check("emit writes 1 outbox event", n == 1)
        rows = [json.loads(l) for l in
                (repo / "lab" / "tasks" / "executor-autodispatch.jsonl")
                .read_text(encoding="utf-8").splitlines() if l.strip()]
        check("outbox event carries board link",
              rows[0]["event"] == "autopool_claimed" and rows[0]["board_task_id"] == "T-901")

        # finish without active run refused
        try:
            autopool.finish(data, "tq-2", "done")
            check("finish w/o run refused", False)
        except autopool.AutopoolError:
            check("finish w/o run refused", True)

    # --- task_add integration (temp data + temp board)
    with tempfile.TemporaryDirectory() as td2:
        root = Path(td2)
        data = root / "data"
        data.mkdir()
        write_json(data / "goalmap.json", {
            "schema": "herness.goalmap.r1",
            "projects": {"main": {"title": "p", "revisions": [
                {"goal_id": "g-ui", "revision": 3, "parent_id": None}]}},
        })
        board_path = root / "board.json"
        write_json(board_path, {"schema": "herness.tasks.v1",
                                "updated_at": "2026-12-20T00:00:00Z", "tasks": []})
        # task_add.main uses ROOT-relative default board; call with explicit args
        rc = task_add.main([
            "--data", str(data), "--board", str(board_path),
            "--goal", "g-ui", "--title", "integ task", "--id", "tq-777",
            "--ui-impact", "no", "--ui-note", "backend only",
            "--agent-impact", "no", "--agent-note", "no agent surface",
            "--auto", "on", "--why", "test intake",
        ])
        check("task_add rc=0", rc == 0)
        queue = json.loads((data / "taskqueue.json").read_text(encoding="utf-8"))
        t = next((x for x in queue["tasks"] if x["id"] == "tq-777"), None)
        check("queue task created", t is not None and t["state"] == "queued")
        from core.task_protocol import TaskBoard
        board = TaskBoard.load(board_path)
        bt = next((x for x in board.tasks if x.id.startswith("T-")), None)
        check("board draft created", bt is not None and bt.status == "open")
        pp = json.loads((data / "taskpassports.json").read_text(encoding="utf-8"))
        prec = pp["tasks"][0]["revisions"][0]
        check("passport links board+goal rev",
              prec["board_task_id"] == bt.id and prec["goal_revision"] == 3)
        check("passport skeleton incomplete (summary empty)", prec["summary"] == "")
        ap = json.loads((data / "autopool.json").read_text(encoding="utf-8"))
        check("auto rule appended",
              any(r["target_id"] == "tq-777" and r["value"] == "on" for r in ap["rules"]))
        # passport readiness via autopool.evaluate: auto on but passport
        # incomplete → not eligible (fail-closed)
        gm = json.loads((data / "goalmap.json").read_text(encoding="utf-8"))
        view = autopool.goal_view(gm, "main")
        res = autopool.evaluate(t, view, ap, pp,
                                {"id": "slot-1", "scope": "global"})
        check("skeleton passport → not eligible", not res["eligible"])

    # --- reconcile: board terminal status closes active autopool runs
    with tempfile.TemporaryDirectory() as td3:
        root = Path(td3)
        data = root / "data"
        data.mkdir()
        write_json(data / "taskqueue.json", {
            "revision": 1,
            "tasks": [
                {"id": "tq-r1", "title": "rec accepted", "state": "queued",
                 "priority": 1, "created_at": "2026-12-20T00:00:00Z",
                 "worker": None, "board_task_id": "T-950"},
                {"id": "tq-r2", "title": "rec rejected", "state": "queued",
                 "priority": 1, "created_at": "2026-12-20T00:00:00Z",
                 "worker": None, "board_task_id": "T-951"},
                {"id": "tq-r3", "title": "rec in-flight", "state": "queued",
                 "priority": 1, "created_at": "2026-12-20T00:00:00Z",
                 "worker": None, "board_task_id": "T-952"},
                {"id": "tq-r4", "title": "rec no-board", "state": "queued",
                 "priority": 1, "created_at": "2026-12-20T00:00:00Z",
                 "worker": None, "board_task_id": None},
            ],
        })
        write_json(data / "autopool.json", {
            "revision": 1, "slots": [{"id": "slot-1", "scope": "global",
                                      "enabled": True}],
            "rules": [], "scope": {"id": "global", "kind": "global"},
        })
        write_json(data / "taskpassports.json", {"schema": "herness.taskpassports.r1",
                                                 "tasks": []})
        gm = write_json(data / "goalmap.json", {
            "schema": "herness.goalmap.r1",
            "projects": {"main": {"title": "p", "revisions": []}},
        })
        board_path = root / "board.json"
        write_json(board_path, {"schema": "herness.tasks.v1",
                                "updated_at": "2026-12-20T00:00:00Z",
                                "tasks": [
                                    {"id": "T-950", "title": "a", "status": "accepted",
                                     "priority": 1, "created_at": "2026-12-20T00:00:00Z"},
                                    {"id": "T-951", "title": "b", "status": "rejected",
                                     "priority": 1, "created_at": "2026-12-20T00:00:00Z"},
                                    {"id": "T-952", "title": "c", "status": "running",
                                     "priority": 1, "created_at": "2026-12-20T00:00:00Z"},
                                ]})
        # claim all four explicitly (bypass eligibility for reconcile test)
        now = "2026-12-20T10:00:00Z"
        for tid in ("tq-r1", "tq-r2", "tq-r3", "tq-r4"):
            try:
                res = autopool.claim(data, "slot-1", task_id=tid, now=now)
                claimed = bool(res.get("claimed"))
            except autopool.AutopoolError:
                claimed = False
            if not claimed:
                # ineligible — inject run record directly to test reconcile only
                runs = autopool.load_runs(data)
                runs["runs"].append({
                    "run_id": f"run-{tid}", "task_id": tid, "slot_id": "slot-1",
                    "stage": "claimed", "claimed_at": now,
                    "lease_until": "2026-12-21T10:00:00Z",
                    "board_task_id": next(t["board_task_id"] for t in
                                          json.loads((data / "taskqueue.json")
                                                     .read_text(encoding="utf-8"))["tasks"]
                                          if t["id"] == tid),
                })
                autopool.atomic_write_json(
                    data / "autopool-run.json", runs)
                q = json.loads((data / "taskqueue.json").read_text(encoding="utf-8"))
                for t in q["tasks"]:
                    if t["id"] == tid:
                        t["state"] = "running"; t["worker"] = "slot-1"
                write_json(data / "taskqueue.json", q)
        rec = autopool.reconcile(data, board_path, now="2026-12-20T12:00:00Z")
        states = {r["task_id"]: r["state"] for r in rec["finished"]}
        check("reconcile accepted→done", states.get("tq-r1") == "done")
        check("reconcile rejected→blocked", states.get("tq-r2") == "blocked")
        check("reconcile running→still active",
              "tq-r3" not in states and rec["still_active"] >= 1)
        check("reconcile no-board→skipped",
              "tq-r4" not in states and rec["skipped"] >= 1)
        check("reconcile skipped_tasks lists no-board run",
              any(s.get("task_id") == "tq-r4"
                  and s.get("reason") == "no_board_link"
                  and s.get("run_id")
                  for s in rec.get("skipped_tasks") or []))
        queue = json.loads((data / "taskqueue.json").read_text(encoding="utf-8"))
        qmap = {t["id"]: t for t in queue["tasks"]}
        check("reconcile queue states",
              qmap["tq-r1"]["state"] == "done" and qmap["tq-r2"]["state"] == "blocked"
              and qmap["tq-r3"]["state"] == "running")

    # --- expired lease: слот и задача освобождаются, run→expired (audit c7d04103)
    with tempfile.TemporaryDirectory() as td3:
        data = fixture_dir(Path(td3))
        res = autopool.claim(data, "slot-1", lease_ttl=600,
                             now="2026-12-20T10:00:00Z")
        check("pre: claim ok", res.get("claimed"))
        # lease истёк (10:10) → следующий claim в 10:11 должен пройти sweep
        res2 = autopool.claim(data, "slot-1", lease_ttl=600,
                              now="2026-12-20T10:11:00Z")
        check("expired lease frees slot+task, re-claim ok", res2.get("claimed"))
        runs = autopool.load_runs(data)
        stages = sorted(r["stage"] for r in runs["runs"])
        check("old run expired, new run claimed", stages == ["claimed", "expired"])
        queue = json.loads((data / "taskqueue.json").read_text(encoding="utf-8"))
        t1 = next(t for t in queue["tasks"] if t["id"] == "tq-1")
        check("queue re-running after re-claim",
              t1["state"] == "running" and t1["worker"] == "slot-1")

        # slot_busy: живой lease блокирует, протухший — нет
        runs2 = {"runs": [{"slot_id": "slot-2", "stage": "running",
                           "lease_until": "2026-12-20T10:05:00Z"}]}
        check("slot_busy live lease", autopool.slot_busy(runs2, "slot-2",
              now="2026-12-20T10:04:00Z"))
        check("slot_busy expired lease free", not autopool.slot_busy(
              runs2, "slot-2", now="2026-12-20T10:06:00Z"))
        runs3 = {"runs": [{"slot_id": "slot-2", "stage": "running"}]}
        check("slot_busy no-lease fail-closed", autopool.slot_busy(
              runs3, "slot-2", now="2026-12-20T10:06:00Z"))

        # outbox rotation: файл > MAX → хвост сохраняется
        repo = Path(td3) / "repo2"
        (repo / "lab" / "tasks").mkdir(parents=True)
        ob = repo / "lab" / "tasks" / "executor-autodispatch.jsonl"
        ob.write_bytes(b'{"old":true}\n' + b"x" * (autopool.OUTBOX_MAX_BYTES))
        n = autopool.append_jsonl_rotated(ob, [{"event": "new"}])
        tail = ob.read_text(encoding="utf-8")
        check("rotation appends", n == 1 and '"event": "new"' in tail)
        check("rotation keeps bounded tail",
              len(tail.encode("utf-8")) < autopool.OUTBOX_MAX_BYTES)

        # queue revision mismatch → retry, затем успех (flaky load_json)
        data4 = fixture_dir(Path(td3) / "d4")
        orig_load = autopool.load_json
        calls = {"n": 0}
        def flaky(path):
            out = orig_load(path)
            if Path(path).name == "taskqueue.json":
                calls["n"] += 1
                if calls["n"] == 2 and isinstance(out, dict):
                    out["revision"] = int(out.get("revision") or 0) + 50
            return out
        autopool.load_json = flaky
        try:
            res3 = autopool.claim(data4, "slot-1", now="2026-12-20T10:00:00Z")
        finally:
            autopool.load_json = orig_load
        check("revision mismatch retried, claim ok", res3.get("claimed"))

    failed = [n for n, ok in CASES if not ok]
    for name, ok in CASES:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{len(CASES) - len(failed)}/{len(CASES)} OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
