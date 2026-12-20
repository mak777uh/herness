#!/usr/bin/env python
"""AV demo stage — clean live-control panel driven by a JSONL command file.

The AGENT (me) appends commands to lab/demo/stage_cmd.jsonl; this process polls it every
~40 ms and executes display commands. It also publishes lab/demo/stage_state.json with the
window geometry + button screen centres so the agent's click helper can aim real SendInput
clicks. The window gets a custom smiley-face class cursor (own window only — the user's
cursor elsewhere is untouched).

Commands (one JSON object per line):
  {"type":"title","text":...}          set headline
  {"type":"status","text":...,"color":...}
  {"type":"console","text":...,"color":"g|c|a|m"}   append console line
  {"type":"banner","text":...,"color":...}
  {"type":"progress","v":0..100}      animate bar toward v
  {"type":"pulse","target":"EXEC|SCAN|VERIFY|CLEAR"}  flash a button
  {"type":"type","text":...,"target":"title|console","ms":per-char-ms}  typewriter
  {"type":"clear_console"}
  {"type":"quit"}

Own window only; no foreign capture/click. Run: python -B lab/demo/av_stage.py
"""
from __future__ import annotations

import ctypes
import json
import sys
import time
import tkinter as tk
from pathlib import Path

HERE = Path(__file__).resolve().parent
CMD = HERE / "stage_cmd.jsonl"
STATE = HERE / "stage_state.json"
CUR = HERE / "smiley.cur"

BG = "#f4f6fb"
CARD = "#ffffff"
LINE = "#dbe3f0"
INK = "#17233b"
SUB = "#6b7a99"
ACCENT = "#2f6df6"
GREEN = "#1f9d55"
AMBER = "#d9820b"
RED = "#d64545"
COLORS = {"g": GREEN, "c": ACCENT, "a": AMBER, "m": "#a33fd6", "r": RED, "n": SUB}


def make_smiley_cur(path: Path):
    """Draw a 64x64 smiley .cur with PIL if possible; return path or None."""
    try:
        from PIL import Image, ImageDraw
        S = 64
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cx = cy = S // 2
        r = 26
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 210, 63, 255),
                  outline=(30, 30, 30, 255), width=3)
        for ex in (-9, 9):
            d.ellipse([cx + ex - 4, cy - 8, cx + ex + 4, cy], fill=(30, 30, 30, 255))
        d.arc([cx - 12, cy - 2, cx + 12, cy + 14], start=20, end=160,
              fill=(30, 30, 30, 255), width=4)
        # .cur = ICO container; hotspot centre
        try:
            im.save(path, format="CUR", hotspot=(cx, cy))
        except Exception:
            im.save(path.with_suffix(".ico"), format="ICO")
            return None
        return path
    except Exception:
        return None


def set_class_cursor(hwnd: int, cur_path: Path):
    """Set the custom cursor for our window class via GCLP_HCURSOR (-12)."""
    if sys.platform != "win32" or not cur_path.exists():
        return False
    try:
        u = ctypes.windll.user32
        IMAGE_CURSOR = 2
        LR_LOADFROMFILE = 0x10
        hcur = u.LoadImageW(None, str(cur_path), IMAGE_CURSOR, 0, 0,
                            LR_LOADFROMFILE | 0x00000040)  # +IMAGE_FLAGS_DEFAULTSIZE? keep simple
        if not hcur:
            hcur = u.LoadImageW(None, str(cur_path), IMAGE_CURSOR, 0, 0, LR_LOADFROMFILE)
        if not hcur:
            return False
        GCLP_HCURSOR = -12
        old = u.SetClassLongPtrW(hwnd, GCLP_HCURSOR, hcur)
        u.SetCursor(hcur)  # current if already over us
        return old != 0 or True
    except Exception:
        return False


