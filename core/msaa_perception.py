"""MSAA (IAccessible/oleacc) perception backend — read-only, ctypes only.

Recursively enumerates accessible children of a window via oleacc's
AccessibleObjectFromWindow and reads name/role/state/location.  Many legacy
applications (MFC, Java Swing, older IDEs) expose MSAA even when UIA is
absent.  Returns [] on any failure (honest PARTIAL).
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import sys
from typing import Any

oleaut32 = ctypes.windll.oleaut32

oleacc = None
try:
    oleacc = ctypes.windll.oleacc
except Exception:
    oleacc = None

OBJID_CLIENT = 0xFFFFFFFC
CHILDID_SELF = 0
MAX_DEPTH = 4
MAX_CHILDREN = 256

ROLE_NAMES = {
    0: "unknown", 9: "window", 10: "client", 15: "document", 16: "pane",
    18: "dialog", 22: "toolbar", 23: "status_bar", 24: "table", 29: "cell",
    30: "link", 33: "list", 34: "list_item", 37: "page_tab", 38: "property_page",
    40: "graphic", 41: "static_text", 42: "text", 43: "push_button",
    44: "check_button", 45: "radio_button", 46: "combo_box", 47: "drop_list",
    48: "progress_bar", 51: "slider", 52: "spin_button", 59: "whitespace",
    60: "page_tab_list", 12: "menu_item", 11: "menu", 10: "client",
}

STATE_NAMES = {
    0x00000001: "unavailable", 0x00000002: "selected", 0x00000004: "focused",
    0x00000010: "checked", 0x00000020: "mixed", 0x00000040: "readonly",
    0x00000100: "default", 0x00000200: "expanded", 0x00000400: "collapsed",
    0x00000800: "busy", 0x00008000: "invisible", 0x00010000: "offscreen",
    0x00100000: "focusable", 0x00200000: "selectable", 0x02000000: "protected",
}


class VARIANT(ctypes.Structure):
    _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort),
                ("r3", ctypes.c_ushort), ("data", ctypes.c_longlong)]


VT_I4 = 3
VT_BSTR = 8
VT_DISPATCH = 9
VT_EMPTY = 0


def _bstr_to_str(bstr) -> str:
    if not bstr:
        return ""
    try:
        return ctypes.wstring_at(bstr)
    except Exception:
        return ""


def _create_accessible(hwnd: int):
    if oleacc is None:
        return None
    import uuid
    g = uuid.UUID("{618736E0-3C3D-11CF-810C-00AA00389B71}")
    iid_buf = (ctypes.c_ubyte * 16).from_buffer_copy(g.bytes_le)
    ppacc = ctypes.c_void_p()
    hr = oleacc.AccessibleObjectFromWindow(hwnd, OBJID_CLIENT, ctypes.byref(iid_buf), ctypes.byref(ppacc))
    if hr != 0 or not ppacc.value:
        return None
    return ppacc.value


def _vtbl(ptr, idx):
    vtbl_ptr = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p))[0]
    arr = (ctypes.c_void_p * 40).from_address(vtbl_ptr)
    return arr[idx]


def _get_name(ptr, child: int = CHILDID_SELF) -> str:
    vtbl = _vtbl(ptr, 10)
    FT = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, VARIANT, ctypes.POINTER(ctypes.c_void_p))
    fn = FT(vtbl)
    v = VARIANT(); v.vt = VT_I4; v.data = child
    bstr = ctypes.c_void_p()
    hr = fn(ptr, v, ctypes.byref(bstr))
    if hr != 0 or not bstr.value:
        return ""
    s = ctypes.wstring_at(bstr.value)
    try:
        oleaut32.SysFreeString(ctypes.c_void_p(bstr.value))
    except Exception:
        pass
    return s


def _get_role(ptr, child: int = CHILDID_SELF) -> int:
    vtbl = _vtbl(ptr, 13)
    FT = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, VARIANT, ctypes.POINTER(VARIANT))
    fn = FT(vtbl)
    v = VARIANT(); v.vt = VT_I4; v.data = child
    out = VARIANT()
    hr = fn(ptr, v, ctypes.byref(out))
    if hr != 0:
        return 0
    if out.vt == VT_I4:
        return int(out.data)
    return 0


def _get_state(ptr, child: int = CHILDID_SELF) -> int:
    vtbl = _vtbl(ptr, 14)
    FT = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, VARIANT, ctypes.POINTER(VARIANT))
    fn = FT(vtbl)
    v = VARIANT(); v.vt = VT_I4; v.data = child
    out = VARIANT()
    hr = fn(ptr, v, ctypes.byref(out))
    if hr != 0:
        return 0
    if out.vt == VT_I4:
        return int(out.data)
    return 0


def _acc_location(ptr, child: int = CHILDID_SELF):
    vtbl = _vtbl(ptr, 22)
    FT = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_long),
                           ctypes.POINTER(ctypes.c_long), ctypes.POINTER(ctypes.c_long),
                           ctypes.POINTER(ctypes.c_long), VARIANT)
    fn = FT(vtbl)
    x = ctypes.c_long(0); y = ctypes.c_long(0); w = ctypes.c_long(0); h = ctypes.c_long(0)
    v = VARIANT(); v.vt = VT_I4; v.data = child
    hr = fn(ptr, ctypes.byref(x), ctypes.byref(y), ctypes.byref(w), ctypes.byref(h), v)
    if hr != 0:
        return None
    return [int(x.value), int(y.value), int(w.value), int(h.value)]


def _get_child_count(ptr) -> int:
    vtbl = _vtbl(ptr, 8)
    FT = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_long))
    fn = FT(vtbl)
    count = ctypes.c_long(0)
    hr = fn(ptr, ctypes.byref(count))
    if hr != 0:
        return 0
    return min(int(count.value), MAX_CHILDREN)


def _get_child(ptr, index: int):
    """Return child IAccessible pointer or None (index is 1-based)."""
    vtbl = _vtbl(ptr, 9)
    FT = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, VARIANT, ctypes.POINTER(ctypes.c_void_p))
    fn = FT(vtbl)
    v = VARIANT(); v.vt = VT_I4; v.data = index
    out = ctypes.c_void_p()
    hr = fn(ptr, v, ctypes.byref(out))
    if hr != 0 or not out.value:
        return None
    return out.value


def _node(idx: int, name: str, role: int, state: int, loc, parent_idx, depth: int) -> dict[str, Any]:
    offscreen = bool(state & 0x00010000)
    enabled = not bool(state & 0x00000001)
    return {
        "kind": ROLE_NAMES.get(role, "unknown"),
        "name": name or "",
        "automation_id": "",
        "class": "",
        "bounds": loc if loc else [0, 0, 0, 0],
        "state": {"enabled": enabled, "offscreen": offscreen, "focus": bool(state & 0x00000004)},
        "actions": [],
        "value_present": False,
        "evidence_class": "observed" if name or role else "unknown",
        "confidence": 0.7 if name or role else 0.3,
        "source_layer": "msaa",
        "raw_index": idx,
        "parent_raw_index": parent_idx,
        "msaa_depth": depth,
    }


def read_msaa(hwnd: int, *, max_depth: int = MAX_DEPTH, max_children: int = MAX_CHILDREN) -> list[dict[str, Any]]:
    """Recursively enumerate MSAA accessible tree. Returns intermediate nodes."""
    if oleacc is None:
        return []
    try:
        import sys as _s
        if not _s.platform.startswith("win"):
            return []
    except Exception:
        return []
    root = _create_accessible(int(hwnd))
    if not root:
        return []
    out: list[dict[str, Any]] = []
    counter = [0]

    def visit(ptr, parent_idx, depth):
        if depth > max_depth:
            return
        name = _get_name(ptr, CHILDID_SELF)
        role = _get_role(ptr, CHILDID_SELF)
        state = _get_state(ptr, CHILDID_SELF)
        loc = _acc_location(ptr, CHILDID_SELF)
        idx = counter[0]
        counter[0] += 1
        out.append(_node(idx, name, role, state, loc, parent_idx, depth))
        # enumerate children
        count = _get_child_count(ptr)
        count = min(count, max_children)
        for i in range(1, count + 1):
            child_ptr = _get_child(ptr, i)
            if child_ptr:
                visit(child_ptr, idx, depth + 1)
            else:
                # simple element: read via parent with child index
                cname = _get_name(ptr, i)
                crole = _get_role(ptr, i)
                cstate = _get_state(ptr, i)
                cloc = _acc_location(ptr, i)
                if cname or crole or cloc:
                    cidx = counter[0]
                    counter[0] += 1
                    out.append(_node(cidx, cname, crole, cstate, cloc, idx, depth + 1))

    visit(root, None, 0)
    return out


def is_available() -> bool:
    return oleacc is not None and sys.platform.startswith("win")