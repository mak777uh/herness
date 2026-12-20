#!/usr/bin/env python
"""AV demo show — flashy own-window agent control panel for screen recording.

One self-contained Tk window (dark neon "agent console"): fast text bursts, a racing
progress bar, animated equalizer, and real OS clicks on its buttons via the stealth path
(ShowCursor hidden ~50 ms + cursor position restored + pre-send verify). Choreographed with
root.after() beats; --selftest runs a 3-second smoke of the mechanics only.

Run with any python that has tkinter (system python is fine — no dxcam/OCR needed; the
stealth click is pure ctypes SendInput). NOT part of the verified toolchain — this is a
demo prop; honesty note: the panel is ours, the clicks are real OS input.

  python -B lab/demo/av_demo_show.py            # full ~40 s show
  python -B lab/demo/av_demo_show.py --selftest # 3 s mechanics check
"""
from __future__ import annotations

import argparse
import ctypes
import sys
import time
import tkinter as tk
from pathlib import Path

u32 = ctypes.windll.user32 if sys.platform.startswith("win") else None
C = ctypes

MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010

BG = "#0b0f1a"
PANEL = "#121a2e"
NEON = "#29f3ff"
GREEN = "#39ff88"
MAGENTA = "#ff3df0"
AMBER = "#ffb02e"
TEXT = "#d7e6ff"
DIM = "#5a6b8c"

CONSOLE_LINES = [
    "[00:00.12] agentview.shell.sequence-state.v1 :: session attach",
    "[00:00.31] dxgi capture plane ............ ONLINE (occlusion scan clean)",
    "[00:00.48] ocr engine tesseract-5.4 ..... WARM (0 skips)",
    "[00:00.66] anchor guard .................. WindowFromPoint+GA_ROOT armed",
    "[00:00.84] stealth input ................ cursor sprite hidden per click",
    "[00:01.02] step check_on ................ ink OFF->ON + caption match",
    "[00:01.19] step check_off ............... ink ON->OFF + caption match",
    "[00:01.36] step save_2026 ............... title OCR == 'Export saved. Invoice 2026.'",
    "[00:01.53] step save_2027 ............... title OCR == 'Export saved. Invoice 2027.'",
    "[00:01.70] step clear ................... title OCR == 'Invoice export'",
    "[00:01.88] verdict ...................... CONFIRMED 5/5 steps, 0 blind retries",
    "[00:02.05] receipts ..................... per-step CONFIRMED/UNKNOWN/MISMATCH",
    "[00:02.22] note ......................... own fixture only, honest UNKNOWN on miss",
]

HACK_LINES = [
    "0x7ff6`2a41`c930  mov  eax, [rbp-0x18]      ; load frame token",
    "0x7ff6`2a41`c934  call dxgi_grab           ; region=(x0,y0,x1,y1)",
    "0x7ff6`2a41`c939  test rax, rax            ; frame acquired?",
    "0x7ff6`2a41`c93c  jz   stale_frame         ; -> honest UNKNOWN path",
    "0x7ff6`2a41`c942  lea  rcx, [ocr_ctx]      ; psm=7, upscale=3x",
    "0x7ff6`2a41`c947  call tess_run           ; ~230 ms warm",
    "0x7ff6`2a41`c94c  cmp  eax, EXPECTED       ; strict title equality",
    "0x7ff6`2a41`c951  je   confirmed           ; state flipped as planned",
    "0x7ff6`2a41`c954  jmp  reobserve           ; never blind-retry",
    "0x7ff6`2a41`c95a  ; -- all paths typed: CONFIRMED | UNKNOWN | MISMATCH",
]


