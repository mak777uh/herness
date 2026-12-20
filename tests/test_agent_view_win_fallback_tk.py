"""T-597 experiments: Tk widget text is not readable through Win32 (GetWindowTextW / WM_GETTEXT /
WM_GETTEXTLENGTH) — only the Tk toplevel caption and Tk's own Tcl state have text; native Win32
controls still work.  Read-only, own temp windows only.

Run: python -B -m unittest tests.test_agent_view_win_fallback_tk -v
"""
from __future__ import annotations

import ctypes
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import agent_view_win_fallback as fb  # noqa: E402

WINDOWS = sys.platform.startswith("win")


def wm_gettext_safe(hwnd: int, limit: int = 512, timeout_ms: int = 50) -> dict:
    """Bounded WM_GETTEXT via SendMessageTimeoutW (only used by the experiment, not by the reader)."""
    u32 = ctypes.windll.user32
    u32.SendMessageTimeoutW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_size_t)]
    u32.SendMessageTimeoutW.restype = ctypes.c_void_p
    buf = ctypes.create_unicode_buffer(limit)
    res = ctypes.c_size_t(0)
    ok = u32.SendMessageTimeoutW(ctypes.c_void_p(hwnd), 0x000D, ctypes.c_void_p(limit), ctypes.cast(buf, ctypes.c_void_p), 0x0002, timeout_ms, ctypes.byref(res))
    return {"ok": bool(ok), "chars": int(res.value), "text": buf.value[:limit]}


def wm_text_length(hwnd: int) -> int:
    u32 = ctypes.windll.user32
    u32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
    u32.SendMessageW.restype = ctypes.c_void_p
    return int(u32.SendMessageW(ctypes.c_void_p(hwnd), 0x000E, ctypes.c_void_p(0), ctypes.c_void_p(0)) or 0)


