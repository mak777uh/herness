"""T-438 (N-PY-16) dispatch projection freshness: lab/tasks/dispatch.json must be derivable from
the live board (source_revision/hash stamped). Reject stale open / remaining_open / timestamp mismatch.
Pure functions + atomic writer; read-only unless --write."""
from __future__ import annotations
import argparse, hashlib, json, os, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "herness.dispatch-projection.r1"

def board_stamp(board_path: str | Path) -> dict:
    p = Path(board_path)
    data = p.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    try:
        updated = json.loads(data.decode("utf-8")).get("updated_at") or ""
    except Exception:
        updated = ""
    return {"source_path": p.name, "source_revision": updated, "source_sha256": sha}

def build_dispatch_projection(board_path: str | Path, *, generated_at: str | None = None, outbox_file: str = "lab\\tasks\\board.outbox.jsonl") -> dict:
    b = Path(board_path)
    data = json.loads(b.read_text(encoding="utf-8"))
    tasks = data.get("tasks") or []
    open_tasks = [t for t in tasks if t.get("status") == "open"]
    unclassified = [t.get("id") for t in open_tasks if t.get("ui_impact") not in ("yes", "no")]
    stamp = board_stamp(b)
    return {
        "schema": SCHEMA,
        "generated_at": generated_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": stamp,
        "agents": ["herness-dev", "room-ui"],
        "max_per_agent": 1,
        "assignments": [],
        "open": len(open_tasks),
        "remaining_open": len(open_tasks),
        "unclassified_open": unclassified,
        "outbox_file": outbox_file,
    }

def check_projection(board_path: str | Path, dispatch_path: str | Path) -> dict:
    """Freshness check: source_revision+sha256 equal live board, open == remaining_open == live count,
    generated_at >= source updated_at. Missing/old schema or mismatches → stale (fail-closed)."""
    b = Path(board_path); d = Path(dispatch_path)
    issues: list[str] = []
    if not d.is_file():
        return {"fresh": False, "issues": ["dispatch.json missing"]}
    try:
        disp = json.loads(d.read_text(encoding="utf-8"))
    except Exception as e:
        return {"fresh": False, "issues": [f"dispatch.json unreadable: {e}"]}
    try:
        board = json.loads(b.read_text(encoding="utf-8"))
    except Exception as e:
        return {"fresh": False, "issues": [f"board unreadable: {e}"]}
    live_open = sum(1 for t in (board.get("tasks") or []) if t.get("status") == "open")
    if disp.get("schema") != SCHEMA:
        issues.append("schema missing/old: dispatch.json not stamped by T-438 generator")
    src = disp.get("source") or {}
    stamp = board_stamp(b)
    if src.get("source_revision") != stamp["source_revision"]:
        issues.append(f"source_revision mismatch: projection={src.get('source_revision')!r} live={stamp['source_revision']!r}")
    if src.get("source_sha256") != stamp["source_sha256"]:
        issues.append("source_sha256 mismatch: board changed after projection generated")
    ro = disp.get("remaining_open")
    if disp.get("open") != ro:
        issues.append(f"open != remaining_open: open={disp.get('open')!r} remaining_open={ro!r}")
    if ro != live_open:
        issues.append(f"remaining_open stale: projection={ro!r} live open={live_open}")
    gen = str(disp.get("generated_at") or "")
    rev = str(stamp["source_revision"] or "")
    try:
        if gen and rev and datetime.fromisoformat(gen.replace("Z", "+00:00")) < datetime.fromisoformat(rev.replace("Z", "+00:00")):
            issues.append(f"timestamp mismatch: generated_at {gen} < board updated_at {rev}")
    except ValueError:
        issues.append("timestamp unparseable")
    return {"fresh": not issues, "issues": issues, "projection_open": disp.get("open"), "live_open": live_open,
            "remaining_open": ro, "source_revision": stamp["source_revision"]}

def write_projection(board_path: str | Path, dispatch_path: str | Path, *, generated_at: str | None = None, verify: bool = True) -> dict:
    proj = build_dispatch_projection(board_path, generated_at=generated_at)
    d = Path(dispatch_path); d.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(proj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    fd, tmp = tempfile.mkstemp(prefix=d.name + ".", suffix=".tmp", dir=str(d.parent))
    try:
        with os.fdopen(fd, "wb") as h:
            h.write(payload); h.flush(); os.fsync(h.fileno())
        os.replace(tmp, d)
    except BaseException:
        try: os.unlink(tmp)
        except OSError: pass
        raise
    if verify:
        chk = check_projection(board_path, dispatch_path)
        if not chk["fresh"]:
            raise RuntimeError("projection written but not fresh: " + "; ".join(chk["issues"]))
    return proj

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-438 dispatch projection rebuild/check")
    ap.add_argument("--board", default="lab/tasks/board.json")
    ap.add_argument("--dispatch", default="lab/tasks/dispatch.json")
    ap.add_argument("--rebuild", action="store_true", help="rebuild projection from live board")
    ap.add_argument("--generated-at", default=None, help="explicit generated_at (tests/deterministic)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.rebuild:
        try:
            proj = write_projection(a.board, a.dispatch, generated_at=a.generated_at)
        except Exception as e:
            print(f"FAIL: {e}", file=sys.stderr); return 1
        print(json.dumps({"written": a.dispatch, "open": proj["open"], "remaining_open": proj["remaining_open"], "source": proj["source"]}, ensure_ascii=False, indent=2))
        return 0
    chk = check_projection(a.board, a.dispatch)
    print(json.dumps(chk, ensure_ascii=False, indent=2) if a.json else ("FRESH" if chk["fresh"] else "STALE: " + "; ".join(chk["issues"])))
    return 0 if chk["fresh"] else 1

if __name__ == "__main__":
    sys.exit(main())
