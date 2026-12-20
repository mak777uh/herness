#!/usr/bin/env python
"""cdp_sketch — карандашный скетч по фото на ВИДИМОМ Chrome-канвасе.

Настоящий замкнутый контур (не реплей):
  * цель — структура: line-art контуры (нейросеть), сглаженные Chaikin;
  * тон — штриховка: короткие hatch-штрихи по градациям серого фото,
    только в тёмных клетках; направление 45°, для очень тёмных —
    перекрёстная вторая штриховка;
  * факт — inkBitmap канваса; перед штрихом ожидаемая маска сравнивается
    с экраном: покрыто >SKIP_COVER -> пропуск; промах -> повтор;
  * ручка-курсор — точка на канвасе, едет по штриху (видно, где перо);
  * ввод — trusted CDP, системная мышь не захватывается.

    python -B cdp_sketch.py [--dry] [--only dario|horse]
"""
import argparse
import base64
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import agent_draw as ad  # noqa: E402
from cdp_scene2 import SceneCDP, ensure_chrome, SUBJECTS  # noqa: E402

RESULT = HERE / "cdp_sketch_result.json"
SHOT = HERE / "cdp_sketch_final.png"
PORT = 9222

PEN_JS_INIT = """(function(){let d=document.getElementById('herness-pen');
if(!d){d=document.createElement('div');d.id='herness-pen';
d.style.cssText='position:fixed;width:12px;height:12px;border-radius:50%;'+
'background:rgba(200,40,40,.85);border:2px solid #fff;pointer-events:none;'+
'z-index:2147483647;transform:translate(-50%,-50%);box-shadow:0 0 6px #0008';
(document.body||document.documentElement).appendChild(d)}return 1})()"""


def pen_to(c, x, y):
    c.ev(f"(()=>{{const d=document.getElementById('herness-pen');"
         f"if(d){{d.style.left='{x}px';d.style.top='{y}px'}}return 1}})()")


def chaikin(pts, iterations=2):
    """Сглаживание полилинии: каждое звено -> две точки 0.75/0.25."""
    p = np.asarray(pts, dtype=np.float64)
    for _ in range(iterations):
        n = len(p)
        if n < 3:
            break
        a, b = p[:-1], p[1:]
        q = np.empty((2 * (n - 1) + 1, 2), dtype=np.float64)
        q[0] = p[0]
        q[1::2] = a * 0.75 + b * 0.25
        q[2::2] = a * 0.25 + b * 0.75
        p = q
    return p


def subject_transform(subj, W, H, mask_shape):
    """Та же геометрия, что fit(): s, ox, oy для координат маски."""
    fx0, fy0, fx1, fy1 = subj["fx"]
    # область-маска имеет пропорции фото; маска mask_shape = (h, w)
    mh, mw = mask_shape
    aw, ah = mw, mh
    tx0, ty0 = W * fx0, H * fy0
    tx1, ty1 = W * fx1, H * fy1
    tw, th = tx1 - tx0, ty1 - ty0
    s = min(tw / aw, th / ah)
    ox = tx0 + (tw - aw * s) / 2
    oy = ty0 + (th - ah * s) / 2
    return s, ox, oy


def map_pts(pts, s, ox, oy):
    return (np.asarray(pts, dtype=np.float64) * s) + np.array([ox, oy])


def gray_photo(path):
    img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    return img.astype(np.float64) / 255.0  # 0=чёрное,1=белое


def hatch_strokes(gray, cell=34, dark_thr=0.78, very_dark=0.60):
    """Штрихи в координатах фото: клетка cell px, штрих по диагонали.

    gray: HxW 0..1 (1=белое). Возвращает [(pts Nx2, weight)].
    Штриховка только где dark = 1-gray > dark_thr.
    """
    h, w = gray.shape
    dark = 1.0 - gray
    strokes = []
    rng = np.random.default_rng(7)
    n = int(np.ceil(max(h, w) / cell))
    for gy in range(0, h, cell):
        for gx in range(0, w, cell):
            block = dark[gy:gy + cell, gx:gx + cell]
            d = float(block.mean())
            if d < dark_thr:
                continue
            cx, cy = gx + cell / 2, gy + cell / 2
            L = cell * 0.72
            # направление: 45°; для очень тёмных — добавим -45° второй
            dirs = [np.pi / 4]
            if d > very_dark:
                dirs.append(-np.pi / 4)
            for ang in dirs:
                dx, dy = np.cos(ang) * L / 2, np.sin(ang) * L / 2
                jx = rng.uniform(-2, 2); jy = rng.uniform(-2, 2)
                p = np.array([[cx - dx + jx, cy - dy + jy],
                              [cx + dx + jx, cy + dy + jy]])
                strokes.append((p, d))
    return strokes


def expected_mask(pts, W, H):
    from PIL import Image, ImageDraw
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    rx0 = max(0, int(min(xs)) - 8); ry0 = max(0, int(min(ys)) - 8)
    rx1 = min(W, int(max(xs)) + 8); ry1 = min(H, int(max(ys)) + 8)
    rw, rh = rx1 - rx0, ry1 - ry0
    if rw < 2 or rh < 2:
        return None
    em = Image.new("L", (rw, rh), 0)
    ImageDraw.Draw(em).line(
        [(x - rx0, y - ry0) for x, y in pts], fill=255, width=2)
    m = np.zeros((H, W), bool)
    m[ry0:ry1, rx0:rx1] = np.asarray(em) > 0
    return m


