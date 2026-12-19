"""T-366: Unified Context API R0 shadow/read-only tests."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.context_api import (  # noqa: E402
    ContextApi, ContextApiError, ContextBudget, context_get, context_validate,
)
from core.knowledge_refs import (  # noqa: E402
    KnowledgeCatalog, KnowledgeRefsStore,
)
from core.task_history import HistoryEntry, TaskHistoryStore  # noqa: E402
from core.task_protocol import Task, TaskBoard  # noqa: E402

CASES = []
TS = "2026-12-19T09:00:00Z"


def check(name, ok):
    CASES.append((name, bool(ok)))


def raises(fn, code=None):
    try:
        fn()
    except ContextApiError as error:
        return code is None or error.code == code
    return False


def task(tid, *, title="Context task", status="open", blocked_by=(), ui_impact="no",
         ui_note="fixture", owner=None, question=None):
    return Task(
        id=tid, title=title, kind="build", goal="Build bounded context", acceptance="tests pass",
        status=status, owner=owner, impact=5, cost="M", tie=10, created_at=TS,
        blocked_by=tuple(blocked_by), ui_impact=ui_impact, ui_note=ui_note,
        question=question,
    )


def make_board(path: Path):
    board = TaskBoard(tasks=[
        task("T-900", title="Context alpha task"),
        task("T-901", title="Unfinished blocker"),
        task("T-902", title="Blocked task", blocked_by=("T-901",)),
        task("T-903", title="Unknown UI task", ui_impact="unknown"),
    ], updated_at=TS)
    board.save(path)
    return board


def append_comment(history: TaskHistoryStore, cid: str, text: str, *,
                   author="owner", at=TS, source_refs=None, source="typed"):
    return history.append_comment("T-900", author, text, at=at, source=source,
                                  source_refs=source_refs, entry_id=cid)


with tempfile.TemporaryDirectory(prefix="t366-") as td:
    base = Path(td)
    board_path = base / "board.json"
    history_path = base / "taskhistory.json"
    knowledge_path = base / "knowledge.json"
    refs_path = base / "knowledgerefs.json"
    make_board(board_path)

    history = TaskHistoryStore.empty()
    append_comment(history, "he-unread-old", "Сначала сделай context API", at="2026-12-19T09:01:00Z",
                   source_refs=["gtd:raw-1", "decision:dec-1"])
    history.append_action("T-900", "agent", "probe action", at="2026-12-19T09:02:00Z",
                          entry_id="he-action")
    append_comment(history, "he-read", "Прочитанный комментарий", at="2026-12-19T09:03:00Z")
    history.mark_read("herness-dev", ["he-read"], at="2026-12-19T09:05:00Z")
    history.save(history_path)
    check("1000-comment fixture store not yet; base history saved", history_path.exists())

    knowledge = {
        "schema": "herness.knowledge.r1",
        "notes": [
            {"id": "k-explicit", "title": "Durable context", "summary": "explicit ref",
             "tags": ["context"], "aliases": [], "topic_tags": [], "link": "knowledge.json#k-explicit",
             "task_refs": ["T-900"], "goal_refs": []},
            {"id": "k-suggest", "title": "Context alpha hints", "summary": "optional hint",
             "tags": ["context"], "aliases": [], "topic_tags": [], "link": "knowledge.json#k-suggest",
             "task_refs": [], "goal_refs": []},
        ],
    }
    knowledge_path.write_text(json.dumps(knowledge, ensure_ascii=False), encoding="utf-8")
    catalog = KnowledgeCatalog.load(knowledge_path)
    refs_store = KnowledgeRefsStore.empty() if hasattr(KnowledgeRefsStore, "empty") else KnowledgeRefsStore()
    refs_store.append_link("k-explicit", "T-900", "task", author="owner", reason="explicit",
                           at="2026-12-19T09:00:00Z", entry_id="kr-1", catalog=catalog)
    refs_store.save(refs_path)

    # 1. Base pack: required fields, digest, revisions, links, budget, legal moves.
    pack = context_get("T-900", "herness-dev", {
        "max_items": 32, "max_bytes": 64_000, "max_item_chars": 1600,
    }, board_path=board_path, history_path=history_path, knowledge_path=knowledge_path,
        refs_path=refs_path, at="2026-12-19T09:10:00Z")
    check("schema/task_id/reader_id/generated_at set",
          pack["schema"] == "herness.context.r0.v1" and pack["task_id"] == "T-900"
          and pack["reader_id"] == "herness-dev" and pack["generated_at"] == "2026-12-19T09:10:00Z")
    req = pack["required"]
    check("required task/goal/acceptance/constraints present",
          req["task"]["id"] == "T-900" and req["goal"] == "Build bounded context"
          and req["acceptance"] == "tests pass" and "constraints" in req
          and "goal_ancestry" in req and "dependencies" in req)
    check("snapshot/state digest present and equal",
          pack["snapshot_digest"] and pack["state_digest"] == pack["snapshot_digest"]
          and pack["freshness"]["snapshot_digest"] == pack["snapshot_digest"])
    check("revisions include task/history/refs/unread ids",
          pack["revisions"]["history_revision"] == 4
          and pack["revisions"]["refs_revision"] == 1
          and pack["revisions"]["unread_comment_ids"] == ["he-unread-old"]
          and pack["revisions"]["task"])
    check("links expose history/knowledge/task full refs",
          str(history_path) in pack["links"]["history"]
          and str(knowledge_path) in pack["links"]["knowledge"]
          and pack["links"]["task"].endswith("#T-900"))
    check("budget report reports measured bytes and used items",
          pack["budget_report"]["used_bytes"] == len(
              json.dumps(pack, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
          and pack["budget_report"]["used_bytes"] <= 64_000
          and pack["budget_report"]["used_items"] >= 1)

    # 2. Unread-first, T-371 source_refs preserved, self/read comments excluded.
    check("unread contains only owner unread (not read/self)",
          [r["id"] for r in pack["unread"]] == ["he-unread-old"])
    check("unread source_refs preserved verbatim",
          pack["unread"][0]["source_refs"] == ["gtd:raw-1", "decision:dec-1"])
    check("unread appears before history and knowledge in required order",
          list(pack.keys()).index("unread") < list(pack.keys()).index("history")
          < list(pack.keys()).index("knowledge_refs"))
    check("unread-first required ids/ack move",
          pack["required"]["unread_comment_ids"] == ["he-unread-old"]
          and pack["unread_comment_ids"] == ["he-unread-old"]
          and any(m["move"] == "acknowledge_unread" and
                  m["preconditions"]["required_comment_ids"] == ["he-unread-old"]
                  for m in pack["legal_moves"]))
    check("unread row has truncation flag and full link",
          pack["unread"][0]["text_truncated"] is False
          and pack["unread"][0]["full_ref"].endswith("#he-unread-old"))

    # 3. Relevant history compact + T-371/K source_refs; explicit vs suggestions.
    hist_ids = [r["id"] for r in pack["history"]]
    check("history includes recent non-unread entries but not already-shown unread",
          "he-action" in hist_ids and "he-read" in hist_ids and "he-unread-old" not in hist_ids
          and pack["history_total"] == 3)
    check("explicit knowledge ref included and suggestions marked optional",
          [r["note_id"] for r in pack["knowledge_refs"]] == ["k-explicit"]
          and pack["knowledge_refs"][0]["source"] == "explicit"
          and any(r["note_id"] == "k-suggest" and r["state"] == "suggested"
                  for r in pack["knowledge_suggestions"]))
    check("suggestions are never in confirmed knowledge_refs",
          all(r["note_id"] != "k-suggest" for r in pack["knowledge_refs"]))

    # 4. Eligibility reason codes; priority is not eligibility.
    elig = req["eligibility"]
    check("open eligible task has no eligibility reasons",
          elig["eligible_for_claim"] is True and elig["reason_codes"] == []
          and elig["priority"]["not_eligibility"] is True)
    claim_move = next(m for m in pack["legal_moves"] if m["move"] == "claim")
    check("claim legal move carries preconditions and reason codes",
          claim_move["preconditions"]["eligible_for_claim"] is True
          and claim_move["preconditions"]["ui_decision_known"] is True
          and claim_move["reason_codes"] == [])

    blocked_pack = context_get("T-902", "herness-dev", board_path=board_path,
                               history_path=history_path, knowledge_path=knowledge_path,
                               refs_path=refs_path, at="2026-12-19T09:10:00Z")
    be = blocked_pack["required"]["eligibility"]
    check("blocked task reason_codes machine-readable + priority preserved",
          be["eligible_for_claim"] is False and "blocked_by:T-901" in be["reason_codes"]
          and be["priority"]["impact"] == 5)
    bclaim = next(m for m in blocked_pack["legal_moves"] if m["move"] == "claim")
    check("blocked claim preconditions false and same reason_codes",
          bclaim["preconditions"]["eligible_for_claim"] is False
          and "blocked_by:T-901" in bclaim["reason_codes"])

    ui_pack = context_get("T-903", "herness-dev", board_path=board_path,
                          history_path=history_path, knowledge_path=knowledge_path,
                          refs_path=refs_path, at="2026-12-19T09:10:00Z")
    check("unknown UI impact is eligibility block, not priority",
          "ui_decision_required" in ui_pack["required"]["eligibility"]["reason_codes"]
          and ui_pack["required"]["eligibility"]["eligible_for_claim"] is False)
    # 5. Freshness: new critical owner comment invalidates old snapshot + repair hint.
    fresh = context_validate(pack, board_path=board_path, history_path=history_path,
                             knowledge_path=knowledge_path, refs_path=refs_path)
    check("unchanged snapshot validates fresh", fresh["fresh"] is True
          and fresh["reason_codes"] == [])
    append_comment(history, "he-new-owner", "Новый важный комментарий", at="2026-12-19T09:20:00Z",
                   source_refs=["gtd:raw-new"])
    history.save(history_path)
    stale = context_validate(pack, board_path=board_path, history_path=history_path,
                             knowledge_path=knowledge_path, refs_path=refs_path)
    check("new owner comment after snapshot invalidates freshness",
          stale["fresh"] is False
          and any("history_revision" in r for r in stale["reason_codes"])
          and any("unread_comment_ids" in r for r in stale["reason_codes"])
          and "rebuild context.get" in stale["repair_hint"])
    fresh_pack = context_get("T-900", "herness-dev", board_path=board_path,
                             history_path=history_path, knowledge_path=knowledge_path,
                             refs_path=refs_path, at="2026-12-19T09:21:00Z")
    check("rebuilt pack sees new unread first and validates fresh",
          [r["id"] for r in fresh_pack["unread"]] == ["he-unread-old", "he-new-owner"]
          and context_validate(fresh_pack, board_path=board_path, history_path=history_path,
                               knowledge_path=knowledge_path, refs_path=refs_path)["fresh"])

    # 6. Structured errors carry exact repair hints.
    try:
        context_get("T-999", "herness-dev", board_path=board_path)
        err_ok = False
    except ContextApiError as error:
        err_ok = (error.code == "task_not_found"
                  and "check task id" in error.repair_hint
                  and error.as_dict()["error"]["repair_hint"])
    check("unknown task error has code + exact repair hint", err_ok)
    check("invalid budget rejected with repair hint",
          raises(lambda: context_get("T-900", "herness-dev", {"max_bytes": 10},
                                     board_path=board_path), "invalid_budget"))

    # 7. F-39: 1000 comments >1MB are bounded by item/byte budget with links.
    f39_path = base / "taskhistory-1000.json"
    long_text = "Owner comment " + ("x" * 1200)
    entries = []
    for i in range(1000):
        entries.append(HistoryEntry(
            id=f"he-{i:04d}", object_id="T-900", kind="comment", author="owner",
            at=f"2026-12-19T10:{i // 60:02d}:{i % 60:02d}Z", text=f"{long_text} #{i}",
            source="typed", source_refs=[f"raw:{i}", f"decision:{i}"],
        ))
    huge = TaskHistoryStore(entries=entries, revision=1000,
                            updated_at="2026-12-19T12:00:00Z", updated_by="owner")
    huge.validate()
    huge.save(f39_path)
    check("F-39 fixture >1MB", f39_path.stat().st_size > 1_000_000)
    huge_pack = context_get("T-900", "herness-dev", {
        "max_items": 32, "max_bytes": 32_000, "max_item_chars": 800,
    }, board_path=board_path, history_path=f39_path, knowledge_path=knowledge_path,
        refs_path=refs_path, at="2026-12-19T12:10:00Z")
    encoded = json.dumps(huge_pack, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    check("F-39 bounded serialized pack <= max_bytes (not >1MB)",
          len(encoded) <= 32_000 and huge_pack["budget_report"]["used_bytes"] == len(encoded))
    check("F-39 unread-first truncated by item budget with overflow+links",
          len(huge_pack["unread"]) <= 32 and huge_pack["unread"][0]["id"] == "he-0000"
          and huge_pack["history"] == []
          and huge_pack["unread_overflow"]["total"] == 1000
          and huge_pack["unread_overflow"]["omitted"] > 0
          and huge_pack["unread_overflow"]["link"] == str(f39_path)
          and huge_pack["budget_report"]["truncated"] is True
          and huge_pack["budget_report"]["omitted"]["unread"] > 0)
    check("F-39 long comment text clipped with full_ref",
          huge_pack["unread"][0]["text_truncated"] is True
          and len(huge_pack["unread"][0]["text"]) <= 800
          and huge_pack["unread"][0]["full_ref"].endswith("#he-0000"))
    check("F-39 legal moves still present and compact",
          len(huge_pack["legal_moves"]) >= 3
          and all(isinstance(m.get("preconditions"), dict) for m in huge_pack["legal_moves"])
          and len(huge_pack["unread_comment_ids"]) == len(huge_pack["unread"]))
    # Byte-budget-only case with small max_items remains strictly bounded.
    tiny = context_get("T-900", "herness-dev", {
        "max_items": 500, "max_bytes": 12_000, "max_item_chars": 800,
    }, board_path=board_path, history_path=f39_path, knowledge_path=knowledge_path,
        refs_path=refs_path, at="2026-12-19T12:10:00Z")
    tiny_bytes = len(json.dumps(tiny, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    check("F-39 byte budget enforces output <= max_bytes and marks truncated",
          tiny_bytes <= 12_000 and tiny["budget_report"]["truncated"] is True
          and tiny["budget_report"]["used_bytes"] == tiny_bytes)

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-366 context API R0: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
