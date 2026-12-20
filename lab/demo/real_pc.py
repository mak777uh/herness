#!/usr/bin/env python
"""Real-desktop driver for the AV demo — works on ANY visible window, not just our fixture.

Run with the T-624 dxcam venv python:

  real_pc.py win "substring"        list top-level windows whose title matches (hwnd+rect)
  real_pc.py focus "substring"      SetForegroundWindow on the match
  real_pc.py clickat X Y            real visible SendInput click at screen coords
  real_pc.py type "text"            unicode keystrokes to the FOCUSED window (no click)
  real_pc.py press ENTER|ESC|TAB    named key to the focused window
  real_pc.py shot [tag]             full-screen DXGI capture -> PNG + Tesseract OCR
  real_pc.py typein "substr" "text" focus window, click its centre, then type

Honest mechanics only: EnumWindows/GetWindowRect for geometry, SetForegroundWindow for
focus, SetCursorPos+SendInput for input, dxcam+Tesseract for verification.
"""
import ctypes
import ctypes.wintypes
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHOTS = HERE / "shots"
TESS = Path(os.environ.get("TEMP", "")) / "dsh-t592-ocr" / "portable" / "tesseract.exe"

u32 = ctypes.windll.user32


def _wins():
    out = []
    WNDENUM = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def cb(hwnd, _):
        if not u32.IsWindowVisible(hwnd):
            return True
        n = u32.GetWindowTextLengthW(hwnd)
        if n == 0:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        u32.GetWindowTextW(hwnd, buf, n + 1)
        r = ctypes.wintypes.RECT()
        u32.GetWindowRect(hwnd, ctypes.byref(r))
        out.append({"hwnd": int(hwnd), "title": buf.value,
                    "rect": [r.left, r.top, r.right - r.left, r.bottom - r.top]})
        return True

    u32.EnumWindows(WNDENUM(cb), 0)
    return out


def find(substr):
    m = [w for w in _wins() if substr.lower() in w["title"].lower()]
    return m


HWND_TOP = 0
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_SHOWWINDOW = 0x0040


def force_focus(substr):
    """AttachThreadInput trick — reliably activates a window past the foreground lock."""
    m = find(substr)
    if not m:
        return {"error": "no match", "substr": substr}
    w = m[0]
    hwnd = w["hwnd"]
    cur = u32.GetForegroundWindow()
    cur_tid = u32.GetWindowThreadProcessId(cur, None)
    tgt_tid = u32.GetWindowThreadProcessId(hwnd, None)
    me = ctypes.windll.kernel32.GetCurrentThreadId()
    attached = False
    if cur_tid and tgt_tid and cur_tid != tgt_tid:
        attached = bool(u32.AttachThreadInput(me, cur_tid, True))
        u32.AttachThreadInput(me, tgt_tid, True)
    u32.ShowWindow(hwnd, 9)
    u32.SetForegroundWindow(hwnd)
    u32.BringWindowToTop(hwnd)
    if attached:
        u32.AttachThreadInput(me, tgt_tid, False)
        u32.AttachThreadInput(me, cur_tid, False)
    time.sleep(0.3)
    fg = u32.GetForegroundWindow()
    return {"requested": w["title"], "foreground_now": int(fg),
            "is_foreground": int(fg) == hwnd, "attached": attached}


def raise_win(substr):
    """Bring window to top of z-order via SetWindowPos (works where SetForegroundWindow is locked)."""
    m = find(substr)
    if not m:
        return {"error": "no match", "substr": substr}
    w = m[0]
    u32.ShowWindow(w["hwnd"], 9)
    ok = u32.SetWindowPos(w["hwnd"], HWND_TOP, 0, 0, 0, 0,
                          SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW)
    time.sleep(0.3)
    return {"raised": w["title"], "hwnd": w["hwnd"], "setwindowpos": bool(ok)}


def focus(substr):
    m = find(substr)
    if not m:
        return {"error": "no match", "substr": substr}
    w = m[0]
    u32.ShowWindow(w["hwnd"], 9)  # SW_RESTORE
    u32.SetForegroundWindow(w["hwnd"])
    time.sleep(0.25)
    return {"focused": w["title"], "hwnd": w["hwnd"], "rect": w["rect"]}


def _send_input_mouse(flag):
    class MI(ctypes.Structure):
        _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong),
                    ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                    ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

    class U(ctypes.Union):
        _fields_ = [("mi", MI)]

    class INP(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("union", U)]

    i = INP(0, U(mi=MI(0, 0, 0, flag, 0, None)))
    return int(u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INP)))


def clickat(x, y):
    swapped = bool(u32.GetSystemMetrics(23))
    down, up = (0x0008, 0x0010) if swapped else (0x0002, 0x0004)
    u32.SetCursorPos(int(x), int(y))
    time.sleep(0.03)
    n1 = _send_input_mouse(down)
    time.sleep(0.04)
    n2 = _send_input_mouse(up)
    return {"x": x, "y": y, "down": n1, "up": n2}


def _kb():
    class KI(ctypes.Structure):
        _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort),
                    ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                    ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

    class U(ctypes.Union):
        _fields_ = [("ki", KI),
                    ("_pad", ctypes.c_byte * 32)]  # INPUT union = 32B на x64

    class INP(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("union", U)]
    return KI, U, INP


def type_text(text, cps=30):
    KI, U, INP = _kb()
    UNICODE = 0x0004

    def key(ch):
        for flag in (UNICODE, UNICODE | 0x0002):
            i = INP(1, U(ki=KI(0, ord(ch), flag, 0, None)))
            u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INP))
            time.sleep(0.008)

    delay = 1.0 / cps
    for ch in text:
        key(ch)
        time.sleep(delay)
    return {"typed": len(text)}


