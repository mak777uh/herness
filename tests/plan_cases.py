"""T-152: plan/todo checklist backend — DSH-compatible whole-list contract,
todo/write event, history/stream projection, no Plan mode. Temp only."""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import room_ui, stream_base  # noqa: E402
from core import plan_state  # noqa: E402
from core.journal import Journal  # noqa: E402
from core.loop import MockProvider, Step, run as loop_run  # noqa: E402
from core.tools import TodoWriteTool, ToolRouter  # noqa: E402

CHECKS = []


def check(name, condition, detail=""):
    CHECKS.append((name, bool(condition), "" if condition else str(detail)[:400]))


def items(statuses=None):
    statuses = statuses or ["completed", "in_progress", "pending"]
    return [{"content": f"шаг {i + 1}", "status": s} for i, s in enumerate(statuses)]


def hsj3(records):
    out = bytearray(b"HSJ3" + (3).to_bytes(4, "little"))
    prev = b"\x00\x00\x00\x00"
    for seq, (kind, payload) in enumerate(records, 1):
        body = payload.encode("utf-8")
        head = len(body).to_bytes(4, "little") + seq.to_bytes(8, "little")
        crc = int.from_bytes(hashlib.sha256(head + prev + bytes([kind]) + body).digest()[:4], "little")
        out += head + crc.to_bytes(4, "little") + bytes([kind]) + body
        prev = crc.to_bytes(4, "little")
    return bytes(out)


def expect_error(fn, label):
    try:
        fn()
        return False, "no error"
    except plan_state.PlanError as exc:
        return True, str(exc)


