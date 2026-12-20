#!/usr/bin/env python
"""Paint: портрет Дарио Амодеи из фото -> гравюрная штриховка.

Фото (Wikimedia, CC-BY) -> grayscale -> blur -> сетка ячеек ->
штрихи: число и плотность штрихов в ячейке ~ градации серого.
Рисуем одним зажатым кнопкой "гребешком": SetCursorPos телепортирует
курсор без линии, MOVE-события рисуют короткие штрихи — тысячи
сегментов за секунды.

Запуск: python -B paint_portrait.py [--cell 5] [--x 0.05] [--y 0.12]
"""
import argparse
import ctypes
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import paint_draw as pd  # noqa: E402
import agent  # noqa: E402
import av_perception  # noqa: E402
from PIL import Image, ImageFilter, ImageOps  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
PHOTO = HERE / "ref_dario.jpg"
STATE = HERE / "paint_portrait_state.json"
HWND = 4785930
MOUSEEVENTF_MOVE = 0x0001


def find_paint_hwnd():
    res = []
    u32 = ctypes.windll.user32
    WCB = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def cb(h, _):
        if u32.IsWindowVisible(h):
            n = u32.GetWindowTextLengthW(h)
            b = ctypes.create_unicode_buffer(n + 1)
            u32.GetWindowTextW(h, b, n + 1)
            if "paint" in b.value.lower():
                res.append(int(h))
        return True
    u32.EnumWindows(WCB(cb), 0)
    return res[-1] if res else None


def get_canvas(hwnd):
    for it in av_perception.subtree(hwnd, max_elems=900):
        if it["ct"] == "Group" and "холст" in (it.get("name") or ""):
            return it["rect"]
    return None


def set_color(name):
    for it in av_perception.subtree(HWND, max_elems=2000):
        if it["ct"] == "ListItem" and it.get("name") == name:
            r = it["rect"]
            agent.send_click((r[0] + r[2]) // 2, (r[1] + r[3]) // 2)
            time.sleep(0.3)
            return True
    return False


def set_topmost(hwnd, on=True):
    """Paint поверх всех окон — иначе Devin/другие окна перекрывают
    канвас и штрихи уходят в чужое окно (именно это было причиной
    'пустой картинки': FG был Devin, не Paint)."""
    u32 = ctypes.windll.user32
    u32.SetWindowPos(hwnd, -1 if on else -2, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)


def ctrl_n():
    KI = ctypes.c_ushort

    class KI_(ctypes.Structure):
        _fields_ = [("wVk", KI), ("wScan", KI), ("dwFlags", ctypes.c_ulong),
                    ("time", ctypes.c_ulong),
                    ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

    class U(ctypes.Union):
        _fields_ = [("ki", KI_)]

    class INP(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("union", U)]

    u32 = ctypes.windll.user32
    for vk, up in ((0x11, False), (0x4E, False), (0x4E, True), (0x11, True)):
        i = INP(1, U(ki=KI_(vk, 0, 2 if up else 0, 0, None)))
        u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INP))
        time.sleep(0.05)