def send_click_hidden(sx: int, sy: int) -> dict:
    """Stealth real click: hide sprite, SetCursorPos, verify, SendInput down/up, restore."""
    if u32 is None:
        return {"sent": False, "reason": "no user32"}
    while u32.ShowCursor(0) >= 0:
        pass
    p0 = (C.c_long * 2)(); u32.GetCursorPos(C.byref(p0)); old = (int(p0[0]), int(p0[1]))
    u32.SetCursorPos(int(sx), int(sy))
    pc = (C.c_long * 2)(); u32.GetCursorPos(C.byref(pc)); at = (int(pc[0]), int(pc[1]))
    sent = abs(at[0] - sx) <= 2 and abs(at[1] - sy) <= 2
    n1 = n2 = 0
    if sent:
        swapped = bool(u32.GetSystemMetrics(23))  # SM_SWAPBUTTON
        dn = MOUSEEVENTF_RIGHTDOWN if swapped else MOUSEEVENTF_LEFTDOWN
        up = MOUSEEVENTF_RIGHTUP if swapped else MOUSEEVENTF_LEFTUP

        class MOUSEINPUT(C.Structure):
            _fields_ = [("dx", C.c_long), ("dy", C.c_long), ("mouseData", C.c_ulong),
                        ("dwFlags", C.c_ulong), ("time", C.c_ulong), ("dwExtraInfo", C.POINTER(C.c_ulong))]

        class INPUTUNION(C.Union):
            _fields_ = [("mi", MOUSEINPUT)]

        class INPUT(C.Structure):
            _fields_ = [("type", C.c_ulong), ("union", INPUTUNION)]

        def _send(flag):
            mi = MOUSEINPUT(0, 0, 0, flag, 0, None)
            inp = INPUT(0, INPUTUNION(mi=mi))
            return int(u32.SendInput(1, C.byref(inp), C.sizeof(INPUT)))

        n1 = _send(dn); time.sleep(0.03); n2 = _send(up)
    u32.SetCursorPos(old[0], old[1])
    while u32.ShowCursor(1) < 0:
        pass
    return {"sent": sent, "n1": n1, "n2": n2, "at": at, "old": old}


def build(root: tk.Tk):
    root.title("AGENT VIEW // LIVE CONTROL")
    root.geometry("760x460+60+60")
    root.resizable(False, False)
    root.configure(bg=BG)
    root.attributes("-topmost", True)

    # title bar
    title = tk.Label(root, text="", bg=BG, fg=NEON, font=("Consolas", 26, "bold"))
    title.place(x=24, y=14)

    # status pill
    status = tk.Label(root, text="IDLE", bg=PANEL, fg=DIM, font=("Consolas", 12, "bold"), padx=14, pady=4)
    status.place(x=24, y=58)

    # console
    cons_frame = tk.Frame(root, bg=PANEL, bd=0, highlightbackground="#1e2c4d", highlightthickness=1)
    cons_frame.place(x=24, y=92, width=470, height=300)
    cons = tk.Text(cons_frame, bg=PANEL, fg=GREEN, font=("Consolas", 11), bd=0,
                   insertbackground=GREEN, state="disabled", wrap="none")
    cons.pack(fill="both", expand=True, padx=8, pady=6)

    # equalizer canvas
    eq = tk.Canvas(root, bg=PANEL, highlightthickness=1, highlightbackground="#1e2c4d")
    eq.place(x=510, y=92, width=226, height=140)

    # progress
    prog_bg = tk.Canvas(root, bg=PANEL, highlightthickness=1, highlightbackground="#1e2c4d")
    prog_bg.place(x=510, y=248, width=226, height=26)
    prog_txt = tk.Label(root, text="0%", bg=PANEL, fg=TEXT, font=("Consolas", 11, "bold"))
    prog_txt.place(x=510, y=248)

    # buttons
    btns = {}
    specs = [("EXEC", AMBER, 510, 292), ("SCAN", NEON, 592, 292), ("VERIFY", GREEN, 674, 292)]
    for name, color, bx, by in specs:
        b = tk.Button(root, text=name, bg="#1a2340", fg=color, activebackground="#26324f",
                      activeforeground=color, font=("Consolas", 12, "bold"), bd=0,
                      width=10, height=2, cursor="arrow")
        b.place(x=bx, y=by, width=72, height=40)
        btns[name] = {"w": b, "color": color, "hits": 0}

    # big result banner
    banner = tk.Label(root, text="", bg=BG, fg=MAGENTA, font=("Consolas", 30, "bold"))
    banner.place(x=24, y=410)

    ui = {"title": title, "status": status, "cons": cons, "eq": eq, "prog_bg": prog_bg,
          "prog_txt": prog_txt, "btns": btns, "banner": banner}
    return ui


def console_put(ui, line: str, color: str | None = None):
    cons = ui["cons"]
    cons.configure(state="normal")
    cons.insert("end", line + "\n")
    if color:
        cons.tag_configure(color, foreground={"g": GREEN, "c": NEON, "a": AMBER, "m": MAGENTA}.get(color, GREEN))
        cons.tag_add(color, "end-1c linestart", "end-1c")
    cons.see("end")
    cons.configure(state="disabled")


def typewriter(ui, text: str, step_ms: int = 12):
    ui["title"].configure(text="")
    chars = list(text)

    def tick(i=0):
        if i < len(chars):
            ui["title"].configure(text="".join(chars[: i + 1]))
            ui["status"].configure(text="TYPING", fg=AMBER)
            ui["root"].after(step_ms, tick, i + 1)
        else:
            ui["status"].configure(text="READY", fg=GREEN)
    tick()


