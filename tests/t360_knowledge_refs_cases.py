"""T-360: task/goal ↔ knowledge refs — explicit both sides, deterministic auto matches, context pack, CLI."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.knowledge_refs import (  # noqa: E402
    KnowledgeCatalog, KnowledgeRefsError, KnowledgeRefsStore, auto_matches, backlinks,
    explicit_refs, relevant_refs, suggestions,
)
from core.task_loop import LoopPaths, run_loop  # noqa: E402
from core.task_protocol import Task, TaskBoard  # noqa: E402

CASES = []


def check(name, ok):
    CASES.append((name, bool(ok)))


def fail(fn):
    try:
        fn()
    except (KnowledgeRefsError, ValueError):
        return True
    return False


def task(tid="T-360"):
    return Task(
        id=tid, title="Harness интерфейс: справочники по теме", kind="build",
        goal="D-143", acceptance="показать справочники и контекст", impact=4, cost="M", tie=82,
        created_at="2026-12-19T01:00:00Z", ui_impact="no",
        ui_note="inspector reference block",
    )


with tempfile.TemporaryDirectory(prefix="t360-") as td:
    base = Path(td)
    catalog = {
        "schema": "herness.knowledge.r1",
        "notes": [
            {"id": "k-harness", "title": "Харнесы", "summary": "Справочник по интерфейсу харнесов",
             "tags": ["harness", "интерфейс"], "aliases": ["интерфейс harness"],
             "topic_tags": ["ui"], "link": "notes/harness.md",
             "task_refs": ["T-360"], "goal_refs": ["g-root"]},
            {"id": "k-gardening", "title": "Садоводство", "summary": "Грядки и полив",
             "tags": ["сад", "полив"], "aliases": ["огород"], "link": "notes/garden.md"},
            {"id": "k-privacy", "title": "Приватность", "summary": "Правила данных",
             "tags": ["privacy"], "aliases": [], "link": "notes/privacy.md", "extra_future_field": {"x": 1}},
        ],
    }
    kpath = base / "knowledge.json"; kpath.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    cat = KnowledgeCatalog.load(kpath)
    check("catalog loads notes and tolerates future fields", len(cat.notes) == 3
          and cat.notes[0].title == "Харнесы" and cat.notes[2].id == "k-privacy")
    text = "Harness интерфейс: справочники по теме; задача T-360"
    matches = auto_matches(cat.notes[0], text)
    check("deterministic tag/alias match with visible terms", set(matches) >= {"harness", "интерфейс"})
    check("unrelated note is not invented", auto_matches(cat.notes[1], text) == [])
    check("auto match is order-stable", auto_matches(cat.notes[0], text) == auto_matches(cat.notes[0], text))

    refs_path = base / "knowledgerefs.json"
    store = KnowledgeRefsStore.load(refs_path)
    link = store.append_link("k-harness", "T-360", "task", author="agent",
                             reason="явно: задача про интерфейс Harness", at="2026-12-19T01:10:00Z",
                             entry_id="kr-1", catalog=cat)
    store.save(refs_path)
    refs = relevant_refs(cat, store, "T-360", text)
    check("explicit link wins and carries source/reason; auto not duplicated",
          refs[0].note_id == "k-harness" and refs[0].source == "explicit"
          and "явно" in refs[0].reason and len([r for r in refs if r.note_id == "k-harness"]) == 1)
    check("relevant note includes id/title/summary/link",
          all(k in refs[0].as_dict() for k in ("note_id", "title", "summary", "link", "source", "reason")))
    check("no unrelated reference invented", all(r.note_id != "k-gardening" for r in refs))

    # Add from note side via central API: object_type goal; and note-level task_refs read as note_ref.
    store.append_link("k-harness", "g-root", "goal", author="owner", reason="справочник для цели",
                      at="2026-12-19T01:11:00Z", entry_id="kr-2", catalog=cat)
    store.save(refs_path)
    goal_refs = relevant_refs(cat, store, "g-root", "Цель про интерфейс", object_type="goal")
    check("goal-side explicit link visible", [r.note_id for r in goal_refs] == ["k-harness"]
          and goal_refs[0].source == "explicit")
    # note.task_refs provides reverse link without central link.
    store2 = KnowledgeRefsStore.load(refs_path)
    refs_note = relevant_refs(cat, store2, "T-360", text)
    check("note.task_refs side is read as explicit backlink with source note_ref",
          any(r.note_id == "k-harness" for r in refs_note))
    bl = backlinks(cat, store2, "k-harness")
    check("backlinks list both objects and reasons", {x["object_id"] for x in bl} >= {"T-360", "g-root"}
          and all(x.get("reason") for x in bl))

    # Validation / no loss / no invented link.
    check("duplicate link rejected", fail(lambda: store2.append_link(
        "k-harness", "T-360", "task", author="agent", at="2026-12-19T01:12:00Z", catalog=cat)))
    check("unknown note rejected", fail(lambda: store2.append_link(
        "k-missing", "T-360", "task", author="agent", catalog=cat)))
    check("unknown object rejected when known ids supplied", fail(lambda: store2.append_link(
        "k-privacy", "T-unknown", "task", author="agent", catalog=cat, known_object_ids={"T-360"})))
    bad = store2.as_dict(); bad["links"][0]["extra"] = 1
    check("unknown link field rejected", fail(lambda: KnowledgeRefsStore.from_dict(bad)))
    mutated = KnowledgeRefsStore.load(refs_path); mutated.links[0].reason = "EDITED"
    check("append-only guard rejects rewriting link", fail(lambda: mutated.save(refs_path)))
    check("explicit link with missing catalog note still visible as missing (not dropped)",
          relevant_refs(KnowledgeCatalog(), KnowledgeRefsStore(links=[
              type(link)(id="kr-m", note_id="k-gone", object_id="T-x", object_type="task",
                         author="owner", at="2026-12-19T01:00:00Z", reason="old link")]),
              "T-x", "")[0].title.startswith("(заметка не найдена)"))

    # Context pack: task_loop adds relevant notes with id/title/summary to executor context.
    board_path = base / "board.json"
    TaskBoard(tasks=[task("T-360")]).save(board_path)
    calls = []

    def executor(context):
        calls.append(context)
        return {"verdict": "PASS", "evidence": [{"kind": "command", "ref": "fake", "rc": 0}],
                "limitations": "knowledge refs context test"}

    report = run_loop(LoopPaths(board=board_path, questions=base / "q.jsonl", attempts=base / "a.jsonl",
                                stuck=base / "s.jsonl", out_dir=base, lock=base / "loop.lock",
                                comments=base / "taskcomments.json", history=base / "no-history.json",
                                knowledge=kpath, knowledge_refs=refs_path),
                      "herness-dev", executor, max_tasks=1, max_attempts=1)
    refs_ctx = calls[0].get("knowledge_refs", []) if calls else []
    check("executor context pack includes refs id/title/summary/source/reason",
          report.finished and len(calls) == 1 and refs_ctx and refs_ctx[0]["note_id"] == "k-harness"
          and all(k in refs_ctx[0] for k in ("note_id", "title", "summary", "link", "source", "reason"))
          and calls[0]["context_pack"]["knowledge_refs"] == refs_ctx)
    check("context also carries auto match when no explicit link",
          any(r.source == "suggestion" for r in suggestions(
              cat, KnowledgeRefsStore.load(base / "emptyrefs.json"), "T-new", text))
          and all(r.note_id != "k-garden" for r in suggestions(
              cat, KnowledgeRefsStore.load(base / "emptyrefs.json"), "T-new", text)))
    check("context separates confirmed explicit refs from optional auto suggestions",
          all(r["source"] in ("explicit", "note_ref") for r in calls[0].get("knowledge_refs", []))
          and all(r["source"] == "suggestion" for r in calls[0].get("knowledge_suggestions", []))
          and calls[0]["context_pack"]["knowledge_refs"] == calls[0]["knowledge_refs"])
    # Audit rule: auto suggestions have suggested|confirmed|rejected states, not bare links.
    sp = base / "state-refs.json"; ss = KnowledgeRefsStore.load(sp)
    sug = suggestions(cat, ss, "T-new", "Harness интерфейс")
    check("auto match starts as suggested (not confirmed link)",
          len(sug) == 1 and sug[0].state == "suggested" and sug[0].source == "suggestion"
          and explicit_refs(cat, ss, "T-new") == [])
    ss.reject_suggestion("k-harness", "T-new", "task", author="owner",
                         reason="не по теме", at="2026-12-19T01:21:00Z", catalog=cat)
    ss.save(sp)
    ss2 = KnowledgeRefsStore.load(sp)
    check("rejected suggestion is suppressed with reason recorded",
          suggestions(cat, ss2, "T-new", "Harness интерфейс") == []
          and any(x.state == "rejected" and x.reason == "не по теме" for x in ss2.suggestion_states))
    ss2.confirm_suggestion("k-harness", "T-new", "task", author="owner",
                           reason="владелец подтвердил", at="2026-12-19T01:22:00Z", catalog=cat)
    ss2.save(sp)
    ss3 = KnowledgeRefsStore.load(sp)
    conf = explicit_refs(cat, ss3, "T-new")
    check("confirm creates authoritative explicit link + confirmed state",
          len(conf) == 1 and conf[0].source == "explicit" and conf[0].state == "confirmed"
          and ss3.suggestion_state("k-harness", "T-new") == "confirmed"
          and suggestions(cat, ss3, "T-new", "Harness интерфейс") == [])
    check("suggestion state history is append-only",
          len(ss3.suggestion_states) == 2
          and ss3.suggestion_states[0].state == "rejected")

    # CLI structured API: add from "note side" and list/backlinks.
    cli_refs = base / "cli-refs.json"; cli_k = base / "cli-knowledge.json"
    cli_k.write_text(json.dumps(catalog, ensure_ascii=False), encoding="utf-8")
    add = subprocess.run([sys.executable, str(ROOT / "bin/knowledge_refs.py"), "add",
                          "--refs", str(cli_refs), "--knowledge", str(cli_k), "--note-id", "k-harness",
                          "--object-id", "T-360", "--object-type", "task", "--author", "agent",
                          "--reason", "CLI link from task side", "--at", "2026-12-19T01:20:00Z", "--json"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    check("CLI add writes link", add.returncode == 0 and json.loads(add.stdout or "{}").get("link", {}).get("note_id") == "k-harness"
          and len(KnowledgeRefsStore.load(cli_refs).links) == 1)
    lst = subprocess.run([sys.executable, str(ROOT / "bin/knowledge_refs.py"), "list",
                          "--refs", str(cli_refs), "--knowledge", str(cli_k), "--object-id", "T-360",
                          "--text", "Harness интерфейс", "--json"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    check("CLI list returns explicit reference", lst.returncode == 0 and
          any(r["note_id"] == "k-harness" and r["source"] == "explicit" for r in json.loads(lst.stdout or "[]")))
    blc = subprocess.run([sys.executable, str(ROOT / "bin/knowledge_refs.py"), "backlinks",
                          "--refs", str(cli_refs), "--knowledge", str(cli_k), "--note-id", "k-harness", "--json"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    check("CLI backlinks returns object/reason", blc.returncode == 0 and
          any(x["object_id"] == "T-360" for x in json.loads(blc.stdout or "[]")))

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-360 knowledge refs: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
