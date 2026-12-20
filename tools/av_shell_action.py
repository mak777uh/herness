#!/usr/bin/env python
"""T-631 PILOT-ACTION — closed-loop action pilot on OUR OWN temp Tk window only (allowlist = our hwnd/pid).

Loop:
  1. Initial observation (DXGI dxcam capture of our window region, in memory only): OCR must show the
     initial Label "Export saved. Invoice 2026." (and the button "Save" region is known geometry).
  2. Precondition guard (pure function): hwnd valid, window visible, same pid, still at the expected screen
     rect (window alive and where expected) — otherwise DO NOT CLICK (verdict UNKNOWN / refused).
  3. Real system click: ctypes user32.SetCursorPos + SendInput(LEFTDOWN/LEFTUP) at the button centre.
     The button fires a Tk command that changes the window state: Label -> "Export saved. Invoice 2027."
     and a status Label "Saved" appears.
  4. Fresh DXGI capture -> tile-diff (av_shell_capture.tile_diff/coalesce_tiles) -> OCR of changed ROI(s)
     -> JSONL event + text terminal render (av_screen_terminal.render_screen/render_delta) + state.
  5. Verdict: after == before (no observed change) -> UNKNOWN/REFUTED; after observation contains the
     expected new text -> CONFIRMED; OCR mismatch -> MISMATCH (never confirmed).  Timing: action_dispatch_ms,
     time to first changed frame, OCR warm ms, total.

CLI:  python -B tools/av_shell_action.py --out <dir> [--frames 4] [--interval 0.15] [--margin 10]
      (run with the T-624 dxcam venv python: %TEMP%\\av-dxcam-t624\\venv\\Scripts\\python.exe)
Pure stdlib helpers for tests: check_preconditions, choose_verdict, ocr_matches, event_line,
merge_state, render_state, time_to_first_change, diff_frames.
"""
from __future__ import annotations

import argparse
import ctypes as C
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SCHEMA = "agentview.shell-action.v1"
TITLE = "AV shell action"
LABEL_OLD = "Export saved. Invoice 2026."
LABEL_NEW = "Export saved. Invoice 2027."
STATUS_TEXT = "Saved"
BUTTON = "Save"
WIN_W, WIN_H = 520, 160
BG, FG, BTN_BG = "#f4f4f4", "#101010", "#e1e1e1"
DEFAULT_TESS = Path(os.environ.get("TEMP", "")) / "dsh-t592-ocr" / "portable" / "tesseract.exe"
TESSDATA = DEFAULT_TESS.parent / "tessdata"


# =========================================================================== pure stdlib helpers
def ocr_matches(text: str, expected: str) -> bool:
    """Whitespace-normalised substring check (OCR may add surrounding words)."""
    n = lambda s: " ".join(str(s or "").split()).lower()
    return n(expected) in n(text)


def check_preconditions(win: dict[str, Any], *, expected: dict[str, Any] | None = None, now_ms: float | None = None) -> tuple[bool, list[str]]:
    """Pure guard: may we act?  ``win``: {hwnd, pid, x, y, w, h, visible, alive, title?, max_age_ms?}.
    ``expected``: {x,y,w,h,pid[,hwnd][,title]} (our own window geometry from observation).  Returns
    (ok, reasons).  Every failed condition adds a reason; ok only when reasons is empty."""
    reasons: list[str] = []
    if not win or not isinstance(win, dict):
        return False, ["no window observation"]
    exp = expected or {}
    if not win.get("alive", False):
        reasons.append("window not alive")
    if not win.get("visible", False):
        reasons.append("window not visible")
    if win.get("hwnd") in (None, 0, ""):
        reasons.append("no hwnd")
    if "pid" in win and "pid" not in exp:
        pass
    if "pid" in exp and win.get("pid") != exp.get("pid"):
        reasons.append(f"pid changed ({win.get('pid')} != {exp.get('pid')})")
    if "hwnd" in exp and exp.get("hwnd") is not None and win.get("hwnd") != exp.get("hwnd"):
        reasons.append(f"hwnd changed ({win.get('hwnd')} != {exp.get('hwnd')})")
    for k in ("x", "y", "w", "h"):
        if k in exp and win.get(k) != exp.get(k):
            reasons.append(f"{k} changed ({win.get(k)} != {exp.get(k)})")
    if "title" in exp and win.get("title") is not None and win.get("title") != exp.get("title"):
        reasons.append("title changed")
    if win.get("max_age_ms") is not None and now_ms is not None and win.get("sampled_ms") is not None:
        if now_ms - win["sampled_ms"] > win["max_age_ms"]:
            reasons.append("observation stale")
    return (len(reasons) == 0), reasons