def build(root: tk.Tk):
    root.title("Agent View — Live")
    root.geometry("720x430+80+80")
    root.resizable(False, False)
    root.configure(bg=BG)

    head = tk.Frame(root, bg=BG); head.place(x=0, y=0, width=720, height=64)
    tk.Frame(head, bg=ACCENT, width=6).pack(side="left", fill="y")
    title = tk.Label(head, text="AGENT VIEW", bg=BG, fg=INK,
                     font=("Segoe UI", 20, "bold"), anchor="w")
    title.place(x=18, y=10)
    status = tk.Label(head, text="READY", bg=BG, fg=SUB,
                      font=("Segoe UI", 10, "bold"), anchor="e")
    status.place(x=500, y=24, width=200)

    card = tk.Frame(root, bg=CARD, highlightbackground=LINE, highlightthickness=1)
    card.place(x=20, y=76, width=470, height=320)
    tk.Label(card, text="AGENT CONSOLE", bg=CARD, fg=SUB,
             font=("Segoe UI", 9, "bold")).place(x=14, y=8)
    cons = tk.Text(card, bg="#fbfcfe", fg=INK, font=("Consolas", 10), bd=0,
                   insertbackground=INK, state="disabled", wrap="none",
                   highlightthickness=0)
    cons.place(x=10, y=30, width=450, height=280)
    cons.tag_configure("g", foreground=GREEN)
    cons.tag_configure("c", foreground=ACCENT)
    cons.tag_configure("a", foreground=AMBER)
    cons.tag_configure("m", foreground="#a33fd6")
    cons.tag_configure("r", foreground=RED)
    cons.tag_configure("n", foreground=SUB)

    side = tk.Frame(root, bg=BG); side.place(x=505, y=76, width=195, height=320)

    prog_card = tk.Frame(side, bg=CARD, highlightbackground=LINE, highlightthickness=1)
    prog_card.place(x=0, y=0, width=195, height=64)
    tk.Label(prog_card, text="PROGRESS", bg=CARD, fg=SUB,
             font=("Segoe UI", 9, "bold")).place(x=12, y=8)
    prog_txt = tk.Label(prog_card, text="0%", bg=CARD, fg=INK,
                        font=("Segoe UI", 14, "bold"))
    prog_txt.place(x=150, y=8)
    prog_bg = tk.Canvas(prog_card, bg="#eef1f7", highlightthickness=0)
    prog_bg.place(x=12, y=34, width=171, height=14)

    btn_specs = [("EXEC", ACCENT), ("SCAN", GREEN), ("VERIFY", AMBER), ("CLEAR", RED)]
    btns = {}
    for i, (name, col) in enumerate(btn_specs):
        f = tk.Frame(side, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        f.place(x=0, y=76 + i * 62, width=195, height=52)
        b = tk.Button(f, text=name, bg=CARD, fg=col, activebackground="#eef1f7",
                      activeforeground=col, font=("Segoe UI", 12, "bold"), bd=0,
                      cursor="arrow")
        b.pack(fill="both", expand=True)
        btns[name] = {"w": b, "color": col, "frame": f, "hits": 0}

    banner = tk.Label(root, text="", bg=BG, fg=ACCENT,
                      font=("Segoe UI", 15, "bold"), anchor="w")
    banner.place(x=20, y=410, width=680)

    return {"root": root, "title": title, "status": status, "cons": cons,
            "prog_bg": prog_bg, "prog_txt": prog_txt, "btns": btns, "banner": banner,
            "typing": None}


def console_put(ui, line, color="n"):
    cons = ui["cons"]
    cons.configure(state="normal")
    cons.insert("end", line + "\n")
    cons.tag_add(color, "end-1c linestart", "end-2c")
    cons.see("end")
    cons.configure(state="disabled")


def set_progress(ui, v):
    v = max(0, min(100, int(v)))
    ui["prog_txt"].configure(text=f"{v}%")
    cv = ui["prog_bg"]
    cv.delete("all")
    cv.create_rectangle(0, 0, 171, 14, fill="#eef1f7", outline="")
    w = int(171 * v / 100)
    if w:
        cv.create_rectangle(0, 0, w, 14, fill=ACCENT, outline="")


def pulse(ui, name):
    info = ui["btns"].get(name)
    if not info:
        return
    info["hits"] += 1
    info["frame"].configure(highlightbackground=info["color"], highlightthickness=3)
    ui["root"].after(450, lambda: info["frame"].configure(highlightbackground=LINE, highlightthickness=1))


def start_typing(ui, text, target="title", ms=30):
    """Typewriter: append chars one per `ms` via after(). target 'title' rewrites headline
    progressively; 'console' streams chars as a live last line."""
    ui["typing"] = {"text": text, "i": 0, "target": target, "ms": ms, "color": "c"}
    ui["root"].after(ms, lambda: _type_tick(ui))


def _type_tick(ui):
    t = ui.get("typing")
    if not t or t["i"] >= len(t["text"]):
        ui["typing"] = None
        return
    ch = t["text"][t["i"]]
    if t["target"] == "title":
        ui["title"].configure(text=t["text"][: t["i"] + 1])
    else:
        cons = ui["cons"]
        cons.configure(state="normal")
        cons.insert("end", ch)
        cons.see("end")
        cons.configure(state="disabled")
    t["i"] += 1
    ui["root"].after(t["ms"], lambda: _type_tick(ui))


def publish_state(ui):
    root = ui["root"]
    btns = {}
    for name, info in ui["btns"].items():
        b = info["w"]
        btns[name] = {"cx": b.winfo_rootx() + b.winfo_width() // 2,
                      "cy": b.winfo_rooty() + b.winfo_height() // 2}
    state = {"ts": time.time(), "region": [root.winfo_rootx(), root.winfo_rooty(),
             root.winfo_width(), root.winfo_height()], "buttons": btns,
             "hits": {k: v["hits"] for k, v in ui["btns"].items()}}
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state), encoding="utf-8")
    tmp.replace(STATE)


