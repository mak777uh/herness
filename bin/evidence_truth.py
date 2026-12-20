"""T-424 read-only evidence inspection; no board writes, subprocesses, or acceptance.

``asserted`` means no file check was possible; ``stored`` means the file exists but its
digest is absent/mismatched/empty; ``hash-verified`` compares file bytes with a declared
SHA-256. None of these states establishes reproduction. ``reproduced`` and ``accepted``
belong to independent verifier/acceptance workflows, not this tool. A journal head is
an external caller input and is NOT authenticated here; use the T-402 host-anchor
operator verifier before treating it as signed. Exit 0 means checked/valid structure,
1 means an invalid assertion, and 2 means UNKNOWN/required context missing.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATES = ("asserted", "stored", "hash-verified")
SHA = re.compile(r"[a-f0-9]{64}\Z")
_SHA = re.compile(r"[0-9a-f]{64}\Z")


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def repo_path(root: Path, ref: str) -> Path:
    """Repo-relative evidence path only; never an absolute or traversal ref."""
    p = Path(ref.replace("\\", "/"))
    if not ref or "://" in ref or "\x00" in ref or p.is_absolute() or ".." in p.parts:
        raise ValueError(f"non-portable evidence ref: {ref!r}")
    base = root.resolve()
    target = (base / p).resolve()
    if not target.is_relative_to(base):
        raise ValueError(f"ref escapes root: {ref!r}")
    return target


def inspect_evidence(root: Path, item: dict) -> dict:
    """No subprocesses. Missing files remain 'asserted'; matching bytes are stored+hash-verified."""
    ref = item.get("ref", "")
    claimed = item.get("sha256")
    kind = item.get("kind")
    rc = item.get("rc")
    row = {"kind": kind, "ref": ref, "rc": rc, "asserted_sha256": claimed}
    # A command is a claim, not a portable file: a named log is independent evidence.
    if kind in ("command", "test", "ci"):
        row.update(state="asserted", reason="execution not replayed; command text is not proof of rc=0")
        return row
    try:
        target = repo_path(root, ref)
    except (ValueError, TypeError) as exc:
        row.update(state="asserted", reason=str(exc))
        return row
    if not target.is_file():
        row.update(state="asserted", reason="file missing")
        return row
    raw = target.read_bytes()
    actual = digest(raw)
    row.update(actual_sha256=actual, bytes=len(raw), present=True)
    if not raw:
        row.update(state="stored", reason="empty file has no evidential content")
    elif isinstance(claimed, str) and _SHA.fullmatch(claimed):
        row["state"] = "hash-verified" if claimed == actual else "stored"
        if claimed != actual:
            row["reason"] = "content hash mismatch"
    else:
        row.update(state="stored", reason="no content digest asserted")
    return row


def correction_check(old: dict, new: dict) -> list[str]:
    """A correction is a new append-only entry; do not rewrite old sha/rc/verdict."""
    problems = []
    if new.get("supersedes") != old.get("sha256") or not isinstance(old.get("sha256"), str):
        problems.append("supersedes must equal the full old evidence hash")
    for k in ("author", "reason"):
        if not isinstance(new.get(k), str) or not new[k].strip():
            problems.append(f"{k} required")
    if not isinstance(new.get("evidence"), list) or not new["evidence"]:
        problems.append("correction needs evidence")
    if not isinstance(new.get("verdict"), str) or not new["verdict"].strip():
        problems.append("new verdict required")
    if not isinstance(new.get("supersedes_verdict"), str) or not new["supersedes_verdict"].strip():
        problems.append("supersedes_verdict required to call out historical verdict")
    return problems


def claims_exit(code: str) -> int:
    """not-runnable is UNKNOWN, not SKIP; only observed success is zero."""
    return 0 if code == "OK" else 2 if code in ("UNKNOWN", "MISSING") else 1


def verify_journal(path: Path, *, expected_count=None, external_head=None) -> dict:
    """Strict chained JSONL. Missing/signed-head mismatch is not a successful empty pass.

    external_head may be supplied by a host anchor operator after Ed25519 verification.
    This function cannot authenticate the head's origin by itself.
    """
    if not path.is_file():
        return {"state": "UNKNOWN", "reason": "journal missing", "events": 0}
    raw = path.read_bytes()
    if raw and not raw.endswith(b"\n"):
        return {"state": "INVALID", "reason": "torn tail; no quiescent truncation assumed", "events": 0}
    lines = [line for line in raw.split(b"\n") if line.strip()]
    if not lines:
        return {"state": "EMPTY", "reason": "empty journal is not proof", "events": 0}
    if expected_count is None or external_head is None:
        return {"state": "UNKNOWN", "reason": "external event count and signed head required", "events": len(lines)}
    if isinstance(expected_count, bool) or not isinstance(expected_count, int) or expected_count != len(lines):
        return {"state": "INVALID", "reason": "event count mismatch", "events": len(lines)}
    prev = "genesis"
    for i, line in enumerate(lines, 1):
        try:
            ev = json.loads(line)
        except (UnicodeError, ValueError):
            return {"state": "INVALID", "reason": f"line {i}: not JSON", "events": len(lines)}
        if not isinstance(ev, dict) or set(("prev", "hash", "seq")) - ev.keys():
            return {"state": "INVALID", "reason": f"line {i}: legacy/mixed/unhashed", "events": len(lines)}
        body = {k: v for k, v in ev.items() if k != "hash"}
        try:
            h = digest(json.dumps(body, ensure_ascii=False, sort_keys=True).encode("utf-8"))
        except (TypeError, ValueError):
            return {"state": "INVALID", "reason": f"line {i}: invalid body", "events": len(lines)}
        if ev["prev"] != prev or ev["hash"] != h or isinstance(ev["seq"], bool) or ev["seq"] != i:
            return {"state": "INVALID", "reason": f"line {i}: chain/hash/seq mismatch", "events": len(lines)}
        prev = h
    if isinstance(external_head, str) and SHA.fullmatch(external_head) and external_head == prev:
        return {"state": "HASH-VERIFIED", "reason": "matches externally supplied head; origin not authenticated here", "events": len(lines), "head": prev}
    return {"state": "INVALID", "reason": "signed external head mismatch", "events": len(lines)}


def audit_board(path: Path, root: Path = ROOT) -> dict:
    """Read-only denominator; do not equate stored/file existence with reproduced claims."""
    board = json.loads(path.read_text(encoding="utf-8"))
    rows, counts, seen = [], {}, {}
    for task in board.get("tasks", []):
        tid = task.get("id")
        for e in task.get("evidence", []):
            r = inspect_evidence(root, e)
            r.update(task_id=tid, board_verdict=task.get("verdict"), board_status=task.get("status"))
            rows.append(r)
            counts[r["state"]] = counts.get(r["state"], 0) + 1
            if r.get("actual_sha256"):
                seen.setdefault(r["actual_sha256"], []).append(f'{tid}:{e.get("ref")}')
    for k in ("mismatch",):
        counts.setdefault(k, 0)
    return {"schema": "evidence-truth-audit-v1", "read_only": True,
            "tasks": len(board.get("tasks", [])), "denominator": len(rows), "states": counts,
            "duplicate_content_groups": [v for v in seen.values() if len(v) > 1], "rows": rows}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("audit"); a.add_argument("board", nargs="?", default=str(ROOT / "lab/tasks/board.json")); a.add_argument("--out")
    j = sub.add_parser("journal"); j.add_argument("path"); j.add_argument("--count", type=int); j.add_argument("--head")
    c = sub.add_parser("claims-status"); c.add_argument("status")
    args = p.parse_args(argv)
    if args.cmd == "audit":
        out = audit_board(Path(args.board))
        if args.out:
            target = Path(args.out)
            repo_path(ROOT, args.out) if not target.is_absolute() else None
            target.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({k: v for k, v in out.items() if k != "rows"}, ensure_ascii=False))
        return 0 if not out["states"].get("mismatch") else 1
    if args.cmd == "journal":
        out = verify_journal(Path(args.path), expected_count=args.count, external_head=args.head)
        print(json.dumps(out, ensure_ascii=False)); return 0 if out["state"] == "HASH-VERIFIED" else 1
    out = claims_exit(args.status); print("OK" if out == 0 else "UNKNOWN" if out == 2 else "FAIL"); return out


if __name__ == "__main__":
    raise SystemExit(main())
