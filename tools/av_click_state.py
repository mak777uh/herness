#!/usr/bin/env python
"""T-659 CLICK-STATE — state-verified click on the own-Tk Checkbutton (builds on T-657 + T-658).

v2 (T-657) clicks a button whose OCR text matches and verifies by changed-text OCR. This variant
targets a STATEFUL control: the Checkbutton `Auto-export` in the same 560x220 av_shell_task layout.
The verdict requires an observed STATE FLIP, not just a text change:

  1. occlusion scan + capture plan — identical to av_click_text_v2 (EnumWindows Z-order, shell +
     WS_EX_TRANSPARENT exclusions, rects only; PrintWindow clip of the TkChild client when occluded).
  2. initial reads — caption OCR on the post-indicator crop (T-658 geometry: caption starts >=22px
     after check_x; measured exact here) AND indicator state via ink-count
     (av_checkbox_policy.state_from_ink_count on INDICATOR_BOX derived from the measured ON/OFF
     diff bbox, probe_geometry.py — not assumed).
  3. anchor-safe click at the checkbox centre — WindowFromPoint + GetAncestor(GA_ROOT) must be the
     target top-level, re-checked after the activation click; otherwise REFUSE, zero clicks.
  4. fresh frames — DXGI tile-diff detects the press; state frame re-read per capture plan →
     ink-count re-read + caption re-OCR.
  5. verdict CONFIRMED iff ink state FLIPPED vs initial (ON<->OFF, both recognized — never
     UNKNOWN->anything) AND caption still matches; otherwise UNKNOWN/MISMATCH honestly.

Geometry measured live (probe_geometry.py + debug_dxgi_frame.py, own fixture only):
  checkbutton widget 110x31 at window (20,100); ON-vs-OFF diff bbox x28..34 y112..119.
  The row y=113 is a constant border/artifact line present in BOTH states (7 pure-black px) —
  excluded. INDICATOR_BOX=(28,114,35,121) 49 samples: OFF=0 dark px, ON≈12-14 dark px (luma<128).
  PW frame measured ON=21/OFF=0 in the wider (28,112,35,120); the shrunken box keeps the check
  stroke on both capture paths (PW and DXGI differ ~1px vertically).
  Caption: whole-widget crop CAPTION_RECT=[18,98,116,36] upscaled 2x before OCR — tight
  post-indicator crops read 'Rugornres'/'Auto-expc' on this fixture (Tesseract fragility on
  12-char small text, consistent with T-652); widget crop reads 'T Auto-export'/'T™ Auto-export'
  and the leading indicator token is stripped tolerantly (non-alpha noise like ™ removed first).

CLI (live runs need the T-624 dxcam venv python):
  python -B tools/av_click_state.py --out <dir> [--decoy auto|none] [--expect-state flip|on|off]
      [--frames 4]
Pure stdlib helpers are import-safe without Tk/dxcam/PIL.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

from tools import av_click_text_v2 as v2  # noqa: E402  (scan/plan/anchor/capture helpers)
from tools import av_click_text as v1  # noqa: E402
from tools import av_occlusion as oc  # noqa: E402
from tools import av_checkbox_policy as cp  # noqa: E402
from tools import av_shell_task as st  # noqa: E402

SCHEMA = "agentview.click-state.v1"
TITLE = "AV shell task occl"
WIN_W, WIN_H = 560, 220
CHECK_X, CHECK_Y, CHECK_W, CHECK_H = 20, 100, 110, 31
CAPTION_RECT = [18, 98, 116, 36]                                       # widget crop incl. indicator, upscaled 2x for OCR
INDICATOR_BOX = (28, 114, 35, 121)                                    # measured diff bbox minus constant border row y113
CLICK_LOCAL = (CHECK_X + CHECK_W // 2, CHECK_Y + CHECK_H // 2)         # (75,115) window coords
DEFAULT_TESS = st.DEFAULT_TESS


# =========================================================================== pure helpers
def caption_rect(check_x: int = CHECK_X, check_y: int = CHECK_Y,
                 check_w: int = CHECK_W, check_h: int = CHECK_H) -> list[int]:
    """Checkbutton widget crop in window coords (includes the indicator glyph; the matcher strips
    it tolerantly). Measured: tight post-indicator crops are OCR-fragile on this fixture."""
    return [check_x - 2, check_y - 2, check_w + 6, check_h + 5]


def ink_samples(rgb: bytes, w: int, box: tuple[int, int, int, int]) -> list[int]:
    """Luma (<128 counts as ink) of each pixel in box=(x0,y0,x1,y1) window coords, row-major.
    Pure python on packed RGB24 — no PIL/numpy needed for 56 px."""
    x0, y0, x1, y1 = box
    out: list[int] = []
    stride = w * 3
    for y in range(y0, y1):
        base = y * stride
        for x in range(x0, x1):
            i = base + x * 3
            out.append((rgb[i] + rgb[i + 1] + rgb[i + 2]) // 3)
    return out


def state_from_frame(rgb: bytes, w: int, box: tuple[int, int, int, int] = INDICATOR_BOX) -> str:
    return cp.state_from_ink_count(ink_samples(rgb, w, box))


def _strip_glyph_token(text: str) -> str:
    """Remove ONE leading indicator-glyph token tolerantly: OCR renders the checkbox glyph as
    T/F/IT or with noise ('T™', '‘T'). Non-alpha chars are stripped before the LEAD_TOKENS check."""
    parts = cp.normalize(text).split()
    if not parts:
        return ""
    tok = re.sub(r"[^a-z]", "", parts[0].lower())
    if tok in cp.LEAD_TOKENS:
        return " ".join(parts[1:])
    return cp.normalize(text)


def _ocr_norm(s: str) -> str:
    return re.sub(r"[^a-z0-9-]", "", cp.normalize(s).lower())


def caption_match(text: str, expected: str = cp.LABEL) -> bool:
    """Match rules, in order: literal, policy suffix, tolerant glyph-strip suffix, then the
    fixture-calibrated truncation rule — this Tesseract consistently drops the final 1-2 chars of
    'Auto-export' at this size ('Auto-expo'/'Auto-expon'/'Auto-exporl'), so an OCR norm that is a
    PREFIX of the expected label with >=9 chars counts. Fixture-specific, not a general OCR claim."""
    if cp.literal_match(text, expected) or cp.suffix_match(text, expected):
        return True
    stripped = _strip_glyph_token(text)
    if cp.suffix_match(stripped, expected):
        return True
    o, e = _ocr_norm(stripped), _ocr_norm(expected)
    return len(o) >= 9 and e.startswith(o)


def state_verdict(before: str, after: str, caption_ok: bool, *, clicked: bool,
                  unchanged: bool | None = None, expected_state: str = "flip") -> dict[str, Any]:
    """CONFIRMED iff state flipped ON<->OFF (both recognized) and caption still matches.
    expected_state: 'flip' | 'on' | 'off'."""
    v: dict[str, Any] = {"verdict": "UNKNOWN", "confirmed": False, "state_before": before,
                         "state_after": after, "caption_ok": caption_ok, "click_sent": clicked}
    if not clicked:
        v["reason"] = "refused: no click sent"
        return v
    if before not in ("ON", "OFF") or after not in ("ON", "OFF"):
        v["reason"] = f"state unreadable (before={before}, after={after})"
        return v
    flipped = before != after
    want = {"flip": flipped, "on": after == "ON", "off": after == "OFF"}[expected_state]
    if unchanged and expected_state == "flip":
        v["reason"] = "no observed pixel change after click"
        return v
    if want and caption_ok:
        v["verdict"] = "CONFIRMED"; v["confirmed"] = True
        v["reason"] = f"state {before}->{after} as expected, caption matches"
    elif want and not caption_ok:
        v["verdict"] = "MISMATCH"; v["reason"] = "state flipped but caption no longer matches"
    else:
        v["reason"] = f"state {before}->{after} does not satisfy expected={expected_state}"
    return v


# =========================================================================== live child
def run_live(args: argparse.Namespace) -> int:
    import tkinter as tk
    import numpy as np  # type: ignore
    import dxcam  # type: ignore
    from PIL import Image
    from tools import av_shell_action as A  # noqa: E402
    from tools import av_shell_capture as cap  # noqa: E402

    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True)
    root = tk.Tk(); root.title(TITLE); root.geometry(f"{WIN_W}x{WIN_H}+80+80"); root.resizable(False, False); root.configure(bg=st.BG)
    ws = {"save": 0, "clear": 0, "hits": 0}
    lbl = tk.Label(root, text=st.T1, bg=st.BG, fg=st.FG, font=("Segoe UI", 11)); lbl.place(x=20, y=20)
    status = tk.Label(root, text="", bg=st.BG, fg="#0a6b0a", font=("Segoe UI", 11)); status.place(x=130, y=70)
    def on_save():
        ws["hits"] += 1; ws["save"] += 1; lbl.configure(text=st.T2 if ws["save"] == 1 else st.T3); status.configure(text=st.STATUS)
    def on_clear():
        ws["hits"] += 1; ws["clear"] += 1; lbl.configure(text=st.T1); status.configure(text="")
    var = tk.BooleanVar(value=(args.initial == "on"))
    tk.Button(root, text=st.SAVE, bg="#e1e1e1", fg=st.FG, font=("Segoe UI", 11), relief="raised", bd=1,
              activebackground="#d0d0d0", command=on_save).place(x=20, y=56, width=64, height=30)
    tk.Button(root, text=st.CLEAR, bg="#e1e1e1", fg=st.FG, font=("Segoe UI", 11), relief="raised", bd=1,
              activebackground="#d0d0d0", command=on_clear).place(x=100, y=56, width=64, height=30)
    cb = tk.Checkbutton(root, text=st.CHECK, variable=var, bg=st.BG, fg=st.FG, activebackground=st.BG,
                        selectcolor="#ffffff", font=("Segoe UI", 11))
    cb.place(x=CHECK_X, y=CHECK_Y)
    root.update_idletasks(); root.deiconify()
    for _ in range(8):
        root.update_idletasks(); root.update(); time.sleep(0.03)
    time.sleep(0.2); root.update()
    x0, y0 = root.winfo_rootx(), root.winfo_rooty(); w, h = root.winfo_width(), root.winfo_height()
    hwnd = int(root.winfo_id()); pid = os.getpid()
    top = int(A.u32.GetParent(A.C.c_void_p(hwnd)) or hwnd)
    decoy = v2._make_decoy(x0, y0) if args.decoy == "auto" else None
    root.wm_attributes("-topmost", 1); root.update(); time.sleep(0.05)
    root.wm_attributes("-topmost", 0); root.update(); time.sleep(0.12); root.update()
    if decoy is not None:
        decoy.lift(); decoy.update(); time.sleep(0.1); decoy.update()
    target_rect = [x0, y0, w, h]
    report: dict[str, Any] = {"schema": SCHEMA, "control": "checkbutton", "caption": cp.LABEL,
                              "title": TITLE, "hwnd": hwnd, "top_hwnd": top, "pid": pid,
                              "region": [x0, y0, x0 + w, y0 + h], "decoy": args.decoy,
                              "caption_rect": CAPTION_RECT, "indicator_box": list(INDICATOR_BOX),
                              "click_local": list(CLICK_LOCAL), "full_frames_saved": False, "frames": []}
    sample = {"title": (x0 + 30, y0 + 30), "check": (x0 + CLICK_LOCAL[0], y0 + CLICK_LOCAL[1])}
    scan = v2.occlusion_scan(target_rect, top, pid, sample)
    plan = v2.choose_capture(scan["visible_fraction"])
    report["occlusion"] = {"visible_fraction": scan["visible_fraction"], "intersects": scan["intersects"],
                           "occluders": scan["occluders"], "point_classes": scan["point_classes"],
                           "enum_count": scan["enum_count"], "z_index": scan["z_index"],
                           "windows_above_target": scan["windows_above_target"],
                           "shell_denied": scan["shell_denied"],
                           "hit_test_transparent_above": scan["hit_test_transparent_above"],
                           "plan": plan}
    use_clip = plan["clip_for_state"]
    cam = dxcam.create(output_idx=0, processor_backend="numpy")

    def grab_dxgi():
        for _ in range(12):
            root.update_idletasks(); root.update()
            f = cam.grab(region=(x0, y0, x0 + w, y0 + h), new_frame_only=True)
            if f is not None:
                return np.ascontiguousarray(np.asarray(f)[:, :, :3].astype("uint8", copy=False)).tobytes()
            time.sleep(0.1)
        return None

    def grab_state() -> tuple[str | None, bytes | None, float | None]:
        if not use_clip:
            rgb = grab_dxgi()
            return ("dxgi", rgb, None) if rgb is not None else (None, None, None)
        try:
            rgb, ms = oc.printwindow_client_rgb(hwnd, w, h)
            return "printwindow_clip", rgb, round(ms, 2)
        except Exception as exc:
            report.setdefault("fallbacks", []).append(f"printwindow failed: {exc}")
            rgb = grab_dxgi()
            return ("dxgi_fallback", rgb, None) if rgb is not None else (None, None, None)

    tess = args.tesseract or str(DEFAULT_TESS); env_tess = dict(os.environ, TESSDATA_PREFIX=str(Path(tess).parent / "tessdata"))
    wimg = Image.new("RGB", (64, 24), (245, 245, 245)); wp = str(out_dir / "roi_warmup.png"); wimg.save(wp)
    v1._tess_txt(tess, wp, env_tess)

    def _finish(v: dict[str, Any]) -> int:
        report["verdict"] = v
        report["tk_state"] = {"save": ws["save"], "clear": ws["clear"], "check_var": bool(var.get())}
        report["widget_after"] = {"label": lbl.cget("text"), "status": status.cget("text")}
        (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        print(json.dumps({"verdict": v, "state": {"before": report.get("state_before"), "after": report.get("state_after")},
                          "tk_state": report["tk_state"]}, ensure_ascii=False))
        try:
            if decoy is not None:
                decoy.destroy()
            root.destroy()
        except Exception:
            pass
        return 0

    def _ocr_caption(rgb: bytes, tag: str) -> tuple[str, float]:
        """Widget-crop caption OCR: crop → 2x LANCZOS upscale → tesseract (measured: tight crops
        read garbage on this fixture; upscaled widget crop reads 'T Auto-export'/'T™ Auto-export')."""
        png = v2._crop_rgb_png(rgb, w, CAPTION_RECT, str(out_dir / f"{tag}.png"))
        from PIL import Image
        im = Image.open(png)
        im2 = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
        up = str(out_dir / f"{tag}_up2x.png"); im2.save(up)
        return v1._tess_txt(tess, up, env_tess)

    # ---- initial state frame: caption OCR + ink state ----
    kind, f0, pw_ms = grab_state()
    if f0 is None:
        return _finish({"verdict": "UNKNOWN", "reason": "no initial frame", "confirmed": False, "click_sent": False})
    report["initial_capture"] = {"kind": kind, "printwindow_ms": pw_ms}
    t_init = time.perf_counter_ns()
    cap_text, cap_ms = _ocr_caption(f0, "roi_caption_initial")
    state_before = state_from_frame(f0, w)
    ink_dark_before = sum(1 for s in ink_samples(f0, w, INDICATOR_BOX) if s < 128)
    report["initial"] = {"caption_text": cap_text, "caption_ms": round(cap_ms, 2),
                         "state_before": state_before, "ink_dark_before": ink_dark_before,
                         "scan_ms": round((time.perf_counter_ns() - t_init) / 1e6, 2), "capture": kind}
    caption_ok0 = caption_match(cap_text)
    report["caption_initial"] = {"text": cap_text, "match": caption_ok0}
    sx, sy = x0 + CLICK_LOCAL[0], y0 + CLICK_LOCAL[1]
    report["click_target"] = {"window_xy": list(CLICK_LOCAL), "screen_xy": [sx, sy]}
    # ---- anchor safety ----
    ah = v2._window_from_point(sx, sy); aown = v2.anchor_owner_class(ah, top)
    report["anchor_check"] = {"hwnd": ah, "owner": aown}
    if aown != "target":
        return _finish({"verdict": "UNKNOWN", "reason": f"refused: anchor-occluded (window at click point is {aown}, hwnd={ah})",
                        "confirmed": False, "click_sent": False})
    if not caption_ok0:
        return _finish({"verdict": "UNKNOWN", "reason": f"refused: caption not matched (ocr={cap_text!r})",
                        "confirmed": False, "click_sent": False})
    # ---- guarded click ----
    act = A.dispatch_click(x0 + 60, y0 + 30); root.update(); time.sleep(0.12); root.update()
    ah2 = v2._window_from_point(sx, sy)
    if v2.anchor_owner_class(ah2, top) != "target":
        return _finish({"verdict": "UNKNOWN", "reason": "refused: anchor-occluded after activation",
                        "confirmed": False, "click_sent": False})
    t_act = time.perf_counter() * 1000.0
    disp = A.dispatch_click(sx, sy)
    report["action"] = {"type": "system_click_at_checkbox_centre", "activation_ms": act["ms"],
                        "dispatch_ms": disp["ms"], "cursor": disp["cursor"],
                        "sent_down": disp["sent_down"], "sent_up": disp["sent_up"], "swapped": disp["swapped_buttons"]}
    # ---- observe: DXGI diff frames, then state re-read ----
    prev = f0; first_change = None; per_frame = []
    for i in range(1, args.frames + 1):
        root.update_idletasks(); root.update(); time.sleep(args.interval); root.update()
        fr = grab_dxgi(); ts = time.perf_counter() * 1000.0
        if fr is None:
            per_frame.append({"frame": i, "changed": False}); continue
        changed = cap.tile_diff(prev, fr, w, h, args.tile)
        cd = cap.coalesce_tiles(changed, w, h, gap=1) if changed else []
        if changed and first_change is None:
            first_change = round(ts - t_act, 2)
        per_frame.append({"frame": i, "changed": bool(changed), "changed_tiles": cd})
        prev = fr
    report["frames"] = per_frame; report["t_first_changed_frame_ms"] = first_change
    time.sleep(0.1); root.update()
    # ---- post-click state frame ----
    k2, f1, _pm = grab_state()
    if f1 is None:
        return _finish({"verdict": "UNKNOWN", "reason": "no post-click frame", "confirmed": False, "click_sent": True,
                        "state_before": state_before})
    state_after = state_from_frame(f1, w)
    ink_dark_after = sum(1 for s in ink_samples(f1, w, INDICATOR_BOX) if s < 128)
    cap_text2, cap_ms2 = _ocr_caption(f1, "roi_caption_after")
    caption_ok1 = caption_match(cap_text2)
    report["after"] = {"state_after": state_after, "ink_dark_after": ink_dark_after,
                       "caption_text": cap_text2, "caption_ms": round(cap_ms2, 2),
                       "caption_match": caption_ok1, "capture": k2}
    report["state_before"] = state_before; report["state_after"] = state_after
    v = state_verdict(state_before, state_after, caption_ok1, clicked=True,
                      unchanged=first_change is None, expected_state=args.expect_state)
    report["verdict"] = v
    report["timings_ms"] = {"initial_scan": report["initial"]["scan_ms"], "caption_ocr_ms": round(cap_ms, 2),
                            "action_dispatch": disp["ms"], "t_first_changed_frame": first_change,
                            "state_recheck_ms": report["after"]["caption_ms"]}
    return _finish(v)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-659 CLICK-STATE: state-verified click on own-Tk Checkbutton")
    ap.add_argument("--out", required=True)
    ap.add_argument("--expect-state", choices=["flip", "on", "off"], default="flip")
    ap.add_argument("--initial", choices=["off", "on"], default="off")
    ap.add_argument("--frames", type=int, default=4)
    ap.add_argument("--interval", type=float, default=0.15)
    ap.add_argument("--tile", type=int, default=16)
    ap.add_argument("--decoy", choices=["auto", "none"], default="none")
    ap.add_argument("--tesseract", default=None)
    ap.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.child:
        return run_live(a)
    proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--child",
                           "--out", a.out, "--expect-state", a.expect_state, "--initial", a.initial,
                           "--frames", str(a.frames),
                           "--interval", str(a.interval), "--tile", str(a.tile), "--decoy", a.decoy]
                          + (["--tesseract", a.tesseract] if a.tesseract else []),
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=max(240, a.frames * 4 + 180))
    sys.stdout.write(proc.stdout or "")
    if proc.stderr:
        sys.stderr.write(proc.stderr[-1500:])
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
