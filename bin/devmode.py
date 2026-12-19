#!/usr/bin/env python3
"""T-252 dev-mode R0 CLI: call the capability-gated dev tools from a shell.

Usage:
    python bin/devmode.py tools
    python bin/devmode.py call <tool> <json-args> [--root DIR]
    python bin/devmode.py demo [--root DIR]

Requires HERNESS_DEV_MODE=1 in the environment (explicit owner opt-in).
Without it every call returns typed DEV_MODE_OFF with exit code 2.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from devmode.registry import (  # noqa: E402
    DEV_MODE_ENV,
    DEV_TOOL_NAMES,
    dev_mode_from_env,
    dev_specs,
    dispatch_dev,
)


def _print(out) -> int:
    text = out.text
    sys.stdout.write(text + ("\n" if not text.endswith("\n") else ""))
    return out.exit_code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="devmode", description="T-252 dev-mode R0 CLI")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("tools", help="list dev tools and capability state")
    c = sub.add_parser("call", help="dispatch one dev tool call")
    c.add_argument("tool")
    c.add_argument("args", nargs="?", default="{}", help="JSON object of arguments")
    c.add_argument("--root", default=str(ROOT))
    d = sub.add_parser("demo", help="end-to-end smoke in a temp root")
    d.add_argument("--root", default="")
    args = parser.parse_args(argv)
    on = dev_mode_from_env()
    if args.cmd == "tools":
        names = dev_specs()
        print(json.dumps({"dev_mode": on, "env": DEV_MODE_ENV, "tools": list(DEV_TOOL_NAMES),
                          "registered": [t["function"]["name"] for t in names] if on else [],
                          "partial": ["web_search"]}, ensure_ascii=False))
        return 0
    if args.cmd == "call":
        try:
            payload = json.loads(args.args)
        except json.JSONDecodeError as exc:
            print(json.dumps({"ok": False, "error": "INVALID_REQUEST", "message": f"args must be JSON: {exc}"}))
            return 2
        if not isinstance(payload, dict):
            print(json.dumps({"ok": False, "error": "INVALID_REQUEST", "message": "args must be a JSON object"}))
            return 2
        return _print(dispatch_dev(Path(args.root), args.tool, payload, dev_mode=on))
    if args.cmd == "demo":
        root = Path(args.root) if args.root else Path(ROOT) / ".herness-dev-demo"
        return _demo(root, on)
    parser.print_help()
    return 0


def _demo(root: Path, on: bool) -> int:
    root.mkdir(parents=True, exist_ok=True)
    print("dev_mode=", on)
    steps = []
    # 1) create
    r = dispatch_dev(root, "workspace_write", {"action": "create", "path": "hello.py",
                                               "content": "print('hello')\n"}, dev_mode=on)
    print("[workspace_write create]", r.exit_code, r.text)
    steps.append(r.ok)
    if not r.ok:
        return 2 if r.exit_code == 2 else 1
    h = json.loads(r.text).get("new_hash") or json.loads(r.text).get("base_hash")
    print("hash=", h)
    # 2) patch dry-run then apply
    r2 = dispatch_dev(root, "workspace_write", {"action": "patch", "path": "hello.py", "base_hash": h,
                                                "hunks": [{"find": "hello", "replace": "hi"}], "dry_run": True},
                      dev_mode=on)
    print("[workspace_write patch dry_run]", r2.exit_code, r2.text[:400])
    r3 = dispatch_dev(root, "workspace_write", {"action": "patch", "path": "hello.py", "base_hash": h,
                                                "hunks": [{"find": "hello", "replace": "hi"}]}, dev_mode=on)
    print("[workspace_write patch]", r3.exit_code, r3.text[:200])
    # 3) code_workbench snapshot -> run_tests
    src = root / "demo-src"
    src.mkdir(exist_ok=True)
    (src / "test_ok.py").write_text("def test_ok():\n    assert 1 + 1 == 2\n\n"
                                    "if __name__ == '__main__':\n    test_ok()\n    print('DEMO_OK')\n",
                                    encoding="utf-8")
    r4 = dispatch_dev(root, "code_workbench", {"action": "snapshot", "source": str(src)}, dev_mode=on)
    print("[code_workbench snapshot]", r4.exit_code, r4.text)
    ws_id = json.loads(r4.text).get("ws_id") if r4.ok else None
    if ws_id:
        r5 = dispatch_dev(root, "code_workbench", {"action": "run_tests", "ws_id": ws_id,
                                                    "command": ["python", "test_ok.py"]}, dev_mode=on)
        print("[code_workbench run_tests]", r5.exit_code, r5.text[:500])
        steps.append(r5.ok)
    return 0 if all(steps) else 1


if __name__ == "__main__":
    raise SystemExit(main())
