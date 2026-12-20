#!/usr/bin/env python
"""T-646 SHELL-V1 — one coherent own-window shell demo CLI (AGENT VIEW as the primary output).

Pipeline (own window only; full frames never saved):
  own Tk window (structure of T-635: title Label, real tk.Button Save + Clear, Checkbutton Auto-export)
  -> DXGI dxcam capture restricted to OUR OWN window rect (policy B, T-636: ROI-only diff never sees the
     desktop background) -> tile diff 16 px (av_shell_capture.tile_diff/coalesce_tiles) -> changed ROIs
     (full-width line band for thin text rows) -> Tesseract (psm 6) ONLY on changed ROIs -> persistent
     elements with stable eids (T-635: IoU + text similarity; text change keeps the eid as 'changed') ->
     terminal screen/delta (av_screen_terminal.render_screen/render_delta) -> guarded real OS click on
     Save via the injectable loop `av_shell_action.run_action_loop` (contract + adapters: window_fn,
     capture_fn, ocr_fn, click_fn with SM_SWAPBUTTON quirk + activation click on own title text) ->
     fresh capture -> OCR -> CONFIRMED / UNKNOWN / MISMATCH.

Primary output "AGENT VIEW":
  --brief            compact current element state: eid, text, rect, enabled, source (+ header rev)
  --json             state/events JSON (one JSON object at the end: initial/changed events, elements, verdict)
  --watch-seconds N  live incremental terminal deltas for N seconds after the action (ledger mode: new
                     changed ROIs are OCR'd and appended as changed/appeared/moved/gone events with eids)
  --screen-file      write the screen projection to <out>/screen.txt (rev) and the delta stream to <out>/delta.txt
  --dry-run          pure offline demo (works without Tk/DXGI/Tesseract): synthetic track of frames through
                     the same identity reducer + terminal renderer + injected adapters for run_action_loop.
Live run (dxcam venv python):
  python -B tools/av_shell_v1.py --out <dir> --frames 4 --watch-seconds 2 --brief --json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

from tools import av_shell_task as st  # noqa: E402  (identity reducer, thresholds, render_state/delta, verdict)

SCHEMA = "agentview.shell-v1.v1"
TITLE = "AV shell task"
T1, T2, T3 = st.T1, st.T2, st.T3
WIN_W, WIN_H = 560, 220
TILE = 16


# =========================================================================== pure helpers (AGENT VIEW)
def brief_lines(state: dict[str, Any]) -> list[str]:
    """Compact AGENT VIEW brief: header rev + one line per element (eid, text, rect, enabled, source)."""
    els = state.get("elements", {})
    lines = [f"AGENT VIEW rev={state.get('seq', 1)} elements={len(els)}"]
    for eid in sorted(els):
        e = els[eid]
        x, y, w, h = e.get("rect_px", [0, 0, 0, 0])
        lines.append(f"{eid} | {e.get('text', '')} | ({x},{y},{w}x{h}) | enabled={e.get('enabled', True)} | source={e.get('source', 'ocr')}")
    return lines


def brief_text(state: dict[str, Any]) -> str:
    return "\n".join(brief_lines(state)) + "\n"


def screen_projection(state: dict[str, Any]) -> str:
    """Full canvas projection (av_screen_terminal.render_screen via av_shell_task.render_state)."""
    return st.render_state(state)


def events_view(events: list[dict[str, Any]]) -> str:
    """JSONL lines for an event list."""
    return "\n".join(json.dumps(e, ensure_ascii=False) for e in events)


def agent_events(delta_events: list[dict[str, Any]], *, rev: int, state: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Compact 'agent events' for one delta: one line per event {rev, op, eid, text, rect} (JSONL-ready).
    op is appeared/changed/gone/moved; text = the element's current (new) text; rect = its current rect.
    gone events carry text/rect as known from the removed element (text is provided in the event)."""
    els = (state or {}).get("elements", {})
    out = []
    for e in delta_events:
        eid = e.get("eid"); op = e.get("type")
        el = els.get(eid, {})
        if op == "appeared":
            text = e.get("text", el.get("text", "")); rect = e.get("rect", el.get("rect_px"))
        elif op == "changed":
            text = e.get("to", el.get("text", "")); rect = el.get("rect_px")
        elif op == "moved":
            text = el.get("text", ""); rect = e.get("to", e.get("rect", el.get("rect_px")))
        elif op == "gone":
            text = e.get("text", ""); rect = e.get("rect")
        else:
            text = el.get("text", ""); rect = el.get("rect_px")
        out.append({"rev": rev, "op": op, "eid": eid, "text": text, "rect": rect})
    return out


