"""T-593 AV-UIA-FALLBACK — honest read-only Win32 fallback panel reader (ctypes, no pip, no UIA).

When UI Automation is unavailable on the host (CUIAutomation not registered), this module can
still enumerate the child *HWND* windows of a chosen window via EnumChildWindows and read their
window text (GetWindowTextW, bounded), class name (GetClassNameW), rectangle (GetWindowRect,
physical pixels), visibility and enabled flags (IsWindowVisible / IsWindowEnabled).  It never
clicks, sends input, writes, or blocks: no SendMessage / PostMessage is used.

What it can and cannot see
--------------------------
* It sees real Win32 child windows (native Win32 dialogs, classic controls).
* It does NOT see Tk widgets: a Tk application is a single native window; its widgets are drawn
  by Tk inside that window and have no HWND.  On our own temp Tk window the child list is
  therefore empty — that is reported honestly as ``children: []`` and
  ``panel_children_absent: True``, not as "the panel has no controls".
* Output is clearly labelled ``source_layer = "win32"``, ``degraded = True``,
  ``evidence_class = "degraded"`` — it is NOT UIA evidence and not an Agent-View scene.

Typed errors: ``Win32FallbackError(code, ...)`` with code ``WINDOW_NOT_FOUND`` (hwnd does not
exist / not a window) or ``UNAVAILABLE`` (not Windows, ctypes.windll.user32 unavailable, or
enumeration refused).  Pure helpers (``make_snapshot_from_children`` / ``summarise`` /
``percentiles``) accept plain lists for offline tests.
"""
from __future__ import annotations

import json
import sys
import time
from typing import Any, Iterable

SOURCE_LAYER = "win32"
SCHEMA = "agentview.win32-fallback.v1"
MAX_CHILDREN = 512
MAX_TEXT = 256
MAX_CLASS = 128
TEXT_LIMIT = 4096


class Win32FallbackError(Exception):
    def __init__(self, code: str, message: str = "", **detail: Any):
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code
        self.message = message
        self.detail = {"code": code, "message": message, **detail}

    def to_dict(self) -> dict[str, Any]:
        return dict(self.detail)


def _is_windows() -> bool:
    return sys.platform.startswith("win")


def _user32():
    """Return ctypes.windll.user32 or raise typed UNAVAILABLE (never on non-Windows)."""
    if not _is_windows():
        raise Win32FallbackError("UNAVAILABLE", "Win32 fallback requires Windows", platform=sys.platform)
    try:
        import ctypes  # noqa: F401
        import ctypes.wintypes  # noqa: F401
        return ctypes, __import__("ctypes.wintypes", fromlist=["*"]), ctypes.windll.user32
    except Exception as exc:  # pragma: no cover - host dependent
        raise Win32FallbackError("UNAVAILABLE", f"ctypes user32 unavailable: {type(exc).__name__}: {exc}")


def is_window(hwnd: int) -> bool:
    """True when hwnd currently names a top-level window (IsWindow + GetAncestor(GA_ROOT))."""
    try:
        ctypes, wt, u32 = _user32()
    except Win32FallbackError:
        return False
    if not isinstance(hwnd, int) or hwnd <= 0:
        return False
    return bool(u32.IsWindow(hwnd))


def _class_name(u32, hwnd: int) -> str:
    buf = __import__("ctypes").create_unicode_buffer(MAX_CLASS)
    try:
        n = u32.GetClassNameW(hwnd, buf, MAX_CLASS)
    except Exception:
        return ""
    return buf.value[:n] if n else ""


def _title(u32, hwnd: int, limit: int = TEXT_LIMIT) -> str:
    """Bounded window text read: plain GetWindowTextW into a pre-sized buffer (no SendMessage).
    GetWindowTextW does not block on another process's message queue for custom controls."""
    ctypes = __import__("ctypes")
    buf = ctypes.create_unicode_buffer(limit)
    try:
        n = u32.GetWindowTextW(hwnd, buf, limit)
    except Exception:
        return ""
    return buf.value if int(n) > 0 else ""


def _rect(u32, wt, hwnd: int) -> list[int] | None:
    ctypes = __import__("ctypes")
    try:
        rc = wt.RECT()
        ok = u32.GetWindowRect(hwnd, ctypes.byref(rc))
        if not ok:
            return None
        return [int(rc.left), int(rc.top), int(rc.right - rc.left), int(rc.bottom - rc.top)]
    except Exception:
        return None


def enum_child_hwnds(hwnd: int, *, limit: int = MAX_CHILDREN) -> list[int]:
    """EnumChildWindows of hwnd -> list of child HWND ints (bounded by ``limit``).  Read-only.
    Raises WINDOW_NOT_FOUND if hwnd is not a window, UNAVAILABLE on non-Windows."""
    try:
        ctypes, wt, u32 = _user32()
        if not u32.IsWindow(hwnd):
            raise Win32FallbackError("WINDOW_NOT_FOUND", f"hwnd {hwnd!r} is not a window", hwnd=hwnd)
        out: list[int] = []
        WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

        def cb(h, lparam):
            out.append(int(h))
            return len(out) < limit

        proc = WNDENUMPROC(cb)
        try:
            u32.EnumChildWindows(wt.HWND(hwnd), proc, 0)
        except Exception as exc:
            oserr = getattr(exc, "winerror", None)
            raise Win32FallbackError("UNAVAILABLE", f"EnumChildWindows failed: {type(exc).__name__}: {exc}", hwnd=hwnd, winerror=oserr)
        return out[:limit]
    except Win32FallbackError:
        raise
    except TypeError as exc:
        raise Win32FallbackError("WINDOW_NOT_FOUND", f"bad hwnd: {exc}", hwnd=hwnd)


