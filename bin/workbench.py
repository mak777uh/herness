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


_REGISTRY = Path(__file__).resolve().parent.parent / ".workbench-registry.json"


def _registry_load() -> dict:
    try:
        return json.loads(_REGISTRY.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _registry_save(reg: dict) -> None:
    import os, tempfile
    _REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".workbench-registry.", suffix=".tmp", dir=str(_REGISTRY.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(reg, fh, ensure_ascii=False, indent=2)
            fh.flush(); os.fsync(fh.fileno())
        os.replace(tmp, _REGISTRY)
        try:
            os.chmod(_REGISTRY, 0o600)
        except OSError:
            pass
    finally:
        try:
            if Path(tmp).exists(): os.unlink(tmp)
        except OSError:
            pass


def _ws(root: str) -> wb.Workspace:
    # T-433: only server-side registered snapshot roots are valid. Raw paths,
    # arbitrary directories, and foreign workspaces are refused.
    rp = Path(root).resolve()
    rec = _registry_load().get(str(rp))
    if not isinstance(rec, dict):
        return None  # type: ignore[return-value]
    return wb.Workspace(root=rp, files=dict(rec.get("files", {})), created=str(rec.get("created", "")))


def _require_ws(root: str):
    ws = _ws(root)
    if ws is None:
        return None, {"ok": False, "error": "UNREGISTERED_WORKSPACE", "detail": "snapshot root is not server-registered in this session"}
    return ws, None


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
        rp = ws.root.resolve()
        reg = _registry_load(); reg[str(rp)] = {"files": ws.files, "created": ws.created}
        _registry_save(reg)
        return _out({"ok": True, "root": str(rp), "files": ws.files, "created": ws.created})
    if a.cmd == "close":
        ws, msg = _require_ws(a.ws)
        if ws is None: return _out(msg)
        wb.close_workspace(ws)
        reg = _registry_load(); reg.pop(str(ws.root.resolve()), None); _registry_save(reg)
        return _out({"ok": True, "closed": str(ws.root)})
    if a.cmd == "read":
        ws, msg = _require_ws(a.ws)
        if ws is None: return _out(msg)
        return _out(ws.read(a.rel))
    if a.cmd in ("dry-run", "apply"):
        try:
            d = _load(a.patch)
            patch = wb.PatchProposal(**d)
        except (TypeError, ValueError, OSError) as exc:
            return _out({"ok": False, "error": "INVALID_PATCH", "detail": type(exc).__name__})
        ws, msg = _require_ws(a.ws)
        if ws is None: return _out(msg)
        return _out(wb.dry_run(ws, patch) if a.cmd == "dry-run" else wb.apply_patch(ws, patch))
    if a.cmd == "rollback":
        try:
            applied = _load(a.applied)
        except (ValueError, OSError) as exc:
            return _out({"ok": False, "error": "INVALID_ROLLBACK", "detail": type(exc).__name__})
        rb_tok = applied.get("rollback") if isinstance(applied, dict) else None
        tok_root = str((rb_tok or {}).get("root", ""))
        ws, msg = _require_ws(str(a.ws) if tok_root == "" else tok_root)
        if ws is None: return _out(msg)
        # T-433: rollback token must belong to the registered workspace supplied by caller.
        if tok_root != "" and Path(tok_root).resolve() != Path(a.ws).resolve():
            return _out({"ok": False, "error": "WORKSPACE_MISMATCH", "detail": "applied token root differs from supplied workspace"})
        return _out(wb.rollback(applied))
    if a.cmd == "test":
        ws, msg = _require_ws(a.ws)
        if ws is None: return _out(msg)
        return _out(wb.run_tests(ws, ["python", a.test_rel], timeout_s=a.timeout))
    if a.cmd == "verify":
        ws, msg = _require_ws(a.ws)
        if ws is None: return _out(msg)
        try:
            exp = _load(a.expected)
        except (ValueError, OSError) as exc:
            return _out({"ok": False, "error": "INVALID_EXPECTED", "detail": type(exc).__name__})
        tc = ["python", a.test] if a.test else None
        return _out(wb.verify(ws, exp, test_command=tc))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