def choose_verdict(before_text: str, after_text: str, expected_new: str, *, refused: bool = False, unchanged: bool | None = None) -> dict[str, Any]:
    """TaskContract-style verdict:
      refused (guard failed) -> UNKNOWN (refuted: action not taken)
      after contains expected_new -> CONFIRMED
      after == before or unchanged flag True -> UNKNOWN (refuted: no observed change)
      otherwise -> MISMATCH (never confirmed)."""
    if refused:
        return {"verdict": "UNKNOWN", "reason": "refused: precondition failed", "confirmed": False}
    if ocr_matches(after_text, expected_new):
        return {"verdict": "CONFIRMED", "reason": "after observation contains expected new text", "confirmed": True}
    if (unchanged is True) or (after_text == before_text):
        return {"verdict": "UNKNOWN", "reason": "refuted: no observed change (after == before)", "confirmed": False}
    return {"verdict": "MISMATCH", "reason": "after differs from before but does not contain the expected new text", "confirmed": False}


def diff_frames(prev: bytes, cur: bytes, width: int, height: int, tile: int = 16):
    """Changed tiles via av_shell_capture.tile_diff (returns list[(tx,ty)]) — pure wrapper."""
    from tools import av_shell_capture as cap  # noqa: E402
    return cap.tile_diff(prev, cur, width, height, tile)


def time_to_first_change(frame_times_ms: list[float], changed_flags: list[bool], action_ms: float) -> float | None:
    """ms from action dispatch to the first frame after it flagged as changed (None if none)."""
    for ts, ch in zip(frame_times_ms, changed_flags):
        if ts >= action_ms and ch:
            return round(ts - action_ms, 2)
    return None


def event_line(ts_ms: float, frame: int, changed_tiles: list[Any], rois: list[dict[str, Any]], *, phase: str = "observe", action: str | None = None) -> dict[str, Any]:
    return {"ts": ts_ms, "frame": frame, "changed_tiles": changed_tiles, "rois": [{"rect": r.get("rect"), "ocr_text": r.get("ocr_text", ""), "ms": r.get("ms")} for r in rois],
            "phase": phase, "action": action}


def merge_state(prev: dict[str, Any] | None, frame: int, rois: list[dict[str, Any]]) -> dict[str, Any]:
    """Simple state: elements = ROI observations (id kept on overlap), rev = frame+1."""
    state = {"rev": frame + 1, "elements": {k: dict(v) for k, v in (prev or {}).get("elements", {}).items()}, "opaque_count": 0}
    for r in rois:
        rect = list(r.get("rect") or [0, 0, 0, 0]); text = " ".join(str(r.get("ocr_text") or "").split())
        clean = "".join(ch if (ch.isprintable() and ch not in "\r\n") else " " for ch in text).strip() or "?"
        eid = None
        for k, e in state["elements"].items():
            ex, ey, ew, eh = e["rect_px"]; x, y, w, h = rect
            if max(ex, x) < min(ex + ew, x + w) and max(ey, y) < min(ey + eh, y + h):
                eid = k; break
        if eid is None:
            eid = f"roi-{len(state['elements'])}"
        state["elements"][eid] = {"eid": eid, "role": "text", "rect_px": rect, "text": clean, "source": "ocr_simulated", "conf": 1.0 if clean != "?" else 0.0, "enabled": True}
    return state


def render_state(state: dict[str, Any]) -> str:
    from tools import av_screen_terminal as term  # noqa: E402
    return term.render_screen({"rev": int(state.get("rev", 1)), "elements": {k: dict(v) for k, v in state["elements"].items()}, "cursor": "-", "focus": "-", "opaque_count": int(state.get("opaque_count", 0)), "simulated": True})


def render_delta(prev: dict[str, Any] | None, new: dict[str, Any]) -> str:
    from tools import av_screen_terminal as term  # noqa: E402
    if prev is None:
        return render_state(new)
    mk = lambda s: {"rev": int(s.get("rev", 1)), "elements": {k: dict(v) for k, v in s["elements"].items()}, "cursor": "-", "focus": "-", "opaque_count": int(s.get("opaque_count", 0)), "simulated": True}
    return term.render_delta(mk(prev), mk(new))


# =========================================================================== Win32 helpers (live)
u32 = C.WinDLL("user32", use_last_error=True) if sys.platform.startswith("win") else None
u32.IsWindow.argtypes = [C.c_void_p]; u32.IsWindow.restype = C.c_int
u32.IsWindowVisible.argtypes = [C.c_void_p]; u32.IsWindowVisible.restype = C.c_int
u32.GetWindowRect.argtypes = [C.c_void_p, C.POINTER(C.c_long * 4)]; u32.GetWindowRect.restype = C.c_int
u32.GetWindowThreadProcessId.argtypes = [C.c_void_p, C.POINTER(C.c_uint32)]; u32.GetWindowThreadProcessId.restype = C.c_uint32
u32.SetCursorPos.argtypes = [C.c_int, C.c_int]; u32.SetCursorPos.restype = C.c_int
u32.GetCursorPos.argtypes = [C.POINTER(C.c_long * 2)]; u32.GetCursorPos.restype = C.c_int


class MOUSEINPUT(C.Structure):
    _fields_ = [("dx", C.c_long), ("dy", C.c_long), ("mouseData", C.c_uint32), ("dwFlags", C.c_uint32), ("time", C.c_uint32), ("dwExtraInfo", C.c_void_p)]