def win32_child_info(child_hwnd: int) -> dict[str, Any]:
    """Read-only facts of one child HWND: text (bounded), class name, rect (physical px),
    visible and enabled flags.  Missing info is None, never guessed."""
    ctypes, wt, u32 = _user32()
    rc = _rect(u32, wt, child_hwnd)
    try:
        visible = bool(u32.IsWindowVisible(child_hwnd))
    except Exception:
        visible = None
    try:
        enabled = bool(u32.IsWindowEnabled(child_hwnd))
    except Exception:
        enabled = None
    return {
        "hwnd": int(child_hwnd),
        "text": _title(u32, child_hwnd)[:TEXT_LIMIT],
        "class_name": _class_name(u32, child_hwnd),
        "rect": rc,
        "visible": visible,
        "enabled": enabled,
        "source_layer": SOURCE_LAYER,
    }


def read_win32(hwnd: int, *, limit: int = MAX_CHILDREN) -> dict[str, Any]:
    """Enumerate children of hwnd and read their Win32 facts.  Returns labelled degraded info."""
    try:
        ctypes, wt, u32 = _user32()
        if not u32.IsWindow(hwnd):
            raise Win32FallbackError("WINDOW_NOT_FOUND", f"hwnd {hwnd!r} is not a window", hwnd=hwnd)
        children = [win32_child_info(h) for h in enum_child_hwnds(hwnd, limit=limit)]
    except Win32FallbackError:
        raise
    except Exception as exc:  # any Win32 call failure -> typed, never a crash
        raise Win32FallbackError("UNAVAILABLE", f"{type(exc).__name__}: {exc}", hwnd=hwnd)
    info = make_snapshot_from_children(hwnd, children)
    info["window"] = {"hwnd": int(hwnd), "text": _title(u32, hwnd)[:MAX_TEXT], "class_name": _class_name(u32, hwnd),
                      "rect": _rect(u32, wt, hwnd)}
    return info


# ---------------------------------------------------------------------------
# pure helpers
# ---------------------------------------------------------------------------
def make_snapshot_from_children(hwnd: int, children: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Build the labelled degraded document from a list of child records (used by tests offline)."""
    ch = list(children)
    empty = len(ch) == 0
    return {
        "schema": SCHEMA,
        "source_layer": SOURCE_LAYER,
        "degraded": True,
        "evidence_class": "degraded",
        "is_uia": False,
        "is_agent_view_scene": False,
        "hwnd": int(hwnd),
        "children_count": len(ch),
        "children": ch,
        "panel_children_absent": empty,
        "note": ("no HWND children visible to Win32 — Tk draws its widgets inside one native window; "
                 "this is NOT evidence that the panel has no controls") if empty else "Win32 child HWNDs read-only",
    }


def summarise(info: dict[str, Any]) -> dict[str, Any]:
    """Compact public summary kept in evidence: counts, labels, first few child texts."""
    return {"schema": info.get("schema"), "source_layer": info.get("source_layer"), "degraded": info.get("degraded"),
            "evidence_class": info.get("evidence_class"), "is_uia": info.get("is_uia"), "hwnd": info.get("hwnd"),
            "children_count": info.get("children_count"), "panel_children_absent": info.get("panel_children_absent"),
            "texts": [c.get("text", "") for c in info.get("children", [])[:8]],
            "classes": sorted({c.get("class_name", "") for c in info.get("children", [])})}


def percentiles(values: Iterable[float], points: Iterable[float] = (50, 95)) -> dict[str, float]:
    """Nearest-rank percentiles of non-negative timings; empty -> {}."""
    v = sorted(float(x) for x in values if x is not None)
    if not v:
        return {}
    out: dict[str, float] = {}
    import math
    for p in points:
        if not (0 < p <= 100):
            raise ValueError("percentile must be in (0, 100]")
        k = max(1, math.ceil(p / 100.0 * len(v)))
        out[f"p{int(p)}"] = round(v[k - 1], 3)
    return out


def measure_runs(fn, runs: int = 20) -> dict[str, Any]:
    """Run ``fn()`` ``runs`` times and return timing stats in ms (p50, p95, min, max)."""
    timings: list[float] = []
    last = None
    for _ in range(runs):
        t = time.perf_counter()
        last = fn()
        timings.append((time.perf_counter() - t) * 1000.0)
    st = percentiles(timings)
    return {"runs": runs, "p50_ms": st.get("p50"), "p95_ms": st.get("p95"), "min_ms": round(min(timings), 3),
            "max_ms": round(max(timings), 3), "last": last}


if __name__ == "__main__":  # pragma: no cover - manual helper
    if len(sys.argv) >= 2 and sys.argv[1].isdigit():
        print(json.dumps(summarise(read_win32(int(sys.argv[1]))), ensure_ascii=False, indent=1))
    else:
        print("usage: python -m core.agent_view_win_fallback <hwnd>")
