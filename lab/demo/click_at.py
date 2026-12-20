#!/usr/bin/env python
"""AV demo click helper v2 — REAL visible click with a visible cursor GLIDE.

Reads stage_state.json, smoothly moves the cursor from its current position to the target
over ~GLIDE_MS (SetCursorPos steps — the cursor visibly travels across the screen), dwells,
then sends a real SendInput click. The stage window shows a smiley class cursor, so the
descent onto the button is visible in the recording.

  python -B lab/demo/click_at.py EXEC|SCAN|VERIFY|CLEAR   # named button
  python -B lab/demo/click_at.py X Y                      # raw screen coords
  python -B lab/demo/click_at.py --state                  # print state
  python -B lab/demo/click_at.py --glide EXEC            # glide only, no click (preview)
"""
import ctypes
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "stage_state.json"

u32 = ctypes.windll.user32
GLIDE_MS = 420
STEP_MS = 12


def _cursor_pos():
    p = (ctypes.c_long * 2)()
    u32.GetCursorPos(ctypes.byref(p))
    return int(p[0]), int(p[1])


def glide_to(x, y, ms=GLIDE_MS):
    """Smoothly move the visible cursor to (x,y) with an ease-in-out curve."""
    x0, y0 = _cursor_pos()
    dist = math.hypot(x - x0, y - y0)
    if dist < 3:
        return
    n = max(2, int(ms / STEP_MS))
    for i in range(1, n + 1):
        t = i / n
        e = t * t * (3 - 2 * t)  # smoothstep
        u32.SetCursorPos(int(x0 + (x - x0) * e), int(y0 + (y - y0) * e))
        time.sleep(STEP_MS / 1000.0)


def real_click(x, y):
    swapped = bool(u32.GetSystemMetrics(23))
    down, up = (0x0008, 0x0010) if swapped else (0x0002, 0x0004)

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong),
                    ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                    ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

    class U(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT)]

    class INP(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("union", U)]

    def send(flag):
        mi = MOUSEINPUT(0, 0, 0, flag, 0, None)
        i = INP(0, U(mi=mi))
        return int(u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INP)))

    n1 = send(down); time.sleep(0.045); n2 = send(up)
    return n1, n2, swapped


def main():
    args = sys.argv[1:]
    if not args or args[0] == "--state":
        print(STATE.read_text(encoding="utf-8") if STATE.exists() else "NO STATE")
        return
    glide_only = "--glide" in args
    args = [a for a in args if a != "--glide"]
    if args[0] in ("EXEC", "SCAN", "VERIFY", "CLEAR"):
        st = json.loads(STATE.read_text(encoding="utf-8"))
        b = st["buttons"][args[0]]
        x, y = int(b["cx"]), int(b["cy"])
    else:
        x, y = int(args[0]), int(args[1])
    glide_to(x, y)
    if glide_only:
        print(json.dumps({"glided_to": [x, y]}))
        return
    time.sleep(0.08)  # dwell so the smiley cursor settles on target
    n1, n2, swapped = real_click(x, y)
    print(json.dumps({"clicked": [x, y], "down": n1, "up": n2, "swapped": swapped}))


if __name__ == "__main__":
    main()
