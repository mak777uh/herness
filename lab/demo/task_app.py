#!/usr/bin/env python
"""AV demo target — realistic 'Backup Settings' agent-task window (own Tk, own pixels only).

A plain, believable settings panel: archive-name entry, three checkboxes, Start/Cancel
buttons, status bar, action log. Publishes lab/demo/task_app_state.json with the toplevel
rect + every named widget's screen rect + live Tk state (entry text, check vars, log lines)
so the agent CLI can aim real clicks/keystrokes and verify outcomes from fresh captures.

The smiley class cursor from the demo is applied to THIS window only.

Run: python -B lab/demo/task_app.py   (system python OK — pure tkinter)
"""
from __future__ import annotations

import json
import sys
import time
import tkinter as tk
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "task_app_state.json"
sys.path.insert(0, str(HERE))
try:
    from av_stage import make_smiley_cur, set_class_cursor  # reuse demo cursor helpers
except Exception:
    make_smiley_cur = set_class_cursor = None

BG = "#eceff4"
CARD = "#ffffff"
LINE = "#d4dbe8"
INK = "#1c2733"
SUB = "#6a7b90"
ACCENT = "#2f6df6"
GREEN = "#1f9d55"
RED = "#d64545"


def build(root: tk.Tk):
    root.title("Backup Settings — Acme Tools")
    root.geometry("470x360+120+100")
    root.resizable(False, False)
    root.configure(bg=BG)

    card = tk.Frame(root, bg=CARD, highlightbackground=LINE, highlightthickness=1)
    card.place(x=16, y=16, width=438, height=250)
    tk.Label(card, text="Backup Settings", bg=CARD, fg=INK,
             font=("Segoe UI", 14, "bold")).place(x=16, y=12)
    tk.Label(card, text="Configure the nightly archive job", bg=CARD, fg=SUB,
             font=("Segoe UI", 9)).place(x=16, y=38)

    tk.Label(card, text="Archive name", bg=CARD, fg=SUB,
             font=("Segoe UI", 9)).place(x=16, y=66)
    entry = tk.Entry(card, font=("Segoe UI", 11), bg="#fbfcfe", fg=INK, bd=1,
                     relief="solid", highlightthickness=1, highlightbackground=LINE,
                     highlightcolor=ACCENT)
    entry.place(x=16, y=86, width=250, height=28)
    entry.insert(0, "backup_2026")

    vars_ = {}
    log_lines = []

    def mk_check(y, text, default=False):
        v = tk.BooleanVar(value=default)
        cb = tk.Checkbutton(card, text=text, variable=v, bg=CARD, fg=INK,
                            activebackground=CARD, selectcolor="#ffffff",
                            font=("Segoe UI", 10), anchor="w")
        cb.place(x=16, y=y, width=250, height=26)
        vars_[text] = v
        return cb

    c1 = mk_check(126, "Compress archive (.zip)")
    c2 = mk_check(156, "Verify checksum (SHA-256)")
    c3 = mk_check(186, "Encrypt with password")

    status = tk.Label(card, text="Ready", bg=CARD, fg=SUB, font=("Segoe UI", 9), anchor="w")
    status.place(x=16, y=222, width=300)

    btn_start = tk.Button(card, text="Start Backup", bg=GREEN, fg="#ffffff",
                          activebackground="#177a41", activeforeground="#ffffff",
                          font=("Segoe UI", 10, "bold"), bd=0, width=12, height=1)
    btn_start.place(x=280, y=206, width=130, height=32)

    btn_cancel = tk.Button(card, text="Cancel", bg="#dfe5ee", fg=INK,
                           activebackground="#c9d2e0", activeforeground=INK,
                           font=("Segoe UI", 10, "bold"), bd=0, width=12, height=1)
    btn_cancel.place(x=280, y=246, width=130, height=32)

    # action log strip under the card
    logf = tk.Frame(root, bg=CARD, highlightbackground=LINE, highlightthickness=1)
    logf.place(x=16, y=276, width=438, height=68)
    tk.Label(logf, text="ACTIVITY", bg=CARD, fg=SUB,
             font=("Segoe UI", 8, "bold")).place(x=10, y=4)
    logw = tk.Text(logf, bg="#fbfcfe", fg=INK, font=("Consolas", 9), bd=0,
                   state="disabled", height=3, wrap="none",
                   highlightthickness=0)
    logw.place(x=10, y=22, width=418, height=42)

    def log(msg):
        log_lines.append(msg)
        logw.configure(state="normal")
        logw.insert("end", msg + "\n")
        logw.see("end")
        logw.configure(state="disabled")
        status.configure(text=msg[:38], fg=SUB)

    def on_start():
        name = entry.get().strip() or "backup"
        opts = [t for t, v in vars_.items() if v.get()]
        log(f"backup started: {name} [{' + '.join(opts) or 'no options'}]")
        btn_start.configure(state="disabled")
        root.after(2500, lambda: (btn_start.configure(state="normal"),
                                  log(f"backup finished: {name}.zip written")))

    def on_cancel():
        log("backup cancelled by user")

    btn_start.configure(command=on_start)
    btn_cancel.configure(command=on_cancel)

    widgets = {"entry": entry, "start": btn_start, "cancel": btn_cancel,
               "c_compress": c1, "c_checksum": c2, "c_encrypt": c3}
    return {"root": root, "widgets": widgets, "vars": vars_, "log": log, "status": status}


def publish(ctx):
    root = ctx["root"]
    w = ctx["widgets"]
    def rect(wid):
        return [wid.winfo_rootx(), wid.winfo_rooty(), wid.winfo_width(), wid.winfo_height()]
    state = {
        "ts": time.time(),
        "region": [root.winfo_rootx(), root.winfo_rooty(), root.winfo_width(), root.winfo_height()],
        "entry_text": w["entry"].get(),
        "checks": {t: bool(v.get()) for t, v in ctx["vars"].items()},
        "status": ctx["status"].cget("text"),
        "rects": {k: rect(v) for k, v in w.items()},
        "names": {"entry": "Archive name field", "start": "Start Backup button",
                  "cancel": "Cancel button", "c_compress": "Compress archive checkbox",
                  "c_checksum": "Verify checksum checkbox", "c_encrypt": "Encrypt checkbox"},
    }
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state), encoding="utf-8")
    tmp.replace(STATE)


def main():
    root = tk.Tk()
    ctx = build(root)
    root.update_idletasks(); root.deiconify(); root.lift()
    for _ in range(6):
        root.update(); time.sleep(0.03)

    if make_smiley_cur and set_class_cursor:
        cur = make_smiley_cur(HERE / "smiley.cur")
        hwnd = int(root.winfo_id())
        try:
            parent = __import__("ctypes").windll.user32.GetParent(__import__("ctypes").c_void_p(hwnd))
            target = int(parent) if parent else hwnd
        except Exception:
            target = hwnd
        set_class_cursor(target, HERE / "smiley.cur" if (HERE / "smiley.cur").exists()
                         else HERE / "smiley.ico")

    ctx["log"]("ready — waiting for agent")
    last = 0.0

    def poll():
        nonlocal last
        now = time.time()
        if now - last > 0.2:
            publish(ctx); last = now
        root.after(200, poll)
    poll()
    root.mainloop()


if __name__ == "__main__":
    main()
