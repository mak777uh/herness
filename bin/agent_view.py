#!/usr/bin/env python
"""T-561 AGENT-VIEW AV-1 CLI (read-only; own temp window only; no clicks/keys/network).

Commands:
  list-windows                 enumerate top-level windows of the current interactive desktop (title, hwnd, pid, rect)
  snapshot  --window active|--hwnd N [--detail auto] [--out FILE] [--ttl-ms 1000] [--timeout-ms 5000]
  self-test [--hold-ms 30000]  create ONE own Tkinter temp window and print its hwnd (used by smoke)
  diff      --prev A.json --cur B.json
  metrics   --file snapshot.json [--repeat 3]
  probe                        report whether CUIAutomation COM is usable on this host (typed code)

Exit codes: 0 ok; non-zero + JSON {"error": CODE, ...} on stdout, human line on stderr.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import agent_view as av  # noqa: E402
from core import agent_view_win as win  # noqa: E402


def _fail(code: str, message: str, rc: int = 3, **detail) -> int:
    print(json.dumps({"error": code, "message": message, **detail}, ensure_ascii=False))
    print(f"{code}: {message}", file=sys.stderr)
    return rc


# --- user32 helpers (ctypes, read-only enumeration) ---------------------------------
def _user32():
    if os.name != "nt":
        raise win.UiaUnavailable("not Windows", host=os.name)
    u = ctypes.WinDLL("user32", use_last_error=True)
    return u


def _window_text(u, hwnd: int, max_len: int = 512) -> str:
    buf = ctypes.create_unicode_buffer(max_len)
    u.GetWindowTextW(hwnd, buf, max_len)
    return buf.value


def enumerate_windows() -> list[dict]:
    u = _user32()
    out: list[dict] = []
    WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def cb(hwnd, lparam):
        if not u.IsWindowVisible(hwnd):
            return True
        rect = wt.RECT()
        u.GetWindowRect(hwnd, ctypes.byref(rect))
        pid = wt.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        title = _window_text(u, hwnd).strip()
        out.append({"hwnd": int(hwnd), "pid": int(pid.value), "title": title,
                    "rect": [rect.left, rect.top, max(0, rect.right - rect.left), max(0, rect.bottom - rect.top)]})
        return True

    u.EnumWindows(WNDENUMPROC(cb), 0)
    return out


def active_window() -> dict:
    u = _user32()
    hwnd = u.GetForegroundWindow()
    if not hwnd:
        raise win.WindowNotFound("no foreground window")
    rect = wt.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(rect))
    pid = wt.DWORD()
    u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return {"hwnd": int(hwnd), "pid": int(pid.value), "title": _window_text(u, hwnd).strip(),
            "rect": [rect.left, rect.top, max(0, rect.right - rect.left), max(0, rect.bottom - rect.top)]}


def window_info(hwnd: int) -> dict:
    u = _user32()
    if not u.IsWindow(hwnd):
        raise win.WindowNotFound(f"no window with hwnd {hwnd}", hwnd=int(hwnd))
    rect = wt.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(rect))
    pid = wt.DWORD()
    u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return {"hwnd": int(hwnd), "pid": int(pid.value), "title": _window_text(u, hwnd).strip(),
            "rect": [rect.left, rect.top, max(0, rect.right - rect.left), max(0, rect.bottom - rect.top)]}


def _dpi_for_hwnd(hwnd: int) -> int:
    u = _user32()
    try:
        return int(u.GetDpiForWindow(hwnd)) or 96
    except Exception:
        return 96


def cmd_list_windows(args) -> int:
    try:
        rows = enumerate_windows()
    except win.WinAgentViewError as exc:
        return _fail(exc.code, exc.message, **exc.detail)
    print(json.dumps({"windows": rows, "count": len(rows)}, ensure_ascii=False))
    return 0


def cmd_probe(args) -> int:
    info = win.probe_uia()
    print(json.dumps(info, ensure_ascii=False))
    return 0 if info.get("available") else 4


def cmd_snapshot(args) -> int:
    try:
        if args.hwnd is not None:
            winfo = window_info(int(args.hwnd))
        else:
            winfo = active_window()
        frame = {"units": "phys_px", "dpi": _dpi_for_hwnd(winfo["hwnd"])}
        raw = win.capture_uia(timeout_ms=args.timeout_ms, hwnd=winfo["hwnd"])
    except win.WinAgentViewError as exc:
        return _fail(exc.code, exc.message, **exc.detail)
    try:
        snap = win.make_snapshot_from_raw(raw.get("raw_nodes", []), winfo, seq=1, at_monotonic_ms=0, ttl_ms=args.ttl_ms,
                                          detail=args.detail, frame=frame,
                                          unknowns=([{"what": raw.get("note")}] if raw.get("note") else None))
    except win.WinAgentViewError as exc:
        return _fail(exc.code, exc.message, **exc.detail)
    except av.AgentViewError as exc:
        return _fail(av.E_SCHEMA, str(exc))
    text = av.canonical_json(snap)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)
    return 0


def cmd_self_test(args) -> int:
    """Create ONE own Tkinter temp window in this (disposable) process; print hwnd; auto-close after hold-ms."""
    import tkinter as tk
    root = tk.Tk()
    root.title("AgentView AV-1 temp window")
    root.geometry("420x200+140+140")
    root.configure(bg="#f4f4f4")
    tk.Label(root, text="Temp test window", bg="#f4f4f4").pack(pady=6)
    tk.Button(root, text="Сохранить", width=16).pack()
    tk.Entry(root, width=24).pack(pady=4)
    entry = tk.Entry(root, width=24, show="*")
    entry.pack(pady=2)
    root.update()
    root.lift()
    # Tk window ids are XIDs; the real Win32 top-level HWND is the outermost ancestor of the Tk toplevel.
    u = _user32()
    top = root.winfo_id()
    for _ in range(12):
        parent = u.GetParent(top)
        if not parent:
            break
        top = parent
    if not u.IsWindow(top) or not u.IsWindowVisible(top):
        raise win.WindowNotFound("temp window has no visible Win32 top-level hwnd", hwnd=int(top))
    print(json.dumps({"hwnd": int(top), "title": root.title()}), flush=True)
    root.after(args.hold_ms, root.destroy)
    root.mainloop()
    return 0


def cmd_diff(args) -> int:
    try:
        prev = json.loads(Path(args.prev).read_text(encoding="utf-8"))
        cur = json.loads(Path(args.cur).read_text(encoding="utf-8"))
        out = av.diff(prev, cur)
    except av.AgentViewError as exc:
        return _fail(getattr(exc, "code", av.E_SCHEMA), str(exc))
    except (OSError, ValueError) as exc:
        return _fail(av.E_SCHEMA, f"cannot read snapshots: {exc}")
    print(av.canonical_json(out))
    return 0


def cmd_metrics(args) -> int:
    try:
        text = Path(args.file).read_text(encoding="utf-8")
        snap = json.loads(text)
        av.validate(snap)
    except av.AgentViewError as exc:
        return _fail(getattr(exc, "code", av.E_SCHEMA), str(exc))
    except (OSError, ValueError) as exc:
        return _fail(av.E_SCHEMA, f"cannot read snapshot: {exc}")
    import hashlib
    sizes = []
    timings = []
    counts = []
    for _ in range(max(1, args.repeat)):
        t0 = time.perf_counter()
        encoded = av.canonical_json(snap)
        timings.append((time.perf_counter() - t0) * 1000.0)
        sizes.append(len(encoded.encode("utf-8")))
        counts.append(len(snap["scene"]["nodes"]))
    m = win.metrics_from_timings(timings, bytes_json=sizes[-1], node_counts=counts)
    m["sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    m["snapshot_id"] = snap["snapshot_id"]
    m["reencode_ms"] = True
    print(json.dumps(m, ensure_ascii=False))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="AGENT-VIEW AV-1 read-only CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list-windows")
    sub.add_parser("probe")
    sp = sub.add_parser("snapshot")
    g = sp.add_mutually_exclusive_group(required=True)
    g.add_argument("--window", choices=["active"])
    g.add_argument("--hwnd", type=int)
    sp.add_argument("--detail", default="auto", choices=["auto", "minimal", "full"])
    sp.add_argument("--out", default=None)
    sp.add_argument("--ttl-ms", type=int, default=win.DEFAULT_TTL_MS)
    sp.add_argument("--timeout-ms", type=int, default=win.DEFAULT_TIMEOUT_MS)
    st = sub.add_parser("self-test")
    st.add_argument("--hold-ms", type=int, default=30000)
    dp = sub.add_parser("diff")
    dp.add_argument("--prev", required=True)
    dp.add_argument("--cur", required=True)
    mp = sub.add_parser("metrics")
    mp.add_argument("--file", required=True)
    mp.add_argument("--repeat", type=int, default=3)
    args = ap.parse_args(argv)
    handler = {"list-windows": cmd_list_windows, "probe": cmd_probe, "snapshot": cmd_snapshot,
               "self-test": cmd_self_test, "diff": cmd_diff, "metrics": cmd_metrics}[args.cmd]
    try:
        return handler(args)
    except win.WinAgentViewError as exc:
        return _fail(exc.code, exc.message, **exc.detail)
    except OSError as exc:
        return _fail("IO_ERROR", str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
