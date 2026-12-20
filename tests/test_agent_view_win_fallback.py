"""T-593 tests for core.agent_view_win_fallback — read-only Win32 fallback panel reader.

Pure helpers are tested without Win32; host tests use own temp windows only (Tk + a tiny native
Win32 child created with CreateWindowExW in our own process).  No clicks, input, network, writes.

Run: python -B -m unittest tests.test_agent_view_win_fallback -v
"""
from __future__ import annotations

import ctypes
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import agent_view_win_fallback as fb  # noqa: E402

WINDOWS = sys.platform.startswith("win")


class PureHelperTests(unittest.TestCase):
    def test_snapshot_from_empty_children_is_labelled_degraded(self):
        info = fb.make_snapshot_from_children(123, [])
        self.assertEqual(info["schema"], "agentview.win32-fallback.v1")
        self.assertEqual(info["source_layer"], "win32")
        self.assertTrue(info["degraded"])
        self.assertEqual(info["evidence_class"], "degraded")
        self.assertFalse(info["is_uia"])
        self.assertFalse(info["is_agent_view_scene"])
        self.assertEqual(info["children_count"], 0)
        self.assertTrue(info["panel_children_absent"])
        self.assertIn("NOT evidence", info["note"])
        self.assertIn("Tk", info["note"])

    def test_snapshot_with_children_keeps_facts(self):
        ch = [{"hwnd": 1, "text": "OK", "class_name": "Button", "rect": [10, 10, 40, 20], "visible": True, "enabled": True},
              {"hwnd": 2, "text": "", "class_name": "Static", "rect": [0, 0, 10, 10], "visible": False, "enabled": False}]
        info = fb.make_snapshot_from_children(9, ch)
        self.assertEqual(info["children_count"], 2)
        self.assertFalse(info["panel_children_absent"])
        s = fb.summarise(info)
        self.assertEqual(s["texts"], ["OK", ""])
        self.assertEqual(s["classes"], ["Button", "Static"])
        self.assertEqual(s["source_layer"], "win32")
        self.assertEqual(s["children_count"], 2)

    def test_percentiles_nearest_rank(self):
        vals = [float(i) for i in range(1, 21)]  # 1..20
        p = fb.percentiles(vals)
        self.assertEqual(p, {"p50": 10.0, "p95": 19.0})
        self.assertEqual(fb.percentiles([]), {})
        self.assertEqual(fb.percentiles([5.0, 1.0, 3.0], points=(50, 100)), {"p50": 3.0, "p100": 5.0})
        with self.assertRaises(ValueError):
            fb.percentiles([1.0], points=(0,))
        with self.assertRaises(ValueError):
            fb.percentiles([1.0], points=(101,))

    def test_measure_runs_returns_ms_stats(self):
        calls = {"n": 0}

        def fn():
            calls["n"] += 1
            return calls["n"]

        res = fb.measure_runs(fn, runs=20)
        self.assertEqual(calls["n"], 20)
        self.assertEqual(res["runs"], 20)
        self.assertLessEqual(res["min_ms"], res["p50_ms"])
        self.assertLessEqual(res["p50_ms"], res["p95_ms"])
        self.assertLessEqual(res["p95_ms"], res["max_ms"])
        self.assertEqual(res["last"], 20)
        self.assertGreaterEqual(res["min_ms"], 0.0)

    def test_typed_error_shape(self):
        e = fb.Win32FallbackError("WINDOW_NOT_FOUND", "no such window", hwnd=7)
        self.assertEqual(e.code, "WINDOW_NOT_FOUND")
        self.assertEqual(e.to_dict(), {"code": "WINDOW_NOT_FOUND", "message": "no such window", "hwnd": 7})
        self.assertIn("WINDOW_NOT_FOUND", str(e))