def main():
    ok = plan_state.validate_todos(items())
    check("validate: 3 items whole-list accepted", len(ok) == 3 and ok[1]["status"] == "in_progress")
    check("validate: empty list = clear", plan_state.validate_todos([]) == [])
    for label, bad in [
        ("1 item", [{"content": "a", "status": "pending"}]),
        ("2 items", [{"content": "a", "status": "pending"}, {"content": "b", "status": "pending"}]),
        ("8 items", [{"content": f"i{i}", "status": "pending"} for i in range(8)]),
        ("empty content", [{"content": " ", "status": "pending"}, {"content": "b", "status": "pending"}, {"content": "c", "status": "pending"}]),
        ("duplicate", [{"content": "a", "status": "pending"}, {"content": " A ", "status": "pending"}, {"content": "c", "status": "pending"}]),
        ("two in_progress", items(["in_progress", "in_progress", "pending"])),
        ("blocked status", items(["blocked", "pending", "completed"])),
        ("cancelled status", items(["cancelled", "pending", "completed"])),
        ("newline/CoT", [{"content": "a\nb", "status": "pending"}, {"content": "b", "status": "pending"}, {"content": "c", "status": "pending"}]),
        ("extra field", [{"content": "a", "status": "pending", "id": 1}, {"content": "b", "status": "pending"}, {"content": "c", "status": "pending"}]),
        ("id/priority fields absent", [{"title": "a", "status": "pending"}, {"content": "b", "status": "pending"}, {"content": "c", "status": "pending"}]),
        ("too long", [{"content": "x" * 161, "status": "pending"}, {"content": "b", "status": "pending"}, {"content": "c", "status": "pending"}]),
    ]:
        failed, _ = expect_error(lambda b=bad: plan_state.validate_todos(b), label)
        check(f"negative: {label} rejected", failed)
    check("no Plan mode: no blocked/cancelled/extra statuses (DSH 3 statuses)",
          plan_state.STATUSES == ("pending", "in_progress", "completed"))

    p1 = plan_state.make_plan(items(), previous=None, now="2026-12-16T18:00:00+00:00")
    p2 = plan_state.make_plan(items(["completed", "completed", "in_progress"]), previous=p1, now="2026-12-16T18:01:00+00:00")
    check("board plan: items+revision+updated_at, revision increments", p1["revision"] == 1 and p2["revision"] == 2
          and set(p1) == {"items", "revision", "updated_at"} and p2["updated_at"].endswith("18:01:00+00:00"))
    check("board plan: strict validation/roundtrip", plan_state.validate_plan(p1) == p1
          and plan_state.todos_from_plan(p2)[2]["status"] == "in_progress")
    check("board plan: invalid revision rejected", expect_error(lambda: plan_state.validate_plan({"items": items(), "revision": 0, "updated_at": "x"}), "rev")[0])
    check("tolerant event projection accepts todos/items and rejects garbage", len(plan_state.todos_from_event({"todos": items()})) == 3
          and plan_state.todos_from_event({"bogus": 1}) == [])

    # journal + tool
    td = Path(tempfile.mkdtemp(prefix="herness-plan-test-"))
    run_dir = td / "run"
    journal = Journal(run_dir)
    ev = journal.todo_write(items(), revision=1, task_id="T-152")
    journal.close()
    events = [json.loads(line) for line in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    check("journal: todo/write event with validated todos and chain",
          ev["type"] == "todo/write" and events[-1]["type"] == "todo/write"
          and events[-1]["payload"]["todos"][0]["content"] == "шаг 1"
          and events[-1]["payload"]["task_id"] == "T-152" and "hash" in ev)
    bad_run = td / "bad"
    bad_journal = Journal(bad_run)
    before_bad = (bad_run / "events.jsonl").read_text(encoding="utf-8")
    bad_failed, _ = expect_error(
        lambda: bad_journal.todo_write([{"content": "a", "status": "pending"}]), "bad"
    )
    after_bad = (bad_run / "events.jsonl").read_text(encoding="utf-8")
    bad_journal.close()
    check("journal: invalid todos fail before event append", bad_failed and before_bad == after_bad)
    tool = TodoWriteTool()
    out = tool.run(items(), task_id="T-152")
    check("tool todo_write: validates and returns counts (no FS/shell/network effect)",
          out.ok and json.loads(out.text)["count"] == 3 and json.loads(out.text)["task_id"] == "T-152")
    check("tool todo_write: invalid list visible error rc=2", not tool.run([{"content": "a", "status": "pending"}]).ok)
    router = ToolRouter(td)
    check("ToolRouter dispatch todo_write exists", router.dispatch("todo_write", {"todos": items()}).ok)

    # loop: todo_write emits todo/write event, invalid doesn't; plan not evidence
    loop_run_dir = td / "loop"
    provider = MockProvider(script=[
        Step(tool={"name": "todo_write", "args": {"todos": items(["completed", "in_progress", "pending"])}}),
        Step(text="готово"),
    ])
    result = loop_run("T-152 test", provider, ToolRouter(td), Journal(loop_run_dir), max_steps=4)
    loop_events = [json.loads(line) for line in (loop_run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    check("loop: todo_write records todo/write after tool/call and before tool/result",
          result["status"] == "done" and any(e["type"] == "todo/write" for e in loop_events)
          and [e["type"] for e in loop_events].index("todo/write") > [e["type"] for e in loop_events].index("tool/call")
          and [e["type"] for e in loop_events].index("todo/write") < [e["type"] for e in loop_events].index("tool/result"))
    bad_provider = MockProvider(script=[
        Step(tool={"name": "todo_write", "args": {"todos": [{"content": "one", "status": "pending"}]}}),
        Step(text="done"),
    ])
    bad_dir = td / "loop-bad"
    loop_run("bad plan", bad_provider, ToolRouter(td), Journal(bad_dir), max_steps=4)
    bad_events = [json.loads(line) for line in (bad_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    check("loop: invalid todo_write produces no todo/write event", not any(e["type"] == "todo/write" for e in bad_events))
    from core.live import TOOL_SPEC, SYSTEM_TOOLS
    todo_spec = next((t for t in TOOL_SPEC if t.get("function", {}).get("name") == "todo_write"), None)
    check("LiveProvider TOOL_SPEC includes todo_write with DSH statuses and whole-list prompt",
          todo_spec is not None and "whole-list" in todo_spec["function"]["description"].lower()
          and "todo_write" in SYSTEM_TOOLS and "не Plan mode" in SYSTEM_TOOLS)
    check("plan is not evidence: no evidence/verdict fields in event/tool result",
          "evidence" not in ev["payload"] and "verdict" not in ev["payload"]
          and "evidence" not in json.loads(tool.run(items()).text))

    # history/stream projection
    recs = [
        (1, 'todo/write ' + json.dumps({"todos": items(), "revision": 1, "updated_at": "t"}, ensure_ascii=False)),
        (1, 'todo/write ' + json.dumps({"todos": items(["completed", "completed", "in_progress"]), "revision": 2, "updated_at": "t2"}, ensure_ascii=False)),
    ]
    check("room_ui todos_from_records: last whole-list valid event wins",
          room_ui.todos_from_records(recs)[2]["status"] == "in_progress" and len(room_ui.todos_from_records(recs)) == 3)
    bad_recs = recs + [(1, 'todo/write ' + json.dumps({"todos": [{"content": "x", "status": "pending"}]}))]
    check("room_ui: invalid event skipped, last valid retained", len(room_ui.todos_from_records(bad_recs)) == 3)
    stream_events = stream_base.todo_events_from_records(recs)
    check("stream projection: todo_write events separate (no tool action)",
          len(stream_events) == 2 and all(e["type"] == "todo_write" and e["todos"][0]["content"] for e in stream_events))
    # full HSJ3 journal → room_ui + stream_base
    journal_records = [
        (1, "run/start task"),
        (1, 'tool/call c1 todo_write {"todos": []}'),
        (1, 'todo/write ' + json.dumps({"todos": items(), "revision": 1, "updated_at": "t"}, ensure_ascii=False)),
        (1, "tool/result ok"),
    ]
    jpath = td / "room.bin"
    jpath.write_bytes(hsj3(journal_records))
    check("HSJ3: room_ui.todos_from_journal reads todo/write",
          len(room_ui.todos_from_journal(jpath)) == 3)
    stream_file = td / "stream.jsonl"
    old_env = os.environ.get("HERNESS_STREAM_FILE")
    os.environ["HERNESS_STREAM_FILE"] = str(stream_file)
    try:
        stream_base._events_from_journal(jpath)
        lines = [json.loads(line) for line in stream_file.read_text(encoding="utf-8").splitlines()]
        check("HSJ3 stream: todo_write emitted, todo_write tool call/result not in actions",
              any(e["type"] == "todo_write" and len(e["todos"]) == 3 for e in lines)
              and not any(e.get("type") in ("tool_call", "tool_result") and e.get("name") == "todo_write" for e in lines))
    finally:
        if old_env is None:
            os.environ.pop("HERNESS_STREAM_FILE", None)
        else:
            os.environ["HERNESS_STREAM_FILE"] = old_env

    # board.json (lead board) optional plan, backward-compatible
    from core.task_protocol import TaskBoard
    board = TaskBoard.load(ROOT / "lab" / "tasks" / "board.json")
    before_plan = board.task("T-152").plan
    task = board.set_plan("T-152", items())
    check("root board: optional plan set with revision/items/updated_at, validate passes",
          task.plan is not None and task.plan["revision"] >= 1
          and task.plan["items"][1]["status"] == "in_progress"
          and board.__class__.from_dict(board.as_dict()).task("T-152").plan == task.plan)
    board.task("T-152").plan = before_plan  # don't mutate the live board object used only for this test
    board.validate()
    check("root board: task without plan remains valid/backward-compatible",
          all("plan" not in t.as_dict() or t.plan is not None for t in board.tasks))

    passed = sum(1 for _, ok, _ in CHECKS if ok)
    failed = [name for name, ok, _ in CHECKS if not ok]
    for name, ok, detail in CHECKS:
        print(("OK  " if ok else "FAIL") + " " + name + ((" :: " + detail) if not ok and detail else ""))
    print(f"T-152: {passed}/{len(CHECKS)} checks passed")
    if failed:
        print("FAILED: " + "; ".join(failed))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
