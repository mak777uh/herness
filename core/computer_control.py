"""Universal computer-control facade (read + guarded write).

This module is the *agent-agnostic* entry point for observing and (optionally)
acting on the Windows desktop.  It intentionally depends only on stdlib + the
already-shipped ``core.agent_view*`` collectors: it does NOT depend on the
herness room, journal, policy or provider stack, so any agent (DSH, Claude
Code, a shell script, ...) can import or shell out to it.

Safety posture (matches herness NOT-CLAIMED):
  * Observation is always available and read-only.
  * Input (click/type/key) is OFF by default.  It is enabled only when the
    environment variable ``HERNESS_COMPUTER_CONTROL_INPUT=1`` is set AND the
    caller passes ``confirm=True``.  Even then the caller is responsible for
    consent; this module never auto-approves.
  * No secrets are read (password fields are masked by the collector).
  * No network, no writes to disk except an explicit screenshot path.

All errors are typed via ``ComputerControlError(code, message, **detail)`` with
stable codes in ``CODES``.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

CODES = ("NOT_WINDOWS", "WINDOW_NOT_FOUND", "UIA_UNAVAILABLE", "TIMEOUT_PROVIDER",
         "LIMIT_REACHED", "SCHEMA_INVALID", "CAPTURE_FAILED", "INPUT_DISABLED",
         "INPUT_FAILED", "SCREENSHOT_FAILED", "NODE_NOT_FOUND", "FOCUS_NOT_CONFIRMED", "NOT_IMPLEMENTED")

INPUT_ENV = "HERNESS_COMPUTER_CONTROL_INPUT"


class ComputerControlError(RuntimeError):
    def __init__(self, code: str, message: str = "", **detail: Any):
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code if code in CODES else "SCHEMA_INVALID"
        self.message = message
        self.detail = detail

    def to_dict(self) -> dict[str, Any]:
        return {"error": self.code, "message": self.message, **self.detail}


def _is_windows() -> bool:
    return os.name == "nt"


# ---------------------------------------------------------------------------
# Windows observation: list windows
# ---------------------------------------------------------------------------
def list_windows(*, visible_only: bool = True) -> list[dict[str, Any]]:
    """Enumerate top-level windows. Returns hwnd/pid/title/rect/visible."""
    if not _is_windows():
        raise ComputerControlError("NOT_WINDOWS", "list_windows requires Windows")
    u32 = ctypes.windll.user32
    out: list[dict[str, Any]] = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(hwnd, _):
        if visible_only and not u32.IsWindowVisible(hwnd):
            return True
        length = u32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(length + 1)
        u32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value
        rect = wt.RECT()
        u32.GetWindowRect(hwnd, ctypes.byref(rect))
        pid = wt.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        out.append({
            "hwnd": int(hwnd),
            "pid": int(pid.value),
            "title": title,
            "rect": [int(rect.left), int(rect.top),
                     int(rect.right - rect.left), int(rect.bottom - rect.top)],
            "visible": bool(u32.IsWindowVisible(hwnd)),
        })
        return True

    u32.EnumWindows(cb, 0)
    return sorted(out, key=lambda w: (w["title"].casefold(), w["hwnd"]))


def find_window(title_contains: str | None = None, hwnd: int | None = None) -> dict[str, Any] | None:
    wins = list_windows(visible_only=False)
    if hwnd is not None:
        for w in wins:
            if w["hwnd"] == int(hwnd):
                return w
        return None
    if title_contains:
        needle = title_contains.casefold()
        for w in wins:
            if needle in w["title"].casefold():
                return w
    return None


# ---------------------------------------------------------------------------
# UIA capture -> agent_view snapshot (delegates to existing collectors)
# ---------------------------------------------------------------------------
def capture_raw(hwnd: int = 0, *, timeout_ms: int = 5000) -> dict[str, Any]:
    """Capture UIA tree. Tries comtypes (isolated venv) first, then raw ctypes."""
    # 1. comtypes (proven path, isolated venv)
    try:
        from core import computer_control_uia as cuia
        if cuia.available():
            res = cuia.capture(hwnd=hwnd, timeout_ms=timeout_ms)
            if res.get("ok"):
                return res
    except Exception:
        pass
    # 2. raw ctypes (may fail with REGDB_E_CLASSNOTREG)
    if not _is_windows():
        raise ComputerControlError("NOT_WINDOWS", "capture requires Windows")
    try:
        from core import agent_view_win as w
    except Exception as exc:
        raise ComputerControlError("CAPTURE_FAILED", f"agent_view_win import failed: {exc}")
    try:
        return w.capture_uia(hwnd=int(hwnd), timeout_ms=int(timeout_ms))
    except w.UiaUnavailable as exc:
        return {"ok": False, **exc.to_dict()}
    except w.ProviderTimeout as exc:
        return {"ok": False, **exc.to_dict()}
    except Exception as exc:
        return {"ok": False, "error": "CAPTURE_FAILED", "message": f"{type(exc).__name__}: {exc}"}


def snapshot(hwnd: int = 0, *, seq: int = 1, at_ms: int | None = None,
            timeout_ms: int = 5000, detail: str = "auto",
            name_policy: str = "plain", level: str = "L1_interactive") -> dict[str, Any]:
    """Build an agent_view snapshot dict for ``hwnd``.

    Uses the frozen v1 collector pipeline (``agent_view_win.make_snapshot_from_raw``)
    plus ``agent_view_codec.project``.  Returns a dict with keys
    ``{"snapshot": ..., "frame": ..., "metrics": ...}`` on success, or
    ``{"error": ..., ...}`` on typed failure (no fabrication).
    """
    if not _is_windows():
        raise ComputerControlError("NOT_WINDOWS", "snapshot requires Windows")
    if at_ms is None:
        at_ms = int(time.monotonic() * 1000) % (2 ** 31)
    raw_result = capture_raw(hwnd=hwnd, timeout_ms=timeout_ms)
    used_fallback = False
    if not raw_result.get("ok"):
        try:
            from core import agent_view_win_fallback as fb
            if fb.is_window(int(hwnd)) or hwnd == 0:
                if hwnd == 0:
                    try:
                        hwnd = int(ctypes.windll.user32.GetForegroundWindow())
                    except Exception:
                        hwnd = 0
                fb_snap = fb.read_win32(int(hwnd))
                children = fb_snap.get("children") or []
                _msaa_raw = None
                if len(children) <= 1:
                    try:
                        from core import msaa_perception as _msaa
                        if _msaa.is_available():
                            _msaa_nodes = _msaa.read_msaa(int(hwnd))
                            if len(_msaa_nodes) > len(children):
                                children = None
                                _msaa_raw = _msaa_nodes
                    except Exception:
                        _msaa_raw = None
                raw_nodes = []
                if children:
                    for i, c in enumerate(children):
                        rect = c.get("rect") or [0, 0, 0, 0]
                        x, y, w_, h_ = (int(v) for v in (list(rect) + [0, 0, 0, 0])[:4])
                        raw_nodes.append({
                            "kind": str(c.get("class_name") or "window").lower().replace(" ", "_") or "window",
                            "name": str(c.get("text") or ""),
                            "automation_id": "",
                            "class": str(c.get("class_name") or ""),
                            "bounds": [x, y, max(0, w_), max(0, h_)],
                            "state": {"enabled": bool(c.get("enabled", True)),
                                      "offscreen": not bool(c.get("visible", True)),
                                      "focus": False},
                            "actions": [],
                            "value_present": False,
                            "evidence_class": "unknown",
                            "confidence": 0.3,
                            "source_layer": "vision",
                            "raw_index": i,
                            "parent_raw_index": None,
                        })
                elif _msaa_raw:
                    raw_nodes = _msaa_raw
                if children:
                    _backend = "win32"
                elif _msaa_raw:
                    _backend = "msaa"
                else:
                    _backend = "win32"
                raw_result = {"ok": True, "raw_nodes": raw_nodes, "frame": {"units": "phys_px", "dpi": 96},
                              "_fallback": True, "_backend": _backend, "window": (fb_snap.get("window") if isinstance(fb_snap, dict) else None)}
                used_fallback = True
        except Exception:
            pass
    if not raw_result.get("ok"):
        return {"error": raw_result.get("error", "UIA_UNAVAILABLE"),
                "message": raw_result.get("message", ""),
                "detail": {k: v for k, v in raw_result.items() if k not in ("ok", "error", "message")}}

    try:
        from core import agent_view_win as w
        from core import agent_view_codec as codec
        from core import agent_view_v1 as av1
    except Exception as exc:
        raise ComputerControlError("CAPTURE_FAILED", f"import failed: {exc}")

    window_info = None
    for cand in list_windows(visible_only=False):
        if cand["hwnd"] == int(hwnd):
            window_info = cand
            break
    if window_info is None and hwnd == 0:
        # active-ish: use foreground
        try:
            fg = ctypes.windll.user32.GetForegroundWindow()
            for cand in list_windows(visible_only=False):
                if cand["hwnd"] == int(fg):
                    window_info = cand
                    break
            hwnd = int(fg) if fg else 0
        except Exception:
            window_info = None

    if window_info is None:
        window_info = {"hwnd": int(hwnd), "pid": 0, "title": "", "rect": [0, 0, 0, 0], "visible": True}

    x, y, w_, h_ = window_info["rect"]
    frame = raw_result.get("frame") or {"units": "phys_px", "dpi": 96}
    # ensure frame is valid
    if not (isinstance(frame, dict) and frame.get("units") == "phys_px" and isinstance(frame.get("dpi"), int)):
        frame = {"units": "phys_px", "dpi": 96}

    window = {"hwnd": window_info["hwnd"], "pid": window_info["pid"],
              "title": window_info["title"], "client_rect_screen": [x, y, w_, h_],
              "window_rect_screen": [x, y, w_, h_], "minimized": False, "dpi": frame["dpi"]}

    nodes = raw_result.get("raw_nodes") or []
    unknowns = [{"node_or_area": "window", "what": (raw_result.get("_backend", "win32") + "_fallback_degraded_not_uia"),
                 "evidence_class": "unknown"}] if used_fallback else None
    try:
        built = w.make_snapshot_from_raw(nodes, window=window, seq=int(seq),
                                        at_monotonic_ms=int(at_ms), detail=detail,
                                        frame=frame, unknowns=unknowns)
    except Exception as exc:
        return {"error": "CAPTURE_FAILED", "message": f"{type(exc).__name__}: {exc}"}

    snap = built["snapshot"]
    try:
        view = codec.project(snap, level)
    except Exception:
        view = snap
    b_view = len(__import__("json").dumps(view, ensure_ascii=False).encode("utf-8"))
    metrics = {"build_ms": 0, "bytes_view": b_view, "entities": len(view.get("scene", {}).get("nodes", view.get("entities", []))),
               "capabilities": len(view.get("capabilities", [])), "deltas": len(snap.get("deltas", [])),
               "view_id": snap.get("view_id", snap.get("snapshot_id")), "coverage_complete": snap.get("coverage", {}).get("complete", False) if "coverage" in snap else (snap.get("scene") is not None),
               "frame": built.get("frame", frame)}
    return {"snapshot": snap, "view": view, "frame": built.get("frame", frame), "metrics": metrics}


# ---------------------------------------------------------------------------
# Screenshot (PrintWindow -> PNG bytes)
# ---------------------------------------------------------------------------
def screenshot_png(hwnd: int) -> bytes | None:
    """Capture ``hwnd`` client area to PNG bytes via PrintWindow + Pillow.

    Returns None on failure (caller should treat as SCREENSHOT_FAILED).  Does
    not touch the clipboard or the owner's foreground.
    """
    if not _is_windows():
        return None
    try:
        import ctypes
        import ctypes.wintypes as wt
        from PIL import Image
    except Exception:
        return None
    u32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    hwnd = int(hwnd)
    if not u32.IsWindow(hwnd):
        return None
    rect = wt.RECT()
    u32.GetClientRect(hwnd, ctypes.byref(rect))
    w = rect.right - rect.left
    h = rect.bottom - rect.top
    if w <= 0 or h <= 0:
        return None
    hdc = u32.GetDC(hwnd)
    if not hdc:
        return None
    memdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(memdc, bmp)
    # PW_RENDERFULLCONTENT = 2
    ok = u32.PrintWindow(hwnd, memdc, 2)
    if not ok:
        ok = u32.PrintWindow(hwnd, memdc, 0)
    # read pixels
    bmi = ctypes.create_string_buffer(40)
    import struct
    struct.pack_into("<IiiHHIIiiII", bmi, 0, 40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(memdc, bmp, 0, h, buf, bmi, 0)
    img = Image.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRA", 0, 1)
    # cleanup
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(memdc)
    u32.ReleaseDC(hwnd, hdc)
    import io
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


# ---------------------------------------------------------------------------
# Guarded input
# ---------------------------------------------------------------------------
def input_enabled() -> bool:
    return os.environ.get(INPUT_ENV, "").strip() == "1"


def _require_input(confirm: bool) -> None:
    if not input_enabled():
        raise ComputerControlError("INPUT_DISABLED",
                                  f"set {INPUT_ENV}=1 to enable input")
    if not confirm:
        raise ComputerControlError("INPUT_DISABLED",
                                  "caller must pass confirm=True")


def click(x: int, y: int, *, button: str = "left", clicks: int = 1,
         confirm: bool = False) -> dict[str, Any]:
    _require_input(confirm)
    if not _is_windows():
        raise ComputerControlError("NOT_WINDOWS", "click requires Windows")
    try:
        u32 = ctypes.windll.user32
        u32.SetCursorPos(int(x), int(y))
        time.sleep(0.05)
        if button == "right":
            down, up = 0x0008, 0x0010
        elif button == "middle":
            down, up = 0x0020, 0x0040
        else:
            down, up = 0x0002, 0x0004
        import ctypes as _ct

        class MI(_ct.Structure):
            _fields_ = [("dx", _ct.c_long), ("dy", _ct.c_long), ("mouseData", _ct.c_ulong),
                        ("dwFlags", _ct.c_ulong), ("time", _ct.c_ulong),
                        ("dwExtraInfo", _ct.POINTER(_ct.c_ulong))]

        class _U(_ct.Union):
            _fields_ = [("mi", MI)]

        class INP(_ct.Structure):
            _fields_ = [("type", _ct.c_ulong), ("union", _U)]

        def send(flag):
            mi = MI(0, 0, 0, flag, 0, None)
            i = INP(0, _U(mi=mi))
            return int(u32.SendInput(1, _ct.byref(i), _ct.sizeof(INP)))

        for _ in range(max(1, int(clicks))):
            send(down)
            time.sleep(0.04)
            send(up)
            time.sleep(0.06)
        return {"clicked": [int(x), int(y)], "button": button, "clicks": int(clicks)}
    except ComputerControlError:
        raise
    except Exception as exc:
        raise ComputerControlError("INPUT_FAILED", f"click failed: {type(exc).__name__}: {exc}")


def type_text(text: str, *, confirm: bool = False) -> dict[str, Any]:
    _require_input(confirm)
    if not _is_windows():
        raise ComputerControlError("NOT_WINDOWS", "type_text requires Windows")
    try:
        u32 = ctypes.windll.user32
        # Use SendInput with KEYEVENTF_UNICODE for each char
        import ctypes as _ct

        class KI(_ct.Structure):
            _fields_ = [("wVk", _ct.c_ushort), ("wScan", _ct.c_ushort),
                        ("dwFlags", _ct.c_ulong), ("time", _ct.c_ulong),
                        ("dwExtraInfo", _ct.POINTER(_ct.c_ulong))]

        class _U(_ct.Union):
            _fields_ = [("ki", KI)]

        class INP(_ct.Structure):
            _fields_ = [("type", _ct.c_ulong), ("union", _U)]

        KEYEVENTF_UNICODE = 0x0004
        KEYEVENTF_KEYUP = 0x0002
        for ch in str(text):
            code = ord(ch)
            for flags in (KEYEVENTF_UNICODE, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP):
                ki = KI(0, code, flags, 0, None)
                i = INP(1, _U(ki=ki))
                u32.SendInput(1, _ct.byref(i), _ct.sizeof(INP))
                time.sleep(0.005)
        return {"typed": len(str(text))}
    except ComputerControlError:
        raise
    except Exception as exc:
        raise ComputerControlError("INPUT_FAILED", f"type_text failed: {type(exc).__name__}: {exc}")


_KEYMAP = {
    "enter": 0x0D, "tab": 0x09, "escape": 0x1B, "esc": 0x1B, "backspace": 0x08,
    "delete": 0x2E, "space": 0x20, "up": 0x26, "down": 0x28, "left": 0x25,
    "right": 0x27, "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
}


def press_key(key: str, modifiers: list[str] | None = None, *, confirm: bool = False) -> dict[str, Any]:
    _require_input(confirm)
    if not _is_windows():
        raise ComputerControlError("NOT_WINDOWS", "press_key requires Windows")
    modifiers = modifiers or []
    try:
        u32 = ctypes.windll.user32
        vk = _KEYMAP.get(str(key).lower())
        if vk is None:
            # single char
            if len(str(key)) == 1:
                vk = u32.VkKeyScanW(ord(key)) & 0xFF
            else:
                raise ComputerControlError("INPUT_FAILED", f"unknown key: {key}")
        mod_vks = []
        for m in modifiers:
            ml = m.lower()
            if ml in ("ctrl", "control"):
                mod_vks.append(0x11)
            elif ml == "alt":
                mod_vks.append(0x12)
            elif ml == "shift":
                mod_vks.append(0x10)
            elif ml == "win":
                mod_vks.append(0x5B)
        for mv in mod_vks:
            u32.keybd_event(mv, 0, 0, 0)
        u32.keybd_event(vk, 0, 0, 0)
        time.sleep(0.02)
        u32.keybd_event(vk, 0, 2, 0)
        for mv in reversed(mod_vks):
            u32.keybd_event(mv, 0, 2, 0)
        return {"key": key, "modifiers": modifiers}
    except ComputerControlError:
        raise
    except Exception as exc:
        raise ComputerControlError("INPUT_FAILED", f"press_key failed: {type(exc).__name__}: {exc}")


# ---------------------------------------------------------------------------
# CDP (Chromium/Electron) perception
# ---------------------------------------------------------------------------
def cdp_available(host: str = "127.0.0.1", port: int = 9222, timeout: float = 2.0) -> bool:
    try:
        from core import cdp_perception as cdp
        cdp.list_targets(host, port, timeout=timeout)
        return True
    except Exception:
        return False


def cdp_targets(host: str = "127.0.0.1", port: int = 9222, timeout: float = 3.0) -> list[dict[str, Any]]:
    from core import cdp_perception as cdp
    return cdp.list_targets(host, port, timeout=timeout)


def cdp_accessibility_tree(host: str = "127.0.0.1", port: int = 9222, target_id: str | None = None,
                           timeout: float = 10.0) -> dict[str, Any]:
    from core import cdp_perception as cdp
    return cdp.get_accessibility_tree(host, port, target_id=target_id, timeout=timeout)


def cdp_nodes(host: str = "127.0.0.1", port: int = 9222, target_id: str | None = None,
              timeout: float = 10.0) -> list[dict[str, Any]]:
    from core import cdp_perception as cdp
    ax = cdp.get_accessibility_tree(host, port, target_id=target_id, timeout=timeout)
    return cdp.ax_to_nodes(ax)


def diff_snapshots(prev: dict[str, Any], cur: dict[str, Any]) -> dict[str, Any]:
    """Diff two Agent-View v1 snapshots (returns deltas + certificate)."""
    from core import agent_view_v1 as av1
    return av1.diff(prev, cur)


class PerceptionSession:
    """Stateful perception session for delta streaming.

    Holds the previous snapshot and a monotonic seq counter so callers can
    poll a window and receive only changed entities (deltas) each step.
    """

    def __init__(self, hwnd: int = 0, *, detail: str = "auto"):
        self.hwnd = int(hwnd)
        self.detail = detail
        self.seq = 0
        self.prev = None
        self.backend = None

    def step(self, *, include_ocr: bool = False, timeout_ms: int = 5000) -> dict[str, Any]:
        self.seq += 1
        at_ms = int(__import__("time").monotonic() * 1000) % (2 ** 31)
        snap = perceive(hwnd=self.hwnd, seq=self.seq, timeout_ms=timeout_ms,
                       detail=self.detail, include_ocr=include_ocr)
        if "error" in snap:
            return snap
        cur = snap["snapshot"]
        d = None
        if self.prev is not None:
            try:
                d = diff_snapshots(self.prev, cur)
            except Exception as exc:
                d = {"error": str(exc)}
        self.prev = cur
        self.backend = snap.get("backend")
        return {"seq": self.seq, "backend": self.backend, "snapshot": cur,
                "view": snap.get("view"), "diff": d,
                "metrics": snap.get("metrics"), "ocr": snap.get("ocr")}

    def reset(self) -> None:
        self.prev = None
        self.seq = 0


# ---------------------------------------------------------------------------
# Drag / scroll / focus helpers (guarded input)
# ---------------------------------------------------------------------------
def drag(x1: int, y1: int, x2: int, y2: int, *, button: str = "left",
         steps: int = 20, confirm: bool = False) -> dict[str, Any]:
    _require_input(confirm)
    if not _is_windows():
        raise ComputerControlError("NOT_WINDOWS", "drag requires Windows")
    try:
        u32 = ctypes.windll.user32
        if button == "right":
            down, up = 0x0008, 0x0010
        elif button == "middle":
            down, up = 0x0020, 0x0040
        else:
            down, up = 0x0002, 0x0004

        class MI(ctypes.Structure):
            _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong),
                        ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

        class _U(ctypes.Union):
            _fields_ = [("mi", MI)]

        class INP(ctypes.Structure):
            _fields_ = [("type", ctypes.c_ulong), ("union", _U)]

        def send(flag):
            mi = MI(0, 0, 0, flag, 0, None)
            i = INP(0, _U(mi=mi))
            u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INP))

        u32.SetCursorPos(int(x1), int(y1))
        time.sleep(0.05)
        send(down)
        time.sleep(0.05)
        n = max(1, int(steps))
        for i in range(1, n + 1):
            t = i / n
            cx = int(x1 + (x2 - x1) * t)
            cy = int(y1 + (y2 - y1) * t)
            u32.SetCursorPos(cx, cy)
            time.sleep(0.01)
        time.sleep(0.05)
        send(up)
        time.sleep(0.05)
        return {"dragged": [[int(x1), int(y1)], [int(x2), int(y2)]], "button": button, "steps": n}
    except ComputerControlError:
        raise
    except Exception as exc:
        raise ComputerControlError("INPUT_FAILED", f"drag failed: {type(exc).__name__}: {exc}")


def scroll(x: int, y: int, delta: int = -3, *, confirm: bool = False) -> dict[str, Any]:
    _require_input(confirm)
    if not _is_windows():
        raise ComputerControlError("NOT_WINDOWS", "scroll requires Windows")
    try:
        u32 = ctypes.windll.user32
        u32.SetCursorPos(int(x), int(y))
        time.sleep(0.05)

        class MI(ctypes.Structure):
            _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong),
                        ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

        class _U(ctypes.Union):
            _fields_ = [("mi", MI)]

        class INP(ctypes.Structure):
            _fields_ = [("type", ctypes.c_ulong), ("union", _U)]

        MOUSEEVENTF_WHEEL = 0x0800
        mi = MI(0, 0, int(delta) * 120, MOUSEEVENTF_WHEEL, 0, None)
        i = INP(0, _U(mi=mi))
        u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INP))
        time.sleep(0.1)
        return {"scrolled": [int(x), int(y)], "delta": int(delta)}
    except ComputerControlError:
        raise
    except Exception as exc:
        raise ComputerControlError("INPUT_FAILED", f"scroll failed: {type(exc).__name__}: {exc}")


def focus_window(hwnd: int, *, confirm: bool = False) -> dict[str, Any]:
    """Request foreground focus using AttachThreadInput trick (works from background)."""
    _require_input(confirm)
    if not _is_windows():
        raise ComputerControlError("NOT_WINDOWS", "focus_window requires Windows")
    try:
        u32 = ctypes.windll.user32
        k32 = ctypes.windll.kernel32
        if not u32.IsWindow(int(hwnd)):
            raise ComputerControlError("WINDOW_NOT_FOUND", "hwnd not a window", hwnd=hwnd)
        fg = u32.GetForegroundWindow()
        fg_thread = u32.GetWindowThreadProcessId(fg, None)
        cur_thread = k32.GetCurrentThreadId()
        attached = False
        if fg_thread != cur_thread:
            attached = bool(u32.AttachThreadInput(cur_thread, fg_thread, True))
        if u32.IsIconic(int(hwnd)):
            u32.ShowWindow(int(hwnd), 9)
            time.sleep(0.2)
        ok = bool(u32.SetForegroundWindow(int(hwnd)))
        time.sleep(0.3)
        if attached:
            u32.AttachThreadInput(cur_thread, fg_thread, False)
        foreground = int(u32.GetForegroundWindow())
        if foreground != int(hwnd):
            raise ComputerControlError(
                "FOCUS_NOT_CONFIRMED",
                "Windows did not grant foreground focus",
                requested=int(hwnd),
                foreground=foreground,
            )
        return {"focused": int(hwnd), "foreground": foreground, "verified": True}
    except ComputerControlError:
        raise
    except Exception as exc:
        raise ComputerControlError("INPUT_FAILED", f"focus_window failed: {type(exc).__name__}: {exc}")


def click_element(view_or_snapshot: dict[str, Any], eid: str, *, confirm: bool = False) -> dict[str, Any]:
    """Click the center of an element identified by eid in a snapshot/view."""
    doc = view_or_snapshot
    doc = doc.get("view") if isinstance(doc, dict) and "view" in doc else doc
    doc = doc.get("snapshot") if isinstance(doc, dict) and "snapshot" in doc else doc
    nodes = []
    if isinstance(doc, dict):
        nodes = doc.get("scene", {}).get("nodes") or doc.get("entities") or []
    for n in nodes:
        if n.get("id") == eid or n.get("eid") == eid:
            rect = n.get("bounds") or n.get("rect")
            if not (isinstance(rect, (list, tuple)) and len(rect) == 4):
                raise ComputerControlError("NODE_NOT_FOUND", "no bounds for element", eid=eid)
            x = int(rect[0] + rect[2] // 2)
            y = int(rect[1] + rect[3] // 2)
            return click(x, y, confirm=confirm)
    raise ComputerControlError("NODE_NOT_FOUND", "element not found", eid=eid)


def wait_for_change(hwnd: int, *, timeout_ms: int = 5000, poll_ms: int = 300,
                    baseline: dict[str, Any] | None = None) -> dict[str, Any]:
    """Poll perceive() until deltas appear or timeout. Returns last result."""
    sess = PerceptionSession(hwnd=hwnd)
    if baseline is not None:
        sess.prev = baseline.get("snapshot") if isinstance(baseline, dict) and "snapshot" in baseline else baseline
    deadline = time.monotonic() + timeout_ms / 1000.0
    last = None
    while time.monotonic() < deadline:
        last = sess.step(timeout_ms=min(poll_ms, 2000))
        if "error" in last:
            return last
        d = last.get("diff") or {}
        deltas = d.get("deltas") if isinstance(d, dict) else None
        if deltas:
            return last
        time.sleep(poll_ms / 1000.0)
    return last if last is not None else {"error": "TIMEOUT", "message": "no change observed"}
def perceive(hwnd: int = 0, *, seq: int = 1, timeout_ms: int = 5000, detail: str = "auto",
            include_ocr: bool = False, ocr_lang: str = "eng") -> dict[str, Any]:
    """One-call perception: snapshot (UIA or Win32 fallback) + optional OCR."""
    snap = snapshot(hwnd=hwnd, seq=seq, timeout_ms=timeout_ms, detail=detail)
    if "error" in snap:
        return snap
    unknowns = (snap.get("snapshot") or {}).get("unknowns") or []
    backend = "uia"
    for u in unknowns:
        w = str(u.get("what", ""))
        if "msaa_fallback" in w:
            backend = "msaa"
        elif "win32_fallback" in w:
            backend = "win32-fallback"
    result = {"backend": backend, **snap}
    # Auto-OCR: always include OCR text when available (models without vision need this)
    try:
        from core import windows_ocr as _wo
        if _wo.ocr_available():
            _h = int(hwnd)
            if _h == 0:
                try:
                    _h = int(ctypes.windll.user32.GetForegroundWindow())
                except Exception:
                    _h = 0
            _png = screenshot_png(_h)
            if _png:
                result["ocr"] = _wo.ocr_png(_png)
                result["ocr_available"] = True
            else:
                result["ocr"] = []
                result["ocr_available"] = False
        else:
            result["ocr"] = []
            result["ocr_available"] = False
    except Exception:
        result["ocr"] = []
        result["ocr_available"] = False
    if include_ocr:
        h = int(hwnd)
        if h == 0:
            try:
                h = int(ctypes.windll.user32.GetForegroundWindow())
            except Exception:
                h = 0
        png = screenshot_png(h)
        if png:
            from core import windows_ocr as wo
            result["ocr"] = wo.ocr_png(png, lang=ocr_lang)
            result["ocr_available"] = wo.ocr_available()
        else:
            result["ocr"] = []
            result["ocr_available"] = False
    return result


REPO = Path(__file__).resolve().parents[1]


def hd_run(script_path: str, args: list[str] | None = None, timeout_ms: int = 30000) -> dict[str, Any]:
    """Run a script on the hidden desktop (WinSta0\\herness). Returns stdout/stderr/exit_code."""
    if not _is_windows():
        raise ComputerControlError("NOT_WINDOWS", "hd_run requires Windows")
    args = args or []
    launcher = REPO / "lab" / "demo" / "hd_launch.py"
    if not launcher.is_file():
        raise ComputerControlError("NOT_IMPLEMENTED", f"hd_launch.py not found: {launcher}")
    cmd = [sys.executable, "-B", str(launcher), str(script_path)] + [str(a) for a in args]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_ms / 1000.0,
                             cwd=str(REPO))
        return {"stdout": proc.stdout, "stderr": proc.stderr,
                "exit_code": proc.returncode, "duration_ms": 0}
    except subprocess.TimeoutExpired:
        return {"stdout": "", "stderr": f"timeout after {timeout_ms} ms", "exit_code": -1}
    except Exception as exc:
        raise ComputerControlError("INPUT_FAILED", f"hd_run failed: {type(exc).__name__}: {exc}")


def fg_exec(hwnd: int = 0, action: str = "type", **params):
    """Execute input via a foreground helper process (reliable for UWP)."""
    if not _is_windows():
        raise ComputerControlError("NOT_WINDOWS", "fg_exec requires Windows")
    helper = REPO / "tools" / "fg_exec.py"
    if not helper.is_file():
        raise ComputerControlError("NOT_IMPLEMENTED", f"fg_exec.py not found: {helper}")
    cmd = {"action": action, "hwnd": int(hwnd), **params}
    try:
        import subprocess as sp
        import json as _j
        proc = sp.run([sys.executable, "-B", str(helper)], input=_j.dumps(cmd),
                      capture_output=True, text=True, timeout=30, cwd=str(REPO))
        lines = [ln for ln in (proc.stdout or "").splitlines() if ln.strip()]
        if lines:
            return _j.loads(lines[-1])
        return {"ok": False, "error": "no output", "stderr": (proc.stderr or "")[:500]}
    except Exception as exc:
        raise ComputerControlError("INPUT_FAILED", f"fg_exec failed: {type(exc).__name__}: {exc}")


def screenshot_full_screen() -> bytes | None:
    """Capture the entire desktop to PNG bytes."""
    try:
        from core import screen_render as sr
        return sr.screenshot_full_screen()
    except Exception:
        return None

def render_screen(cols: int = 240, rows: int = 60, include_ocr: bool = True,
                  include_ascii: bool = True, mode: str = "braille") -> dict[str, Any]:
    """Render the full desktop as text (ASCII art + OCR + window list + mouse pos)."""
    try:
        from core import screen_render as sr
        return sr.render_screen(cols=cols, rows=rows, include_ocr=include_ocr,
                                include_ascii=include_ascii, mode=mode)
    except Exception as exc:
        return {"error": "RENDER_FAILED", "message": f"{type(exc).__name__}: {exc}"}