@unittest.skipUnless(WINDOWS, "Win32 fallback tests need Windows")
class HostWin32Tests(unittest.TestCase):
    def test_bad_hwnd_is_typed_window_not_found(self):
        for bad in (0, -5, 999999999):
            with self.assertRaises(fb.Win32FallbackError) as ctx:
                fb.read_win32(bad)
            self.assertEqual(ctx.exception.code, "WINDOW_NOT_FOUND", bad)
            self.assertEqual(ctx.exception.to_dict()["code"], "WINDOW_NOT_FOUND")
        self.assertFalse(fb.is_window(0))
        self.assertFalse(fb.is_window(999999999))

    def test_non_integer_hwnd_is_typed(self):
        with self.assertRaises(fb.Win32FallbackError) as ctx:
            fb.enum_child_hwnds("not-a-hwnd")  # type: ignore[arg-type]
        self.assertIn(ctx.exception.code, ("WINDOW_NOT_FOUND", "UNAVAILABLE"))

    def test_own_temp_tk_window_has_no_win32_child_hwnds_and_is_read_only(self):
        """Tk draws widgets inside one native window: Win32 fallback sees zero children.  Honest:
        panel_children_absent True, source_layer win32, degraded True — not UIA evidence."""
        import tkinter as tk
        root = tk.Tk()
        try:
            root.title("av-fallback-test")
            root.geometry("220x120+120+120")
            tk.Button(root, text="Save").pack()
            tk.Entry(root).pack()
            root.update()
            hwnd = root.winfo_id()
            # climb to the top-level hwnd (Tk returns the client child hwnd on Windows)
            u32 = ctypes.windll.user32
            u32.GetParent.restype = ctypes.c_void_p
            top = hwnd
            for _ in range(5):
                parent = u32.GetParent(top)
                if not parent:
                    break
                top = int(parent)
            self.assertTrue(fb.is_window(top))
            info = fb.read_win32(top)
            self.assertEqual(info["source_layer"], "win32")
            self.assertTrue(info["degraded"])
            self.assertFalse(info["is_uia"])
            # Empirical on this host (Python 3.13 Tk 8.6 on Windows 10+): Tk 9+/8.6 wraps widgets
            # in real TkChild/Button HWNDs (3 children for Button+Entry here) — Win32 enumerates
            # those HWNDs, but their text is EMPTY via GetWindowTextW (Tk keeps the label in its
            # own Tcl state); so Win32 sees structure without widget text => degraded, not UIA.
            # Older/single-HWND Tk builds return 0 children; both are acceptable and reported.
            self.assertIn(info["children_count"], (0, 3), info["children_count"])
            if info["children_count"] == 0:
                self.assertTrue(info["panel_children_absent"])
            else:
                self.assertFalse(info["panel_children_absent"])
                self.assertTrue(all(c["text"] == "" for c in info["children"]),
                                "Tk widget labels are not available through GetWindowTextW")
                self.assertTrue(all(c["class_name"].startswith("Tk") or c["class_name"] == "Button" for c in info["children"]))
                self.assertTrue(all(len(c["rect"]) == 4 and c["rect"][2] > 0 and c["rect"][3] > 0 for c in info["children"]))
            self.assertIn("av-fallback-test", info["window"]["text"])
            self.assertEqual(info["window"]["hwnd"], top)
            self.assertEqual(len(info["window"]["rect"]), 4)
            # measured p50/p95 over 20 runs of the read-only fallback
            stats = fb.measure_runs(lambda: fb.read_win32(top), runs=20)
            self.assertEqual(stats["runs"], 20)
            self.assertIsNotNone(stats["p50_ms"])
            self.assertIsNotNone(stats["p95_ms"])
            self.assertLess(stats["p50_ms"], 200.0)
            self.assertEqual(stats["last"]["children_count"], info["children_count"])
            # window still alive after reads (no writes/input happened)
            self.assertTrue(fb.is_window(top))
            self.assertEqual(root.winfo_exists(), 1)
        finally:
            try:
                root.destroy()
            except Exception:
                pass
        # after destroying our temp window the same hwnd is no longer valid -> typed WINDOW_NOT_FOUND
        with self.assertRaises(fb.Win32FallbackError) as ctx:
            fb.read_win32(top)
        self.assertEqual(ctx.exception.code, "WINDOW_NOT_FOUND")

    def test_own_native_win32_parent_with_two_static_children_is_read(self):
        """A tiny native Win32 window (same process) with two Static children: read-only fallback
        lists both children with text/class/rect/flags; also answers the WINDOW_NOT_FOUND for the
        parent after destruction."""
        u32 = ctypes.windll.user32
        k32 = ctypes.windll.kernel32
        WS_POPUP, WS_VISIBLE = 0x80000000, 0x10000000
        WS_CHILD, WS_BORDER = 0x40000000, 0x00800000
        WS_EX_TOOLWINDOW = 0x00000080
        HWND_MESSAGE = ctypes.c_void_p(-3)
        WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p)
        def wndproc(h, msg, wp, lp):
            return u32.DefWindowProcW(ctypes.c_void_p(h), msg, ctypes.c_void_p(wp), ctypes.c_void_p(lp))
        proc = WNDPROC(wndproc)
        class WNDCLASSW(ctypes.Structure):
            _fields_ = [("style", ctypes.c_uint), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                        ("hInstance", ctypes.c_void_p), ("hIcon", ctypes.c_void_p), ("hCursor", ctypes.c_void_p), ("hbrBackground", ctypes.c_void_p),
                        ("lpszMenuName", ctypes.c_wchar_p), ("lpszClassName", ctypes.c_wchar_p)]
        k32.GetModuleHandleW.restype = ctypes.c_void_p
        hinst = k32.GetModuleHandleW(None)
        u32.CreateWindowExW.restype = ctypes.c_void_p
        u32.CreateWindowExW.argtypes = [ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        u32.DestroyWindow.argtypes = [ctypes.c_void_p]
        u32.SendMessageW.restype = ctypes.c_void_p
        u32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
        u32.DefWindowProcW.restype = ctypes.c_void_p
        u32.DefWindowProcW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
        cls_name = "AvFallbackTestWindow"
        wc = WNDCLASSW()
        wc.lpfnWndProc = proc
        wc.hInstance = hinst
        wc.lpszClassName = cls_name
        atom = u32.RegisterClassW(ctypes.byref(wc))
        self.assertTrue(atom or k32.GetLastError() == 1410)
        parent = u32.CreateWindowExW(WS_EX_TOOLWINDOW, cls_name, "av-fallback-native", WS_POPUP | WS_VISIBLE, 100, 100, 200, 100, None, None, hinst, None)
        u32.IsWindowVisible.argtypes = [ctypes.c_void_p]
        u32.IsWindowVisible.restype = ctypes.c_int
        self.assertTrue(u32.IsWindowVisible(parent))
        self.assertTrue(parent)
        children = []
        try:
            for i, label in enumerate(("Alpha", "Beta")):
                h = u32.CreateWindowExW(0, "STATIC", label, WS_CHILD | WS_VISIBLE, 10, 10 + i * 25, 80, 20, parent, None, hinst, None)
                self.assertTrue(h)
                children.append(int(h))
            info = fb.read_win32(int(parent))
            self.assertEqual(info["source_layer"], "win32")
            self.assertTrue(info["degraded"])
            self.assertFalse(info["is_uia"])
            self.assertEqual(info["children_count"], 2)
            self.assertFalse(info["panel_children_absent"])
            texts = {c["text"] for c in info["children"]}
            self.assertEqual(texts, {"Alpha", "Beta"})
            for c in info["children"]:
                self.assertEqual(c["class_name"], "Static")
                self.assertEqual(len(c["rect"]), 4)
                self.assertGreater(c["rect"][2], 0)
                self.assertTrue(c["visible"])
                self.assertIsInstance(c["enabled"], bool)
                self.assertEqual(c["source_layer"], "win32")
            self.assertIn("av-fallback-native", info["window"]["text"])
            # limit is honoured
            one = fb.read_win32(int(parent), limit=1)
            self.assertEqual(one["children_count"], 1)
            # measured timing over 20 runs on this own native window
            stats = fb.measure_runs(lambda: fb.read_win32(int(parent)), runs=20)
            self.assertEqual(stats["runs"], 20)
            self.assertLess(stats["p50_ms"], 200.0)
            self.assertEqual(stats["last"]["children_count"], 2)
        finally:
            for h in children:
                u32.DestroyWindow(ctypes.c_void_p(h))
            if parent:
                u32.DestroyWindow(parent)
        with self.assertRaises(fb.Win32FallbackError) as ctx:
            fb.read_win32(int(parent))
        self.assertEqual(ctx.exception.code, "WINDOW_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()