class KEYBDINPUT(C.Structure):
    _fields_ = [("wVk", C.c_uint16), ("wScan", C.c_uint16), ("dwFlags", C.c_uint32), ("time", C.c_uint32), ("dwExtraInfo", C.c_void_p)]
class HARDWAREINPUT(C.Structure):
    _fields_ = [("uMsg", C.c_uint32), ("wParamL", C.c_uint16), ("wParamH", C.c_uint16)]
class INPUT_UNION(C.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]
class INPUT(C.Structure):
    _fields_ = [("type", C.c_uint32), ("u", INPUT_UNION)]
u32.SendInput.argtypes = [C.c_uint32, C.POINTER(INPUT), C.c_int]; u32.SendInput.restype = C.c_uint32
INPUT_MOUSE = 0
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_ABSOLUTE = 0x8000


def win_observation(hwnd: int, *, sampled_ms: float | None = None, title: str | None = None, max_age_ms: float | None = None) -> dict[str, Any]:
    """Observe our hwnd: alive, visible, pid, window rect (screen coords)."""
    r = (C.c_long * 4)()
    alive = bool(u32.IsWindow(C.c_void_p(hwnd)))
    visible = bool(u32.IsWindowVisible(C.c_void_p(hwnd)))
    pid = C.c_uint32(0)
    if alive:
        u32.GetWindowThreadProcessId(C.c_void_p(hwnd), C.byref(pid))
    ok = bool(alive and u32.GetWindowRect(C.c_void_p(hwnd), C.byref(r)))
    x, y, w, h = (int(r[0]), int(r[1]), int(r[2] - r[0]), int(r[3] - r[1])) if ok else (0, 0, 0, 0)
    return {"hwnd": hwnd, "pid": int(pid.value), "x": x, "y": y, "w": w, "h": h, "visible": visible, "alive": alive,
            "sampled_ms": sampled_ms, "max_age_ms": max_age_ms, "title": title}


SW_SWAPBUTTON = 23
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010


def mouse_buttons_swapped() -> bool:
    """Windows SM_SWAPBUTTON (GetSystemMetrics(23)): on this host mouse buttons are swapped, so the
    physical primary button is reported by Tk as right (num 3); sending RIGHTDOWN/RIGHTUP yields num 1."""
    try:
        return bool(u32.GetSystemMetrics(SW_SWAPBUTTON))
    except Exception:
        return False


def _send_mouse(flags: int) -> int:
    inp = INPUT(type=INPUT_MOUSE, u=INPUT_UNION(mi=MOUSEINPUT(0, 0, 0, flags, 0, None)))
    return int(u32.SendInput(1, C.byref(inp), C.sizeof(INPUT)))


def dispatch_click(x: int, y: int, *, swapped: bool | None = None) -> dict[str, Any]:
    """Real system click at screen (x,y): cursor move (SetCursorPos) + SendInput primary-button down/up.
    Honours the SM_SWAPBUTTON setting (primary logical button is RIGHT flags when buttons are swapped) —
    this makes Tk report the logical left button (num 1)."""
    if swapped is None:
        swapped = mouse_buttons_swapped()
    t0 = time.perf_counter_ns()
    moved = u32.SetCursorPos(int(x), int(y))
    p = (C.c_long * 2)(); u32.GetCursorPos(C.byref(p)); actual = (int(p[0]), int(p[1]))
    down_flag = MOUSEEVENTF_RIGHTDOWN if swapped else MOUSEEVENTF_LEFTDOWN
    up_flag = MOUSEEVENTF_RIGHTUP if swapped else MOUSEEVENTF_LEFTUP
    n1 = _send_mouse(down_flag)
    time.sleep(0.03)
    n2 = _send_mouse(up_flag)
    ms = (time.perf_counter_ns() - t0) / 1e6
    return {"ms": round(ms, 3), "cursor": list(actual), "sent_down": n1, "sent_up": n2, "swapped_buttons": bool(swapped),
            "flags": {"down": int(down_flag), "up": int(up_flag)}, "cursor_moved": int(moved)}



# =========================================================================== T-638 injectable offline loop
from dataclasses import dataclass, field as _dc_field


@dataclass(frozen=True)
class PilotAdapters:
    """Explicit adapters for the offline loop. Defaults intentionally unavailable.

    No live default is created here: constructing this does not open a Tk window,
    capture DXGI, dispatch input, or call OCR. A live wrapper may supply these
    functions explicitly. capture_fn returns a frame token; ocr_fn(frame) returns
    text (str) or {"ocr_text": ...} and should not mutate the frame.
    """
    capture_fn: Any
    click_fn: Any
    ocr_fn: Any
    clock_fn: Any
    window_fn: Any = None


@dataclass(frozen=True)
class ActionContract:
    """Allowlist target and expected old/new OCR text for caller-owned sample window."""
    expected_window: dict[str, Any]
    button_xy: tuple[int, int]
    old_text: str = LABEL_OLD
    new_text: str = LABEL_NEW


@dataclass(frozen=True)
class ActionBudget:
    max_attempts: int = 1
    max_captures: int = 4
    max_clicks: int = 1
    max_ocr: int = 4
    max_observation_age_ms: float = 5000.0