VK = {"ENTER": 0x0D, "ESC": 0x1B, "TAB": 0x09, "BACKSPACE": 0x08,
      "DELETE": 0x2E, "UP": 0x26, "DOWN": 0x28, "LEFT": 0x25, "RIGHT": 0x27,
      "HOME": 0x24, "END": 0x23, "F5": 0x74}


def press_key(name):
    KI, U, INP = _kb()
    vk = VK[name.upper()]

    def send(flag):
        i = INP(1, U(ki=KI(vk, 0, flag, 0, None)))
        return int(u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INP)))

    n1 = send(0)
    time.sleep(0.04)
    n2 = send(2)
    return {"key": name, "down": n1, "up": n2}


def shot(tag="shot"):
    import dxcam
    import numpy as np
    from PIL import Image
    SHOTS.mkdir(exist_ok=True)
    cam = dxcam.create(output_idx=0, processor_backend="numpy")
    rgb = None
    for _ in range(12):
        f = cam.grab(new_frame_only=True)
        if f is not None:
            rgb = np.asarray(f)[:, :, :3]
            break
        time.sleep(0.08)
    if rgb is None:
        print(json.dumps({"error": "no frame"})); return
    p = SHOTS / f"{tag}.png"
    Image.fromarray(rgb).save(p)
    env = dict(os.environ, TESSDATA_PREFIX=str(TESS.parent / "tessdata"))
    t0 = time.perf_counter()
    q = subprocess.run([str(TESS), str(p), "stdout", "--psm", "3", "--dpi", "96",
                        "-l", "eng"], capture_output=True, encoding="utf8",
                       errors="replace", timeout=20, env=env)
    ms = round((time.perf_counter() - t0) * 1000, 1)
    print(json.dumps({"png": str(p), "ocr_ms": ms,
                      "text": q.stdout.strip()[:3000]}, ensure_ascii=False))


def locate(substr, win=None):
    """OCR-locate a word on screen (or inside a window's rect) -> screen coords of matches."""
    import dxcam
    import numpy as np
    from PIL import Image
    SHOTS.mkdir(exist_ok=True)
    region = None
    if win:
        if all(ch in "0123456789," for ch in win):  # explicit "x,y,w,h" physical px
            x, y, w, h = (int(v) for v in win.split(","))
            region = (x, y, x + w, y + h)
        else:
            m = find(win)
            if not m:
                return {"error": "no window match", "substr": win}
            r = m[0]["rect"]  # DPI-unaware coords — prefer explicit x,y,w,h
            region = (r[0], r[1], r[0] + r[2], r[1] + r[3])
    cam = dxcam.create(output_idx=0, processor_backend="numpy")
    full = None
    for _ in range(12):
        f = cam.grab(new_frame_only=True)  # full frame — region grabs proved unreliable
        if f is not None:
            full = np.asarray(f)[:, :, :3]
            break
        time.sleep(0.08)
    if full is None:
        return {"error": "no frame"}
    if region:
        l, t, rr, bb = region
        rgb = full[max(0, t):bb, max(0, l):rr]
    else:
        rgb = full
    p = SHOTS / "locate.png"
    Image.fromarray(rgb).save(p)
    env = dict(os.environ, TESSDATA_PREFIX=str(TESS.parent / "tessdata"))
    q = subprocess.run([str(TESS), str(p), "stdout", "--psm", "11",
                        "tsv"], capture_output=True, encoding="utf8",
                       errors="replace", timeout=20, env=env)
    ox = region[0] if region else 0
    oy = region[1] if region else 0
    hits = []
    for line in q.stdout.splitlines()[1:]:
        c = line.split("\t")
        if len(c) < 12 or c[11].strip() != substr.lower():
            continue
        try:
            l, t, w, h = int(c[6]), int(c[7]), int(c[8]), int(c[9])
        except ValueError:
            continue
        hits.append({"text": c[11], "conf": float(c[10]),
                     "cx": ox + l + w // 2, "cy": oy + t + h // 2})
    return {"matches": hits, "origin": [ox, oy]}


def typein(substr, text):
    m = find(substr)
    if not m:
        return {"error": "no match", "substr": substr}
    w = m[0]
    x = w["rect"][0] + w["rect"][2] // 2
    y = w["rect"][1] + min(120, w["rect"][3] // 3)
    u32.ShowWindow(w["hwnd"], 9)
    u32.SetForegroundWindow(w["hwnd"])
    time.sleep(0.3)
    r = clickat(x, y)
    time.sleep(0.2)
    r2 = type_text(text)
    return {"window": w["title"], "click": r, "typed": r2["typed"]}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "win"
    if cmd == "win":
        print(json.dumps(find(sys.argv[2]), ensure_ascii=False, indent=1))
    elif cmd == "raise":
        print(json.dumps(raise_win(sys.argv[2]), ensure_ascii=False))
    elif cmd == "forcefocus":
        print(json.dumps(force_focus(sys.argv[2]), ensure_ascii=False))
    elif cmd == "focus":
        print(json.dumps(focus(sys.argv[2]), ensure_ascii=False))
    elif cmd == "clickat":
        print(json.dumps(clickat(int(sys.argv[2]), int(sys.argv[3]))))
    elif cmd == "type":
        print(json.dumps(type_text(sys.argv[2])))
    elif cmd == "press":
        print(json.dumps(press_key(sys.argv[2])))
    elif cmd == "shot":
        shot(sys.argv[2] if len(sys.argv) > 2 else "shot")
    elif cmd == "locate":
        print(json.dumps(locate(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None),
                         ensure_ascii=False))
    elif cmd == "typein":
        print(json.dumps(typein(sys.argv[2], sys.argv[3]), ensure_ascii=False))
    else:
        print("unknown cmd", cmd)


if __name__ == "__main__":
    main()