def stroke_with_pen(c, pts, step_px=3.0):
    """Ручка-курсор на старте штриха + сам штрих с верификацией."""
    pen_to(c, pts[0][0], pts[0][1])
    return c.stroke_cursor(pts, step_px=step_px)


def draw_layer(c, items, W, H, lw, color, label, t0):
    """items: [(canvas_pts, weight)]. Адаптивный цикл с пропуском."""
    c.ev(f"cx.lineWidth={lw}; cx.strokeStyle='{color}'")
    ok = fail = skipped = 0
    fails = []
    for i, (pts, _w) in enumerate(items):
        q = np.asarray(pts, dtype=np.float64)
        exp = expected_mask(q.tolist(), W, H)
        if exp is not None and int(exp.sum()) >= 6:
            cov, _ = c.covered(exp)
            if cov > 0.75:
                skipped += 1
                c._since_refresh += 1
                if c._since_refresh >= 24:
                    c.refresh_ink()
                continue
        good, _ = stroke_with_pen(c, q.tolist(), step_px=3.0)
        c._since_refresh += 1
        if good:
            ok += 1
        else:
            fail += 1
            fails.append(i)
        if c._since_refresh >= 24:
            c.refresh_ink()
        if (i + 1) % 100 == 0:
            print(f"  {label} {i+1}/{len(items)} ok={ok} skip={skipped} "
                  f"fail={fail} {time.time()-t0:.0f}s", flush=True)
    # второй проход по промахам
    for i in fails:
        q = np.asarray(items[i][0], dtype=np.float64)
        exp = expected_mask(q.tolist(), W, H)
        if exp is not None:
            cov, _ = c.covered(exp)
            if cov > 0.75:
                continue
        if stroke_with_pen(c, q.tolist(), step_px=2.0)[0]:
            ok += 1; fail -= 1
        if c._since_refresh >= 24:
            c.refresh_ink()
    print(f"{label}: ok={ok} skip={skipped} fail={fail}", flush=True)
    return ok, skipped, fail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--only", default=None)
    ap.add_argument("--cell", type=int, default=34)
    a = ap.parse_args()

    subs = [s for s in SUBJECTS if not a.only or s["name"] == a.only]
    # готовим слои: контуры (сглаженные) + штриховка — всё в координатах фото
    plans = []
    for s in subs:
        path = HERE / s["photo"]
        mask = ad.lineart_mask(path)
        ml = s["min_len"] if s["name"] == "dario" else 45
        raw = ad.contours_to_strokes(mask, eps_ratio=0.008, min_len=ml)
        contours = []
        for pts, seg in raw:
            sm = chaikin(pts, iterations=2)
            # проредить: chaikin удваивает точки — оставляем каждую 2-ю
            contours.append((sm[::2], seg))
        # серое фото в ТОМ ЖЕ координатном пространстве, что и маска
        gray = cv2.resize(gray_photo(path),
                          (mask.shape[1], mask.shape[0]))
        cell = max(24, int(max(mask.shape) / 42))
        hatches = hatch_strokes(gray, cell=cell)
        # вес штриха -> толщина линии: темнее = толще (1.0..2.2)
        hatches = [(p, 1.0 + 1.2 * d) for p, d in hatches]
        print(s["name"], "contours", len(contours),
              "hatches", len(hatches), "cell", cell, flush=True)
        plans.append((s, contours, hatches, mask.shape))
    if a.dry:
        return 0

    if not ensure_chrome():
        print("chrome CDP недоступен")
        return 1
    c = SceneCDP(port=PORT)
    W, H = c.size
    c.ev("window.clearAll()")
    c.ev(PEN_JS_INIT)
    c.refresh_ink()
    pen_to(c, W / 2, H / 2)

    t0 = time.time()
    stats = {}
    for s, contours, hatches, mshape in plans:
        s_, ox, oy = subject_transform(s, W, H, mshape)
        # контуры: линии структуры — тонкие, темнее сепия
        c_items = [(map_pts(p, s_, ox, oy).tolist(), 1.0) for p, _ in contours]
        stats[s["name"] + ":contour"] = draw_layer(
            c, c_items, W, H, s["lw"], s["color"], s["name"] + "-contour", t0)
        # штриховка: серо-коричневая, толщина по тону
        h_items = [(map_pts(p, s_, ox, oy).tolist(), w)
                   for p, w in hatches]
        # сортируем: более тёмные клетки первыми — глубокие тона ложатся раньше
        h_items.sort(key=lambda it: -it[1])
        stats[s["name"] + ":hatch"] = draw_layer(
            c, h_items, W, H, 1.1, "#4a3a28", s["name"] + "-hatch", t0)

    c.refresh_ink()
    ink = int(c.ink_mask.sum())
    shot = c.cmd("Page.captureScreenshot", {"format": "png"})
    SHOT.write_bytes(base64.b64decode(shot["result"]["data"]))
    RESULT.write_text(json.dumps({
        "stats": stats, "ink_px": ink,
        "time_s": round(time.time() - t0, 1), "shot": str(SHOT),
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    verdict = "PASS" if ink > 2000 else "FAIL"
    print("verdict:", verdict, "ink:", ink,
          "time:", round(time.time() - t0), "s")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
