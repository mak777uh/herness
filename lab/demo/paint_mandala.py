#!/usr/bin/env python
"""Paint-мандала: сложный геометрический узор синтетическим mouse-input.

Кольца + лепестки + лучи + центральная розетка. Swap-aware,
ink-diff verify. Запуск: python -B paint_mandala.py
"""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import paint_draw as pd  # noqa: E402
import av_perception  # noqa: E402


def main():
    w = pd.find_paint()
    if not w:
        print(json.dumps({"verdict": "UNKNOWN", "error": "no paint"}))
        return 2
    u = pd.u32
    u.SetForegroundWindow(w["hwnd"])
    u.SetActiveWindow(w["hwnd"])
    time.sleep(0.4)
    down, up = pd._button_flags()

    # холст как в paint_scene
    try:
        items = av_perception.subtree(w["hwnd"], max_elems=800)
    except Exception:
        items = []
    canvas = None
    for it in items:
        if it["ct"] == "Group" and "холст" in (it.get("name") or ""):
            canvas = it["rect"]; break
    if not canvas:
        x0, y0, x1, y1 = w["rect"]
        canvas = (x0 + 200, y0 + 200, x1 - 60, y1 - 60)
    mx = int((canvas[2] - canvas[0]) * 0.04)
    my = int((canvas[3] - canvas[1]) * 0.04)
    VA = (canvas[0] + mx, canvas[1] + my, canvas[2] - mx, canvas[3] - my)
    cx = (VA[0] + VA[2]) // 2
    cy = (VA[1] + VA[3]) // 2
    R = min(VA[2] - VA[0], VA[3] - VA[1]) // 2 - 10

    pd._send(down); time.sleep(0.05); pd._send(up); time.sleep(0.3)

    t0 = time.perf_counter()
    moves = 0

    # 1) внешнее кольцо-гирлянда: 24 маленьких кружка по окружности
    n_pet = 24
    pr = R * 0.92
    for k in range(n_pet):
        a = 2 * math.pi * k / n_pet
        px, py = cx + pr * math.cos(a), cy + pr * math.sin(a)
        moves += pd.stroke(pd.arc(px, py, 16, 16, 0, 360, n=14),
                           down, up, step_delay=0.004)

    # 2) два средних кольца
    for rr, n in ((R * 0.72, 64), (R * 0.55, 48)):
        moves += pd.stroke(pd.arc(cx, cy, rr, rr, 0, 360, n=n),
                           down, up, step_delay=0.003)

    # 3) лепестки: 16 эллипсов между кольцами
    for k in range(16):
        a = 2 * math.pi * k / 16
        px = cx + R * 0.63 * math.cos(a)
        py = cy + R * 0.63 * math.sin(a)
        moves += pd.stroke(pd.arc(px, py, R * 0.09, R * 0.16, 0, 360, n=20),
                           down, up, step_delay=0.004)

    # 4) лучи от центра к внешнему кольцу
    for k in range(24):
        a = 2 * math.pi * k / 24
        moves += pd.stroke(
            [(cx + R * 0.18 * math.cos(a), cy + R * 0.18 * math.sin(a)),
             (cx + R * 0.88 * math.cos(a), cy + R * 0.88 * math.sin(a))],
            down, up, step_delay=0.002)

    # 5) центральная розетка: 8 лепестков + ядро
    for k in range(8):
        a = 2 * math.pi * k / 8
        px = cx + R * 0.10 * math.cos(a)
        py = cy + R * 0.10 * math.sin(a)
        moves += pd.stroke(pd.arc(px, py, R * 0.07, R * 0.14, 0, 360, n=18),
                           down, up, step_delay=0.004)
    moves += pd.stroke(pd.arc(cx, cy, R * 0.06, R * 0.06, 0, 360, n=20),
                       down, up, step_delay=0.004)

    # 6) внешняя рамка-орнамент: 4 угловые скобки
    for (bx, by, sx, sy) in ((VA[0]+30, VA[1]+30, 1, 1),
                             (VA[2]-30, VA[1]+30, -1, 1),
                             (VA[0]+30, VA[3]-30, 1, -1),
                             (VA[2]-30, VA[3]-30, -1, -1)):
        pts = []
        for i in range(5):
            pts.append((bx + sx * i * 22, by))
        for i in range(1, 5):
            pts.append((bx + sx * 88, by + sy * i * 22))
        moves += pd.stroke(pts, down, up, step_delay=0.003)

    draw_ms = round((time.perf_counter() - t0) * 1000, 1)
    time.sleep(0.6)
    region = (VA[0] - 10, VA[1] - 10, VA[2] + 10, VA[3] + 10)
    after = pd.grab(region)
    ink = pd.ink_count(after) if after is not None else -1
    out = {"verdict": "PASS" if ink > 5000 else "UNKNOWN",
           "draw_ms": draw_ms, "moves": moves, "ink": ink,
           "canvas": VA, "center": [cx, cy], "R": R}
    Path(__file__).with_name("paint_mandala_result.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