@dataclass
class LoopState:
    attempts: int = 0
    captures: int = 0
    ocr_calls: int = 0
    clicks: int = 0
    consumed_ops: set = _dc_field(default_factory=set)
    last_op_id: str = ""
    # Opaque receipt lives with operation lifecycle, not global process state.
    # A new adapter/operation ledger cannot reuse a receipt; session-persistent
    # replay guard is the caller ledger's responsibility. No disk ledger here.


def _validate_loop_args(contract: ActionContract, adapters: PilotAdapters, budget: ActionBudget) -> None:
    if not isinstance(contract, ActionContract) or not isinstance(adapters, PilotAdapters) or not isinstance(budget, ActionBudget):
        raise TypeError("run_action_loop needs ActionContract, PilotAdapters and ActionBudget")
    if not isinstance(contract.expected_window, dict) or not contract.expected_window:
        raise ValueError("expected_window must be a non-empty dict")
    if not (isinstance(contract.button_xy, (tuple, list)) and len(contract.button_xy) == 2 and all(type(v) is int for v in contract.button_xy)):
        raise ValueError("button_xy must be two integer screen coordinates")
    for fn in (adapters.capture_fn, adapters.click_fn, adapters.ocr_fn, adapters.clock_fn):
        if not callable(fn): raise TypeError("PilotAdapters callable required")
    for name in ("max_attempts", "max_captures", "max_clicks", "max_ocr"):
        v = getattr(budget, name)
        if type(v) is not int or v < 0: raise ValueError(f"{name} must be a non-negative integer")
    if budget.max_observation_age_ms < 0: raise ValueError("max_observation_age_ms must be non-negative")


_ADAPTER_RECEIPT_LEDGER: dict[int, dict[str, Any]] = {}


