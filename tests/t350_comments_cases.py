"""T-350 / D-139: append-only task comments + executor context pack."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_comments import (  # noqa: E402
    TaskComment, TaskCommentsError, TaskCommentsStore, build_context_pack,
)
from core.task_loop import LoopPaths, SubprocessExecutor, run_loop  # noqa: E402
from core.task_protocol import Task, TaskBoard  # noqa: E402

CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


def task(tid: str) -> Task:
    return Task(
        id=tid, title="T-350 comment fixture", kind="build", goal="D-139", acceptance="fixture",
        impact=5, cost="S", tie=0, created_at="2026-12-15T20:00:00Z", ui_impact="no", ui_note="fixture",
    )


def fail(fn) -> bool:
    try:
        fn()
    except TaskCommentsError:
        return True
    return False


with tempfile.TemporaryDirectory(prefix="t350-") as td:
    base = Path(td)
    comments_path = base / "taskcomments.json"
    store = TaskCommentsStore.load(comments_path)
    check("missing comments file is honest empty store", store.tasks == [] and store.revision == 0)
    c1 = store.append("T-001", "owner", "Сделай сначала UI-ленту", source="typed",
                      at="2026-12-19T00:10:00Z", comment_id="tc-1")
    store.save(comments_path)
    loaded = TaskCommentsStore.load(comments_path)
    check("append owner typed persists schema/revision/text/source",
          loaded.schema == "herness.taskcomments.r1" and loaded.revision == 1
          and loaded.comments_for("T-001")[0].as_dict() == c1.as_dict())
    c2 = loaded.append("T-001", "agent", "Принял, проверяю", source="voice",
                       at="2026-12-19T00:11:00Z", comment_id="tc-2")
    loaded.save(comments_path)
    loaded = TaskCommentsStore.load(comments_path)
    check("append stays chronological and preserves old comment",
          [c.id for c in loaded.comments_for("T-001")] == ["tc-1", "tc-2"]
          and loaded.comments_for("T-001")[1].source == "voice" and loaded.revision == 2)

    # strict / fail-closed checks
    check("unknown top-level field rejected",
          fail(lambda: TaskCommentsStore.from_dict({**loaded.as_dict(), "extra": 1})))
    check("empty text rejected", fail(lambda: loaded.append("T-001", "owner", "  ")))
    check("bad source rejected", fail(lambda: loaded.append("T-001", "owner", "x", source="audio")))
    check("bad author rejected", fail(lambda: loaded.append("T-001", "unknown", "x")))
    check("unknown task rejected when known set provided",
          fail(lambda: loaded.append("T-999", "owner", "x", known_task_ids={"T-001"})))
    check("out-of-order timestamp rejected",
          fail(lambda: loaded.append("T-001", "owner", "x", at="2026-12-19T00:01:00Z")))
    check("duplicate comment id rejected",
          fail(lambda: loaded.append("T-001", "owner", "x", comment_id="tc-1")))
    mutated = TaskCommentsStore.load(comments_path)
    mutated.tasks[0].comments[0].text = "EDITED"
    check("save refuses to rewrite old comment (append-only guard)",
          fail(lambda: mutated.save(comments_path)))
    try:
        bad = json.loads(comments_path.read_text(encoding="utf-8"))
        bad["tasks"][0]["comments"][0]["text"] = "EDITED"
        attempt = TaskCommentsStore.from_dict(bad)
        attempt.save(comments_path)
        edited_ok = False
    except TaskCommentsError:
        edited_ok = True
    check("strict append-only blocks modified existing file", edited_ok)

    # CLI contract + unknown task honest error (with board)
    board_path = base / "board.json"
    TaskBoard(tasks=[task("T-001"), task("T-002")]).save(board_path)
    add = [sys.executable, str(ROOT / "bin" / "task_comments.py"), "add", str(comments_path),
           "T-002", "--author", "owner", "--text", "Комментарий из CLI", "--source", "voice",
           "--board", str(board_path), "--at", "2026-12-19T00:12:00Z"]
    p = subprocess.run(add, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    check("CLI add known task voice rc0", p.returncode == 0 and TaskCommentsStore.load(comments_path).comments_for("T-002")[-1].source == "voice")
    before = comments_path.read_bytes()
    p = subprocess.run([sys.executable, str(ROOT / "bin" / "task_comments.py"), "add", str(comments_path),
                        "T-999", "--author", "owner", "--text", "x", "--board", str(board_path)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    check("CLI unknown task fails honestly and does not write file",
          p.returncode != 0 and "неизвестный task_id" in (p.stderr or "") and comments_path.read_bytes() == before)
    p = subprocess.run([sys.executable, str(ROOT / "bin" / "task_comments.py"), "validate", str(comments_path)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    check("CLI validate rc0", p.returncode == 0 and "OK: taskcomments" in (p.stdout or ""))

    # executor context pack: ALL task fields + ALL comments (owner/agent order) + conflict policy
    task_dict = json.loads(json.dumps(TaskBoard.load(board_path).task("T-001").as_dict(), ensure_ascii=False))
    comments = TaskCommentsStore.load(comments_path).comments_for("T-001")
    pack = build_context_pack(task_dict, comments)
    check("context pack includes every task field",
          set(task_dict) == set(pack["task"]) and pack["task"] == task_dict)
    check("context pack includes all comments in order + latest/policy/conflict notice",
          [c["id"] for c in pack["comments"]] == ["tc-1", "tc-2"]
          and pack["latest_comment"]["id"] == "tc-2"
          and "приоритет" in pack["comment_policy"]
          and "конфликт" in pack["conflict_notice"])

    board_path2 = base / "loop-board.json"
    TaskBoard(tasks=[task("T-001")]).save(board_path2)
    captured = {}

    def executor(context):
        captured.update(context)
        return {"verdict": "PASS", "evidence": [{"kind": "command", "ref": "fake", "rc": 0}],
                "limitations": "fake executor for context pack test"}

    report = run_loop(LoopPaths(board=board_path2, questions=base / "q.jsonl",
                                attempts=base / "a.jsonl", stuck=base / "s.jsonl",
                                out_dir=base, lock=base / "loop.lock", comments=comments_path),
                      "lead", executor, max_tasks=1, max_attempts=1)
    check("run_loop passes comments/context pack to executor and finishes",
          report.finished and captured.get("comments") and
          captured["context_pack"]["task"]["id"] == "T-001" and
          [c["id"] for c in captured["comments"]] == ["tc-1", "tc-2"])

    # SubprocessExecutor contract: comments + full context available in env.
    sub_code = (
        "import json,os,pathlib;"
        "assert 'HERNESS_TASK_COMMENTS_JSON' in os.environ;"
        "assert 'HERNESS_CONTEXT_PACK_JSON' in os.environ;"
        "assert json.loads(os.environ['HERNESS_TASK_COMMENTS_JSON'])[0]['id'] == 'tc-1';"
        "pathlib.Path(os.environ['HERNESS_RESULT_JSON']).write_text(json.dumps("
        "{'verdict':'PASS','evidence':[{'kind':'command','ref':'fake','rc':0}],"
        "'limitations':'subprocess env fixture'}), encoding='utf-8')"
    )
    sub = SubprocessExecutor([sys.executable, "-c", sub_code], workdir=base, timeout=30)
    sub_context = {"task": task_dict, "comments": pack["comments"], "context_pack": pack,
                   "owner": "lead", "attempt": 1, "max_attempts": 1}
    result = sub(sub_context)
    check("SubprocessExecutor exposes comments/context in env", result.get("verdict") == "PASS")

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-350 task comments: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
