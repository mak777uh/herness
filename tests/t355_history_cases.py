"""T-355 / D-142: unified goal/task history, receipts, migration, unread-first context + ack gate."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_comments import TaskCommentsStore  # noqa: E402
from core.task_history import (  # noqa: E402
    TaskHistoryError, TaskHistoryStore, build_context_pack, migrate_legacy_comments,
)
from core.task_loop import LoopPaths, SubprocessExecutor, run_loop  # noqa: E402
from core.task_protocol import Task, TaskBoard  # noqa: E402
from core.inbox_history import bridge_inbox_decisions  # noqa: E402

CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


def task(tid: str = "T-001") -> Task:
    return Task(
        id=tid, title="T-355 history fixture", kind="build", goal="D-142", acceptance="fixture",
        impact=5, cost="S", tie=0, created_at="2026-12-18T21:00:00Z",
        ui_impact="no", ui_note="fixture",
    )


def fail(fn) -> bool:
    try:
        fn()
    except (TaskHistoryError, ValueError):
        return True
    return False


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


with tempfile.TemporaryDirectory(prefix="t355-") as td:
    base = Path(td)
    hpath = base / "taskhistory.json"
    h = TaskHistoryStore.empty()
    # Unexecuted high-level goal comment (no task required).
    g_comment = h.append_comment("g-high", "owner", "Начни с истории цели, не только задач.", at="2026-12-19T03:20:00Z", entry_id="he-goal-1")
    h.append_action("g-high", "agent", "Взял цель в работу: шаг 1", at="2026-12-19T03:21:00Z", entry_id="he-act-1")
    h.append_revision("g-high", "owner", "Уточнена формулировка цели", at="2026-12-19T03:22:00Z", entry_id="he-rev-1")
    h.append_link("g-high", "agent", "Ссылка на доказательство", ref="lab/reports/x.md", at="2026-12-19T03:23:00Z", entry_id="he-link-1")
    h.append_evidence("g-high", "agent", "Проверено", ref="tests/x.log", at="2026-12-19T03:24:00Z", entry_id="he-ev-1")
    h.save(hpath)
    h = TaskHistoryStore.load(hpath)
    check("timeline stores all kinds on a high-level goal",
          [e.kind for e in h.entries_for("g-high")] == ["comment", "action", "revision", "link", "evidence"]
          and len(h.entries_for("g-high")) == 5)
    tcomment = h.append_comment("tq-1", "agent", "Задача принята", at="2026-12-19T03:25:00Z", entry_id="he-task-1")
    h.append_comment("T-001", "owner", "Сначала обнови план", at="2026-12-19T03:26:00Z", entry_id="he-task-2")
    h.save(hpath)
    h = TaskHistoryStore.load(hpath)
    check("legacy tq-* keys and board task ids are separate timelines",
          len(h.entries_for("tq-1")) == 1 and len(h.entries_for("T-001")) == 1
          and h.entries_for("tq-1")[0].id == "he-task-1")

    # Strict validation / authors / sources.
    check("empty/unknown kind rejected", fail(lambda: h.append_entry("g-high", "wat", "owner", "x")))
    check("unknown author rejected", fail(lambda: h.append_entry("g-high", "action", "stranger", "x")))
    check("source only allowed for comments", fail(lambda: h.append_entry("g-high", "action", "owner", "x", source="voice")))
    check("unknown object rejected when known ids supplied",
          fail(lambda: h.append_comment("g-missing", "owner", "x", known_object_ids={"g-high", "tq-1"})))
    h.append_comment("tq-legacy", "owner", "Голосом", source="voice",
                     at="2026-12-19T03:27:00Z", entry_id="he-voice-1")
    h.validate()
    check("legacy source=voice remains readable",
          h.entries_for("tq-legacy")[0].source == "voice")
    bad = h.as_dict(); bad["entries"][0]["extra"] = 1
    check("unknown fields fail closed", fail(lambda: TaskHistoryStore.from_dict(bad)))
    dup = h.as_dict(); dup["entries"].append(dup["entries"][0])
    check("duplicate entry ids rejected", fail(lambda: TaskHistoryStore.from_dict(dup)))

    # Receipts: per-reader idempotent, owner vs agent direction.
    check("owner own comment is not unread for owner",
          "he-goal-1" not in [e.id for e in h.unread_comments("g-high", "owner")])
    check("new owner comment is unread for a named executor",
          "he-task-2" in [e.id for e in h.unread_comments("T-001", "herness-dev")])
    r1 = h.append_receipt("he-task-2", "herness-dev", at="2026-12-19T03:28:00Z")
    r2 = h.append_receipt("he-task-2", "herness-dev", at="2026-12-19T03:29:00Z")
    check("receipt is idempotent per reader and clears only that reader",
          r1 == r2 and h.unread_comments("T-001", "herness-dev") == []
          and len(h.unread_comments("T-001", "room-ui")) == 1)
    other = h.append_receipt("he-task-2", "room-ui", at="2026-12-19T03:29:01Z")
    check("receipt for another reader is separate", other.id != r1.id and h.unread_comments("T-001", "room-ui") == [])
    check("receipt for unknown entry rejected", fail(lambda: h.append_receipt("missing", "owner")))
    h.save(hpath)
    h = TaskHistoryStore.load(hpath)
    check("receipts/entries round-trip and append-only guard blocks edit",
          h.is_read("he-task-2", "herness-dev") and len(h.receipts) >= 2)
    mutated = TaskHistoryStore.load(hpath)
    mutated.entries[0].text = "EDITED"
    check("history append-only guard refuses rewritten entry", fail(lambda: mutated.save(hpath)))

    # Legacy T-350/T-354 comments migration: tq keys and source=voice preserved, idempotent.
    legacy_path = base / "taskcomments.json"
    legacy = TaskCommentsStore.load(legacy_path)
    legacy.append("tq-1", "owner", "Старый комментарий владельца", source="typed",
                  at="2026-12-19T03:30:00Z", comment_id="tc-legacy-1")
    legacy.append("tq-1", "agent", "Старый голосовой", source="voice",
                  at="2026-12-19T03:31:00Z", comment_id="tc-legacy-2")
    legacy.save(legacy_path)
    legacy_before = sha(legacy_path)
    mig_path = base / "migrated.json"
    mstore = TaskHistoryStore.load(mig_path)
    preview = migrate_legacy_comments(mstore, legacy)
    check("migration preview does not write and preserves ids/tq/source",
          not mig_path.exists() and [e.id for e in preview] == ["tc-legacy-1", "tc-legacy-2"]
          and preview[1].object_id == "tq-1" and preview[1].source == "voice")
    added = migrate_legacy_comments(mstore, legacy)
    mstore.save(mig_path)
    mloaded = TaskHistoryStore.load(mig_path)
    check("migration applies idempotently and old file untouched",
          len(added) == 0 and len(mloaded.entries_for("tq-1")) == 2
          and sha(legacy_path) == legacy_before
          and mloaded.entries_for("tq-1")[1].source == "voice")
    # A conflicting same id must fail, not rewrite.
    conflict = TaskHistoryStore.empty()
    conflict.entries.append(type(preview[0])(
        id="tc-legacy-1", object_id="tq-1", kind="comment", author="owner",
        at="2026-12-19T03:30:00Z", text="DIFFERENT", source="typed"))
    check("migration conflict fails closed", fail(lambda: migrate_legacy_comments(conflict, legacy)))

    # Context pack: unread comments FIRST; all task fields + full history.
    tdict = task("T-001").as_dict()
    t_entries = h.entries_for("T-001")
    t_unread = h.comments_for("T-001")[:]
    pack = build_context_pack(tdict, history_entries=t_entries, unread_entries=t_unread,
                              legacy_comments=[], history_file=str(hpath))
    check("context pack unread keys are first and include all task fields/history",
          list(pack)[:2] == ["unread_comments", "unread_comment_ids"]
          and pack["task"] == tdict and len(pack["history"]) == len(t_entries)
          and pack["unread_comment_ids"] == ["he-task-2"]
          and "acknowledged_comment_ids" in pack["ack_policy"])

    # task_loop gate: unread history comment must be acknowledged before work.
    bpath = base / "board.json"
    TaskBoard(tasks=[task("T-001")]).save(bpath)
    context_path = base / "taskhistory-loop.json"
    hs = TaskHistoryStore.empty()
    c = hs.append_comment("T-001", "owner", "Сначала обнови план, потом работай.",
                          at="2026-12-19T03:40:00Z", entry_id="he-loop-comment")
    hs.save(context_path)
    calls = []

    def executor(context):
        calls.append(context)
        if len(calls) == 1:
            return {"verdict": "PASS", "evidence": [{"kind": "command", "ref": "fake", "rc": 0}],
                    "limitations": "no ack should fail"}
        return {"verdict": "PASS", "acknowledged_comment_ids": [c.id],
                "evidence": [{"kind": "command", "ref": "fake", "rc": 0}],
                "limitations": "acked and passed"}

    report = run_loop(LoopPaths(board=bpath, questions=base / "q.jsonl", attempts=base / "a.jsonl",
                                stuck=base / "s.jsonl", out_dir=base, lock=base / "loop.lock",
                                comments=base / "taskcomments.json", history=context_path),
                      "herness-dev", executor, max_tasks=1, max_attempts=2)
    check("claim context puts unread comments first + includes all fields",
          len(calls) >= 2 and list(calls[0])[0] == "unread_comments"
          and calls[0]["unread_comment_ids"] == [c.id]
          and "task" in calls[0] and calls[0]["task"]["id"] == "T-001")
    check("executor without ack cannot finish work; ack on retry finishes + writes receipt",
          calls[0].get("unread_comment_ids") == [c.id] and report.finished
          and TaskBoard.load(bpath).task("T-001").status == "submitted"
          and TaskHistoryStore.load(context_path).is_read(c.id, "herness-dev")
          and TaskHistoryStore.load(context_path).unread_comments("T-001", "herness-dev") == [])

    # CLI history add/unread/mark-read/migrate.
    cli_path = base / "cli-history.json"
    add_cli = subprocess.run(
        [sys.executable, str(ROOT / "bin" / "task_history.py"), "add", str(cli_path),
         "--object-id", "g-cli", "--kind", "comment", "--author", "owner",
         "--text", "Комментарий к цели без задач", "--at", "2026-12-19T03:50:00Z", "--json"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    aid = json.loads(add_cli.stdout or "{}").get("entry", {}).get("id", "")
    check("CLI add goal comment works", add_cli.returncode == 0 and aid.startswith("he-"))
    unread_cli = subprocess.run(
        [sys.executable, str(ROOT / "bin" / "task_history.py"), "unread", str(cli_path),
         "--object-id", "g-cli", "--reader", "agent", "--json"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    check("CLI unread lists goal comment", unread_cli.returncode == 0
          and json.loads(unread_cli.stdout or "[]")[0]["id"] == aid)
    mr_cli = subprocess.run(
        [sys.executable, str(ROOT / "bin" / "task_history.py"), "mark-read", str(cli_path), aid,
         "--reader", "agent", "--at", "2026-12-19T03:51:00Z"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    check("CLI mark-read appends receipt", mr_cli.returncode == 0
          and TaskHistoryStore.load(cli_path).is_read(aid, "agent"))
    m_cli = subprocess.run(
        [sys.executable, str(ROOT / "bin" / "task_history.py"), "migrate",
         "--legacy", str(legacy_path), "--history", str(base / "cli-migrated.json"), "--apply", "--json"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    check("CLI migrate apply works", m_cli.returncode == 0
          and json.loads(m_cli.stdout or "{}").get("applied") is True
          and len(TaskHistoryStore.load(base / "cli-migrated.json").entries_for("tq-1")) == 2)

    # T-371: triage resolution bridges Inbox raw/decision into append-only history;
    # T-355 unread/ack gate and receipts apply to the next executor; T-360 context
    # push still carries confirmed knowledge refs alongside unread triage comment.
    gtd_path = base / "gtd-t371.json"
    gtd = {
        "schema": "herness.gtd.r1",
        "raw_messages": [{
            "id": "raw-t371", "text": "Изменить бриф T-371: сначала ack, потом действие.",
            "author": "owner", "at": "2026-12-19T04:00:00Z", "source": "chat",
        }],
        "items": [{
            "id": "in-t371", "text": "Изменить бриф T-371", "author": "owner",
            "at": "2026-12-19T04:00:01Z", "status": "new", "kind": "task",
            "raw": "Изменить бриф T-371: сначала ack, потом действие.",
            "parent_id": "raw-t371", "source": "chat", "why": "",
            "links": [], "linked_goal": "", "linked_note": "",
        }],
        "decisions": [{
            "item_id": "in-t371", "outcome": "task", "why": "Обновить бриф исполнителя",
            "goal_refs": [], "task_refs": ["T-371"], "note_refs": [],
            "author": "agent", "at": "2026-12-19T04:05:00Z",
        }],
    }
    gtd_path.write_text(json.dumps(gtd, ensure_ascii=False), encoding="utf-8")
    t371_history = base / "t371-history.json"
    preview = bridge_inbox_decisions(gtd_path, t371_history, apply=False)
    check("T-371 preview adds one comment without writing history",
          preview.get("added_count") == 1 and not t371_history.exists())
    first = bridge_inbox_decisions(gtd_path, t371_history, apply=True)
    th = TaskHistoryStore.load(t371_history)
    t371_entries = th.entries_for("T-371")
    bridged = t371_entries[0] if t371_entries else None
    check("T-371 appends comment with source_refs raw/decision and no receipt",
          first.get("added_count") == 1 and bridged is not None
          and bridged.kind == "comment" and bridged.author == "agent"
          and bridged.source == "typed"
          and any(s.startswith("gtd:raw:") for s in bridged.source_refs)
          and any(s.startswith("gtd:decision:") for s in bridged.source_refs)
          and "Обновить бриф исполнителя" in bridged.text
          and th.receipts == []
          and [e.id for e in th.unread_comments("T-371", "herness-dev")] == [bridged.id])
    rev_once = th.revision
    second = bridge_inbox_decisions(gtd_path, t371_history, apply=True)
    th = TaskHistoryStore.load(t371_history)
    check("T-371 repeated resolution is idempotent (no duplicate entry/revision/receipt)",
          second.get("added_count") == 0 and second.get("skipped_count") == 1
          and [e.id for e in th.entries_for("T-371")] == [bridged.id]
          and th.revision == rev_once and th.receipts == [])

    t371_board = base / "t371-board.json"
    TaskBoard(tasks=[task("T-371")]).save(t371_board)
    k371 = base / "knowledge-t371.json"
    k371.write_text(json.dumps({
        "schema": "herness.knowledge.r1",
        "notes": [{
            "id": "k-t371", "title": "Ack-мост Inbox", "summary": "Сначала ack, потом действие",
            "tags": ["inbox"], "aliases": [], "topic_tags": [], "link": "notes/t371.md",
            "task_refs": ["T-371"], "goal_refs": [],
        }],
    }, ensure_ascii=False), encoding="utf-8")
    calls371 = []

    def executor371(context):
        calls371.append(context)
        if len(calls371) == 1:
            return {"verdict": "PASS", "evidence": [{"kind": "command", "ref": "fake", "rc": 0}],
                    "limitations": "no ack must fail"}
        return {"verdict": "PASS", "acknowledged_comment_ids": [bridged.id],
                "evidence": [{"kind": "command", "ref": "fake", "rc": 0}],
                "limitations": "acked"}

    report371 = run_loop(
        LoopPaths(board=t371_board, questions=base / "q371.jsonl", attempts=base / "a371.jsonl",
                  stuck=base / "s371.jsonl", out_dir=base, lock=base / "loop371.lock",
                  comments=base / "comments371.json", history=t371_history,
                  knowledge=k371, knowledge_refs=base / "refs371.json"),
        "herness-dev", executor371, max_tasks=1, max_attempts=2)
    ctx_first = calls371[0] if calls371 else {}
    unread_first = ctx_first.get("unread_comments", [])
    after = TaskHistoryStore.load(t371_history)
    check("T-371 ack gate blocks next executor action until ack, then receipt clears unread",
          report371.finished and len(calls371) == 2
          and ctx_first.get("unread_comment_ids") == [bridged.id]
          and (not ctx_first.get("acknowledged_comment_ids"))
          and report371.attempts[0].get("outcome") == "FAIL"
          and report371.attempts[0].get("measure") == "comment-ack-required"
          and TaskBoard.load(t371_board).task("T-371").status == "submitted"
          and after.is_read(bridged.id, "herness-dev")
          and after.unread_comments("T-371", "herness-dev") == [])
    check("T-371 T-360 context push: source_refs reach executor context with confirmed knowledge ref",
          bool(unread_first) and unread_first[0].get("source_refs") == bridged.source_refs
          and ctx_first.get("context_pack", {}).get("unread_comments") == unread_first
          and any(r.get("note_id") == "k-t371" for r in ctx_first.get("knowledge_refs", []))
          and any(getattr(e, "source_refs", None) == bridged.source_refs
                  for e in ctx_first.get("history", [])))
    rev_after_ack = after.revision
    third = bridge_inbox_decisions(gtd_path, t371_history, apply=True)
    after_dup = TaskHistoryStore.load(t371_history)
    check("T-371 re-resolution after ack keeps receipt and does not recreate unread",
          third.get("added_count") == 0 and third.get("skipped_count") == 1
          and after_dup.revision == rev_after_ack
          and after_dup.is_read(bridged.id, "herness-dev")
          and after_dup.unread_comments("T-371", "herness-dev") == [])
    check("T-371 source_refs rejects empty/duplicate provenance",
          fail(lambda: TaskHistoryStore.empty().append_comment(
              "T-371", "agent", "bad refs", source_refs=[""]))
          and fail(lambda: TaskHistoryStore.empty().append_comment(
              "T-371", "agent", "bad refs", source_refs=["gtd:raw:x", "gtd:raw:x"])))
    cli_gtd = base / "gtd-t371-cli.json"
    cli_gtd.write_text(json.dumps(gtd, ensure_ascii=False), encoding="utf-8")
    cli_hist = base / "history-t371-cli.json"
    cli_bridge = subprocess.run(
        [sys.executable, str(ROOT / "bin" / "task_history.py"), "bridge-inbox",
         "--gtd", str(cli_gtd), "--history", str(cli_hist), "--apply", "--json"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    cli_json = json.loads(cli_bridge.stdout or "{}")
    check("T-371 CLI bridge-inbox --apply appends source_refs comment",
          cli_bridge.returncode == 0 and cli_json.get("applied") is True
          and cli_json.get("added_count") == 1
          and bool(TaskHistoryStore.load(cli_hist).entries_for("T-371")[0].source_refs))

    # Real SubprocessExecutor path: source_refs survive env serialization, the
    # unread-first context reaches the process, ack gate fails attempt 1 and
    # succeeds attempt 2 with a receipt; T-360 knowledge push is present too.
    sub_board = base / "t371-sub-board.json"
    TaskBoard(tasks=[task("T-371")]).save(sub_board)
    sub_hist = base / "t371-sub-history.json"
    bridge_inbox_decisions(gtd_path, sub_hist, apply=True)
    dump_path = base / "t371-sub-executor-dump.json"
    exec_script = base / "t371-executor.py"
    exec_script.write_text(
        "import json, os, pathlib\n"
        "attempt = int(os.environ.get('HERNESS_ATTEMPT', '1'))\n"
        "unread = json.loads(os.environ.get('HERNESS_UNREAD_COMMENTS_JSON', '[]'))\n"
        "history = json.loads(os.environ.get('HERNESS_TASK_HISTORY_JSON', '[]'))\n"
        "knowledge = json.loads(os.environ.get('HERNESS_KNOWLEDGE_REFS_JSON', '[]'))\n"
        f"pathlib.Path({str(dump_path)!r}).write_text(json.dumps({{'attempt': attempt, 'unread': unread, 'history': history, 'knowledge': knowledge}}, ensure_ascii=False), encoding='utf-8')\n"
        "result = {'verdict': 'PASS', 'evidence': [{'kind': 'command', 'ref': 'fake', 'rc': 0}], 'limitations': 'subprocess t371'}\n"
        "if attempt >= 2:\n"
        "    result['acknowledged_comment_ids'] = [e['id'] for e in unread]\n"
        "pathlib.Path(os.environ['HERNESS_RESULT_JSON']).write_text(json.dumps(result, ensure_ascii=False), encoding='utf-8')\n",
        encoding="utf-8",
    )
    sub_report = run_loop(
        LoopPaths(board=sub_board, questions=base / "q-sub.jsonl", attempts=base / "a-sub.jsonl",
                  stuck=base / "s-sub.jsonl", out_dir=base, lock=base / "loop-sub.lock",
                  comments=base / "comments-sub.json", history=sub_hist,
                  knowledge=k371, knowledge_refs=base / "refs-sub.json"),
        "herness-dev", SubprocessExecutor([sys.executable, str(exec_script)], workdir=base),
        max_tasks=1, max_attempts=2)
    sub_dump = json.loads(dump_path.read_text(encoding="utf-8")) if dump_path.exists() else {}
    sub_store = TaskHistoryStore.load(sub_hist)
    sub_unread = sub_dump.get("unread") or []
    check("T-371 SubprocessExecutor gets unread source_refs + knowledge refs, ack gate retries to receipt",
          sub_report.finished and sub_dump.get("attempt") == 2
          and bool(sub_unread)
          and sub_unread[0].get("source_refs") == bridged.source_refs
          and any(e.get("source_refs") == bridged.source_refs
                  for e in (sub_dump.get("history") or []))
          and any(r.get("note_id") == "k-t371" for r in (sub_dump.get("knowledge") or []))
          and sub_store.is_read(sub_unread[0]["id"], "herness-dev")
          and sub_store.unread_comments("T-371", "herness-dev") == [])

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-355 history: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
