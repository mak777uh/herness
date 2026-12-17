"""T-280 / BUG-014: bounded orphan recovery backend (host-only, no LLM).

Detects a pending intake whose run_start matches and whose worker is dead/stale,
then recovers delivery from the already-executed journal without any new model
call. Full journal + accept.check -> original verdict/answer; otherwise honest
UNKNOWN. Orphan intake is moved to intake/done (never deleted), history is
updated once, and a ledger line is appended. A live worker/fresh stream is
protected and left untouched. Dry-run is the default; callers must opt in to
apply.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import accept, active_guard, stream_base, user_message  # noqa: E402

ORPHAN_SCHEMA = "herness.orphan-recovery.v1"
DEFAULT_MIN_AGE_SEC = 300.0
DEFAULT_STREAM_GRACE_SEC = 120.0


def _iso(now: float | None = None) -> str:
    return datetime.fromtimestamp(time.time() if now is None else now, timezone.utc).isoformat(timespec="seconds")


def _read_json(path: Path) -> dict | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else None
    except (OSError, ValueError):
        return None


def _read_history(path: Path) -> list[dict]:
    rows: list[dict] = []
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except ValueError:
                continue
            if isinstance(value, dict) and value.get("id"):
                rows.append(value)
    except OSError:
        pass
    return rows


def _upsert_history(path: Path, row: dict) -> None:
    """Replace the pending row with one final row atomically; never delete rows."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        raw_lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        raw_lines = []
    out: list[str] = []
    replaced = False
    ident = str(row.get("id") or "")
    for line in raw_lines:
        if not line.strip():
            continue
        try:
            old = json.loads(line)
        except ValueError:
            out.append(line)
            continue
        if ident and isinstance(old, dict) and str(old.get("id") or "") == ident:
            merged = dict(row)
            if not merged.get("asked_at") and old.get("asked_at"):
                merged["asked_at"] = old["asked_at"]
            if not merged.get("task") and old.get("task"):
                merged["task"] = old["task"]
            out.append(json.dumps(merged, ensure_ascii=False))
            replaced = True
        else:
            out.append(line)
    if not replaced:
        out.append(json.dumps(row, ensure_ascii=False))
    tmp = path.with_name(f"{path.name}.tmp-{os.getpid()}-{time.time_ns()}")
    tmp.write_text("\n".join(out) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _stream_events(path: Path) -> list[dict]:
    out: list[dict] = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            out.append(value)
    return out


def _stream_run_id(events: list[dict]) -> str:
    for event in events:
        if event.get("type") == "run_start" and event.get("id"):
            return str(event["id"])
    return ""


def _current_worker_alive() -> bool:
    """Use existing active-guard worker probe; never touches the worker."""
    try:
        return bool(active_guard._active_worker())
    except Exception:  # noqa: BLE001 — uncertain liveness is never proof of death
        return True


def _evaluate_journal(journal: Path, criteria: dict) -> dict:
    """Judge a saved journal without model/network; no writes here."""
    result: dict[str, Any] = {
        "journal_exists": journal.is_file(),
        "complete": False,
        "verdict": "UNKNOWN",
        "answer": "",
        "source": "incomplete_journal",
        "reason": "",
        "records": 0,
        "problems": [],
    }
    if not journal.is_file():
        result["reason"] = "missing_journal"
        return result
    try:
        records, tail, problems = accept.parse_journal(journal.read_bytes())
    except Exception as exc:  # noqa: BLE001 — corrupt journal is honest UNKNOWN
        result["reason"] = f"journal_parse_error:{type(exc).__name__}"
        return result
    result["records"] = len(records)
    result["problems"] = list(problems)[:8]
    complete = bool(getattr(records, "complete", not tail and not problems)) and not problems and not tail
    if not complete:
        result["reason"] = "journal_incomplete"
        return result
    evs = accept.events(records)
    ends = [rest for kind, rest in evs if kind == "run/end"]
    if not ends:
        result["reason"] = "missing_run_end"
        return result
    answer = ends[-1].strip()
    if not answer:
        result["reason"] = "empty_run_end"
        return result
    try:
        ok, rows = accept.check(criteria, records)
    except Exception as exc:  # noqa: BLE001 — unverifiable is not PASS
        result["complete"] = True
        result["answer"] = answer
        result["verdict"] = "UNKNOWN"
        result["source"] = "journal_unverifiable"
        result["reason"] = f"accept_check_error:{type(exc).__name__}"
        return result
    result.update({
        "complete": True,
        "answer": answer,
        "verdict": "PASS" if ok else "FAIL",
        "source": "journal_complete",
        "reason": "" if ok else "accept_check_failed",
        "accept_checks": len(rows),
    })
    return result


def _write_stream(root: Path, run: str, verdict: str, seconds: float,
                  journal: Path | None) -> None:
    stream_path = root / "runs" / "accept" / "stream.jsonl"
    stream_path.parent.mkdir(parents=True, exist_ok=True)
    old = os.environ.get("HERNESS_STREAM_FILE")
    os.environ["HERNESS_STREAM_FILE"] = str(stream_path)
    try:
        stream_base._write_initial(run)
        if journal is not None and journal.is_file():
            stream_base._events_from_journal(journal)
            usage = stream_base._usage_from_journal(journal)
            if usage:
                t_ms = int(max(0.0, seconds) * 1000)
                stream_base._append({"type": "usage", "call": None, "usage": usage, "t_ms": t_ms})
        t_ms = int(max(0.0, seconds) * 1000)
        stream_base._append({"type": "done", "verdict": verdict, "seconds": round(max(0.0, seconds), 1), "t_ms": t_ms})
    finally:
        if old is None:
            os.environ.pop("HERNESS_STREAM_FILE", None)
        else:
            os.environ["HERNESS_STREAM_FILE"] = old


def _write_message(root: Path, journal: Path | None, verdict: str, chat: bool) -> dict:
    payload = user_message.build(journal, verdict, chat)
    target = root / "runs" / "accept" / "user-message.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f"{target.name}.tmp-{os.getpid()}-{time.time_ns()}")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, target)
    return payload


def _done_file(root: Path, name: str) -> Path:
    done = root / "intake" / "done"
    done.mkdir(parents=True, exist_ok=True)
    base = done / f"{name}.json"
    if not base.exists():
        return base
    n = 1
    while True:
        candidate = done / f"{name}.recovered-{n}.json"
        if not candidate.exists():
            return candidate
        n += 1


def recover_orphans(root: str | Path, *, apply: bool = False, now: float | None = None,
                    worker_alive: Callable[[], bool] | bool | None = None,
                    min_age_sec: float = DEFAULT_MIN_AGE_SEC,
                    stream_grace_sec: float = DEFAULT_STREAM_GRACE_SEC) -> dict:
    """Inspect/recover orphan pending intake(s). Dry-run unless apply=True."""
    base = Path(root)
    intake = base / "intake"
    history_path = intake / "history.jsonl"
    runs = base / "runs" / "accept"
    stream_path = runs / "stream.jsonl"
    journal_path = runs / "journal.bin"
    current = time.time() if now is None else float(now)
    history_rows = _read_history(history_path)
    history_by_id = {str(row.get("id")): row for row in history_rows}
    events = _stream_events(stream_path)
    stream_id = _stream_run_id(events)
    stream_mtime = stream_path.stat().st_mtime if stream_path.exists() else None
    last_event = events[-1] if events else {}
    alive = _current_worker_alive() if worker_alive is None else (worker_alive() if callable(worker_alive) else bool(worker_alive))
    result: dict[str, Any] = {
        "schema": ORPHAN_SCHEMA, "root": str(base), "applied": bool(apply),
        "generated_at": _iso(current), "candidates": [], "skipped": [],
        "recovered": [], "counts": {"pending_intake": 0, "recovered": 0, "skipped": 0, "active": 0},
    }
    if not intake.is_dir():
        return result
    for path in sorted(intake.glob("T-*.json")):
        if not path.is_file():
            continue
        name = path.stem
        result["counts"]["pending_intake"] += 1
        criteria = _read_json(path)
        if not isinstance(criteria, dict) or not str(criteria.get("task") or "").strip():
            result["skipped"].append({"id": name, "reason": "invalid_intake"})
            continue
        if (intake / "done" / f"{name}.json").exists():
            result["skipped"].append({"id": name, "reason": "already_consumed"})
            continue
        hist = history_by_id.get(name)
        if not hist or hist.get("pending") is not True:
            result["skipped"].append({"id": name, "reason": "not_pending_in_history"})
            continue
        if stream_id != name:
            result["skipped"].append({"id": name, "reason": "no_matching_run_stream", "stream_run_id": stream_id})
            continue
        if alive:
            result["skipped"].append({"id": name, "reason": "live_worker"})
            result["counts"]["active"] += 1
            continue
        age = max(0.0, current - path.stat().st_mtime)
        if age < min_age_sec:
            result["skipped"].append({"id": name, "reason": "young_intake", "age_s": round(age, 1)})
            result["counts"]["active"] += 1
            continue
        if (stream_mtime is not None and current - stream_mtime < stream_grace_sec
                and last_event.get("type") != "done"):
            result["skipped"].append({"id": name, "reason": "fresh_unfinished_stream", "age_s": round(current - stream_mtime, 1)})
            result["counts"]["active"] += 1
            continue

        judged = _evaluate_journal(journal_path, criteria)
        source = judged["source"]
        verdict = judged["verdict"]
        complete = bool(judged["complete"] and judged["verdict"] in ("PASS", "FAIL"))
        answer = judged["answer"] if complete else ""
        seconds = round(max(0.0, current - path.stat().st_mtime), 1)
        entry: dict[str, Any] = {
            "id": name, "task": str(criteria.get("task") or ""), "journal_complete": judged["complete"],
            "verdict": verdict, "answer_present": bool(answer), "source": source,
            "reason": judged.get("reason", ""), "seconds": seconds, "applied": False,
        }
        result["candidates"].append(entry)
        if not apply:
            continue

        chat = bool(criteria.get("chat")) if isinstance(criteria.get("chat"), bool) else False
        journal_for_delivery = journal_path if complete else None
        payload = _write_message(base, journal_for_delivery, verdict, chat)
        _write_stream(base, name, verdict, seconds, journal_for_delivery)
        target = _done_file(base, name)
        os.replace(path, target)
        final_row = {
            "id": name, "task": str(hist.get("task") or criteria.get("task") or ""),
            "display": str(hist.get("display") or criteria.get("task") or ""),
            "answer": answer, "user_message": payload.get("user_message", ""),
            "display_answer": payload.get("display_answer", ""),
            "kind": payload.get("kind", "error" if verdict == "UNKNOWN" else "ok"),
            "reason": payload.get("reason", ""), "evidence": payload.get("evidence", {}),
            "verdict": verdict, "pending": False, "seconds": seconds,
            "at": hist.get("at") or hist.get("asked_at") or "", "asked_at": hist.get("asked_at") or hist.get("at") or "",
            "recovered": True, "recovery": "orphan_journal" if complete else "orphan_unknown",
            "recovery_source": source, "recovery_seconds": seconds,
        }
        _upsert_history(history_path, final_row)
        ledger = runs / "orphan-recovery.jsonl"
        ledger.parent.mkdir(parents=True, exist_ok=True)
        with ledger.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({
                "schema": ORPHAN_SCHEMA, "at": _iso(current), "run": name,
                "verdict": verdict, "source": source, "journal_complete": judged["complete"],
                "answer_present": bool(answer), "intake_moved_to": str(target.relative_to(base)),
                "history_pending_after": False,
            }, ensure_ascii=False) + "\n")
        entry.update({"applied": True, "intake_moved_to": str(target.relative_to(base))})
        result["recovered"].append(entry)
        result["counts"]["recovered"] += 1
    result["counts"]["skipped"] = len(result["skipped"])
    return result


def main_cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-280 BUG-014 host orphan recovery (dry-run unless --apply; no LLM)")
    parser.add_argument("--root", required=True, help="root herness (temp or active; dry-run unless --apply)")
    parser.add_argument("--apply", action="store_true", help="write recovery delivery/history/ledger and move orphan intake to intake/done")
    parser.add_argument("--min-age-sec", type=float, default=DEFAULT_MIN_AGE_SEC)
    parser.add_argument("--stream-grace-sec", type=float, default=DEFAULT_STREAM_GRACE_SEC)
    args = parser.parse_args(argv)
    try:
        result = recover_orphans(args.root, apply=args.apply,
                                 min_age_sec=args.min_age_sec, stream_grace_sec=args.stream_grace_sec)
    except Exception as exc:  # noqa: BLE001 — CLI reports refusal/failure, never claims recovery
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
