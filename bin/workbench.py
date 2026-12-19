#!/usr/bin/env python3
"""T-427 Code Workbench R0 CLI.

Usage (every subcommand prints one JSON object to stdout):
  workbench.py snapshot <dir>
  workbench.py read     <ws> <relpath>
  workbench.py dry-run  <ws> <patch.json>
  workbench.py apply    <ws> <patch.json>
  workbench.py rollback <ws> <applied.json>
  workbench.py test     <ws> <test_rel> [--timeout SEC]
  workbench.py verify   <ws> <expected.json> [--test <test_rel>]
  workbench.py close    <ws>

A <ws> is the "root" value returned by snapshot.  Patches and expected
snapshots are JSON files; apply prints a rollback token you can feed back to
rollback (it is only valid for the same workspace root).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import workbench as wb  # noqa: E402


def _out(obj: object) -> int:
    print(json.dumps(obj, ensure_ascii=False))
    return 0 if isinstance(obj, dict) and obj.get("ok") else 1


def _ws(root: str) -> wb.Workspace:
    return wb.Workspace(root=Path(root), files={}, created="")


def _load(p: str) -> dict:
    return json.loads(Path(p).read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="workbench")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("snapshot")
    p.add_argument("source")
    p = sub.add_parser("read")
    p.add_argument("ws")
    p.add_argument("rel")
    p = sub.add_parser("dry-run")
    p.add_argument("ws")
    p.add_argument("patch")
    p = sub.add_parser("apply")
    p.add_argument("ws")
    p.add_argument("patch")
    p = sub.add_parser("rollback")
    p.add_argument("ws")
    p.add_argument("applied")
    p = sub.add_parser("test")
    p.add_argument("ws")
    p.add_argument("test_rel")
    p.add_argument("--timeout", type=float, default=wb.DEFAULT_TIMEOUT_S)
    p = sub.add_parser("verify")
    p.add_argument("ws")
    p.add_argument("expected")
    p.add_argument("--test", default=None)
    p = sub.add_parser("close")
    p.add_argument("ws")
    a = ap.parse_args(argv)

    if a.cmd == "snapshot":
        ws = wb.snapshot(a.source)
        if not isinstance(ws, wb.Workspace):
            return _out(ws)
        return _out({"ok": True, "root": str(ws.root), "files": ws.files, "created": ws.created})
    if a.cmd == "close":
        ws = _ws(a.ws)
        wb.close_workspace(ws)
        return _out({"ok": True, "closed": str(ws.root)})
    if a.cmd == "read":
        return _out(_ws(a.ws).read(a.rel))
    if a.cmd in ("dry-run", "apply"):
        try:
            d = _load(a.patch)
            patch = wb.PatchProposal(**d)
        except (TypeError, ValueError, OSError) as exc:
            return _out({"ok": False, "error": "INVALID_PATCH", "detail": type(exc).__name__})
        ws = _ws(a.ws)
        return _out(wb.dry_run(ws, patch) if a.cmd == "dry-run" else wb.apply_patch(ws, patch))
    if a.cmd == "rollback":
        try:
            applied = _load(a.applied)
        except (ValueError, OSError) as exc:
            return _out({"ok": False, "error": "INVALID_ROLLBACK", "detail": type(exc).__name__})
        return _out(wb.rollback(applied))
    if a.cmd == "test":
        return _out(wb.run_tests(_ws(a.ws), ["python", a.test_rel], timeout_s=a.timeout))
    if a.cmd == "verify":
        try:
            exp = _load(a.expected)
        except (ValueError, OSError) as exc:
            return _out({"ok": False, "error": "INVALID_EXPECTED", "detail": type(exc).__name__})
        tc = ["python", a.test] if a.test else None
        return _out(wb.verify(_ws(a.ws), exp, test_command=tc))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