def agent_events_view(lines: list[dict[str, Any]]) -> str:
    return "\n".join(json.dumps(x, ensure_ascii=False) for x in lines)


def apply_track(observations_by_frame: list[list[dict[str, Any]]], *, observed_rects_by_frame: list[list[list[int]]] | None = None) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    """Pure reducer over a track: frames of observations -> (final_state, all events with frame, delta texts).
    Reuses av_shell_task.update_state (same identity thresholds)."""
    state = None
    events: list[dict[str, Any]] = []
    deltas: list[str] = []
    for i, obs in enumerate(observations_by_frame):
        rects = observed_rects_by_frame[i] if observed_rects_by_frame is not None else None
        prev = state
        state, evs = st.update_state(state, obs, frame=i, observed_rects=rects)
        for e in evs:
            events.append(dict(e, frame=i))
        deltas.append(st.render_delta(prev, state))
    return state or {"seq": 0, "elements": {}, "next_id": 1}, events, deltas


def build_parser(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="av_shell_v1.py", description="SHELL-V1: own-window shell demo CLI; AGENT VIEW brief/json/watch")
    ap.add_argument("--out", default=None, help="output directory (screen.txt, delta.txt, events.jsonl, report.json, brief.txt)")
    ap.add_argument("--brief", action="store_true", help="print compact AGENT VIEW brief")
    ap.add_argument("--json", action="store_true", help="print the JSON events/state/verdict")
    ap.add_argument("--watch-seconds", type=float, default=0.0, help="live incremental terminal deltas for N seconds after the action")
    ap.add_argument("--screen-file", action="store_true", help="write screen.txt (rev projection) and delta.txt to --out")
    ap.add_argument("--dry-run", action="store_true", help="pure offline demo (no Tk/DXGI/Tesseract)")
    ap.add_argument("--frames", type=int, default=4)
    ap.add_argument("--interval", type=float, default=0.15)
    ap.add_argument("--tile", type=int, default=TILE)
    ap.add_argument("--margin", type=int, default=10)
    ap.add_argument("--ocr-psm", default="6")
    ap.add_argument("--tesseract", default=None)
    ap.add_argument("--warmup", action="store_true", default=True, help="warm Tesseract on a tiny synthetic ROI before timing (default)")
    ap.add_argument("--no-warmup", dest="warmup", action="store_false")
    ap.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    return ap.parse_args(argv)


