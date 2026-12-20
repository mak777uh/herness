#!/usr/bin/env python
"""Agent CLI for the AV demo — REAL tool actions, one per invocation (real-time loop).

Run with the T-624 dxcam venv python (needs dxcam+PIL+numpy; tesseract via portable path):

  agent.py state                      print task_app_state.json (widget rects, live Tk state)
  agent.py shot [tag]                 DXGI capture of app region -> PNG + Tesseract OCR text
  agent.py click NAME                 real visible click at widget centre (state json rects)
  agent.py type NAME "text"           click widget then SendInput unicode keystrokes (visible typing)
  agent.py press KEY                  send a key (ENTER/ESC/TAB) via VkKeyScan+SendInput
  agent.py check NAME                 ink-count read of a checkbox indicator -> ON/OFF/UNKNOWN
                                      (same luminance rule as tools/av_click_state, own fixture)

Everything is honest: shot OCR is real Tesseract on a real DXGI frame; clicks are real
SendInput at measured coords; check reads real pixels. No staged verdicts.
"""
import ctypes
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "task_app_state.json"
SHOTS = HERE / "shots"
TESS = Path(r"C:\Users\Admin\AppData\Local\Temp\dsh-t592-ocr\portable\tesseract.exe")
if not TESS.exists():
    import os
    TESS = Path(os.environ.get("TEMP", "")) / "dsh-t592-ocr" / "portable" / "tesseract.exe"

u32 = ctypes.windll.user32
VK = {"ENTER": 0x0D, "ESC": 0x1B, "TAB": 0x09, "BACKSPACE": 0x08,
      "END": 0x23, "HOME": 0x24, "DELETE": 0x2E, "A": 0x41}


def load_state():
    return json.loads(STATE.read_text(encoding="utf-8"))


def widget_xy(name):
    st = load_state()
    x, y, w, h = st["rects"][name]
    return x + w // 2, y + h // 2, st


def send_click(x, y):
    swapped = bool(u32.GetSystemMetrics(23))
    down, up = (0x0008, 0x0010) if swapped else (0x0002, 0x0004)

    class MI(ctypes.Structure):
        _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong),
                    ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                    ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

    class U(ctypes.Union):
        _fields_ = [("mi", MI)]

    class INP(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("union", U)]

    def send(flag):
        i = INP(0, U(mi=MI(0, 0, 0, flag, 0, None)))
        return int(u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INP)))

    u32.SetCursorPos(int(x), int(y))
    time.sleep(0.03)
    n1 = send(down); time.sleep(0.04); n2 = send(up)
    return {"x": x, "y": y, "down": n1, "up": n2}


UNICODE = 0x0004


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


def type_text(x, y, text, cps=28):
    """Click to focus then type via KEYEVENTF_UNICODE — real keystrokes, visible."""
    KI, U, INP = _kb()

    def key(ch):
        for flag in (UNICODE, UNICODE | 0x0002):  # down, up
            i = INP(1, U(ki=KI(0, ord(ch), flag, 0, None)))
            u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INP))
            time.sleep(0.008)

    def vk_key(vk, up=False):
        i = INP(1, U(ki=KI(vk, 0, 2 if up else 0, 0, None)))
        return int(u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INP)))

    send_click(x, y)
    time.sleep(0.15)
    # Ctrl+A — replace existing content so typing is a real edit, not an append
    vk_key(0x11); time.sleep(0.02); vk_key(0x41); time.sleep(0.02)
    vk_key(0x41, up=True); vk_key(0x11, up=True); time.sleep(0.05)

    delay = 1.0 / cps
    for ch in text:
        key(ch)
        time.sleep(delay)
    return {"typed": len(text), "cps": cps}


def press_key(name):
    vk = VK[name.upper()]
    # KEYEVENTF_KEYUP=2
    class KI(ctypes.Structure):
        _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort),
                    ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                    ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

    class U(ctypes.Union):
        _fields_ = [("ki", KI)]

    class INP(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("union", U)]

    def send(flag):
        i = INP(1, U(ki=KI(vk, 0, flag, 0, None)))
        return int(u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INP)))

    n1 = send(0); time.sleep(0.04); n2 = send(2)
    return {"key": name, "down": n1, "up": n2}