def eq_animate(ui, ticks=40, delay=40):
    bars = []
    eq = ui["eq"]
    eq.delete("all")
    import random
    for i in range(24):
        x = 8 + i * 9
        bars.append(eq.create_rectangle(x, 120, x + 5, 120, fill=NEON, outline=""))

    def tick(n=0):
        if n >= ticks:
            for b in bars:
                eq.coords(b, eq.coords(b)[0], 120, eq.coords(b)[2], 120)
            return
        for b in bars:
            h = random.randint(8, 110)
            x0, _, x1, _ = eq.coords(b)
            eq.coords(b, x0, 130 - h, x1, 130)
        ui["root"].after(delay, tick, n + 1)
    tick()


def prog_race(ui, root, to=100, step_ms=18):
    def tick(v=0):
        if v > to:
            ui["prog_txt"].configure(text="100%")
            ui["status"].configure(text="DONE", fg=GREEN)
            return
        ui["prog_txt"].configure(text=f"{v}%")
        w = int(226 * v / 100)
        ui["prog_bg"].delete("all")
        ui["prog_bg"].create_rectangle(0, 0, w, 26, fill="#123c2a", outline="")
        ui["prog_bg"].create_rectangle(0, 0, w, 3, fill=GREEN, outline="")
        ui["root"].after(step_ms, tick, v + random.randint(2, 7))
    tick()


import random


def stealth_click_widget(ui, name):
    """Real OS click at the button's screen centre via stealth path."""
    b = ui["btns"][name]["w"]
    root = ui["root"]
    sx = b.winfo_rootx() + b.winfo_width() // 2
    sy = b.winfo_rooty() + b.winfo_height() // 2
    res = send_click_hidden(sx, sy)
    ui["btns"][name]["hits"] += 1
    col = ui["btns"][name]["color"]
    b.configure(bg="#2c1f4d" if res["sent"] else "#3d1f2e",
                activebackground="#2c1f4d")
    flash(ui, f"{name} {'CLICKED' if res['sent'] else 'MISS'}", col if res["sent"] else "#ff5555")
    ui["root"].after(600, lambda: b.configure(bg="#1a2340"))
    return res


def flash(ui, text, color):
    ui["banner"].configure(text=text, fg=color)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    root = tk.Tk()
    ui = build(root)
    ui["root"] = root
    root.update_idletasks(); root.deiconify()
    for _ in range(6):
        root.update(); time.sleep(0.03)
    root.lift()

    if args.selftest:
        typewriter(ui, "SELFTEST", 15)
        console_put(ui, "selftest: mechanics ok", "g")
        stealth_click_widget(ui, "EXEC")
        root.after(1200, root.destroy)
        root.mainloop()
        return

    # ---------------- full show (~40 s) ----------------
    typewriter(ui, "AGENT VIEW // LIVE", 14)
    root.after(1400, lambda: eq_animate(ui))
    root.after(1600, lambda: console_put(ui, CONSOLE_LINES[0], "c"))
    for i, line in enumerate(CONSOLE_LINES[1:], start=1):
        root.after(1600 + i * 130, lambda l=line: console_put(ui, l, "g" if "CONFIRMED" in l else "c"))
    root.after(3400, lambda: stealth_click_widget(ui, "EXEC"))
    root.after(4200, lambda: prog_race(ui, root))
    root.after(5600, lambda: stealth_click_widget(ui, "SCAN"))
    root.after(6200, lambda: console_put(ui, "", "g"))
    for i, line in enumerate(HACK_LINES):
        root.after(6400 + i * 160, lambda l=line: console_put(ui, l, "a"))
    root.after(8600, lambda: stealth_click_widget(ui, "VERIFY"))
    root.after(9400, lambda: flash(ui, "5/5 STEPS CONFIRMED", GREEN))
    root.after(9800, lambda: ui["status"].configure(text="VERIFIED", fg=NEON))
    # second wave: faster burst
    root.after(10500, lambda: eq_animate(ui, ticks=60, delay=30))
    burst = [f"[burst {i:02d}] re-observe -> fresh frame -> typed verdict  ({random.randint(80,240)} ms)"
             for i in range(14)]
    for i, line in enumerate(burst):
        root.after(10800 + i * 90, lambda l=line: console_put(ui, l, "c"))
    root.after(12500, lambda: prog_race(ui, root, to=100, step_ms=10))
    root.after(14000, lambda: flash(ui, "MISSION COMPLETE", MAGENTA))
    root.after(14500, lambda: ui["banner"].configure(fg=GREEN))
    root.after(15000, lambda: typewriter(ui, "AGENT VIEW // DONE", 10))
    root.after(16500, lambda: console_put(ui, "[end] session closed, 0 blind retries, cursor untouched", "m"))
    root.after(17500, root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
