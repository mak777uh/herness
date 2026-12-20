#!/usr/bin/env python
"""T-664 SEQUENCE-STATE — multi-step verified sequence on the own-Tk 560x220 fixture.

Finishes the T-648 PARTIAL gap with the T-657/T-659 verified-click machinery: every step is a
guarded anchor-safe SendInput click followed by a FRESH state read and a typed verdict — never a
blind retry. Steps reuse the calibrated T-659 geometry verbatim (same fixture layout as
av_click_state.run_live: title label, Save/Clear buttons, Auto-export Checkbutton):

  check_on   checkbox OFF->ON   (ink-count flip + caption match, expected_state='on')
  check_off  checkbox ON->OFF   (same, expected_state='off')
  save_2026  Save click         (title OCR -> 'Export saved. Invoice 2026.')
  save_2027  Save click         (title OCR -> 'Export saved. Invoice 2027.')
  clear      Clear click        (title OCR -> 'Invoice export', status emptied)

Failure injection (--inject occlude): an own Toplevel decoy is placed over the Checkbutton
before step 1. The anchor check must REFUSE with zero clicks sent; the decoy is then destroyed
and the step is re-planned as a NEW attempt against a fresh observation (explicit re-observe,
logged — not an automatic blind retry).

Honest limits: title/button verification is OCR of OUR OWN fixture labels only (upscaled 3x,
normalized match — not a general UI-reading claim); checkbox state is the T-658/T-659 calibrated
ink-count rule on THIS fixture; one foreign toolkit is out of scope (T-663 measures that).

CLI (live runs need the T-624 dxcam venv python):
  python -B tools/av_shell_sequence_state.py --out <dir> [--inject none|occlude]
      [--input stealth|tk_event|sendinput] [--initial off|on] [--settle 0.35] [--tesseract <path>]
--input stealth (default) performs the REAL OS click path (SetCursorPos + SendInput, SM_SWAPBUTTON
honoured) but hides the cursor sprite via ShowCursor for ~50 ms and restores the previous cursor
position — the user's mouse is not visibly disturbed. tk_event is cursor-free widget invoke()
(app-level path, not OS input). sendinput is the visible reference path. The WindowFromPoint/
GA_ROOT anchor guard runs first either way.
Pure stdlib helpers are import-safe without Tk/dxcam/PIL.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

from tools import av_click_state as cs  # noqa: E402  (calibrated geometry + verdicts)
from tools import av_click_text_v2 as v2  # noqa: E402  (occlusion scan/anchor/capture helpers)
from tools import av_click_text as v1  # noqa: E402
from tools import av_occlusion as oc  # noqa: E402
from tools import av_checkbox_policy as cp  # noqa: E402
from tools import av_shell_task as st  # noqa: E402

SCHEMA = "agentview.sequence-state.v1"
TITLE = "AV shell seq state"
WIN_W, WIN_H = 560, 220
SAVE_PT = (52, 71)      # Save button centre, window coords (place 20,56 64x30)
CLEAR_PT = (132, 71)    # Clear button centre (place 100,56 64x30)
TITLE_RECT = [16, 16, 380, 28]  # title label crop, window coords

SEQUENCE: list[dict[str, Any]] = [
    {"name": "check_on",  "kind": "checkbox", "point": list(cs.CLICK_LOCAL), "expect_state": "on",
     "expect_title": None},
    {"name": "check_off", "kind": "checkbox", "point": list(cs.CLICK_LOCAL), "expect_state": "off",
     "expect_title": None},
    {"name": "save_2026", "kind": "title", "point": list(SAVE_PT),
     "expect_title": st.T2, "expect_state": None},
    {"name": "save_2027", "kind": "title", "point": list(SAVE_PT),
     "expect_title": st.T3, "expect_state": None},
    {"name": "clear",     "kind": "title", "point": list(CLEAR_PT),
     "expect_title": st.T1, "expect_state": None},
]


# =========================================================================== pure helpers
def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", cp.normalize(s).lower())


def title_match(text: str, expected: str) -> bool:
    """Fixture-calibrated title read: normalized equality or substring containment either way.
    STRICT on purpose: 'Export saved. Invoice 2026.' vs '...2027.' differ by one char, and a
    truncated OCR read is a prefix of the expected title — both fooled looser matchers live
    (save_2027 false UNKNOWN, and prefix-containment would false-CONFIRM). Equality only:
    imperfect OCR yields honest UNKNOWN upstream, never a false CONFIRMED. Own labels only,
    not a general OCR claim."""
    return norm(text) == norm(expected) and bool(norm(expected))


def sequence_verdict(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Overall verdict over per-step receipts (last attempt per step).
    CONFIRMED only if every planned step CONFIRMED; MISMATCH if any step MISMATCH and none
    UNKNOWN/refused; otherwise UNKNOWN. Empty plan -> UNKNOWN."""
    if not results:
        return {"verdict": "UNKNOWN", "confirmed": False, "reason": "empty sequence"}
    vs = [r.get("verdict", {}).get("verdict") if isinstance(r.get("verdict"), dict) else r.get("verdict")
          for r in results]
    if all(v == "CONFIRMED" for v in vs):
        return {"verdict": "CONFIRMED", "confirmed": True,
                "reason": f"all {len(vs)} steps CONFIRMED"}
    if any(v in (None, "UNKNOWN") for v in vs):
        return {"verdict": "UNKNOWN", "confirmed": False,
                "reason": "one or more steps UNKNOWN/refused — no blind retry claimed"}
    if any(v == "MISMATCH" for v in vs):
        return {"verdict": "MISMATCH", "confirmed": False,
                "reason": "a step produced state inconsistent with the plan"}
    return {"verdict": "UNKNOWN", "confirmed": False, "reason": f"unhandled verdicts {vs}"}


