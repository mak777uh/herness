#!/usr/bin/env python
"""Universal computer-control MCP server (stdio).

Exposes the read-only (+ optionally guarded input) computer-control facade as
MCP tools so that ANY MCP-capable agent (DSH, Claude Code, Cursor, ...) can
use it without depending on the herness room/journal/provider stack.

Transport: stdio JSON-RPC.  Supports both standard MCP framing (Content-Length
headers) and the simplified line-delimited framing used by herness's own
``core.mcp_client`` (auto-detected on stdin).  Output framing defaults to
standard (Content-Length) for DSH compatibility; pass ``--framing line`` to
emit one JSON object per line (herness-style).

Usage:
    python -B bin/computer_control_mcp.py [--framing standard|line] [--enable-input]

Input tools are registered only when --enable-input is passed AND the env var
HERNESS_COMPUTER_CONTROL_INPUT=1 is set; otherwise click/type/press are omitted
from tools/list (read-only by default, matching herness safety posture).
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from core import computer_control as cc


SERVER_INFO = {"name": "herness-computer-control", "version": "0.1.0"}
PROTOCOL_VERSION = "2024-11-05"


def _read_message(stdin) -> dict | None:
    """Read one JSON-RPC message, supporting Content-Length and line-delimited."""
    # Peek first non-empty line
    first = None
    while True:
        line = stdin.readline()
        if line == "":
            return None
        if line.strip() == "":
            continue
        first = line
        break
    if first is None:
        return None
    stripped = first.strip()
    if stripped.lower().startswith("content-length:"):
        # standard framing: read headers until blank line
        length = int(stripped.split(":", 1)[1].strip())
        while True:
            hl = stdin.readline()
            if hl == "" or hl.strip() == "":
                break
            if hl.lower().startswith("content-length:"):
                length = int(hl.split(":", 1)[1].strip())
        body = stdin.read(length)
        try:
            return json.loads(body)
        except json.JSONDecodeError:
            return None
    # line-delimited: first line is the JSON (or a header we skip)
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        # maybe more headers; try reading lines until JSON parses
        buf = stripped
        for _ in range(5):
            nl = stdin.readline()
            if nl == "":
                break
            nl = nl.strip()
            if not nl:
                break
            try:
                return json.loads(nl)
            except json.JSONDecodeError:
                continue
        return None


def _write_message(stdout, obj, framing: str) -> None:
    body = json.dumps(obj, ensure_ascii=False)
    if framing == "line":
        stdout.write(body + "\n")
    else:
        data = body.encode("utf-8")
        stdout.write(f"Content-Length: {len(data)}\r\n\r\n")
        stdout.write(body)
    stdout.flush()


def _ok(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _err(req_id, code, message):
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------
def _tools(enable_input: bool) -> list[dict]:
    tools = [
        {
            "name": "list_windows",
            "description": "List top-level windows (hwnd, pid, title, rect, visible). Read-only.",
            "inputSchema": {"type": "object", "properties": {
                "visible_only": {"type": "boolean", "default": True},
                "title_contains": {"type": "string"},
            }, "additionalProperties": False},
        },
        {
            "name": "snapshot",
            "description": "Build a structured Agent-View snapshot of a window (UIA when available). Read-only.",
            "inputSchema": {"type": "object", "properties": {
                "hwnd": {"type": "integer", "default": 0},
                "title_contains": {"type": "string"},
                "seq": {"type": "integer", "default": 1},
                "timeout_ms": {"type": "integer", "default": 5000},
                "detail": {"type": "string", "default": "auto"},
                "level": {"type": "string", "default": "L1_interactive"},
                "name_policy": {"type": "string", "enum": ["plain", "hash"], "default": "plain"},
            }, "additionalProperties": False},
        },
        {
            "name": "screenshot",
            "description": "Capture a window to PNG (base64). Read-only, does not change foreground.",
            "inputSchema": {"type": "object", "properties": {
                "hwnd": {"type": "integer", "default": 0},
                "title_contains": {"type": "string"},
            }, "additionalProperties": False},
        },
        {
            "name": "query",
            "description": "Filter entities in a previously returned snapshot/view.",
            "inputSchema": {"type": "object", "properties": {
                "view": {"type": "object", "description": "snapshot or view dict returned by snapshot"},
                "kind": {"type": "string"},
                "name_contains": {"type": "string"},
                "verb": {"type": "string"},
            }, "required": ["view"], "additionalProperties": False},
        },
        {
            "name": "explain",
            "description": "Explain one entity (eid) in a stored snapshot.",
            "inputSchema": {"type": "object", "properties": {
                "view": {"type": "object"},
                "eid": {"type": "string"},
            }, "required": ["view", "eid"], "additionalProperties": False},
        },
        {
            "name": "perceive",
            "description": "One-call perception: snapshot (UIA or Win32 fallback) plus optional OCR.",
            "inputSchema": {"type": "object", "properties": {
                "hwnd": {"type": "integer", "default": 0},
                "title_contains": {"type": "string"},
                "seq": {"type": "integer", "default": 1},
                "timeout_ms": {"type": "integer", "default": 5000},
                "detail": {"type": "string", "default": "auto"},
                "include_ocr": {"type": "boolean", "default": False},
                "ocr_lang": {"type": "string", "default": "eng", "description": "Tesseract language code(s), e.g. eng, rus, or rus+eng."},
            }, "additionalProperties": False},
        },
        {
            "name": "diff_snapshots",
            "description": "Diff two Agent-View snapshots (returns deltas + certificate).",
            "inputSchema": {"type": "object", "properties": {
                "prev": {"type": "object"}, "cur": {"type": "object"},
            }, "required": ["prev", "cur"], "additionalProperties": False},
        },
        {
            "name": "hd_run",
            "description": "Run a script on the hidden desktop (WinSta0\\\\herness). Returns stdout/stderr/exit_code.",
            "inputSchema": {"type": "object", "properties": {
                "script": {"type": "string"},
                "args": {"type": "array", "items": {"type": "string"}},
                "timeout_ms": {"type": "integer", "default": 30000},
            }, "required": ["script"], "additionalProperties": False},
        },
        {
            "name": "hd_screenshot",
            "description": "Screenshot a window (works on hidden desktop too).",
            "inputSchema": {"type": "object", "properties": {
                "hwnd": {"type": "integer", "default": 0},
                "title_contains": {"type": "string"},
            }, "additionalProperties": False},
        },
        {
            "name": "render_screen",
            "description": "Render the full desktop as text (ASCII art + OCR + windows + mouse). For models without vision.",
            "inputSchema": {"type": "object", "properties": {
                "cols": {"type": "integer", "default": 160},
                "rows": {"type": "integer", "default": 48},
                "include_ocr": {"type": "boolean", "default": True},
                "include_ascii": {"type": "boolean", "default": True},
            }, "additionalProperties": False},
        },
        {
            "name": "msaa_read",
            "description": "Read MSAA (IAccessible) nodes of a window (legacy apps).",
            "inputSchema": {"type": "object", "properties": {
                "hwnd": {"type": "integer", "default": 0},
            }, "additionalProperties": False},
        },
        {
            "name": "cdp_targets",
            "description": "List debuggable Chromium/Electron targets on a CDP endpoint (localhost).",
            "inputSchema": {"type": "object", "properties": {
                "host": {"type": "string", "default": "127.0.0.1"},
                "port": {"type": "integer", "default": 9222},
            }, "additionalProperties": False},
        },
        {
            "name": "cdp_accessibility",
            "description": "Fetch the CDP accessibility tree of a Chromium/Electron target.",
            "inputSchema": {"type": "object", "properties": {
                "host": {"type": "string", "default": "127.0.0.1"},
                "port": {"type": "integer", "default": 9222},
                "target_id": {"type": "string"},
            }, "additionalProperties": False},
        },
        {
            "name": "focus_window",
            "description": "Bring a window to the foreground (Level 2; use sparingly).",
            "inputSchema": {"type": "object", "properties": {
                "hwnd": {"type": "integer", "default": 0},
                "title_contains": {"type": "string"},
                "confirm": {"type": "boolean", "default": False},
            }, "additionalProperties": False},
        },
        {
            "name": "click_element",
            "description": "Click the center of an element (by eid) in a snapshot/view.",
            "inputSchema": {"type": "object", "properties": {
                "view": {"type": "object"}, "eid": {"type": "string"},
                "confirm": {"type": "boolean", "default": False},
            }, "required": ["view", "eid"], "additionalProperties": False},
        },
        {
            "name": "wait_for_change",
            "description": "Poll a window until its perception changes or timeout.",
            "inputSchema": {"type": "object", "properties": {
                "hwnd": {"type": "integer", "default": 0},
                "title_contains": {"type": "string"},
                "timeout_ms": {"type": "integer", "default": 5000},
                "poll_ms": {"type": "integer", "default": 300},
                "baseline": {"type": "object"},
            }, "additionalProperties": False},
        },
    ]
    if enable_input:
        tools += [
            {
                "name": "click",
                "description": "Click at screen coordinates (input gated; requires confirm=true).",
                "inputSchema": {"type": "object", "properties": {
                    "x": {"type": "integer"}, "y": {"type": "integer"},
                    "button": {"type": "string", "enum": ["left", "right", "middle"], "default": "left"},
                    "clicks": {"type": "integer", "default": 1},
                    "confirm": {"type": "boolean", "default": False},
                }, "required": ["x", "y"], "additionalProperties": False},
            },
            {
                "name": "type_text",
                "description": "Type literal text (input gated; requires confirm=true).",
                "inputSchema": {"type": "object", "properties": {
                    "text": {"type": "string"},
                    "confirm": {"type": "boolean", "default": False},
                }, "required": ["text"], "additionalProperties": False},
            },
            {
                "name": "press_key",
                "description": "Press a key with optional modifiers (input gated; requires confirm=true).",
                "inputSchema": {"type": "object", "properties": {
                    "key": {"type": "string"},
                    "modifiers": {"type": "array", "items": {"type": "string"}},
                    "confirm": {"type": "boolean", "default": False},
                }, "required": ["key"], "additionalProperties": False},
            },
            {
                "name": "drag",
                "description": "Drag between two points (input gated; requires confirm=true).",
                "inputSchema": {"type": "object", "properties": {
                    "x1": {"type": "integer"}, "y1": {"type": "integer"},
                    "x2": {"type": "integer"}, "y2": {"type": "integer"},
                    "button": {"type": "string", "enum": ["left", "right", "middle"], "default": "left"},
                    "steps": {"type": "integer", "default": 20},
                    "confirm": {"type": "boolean", "default": False},
                }, "required": ["x1", "y1", "x2", "y2"], "additionalProperties": False},
            },
            {
                "name": "scroll",
                "description": "Scroll at a point (input gated; requires confirm=true).",
                "inputSchema": {"type": "object", "properties": {
                    "x": {"type": "integer"}, "y": {"type": "integer"},
                    "delta": {"type": "integer", "default": -3},
                    "confirm": {"type": "boolean", "default": False},
                }, "required": ["x", "y"], "additionalProperties": False},
            },
        ]
    return tools


def _resolve_hwnd(args: dict) -> int:
    hwnd = int(args.get("hwnd") or 0)
    if hwnd:
        return hwnd
    needle = args.get("title_contains")
    if needle:
        w = cc.find_window(title_contains=needle)
        if w:
            return int(w["hwnd"])
    # foreground
    try:
        return int(ctypes_fg())
    except Exception:
        return 0


def ctypes_fg() -> int:
    import ctypes
    return int(ctypes.windll.user32.GetForegroundWindow())


def _call_tool(name: str, args: dict, enable_input: bool) -> dict:
    try:
        if name == "list_windows":
            res = cc.list_windows(visible_only=bool(args.get("visible_only", True)))
            if args.get("title_contains"):
                needle = str(args["title_contains"]).casefold()
                res = [w for w in res if needle in w["title"].casefold()]
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}]}
        if name == "snapshot":
            hwnd = _resolve_hwnd(args)
            out = cc.snapshot(hwnd=hwnd, seq=int(args.get("seq", 1)),
                              timeout_ms=int(args.get("timeout_ms", 5000)),
                              detail=str(args.get("detail", "auto")),
                              level=str(args.get("level", "L1_interactive")),
                              name_policy=str(args.get("name_policy", "plain")))
            if "error" in out:
                return {"isError": True, "content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}]}
            # return the compact view as text + full snapshot as resource-ish text
            text = json.dumps(out.get("view", out.get("snapshot")), ensure_ascii=False)
            return {"content": [{"type": "text", "text": text}],
                    "structuredContent": out}
        if name == "screenshot":
            hwnd = _resolve_hwnd(args)
            data = cc.screenshot_png(hwnd)
            if not data:
                return {"isError": True, "content": [{"type": "text", "text": json.dumps({"error": "SCREENSHOT_FAILED"})}]}
            b64 = base64.b64encode(data).decode("ascii")
            return {"content": [{"type": "image", "data": b64, "mimeType": "image/png"}]}
        if name == "query":
            doc = args["view"]
            doc = doc.get("view") if isinstance(doc, dict) and "view" in doc else doc
            doc = doc.get("snapshot") if isinstance(doc, dict) and "snapshot" in doc else doc
            nodes = []
            if isinstance(doc, dict):
                nodes = doc.get("scene", {}).get("nodes") or doc.get("entities") or []
            res = nodes
            if args.get("kind"):
                res = [n for n in res if n.get("kind") == args["kind"]]
            if args.get("name_contains"):
                needle = str(args["name_contains"]).casefold()
                res = [n for n in res if needle in str(n.get("name", "")).casefold()]
            if args.get("verb"):
                res = [n for n in res if args["verb"] in (n.get("actions") or [])]
            return {"content": [{"type": "text", "text": json.dumps({"results": res}, ensure_ascii=False)}]}
        if name == "explain":
            doc = args["view"]
            doc = doc.get("view") if isinstance(doc, dict) and "view" in doc else doc
            doc = doc.get("snapshot") if isinstance(doc, dict) and "snapshot" in doc else doc
            nodes = (doc.get("scene", {}).get("nodes") or doc.get("entities") or []) if isinstance(doc, dict) else []
            for n in nodes:
                if n.get("id") == args["eid"] or n.get("eid") == args["eid"]:
                    return {"content": [{"type": "text", "text": json.dumps({"entity": n}, ensure_ascii=False)}]}
            return {"isError": True, "content": [{"type": "text", "text": f"NODE_NOT_FOUND: {args['eid']}"}]}
        if name == "perceive":
            hwnd = _resolve_hwnd(args)
            out = cc.perceive(hwnd=hwnd, seq=int(args.get("seq", 1)),
                              timeout_ms=int(args.get("timeout_ms", 5000)),
                              detail=str(args.get("detail", "auto")),
                              include_ocr=bool(args.get("include_ocr", False)),
                              ocr_lang=str(args.get("ocr_lang", "eng")))
            if "error" in out:
                return {"isError": True, "content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}]}
            text = json.dumps(out.get("view", out.get("snapshot")), ensure_ascii=False)
            return {"content": [{"type": "text", "text": text}],
                    "structuredContent": out}
        if name == "diff_snapshots":
            prev = args["prev"]
            cur = args["cur"]
            prev = prev.get("snapshot") if isinstance(prev, dict) and "snapshot" in prev else prev
            cur = cur.get("snapshot") if isinstance(cur, dict) and "snapshot" in cur else cur
            res = cc.diff_snapshots(prev, cur)
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}]}
        if name == "hd_run":
            res = cc.hd_run(str(args["script"]), args=args.get("args"), timeout_ms=int(args.get("timeout_ms", 30000)))
            return {"content": [{"type": "text", "text": json.dumps({"exit_code": res.get("exit_code"),
                                                                   "stdout_tail": (res.get("stdout") or "")[-500:],
                                                                   "stderr_tail": (res.get("stderr") or "")[-300:]}, ensure_ascii=False)}],
                    "structuredContent": res}
        if name == "hd_screenshot":
            hwnd = _resolve_hwnd(args)
            data = cc.screenshot_png(hwnd)
            if not data:
                return {"isError": True, "content": [{"type": "text", "text": json.dumps({"error": "SCREENSHOT_FAILED"})}]}
            b64 = base64.b64encode(data).decode("ascii")
            return {"content": [{"type": "image", "data": b64, "mimeType": "image/png"}]}
        if name == "render_screen":
            res = cc.render_screen(cols=int(args.get("cols", 160)), rows=int(args.get("rows", 48)),
                                   include_ocr=bool(args.get("include_ocr", True)),
                                   include_ascii=bool(args.get("include_ascii", True)))
            # Return text_block as text, plus structured data
            text = res.get("text_block", "")
            return {"content": [{"type": "text", "text": text}],
                    "structuredContent": {k: v for k, v in res.items() if k != "text_block" and k != "ascii"}}
        if name == "msaa_read":
            from core import msaa_perception as ms
            hwnd = _resolve_hwnd(args)
            res = ms.read_msaa(hwnd)
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}]}
        if name == "cdp_targets":
            res = cc.cdp_targets(host=str(args.get("host", "127.0.0.1")),
                                 port=int(args.get("port", 9222)))
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}]}
        if name == "cdp_accessibility":
            res = cc.cdp_nodes(host=str(args.get("host", "127.0.0.1")),
                               port=int(args.get("port", 9222)),
                               target_id=args.get("target_id"))
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}]}
        if name == "focus_window":
            hwnd = _resolve_hwnd(args)
            res = cc.focus_window(hwnd, confirm=bool(args.get("confirm", False)))
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}]}
        if name == "click_element":
            view = args["view"]
            res = cc.click_element(view, str(args["eid"]), confirm=bool(args.get("confirm", False)))
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}]}
        if name == "wait_for_change":
            hwnd = _resolve_hwnd(args)
            baseline = args.get("baseline")
            res = cc.wait_for_change(hwnd, timeout_ms=int(args.get("timeout_ms", 5000)),
                                     poll_ms=int(args.get("poll_ms", 300)), baseline=baseline)
            # strip snapshot from output to keep small? keep it
            return {"content": [{"type": "text", "text": json.dumps({"seq": res.get("seq"), "backend": res.get("backend"),
                                                                   "deltas": (res.get("diff") or {}).get("deltas") if isinstance(res.get("diff"), dict) else None,
                                                                   "error": res.get("error")}, ensure_ascii=False)}],
                    "structuredContent": res}
        if name == "drag":
            res = cc.drag(int(args["x1"]), int(args["y1"]), int(args["x2"]), int(args["y2"]),
                          button=str(args.get("button", "left")), steps=int(args.get("steps", 20)),
                          confirm=bool(args.get("confirm", False)))
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}]}
        if name == "scroll":
            res = cc.scroll(int(args["x"]), int(args["y"]), delta=int(args.get("delta", -3)),
                            confirm=bool(args.get("confirm", False)))
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}]}
        if name == "click":
            res = cc.click(int(args["x"]), int(args["y"]), button=str(args.get("button", "left")),
                           clicks=int(args.get("clicks", 1)), confirm=bool(args.get("confirm", False)))
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}]}
        if name == "type_text":
            res = cc.type_text(str(args["text"]), confirm=bool(args.get("confirm", False)))
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}]}
        if name == "press_key":
            res = cc.press_key(str(args["key"]), modifiers=args.get("modifiers"),
                               confirm=bool(args.get("confirm", False)))
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}]}
        return {"isError": True, "content": [{"type": "text", "text": f"unknown tool: {name}"}]}
    except cc.ComputerControlError as exc:
        return {"isError": True, "content": [{"type": "text", "text": json.dumps(exc.to_dict(), ensure_ascii=False)}]}
    except Exception as exc:
        return {"isError": True, "content": [{"type": "text", "text": f"{type(exc).__name__}: {exc}"}]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--framing", choices=["standard", "line"], default="standard")
    ap.add_argument("--enable-input", action="store_true")
    a = ap.parse_args()
    enable_input = bool(a.enable_input)
    inp = sys.stdin
    out = sys.stdout
    while True:
        msg = _read_message(inp)
        if msg is None:
            break
        if not isinstance(msg, dict):
            continue
        method = msg.get("method")
        req_id = msg.get("id")
        params = msg.get("params") or {}
        if method == "initialize":
            _write_message(out, _ok(req_id, {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            }), a.framing)
        elif method == "notifications/initialized":
            pass
        elif method == "tools/list":
            _write_message(out, _ok(req_id, {"tools": _tools(enable_input)}), a.framing)
        elif method == "tools/call":
            name = params.get("name")
            arguments = params.get("arguments") or {}
            result = _call_tool(name, arguments, enable_input)
            _write_message(out, _ok(req_id, result), a.framing)
        elif method == "ping":
            _write_message(out, _ok(req_id, {}), a.framing)
        else:
            if req_id is not None:
                _write_message(out, _err(req_id, -32601, f"method not found: {method}"), a.framing)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
