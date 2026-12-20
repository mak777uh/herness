#!/usr/bin/env python
"""Paint-демо: агент рисует на видимом Paint синтетическим mouse-input.

Сценарий: фокус Paint -> мышь рисует смайлик (круг + глаза + улыбка)
относительными mouse_event MOVE при зажатой кнопке. Проверка —
скриншот области канваса до/после (ink diff).

Swap-button aware: флаг кнопки выбирается по GetSystemMetrics(23).

Запуск: python -B paint_draw.py [--dry]   (--dry — только замеры, без рисования)
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import json
import math
import subprocess
import sys
import time
from pathlib import Path

u32 = ctypes.windll.user32
SHOTS = Path(__file__).resolve().parent / "shots"

MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_ABSOLUTE = 0x8000


def _mi():
    class MI(ctypes.Structure):
        _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long),
                    ("mouseData", ctypes.c_ulong), ("dwFlags", ctypes.c_ulong),
                    ("time", ctypes.c_ulong),
                    ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]
    class U(ctypes.Union):
        _fields_ = [("mi", MI), ("_pad", ctypes.c_byte * 24)]
    class INP(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("union", U)]
    return MI, U, INP


MI, U, INP = _mi()


def _send(flags, dx=0, dy=0):
    i = INP(0, U(mi=MI(dx, dy, 0, flags, 0, None)))
    return int(u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INP)))


def _button_flags():
    """Какие флаги = 'primary click' при текущем swap."""
    swapped = bool(u32.GetSystemMetrics(23))
    return (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP) if swapped \
        else (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP)


def find_paint():
    res = []
    CB = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def cb(h, _):
        if not u32.IsWindowVisible(h):
            return True
        n = u32.GetWindowTextLengthW(h)
        b = ctypes.create_unicode_buffer(n + 1)
        u32.GetWindowTextW(h, b, n + 1)
        if "paint" in b.value.lower() or "кисть" in b.value.lower():
            r = wt.RECT()
            u32.GetWindowRect(h, ctypes.byref(r))
            res.append({"hwnd": int(h), "name": b.value,
                        "rect": [r.left, r.top, r.right, r.bottom]})
        return True
    u32.EnumWindows(CB(cb), 0)
    return res[0] if res else None


def grab(region=None):
    """DXGI-кадр -> numpy RGB."""
    import dxcam
    import numpy as np
    cam = dxcam.create(output_idx=0, processor_backend="numpy")
    for _ in range(15):
        f = cam.grab(region=region, new_frame_only=True)
        if f is not None:
            return np.asarray(f)[:, :, :3]
        time.sleep(0.08)
    return None


def ink_count(rgb):
    """Тёмные пиксели (карандаш чёрный по белому канвасу)."""
    import numpy as np
    g = rgb.mean(axis=2)
    return int((g < 100).sum())


def stroke(points, down_flag, up_flag, step_delay=0.012):
    """Пройти полилинию points=[(x,y)...] с зажатой кнопкой."""
    u32.SetCursorPos(int(points[0][0]), int(points[0][1]))
    time.sleep(0.05)
    _send(down_flag)
    time.sleep(0.06)
    px, py = points[0]
    sent = 0
    for x, y in points[1:]:
        dx, dy = int(round(x - px)), int(round(y - py))
        if dx or dy:
            _send(MOUSEEVENTF_MOVE, dx, dy)
            sent += 1
            time.sleep(step_delay)
        px, py = x, y
    time.sleep(0.05)
    _send(up_flag)
    return sent


def arc(cx, cy, rx, ry, a0, a1, n=48):
    return [(cx + rx * math.cos(math.radians(a)),
             cy + ry * math.sin(math.radians(a)))
            for a in [a0 + (a1 - a0) * i / (n - 1) for i in range(n)]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    w = find_paint()
    if not w:
        print(json.dumps({"verdict": "UNKNOWN", "error": "paint window not found"}))
        return 2
    print("paint:", w["name"], w["rect"])
    hwnd = w["hwnd"]

    # канвас: область внутри окна без ленты — берём центральную часть
    x0, y0, x1, y1 = w["rect"]
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2 + 40
    R = min(x1 - x0, y1 - y0) // 4

    # фокус
    u32.SetForegroundWindow(hwnd)
    u32.SetActiveWindow(hwnd)
    time.sleep(0.4)

    down, up = _button_flags()
    print("button flags:", hex(down), hex(up))

    # baseline ink в области рисунка
    region = (cx - R - 20, cy - R - 20, cx + R + 20, cy + R + 20)
    before = grab(region)
    ink0 = ink_count(before) if before is not None else -1

    if a.dry:
        print(json.dumps({"dry": True, "region": region, "ink0": ink0}))
        return 0

    # клик по канвасу — выбрать инструмент/фокус (default pencil)
    _send(down); time.sleep(0.05); _send(up)
    time.sleep(0.3)

    t0 = time.perf_counter()
    moves = 0
    # голова: окружность
    moves += stroke(arc(cx, cy - R * 0.6, R, R, 0, 360), down, up)
    # глаза: два коротких штриха-креста? проще — закрашенные точки: маленькие кружки
    for ex in (-R * 0.38, R * 0.38):
        moves += stroke(arc(cx + ex, cy - R * 0.75, 12, 12, 0, 360, n=16),
                        down, up, step_delay=0.006)
    # улыбка: дуга от 200° до 340°
    moves += stroke(arc(cx, cy - R * 0.35, R * 0.55, R * 0.4, 200, 340, n=40),
                    down, up)
    draw_ms = round((time.perf_counter() - t0) * 1000, 1)

    time.sleep(0.5)
    after = grab(region)
    ink1 = ink_count(after) if after is not None else -1
    delta = ink1 - ink0 if ink0 >= 0 and ink1 >= 0 else None

    verdict = "PASS" if delta is not None and delta > 200 else "UNKNOWN"
    out = {"verdict": verdict, "draw_ms": draw_ms, "moves": moves,
           "region": region, "ink_before": ink0, "ink_after": ink1,
           "ink_delta": delta, "window": w["name"]}
    dest = Path(__file__).with_name("paint_draw_result.json")
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
