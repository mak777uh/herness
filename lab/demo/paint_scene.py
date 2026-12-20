#!/usr/bin/env python
"""Paint-сцена: агент рисует пейзаж синтетическим mouse-input.

Солнце+лучи, две горы, дерево, земля, облако — полилинии через
SendInput mouse move при зажатой кнопке. Swap-aware. Verify — ink diff.
"""
import ctypes
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paint_draw as pd  # noqa: E402


def line(x0, y0, x1, y1, n=2):
    return [(x0 + (x1 - x0) * i / max(1, n - 1),
             y0 + (y1 - y0) * i / max(1, n - 1)) for i in range(n)]


def poly(pts, close=False):
    out = []
    for a, b in zip(pts, pts[1:] + ([pts[0]] if close else [])):
        out += line(a[0], a[1], b[0], b[1])[:-1]
    out.append(pts[-1] if not close else pts[0])
    return out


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

    x0, y0, x1, y1 = w["rect"]
    W, H = x1 - x0, y1 - y0
    # канвас: ниже ленты (~15% высоты), с полями
    def X(f): return x0 + int(W * f)
    def Y(f): return y0 + int(H * (0.18 + 0.80 * f))

    # клик по канвасу — фокус/инструмент
    pd._send(down); time.sleep(0.05); pd._send(up); time.sleep(0.3)

    t0 = time.perf_counter()
    moves = 0

    # --- солнце: круг + 8 лучей ---
    sx, sy, sr = X(0.72), Y(0.16), int(W * 0.045)
    moves += pd.stroke(pd.arc(sx, sy, sr, sr, 0, 360, n=56), down, up)
    for k in range(8):
        a = math.radians(k * 45)
        moves += pd.stroke(line(sx + (sr + 8) * math.cos(a),
                                sy + (sr + 8) * math.sin(a),
                                sx + (sr + 26) * math.cos(a),
                                sy + (sr + 26) * math.sin(a)),
                           down, up)

    # --- облако: 3 дуги ---
    bx, by = X(0.30), Y(0.14)
    for (ox, r) in ((0, 26), (30, 32), (58, 24)):
        moves += pd.stroke(pd.arc(bx + ox, by, r, r * 0.7, 180, 360, n=24),
                           down, up, step_delay=0.008)

    # --- дальняя гора ---
    moves += pd.stroke(poly([(X(0.05), Y(0.72)), (X(0.30), Y(0.38)),
                             (X(0.55), Y(0.72))]), down, up)
    # снежная шапка
    moves += pd.stroke(poly([(X(0.24), Y(0.475)), (X(0.30), Y(0.38)),
                             (X(0.36), Y(0.475))]), down, up)

    # --- ближняя гора ---
    moves += pd.stroke(poly([(X(0.48), Y(0.78)), (X(0.72), Y(0.46)),
                             (X(0.95), Y(0.78))]), down, up)

    # --- дерево: ствол + крона ---
    tx, ty = X(0.16), Y(0.78)
    moves += pd.stroke(line(tx, ty, tx, ty - int(H * 0.16)), down, up)
    moves += pd.stroke(pd.arc(tx, ty - int(H * 0.22), int(W * 0.055),
                               int(H * 0.07), 0, 360, n=48), down, up)

    # --- земля ---
    moves += pd.stroke(line(X(0.02), Y(0.80), X(0.98), Y(0.80), n=60),
                       down, up, step_delay=0.004)
    # травинки
    for fx in (0.10, 0.35, 0.60, 0.85):
        gx = X(fx)
        moves += pd.stroke(line(gx, Y(0.80), gx - 6, Y(0.80) - 18),
                           down, up, step_delay=0.004)

    draw_ms = round((time.perf_counter() - t0) * 1000, 1)

    time.sleep(0.6)
    region = (x0 + 40, y0 + int(H * 0.15), x1 - 40, y1 - 40)
    after = pd.grab(region)
    ink = pd.ink_count(after) if after is not None else -1
    out = {"verdict": "PASS" if ink > 1500 else "UNKNOWN",
           "draw_ms": draw_ms, "moves": moves, "ink": ink,
           "window": w["name"], "rect": w["rect"]}
    Path(__file__).with_name("paint_scene_result.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
