"""T-597 investigation: why Tk 8.6 child HWNDs give empty WM_GETTEXT and what text routes exist
without UIA COM.  Read-only, temp only; own process windows only."""
import ctypes, json, sys, tkinter as tk
from ctypes import wintypes

sys.path.insert(0, r"C:\111\herness")
from core import agent_view_win_fallback as fb

out = {}
u32 = ctypes.windll.user32
u32.GetParent.restype = ctypes.c_void_p
u32.GetParent.argtypes = [ctypes.c_void_p]
u32.SendMessageTimeoutW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_size_t)]
u32.SendMessageTimeoutW.restype = ctypes.c_void_p
u32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
u32.SendMessageW.restype = ctypes.c_void_p
u32.GetClassNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
u32.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
u32.GetDlgCtrlID.argtypes = [ctypes.c_void_p]


def wm_gettext_safe(hwnd, limit=512, timeout=50):
    """Bounded WM_GETTEXT via SendMessageTimeoutW (fallback only; GetWindowTextW is the primary)."""
    buf = ctypes.create_unicode_buffer(limit)
    res = ctypes.c_size_t(0)
    ok = u32.SendMessageTimeoutW(ctypes.c_void_p(hwnd), 0x000D, ctypes.c_void_p(limit), ctypes.cast(buf, ctypes.c_void_p), 0x0002, timeout, ctypes.byref(res))
    return {"ok": bool(ok), "timeout": bool(ok) is False, "chars": int(res.value), "text": buf.value[:limit]}


def gwtw(hwnd, limit=512):
    buf = ctypes.create_unicode_buffer(limit)
    n = u32.GetWindowTextW(ctypes.c_void_p(hwnd), buf, limit)
    return {"returned": int(n), "text": buf.value}


def detail(hwnd, label=""):
    cls = ctypes.create_unicode_buffer(128); u32.GetClassNameW(ctypes.c_void_p(hwnd), cls, 128)
    return {"label": label, "hwnd": int(hwnd), "class": cls.value, "GetWindowTextW": gwtw(hwnd), "SendMessageTimeout_WM_GETTEXT": wm_gettext_safe(hwnd),
            "WM_GETTEXTLENGTH": int(u32.SendMessageW(ctypes.c_void_p(hwnd), 0x000E, ctypes.c_void_p(0), ctypes.c_void_p(0)) or 0), "GetDlgCtrlID": int(u32.GetDlgCtrlID(ctypes.c_void_p(hwnd)) or 0)}


root = tk.Tk(); root.title("av-tk-probe"); root.geometry("260x160+150+150")
b = tk.Button(root, text="Save"); b.pack()
e = tk.Entry(root); e.insert(0, "typed-value"); e.pack()
lb = tk.Label(root, text="Status label"); lb.pack()
root.update()
top = root.winfo_id()
chain = [int(top)]
for _ in range(6):
    p = u32.GetParent(ctypes.c_void_p(chain[-1]))
    if not p: break
    chain.append(int(p))
out["geometry"] = {"winfo_id": int(root.winfo_id()), "parent_chain": chain, "tk_version": root.tk.call("info", "patchlevel"), "tcl_version": root.tk.call("info", "tclversion")}
top_hwnd = chain[-1]
# Tk data: widget texts and widget path list
out["tk_state"] = {"button_text": str(b.cget("text")), "entry_initial": str(e.get()), "label_text": str(lb.cget("text")),
                   "button_winfo_id": int(b.winfo_id()), "entry_winfo_id": int(e.winfo_id()), "label_winfo_id": int(lb.winfo_id()),
                   "button_children": list(b.winfo_children()), "root_children": list(root.winfo_children())}
out["tk_children_map"] = [{"widget": str(w), "class": str(w.winfo_class()), "winfo_id": int(w.winfo_id()), "mapped": bool(w.winfo_ismapped()), "text_opt": str(w.cget("text")) if "text" in w.keys() else None} for w in root.winfo_children()]
# Win32 view
info = fb.read_win32(top_hwnd)
out["win32_children"] = [{"hwnd": c["hwnd"], "class_name": c["class_name"], "text": c["text"], "rect": c["rect"]} for c in info["children"]]
out["toplevel"] = detail(top_hwnd, "toplevel")
out["child_details"] = [detail(c["hwnd"], c["class_name"]) for c in info["children"]]
# Wait a bit to ensure all messages processed, then retry
root.update_idletasks(); root.update()
out["child_details_after_update"] = [{"hwnd": c["hwnd"], "GetWindowTextW": gwtw(c["hwnd"]), "WM_GETTEXT": wm_gettext_safe(c["hwnd"])} for c in info["children"]]
# Clipboard experiment: Tk side can copy (own app); confirm clipboard holds the widget text. Then also
# demonstrate that clipboard is NOT a fallback text route for another process unless it cooperates.
root.clipboard_clear(); root.clipboard_append("clip-probe"); root.update()
out["clipboard_after_tk_copy"] = {"get": (root.clipboard_get() or "")[:40]}
# Win32 clipboard read via ctypes (read-only, we only read what our own app put)
k32 = ctypes.windll.kernel32; k32.GlobalLock.restype = ctypes.c_void_p; k32.GlobalLock.argtypes = [ctypes.c_void_p]
u32.GetClipboardData.restype = ctypes.c_void_p
k32.GlobalUnlock.argtypes = [ctypes.c_void_p]; u32.OpenClipboard.argtypes = [ctypes.c_void_p]; u32.OpenClipboard.restype = wintypes.BOOL
if u32.OpenClipboard(None):
    h = u32.GetClipboardData(13)  # CF_UNICODETEXT
    if h:
        p = k32.GlobalLock(ctypes.c_void_p(h))
        out["clipboard_win32_CF_UNICODETEXT"] = ctypes.wstring_at(p)[:60] if p else None
        k32.GlobalUnlock(ctypes.c_void_p(h))
    u32.CloseClipboard()
# PrintWindow? not used here. Tk introspection only works in-process. Show that cross-process Win32 has no text.
out["conclusion_hint"] = "Tk widget text lives in Tcl objects, not in Win32 window text"
root.destroy()
print(json.dumps(out, ensure_ascii=False, indent=1, default=str))

