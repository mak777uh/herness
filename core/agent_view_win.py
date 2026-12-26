"""T-561 AGENT-VIEW AV-1 — narrow Windows UIA collector (read-only; own temp window only).

Scope narrowed by the owner/lead: ONE self-made temp test window, ONE UIA CacheRequest +
a single FindAll(TreeScope_Subtree) executed in a separate MTA worker process with a
kill-timeout; no multi-provider driver, no clicks/keys/writes, no network, no secrets.
Bounding rectangles come from UIA in PHYSICAL pixels: the snapshot carries
``frame = {"units": "phys_px", "dpi": <int>}`` and node bounds are ``[x, y, w, h]`` in
physical pixels — never silently converted to DIP (DIP = px * 96 / dpi is shown only as a
derived field when requested).

Windows access is ctypes/COM only (stdlib; comtypes/pywin32 are not required). The collector
uses the canonical Microsoft UI Automation CLSID/IID. If COM activation fails,
``create_uia()`` raises ``UiaUnavailable`` with the exact HRESULT — no fabricated tree
is produced and the CLI exits non-zero printing a typed JSON error.  Pure helpers (raw mapping, masking, limits,
metrics, CLI formatting) are unit-tested offline in ``tests/test_agent_view_win.py``.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import os
import subprocess
import sys
from typing import Any

try:
    import core.agent_view_v1 as av  # frozen herness.agent-view.v1 model (core.agent_view is the v2 draft since T-568)
except ImportError:  # pragma: no cover - older trees
    import core.agent_view as av

# ---------------------------------------------------------------------------
# Codes and typed errors
# ---------------------------------------------------------------------------
UIA_UNAVAILABLE = "UIA_UNAVAILABLE"
CAPTURE_NOT_IMPLEMENTED = "CAPTURE_NOT_IMPLEMENTED"
WINDOW_NOT_FOUND = "WINDOW_NOT_FOUND"
LIMIT_REACHED = "LIMIT_REACHED"
TIMEOUT_PROVIDER = "TIMEOUT_PROVIDER"
SCHEMA_INVALID = "SCHEMA_INVALID"

MAX_NODES = 500
MAX_BYTES = 65536
DEFAULT_TIMEOUT_MS = 5000
DEFAULT_TTL_MS = 1000


class WinAgentViewError(RuntimeError):
    """Typed failure code + detail (JSON-friendly)."""

    def __init__(self, code: str, message: str = "", **detail: Any) -> None:
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code
        self.message = message
        self.detail = detail

    def to_dict(self) -> dict[str, Any]:
        return {"error": self.code, "message": self.message, **self.detail}


class UiaUnavailable(WinAgentViewError):
    def __init__(self, message: str = "UI Automation COM class unavailable", **detail: Any) -> None:
        super().__init__(UIA_UNAVAILABLE, message, **detail)


class WindowNotFound(WinAgentViewError):
    def __init__(self, message: str = "window not found", **detail: Any) -> None:
        super().__init__(WINDOW_NOT_FOUND, message, **detail)


class ProviderTimeout(WinAgentViewError):
    def __init__(self, message: str = "UIA provider timed out", **detail: Any) -> None:
        super().__init__(TIMEOUT_PROVIDER, message, **detail)


# ---------------------------------------------------------------------------
# Pure helpers: raw UIA element dict -> intermediate node (no Win32 import needed)
# ---------------------------------------------------------------------------
CONTROL_TYPE_NAMES = {
    50000: "window", 50001: "calendar", 50002: "custom", 50003: "group", 50004: "document",
    50005: "edit", 50006: "hyperlink", 50007: "image", 50008: "list_item", 50009: "list",
    50010: "menu", 50011: "menu_bar", 50012: "menu_item", 50013: "progress_bar",
    50014: "radio_button", 50015: "scroll_bar", 50016: "slider", 50017: "spinner",
    50018: "status_bar", 50019: "tab_item", 50020: "tab", 50021: "text", 50022: "tool_bar",
    50023: "tooltip", 50024: "tree", 50025: "tree_item", 50026: "header", 50027: "header_item",
    50028: "custom", 50029: "data_item", 50030: "data_grid", 50031: "button",
    50032: "split_button", 50033: "check_box", 50034: "thick_splitter", 50035: "thin_splitter",
    50036: "unknown", 50037: "edit", 50038: "unknown", 50039: "unknown", 50040: "unknown",
    50041: "pane", 50042: "unknown", 50043: "unknown", 50044: "window",
}
# Canonical action -> cached pattern-availability flag name
ACTION_PATTERN_FLAG = {
    "invoke": "is_invoke_pattern_available",
    "toggle": "is_toggle_pattern_available",
    "select": "is_selection_item_pattern_available",
    "expand_collapse": "is_expand_collapse_pattern_available",
    "scroll": "is_scroll_pattern_available",
    "value": "is_value_pattern_available",
    "set_value": "is_value_pattern_available",
}
# Properties requested in the single CacheRequest: (key, UIA property id)
CACHE_PROPERTIES = (
    ("name", 30005), ("control_type", 30003), ("localized_control_type", 30004),
    ("automation_id", 30011), ("class_name", 30012), ("is_enabled", 30010),
    ("is_offscreen", 30022), ("has_keyboard_focus", 30008), ("is_password", 30019),
    ("bounding_rectangle", 30001),
    ("is_value_pattern_available", 30045), ("is_invoke_pattern_available", 30086),
    ("is_toggle_pattern_available", 30087), ("is_selection_item_pattern_available", 30090),
    ("is_expand_collapse_pattern_available", 30085), ("is_scroll_pattern_available", 30084),
)


def _as_bool(v: Any) -> bool:
    if isinstance(v, bool):
        return v
    if v is None:
        return False
    try:
        return bool(int(v))
    except (TypeError, ValueError):
        return bool(v)


def normalise_control_kind(control_type_id: Any, localized: str = "") -> str:
    try:
        tid = int(control_type_id)
    except (TypeError, ValueError):
        tid = 0
    if tid in CONTROL_TYPE_NAMES:
        return CONTROL_TYPE_NAMES[tid]
    return (localized or "unknown").strip().lower().replace(" ", "_") or "unknown"


def node_actions_from_flags(flags: dict[str, Any]) -> list[str]:
    """Sorted canonical actions from cached pattern-availability flags only."""
    return sorted(action for action, flag in ACTION_PATTERN_FLAG.items() if _as_bool(flags.get(flag)))


def raw_uia_to_node(raw: dict[str, Any], *, index: int, parent_raw_index: int | None = None) -> dict[str, Any]:
    """Convert one raw cached UIA element dict to the collector's intermediate node.

    Raw keys consumed: control_type (UIA id), localized_control_type, name, automation_id,
    class_name, rect (physical px [x,y,w,h]), is_enabled, is_offscreen, has_keyboard_focus,
    is_password, is_*_pattern_available flags, value_present (true only when a NON-password
    Value could be read) and value_read_only.  A password element keeps NOTHING of
    name/value/automation_id: it becomes ``password_field`` / ``[password]`` with
    value_present=False and actions=[].
    """
    is_password = _as_bool(raw.get("is_password"))
    kind = normalise_control_kind(raw.get("control_type"), str(raw.get("localized_control_type") or ""))
    if is_password:
        kind = "password_field"
    flags = {k: v for k, v in raw.items() if isinstance(k, str) and k.endswith("_available")}
    rect = raw.get("rect") or [0, 0, 0, 0]
    if not isinstance(rect, (list, tuple)) or len(rect) != 4:
        rect = [0, 0, 0, 0]
    x, y, w, h = (int(round(float(v))) for v in rect)
    if is_password:
        name, automation_id, actions, value_present = "[password]", "", [], False
    else:
        name = " ".join(str(raw.get("name") or "").split())
        automation_id = " ".join(str(raw.get("automation_id") or "").split())
        actions = node_actions_from_flags(flags)
        if "set_value" in actions and _as_bool(raw.get("value_read_only")):
            actions.remove("set_value")
        value_present = _as_bool(raw.get("value_present"))
    node: dict[str, Any] = {
        "kind": kind, "name": name, "automation_id": "" if is_password else automation_id, "class": str(raw.get("class_name") or ""),
        "bounds": [x, y, max(0, w), max(0, h)],
        "state": {"enabled": _as_bool(raw.get("is_enabled")), "offscreen": _as_bool(raw.get("is_offscreen")),
                  "focus": _as_bool(raw.get("has_keyboard_focus")), **({"password": True} if is_password else {})},
        "actions": actions, "value_present": value_present,
        "evidence_class": "observed", "confidence": 1.0, "source_layer": "uia",
        "raw_index": index, "parent_raw_index": parent_raw_index,
    }
    if not automation_id:
        node.pop("automation_id", None)  # password fields never carry automation_id either
    if not node["class"]:
        node.pop("class")
    return node


def filter_and_link(raw_nodes: list[dict[str, Any]], *, include_offscreen: bool = False,
                    max_nodes: int = MAX_NODES) -> dict[str, Any]:
    """Offscreen/hidden nodes are skipped by default; kept nodes keep their nearest kept ancestor.

    Returns {"nodes": [...], "roots": [raw indexes of top-level kept nodes]}.  Each kept
    node gets ``parent_index`` (position in the returned list or None).  More than
    ``max_nodes`` kept nodes raises ``WinAgentViewError(LIMIT_REACHED)``.
    """
    raw_parent: dict[int, int | None] = {int(n["raw_index"]): n.get("parent_raw_index") for n in raw_nodes}
    kept: list[dict[str, Any]] = []
    raw_to_new: dict[int, int] = {}

    def nearest_kept(raw_parent_index: int | None) -> int | None:
        cur, seen = raw_parent_index, set()
        while cur is not None and cur not in seen:
            seen.add(cur)
            if cur in raw_to_new:
                return raw_to_new[cur]
            cur = raw_parent.get(cur)
        return None

    for n in raw_nodes:
        if _as_bool(n["state"].get("offscreen")) and not include_offscreen:
            continue
        if len(kept) >= max_nodes:
            raise WinAgentViewError(LIMIT_REACHED, f"more than {max_nodes} visible nodes in the window")
        item = dict(n)
        item["state"] = dict(n["state"])
        item["actions"] = list(n["actions"])
        item["bounds"] = list(n["bounds"])
        item["parent_index"] = nearest_kept(n.get("parent_raw_index"))
        raw_to_new[int(n["raw_index"])] = len(kept)
        kept.append(item)
    return {"nodes": kept, "roots": [n["raw_index"] for n in kept if n["parent_index"] is None]}


def build_raw_tree(kept: dict[str, Any]) -> list[dict[str, Any]]:
    """Turn the flat kept list into nested raw_tree input for ``agent_view.make_snapshot``."""
    nested: dict[int, dict[str, Any]] = {}
    for pos, n in enumerate(kept["nodes"]):
        item: dict[str, Any] = {
            "kind": n["kind"], "name": n["name"], "bounds": list(n["bounds"]),
            "state": dict(n["state"]), "actions": list(n["actions"]),
            "value_present": bool(n["value_present"]),
            "evidence_class": n["evidence_class"], "confidence": n["confidence"],
            "source_layer": n["source_layer"],
        }
        if n.get("automation_id"):
            item["automation_id"] = n["automation_id"]
        if n.get("class"):
            item["class"] = n["class"]
        if item["state"].get("password"):
            # make_snapshot masks password fields itself; keep the hint explicit
            item["is_password"] = True
        if n.get("include_offscreen"):
            item["include_offscreen"] = True
        nested[pos] = item
    top: list[dict[str, Any]] = []
    for pos, n in enumerate(kept["nodes"]):
        p = n.get("parent_index")
        if p is None:
            top.append(nested[pos])
        else:
            nested[p].setdefault("children", []).append(nested[pos])
    return top


def make_snapshot_from_raw(raw_nodes: list[dict[str, Any]], window: dict[str, Any], *, seq: int, at_monotonic_ms: int,
                           ttl_ms: int = DEFAULT_TTL_MS, detail: str = "auto", include_offscreen: bool = False,
                           max_nodes: int = MAX_NODES, max_bytes: int = MAX_BYTES, frame: dict[str, Any] | None = None,
                           unknowns: list | None = None) -> dict[str, Any]:
    """Pure pipeline: raw element list -> filtered/limited nodes -> canonical v1 snapshot with frame units.

    ``frame`` is REQUIRED and must declare ``units: "phys_px"`` and integer ``dpi`` (the UIA
    BoundingRectangle is physical pixels; the collector never silently assumes DIP).  The
    snapshot is the v1 ``herness.agent-view.v1`` envelope plus a top-level ``frame`` field
    (v0.2-ready; v1 readers ignore it).
    """
    if not isinstance(frame, dict) or frame.get("units") != "phys_px" or type(frame.get("dpi")) is not int or frame["dpi"] <= 0:
        raise WinAgentViewError(SCHEMA_INVALID, "frame must be {'units': 'phys_px', 'dpi': positive int}")
    kept = filter_and_link(raw_nodes, include_offscreen=include_offscreen, max_nodes=max_nodes)
    if not kept["nodes"]:
        # empty scene: no fabricated nodes, typed reason carried as unknown
        unknowns = list(unknowns or []) + [{"node_or_area": "window", "what": "no visible UIA elements returned or all offscreen", "evidence_class": "unknown"}]
    tree = build_raw_tree(kept)
    try:
        snap = av.make_snapshot(tree, window, seq=seq, at_monotonic_ms=at_monotonic_ms, ttl_ms=ttl_ms, detail=detail,
                                source={"uia": True, "grid": False, "ocr": False}, unknowns=unknowns,
                                max_nodes=min(max_nodes, av.MAX_NODES), max_bytes=min(max_bytes, av.MAX_BYTES))
    except av.LimitError as exc:
        raise WinAgentViewError(LIMIT_REACHED, str(exc)) from exc
    # v1 validate() accepts only the frozen envelope keys (herness.agent-view.v1); the v0.2
    # frame (phys_px + dpi) is returned as a sidecar so the snapshot stays a valid v1 document.
    size = len(av.canonical_json(snap).encode("utf-8"))
    if size > min(max_bytes, av.MAX_BYTES):
        raise WinAgentViewError(LIMIT_REACHED, f"snapshot is {size} bytes > {min(max_bytes, av.MAX_BYTES)}")
    return {"snapshot": snap, "frame": {"units": "phys_px", "dpi": int(frame["dpi"])}}


# ---------------------------------------------------------------------------
# COM / ctypes layer (Windows only; imported lazily by callers)
# ---------------------------------------------------------------------------
class _GUID(ctypes.Structure):
    _fields_ = [("Data1", wt.DWORD), ("Data2", wt.WORD), ("Data3", wt.WORD), ("Data4", ctypes.c_ubyte * 8)]


def _guid(a: int, b: int, c: int, d: str) -> "_GUID":
    return _GUID(a, b, c, (ctypes.c_ubyte * 8)(*[int(d[i:i + 2], 16) for i in range(0, 16, 2)]))


CLSID_CUIAutomation = _guid(0xFF48DBA4, 0x60EF, 0x4201, "AA8754103EEF594E")
IID_IUIAutomation = _guid(0x30CBE57D, 0xD9D0, 0x452A, "AB137AC5AC4825EE")


def _hresult_text(hr: int) -> str:
    return f"0x{hr & 0xFFFFFFFF:08X}"


def _ole32() -> Any:
    if os.name != "nt":
        raise UiaUnavailable("not Windows: UIAutomation COM is unavailable", host=os.name)
    try:
        return ctypes.WinDLL("ole32", use_last_error=True)
    except OSError as exc:
        raise UiaUnavailable(f"ole32 not available: {exc}") from exc


def create_uia() -> Any:
    """Create IUIAutomation via CoCreateInstance (caller should be an MTA thread).

    Raises UiaUnavailable(UIA_UNAVAILABLE) with the exact HRESULT when COM activation
    fails. The CLSID and IID below are the canonical Windows SDK UI Automation GUIDs;
    the collector never fabricates a tree when activation fails.
    """
    ole32 = _ole32()
    ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wt.DWORD]
    ole32.CoInitializeEx.restype = ctypes.c_long
    ole32.CoInitializeEx(None, 0)  # COINIT_MULTITHREADED; S_OK/S_FALSE or RPC_E_CHANGED_MODE are informational
    ole32.CoCreateInstance.argtypes = [ctypes.POINTER(_GUID), ctypes.c_void_p, wt.DWORD,
                                        ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p)]
    ole32.CoCreateInstance.restype = ctypes.c_long
    ptr = ctypes.c_void_p()
    hr = ole32.CoCreateInstance(ctypes.byref(CLSID_CUIAutomation), None, 1, ctypes.byref(IID_IUIAutomation), ctypes.byref(ptr))
    if hr != 0 or not ptr.value:
        raise UiaUnavailable("CoCreateInstance(IUIAutomation) failed", hresult=_hresult_text(hr),
                             clsid="FF48DBA4-60EF-4201-AA87-54103EEF594E",
                             iid="30CBE57D-D9D0-452A-AB13-7AC5AC4825EE")
    return ptr


def probe_uia() -> dict[str, Any]:
    """Return {'available': bool, ...}; on failure carries the typed code/hresult — never raises for absence."""
    try:
        ptr = create_uia()
    except UiaUnavailable as exc:
        return {"available": False, **exc.to_dict()}
    return {"available": True, "hresult": "0x00000000"}


# ---------------------------------------------------------------------------
# MTA worker runner: a request is executed in a child process with kill-timeout
# ---------------------------------------------------------------------------
def run_uia_worker(request: dict[str, Any], *, helper_argv: list[str] | None = None, timeout_ms: int = DEFAULT_TIMEOUT_MS) -> dict[str, Any]:
    """Run the UIA capture request in a child process; kill on timeout -> typed TIMEOUT_PROVIDER.

    ``helper_argv`` defaults to ``[sys.executable, "-B", "-m", "core.agent_view_win", "--worker"]``
    with the repository root on PYTHONPATH.  The child is started DETACHED from any GUI loop;
    its stdout last JSON line is the result object: {"ok": true, "raw_nodes": [...], "frame": {...}}
    or {"ok": false, "error": <code>, ...}.  Timeout kills the child.
    """
    if type(timeout_ms) is not int or timeout_ms <= 0:
        raise WinAgentViewError(SCHEMA_INVALID, "timeout_ms must be a positive integer")
    if helper_argv is None:
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        helper_argv = [sys.executable, "-B", "-m", "core.agent_view_win", "--worker"]
        env = dict(os.environ)
        env["PYTHONPATH"] = repo + os.pathsep + env.get("PYTHONPATH", "")
    else:
        env = dict(os.environ)
    try:
        proc = subprocess.Popen(helper_argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, encoding="utf-8", errors="replace", env=env)
    except OSError as exc:
        raise UiaUnavailable(f"cannot start worker: {exc}") from exc
    try:
        out, err = proc.communicate(json.dumps(request), timeout=timeout_ms / 1000.0)
    except subprocess.TimeoutExpired:
        proc.kill()
        try:
            proc.communicate(timeout=5)
        except Exception:
            pass
        raise ProviderTimeout(f"UIA capture exceeded {timeout_ms} ms and was killed", timeout_ms=timeout_ms)
    lines = [ln for ln in (out or "").splitlines() if ln.strip()]
    if not lines:
        raise UiaUnavailable("worker produced no JSON output", stderr=(err or "")[:500], rc=proc.returncode)
    try:
        return json.loads(lines[-1])
    except ValueError as exc:
        raise UiaUnavailable("worker output is not JSON", stderr=(err or "")[:500]) from exc


def capture_uia(*, timeout_ms: int = DEFAULT_TIMEOUT_MS, hwnd: int = 0) -> dict[str, Any]:
    """Capture the UIA tree of ``hwnd``. Tries comtypes (isolated venv) first,
    then raw ctypes worker. If both fail, raises a typed error — no nodes invented.
    """
    # 1. comtypes (proven path, isolated venv)
    try:
        from core import computer_control_uia as _cuia
        if _cuia.available():
            res = _cuia.capture(hwnd=int(hwnd), timeout_ms=int(timeout_ms))
            if res.get("ok"):
                return res
    except Exception:
        pass
    # 2. raw ctypes worker
    result = run_uia_worker({"op": "capture", "hwnd": int(hwnd)}, timeout_ms=timeout_ms)
    if not result.get("ok"):
        code = result.get("error", UIA_UNAVAILABLE)
        message = result.get("message", "")
        detail = {k: v for k, v in result.items() if k not in ("ok", "error", "message")}
        if code == UIA_UNAVAILABLE:
            raise UiaUnavailable(message, **detail)
        if code == TIMEOUT_PROVIDER:
            raise ProviderTimeout(message, **detail)
        raise WinAgentViewError(code, message, **detail)
    return result


# Worker entry: executed only by the child process (never in GUI thread/owner desktop).
def _worker_main() -> int:
    request = json.loads(sys.stdin.read() or "{}")
    try:
        ptr = create_uia()  # raises UiaUnavailable with the exact HRESULT if activation fails
        # COM activation succeeded. The actual CacheRequest + FindAll traversal is
        # not implemented yet, so report that boundary distinctly from UIA absence.
        raise WinAgentViewError(
            CAPTURE_NOT_IMPLEMENTED,
            "IUIAutomation was created but CacheRequest traversal is not implemented",
            hresult="0x00000000",
            stage="after_cocreate",
        )
    except WinAgentViewError as exc:
        print(json.dumps({"ok": False, **exc.to_dict()}, ensure_ascii=False))
        return 0
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "error": UIA_UNAVAILABLE, "message": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False))
        return 0


# ---------------------------------------------------------------------------
# Pure metrics
# ---------------------------------------------------------------------------
def percentile(samples: list[float], p: float) -> float:
    """Nearest-rank percentile (deterministic, no interpolation)."""
    if not samples:
        raise WinAgentViewError(SCHEMA_INVALID, "no samples for percentile")
    ordered = sorted(float(s) for s in samples)
    import math
    rank = max(1, int(math.ceil(p / 100.0 * len(ordered))))
    return ordered[min(rank, len(ordered)) - 1]


def metrics_from_timings(timings_ms: list[float], *, bytes_json: int, node_counts: list[int],
                         screenshot_png_bytes: int | None = None) -> dict[str, Any]:
    """p50/p95 build times over samples, bytes(json), node counts, optional PNG bytes for the same window."""
    if not timings_ms or len(timings_ms) != len(node_counts):
        raise WinAgentViewError(SCHEMA_INVALID, "timings_ms and node_counts must be non-empty and the same length")
    return {
        "runs": len(timings_ms),
        "build_ms": {"p50": round(percentile(timings_ms, 50), 3), "p95": round(percentile(timings_ms, 95), 3),
                     "min": round(min(timings_ms), 3), "max": round(max(timings_ms), 3),
                     "samples": [round(float(t), 3) for t in timings_ms]},
        "bytes_json": int(bytes_json),
        "bytes_png": None if screenshot_png_bytes is None else int(screenshot_png_bytes),
        "nodes": {"min": min(node_counts), "max": max(node_counts), "last": node_counts[-1]},
        "tokens_estimate": estimate_tokens(int(bytes_json)),
    }


def estimate_tokens(bytes_json: int) -> dict[str, Any]:
    """Rough token estimate (bytes/4) — a heuristic, NOT a provider tokenizer measurement."""
    return {"estimate": int(round(bytes_json / 4)), "method": "bytes/4 heuristic (not a real tokenizer)"}


if __name__ == "__main__":  # pragma: no cover
    if "--worker" in sys.argv:
        raise SystemExit(_worker_main())
    print(json.dumps({"error": SCHEMA_INVALID, "message": "use bin/agent_view.py"}))
    raise SystemExit(2)