def run_action_loop(contract: ActionContract, adapters: PilotAdapters, budget: ActionBudget, *, op_id: str = "offline-op") -> dict[str, Any]:
    """One opaque op_id, verified windows before ANY click, fresh OCR after click.

    Freshness protocol is adapter-level: pre-capture token f0, after-click token f1
    must be non-None and distinct; it is not enforced via timestamps (which could
    repeat in fakes). ocr_fn receives the actual capture token. Input text is not
    used to invent a frame. Attempts only advance at the ready-precondition step.
    A stale/unclear observation or exception never leads to click. No retry loop
    after a dispatched click; retry safety requires a caller-provided new op_id.
    """
    _validate_loop_args(contract, adapters, budget)
    if not isinstance(op_id, str) or not op_id.strip() or len(op_id) > 128: raise ValueError("nonempty op_id <= 128 chars required")
    state = LoopState(last_op_id=op_id)
    # Frozen PilotAdapters cannot carry mutable state: bind a separate small
    # per-instance receipt ledger keyed by object identity. Caller must retain
    # adapters for replay protection; a fresh adapters object is a new session.
    ledger = _ADAPTER_RECEIPT_LEDGER
    receipts = ledger.setdefault(id(adapters), {"owner": adapters, "receipts": {}})["receipts"]
    if op_id in receipts:
        prior = receipts[op_id]
        rs = prior["state"]
        return {"verdict": "UNKNOWN", "confirmed": False, "reason": "replayed op_id refused; cached receipt", "phase": "replayed_receipt",
                "op_id": op_id, "attempts": rs.attempts, "captures": rs.captures, "click_calls": rs.clicks, "ocr_calls": rs.ocr_calls,
                "receipt": prior["receipt"], "replayed": True}
    def result(verdict, confirmed, reason, *, phase="finished"):
        out = {"verdict": verdict, "confirmed": bool(confirmed), "reason": reason, "phase": phase,
               "op_id": op_id, "attempts": state.attempts, "captures": state.captures, "click_calls": state.clicks, "ocr_calls": state.ocr_calls}
        # Save outcome receipt for completed/refused/unknown runs so a retry with
        # same op_id does not dispatch again. Pre-click invalid state is retained
        # too: use a new id to retry. This is bounded local ledger (size max(clicks,attempts)).
        if phase not in ("budget",): receipts[op_id] = {"state": LoopState(state.attempts, state.captures, state.ocr_calls, state.clicks), "receipt": {"verdict": verdict, "confirmed": bool(confirmed), "phase": phase}}
        return out
    if budget.max_attempts <= 0 or budget.max_captures < 2 or budget.max_clicks < 1 or budget.max_ocr < 2:
        return result("UNKNOWN", False, "budget exhausted before observation", phase="budget")
    def window_ready(win, effective_now):
        if isinstance(win, dict) and "sampled_ms" in win and "max_age_ms" not in win:
            win = dict(win, max_age_ms=budget.max_observation_age_ms)
        return (*check_preconditions(win, expected=contract.expected_window, now_ms=effective_now), win)
    while state.attempts < budget.max_attempts:
        if state.clicks >= budget.max_clicks:
            return result("UNKNOWN", False, "max clicks budget reached", phase="budget")
        state.attempts += 1
        try: now = float(adapters.clock_fn())
        except Exception as exc: return result("UNKNOWN", False, f"clock error: {type(exc).__name__}", phase="precondition")
        if now != now or now in (float("inf"), float("-inf")):
            return result("UNKNOWN", False, "invalid clock value", phase="precondition")
        if adapters.window_fn is not None:
            try: win = adapters.window_fn()
            except Exception as exc: return result("UNKNOWN", False, f"refused: window error: {type(exc).__name__}", phase="precondition")
            ok, reasons, win = window_ready(win, now)
            if ok and isinstance(win, dict) and win.get("sampled_ms") is not None:
                age = now - float(win["sampled_ms"])
                if age < 0: ok = False; reasons = ["observation clock predates sample"]
                elif age > budget.max_observation_age_ms: ok = False; reasons = ["observation stale"]
            if not ok:
                return result("UNKNOWN", False, "refused: " + "; ".join(reasons), phase="precondition")
            if win.get("state") not in (None, "ready"):
                return result("UNKNOWN", False, "refused: window state not ready", phase="precondition")
        if state.captures + 2 > budget.max_captures or state.ocr_calls + 2 > budget.max_ocr:
            return result("UNKNOWN", False, "budget exhausted before observation", phase="budget")
        try:
            before_frame = adapters.capture_fn()
            state.captures += 1
        except Exception as exc:
            return result("UNKNOWN", False, f"pre-capture error: {type(exc).__name__}", phase="precondition")
        if before_frame is None:
            return result("UNKNOWN", False, "refused: missing initial capture", phase="precondition")
        if not isinstance(before_frame, (str, int, float, bytes, dict)):
            return result("UNKNOWN", False, "refused: capture adapter returned unsupported token", phase="precondition")
        try: initial = adapters.ocr_fn(before_frame); state.ocr_calls += 1
        except Exception as exc: return result("UNKNOWN", False, f"initial OCR error: {type(exc).__name__}", phase="precondition")
        before_text = initial.get("ocr_text", "") if isinstance(initial, dict) else initial
        if not isinstance(before_text, str):
            return result("UNKNOWN", False, "refused: OCR returned non-text", phase="precondition")
        if not ocr_matches(before_text, contract.old_text):
            return result("UNKNOWN", False, "refused: initial label not observed", phase="precondition")
        # Recheck trusted time and window before click. The second observation is
        # deliberately read by window_fn; no click uses stale first snapshot.
        try: now2 = float(adapters.clock_fn())
        except Exception as exc: return result("UNKNOWN", False, f"clock error: {type(exc).__name__}", phase="precondition")
        if now2 < now or now2 != now2 or now2 in (float("inf"), float("-inf")):
            return result("UNKNOWN", False, "refused: clock went backward/invalid", phase="precondition")
        if adapters.window_fn is not None:
            try: win2 = adapters.window_fn()
            except Exception as exc: return result("UNKNOWN", False, f"refused: window error: {type(exc).__name__}", phase="precondition")
            ok2, reasons2, checked = window_ready(win2, now2)
            if ok2 and isinstance(checked, dict) and checked.get("sampled_ms") is not None:
                age = now2 - float(checked["sampled_ms"])
                if age < 0: ok2 = False; reasons2 = ["observation clock predates sample"]
                elif age > budget.max_observation_age_ms: ok2 = False; reasons2 = ["observation stale"]
                elif checked.get("state") not in (None, "ready"): ok2 = False; reasons2 = ["window state not ready"]
            if not ok2:
                return result("UNKNOWN", False, "refused: " + "; ".join(reasons2), phase="precondition")
        if state.clicks >= budget.max_clicks:
            return result("UNKNOWN", False, "max clicks budget reached", phase="budget")
        state.clicks += 1
        # Persist 'dispatched' receipt before side effect: exceptions cannot
        # invite a second click for same op_id. Do not erase a pre-dispatch mark.
        receipts[op_id] = {"state": LoopState(state.attempts, state.captures, state.ocr_calls, state.clicks), "receipt": {"verdict": "UNKNOWN", "confirmed": False, "phase": "dispatched"}}
        try: adapters.click_fn(contract.button_xy[0], contract.button_xy[1])
        except Exception as exc: return result("UNKNOWN", False, f"click error: {type(exc).__name__}; unknown whether it took effect", phase="after_click")
        try:
            after_frame = adapters.capture_fn(); state.captures += 1
        except Exception as exc: return result("UNKNOWN", False, f"after-click capture error: {type(exc).__name__}", phase="after_click")
        if after_frame is None or after_frame == before_frame:
            return result("UNKNOWN", False, "refused: stale/non-fresh after capture", phase="after_click")
        try: after = adapters.ocr_fn(after_frame); state.ocr_calls += 1
        except Exception as exc: return result("UNKNOWN", False, f"after OCR error: {type(exc).__name__}", phase="after_click")
        after_text = after.get("ocr_text", "") if isinstance(after, dict) else after
        if not isinstance(after_text, str): return result("UNKNOWN", False, "after OCR returned non-text", phase="after_click")
        verdict = choose_verdict(before_text, after_text, contract.new_text, unchanged=(after_text == before_text))
        return result(verdict["verdict"], verdict["confirmed"], verdict["reason"], phase="verified")
    return result("UNKNOWN", False, "max attempts exhausted", phase="attempts")


