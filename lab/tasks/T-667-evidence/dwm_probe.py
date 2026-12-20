#!/usr/bin/env python
"""T-667 DWM-QUIRK probe: measure DXGI frame freshness vs DWM composition state on own Tk window.

Hypothesis under test (T-627 caveat): on this hybrid-GPU host, DXGI Desktop Duplication can
return stale/uncomposited frames until DWM re-composites; a -topmost toggle on the OWN window
was observed to force compositing. This probe measures pixel-change latency after a mutation:

  scenario A "plain":   own window NOT topmost, mutate colour block, poll DXGI region grabs
  scenario B "topmost": own window -topmost before mutation (same as production fixtures)
  scenario C "dwmflush": plain window + dwmapi.DwmFlush() right after mutation

Latency = ms from mutation until a grabbed frame's ROI pixels differ from baseline (pure
pixel check, no OCR). >=5 reps per scenario, interleaved order to cancel drift. Also records:
GPU/adapter names (powershell CIM), whether DWM is running, and dwmapi availability.

Own window only; nothing foreign is captured or clicked. Run with the T-624 dxcam venv python.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import tkinter as tk

OUT = Path(__file__).resolve().parent
REPS = 5
POLL_S = 2.5


def gpu_info():
    try:
        q = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM,DriverVersion | ConvertTo-Json -Compress"],
            capture_output=True, text=True, timeout=20)
        return json.loads(q.stdout) if q.stdout.strip() else {"error": q.stderr[:200]}
    except Exception as e:
        return {"error": repr(e)}


def main():
    import dxcam
    import numpy as np

    gpu = gpu_info()
    try:
        import ctypes
        dwm = ctypes.windll.dwmapi
        dwm_flush_ok = hasattr(dwm, "DwmFlush")
    except Exception:
        dwm, dwm_flush_ok = None, False

    root = tk.Tk()
    root.title("T667 dwm probe")
    root.geometry("400x200+120+120")
    root.resizable(False, False)
    block = tk.Frame(root, bg="#336699", width=360, height=140)
    block.place(x=20, y=30)
    lbl = tk.Label(root, text="dwm probe", bg="#ffffff")
    lbl.place(x=20, y=180)
    root.update_idletasks(); root.deiconify()
    for _ in range(6):
        root.update(); time.sleep(0.03)

    x0, y0 = root.winfo_rootx(), root.winfo_rooty()
    w, h = root.winfo_width(), root.winfo_height()
    cam = dxcam.create(output_idx=0, processor_backend="numpy")

    def grab():
        for _ in range(10):
            root.update_idletasks(); root.update()
            f = cam.grab(region=(x0, y0, x0 + w, y0 + h), new_frame_only=True)
            if f is not None:
                return np.asarray(f)[:, :, :3]
            time.sleep(0.05)
        return None

    # ROI = the colour block in window coords (20,30,360,140); compare centre strip pixels
    RX0, RY0, RX1, RY1 = 40, 60, 360, 120

    def roi_diff(a, b):
        return int(np.abs(a[RY0:RY1, RX0:RX1].astype(int) - b[RY0:RY1, RX0:RX1].astype(int)).sum())

    def measure(tag, mutate, prep=None, post=None):
        """One rep: settle -> baseline grab -> mutate -> poll until ROI differs or timeout."""
        if prep:
            prep()
            time.sleep(0.15); root.update()
        base = grab()
        if base is None:
            return {"tag": tag, "error": "no baseline frame"}
        t0 = time.perf_counter()
        mutate()
        root.update()
        if post:
            post()
        lat = None
        while time.perf_counter() - t0 < POLL_S:
            fr = grab()
            if fr is not None and roi_diff(base, fr) > 5000:
                lat = round((time.perf_counter() - t0) * 1000.0, 1)
                break
            time.sleep(0.02)
        return {"tag": tag, "latency_ms": lat, "timed_out": lat is None}

    results = []
    order = ["plain", "topmost", "dwmflush"] * REPS
    # interleave deterministically: rotate starting scenario per rep
    seqs = []
    for r in range(REPS):
        rot = ["plain", "topmost", "dwmflush"][r % 3:]
        seqs.extend(rot + ["plain", "topmost", "dwmflush"][:3 - len(rot)] if len(rot) < 3 else rot)
    seqs = seqs[:REPS * 3]

    colours = ["#336699", "#993366", "#669933", "#996633", "#336699"]
    ci = [0]

    def mutate():
        ci[0] += 1
        block.configure(bg=colours[ci[0] % len(colours)])

    def prep_plain():
        root.wm_attributes("-topmost", 0)

    def prep_top():
        root.wm_attributes("-topmost", 1)

    for tag in seqs:
        prep = {"plain": prep_plain, "topmost": prep_top, "dwmflush": prep_plain}.get(tag)
        post = (lambda: dwm.DwmFlush()) if (tag == "dwmflush" and dwm_flush_ok) else None
        rec = measure(tag, mutate, prep=prep, post=post)
        rec["rep"] = results.count({})  # placeholder
        results.append(rec)
        print(tag, rec.get("latency_ms"), "TIMEOUT" if rec.get("timed_out") else "", flush=True)

    # summarise
    summ = {}
    for tag in ("plain", "topmost", "dwmflush"):
        lats = [r["latency_ms"] for r in results if r["tag"] == tag and r.get("latency_ms") is not None]
        tos = sum(1 for r in results if r["tag"] == tag and r.get("timed_out"))
        summ[tag] = {"n": len(lats), "timeouts": tos,
                     "min_ms": min(lats) if lats else None,
                     "median_ms": sorted(lats)[len(lats) // 2] if lats else None,
                     "max_ms": max(lats) if lats else None}

    report = {"schema": "agentview.dwm-quirk-probe.v1", "gpu": gpu,
              "dwm_flush_available": bool(dwm_flush_ok), "poll_timeout_s": POLL_S,
              "window": {"xywh": [x0, y0, w, h]}, "roi_window": [RX0, RY0, RX1, RY1],
              "results": results, "summary": summ}
    (OUT / "dwm_probe_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1),
                                             encoding="utf-8", newline="\n")
    print(json.dumps(summ, ensure_ascii=False))
    try:
        root.destroy()
    except Exception:
        pass


if __name__ == "__main__":
    main()
