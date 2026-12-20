#!/usr/bin/env python
"""Paint-природа: многостадийная композиция, дорисовывается по частям.

Стадии (каждая видна пользователю):
  1) земля+горы+солнце   2) дерево+озеро   3) цветы+птицы
  4) радуга+детали       5) подпись-орнамент

Swap-aware mouse, ink-diff verify. ~90-120 c.
Запуск: python -B paint_nature.py [--stage N]   (можно догонять стадии)
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import paint_draw as pd  # noqa: E402
import av_perception  # noqa: E402

STATE = Path(__file__).with_name("paint_nature_state.json")


def line(x0, y0, x1, y1, n=2):
    return [(x0 + (x1 - x0) * i / max(1, n - 1),
             y0 + (y1 - y0) * i / max(1, n - 1)) for i in range(n)]


def poly(pts, close=False):
    out = []
    for a, b in zip(pts, pts[1:] + ([pts[0]] if close else [])):
        out += line(a[0], a[1], b[0], b[1])[:-1]
    out.append(pts[0] if close else pts[-1])
    return out


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"done": []}


def save_state(s):
    STATE.write_text(json.dumps(s), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, default=0, help="начать с N (0=все)")
    a = ap.parse_args()

    paints = []
    # все окна Paint — берём самый свежий (макс. hwnd обычно новый)
    CB = __import__("ctypes").windll.user32
    res = []
    import ctypes, ctypes.wintypes as wt
    u32 = ctypes.windll.user32
    WCB = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def cb(h, _):
        if u32.IsWindowVisible(h):
            n = u32.GetWindowTextLengthW(h)
            b = ctypes.create_unicode_buffer(n + 1)
            u32.GetWindowTextW(h, b, n + 1)
            if "paint" in b.value.lower():
                r = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
                res.append({"hwnd": int(h), "name": b.value,
                            "rect": [r.left, r.top, r.right, r.bottom]})
        return True
    u32.EnumWindows(WCB(cb), 0)
    if not res:
        print(json.dumps({"verdict": "UNKNOWN", "error": "no paint"}))
        return 2
    w = res[-1]  # последний в EnumWindows — обычно новейшее окно
    print("paint:", w["name"], w["rect"], "hwnd", w["hwnd"])

    u32.SetForegroundWindow(w["hwnd"])
    u32.SetActiveWindow(w["hwnd"])
    time.sleep(0.4)
    down, up = pd._button_flags()

    # холст
    canvas = None
    try:
        for it in av_perception.subtree(w["hwnd"], max_elems=800):
            if it["ct"] == "Group" and "холст" in (it.get("name") or ""):
                canvas = it["rect"]; break
    except Exception:
        pass
    if not canvas:
        x0, y0, x1, y1 = w["rect"]
        canvas = (x0 + 200, y0 + 200, x1 - 60, y1 - 60)
    mx = int((canvas[2] - canvas[0]) * 0.03)
    my = int((canvas[3] - canvas[1]) * 0.03)
    VA = (canvas[0] + mx, canvas[1] + my, canvas[2] - mx, canvas[3] - my)

    def X(f): return VA[0] + int((VA[2] - VA[0]) * f)
    def Y(f): return VA[1] + int((VA[3] - VA[1]) * f)

    st = load_state()
    done = set(st["done"]) if a.stage == 0 else set(range(a.stage))

    u32.SetCursorPos(*[(VA[0] + VA[2]) // 2, (VA[1] + VA[3]) // 2])
    pd._send(down); time.sleep(0.05); pd._send(up); time.sleep(0.3)

    t_start = time.perf_counter()
    moves = 0

    def S(pts, delay=0.008):
        nonlocal moves
        moves += pd.stroke(pts, down, up, step_delay=delay)
        time.sleep(0.15)

    # ---------- СТАДИЯ 1: земля, горы, солнце ----------
    if 1 not in done:
        # земля: горизонт + штриховка
        S(line(X(0.02), Y(0.68), X(0.98), Y(0.68), n=80), 0.003)
        for i in range(9):
            gx = X(0.06 + i * 0.11)
            S(line(gx, Y(0.70), gx - 8, Y(0.70) - 22), 0.003)
        # дальние горы (разреженные)
        S(poly([(X(0.04), Y(0.68)), (X(0.22), Y(0.44)), (X(0.40), Y(0.68))]), 0.006)
        S(poly([(X(0.36), Y(0.68)), (X(0.58), Y(0.40)), (X(0.80), Y(0.68))]), 0.006)
        # солнце: диск + лучи
        sx, sy, sr = X(0.80), Y(0.14), 42
        S(pd.arc(sx, sy, sr, sr, 0, 360, n=44), 0.005)
        for k in range(8):
            an = math.radians(k * 45)
            S(line(sx + (sr + 8) * math.cos(an), sy + (sr + 8) * math.sin(an),
                   sx + (sr + 30) * math.cos(an), sy + (sr + 30) * math.sin(an)),
              0.003)
        done.add(1)
        save_state({"done": sorted(done)})
        print("stage1 done", flush=True)

    # ---------- СТАДИЯ 2: дерево + озеро ----------
    if 2 not in done:
        # дерево слева
        tx = X(0.14)
        ty = Y(0.68)
        S(line(tx, ty, tx, ty - int((VA[3]-VA[1]) * 0.20)), 0.004)
        S(line(tx - 14, ty - int((VA[3]-VA[1]) * 0.10), tx + 14, ty - int((VA[3]-VA[1]) * 0.10)), 0.004)
        for (ox, oy, r) in ((0, -0.24, 55), (-38, -0.17, 38), (38, -0.17, 38)):
            S(pd.arc(tx + int((VA[2]-VA[0]) * ox * 0.4),
                     ty + int((VA[3]-VA[1]) * oy), r, r, 0, 360, n=30), 0.005)
        # озеро: эллипс у подножия гор
        lx, ly, lw, lh = X(0.55), Y(0.74), int((VA[2]-VA[0]) * 0.22), int((VA[3]-VA[1]) * 0.07)
        pts = [(lx + lw/2 + lw/2*math.cos(math.radians(a)),
                ly + lh/2 * math.sin(math.radians(a)))
               for a in range(0, 361, 8)]
        S(pts, 0.004)
        # отражение солнца в озере: 3 вертикальные черточки
        for i, fx in enumerate((0.0, 0.5, 1.0)):
            S(line(lx + lw*fx*0.5 + lw*0.25, ly + 8, lx + lw*fx*0.5 + lw*0.25, ly + 26), 0.003)
        done.add(2)
        save_state({"done": sorted(done)})
        print("stage2 done", flush=True)

    # ---------- СТАДИЯ 3: цветы + птицы ----------
    if 3 not in done:
        # цветы на лугу
        for fx in (0.30, 0.44, 0.90, 0.70):
            fxX, fy = X(fx), Y(0.72)
            S(line(fxX, fy, fxX, fy - 46), 0.003)
            S(pd.arc(fxX, fy - 56, 12, 12, 0, 360, n=16), 0.004)
            S(line(fxX - 8, fy - 50, fxX + 8, fy - 62), 0.003)
            S(line(fxX + 8, fy - 50, fxX - 8, fy - 62), 0.003)
        # птицы: два "M" в небе
        for bx in (0.25, 0.33):
            bxX, byY = X(bx), Y(0.20)
            S(line(bxX - 16, byY, bxX, byY - 12), 0.004)
            S(line(bxX, byY - 12, bxX + 16, byY), 0.004)
        done.add(3)
        save_state({"done": sorted(done)})
        print("stage3 done", flush=True)

    # ---------- СТАДИЯ 4: радуга ----------
    if 4 not in done:
        rx, ry = X(0.28), Y(0.52)
        for k, rr in enumerate((120, 105, 90, 75)):
            S(pd.arc(rx, ry, rr, rr * 0.8, 180, 360, n=40), 0.005)
        done.add(4)
        save_state({"done": sorted(done)})
        print("stage4 done", flush=True)

    # ---------- СТАДИЯ 5: облака ----------
    if 5 not in done:
        for (bx, by, sc) in ((0.50, 0.10, 1.0), (0.62, 0.18, 0.7)):
            bxX, byY = X(bx), Y(by)
            for ox, r in ((0, 24*sc), (26*sc, 30*sc), (52*sc, 22*sc)):
                S(pd.arc(bxX + ox, byY, r, r * 0.7, 180, 360, n=20), 0.005)
        done.add(5)
        save_state({"done": sorted(done)})
        print("stage5 done", flush=True)

    draw_ms = round((time.perf_counter() - t_start) * 1000, 1)
    time.sleep(0.5)
    region = (VA[0] - 10, VA[1] - 10, VA[2] + 10, VA[3] + 10)
    after = pd.grab(region)
    ink = pd.ink_count(after) if after is not None else -1
    out = {"verdict": "PASS" if ink > 8000 else "UNKNOWN",
           "draw_ms": draw_ms, "moves": moves, "ink": ink,
           "stages_done": sorted(done), "canvas": VA}
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