@unittest.skipUnless(WINDOWS, "Win32 tests need Windows")
class TkTextRouteTests(unittest.TestCase):
    def test_tk_widget_text_is_absent_in_win32_but_present_in_tcl_state(self):
        import tkinter as tk
        root = tk.Tk()
        try:
            root.title("av-tk-text-probe")
            root.geometry("260x160+150+150")
            button = tk.Button(root, text="Save")
            button.pack()
            entry = tk.Entry(root)
            entry.insert(0, "typed-value")
            entry.pack()
            label = tk.Label(root, text="Status label")
            label.pack()
            root.update()
            u32 = ctypes.windll.user32
            u32.GetParent.restype = ctypes.c_void_p
            u32.GetParent.argtypes = [ctypes.c_void_p]
            top = root.winfo_id()
            for _ in range(6):
                parent = u32.GetParent(ctypes.c_void_p(top))
                if not parent:
                    break
                top = int(parent)
            # Tk's own state: labels are present
            self.assertEqual(str(button.cget("text")), "Save")
            self.assertEqual(entry.get(), "typed-value")
            self.assertEqual(str(label.cget("text")), "Status label")
            # Win32 toplevel: only the caption (window title) is readable
            info = fb.read_win32(top)
            self.assertEqual(info["window"]["class_name"], "TkTopLevel")
            self.assertEqual(info["window"]["text"], "av-tk-text-probe")
            top_text = wm_gettext_safe(top)
            self.assertEqual(top_text["text"], "av-tk-text-probe")
            self.assertEqual(top_text["chars"], len("av-tk-text-probe"))
            # children: every one has EMPTY text via GetWindowTextW, WM_GETTEXT and WM_GETTEXTLENGTH 0
            self.assertGreaterEqual(info["children_count"], 3, "on Tk 8.6.15 this host exposes TkChild/Static/Button HWNDs")
            classes = [c["class_name"] for c in info["children"]]
            self.assertIn("Button", classes)
            self.assertIn("TkChild", classes)
            for ch in info["children"]:
                self.assertEqual(ch["text"], "", (ch["class_name"], ch["hwnd"]))
                self.assertEqual(wm_gettext_safe(ch["hwnd"])["text"], "")
                self.assertEqual(wm_gettext_safe(ch["hwnd"])["chars"], 0)
                self.assertEqual(wm_text_length(ch["hwnd"]), 0)
                self.assertEqual(len(ch["rect"]), 4)
                self.assertGreater(ch["rect"][2], 0)
                self.assertGreater(ch["rect"][3], 0)
            # the text is nowhere in the Win32-visible strings of the children; Tk state is in-process only
            self.assertTrue(all(c["text"] == "" for c in info["children"]))
            # a "Button" class child is NOT a native Win32 button: it has no caption and no control id
            self.assertFalse(any(k in " ".join(classes) for k in ("STATIC",)))
            self.assertEqual(root.tk.call("info", "patchlevel"), "8.6.15")
        finally:
            try:
                root.destroy()
            except Exception:
                pass

    def test_native_static_still_reads_text_while_tk_like_child_does_not(self):
        """Same process, same fallback reader: native STATIC child texts are read; a Tk-like child
        (created without text) stays empty => the reader is not broken, Tk simply has no Win32 text."""
        u32 = ctypes.windll.user32
        k32 = ctypes.windll.kernel32
        WS_POPUP, WS_VISIBLE, WS_CHILD = 0x80000000, 0x10000000, 0x40000000
        WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p)
        u32.DefWindowProcW.restype = ctypes.c_void_p
        u32.DefWindowProcW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
        proc = WNDPROC(lambda h, m, w, l: u32.DefWindowProcW(ctypes.c_void_p(h), m, ctypes.c_void_p(w), ctypes.c_void_p(l)))
        class WC(ctypes.Structure):
            _fields_ = [("style", ctypes.c_uint), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                        ("hInstance", ctypes.c_void_p), ("hIcon", ctypes.c_void_p), ("hCursor", ctypes.c_void_p), ("hbrBackground", ctypes.c_void_p),
                        ("lpszMenuName", ctypes.c_wchar_p), ("lpszClassName", ctypes.c_wchar_p)]
        k32.GetModuleHandleW.restype = ctypes.c_void_p
        hinst = k32.GetModuleHandleW(None)
        u32.CreateWindowExW.restype = ctypes.c_void_p
        u32.CreateWindowExW.argtypes = [ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                        ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        u32.DestroyWindow.argtypes = [ctypes.c_void_p]
        wc = WC(); wc.lpfnWndProc = proc; wc.hInstance = hinst; wc.lpszClassName = "AvTkTextRouteTest"
        u32.RegisterClassW(ctypes.byref(wc))
        parent = u32.CreateWindowExW(0, "AvTkTextRouteTest", "route-test", WS_POPUP | WS_VISIBLE, 150, 150, 200, 80, None, None, hinst, None)
        kids = []
        try:
            labeled = u32.CreateWindowExW(0, "STATIC", "Alpha", WS_CHILD | WS_VISIBLE, 10, 10, 80, 20, parent, None, hinst, None)
            empty = u32.CreateWindowExW(0, "STATIC", "", WS_CHILD | WS_VISIBLE, 10, 40, 80, 20, parent, None, hinst, None)
            kids += [labeled, empty]
            info = fb.read_win32(int(parent))
            by_hwnd = {c["hwnd"]: c for c in info["children"]}
            self.assertEqual(by_hwnd[int(labeled)]["text"], "Alpha")
            self.assertEqual(by_hwnd[int(labeled)]["class_name"].upper(), "STATIC")
            self.assertEqual(wm_gettext_safe(int(labeled))["text"], "Alpha")
            self.assertEqual(by_hwnd[int(empty)]["text"], "")
            self.assertEqual(wm_gettext_safe(int(empty))["chars"], 0)
        finally:
            for h in kids:
                u32.DestroyWindow(ctypes.c_void_p(h))
            if parent:
                u32.DestroyWindow(parent)


if __name__ == "__main__":
    unittest.main()
