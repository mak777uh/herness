"""Tests for the universal computer-control MCP server (offline, no OS input).

Run: python -B -m unittest tests.test_computer_control_mcp -v
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BIN = ROOT / "bin" / "computer_control_mcp.py"
spec = importlib.util.spec_from_file_location("computer_control_mcp", BIN)
mcp = importlib.util.module_from_spec(spec)
# avoid running main
spec.loader.exec_module(mcp)

from core import computer_control as cc  # noqa: E402


class FramingTests(unittest.TestCase):
    def test_write_standard_roundtrip(self):
        buf = io.StringIO()
        mcp._write_message(buf, {"jsonrpc": "2.0", "id": 1, "result": {"ok": True}}, "standard")
        out = buf.getvalue()
        self.assertIn("Content-Length:", out)
        self.assertIn("\r\n\r\n", out)
        # parse back
        header, body = out.split("\r\n\r\n", 1)
        length = int(header.split(":", 1)[1].strip())
        self.assertEqual(length, len(body.encode("utf-8")))
        self.assertEqual(json.loads(body)["result"]["ok"], True)

    def test_write_line(self):
        buf = io.StringIO()
        mcp._write_message(buf, {"a": 1}, "line")
        self.assertEqual(buf.getvalue().strip(), '{"a": 1}')

    def test_read_line_delimited(self):
        stream = io.StringIO('{"jsonrpc":"2.0","id":1,"method":"ping"}\n')
        msg = mcp._read_message(stream)
        self.assertEqual(msg["method"], "ping")

    def test_read_standard(self):
        body = '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'
        frame = f"Content-Length: {len(body.encode())}\r\n\r\n{body}"
        stream = io.StringIO(frame)
        msg = mcp._read_message(stream)
        self.assertEqual(msg["id"], 2)
        self.assertEqual(msg["method"], "tools/list")

    def test_read_empty_returns_none(self):
        self.assertIsNone(mcp._read_message(io.StringIO("")))


class ToolCatalogTests(unittest.TestCase):
    def test_readonly_tools_present(self):
        tools = mcp._tools(False)
        names = {t["name"] for t in tools}
        self.assertIn("list_windows", names)
        self.assertIn("snapshot", names)
        self.assertIn("screenshot", names)
        self.assertIn("query", names)
        self.assertIn("explain", names)
        self.assertNotIn("click", names)
        self.assertNotIn("type_text", names)

    def test_input_tools_present_when_enabled(self):
        tools = mcp._tools(True)
        names = {t["name"] for t in tools}
        self.assertIn("click", names)
        self.assertIn("type_text", names)
        self.assertIn("press_key", names)

    def test_schemas_have_type(self):
        for t in mcp._tools(True):
            self.assertEqual(t["inputSchema"].get("type"), "object")


class DispatchTests(unittest.TestCase):
    def test_list_windows_dispatch(self):
        # monkeypatch cc.list_windows
        orig = cc.list_windows
        cc.list_windows = lambda visible_only=True: [{"hwnd": 1, "title": "X"}]
        try:
            res = mcp._call_tool("list_windows", {"visible_only": True}, False)
            self.assertFalse(res.get("isError"))
            txt = res["content"][0]["text"]
            self.assertIn('"hwnd": 1', txt)
        finally:
            cc.list_windows = orig

    def test_perceive_passes_ocr_language(self):
        orig = cc.perceive
        calls = {}
        def fake_perceive(hwnd, **kwargs):
            calls.update(hwnd=hwnd, **kwargs)
            return {"snapshot": {"seq": 1}}
        cc.perceive = fake_perceive
        try:
            res = mcp._call_tool(
                "perceive",
                {"hwnd": 42, "include_ocr": True, "ocr_lang": "rus+eng"},
                False,
            )
            self.assertFalse(res.get("isError"))
            self.assertEqual(calls["hwnd"], 42)
            self.assertEqual(calls["ocr_lang"], "rus+eng")
        finally:
            cc.perceive = orig

    def test_unknown_tool(self):
        res = mcp._call_tool("nope", {}, False)
        self.assertTrue(res.get("isError"))

    def test_click_gated_without_env(self):
        # ensure env not set
        os.environ.pop(cc.INPUT_ENV, None)
        res = mcp._call_tool("click", {"x": 1, "y": 2, "confirm": True}, True)
        self.assertTrue(res.get("isError"))
        self.assertIn("INPUT_DISABLED", res["content"][0]["text"])

    def test_type_text_requires_confirm(self):
        os.environ[cc.INPUT_ENV] = "1"
        try:
            res = mcp._call_tool("type_text", {"text": "hi", "confirm": False}, True)
            self.assertTrue(res.get("isError"))
            self.assertIn("INPUT_DISABLED", res["content"][0]["text"])
        finally:
            os.environ.pop(cc.INPUT_ENV, None)

    def test_hd_run_dispatch(self):
        orig = cc.hd_run
        cc.hd_run = lambda script, args=None, timeout_ms=30000: {"exit_code": 0, "stdout": "ok", "stderr": "", "duration_ms": 1.0}
        try:
            res = mcp._call_tool("hd_run", {"script": "test.py"}, False)
            self.assertFalse(res.get("isError"))
            self.assertIn('"exit_code": 0', res["content"][0]["text"])
        finally:
            cc.hd_run = orig

    def test_render_screen_dispatch(self):
        orig = cc.render_screen
        cc.render_screen = lambda **kw: {"screen": [100, 100], "mouse": [50, 50], "ocr": [], "ocr_count": 0,
                                        "windows": [], "ascii": "XX", "text_block": "=== SCREEN ===\n=== END ==="}
        try:
            res = mcp._call_tool("render_screen", {}, False)
            self.assertFalse(res.get("isError"))
            self.assertIn("SCREEN", res["content"][0]["text"])
        finally:
            cc.render_screen = orig
        view = {"view": {"entities": [{"eid": "e1", "kind": "button", "name": "Save",
                                       "name_norm": "save", "rect": [0, 0, 10, 10],
                                       "caps": [], "state": {}}], "capabilities": []}}
        res = mcp._call_tool("query", {"view": view, "name_contains": "save"}, False)
        self.assertFalse(res.get("isError"))
        self.assertIn("e1", res["content"][0]["text"])

    def test_click_element_dispatch(self):
        view = {"view": {"scene": {"nodes": [{"id": "n1", "bounds": [10, 20, 30, 40]}]}}}
        orig = cc.click
        cc.click = lambda x, y, **kw: {"clicked": [x, y]}
        try:
            res = mcp._call_tool("click_element", {"view": view, "eid": "n1", "confirm": True}, True)
            self.assertFalse(res.get("isError"))
            self.assertIn("25", res["content"][0]["text"])  # center x=10+15=25
        finally:
            cc.click = orig

    def test_focus_window_dispatch(self):
        orig = cc.focus_window
        calls = {}
        def fake_focus(hwnd, *, confirm=False):
            calls.update(hwnd=hwnd, confirm=confirm)
            return {"focused": hwnd, "verified": True}
        cc.focus_window = fake_focus
        try:
            res = mcp._call_tool("focus_window", {"hwnd": 42, "confirm": True}, False)
            self.assertFalse(res.get("isError"))
            self.assertEqual(calls, {"hwnd": 42, "confirm": True})
        finally:
            cc.focus_window = orig

    def test_drag_gated_without_env(self):
        os.environ.pop(cc.INPUT_ENV, None)
        res = mcp._call_tool("drag", {"x1": 0, "y1": 0, "x2": 10, "y2": 10, "confirm": True}, True)
        self.assertTrue(res.get("isError"))
        self.assertIn("INPUT_DISABLED", res["content"][0]["text"])
        orig = cc.snapshot
        cc.snapshot = lambda **kw: {"error": "UIA_UNAVAILABLE", "message": "no uia"}
        try:
            res = mcp._call_tool("snapshot", {"hwnd": 5}, False)
            self.assertTrue(res.get("isError"))
            self.assertIn("UIA_UNAVAILABLE", res["content"][0]["text"])
        finally:
            cc.snapshot = orig


class ComputerControlUnitTests(unittest.TestCase):
    def test_input_enabled_default_false(self):
        os.environ.pop(cc.INPUT_ENV, None)
        self.assertFalse(cc.input_enabled())

    def test_click_raises_without_confirm(self):
        os.environ[cc.INPUT_ENV] = "1"
        try:
            with self.assertRaises(cc.ComputerControlError) as ctx:
                cc.click(0, 0, confirm=False)
            self.assertEqual(ctx.exception.code, "INPUT_DISABLED")
        finally:
            os.environ.pop(cc.INPUT_ENV, None)

    def test_click_raises_without_env(self):
        os.environ.pop(cc.INPUT_ENV, None)
        with self.assertRaises(cc.ComputerControlError) as ctx:
            cc.click(0, 0, confirm=True)
        self.assertEqual(ctx.exception.code, "INPUT_DISABLED")

    def test_error_to_dict(self):
        e = cc.ComputerControlError("WINDOW_NOT_FOUND", "nope", hwnd=7)
        d = e.to_dict()
        self.assertEqual(d["error"], "WINDOW_NOT_FOUND")
        self.assertEqual(d["hwnd"], 7)


if __name__ == "__main__":
    unittest.main()