def step_receipt(step: dict[str, Any], attempt: int, verdict: dict[str, Any],
                 reads: dict[str, Any], ms: dict[str, Any]) -> dict[str, Any]:
    return {"step": step["name"], "kind": step["kind"], "attempt": attempt,
            "point_window": step["point"], "expect_state": step.get("expect_state"),
            "expect_title": step.get("expect_title"), "reads": reads,
            "timings_ms": ms, "verdict": verdict}


# =========================================================================== live runner
def run_live(args: argparse.Namespace) -> int:
    import tkinter as tk
    import numpy as np  # type: ignore
    import dxcam  # type: ignore
    from PIL import Image
    from tools import av_shell_action as A  # noqa: E402
    from tools import av_shell_capture as cap  # noqa: E402

    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True)
    root = tk.Tk(); root.title(TITLE); root.geometry(f"{WIN_W}x{WIN_H}+80+80")
    root.resizable(False, False); root.configure(bg=st.BG)
    ws = {"save": 0, "clear": 0, "hits": 0}
    lbl = tk.Label(root, text=st.T1, bg=st.BG, fg=st.FG, font=("Segoe UI", 11)); lbl.place(x=20, y=20)
    status = tk.Label(root, text="", bg=st.BG, fg="#0a6b0a", font=("Segoe UI", 11)); status.place(x=130, y=70)
    def on_save():
        ws["hits"] += 1; ws["save"] += 1
        lbl.configure(text=st.T2 if ws["save"] == 1 else st.T3); status.configure(text=st.STATUS)
    def on_clear():
        ws["hits"] += 1; ws["clear"] += 1; lbl.configure(text=st.T1); status.configure(text="")
    var = tk.BooleanVar(value=(args.initial == "on"))
    save_btn = tk.Button(root, text=st.SAVE, bg="#e1e1e1", fg=st.FG, font=("Segoe UI", 11), relief="raised", bd=1,
                         activebackground="#d0d0d0", command=on_save)
    save_btn.place(x=20, y=56, width=64, height=30)
    clear_btn = tk.Button(root, text=st.CLEAR, bg="#e1e1e1", fg=st.FG, font=("Segoe UI", 11), relief="raised", bd=1,
                          activebackground="#d0d0d0", command=on_clear)
    clear_btn.place(x=100, y=56, width=64, height=30)
    cb = tk.Checkbutton(root, text=st.CHECK, variable=var, bg=st.BG, fg=st.FG, activebackground=st.BG,
                        selectcolor="#ffffff", font=("Segoe UI", 11))
    cb.place(x=cs.CHECK_X, y=cs.CHECK_Y)
    WIDGETS = {"check_on": cb, "check_off": cb, "save_2026": save_btn, "save_2027": save_btn, "clear": clear_btn}
    root.update_idletasks()
    for _ in range(8):
        root.update_idletasks(); root.update(); time.sleep(0.03)
    time.sleep(0.2); root.update()
    x0, y0 = root.winfo_rootx(), root.winfo_rooty(); w, h = root.winfo_width(), root.winfo_height()
    hwnd = int(root.winfo_id()); pid = os.getpid()
    top = int(A.u32.GetParent(A.C.c_void_p(hwnd)) or hwnd)
    decoy = v2._make_decoy(x0, y0) if args.decoy == "auto" else None
    # fixture pinned topmost for the whole run: a foreign always-on-top browser window was observed
    # photobombing the button row mid-sequence (run-inject: 3 typed refusals, zero wrong clicks) —
    # topmost removes that noise; the inject decoy is still lifted ABOVE it, so occlusion refusal
    # stays exercisable. Same choice as T-648 av_sequence_runtime.
    root.wm_attributes("-topmost", 1); root.update(); time.sleep(0.15); root.update()
    if decoy is not None:
        decoy.lift(); decoy.update(); time.sleep(0.1); decoy.update()
    target_rect = [x0, y0, w, h]
    report: dict[str, Any] = {"schema": SCHEMA, "title": TITLE, "hwnd": hwnd, "top_hwnd": top,
                              "pid": pid, "region": [x0, y0, x0 + w, y0 + h], "decoy": args.decoy,
                              "inject": args.inject, "input_mode": args.input,
                              "sequence": [s["name"] for s in SEQUENCE],
                              "full_frames_saved": False, "steps": [], "attempts": []}
    cam = dxcam.create(output_idx=0, processor_backend="numpy")

    def grab_dxgi():
        for _ in range(12):
            root.update_idletasks(); root.update()
            f = cam.grab(region=(x0, y0, x0 + w, y0 + h), new_frame_only=True)
            if f is not None:
                return np.ascontiguousarray(np.asarray(f)[:, :, :3].astype("uint8", copy=False)).tobytes()
            time.sleep(0.1)
        return None

    # occlusion scan once up-front for the capture plan (state reads honour it)
    sample = {"title": (x0 + 30, y0 + 30), "check": (x0 + cs.CLICK_LOCAL[0], y0 + cs.CLICK_LOCAL[1])}
    scan = v2.occlusion_scan(target_rect, top, pid, sample)
    plan = v2.choose_capture(scan["visible_fraction"])
    use_clip = plan["clip_for_state"]
    report["occlusion"] = {"visible_fraction": scan["visible_fraction"],
                           "plan": plan, "enum_count": scan["enum_count"]}

    def grab_state() -> tuple[str | None, bytes | None]:
        if not use_clip:
            rgb = grab_dxgi()
            return ("dxgi", rgb) if rgb is not None else (None, None)
        try:
            rgb, _ms = oc.printwindow_client_rgb(hwnd, w, h)
            return "printwindow_clip", rgb
        except Exception:
            rgb = grab_dxgi()
            return ("dxgi_fallback", rgb) if rgb is not None else (None, None)

    tess = args.tesseract or str(cs.DEFAULT_TESS)
    env_tess = dict(os.environ, TESSDATA_PREFIX=str(Path(tess).parent / "tessdata"))
    from PIL import Image as _Im
    wimg = _Im.new("RGB", (64, 24), (245, 245, 245)); wp = str(out_dir / "roi_warmup.png"); wimg.save(wp)
    v1._tess_txt(tess, wp, env_tess)

    def _finish(v: dict[str, Any]) -> int:
        report["verdict"] = v
        report["tk_state"] = {"save": ws["save"], "clear": ws["clear"], "check_var": bool(var.get())}
        report["widget_after"] = {"label": lbl.cget("text"), "status": status.cget("text")}
        (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1),
                                             encoding="utf-8", newline="\n")
        print(json.dumps({"verdict": v.get("verdict"), "steps": [
            {"step": s["step"], "verdict": s["verdict"].get("verdict") if isinstance(s["verdict"], dict) else s["verdict"]}
            for s in report["steps"]]}, ensure_ascii=False))
        for d in (decoy,):
            if d is not None:
                try: d.destroy()
                except Exception: pass
        try: root.destroy()
        except Exception: pass
        return 0

    def _ocr_crop(rgb: bytes, rect: list[int], tag: str, *, scale: int, psm: str) -> tuple[str, float]:
        png = v2._crop_rgb_png(rgb, w, rect, str(out_dir / f"{tag}.png"))
        im = Image.open(png)
        im2 = im.resize((im.width * scale, im.height * scale), Image.LANCZOS)
        up = str(out_dir / f"{tag}_up{scale}x.png"); im2.save(up)
        return v1._tess_txt(tess, up, env_tess, psm=psm)

    def _wait_change(f0: bytes, roi: list[int], timeout: float) -> float | None:
        """Poll DXGI frames until a changed tile intersects the step ROI (window coords) or
        timeout. Returns ms-to-first-change or None. Guards against reading a stale pre-click
        frame as the post-state (observed live: checkbox flip verified OFF->OFF one step late)."""
        t0 = time.perf_counter()
        prev = f0
        while time.perf_counter() - t0 < timeout:
            root.update_idletasks(); root.update(); time.sleep(0.08)
            fr = grab_dxgi()
            if fr is None:
                continue
            flags = cap.tile_diff(prev, fr, w, h, 16, coordinates=True)
            prev = fr
            rx0, ry0, rx1, ry1 = roi
            for r in flags:
                if r["x"] < rx1 and r["x"] + r["w"] > rx0 and r["y"] < ry1 and r["y"] + r["h"] > ry0:
                    return round((time.perf_counter() - t0) * 1000.0, 2)
        return None

    def _read_frame(rgb: bytes, step: dict[str, Any], tag: str) -> dict[str, Any]:
        """Fresh state read for the step kind. checkbox -> ink state + caption; title -> title OCR."""
        reads: dict[str, Any] = {}
        if step["kind"] == "checkbox":
            reads["state"] = cs.state_from_frame(rgb, w)
            reads["ink_dark"] = sum(1 for s in cs.ink_samples(rgb, w, cs.INDICATOR_BOX) if s < 128)
            txt, ms = _ocr_crop(rgb, cs.CAPTION_RECT, f"{tag}_caption", scale=2, psm="7")
            reads["caption_text"] = txt; reads["caption_ms"] = round(ms, 2)
            reads["caption_match"] = cs.caption_match(txt)
        else:
            txt, ms = _ocr_crop(rgb, TITLE_RECT, f"{tag}_title", scale=3, psm="7")
            reads["title_text"] = txt; reads["title_ms"] = round(ms, 2)
            reads["title_match"] = title_match(txt, step["expect_title"])
        return reads

    def _verdict_for(step: dict[str, Any], before: dict[str, Any], after: dict[str, Any],
                     clicked: bool) -> dict[str, Any]:
        if step["kind"] == "checkbox":
            return cs.state_verdict(before.get("state", "UNKNOWN"), after.get("state", "UNKNOWN"),
                                    bool(after.get("caption_match")), clicked=clicked,
                                    expected_state=step["expect_state"])
        v: dict[str, Any] = {"verdict": "UNKNOWN", "confirmed": False, "click_sent": clicked,
                             "title_before": before.get("title_text"), "title_after": after.get("title_text")}
        if not clicked:
            v["reason"] = "refused: no click sent"; return v
        if title_match(before.get("title_text", ""), step["expect_title"]):
            v["reason"] = "precondition already satisfied — expected state present before click"
            return v
        if after.get("title_match"):
            v["verdict"] = "CONFIRMED"; v["confirmed"] = True
            v["reason"] = f"title reads expected {step['expect_title']!r} after click"
        elif after.get("title_text"):
            v["verdict"] = "MISMATCH"; v["reason"] = f"title after click does not match {step['expect_title']!r}"
        else:
            v["reason"] = "title OCR empty/unreadable after click"
        return v

    def _attempt(step: dict[str, Any], idx: int, attempt: int) -> dict[str, Any]:
        """One full observe->guard->click->observe->verdict cycle for a step."""
        t_step = time.perf_counter_ns()
        # external-interference guard: our window must not have moved/resized since capture
        if (root.winfo_rootx(), root.winfo_rooty(), root.winfo_width(), root.winfo_height()) != (x0, y0, w, h):
            return step_receipt(step, attempt, {"verdict": "UNKNOWN", "confirmed": False,
                              "reason": "target window moved/resized since calibration — refusing stale coords",
                              "click_sent": False}, {}, {})
        kind, f0 = grab_state()
        if f0 is None:
            return step_receipt(step, attempt, {"verdict": "UNKNOWN", "confirmed": False,
                              "reason": "no initial frame", "click_sent": False}, {}, {})
        before = _read_frame(f0, step, f"s{idx}a{attempt}_before")
        before["capture"] = kind
        sx, sy = x0 + step["point"][0], y0 + step["point"][1]
        ah = v2._window_from_point(sx, sy); aown = v2.anchor_owner_class(ah, top)
        if aown != "target":
            return step_receipt(step, attempt, {"verdict": "UNKNOWN", "confirmed": False,
                              "reason": f"refused: anchor-occluded ({aown}, hwnd={ah})",
                              "click_sent": False}, {"before": before}, {})
        # pre-checks: checkbox caption must already match; title steps must NOT already show the
        # expected post-state (otherwise the click would be unverifiable — refuse before sending)
        if step["kind"] == "checkbox" and not before.get("caption_match"):
            return step_receipt(step, attempt, {"verdict": "UNKNOWN", "confirmed": False,
                              "reason": f"refused: caption not matched before click ({before.get('caption_text')!r})",
                              "click_sent": False}, {"before": before}, {})
        if step["kind"] == "title" and title_match(before.get("title_text", ""), step["expect_title"]):
            return step_receipt(step, attempt, {"verdict": "UNKNOWN", "confirmed": False,
                              "reason": "refused: expected post-state already present before click",
                              "click_sent": False}, {"before": before}, {})
        if args.input == "stealth":
            # real OS click path with the cursor sprite hidden for ~50 ms and position restored:
            # SetCursorPos + SendInput down/up (SM_SWAPBUTTON honoured) but the user sees
            # nothing. Cursor is verified AT the target immediately before the button events —
            # if it is not (user moved the physical mouse inside the ~10 ms window), the click
            # is ABORTED unsent and the step reports UNKNOWN, never a silent miss.
            u = A.u32
            while u.ShowCursor(0) >= 0:
                pass
            p0 = (A.C.c_long * 2)(); u.GetCursorPos(A.C.byref(p0)); old_pos = (int(p0[0]), int(p0[1]))
            t0 = time.perf_counter_ns()
            u.SetCursorPos(int(sx), int(sy))
            pc = (A.C.c_long * 2)(); u.GetCursorPos(A.C.byref(pc)); actual = (int(pc[0]), int(pc[1]))
            sent = abs(actual[0] - int(sx)) <= 2 and abs(actual[1] - int(sy)) <= 2
            n1 = n2 = 0
            if sent:
                swapped = A.mouse_buttons_swapped()
                dn = A.MOUSEEVENTF_RIGHTDOWN if swapped else A.MOUSEEVENTF_LEFTDOWN
                up = A.MOUSEEVENTF_RIGHTUP if swapped else A.MOUSEEVENTF_LEFTUP
                n1 = A._send_mouse(dn); time.sleep(0.03); n2 = A._send_mouse(up)
            u.SetCursorPos(old_pos[0], old_pos[1])
            while u.ShowCursor(1) < 0:
                pass
            disp = {"ms": round((time.perf_counter_ns() - t0) / 1e6, 3),
                    "sent_down": int(n1), "sent_up": int(n2), "mode": "stealth",
                    "cursor": list(actual), "cursor_restored": list(old_pos),
                    "aborted": not sent}
            if not sent:
                return step_receipt(step, attempt, {"verdict": "UNKNOWN", "confirmed": False,
                                  "reason": "click aborted: cursor not at target when verified "
                                            "(external mouse movement) — nothing sent",
                                  "click_sent": False}, {"before": before},
                                  {"dispatch_ms": disp["ms"], "input_mode": "stealth"})
        elif args.input == "tk_event":
            # cursor-free app-level activation: widget.invoke() — the Tk equivalent of the UIA
            # Invoke pattern. Measured dead ends kept for the record: event_generate <Button-1>
            # does NOT fire Tk commands on this build; SendMessage/PostMessage WM_LBUTTON* and
            # BM_CLICK to the TkChild "Button" hwnd do NOT either (run-pm/run-tk, tk_state zeros).
            widget = WIDGETS[step["name"]]
            t_pm = time.perf_counter_ns()
            widget.invoke()
            root.update()
            disp = {"ms": round((time.perf_counter_ns() - t_pm) / 1e6, 3),
                    "mode": "tk_event", "cursor": None, "widget": step["name"]}
        else:
            act = A.dispatch_click(x0 + 60, y0 + 30); root.update(); time.sleep(0.12); root.update()
            ah2 = v2._window_from_point(sx, sy)
            if v2.anchor_owner_class(ah2, top) != "target":
                return step_receipt(step, attempt, {"verdict": "UNKNOWN", "confirmed": False,
                                  "reason": "refused: anchor-occluded after activation",
                                  "click_sent": False}, {"before": before}, {})
            disp = A.dispatch_click(sx, sy)
            disp["mode"] = "sendinput"
        # wait for observed pixel change inside the step ROI (bounded), THEN take the
        # authoritative state frame — avoids verdicts on a stale pre-click frame
        roi = cs.CAPTION_RECT if step["kind"] == "checkbox" else TITLE_RECT
        change_ms = _wait_change(f0, roi, timeout=max(args.settle, 1.5))
        k2, f1 = grab_state()
        if f1 is None:
            return step_receipt(step, attempt, {"verdict": "UNKNOWN", "confirmed": False,
                              "reason": "no post-click frame", "click_sent": True},
                              {"before": before}, {"dispatch_ms": disp["ms"]})
        after = _read_frame(f1, step, f"s{idx}a{attempt}_after")
        after["capture"] = k2
        verd = _verdict_for(step, before, after, clicked=True)
        ms = {"step_total_ms": round((time.perf_counter_ns() - t_step) / 1e6, 2),
              "dispatch_ms": disp["ms"], "settle_s": args.settle,
              "input_mode": disp.get("mode"),
              "first_change_ms": change_ms, "cursor_after": disp.get("cursor")}
        return step_receipt(step, attempt, verd, {"before": before, "after": after}, ms)

    # ---- run the sequence; --inject occlude places an own decoy over the Checkbutton first ----
    inject_decoy = None
    if args.inject == "occlude":
        inject_decoy = tk.Toplevel(root)
        inject_decoy.title("AV seq decoy")
        inject_decoy.configure(bg="#402020")
        tk.Label(inject_decoy, text="DECOY OVER CHECKBOX", bg="#402020", fg="#ff9090",
                 font=("Segoe UI", 12, "bold")).pack(fill="both", expand=True)
        # cover the checkbutton widget area (window 20..130 x 98..133 -> screen coords)
        inject_decoy.geometry("120x40+%d+%d" % (x0 + 15, y0 + 96))
        inject_decoy.wm_attributes("-topmost", 1)
        inject_decoy.update_idletasks(); inject_decoy.deiconify(); inject_decoy.lift()
        for _ in range(4):
            inject_decoy.update(); time.sleep(0.03)
        time.sleep(0.15); inject_decoy.update()
        report["inject_occluder"] = {"rect_window": [15, 96, 135, 136], "kind": "own Toplevel"}

    final_by_step: dict[str, dict[str, Any]] = {}
    for idx, step in enumerate(SEQUENCE):
        rec = _attempt(step, idx, 1)
        report["attempts"].append(rec)
        if (args.inject == "occlude" and idx == 0
                and rec["verdict"].get("verdict") == "UNKNOWN"
                and "anchor-occluded" in str(rec["verdict"].get("reason", ""))
                and inject_decoy is not None):
            # typed refusal observed: remove the occluder and re-plan the SAME step as a fresh
            # attempt against a new observation — logged, not a blind retry of the same frame.
            inject_decoy.destroy(); inject_decoy = None
            time.sleep(0.2); root.update()
            report["reobserve"] = {"after_step": step["name"], "reason": "occluder removed; fresh observation"}
            rec2 = _attempt(step, idx, 2)
            report["attempts"].append(rec2)
            rec = rec2
        final_by_step[step["name"]] = rec
        report["steps"].append(rec)

    overall = sequence_verdict([final_by_step[s["name"]] for s in SEQUENCE])
    report["widget_after"] = {"label": lbl.cget("text"), "status": status.cget("text")}
    return _finish(overall)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-664 SEQUENCE-STATE: verified multi-step sequence on own Tk fixture")
    ap.add_argument("--out", required=True)
    ap.add_argument("--inject", choices=["none", "occlude"], default="none")
    ap.add_argument("--input", choices=["stealth", "tk_event", "sendinput"], default="stealth",
                    help="stealth = real SendInput click with cursor sprite hidden ~50ms and "
                         "position restored (default — does not disturb the user); tk_event = "
                         "cursor-free Tk widget invoke (app-level, not OS input); sendinput = "
                         "visible real cursor click (reference path)")
    ap.add_argument("--decoy", choices=["auto", "none"], default="none")
    ap.add_argument("--initial", choices=["off", "on"], default="off")
    ap.add_argument("--settle", type=float, default=0.35)
    ap.add_argument("--tesseract", default=None)
    args = ap.parse_args(argv)
    return run_live(args)


if __name__ == "__main__":
    raise SystemExit(main())