# =========================================================================== dry-run (offline, pure stdlib)
def run_dry() -> dict[str, Any]:
    """Offline demo: synthetic OCR frames through the same reducer; injected adapters for run_action_loop
    (state machine of the own window: Save → title 2026 on first use), no Tk/DXGI/OCR/input."""
    frames = [
        [{"rect": [0, 0, 560, 52], "ocr_text": T1}, {"rect": [0, 52, 560, 48], "ocr_text": "Save Clear"}, {"rect": [0, 100, 560, 44], "ocr_text": "T Auto-export"}],
    ]
    state, events, deltas = apply_track(frames)
    brief_before = brief_text(state)
    # injected adapters (offline): capture tokens are synthetic str ids; click changes the token state machine
    from tools import av_shell_action as A  # noqa: E402  (the T-638 injectable loop)
    st_box = {"label": T1, "clicks": 0, "token": 0}
    order = {"n": 0}

    def clock_fn():
        return float(1000 + order["n"] * 10)

    def window_fn():
        order["n"] += 1
        return {"hwnd": 1, "pid": 2, "x": 0, "y": 0, "w": 560, "h": 220, "visible": True, "alive": True, "title": TITLE, "sampled_ms": float(1000 + (order["n"] - 1) * 10), "max_age_ms": 5000}

    def capture_fn():
        st_box["token"] += 1
        return f"tok-{st_box['token']}-{st_box['label']}"

    def ocr_fn(tok):
        return "Invoice export" if "Invoice export" in tok else st_box["label"]

    def click_fn(x, y):
        st_box["clicks"] += 1
        st_box["label"] = T2  # Save first use

    contract = A.ActionContract(expected_window={"hwnd": 1, "pid": 2, "x": 0, "y": 0, "w": 560, "h": 220, "title": TITLE}, button_xy=(52, 71), old_text="Invoice export", new_text=T2)
    adapters = A.PilotAdapters(capture_fn=capture_fn, click_fn=click_fn, ocr_fn=ocr_fn, clock_fn=clock_fn, window_fn=window_fn)
    loop = A.run_action_loop(contract, adapters, A.ActionBudget(max_attempts=1, max_captures=4, max_clicks=1, max_ocr=4, max_observation_age_ms=5000.0), op_id="dry-op-1")
    # after the click, the changed title band observations
    after_obs = [[{"rect": [0, 0, 560, 55], "ocr_text": st_box["label"]}]]
    state2, evs2, deltas2 = apply_track(after_obs, observed_rects_by_frame=[[[0, 0, 560, 55]]])
    # merge frames through the same persistent state
    prev = state
    state_final, evs3 = st.update_state(prev, after_obs[0], frame=1, observed_rects=[[0, 0, 560, 55]])
    events_all = events + [dict(e, frame=1) for e in evs3]
    brief_after = brief_text(state_final)
    screen = screen_projection(state_final)
    return {"schema": SCHEMA, "mode": "dry-run", "backend": "synthetic", "verdict": loop, "events": events_all, "elements": state_final.get("elements", {}),
            "brief_before": brief_before, "brief": brief_after, "screen": screen, "delta": st.render_delta(prev, state_final),
            "timings_ms": {"initial_scan": 0.0, "changed_frame_latency": 0.0, "ocr_warm": 0.0, "dispatch": 0.0, "first_changed_frame": 0.0}}


# =========================================================================== live (own Tk window)
def _inject(x: int, y: int) -> None:
    """Adapter click_fn: real SendInput click at (x,y) with SM_SWAPBUTTON handling (T-631)."""
    st.dispatch_click(x, y)


