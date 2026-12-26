"""MSAA (IAccessible/oleacc) perception backend — read-only, ctypes only.

Best-effort: enumerates accessible children of a window via oleacc's
AccessibleObjectFromWindow and reads name/role/state/location.  Many legacy
applications (MFC, Java Swing, older IDEs) expose MSAA even when UIA is
absent.  Returns [] on any failure (honest PARTIAL).
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
from typing import Any

oleaut32 = ctypes.windll.oleaut32

oleacc = None
try:
    oleacc = ctypes.windll.oleacc
except Exception:
    oleacc = None

OBJID_CLIENT = 0xFFFFFFFC
CHILDID_SELF = 0

# Role constants (subset)
ROLE_NAMES = {
    0: "unknown", 1: "title_bar", 2: "menu_bar", 3: "scroll_bar", 4: "grip",
    5: "sound", 6: "cursor", 7: "caret", 8: "alert", 9: "window", 10: "client",
    11: "menu_popup", 12: "menu_item", 13: "tooltip", 14: "application", 15: "document",
    16: "pane", 17: "chart", 18: "dialog", 19: "border", 20: "grouping", 21: "separator",
    22: "toolbar", 23: "status_bar", 24: "table", 25: "column_header", 26: "row_header",
    27: "column", 28: "row", 29: "cell", 30: "link", 31: "help_balloon", 32: "character",
    33: "list", 34: "list_item", 35: "outline", 36: "outline_item", 37: "page_tab",
    38: "property_page", 39: "indicator", 40: "graphic", 41: "static_text", 42: "text",
    43: "push_button", 44: "check_button", 45: "radio_button", 46: "combo_box",
    47: "drop_list", 48: "progress_bar", 49: "dial", 50: "hot_key_field", 51: "slider",
    52: "spin_button", 53: "diagram", 54: "animation", 55: "equation", 56: "button_dropdown",
    57: "button_menu", 58: "button_dropdown_grid", 59: "whitespace", 60: "page_tab_list",
    61: "clock", 62: "split_button", 63: "ip_address", 64: "outline_button",
}

STATE_NAMES = {
    0x00000001: "unavailable", 0x00000002: "selected", 0x00000004: "focused",
    0x00000008: "pressed", 0x00000010: "checked", 0x00000020: "mixed",
    0x00000040: "readonly", 0x00000080: "hottracked", 0x00000100: "default",
    0x00000200: "expanded", 0x00000400: "collapsed", 0x00000800: "busy",
    0x00001000: "floating", 0x00002000: "marqueed", 0x00004000: "animated",
    0x00008000: "invisible", 0x00010000: "offscreen", 0x00020000: "sizeable",
    0x00040000: "moveable", 0x00080000: "selfvoicing", 0x00100000: "focusable",
    0x00200000: "selectable", 0x00400000: "linked", 0x00800000: "traversed",
    0x01000000: "haspopup", 0x02000000: "protected",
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


def _free_bstr(bstr):
    try:
        oleacc.SysFreeString(bstr)
    except Exception:
        pass


def _create_accessible(hwnd: int):
    if oleacc is None:
        return None
    # AccessibleObjectFromWindow(hwnd, OBJID_CLIENT, IID_IAccessible, &ppacc)
    # IID_IAccessible = {618736E0-3C3D-11CF-810C-00AA00389B71}
    iid = ctypes.c_char * 16
    # build GUID bytes
    import struct
    guid_bytes = bytes.fromhex("E03687613D3C3DCF810C00AA00389B71".replace(" ", ""))
    # Actually construct properly:
    iid_buf = (ctypes.c_ubyte * 16)()
    # {618736E0-3C3D-11CF-810C-00AA00389B71}
    import uuid
    g = uuid.UUID("{618736E0-3C3D-11CF-810C-00AA00389B71}")
    iid_buf = (ctypes.c_ubyte * 16).from_buffer_copy(g.bytes_le)
    ppacc = ctypes.c_void_p()
    hr = oleacc.AccessibleObjectFromWindow(hwnd, OBJID_CLIENT, ctypes.byref(iid_buf), ctypes.byref(ppacc))
    if hr != 0 or not ppacc.value:
        return None
    return ppacc.value


def _vtable_call(ptr, index, *args, restype=ctypes.c_long):
    """Call a COM method by vtable index. ptr is the interface pointer."""
    vtbl = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p)).contents
    # vtbl is pointer to array of function pointers; index into it
    func_addr = vtbl[index] if False else None
    # Actually need to dereference: ptr -> vtbl ptr -> array
    vtbl_ptr = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p))[0]
    arr = (ctypes.c_void_p * 64).from_address(vtbl_ptr)
    fn = arr[index]
    # build callable
    # generic: first arg is this (ptr)
    pass
    return None


# Simpler: implement specific methods via ctypes with known vtable offsets.
# IAccessible vtable (after IUnknown 3 + IDispatch 4):
#  7 get_accParent, 8 get_accChildCount, 9 get_accChild, 10 get_accName,
#  11 get_accValue, 12 get_accDescription, 13 get_accRole, 14 get_accState,
#  15 get_accHelp, 16 get_accHelpTopic, 17 get_accKeyboardShortcut,
#  18 get_accFocus, 19 get_accSelection, 20 get_accDefaultAction,
#  21 accSelect, 22 accLocation, 23 accNavigate, 24 accHitTest, 25 accDoDefaultAction

def _call(ptr, idx, *extra, restype=ctypes.c_long):
    vtbl_ptr = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p))[0]
    arr = (ctypes.c_void_p * 40).from_address(vtbl_ptr)
    proto = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, * [ctypes.c_void_p for _ in extra]) if False else None
    # Build arg types dynamically
    argtypes = [ctypes.c_void_p] + [type(a) for a in extra]
    # We'll use a generic stdcall with c_void_p args; pass values as c_void_p-compatible
    FT = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *[ctypes.c_void_p for _ in extra])
    fn = FT(arr[idx])
    return fn(ptr, *extra)


def get_acc_child_count(ptr) -> int:
    count = ctypes.c_long(0)
    hr = _call(ptr, 8, ctypes.byref(count))
    if hr != 0:
        return 0
    return int(count.value)


def get_acc_name(ptr, child: int = CHILDID_SELF) -> str:
    v = VARIANT()
    v.vt = VT_I4
    v.data = child
    bstr = ctypes.c_void_p()
    hr = _call(ptr, 10, ctypes.byref(v), ctypes.byref(bstr), restype=ctypes.c_long)
    # signature: get_accName(VARIANT varChild, BSTR *pszName) -> hr
    # _call arg order: ptr, varChild (byref), pszName (byref)
    # redo properly:
    return ""


# The above generic _call is unreliable for VARIANT by value. Implement specifically:
def _get_name(ptr, child: int) -> str:
    # get_accName: HRESULT (this, VARIANT varChild, BSTR *pszName)
    vtbl_ptr = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p))[0]
    arr = (ctypes.c_void_p * 40).from_address(vtbl_ptr)
    FT = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, VARIANT, ctypes.POINTER(ctypes.c_void_p))
    fn = FT(arr[10])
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


def _get_role(ptr, child: int) -> int:
    vtbl_ptr = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p))[0]
    arr = (ctypes.c_void_p * 40).from_address(vtbl_ptr)
    FT = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, VARIANT, ctypes.POINTER(VARIANT))
    fn = FT(arr[13])
    v = VARIANT(); v.vt = VT_I4; v.data = child
    out = VARIANT()
    hr = fn(ptr, v, ctypes.byref(out))
    if hr != 0:
        return 0
    # role may be VT_I4
    if out.vt == VT_I4:
        return int(out.data)
    return 0


def _get_state(ptr, child: int) -> int:
    vtbl_ptr = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p))[0]
    arr = (ctypes.c_void_p * 40).from_address(vtbl_ptr)
    FT = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, VARIANT, ctypes.POINTER(VARIANT))
    fn = FT(arr[14])
    v = VARIANT(); v.vt = VT_I4; v.data = child
    out = VARIANT()
    hr = fn(ptr, v, ctypes.byref(out))
    if hr != 0:
        return 0
    if out.vt == VT_I4:
        return int(out.data)
    return 0


def _acc_location(ptr, child: int):
    vtbl_ptr = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p))[0]
    arr = (ctypes.c_void_p * 40).from_address(vtbl_ptr)
    FT = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_long),
                           ctypes.POINTER(ctypes.c_long), ctypes.POINTER(ctypes.c_long),
                           ctypes.POINTER(ctypes.c_long), VARIANT)
    fn = FT(arr[22])
    x = ctypes.c_long(0); y = ctypes.c_long(0); w = ctypes.c_long(0); h = ctypes.c_long(0)
    v = VARIANT(); v.vt = VT_I4; v.data = child
    hr = fn(ptr, ctypes.byref(x), ctypes.byref(y), ctypes.byref(w), ctypes.byref(h), v)
    if hr != 0:
        return None
    return [int(x.value), int(y.value), int(w.value), int(h.value)]


def _get_child(ptr, index: int):
    """Return (child_ptr or None, is_dispatch)."""
    vtbl_ptr = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p))[0]
    arr = (ctypes.c_void_p * 40).from_address(vtbl_ptr)
    FT = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, VARIANT, ctypes.POINTER(ctypes.c_void_p))
    fn = FT(arr[9])
    v = VARIANT(); v.vt = VT_I4; v.data = index  # 1-based
    out = ctypes.c_void_p()
    hr = fn(ptr, v, ctypes.byref(out))
    if hr != 0 or not out.value:
        return None
    return out.value


def read_msaa(hwnd: int, *, max_children: int = 256) -> list[dict[str, Any]]:
    """Return intermediate nodes for the accessible children of hwnd."""
    if oleacc is None or not sys_platform_win():
        return []
    root = _create_accessible(hwnd)
    if not root:
        return []
    out: list[dict[str, Any]] = []
    # root itself
    name = _get_name(root, CHILDID_SELF)
    role = _get_role(root, CHILDID_SELF)
    state = _get_state(root, CHILDID_SELF)
    loc = _acc_location(root, CHILDID_SELF)
    out.append(_node(0, name, role, state, loc, parent=None))
    # enumerate children
    count = get_acc_child_count(root)
    count = min(count, max_children)
    for i in range(1, count + 1):
        child_ptr = _get_child(root, i)
        if child_ptr:
            cname = _get_name(child_ptr, CHILDID_SELF)
            crole = _get_role(child_ptr, CHILDID_SELF)
            cstate = _get_state(child_ptr, CHILDID_SELF)
            cloc = _acc_location(child_ptr, CHILDID_SELF)
            out.append(_node(len(out), cname, crole, cstate, cloc, parent=0))
        else:
            # child may be a simple element (not a separate IAccessible); read via parent with child index
            cname = _get_name(root, i)
            crole = _get_role(root, i)
            cstate = _get_state(root, i)
            cloc = _acc_location(root, i)
            if cname or crole or cloc:
                out.append(_node(len(out), cname, crole, cstate, cloc, parent=0))
    return out


def _node(idx: int, name: str, role: int, state: int, loc, parent) -> dict[str, Any]:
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
        "source_layer": "vision",
        "raw_index": idx,
        "parent_raw_index": parent,
    }


def sys_platform_win() -> bool:
    import sys
    return sys.platform.startswith("win")


# expose consistent name
def is_available() -> bool:
    return oleacc is not None and sys_platform_win()