def main():
    root = tk.Tk()
    ui = build(root)
    ui["root"] = root
    root.update_idletasks(); root.deiconify(); root.lift()
    for _ in range(6):
        root.update(); time.sleep(0.03)

    cur = make_smiley_cur(CUR)
    hwnd = int(root.winfo_id())
    top = hwnd
    try:
        parent = ctypes.windll.user32.GetParent(ctypes.c_void_p(hwnd))
        if parent:
            top = int(parent)
    except Exception:
        pass
    cur_ok = set_class_cursor(top if top else hwnd, CUR if cur else CUR.with_suffix(".ico"))

    CMD.write_text("", encoding="utf-8")  # fresh channel
    console_put(ui, "stage online — awaiting agent commands", "c")
    ui["status"].configure(text="LISTENING", fg=GREEN)
    publish_state(ui)
    pos = 0
    last_pub = 0.0

    def poll():
        nonlocal pos, last_pub
        try:
            if CMD.exists():
                data = CMD.read_text(encoding="utf-8", errors="replace")
                lines = data.splitlines()
                if len(lines) > pos:
                    for ln in lines[pos:]:
                        ln = ln.strip()
                        if not ln:
                            continue
                        try:
                            cmd = json.loads(ln)
                        except Exception:
                            continue
                        t = cmd.get("type")
                        if t == "title":
                            ui["title"].configure(text=cmd.get("text", ""))
                        elif t == "status":
                            ui["status"].configure(text=cmd.get("text", "READY"),
                                                   fg=COLORS.get(cmd.get("color", "n"), SUB))
                        elif t == "console":
                            console_put(ui, cmd.get("text", ""), cmd.get("color", "n"))
                        elif t == "banner":
                            ui["banner"].configure(text=cmd.get("text", ""),
                                                   fg=COLORS.get(cmd.get("color", "c"), ACCENT))
                        elif t == "progress":
                            set_progress(ui, cmd.get("v", 0))
                        elif t == "pulse":
                            pulse(ui, cmd.get("target", ""))
                        elif t == "type":
                            start_typing(ui, cmd.get("text", ""),
                                         cmd.get("target", "title"), int(cmd.get("ms", 30)))
                        elif t == "clear_console":
                            cons = ui["cons"]; cons.configure(state="normal"); cons.delete("1.0", "end")
                            cons.configure(state="disabled")
                        elif t == "quit":
                            publish_state(ui)
                            root.destroy()
                            return
                    pos = len(lines)
        except Exception:
            pass
        now = time.time()
        if now - last_pub > 0.25:
            publish_state(ui); last_pub = now
        root.after(40, poll)

    poll()
    root.mainloop()


if __name__ == "__main__":
    main()