def run_live(args: argparse.Namespace) -> int:
    import tkinter as tk
    import numpy as np  # type: ignore
    import dxcam  # type: ignore
    from PIL import Image
    from tools import av_shell_capture as cap  # noqa: E402
    from tools import av_shell_action as A  # noqa: E402

    out_dir = Path(args.out or "."); out_dir.mkdir(parents=True, exist_ok=True)
    root = tk.Tk()
    root.title(TITLE)
    root.geometry(f"{WIN_W}x{WIN_H}+80+80")
    root.resizable(False, False); root.configure(bg=st.BG)
    wstate = {"save": 0, "clear": 0, "hits": 0}
    lbl = tk.Label(root, text=T1, bg=st.BG, fg=st.FG, font=("Segoe UI", 11)); lbl.place(x=20, y=20)
    status = tk.Label(root, text="", bg=st.BG, fg="#0a6b0a", font=("Segoe UI", 11)); status.place(x=130, y=70)
    def on_save():
        wstate["hits"] += 1; wstate["save"] += 1
        lbl.configure(text=T2 if wstate["save"] == 1 else T3); status.configure(text=st.STATUS)
    def on_clear():
        wstate["hits"] += 1; wstate["clear"] += 1
        lbl.configure(text=T1); status.configure(text="")
    var = tk.BooleanVar(value=False)
    btn = tk.Button(root, text=st.SAVE, bg="#e1e1e1", fg=st.FG, font=("Segoe UI", 11), relief="raised", bd=1, activebackground="#d0d0d0", command=on_save); btn.place(x=20, y=56, width=64, height=30)
    btn2 = tk.Button(root, text=st.CLEAR, bg="#e1e1e1", fg=st.FG, font=("Segoe UI", 11), relief="raised", bd=1, activebackground="#d0d0d0", command=on_clear); btn2.place(x=100, y=56, width=64, height=30)
    chk = tk.Checkbutton(root, text=st.CHECK, variable=var, bg=st.BG, fg=st.FG, activebackground=st.BG, selectcolor="#ffffff", font=("Segoe UI", 11)); chk.place(x=20, y=100)
    root.update_idletasks(); root.deiconify()
    for _ in range(8):
        root.update_idletasks(); root.update(); time.sleep(0.03)
    time.sleep(0.2); root.update()
    hwnd = int(root.winfo_id()); pid = os.getpid()
    top = int(A.u32.GetParent(A.C.c_void_p(hwnd)) or hwnd)
    x0, y0 = root.winfo_rootx(), root.winfo_rooty(); w, h = root.winfo_width(), root.winfo_height()
    region = [x0, y0, x0 + w, y0 + h]  # ROI-only diff: our window rect only (policy B)
    save_box = [btn.winfo_x(), btn.winfo_y(), btn.winfo_width(), btn.winfo_height()]
    report: dict[str, Any] = {"schema": SCHEMA, "mode": "live", "title": TITLE, "hwnd": hwnd, "top_hwnd": top, "pid": pid, "region_roi_only": region, "win": [w, h],
                              "allowlist": {"hwnd": top, "pid": pid}, "full_frames_saved": False, "trace": [], "ocr_pngs": []}
    cam = dxcam.create(output_idx=0, processor_backend="numpy")
    def grab():
        f = cam.grab(region=(region[0], region[1], region[2], region[3]), new_frame_only=True)
        return None if f is None else np.ascontiguousarray(np.asarray(f)[:, :, :3].astype("uint8", copy=False)).tobytes()
    def present():
        root.wm_attributes("-topmost", 1); root.update(); time.sleep(0.05); root.wm_attributes("-topmost", 0); root.update(); time.sleep(0.12); root.update()
    tess = args.tesseract or str(st.DEFAULT_TESS)
    env_tess = dict(os.environ, TESSDATA_PREFIX=str(Path(tess).parent / "tessdata"))
    def ocr_rects(rgb: bytes, rects: list[list[int]], tag: str) -> list[dict[str, Any]]:
        outr = []; stride = w * 3
        for k, rect in enumerate(rects):
            rx, ry, rw, rh = rect
            crop = b"".join(rgb[(ry + dy) * stride + rx * 3:(ry + dy) * stride + (rx + rw) * 3] for dy in range(rh))
            png = str(out_dir / f"roi_{tag}_{k}.png")
            Image.frombytes("RGB", (rw, rh), crop).save(png); report["ocr_pngs"].append(png)
            t = time.perf_counter_ns()
            proc = subprocess_run_tess(tess, png, env_tess, args.ocr_psm)
            ms = (time.perf_counter_ns() - t) / 1e6
            outr.append({"rect": list(rect), "ocr_text": proc.strip(), "ms": round(ms, 2)})
        return outr
    # ---- warm-up: one tiny synthetic ROI (empty-ish light PNG) through Tesseract before any measured timing
    warm_ms = None
    if getattr(args, "warmup", True):
        wimg = Image.new("RGB", (64, 24), (245, 245, 245))
        wpath = str(out_dir / "roi_warmup.png"); wimg.save(wpath)
        tw = time.perf_counter_ns(); subprocess_run_tess(tess, wpath, env_tess, args.ocr_psm); warm_ms = round((time.perf_counter_ns() - tw) / 1e6, 2)
    report["ocr_warmup_ms"] = warm_ms
    # ---- phase 1: initial scan (capture + 3 line-band OCRs)
    t_scan = time.perf_counter_ns()
    present()
    f0 = None
    for _ in range(12):
        root.update_idletasks(); root.update(); f0 = grab()
        if f0 is not None: break
        time.sleep(0.1)
    if f0 is None:
        report["verdict"] = {"verdict": "UNKNOWN", "reason": "no initial frame from DXGI", "confirmed": False}
        (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps(report["verdict"])); return 0
    init_rois = ocr_rects(f0, [[0, 0, w, 52], [0, 52, w, 48], [0, 100, w, 44]], "initial")
    scan_ms = round((time.perf_counter_ns() - t_scan) / 1e6, 2)
    state, evs = st.update_state(None, init_rois, frame=0)
    report["trace"].append({"phase": "initial", "frame": 0, "events": evs, "rois": init_rois})
    report["initial"] = {"scan_ms": scan_ms, "rois": init_rois}
    report["initial_text"] = " ".join(r["ocr_text"] for r in init_rois)
    prev_rgb = f0
    # ---- phase 2: guarded action via the injectable loop run_action_loop (T-638)
    obs0 = A.win_observation(top, title=TITLE, max_age_ms=8000)
    expected_window = {"hwnd": obs0["hwnd"], "pid": obs0["pid"], "x": obs0["x"], "y": obs0["y"], "w": obs0["w"], "h": obs0["h"], "title": TITLE}
    btn_x, btn_y = x0 + save_box[0] + save_box[2] // 2, y0 + save_box[1] + save_box[3] // 2
    clicks: list[dict[str, Any]] = []
    caps: dict[str, Any] = {}
    def _present_and_grab(key: str, timeout: float = 0.9):
        # fresh token: wait until the frame differs from the previous token (or timeout → last frame)
        root.update_idletasks(); root.update()
        t0 = time.perf_counter()
        last = None
        while time.perf_counter() - t0 < timeout:
            root.update_idletasks(); root.update(); fr = grab()
            if fr is not None:
                last = fr
                if key == "pre" or (caps.get("pre") is not None and fr != caps.get("pre")):
                    break
            time.sleep(0.03)
        if last is None:
            return None
        tok = f"{key}-{len([c for c in caps if c.startswith(key)])}-{time.perf_counter_ns()}"
        caps[tok] = last
        return tok
    def capture_fn():
        return _present_and_grab("pre") if "pre" not in caps else _present_and_grab("post")
    def ocr_fn(tok):
        fr = caps.get(tok)
        if fr is None:
            return ""
        # OCR the title band [0,0,w,55] of the token frame (the label line)
        rs = ocr_rects(fr, [[0, 0, w, 55]], f"{tok}", )
        return rs[0]["ocr_text"] if rs else ""
    def click_fn(x, y):
        # activation click on our own title text (not a button), then the action click at (x,y)
        nonlocal_action = A.dispatch_click(x0 + 60, y0 + 30); root.update(); time.sleep(0.12); root.update()
        disp = A.dispatch_click(x, y)
        clicks.append({"activation_ms": nonlocal_action["ms"], "dispatch_ms": disp["ms"], "xy": [x, y], "cursor": disp["cursor"], "swapped": disp["swapped_buttons"]})
        root.update(); time.sleep(0.05); root.update()
    def clock_fn():
        return time.perf_counter() * 1000.0
    def window_fn():
        return A.win_observation(top, title=TITLE, max_age_ms=8000)
    contract = A.ActionContract(expected_window=expected_window, button_xy=(btn_x, btn_y), old_text=T1, new_text=T2)
    adapters = A.PilotAdapters(capture_fn=capture_fn, click_fn=click_fn, ocr_fn=ocr_fn, clock_fn=clock_fn, window_fn=window_fn)
    t_act = time.perf_counter() * 1000.0
    loop = A.run_action_loop(contract, adapters, A.ActionBudget(max_attempts=1, max_captures=4, max_clicks=1, max_ocr=4, max_observation_age_ms=8000.0), op_id=f"shell-v1-{time.time_ns()}")
    t_act_done = time.perf_counter() * 1000.0
    report["action_loop"] = loop
    report["click_calls"] = clicks
    report["dispatch_ms"] = round(sum(c["dispatch_ms"] for c in clicks), 3) if clicks else None
    report["action_to_done_ms"] = round(t_act_done - t_act, 2)
    report["window_precondition"] = {"expected": expected_window, "observed": A.win_observation(top, title=TITLE, max_age_ms=8000)}
    # ---- phase 3: observe after the action (same frames, tile diff + changed-ROI OCR)
    first_change = None; frame_times = []; per_frame = []; after_rois: list[dict[str, Any]] = []
    n = args.frames
    prev_rgb = caps.get("pre") if caps.get("pre") is not None else f0
    for i in range(1, n + 1):
        root.update_idletasks(); root.update(); time.sleep(args.interval); root.update()
        t_frame0 = time.perf_counter_ns()
        fr = grab(); ts = time.perf_counter() * 1000.0
        if fr is None:
            per_frame.append({"frame": i, "changed": False, "rois": []}); frame_times.append(ts); continue
        changed = cap.tile_diff(prev_rgb, fr, w, h, args.tile)
        cd = cap.coalesce_tiles(changed, w, h, gap=1) if changed else []
        rois = []
        if changed:
            if first_change is None:
                first_change = round(ts - t_act, 2)
            rects = st.rois_for_tiles(cd, args.tile, w, h, args.margin)
            rois = ocr_rects(fr, rects, f"after_{i}")
            after_rois.append({"frame": i, "rois": rois})
            prev_state = state
            state, evs2 = st.update_state(state, rois, frame=i, observed_rects=rects)
            report["trace"].append({"phase": "after", "frame": i, "events": evs2, "rois": rois, "delta": st.render_delta(prev_state, state), "rev": state.get("seq", 1), "prev_elements": {k: dict(v) for k, v in prev_state.get("elements", {}).items()}})
        prev_rgb = fr
        frame_times.append(ts)
        per_frame.append({"frame": i, "changed": bool(changed), "changed_tiles": cd, "rois": rois, "frame_latency_ms": round((time.perf_counter_ns() - t_frame0) / 1e6, 2)})
    # ---- phase 4: optional live watch (incremental deltas for N seconds)
    watch_deltas: list[dict[str, Any]] = []
    watch_end = time.perf_counter() + max(0.0, args.watch_seconds)
    wi = 0
    while time.perf_counter() < watch_end:
        wi += 1
        root.update_idletasks(); root.update(); time.sleep(args.interval); root.update()
        fr = grab(); ts = time.perf_counter() * 1000.0
        if fr is None: continue
        changed = cap.tile_diff(prev_rgb, fr, w, h, args.tile)
        if not changed:
            continue
        cd = cap.coalesce_tiles(changed, w, h, gap=1)
        rects = st.rois_for_tiles(cd, args.tile, w, h, args.margin)
        rois = ocr_rects(fr, rects, f"watch_{wi}")
        prev_state = state
        state, evs3 = st.update_state(state, rois, frame=max(int(state.get("seq", 0)) + 1, 1), observed_rects=rects)
        delta = st.render_delta(prev_state, state)
        watch_deltas.append({"frame": wi, "ts": ts, "rois": rois, "events": evs3, "delta": delta, "rev": state.get("seq", 1), "prev_elements": {k: dict(v) for k, v in prev_state.get("elements", {}).items()}})
        print(delta, end="" if delta.endswith("\n") else "\n", flush=True)
        prev_rgb = fr
    after_text = " ".join(r["ocr_text"] for fr in after_rois for r in fr["rois"]) if after_rois else ""
    report["frames"] = per_frame
    report["after_rois"] = after_rois
    report["after_text"] = after_text
    report["t_first_changed_frame_ms"] = first_change
    report["watch_deltas"] = watch_deltas
    report["tk_state"] = dict(wstate)
    report["widget_after"] = {"label": lbl.cget("text"), "status": status.cget("text")}
    report["verdict"] = loop
    report["final_state"] = state
    report["events"] = [dict(e, frame=tr["frame"], phase=tr["phase"]) for tr in report["trace"] for e in tr.get("events", [])]
    report["terminal_screen"] = screen_projection(state)
    report["timings_ms"] = {"ocr_warmup": warm_ms, "initial_scan": scan_ms, "dispatch": report["dispatch_ms"], "t_first_changed_frame": first_change,
                            "changed_frame_latency": per_frame[0].get("frame_latency_ms") if per_frame else None,
                            "ocr_ms": [r["ms"] for r in init_rois] + [r["ms"] for fr in after_rois for r in fr["rois"]],
                            "total_after_action": round((time.perf_counter() * 1000.0) - t_act, 2)}
    # ---- outputs: AGENT VIEW as the primary product
    (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    with open(out_dir / "events.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for e in report["events"]:
            fh.write(json.dumps(e, ensure_ascii=False) + "\n")
    # compact agent events: one line per delta event {rev, op, eid, text, rect}, from the delta records
    agent_lines: list[dict[str, Any]] = []
    for record in [tr for tr in report["trace"] if tr["phase"] != "initial"] + watch_deltas:
        if record.get("events"):
            prev_els = record.get("prev_elements", {})
            # gone elements are no longer in final state: use their previous snapshot text/rect
            evs_for = []
            for e in record["events"]:
                if e.get("type") == "gone":
                    pe = prev_els.get(e.get("eid"), {})
                    e = dict(e, text=e.get("text", pe.get("text", "")), rect=pe.get("rect_px"))
                evs_for.append(e)
            agent_lines.extend(agent_events(evs_for, rev=int(record.get("rev", 1)), state=state))
    report["agent_events"] = agent_lines
    (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    (out_dir / "events.agent.jsonl").write_text(agent_events_view(agent_lines) + ("\n" if agent_lines else ""), encoding="utf-8", newline="\n")
    (out_dir / "screen.txt").write_text(report["terminal_screen"], encoding="utf-8", newline="\n")
    (out_dir / "brief.txt").write_text(brief_text(state), encoding="utf-8", newline="\n")
    delta_all = "\n".join([tr.get("delta", "") for tr in report["trace"] if tr.get("delta")] + [w["delta"] for w in watch_deltas if w.get("delta")])
    (out_dir / "delta.txt").write_text(delta_all, encoding="utf-8", newline="\n")
    if args.brief:
        print(brief_text(state), end="")
    if args.json:
        print(json.dumps({"schema": SCHEMA, "verdict": loop, "elements": state.get("elements", {}), "events": report["events"], "timings_ms": report["timings_ms"]}, ensure_ascii=False))
    if not args.brief and not args.json:
        print(report["terminal_screen"], end="")
    print(json.dumps({"verdict": loop["verdict"], "confirmed": loop.get("confirmed"), "dispatch_ms": report["dispatch_ms"], "t_first_changed_frame_ms": first_change, "scan_ms": scan_ms, "ocr_ms": report["timings_ms"]["ocr_ms"], "tk_state": report["tk_state"]}, ensure_ascii=False))
    try: root.destroy()
    except Exception: pass
    return 0


def subprocess_run_tess(tess: str, png: str, env_tess: dict[str, str], psm: str) -> str:
    import subprocess
    proc = subprocess.run([tess, png, "stdout", "-l", "eng", "--oem", "3", "--psm", psm], capture_output=True, timeout=90, env=env_tess, stdin=subprocess.DEVNULL)
    return proc.stdout.decode("utf-8", "replace").strip()


def main(argv: list[str] | None = None) -> int:
    a = build_parser(argv)
    if a.dry_run:
        rep = run_dry()
        if a.out:
            od = Path(a.out); od.mkdir(parents=True, exist_ok=True)
            (od / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
            (od / "events.jsonl").write_text(events_view(rep["events"]) + "\n", encoding="utf-8", newline="\n")
            (od / "screen.txt").write_text(rep["screen"], encoding="utf-8", newline="\n")
            (od / "brief.txt").write_text(rep["brief"], encoding="utf-8", newline="\n")
        if a.json:
            print(json.dumps(rep, ensure_ascii=False))
        elif a.brief:
            print(rep["brief"], end="")
        else:
            print(rep["screen"], end="")
        return 0 if rep["verdict"].get("verdict") == "CONFIRMED" else 2
    if a.child:
        return run_live(a)
    import subprocess
    proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--child"] + [x for x in (argv if argv is not None else sys.argv[1:])],
                          text=False, stdout=None, stderr=None)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
