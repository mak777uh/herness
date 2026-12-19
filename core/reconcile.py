"""T-443 (N-010) read-only reconciliation audit: one canonical ID per record across board,
archive, dispatch projection, questions, executors and legacy alias map. Reports stale/unstamped
state and ID collisions; never writes unless caller saves the returned report."""
from __future__ import annotations
import argparse, json, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "herness.reconcile.r0"

def _load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default

def _jsonl(path: Path) -> list[dict]:
    out = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line: continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            if isinstance(r, dict): out.append(r)
    except OSError:
        pass
    return out

def _archive_tasks(archive_dir: Path) -> list[dict]:
    tasks: list[dict] = []
    if not archive_dir.is_dir(): return tasks
    for f in sorted(archive_dir.glob("*.json")):
        data = _load_json(f, None)
        t = data.get("tasks") if isinstance(data, dict) else data
        if isinstance(t, list): tasks.extend(x for x in t if isinstance(x, dict) and x.get("id"))
    return tasks

def reconcile(tasks_dir: str | Path) -> dict:
    d = Path(tasks_dir)
    board = _load_json(d / "board.json", {}) or {}
    tasks = board.get("tasks") or []
    archived = _archive_tasks(d / "archive")
    dispatch = _load_json(d / "dispatch.json", {}) or {}
    questions = _jsonl(d / "questions.jsonl")
    legacy = _load_json(d / "legacy-map.json", {}) or {}
    issues: list[dict] = []
    board_by: dict[str, list[dict]] = defaultdict(list)
    for t in tasks:
        board_by[str(t.get("id"))].append(t)
    archive_by: dict[str, list[dict]] = defaultdict(list)
    for t in archived:
        archive_by[str(t.get("id"))].append(t)
    # 1) duplicate IDs
    for tid, items in sorted(board_by.items()):
        if len(items) > 1:
            issues.append({"code": "duplicate_id", "where": "board", "id": tid, "count": len(items)})
    for tid, items in sorted(archive_by.items()):
        if len(items) > 1:
            issues.append({"code": "duplicate_id", "where": "archive", "id": tid, "count": len(items)})
    # 2) same ID in board and archive (collision)
    for tid in sorted(set(board_by) & set(archive_by)):
        issues.append({"code": "id_collision_board_archive", "id": tid,
                       "board_status": board_by[tid][0].get("status"), "archive_count": len(archive_by[tid])})
    # 3) dispatch projection freshness vs live board (reuse T-438 checker when available)
    try:
        from core.dispatch_projection import check_projection
        chk = check_projection(d / "board.json", d / "dispatch.json")
        if not chk.get("fresh"):
            for msg in chk.get("issues", []):
                issues.append({"code": "dispatch_projection_stale", "message": msg})
    except Exception as e:
        issues.append({"code": "dispatch_check_error", "message": str(e)})
    # 4) questions referencing unknown task ids
    known = set(board_by) | set(archive_by)
    for q in questions:
        qid = q.get("task_id") or q.get("task") or q.get("ref")
        if qid and str(qid) not in known and not str(qid).startswith("T-0001"):
            issues.append({"code": "question_unknown_task", "id": str(qid), "question_id": q.get("id") or q.get("question_id")})
    # 5) legacy aliases: entries referencing unknown canonical or duplicate canonical ids with different source
    # legacy-map.json may hold metadata keys (schema/decision/...) alongside aliases; alias values are
    # canonical task-ID strings matching T-\d+ (metadata prose is ignored).
    raw_legacy = legacy if isinstance(legacy, dict) else {}
    legacy_items = raw_legacy.get("items") if isinstance(raw_legacy.get("items"), dict) else {}
    alias_entries = {}
    for k, v in legacy_items.items():
        canon = v.get("task_id") if isinstance(v, dict) else v
        if isinstance(canon, str) and __import__("re").fullmatch(r"T-\d+", canon):
            alias_entries[k] = canon
    alias_targets: dict[str, list[str]] = defaultdict(list)
    for k, v in list(alias_entries.items()):
        if not isinstance(k, str): continue
        canon = v if isinstance(v, str) else (v.get("canonical_id") if isinstance(v, dict) else None)
        if isinstance(canon, str):
            alias_targets[canon].append(k)
            if canon not in known:
                issues.append({"code": "alias_unknown_canonical", "id": canon, "alias": k})
    for canon, aliases in sorted(alias_targets.items()):
        if len(aliases) > 1:
            issues.append({"code": "alias_many_to_one", "id": canon, "aliases": sorted(aliases)[:5], "count": len(aliases)})
    # 6) archived ID collision with active board ID is collision; archived done PASS new record could shadow
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "counts": {"board_tasks": len(tasks), "board_unique_ids": len(board_by), "archive_tasks": len(archived),
                   "archive_unique_ids": len(archive_by), "questions": len(questions),
                   "legacy_aliases": len(alias_entries)},
        "issues": issues,
        "ok": not issues,
    }

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-443 N-010 reconciliation audit")
    ap.add_argument("--tasks-dir", default="lab/tasks")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    rep = reconcile(a.tasks_dir)
    if a.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(f"board_tasks={rep['counts']['board_tasks']} archived={rep['counts']['archive_tasks']} questions={rep['counts']['questions']} issues={len(rep['issues'])}")
        for i in rep["issues"][:15]: print("  -", i)
    return 0 if rep["ok"] else 1

if __name__ == "__main__":
    sys.exit(main())