# =========================================================================== T-641 opt-in lazy live bridge
LOOP_ENV = "HARNESS_AV_ACTION_LOOP"


def loop_enabled(environ: Mapping[str, str] | None = None) -> bool:
    """Only exact string "1" enables the experimental loop; unset/other stays legacy."""
    env = os.environ if environ is None else environ
    return env.get(LOOP_ENV) == "1"


def _lazy_live_adapters():
    """Placeholder returned by selector: NO imports, Tk, DXGI, OCR or input until needed.

    Deliberately not a PilotAdapters instance: run_action_loop cannot accidentally
    use a partially initialized live transport. Actual runtime factory below is
    invoked only once an explicit experiment requests it.
    """
    return None


def select_live_adapter_factory(environ: Mapping[str, str] | None = None):
    """Choose by env; the legacy / unset case does not touch live resources."""
    return _lazy_live_adapters if loop_enabled(environ) else None


def _live_adapters(operation):
    """Trusted callback boundary for an already-created own Tk test window.

    ``operation`` is a provider supplied by the own-window harness. Default
    ``_child`` returns opt-in through an internal helper and does not call this
    unless the loop was explicitly requested. This function itself opens no
    window and does not touch OS input until returned adapters are run.
    """
    raise RuntimeError("no live adapter provider supplied; use offline PilotAdapters")