def grab_frame():
    import dxcam
    import numpy as np
    st = load_state()
    x, y, w, h = st["region"]
    cam = dxcam.create(output_idx=0, processor_backend="numpy")
    for _ in range(12):
        f = cam.grab(region=(x, y, x + w, y + h), new_frame_only=True)
        if f is not None:
            return np.asarray(f)[:, :, :3], st
        time.sleep(0.08)
    return None, st


def cmd_shot(tag="shot"):
    SHOTS.mkdir(exist_ok=True)
    rgb, st = grab_frame()
    if rgb is None:
        print(json.dumps({"error": "no frame"})); return
    from PIL import Image
    import subprocess, os
    p = SHOTS / f"{tag}.png"
    Image.fromarray(rgb).save(p)
    env = dict(os.environ, TESSDATA_PREFIX=str(TESS.parent / "tessdata"))
    t0 = time.perf_counter()
    q = subprocess.run([str(TESS), str(p), "stdout", "--psm", "6", "--dpi", "96",
                        "-l", "eng"], capture_output=True, encoding="utf8",
                       errors="replace", timeout=10, env=env)
    ms = round((time.perf_counter() - t0) * 1000, 1)
    print(json.dumps({"png": str(p), "ocr_ms": ms,
                      "text": q.stdout.strip(),
                      "tk": {"entry": st["entry_text"], "checks": st["checks"],
                             "status": st["status"]}}, ensure_ascii=False))


def cmd_check(name):
    """Ink-count state read on the checkbox indicator — same rule family as av_click_state."""
    rgb, st = grab_frame()
    if rgb is None:
        print(json.dumps({"error": "no frame"})); return
    x, y, w, h = st["rects"][name]
    # indicator = left ~18px of the checkbutton, vertically centred
    ix0, iy0 = x + 3, y + h // 2 - 7
    ix1, iy1 = x + 20, y + h // 2 + 7
    # frame coords are window-relative: rects are screen coords, region origin needed
    rx, ry = st["region"][0], st["region"][1]
    dark = 0; total = 0
    for yy in range(iy0 - ry, iy1 - ry):
        for xx in range(ix0 - rx, ix1 - rx):
            if 0 <= yy < rgb.shape[0] and 0 <= xx < rgb.shape[1]:
                r, g, b = int(rgb[yy, xx, 0]), int(rgb[yy, xx, 1]), int(rgb[yy, xx, 2])
                total += 1
                if (r + g + b) // 3 < 128:
                    dark += 1
    state = "ON" if dark >= 8 else ("OFF" if dark == 0 else "UNKNOWN")
    print(json.dumps({"widget": name, "ink_dark": dark, "samples": total,
                      "read": state, "tk_var": st["checks"].get(
                          {"c_compress": "Compress archive (.zip)",
                           "c_checksum": "Verify checksum (SHA-256)",
                           "c_encrypt": "Encrypt with password"}.get(name, ""))}))


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "state"
    if cmd == "state":
        print(json.dumps(load_state(), ensure_ascii=False, indent=1))
    elif cmd == "shot":
        cmd_shot(sys.argv[2] if len(sys.argv) > 2 else "shot")
    elif cmd == "click":
        x, y, _ = widget_xy(sys.argv[2])
        print(json.dumps(send_click(x, y)))
    elif cmd == "type":
        name, text = sys.argv[2], sys.argv[3]
        x, y, _ = widget_xy(name)
        print(json.dumps(type_text(x, y, text)))
    elif cmd == "press":
        print(json.dumps(press_key(sys.argv[2])))
    elif cmd == "check":
        cmd_check(sys.argv[2])
    else:
        print("unknown cmd", cmd)


if __name__ == "__main__":
    main()
