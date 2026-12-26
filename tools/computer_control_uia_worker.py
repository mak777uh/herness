"""UIA collector worker — runs in an isolated venv with comtypes.

Reads a JSON request from stdin: {"hwnd": int, "timeout_ms": int}
Writes a single JSON line to stdout: {"ok": bool, "raw_nodes": [...], "frame": {...}, "error": ...}
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import sys
import time

try:
    import comtypes
    import comtypes.client
    comtypes.CoInitialize()
    from comtypes import GUID
    comtypes.client.GetModule(r"C:\Windows\System32\UIAutomationCore.dll")
    import comtypes.gen.UIAutomationClient as G
    HAS_COMTYPES = True
except Exception as exc:
    HAS_COMTYPES = False
    _IMPORT_ERROR = f"{type(exc).__name__}: {exc}"


P_RECT, P_CT, P_NAME, P_AID, P_OFF, P_PWD = 30001, 30003, 30005, 30011, 30022, 30019
MAX_NODES = 500


def _create_uia():
    if not HAS_COMTYPES:
        raise RuntimeError(_IMPORT_ERROR)
    uia = comtypes.CoCreateInstance(
        GUID("{ff48dba4-60ef-4201-aa87-54103eef594e}"),
        interface=G.IUIAutomation)
    return uia, G


def _cr(uia, G):
    cr = uia.CreateCacheRequest()
    for p in (P_RECT, P_CT, P_NAME, P_AID, P_OFF, P_PWD):
        cr.AddProperty(p)
    cr.TreeScope = G.TreeScope.TreeScope_Element | G.TreeScope.TreeScope_Children
    cr.AutomationElementMode = G.AutomationElementMode.AutomationElementMode_Full
    return cr


def capture(hwnd: int) -> dict:
    if not HAS_COMTYPES:
        return {"ok": False, "error": "UIA_UNAVAILABLE",
                "message": "comtypes not available", "detail": _IMPORT_ERROR}
    try:
        import comtypes
        comtypes.CoInitialize()
        uia, G = _create_uia()
    except Exception as exc:
        return {"ok": False, "error": "UIA_UNAVAILABLE",
                "message": f"{type(exc).__name__}: {exc}"}
    try:
        el = uia.ElementFromHandle(int(hwnd))
    except Exception as exc:
        return {"ok": False, "error": "WINDOW_NOT_FOUND",
                "message": f"{type(exc).__name__}: {exc}"}
    try:
        arr = el.FindAllBuildCache(G.TreeScope.TreeScope_Descendants,
                                    uia.CreateTrueCondition(), _cr(uia, G))
    except Exception as exc:
        return {"ok": False, "error": "CAPTURE_FAILED",
                "message": f"{type(exc).__name__}: {exc}"}

    raw_nodes = []
    truncated = False
    for i in range(arr.Length):
        if len(raw_nodes) >= MAX_NODES:
            truncated = True
            break
        e = arr.GetElement(i)
        try:
            r = e.CachedBoundingRectangle
            ct = e.CachedControlType
            name = e.CachedName or ""
            aid = e.CachedAutomationId or ""
            off = bool(e.CachedIsOffscreen)
            is_pwd = bool(getattr(e, "CachedIsPassword", False))
        except Exception:
            continue
        raw_nodes.append({
            "control_type": ct,
            "name": name,
            "automation_id": aid,
            "rect": [round(r.left), round(r.top), round(r.right-r.left), round(r.bottom-r.top)],
            "is_enabled": True,
            "is_offscreen": off,
            "is_password": is_pwd,
            "has_keyboard_focus": False,
            "is_invoke_pattern_available": False,
            "is_value_pattern_available": False,
            "is_selection_item_pattern_available": False,
            "is_toggle_pattern_available": False,
            "is_expand_collapse_pattern_available": False,
            "is_scroll_pattern_available": False,
            "class_name": "",
        })

    # Convert to intermediate nodes using agent_view_win raw_uia_to_node
    try:
        import sys as _s
        import os as _o
        repo = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))
        if repo not in _s.path:
            _s.path.insert(0, repo)
        from core import agent_view_win as w
        nodes = []
        for i, raw in enumerate(raw_nodes):
            node = w.raw_uia_to_node(raw, index=i, parent_raw_index=None)
            nodes.append(node)
        # link parents by containment (simple: flat, all top-level for now)
        for n in nodes:
            n["parent_raw_index"] = None
    except Exception as exc:
        # fallback: return raw as-is
        nodes = raw_nodes

    # Get DPI
    try:
        hdc = ctypes.windll.user32.GetDC(0)
        dpi = ctypes.windll.gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
        ctypes.windll.user32.ReleaseDC(0, hdc)
        if dpi <= 0:
            dpi = 96
    except Exception:
        dpi = 96

    return {
        "ok": True,
        "raw_nodes": nodes,
        "raw_count": len(raw_nodes),
        "truncated": truncated,
        "frame": {"units": "phys_px", "dpi": int(dpi)},
        "provider": "uia-comtypes",
    }


def main():
    try:
        req = json.loads(sys.stdin.read() or "{}")
    except Exception as exc:
        print(json.dumps({"ok": False, "error": "SCHEMA_INVALID", "message": str(exc)}))
        return
    hwnd = int(req.get("hwnd", 0))
    timeout = int(req.get("timeout_ms", 5000))
    # run capture with timeout
    import threading
    result = [None]
    def worker():
        result[0] = capture(hwnd)
    t = threading.Thread(target=worker, daemon=True)
    t.start()
    t.join(timeout / 1000.0)
    if t.is_alive():
        print(json.dumps({"ok": False, "error": "TIMEOUT_PROVIDER",
                          "message": f"UIA capture exceeded {timeout} ms"}))
        return
    if result[0] is None:
        print(json.dumps({"ok": False, "error": "CAPTURE_FAILED", "message": "no result"}))
        return
    print(json.dumps(result[0], ensure_ascii=False))


if __name__ == "__main__":
    main()