def darkness_grid(path, out_w, out_h):
    """Фото -> сетка darkness [0..1] размером out_w x out_h."""
    im = Image.open(path).convert("L")
    im = im.resize((out_w, out_h), Image.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    im = ImageOps.autocontrast(im, cutoff=1)
    a = np.asarray(im, dtype=np.float32) / 255.0
    return 1.0 - a  # 0=белый, 1=чёрный


def build_segments(grid, x0, y0, cw, ch, cell):
    """Сетка -> список штрихов [(x0,y0,x1,y1), ...] в экранных координатах.

    Штрих внутри ячейки под углом ~45°, длина ~1.4*cell; число штрихов
    по darkness: >=0.2 ->1, >=0.45 ->2, >=0.68 ->3; >=0.85 -> +перекрестный.
    """
    H, W = grid.shape
    segs = []
    rng = np.random.default_rng(7)
    for j in range(H):
        for i in range(W):
            d = float(grid[j, i])
            if d < 0.16:
                continue
            cx = x0 + (i + 0.5) * cw / W
            cy = y0 + (j + 0.5) * ch / H
            n = 1 + (d > 0.45) + (d > 0.68)
            if d > 0.85:
                n += 1
            cs = min(cw / W, ch / H)
            ln = cs * 1.35
            for s in range(n):
                ang = math.radians(45 + rng.uniform(-18, 18) + (90 if s == n - 1 and d > 0.85 else 0))
                # позиция штриха внутри ячейки — смещение по сетке для равномерности
                ox = ((i * 7 + s * 13) % 5 - 2) * cs * 0.12
                oy = ((j * 5 + s * 11) % 5 - 2) * cs * 0.12
                mx, my = cx + ox, cy + oy
                segs.append((mx - ln / 2 * math.cos(ang), my - ln / 2 * math.sin(ang),
                             mx + ln / 2 * math.cos(ang), my + ln / 2 * math.sin(ang)))
    return segs


def engrave(segs, down, up, speed=0.003):
    """Все штрихи одним нажатием: телепорт + MOVE.

    ВАЖНО: speed >= ~0.003 — при 0.0012 Paint/очередь ввода теряет
    MOVE-события (замерено: delta 79px против ~2000px на 50 штрихах).
    """
    u32 = ctypes.windll.user32
    t0 = time.perf_counter()
    u32.SetCursorPos(int(segs[0][0]), int(segs[0][1]))
    time.sleep(0.05)
    pd._send(down)
    time.sleep(0.08)
    sent = 0
    for (x0, y0, x1, y1) in segs:
        u32.SetCursorPos(int(x0), int(y0))
        dx, dy = int(round(x1 - x0)), int(round(y1 - y0))
        if dx or dy:
            pd._send(MOUSEEVENTF_MOVE, dx, dy)
            sent += 1
        time.sleep(speed)
    time.sleep(0.05)
    pd._send(up)
    return {"moves": sent, "ms": round((time.perf_counter() - t0) * 1000, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cell", type=float, default=5.0)
    ap.add_argument("--fx", type=float, default=0.04, help="левый край портрета (доля)")
    ap.add_argument("--fy", type=float, default=0.10)
    ap.add_argument("--fw", type=float, default=0.46, help="ширина портрета (доля)")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--notab", action="store_true", help="не открывать новый таб")
    a = ap.parse_args()

    global HWND
    HWND = find_paint_hwnd() or HWND
    ctypes.windll.user32.SetForegroundWindow(HWND)
    time.sleep(0.3)
    c = get_canvas(HWND)
    if not c:
        print(json.dumps({"verdict": "FAIL", "error": "no canvas"}))
        return 2
    mx = int((c[2] - c[0]) * 0.03); my = int((c[3] - c[1]) * 0.03)
    va = (c[0] + mx, c[1] + my, c[2] - mx, c[3] - my)
    W, H = va[2] - va[0], va[3] - va[1]

    # прямоугольник портрета
    px0 = va[0] + int(W * a.fx)
    py0 = va[1] + int(H * a.fy)
    pw = int(W * a.fw)
    ph = int(pw * 1280 / 960)  # аспект фото 960x1280
    if py0 + ph > va[3] - 10:
        ph = va[3] - 10 - py0
        pw = int(ph * 960 / 1280)
    grid_w = max(8, int(pw / a.cell))
    grid_h = max(8, int(ph / a.cell))
    print("portrait rect", px0, py0, pw, ph, "grid", grid_w, grid_h)

    grid = darkness_grid(PHOTO, grid_w, grid_h)
    segs = build_segments(grid, px0, py0, pw, ph, a.cell)
    print("segments:", len(segs))
    STATE.write_text(json.dumps({"segments": len(segs), "rect": [px0, py0, pw, ph]}))

    if a.dry:
        print(json.dumps({"dry": True, "segments": len(segs)}))
        return 0

    # СНАЧАЛА поднять Paint — иначе Ctrl+N уйдёт в чужое foreground-окно
    ctypes.windll.user32.SetForegroundWindow(HWND)
    time.sleep(0.5)
    set_topmost(HWND, True)
    time.sleep(0.2)
    if not a.notab:
        ctrl_n()
        time.sleep(0.8)
    ctypes.windll.user32.SetForegroundWindow(HWND)
    time.sleep(0.3)
    c2 = get_canvas(HWND)
    if c2:
        va = (c2[0] + mx, c2[1] + my, c2[2] - mx, c2[3] - my)
        # пересчитать прямоугольник под новый канвас
        W2, H2 = va[2] - va[0], va[3] - va[1]
        px0 = va[0] + int(W2 * a.fx); py0 = va[1] + int(H2 * a.fy)
        pw = int(W2 * a.fw); ph = int(pw * 1280 / 960)
        if py0 + ph > va[3] - 10:
            ph = va[3] - 10 - py0; pw = int(ph * 960 / 1280)
        segs = build_segments(grid, px0, py0, pw, ph, a.cell)
        print("re-engrave segments:", len(segs))

    set_color("Черный")
    down, up = pd._button_flags()
    res = engrave(segs, down, up)
    print("engraved:", json.dumps(res))

    time.sleep(0.5)
    region = (px0 - 10, py0 - 10, px0 + pw + 10, py0 + ph + 10)
    after = pd.grab(region)
    ink = pd.ink_count(after) if after is not None else -1
    out = {"verdict": "PASS" if ink and ink > 20000 else "UNKNOWN",
           "ink": ink, **res, "rect": [px0, py0, pw, ph]}
    set_topmost(HWND, False)
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