# =========================================================================== live child (own Tk window)
def _child(args: argparse.Namespace) -> int:
    # T-641: explicit experiment only. Unset env keeps original child byte-for-byte path.
    if loop_enabled():
        return _child_optin(args)
    import tkinter as tk
    import numpy as np  # type: ignore
    import dxcam  # type: ignore
    from PIL import Image
    from tools import av_shell_capture as cap  # noqa: E402
    sys.path.insert(0, str(ROOT / "tools"))
    from av_glyph_tk_probe import _capture  # reuse PrintWindow helper? not needed
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    root = tk.Tk()
    root.title(TITLE)
    root.geometry(f"{WIN_W}x{WIN_H}+100+100")
    root.resizable(False, False); root.configure(bg=BG)
    hit = {"n": 0}
    lbl = tk.Label(root, text=LABEL_OLD, bg=BG, fg=FG, font=("Segoe UI", 11)); lbl.place(x=20, y=20)
    status = tk.Label(root, text="", bg=BG, fg="#0a6b0a", font=("Segoe UI", 11)); status.place(x=20, y=96)
    btn = tk.Button(root, text=BUTTON, bg=BTN_BG, fg=FG, font=("Segoe UI", 11), relief="raised", bd=1, activebackground="#d0d0d0", command=lambda: on_click())
    btn.place(x=20, y=56, width=64, height=30)
    def on_click():
        hit["n"] += 1
        lbl.configure(text=LABEL_NEW)
        status.configure(text=STATUS_TEXT)
    root.update_idletasks(); root.deiconify()
    for _ in range(8): root.update_idletasks(); root.update(); time.sleep(0.03)
    time.sleep(0.2); root.update()
    hwnd = int(root.winfo_id()); pid = os.getpid()
    x0, y0 = root.winfo_rootx(), root.winfo_rooty(); w, h = root.winfo_width(), root.winfo_height()
    region = [x0, y0, x0 + w, y0 + h]
    btn_box = [btn.winfo_x(), btn.winfo_y(), btn.winfo_width(), btn.winfo_height()]
    # window observation via Win32 (includes the frame): expected geometry from GetWindowRect of the top-level
    top = C.windll.user32.GetParent(C.c_void_p(hwnd)) or hwnd
    obs0 = win_observation(int(top), sampled_ms=time.perf_counter() * 1000.0, title=TITLE)
    expected_win = {"pid": obs0["pid"], "hwnd": obs0["hwnd"], "x": obs0["x"], "y": obs0["y"], "w": obs0["w"], "h": obs0["h"], "title": TITLE}
    report: dict[str, Any] = {"schema": SCHEMA, "title": TITLE, "hwnd": hwnd, "top_hwnd": int(top), "pid": pid, "region": region, "win_w": w, "win_h": h,
                              "button_box": btn_box, "button_screen_center": [x0 + btn_box[0] + btn_box[2] // 2, y0 + btn_box[1] + btn_box[3] // 2],
                              "allowlist": {"pid": pid, "hwnd": hwnd}, "frames": [], "ocr_pngs": [], "full_frames_saved": False}
    cam = dxcam.create(output_idx=0, processor_backend="numpy")
    def grab():
        f = cam.grab(region=(region[0], region[1], region[2], region[3]), new_frame_only=True)
        return None if f is None else np.ascontiguousarray(np.asarray(f)[:, :, :3].astype("uint8", copy=False)).tobytes()
    def present():
        # DWM present the window (see T-627): topmost toggle on OUR OWN window
        root.wm_attributes("-topmost", 1); root.update(); time.sleep(0.05); root.wm_attributes("-topmost", 0); root.update(); time.sleep(0.12); root.update()
    tess = args.tesseract or str(DEFAULT_TESS)
    env_tess = dict(os.environ, TESSDATA_PREFIX=str(TESSDATA))
    def ocr_rect(rgb: bytes, rect: list[int], tag: str) -> dict[str, Any]:
        rx, ry, rw, rh = rect
        stride = w * 3
        crop = b"".join(rgb[(ry + dy) * stride + rx * 3:(ry + dy) * stride + (rx + rw) * 3] for dy in range(rh))
        png = str(out / f"roi_{tag}.png")
        Image.frombytes("RGB", (rw, rh), crop).save(png)
        report["ocr_pngs"].append(png)
        t = time.perf_counter_ns()
        proc = subprocess.run([tess, png, "stdout", "-l", "eng", "--oem", "3", "--psm", args.ocr_psm], capture_output=True, timeout=90, env=env_tess, stdin=subprocess.DEVNULL)
        ms = (time.perf_counter_ns() - t) / 1e6
        return {"rect": rect, "ocr_text": proc.stdout.decode("utf-8", "replace").strip(), "ms": round(ms, 2)}
    # ---- phase 1: initial observation
    present()
    frames = []; times = []
    f0 = None
    for _ in range(10):
        root.update_idletasks(); root.update()
        fr = grab()
        if fr is not None:
            f0 = fr; break
        time.sleep(0.1)
    if f0 is None:
        report["verdict"] = {"verdict": "UNKNOWN", "reason": "no initial frame from DXGI", "confirmed": False}; Path(out / "action-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps(report["verdict"])); return 0
    # initial window observation for the guard
    win_now = win_observation(int(top), sampled_ms=time.perf_counter() * 1000.0, title=TITLE, max_age_ms=5000)
    ok, reasons = check_preconditions(win_now, expected=expected_win)
    report["precondition_initial"] = {"ok": ok, "reasons": reasons, "window": win_now, "expected": expected_win}
    # initial label OCR: known geometry line band for the label (full width band around y 20..52)
    init = ocr_rect(f0, [0, 0, w, 56], "initial")
    report["initial_ocr"] = init
    report["frames"].append(event_line(time.perf_counter() * 1000.0, 0, [], [init], phase="initial"))
    report["initial_label_seen"] = ocr_matches(init["ocr_text"], LABEL_OLD)
    if not (ok and report["initial_label_seen"]):
        report["verdict"] = {"verdict": "UNKNOWN", "reason": "refused: " + ("precondition failed: " + "; ".join(reasons) if not ok else "initial label not observed"), "confirmed": False}
        Path(out / "action-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps(report["verdict"])); return 0
    # ---- phase 2: action (guarded again right before the click)
    root.update_idletasks(); root.update()
    win_before = win_observation(int(top), sampled_ms=time.perf_counter() * 1000.0, title=TITLE, max_age_ms=5000)
    ok2, reasons2 = check_preconditions(win_before, expected=expected_win)
    report["precondition_before_action"] = {"ok": ok2, "reasons": reasons2, "window": win_before}
    if not ok2:
        report["verdict"] = {"verdict": "UNKNOWN", "reason": "refused: " + "; ".join(reasons2), "confirmed": False}
        Path(out / "action-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps(report["verdict"])); return 0
    # baseline: last frame before action (f0 itself)
    action_ts_ms = time.perf_counter() * 1000.0
    btn_x, btn_y = x0 + btn_box[0] + btn_box[2] // 2, y0 + btn_box[1] + btn_box[3] // 2
    # Tk window root coords are client origin; SetCursorPos uses screen coords.  The window has no title bar offset here
    # because Tk reports rootx/rooty of the client area; the frame (title bar) is above it, the click target is in client area.
    # the first SendInput click on a background window only activates it; the guarded action is the
    # second click (same coordinates, window already foreground and topmost)
    act = dispatch_click(btn_x, btn_y)
    root.update(); time.sleep(0.12); root.update()
    disp = dispatch_click(btn_x, btn_y)
    action_done_ms = time.perf_counter() * 1000.0
    report["activation_click"] = act
    report["action"] = {"type": "system_left_click", "screen_xy": [btn_x, btn_y], "dispatch_ms": disp["ms"], "cursor": disp["cursor"], "sent_down": disp["sent_down"], "sent_up": disp["sent_up"]}
    # ---- phase 3: observe frames after the click
    prev = f0
    first_change = None
    after_texts = []
    state = None
    n = args.frames
    for i in range(1, n + 1):
        root.update_idletasks(); root.update()
        time.sleep(args.interval); root.update()
        fr = grab(); ts = time.perf_counter() * 1000.0
        if fr is None:
            report["frames"].append(event_line(ts, i, [], [], phase="after", action="click")); continue
        changed = cap.tile_diff(prev, fr, w, h, args.tile)
        cd = cap.coalesce_tiles(changed, w, h, gap=1) if changed else []
        if changed and os.environ.get("AV_ACTION_DEBUG"):
            Image.frombytes("RGB", (w, h), fr).save(args.out + f"/dbg_after_{i}.png")
            Image.frombytes("RGB", (w, h), prev).save(args.out + f"/dbg_prev_{i}.png")
        rois = []
        if changed:
            if first_change is None:
                first_change = round(ts - action_ts_ms, 2)
            # ROI: full-width text band(s) for thin changed tiles; generic for others
            rects = []
            for c in cd:
                if isinstance(c, dict):
                    cx, cy, cw, chh = int(c["x"]), int(c["y"]), int(c["w"]), int(c["h"])
                else:
                    cx, cy, cw, chh = int(c[0]) * args.tile, int(c[1]) * args.tile, args.tile, args.tile
                if chh <= 48:
                    rects.append([0, max(0, cy - args.margin), w, min(h, cy + chh + args.margin) - max(0, cy - args.margin)])
                else:
                    rects.append([max(0, cx - args.margin), max(0, cy - args.margin), min(w - max(0, cx - args.margin), cw + 2 * args.margin), min(h - max(0, cy - args.margin), chh + 2 * args.margin)])
            # merge overlapping/near rects per band by y-overlap
            merged: list[list[int]] = []
            for r in sorted(rects, key=lambda r: r[1]):
                if merged and r[1] <= merged[-1][1] + merged[-1][3] + 2:
                    m = merged[-1]; x1 = max(m[0] + m[2], r[0] + r[2]); y1 = max(m[1] + m[3], r[1] + r[3]); m[0] = min(m[0], r[0]); m[1] = min(m[1], r[1]); m[2] = x1 - m[0]; m[3] = y1 - m[1]
                else:
                    merged.append(list(r))
            for k, r in enumerate(merged):
                o = ocr_rect(fr, r, f"after_{i}_{k}")
                rois.append(o); after_texts.append(o["ocr_text"])
            state = merge_state(state, i, rois)
        ev = event_line(ts, i, cd, rois, phase="after", action="click")
        ev["changed"] = bool(changed)
        report["frames"].append(ev)
        prev = fr
    after_all = " ".join(after_texts)
    verdict = choose_verdict(init["ocr_text"], after_all, LABEL_NEW, unchanged=(first_change is None))
    report["verdict"] = verdict
    report["after_texts"] = after_texts
    report["new_label_seen"] = ocr_matches(after_all, LABEL_NEW)
    report["status_seen"] = ocr_matches(after_all, STATUS_TEXT)
    report["t_first_changed_frame_ms"] = first_change
    report["action_to_done_ms"] = round(action_done_ms - action_ts_ms, 2)
    root.update_idletasks(); root.update()
    report["tk_button_command_calls"] = hit["n"]
    report["label_text_after"] = lbl.cget("text")
    report["status_text_after"] = status.cget("text")
    report["terminal_screen"] = render_state(state) if state else ""
    report["terminal_delta"] = render_delta(None, state) if state else ""
    report["ocr_ms_list"] = [o["ms"] for e in report["frames"] for o in e["rois"]]
    report["ocr_png_count"] = len(report["ocr_pngs"])
    Path(out / "action-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    with open(out / "events.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for e in report["frames"]:
            fh.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(json.dumps({"verdict": verdict, "dispatch_ms": disp["ms"], "t_first_changed_frame_ms": first_change, "after_texts": after_texts, "status_seen": report["status_seen"], "tk_button_command_calls": report.get("tk_button_command_calls")}, ensure_ascii=False))
    try: root.destroy()
    except Exception: pass
    return 0



def _child_optin(args: argparse.Namespace) -> int:
    """Explicit HARNESS_AV_ACTION_LOOP=1 routing boundary (not exercised live here).

    The existing own-window callback graph has no externally validated PilotAdapters
    provider yet. Fail closed without starting Tk/DXGI/OCR/input until an owned
    opt-in provider is supplied by a separate approved integration. It must not
    fall through to legacy or silently fake success when loop flag is on.
    """
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    result = {"verdict": "UNKNOWN", "confirmed": False,
              "reason": "opt-in action loop adapter provider unavailable; no live click/capture performed"}
    (out / "action-report.json").write_text(json.dumps({"schema": SCHEMA, "mode": "opt-in-loop", "verdict": result}, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result))
    return 0

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-631 PILOT-ACTION: real click → window change → DXGI/OCR observation on own Tk window")
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", type=int, default=4)
    ap.add_argument("--interval", type=float, default=0.15)
    ap.add_argument("--tile", type=int, default=16)
    ap.add_argument("--margin", type=int, default=10)
    ap.add_argument("--ocr-psm", default="6")
    ap.add_argument("--tesseract", default=None)
    ap.add_argument("--child", action="store_true")
    a = ap.parse_args(argv)
    if a.child:
        return _child(a)
    proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--child", "--out", a.out, "--frames", str(a.frames), "--interval", str(a.interval), "--tile", str(a.tile), "--margin", str(a.margin), "--ocr-psm", a.ocr_psm] + (["--tesseract", a.tesseract] if a.tesseract else []),
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=max(180, a.frames * 4 + 120))
    sys.stdout.write(proc.stdout or "")
    if proc.stderr:
        sys.stderr.write(proc.stderr[-1500:])
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
