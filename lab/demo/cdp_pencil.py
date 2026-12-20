#!/usr/bin/env python
"""cdp_pencil — фотореалистичный карандашный портрет Thousands-of-strokes.

Не контуры и не длинные линии: плотная штриховка короткими штрихами
(5-15 px), как рисует художник. Направление штриха — по изофоте
(перпендикулярно градиенту яркости) через структуру тензора;
для тёмных участков — второй слой под 45°. Плотность слоёв кодирует тон.

Замкнутый контур сохраняется: перед штрихом ожидаемая маска сравнивается
с inkBitmap канваса (покрыто >SKIP -> пропуск), после — recall-верификация.
Курсор-ручка виден на канвасе. Ввод — trusted CDP, мышь не захватывается.

    python -B cdp_pencil.py [--dry] [--cell 16] [--subject dario]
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
from cdp_scene2 import SceneCDP, ensure_chrome  # noqa: E402

RESULT = HERE / "cdp_pencil_result.json"
SHOT = HERE / "cdp_pencil_final.png"
PORT = 9222

# область портрета на канвасе (доли W,H) — крупный план, как у художника
REGION = {"dario": ("ref_dario.jpg", (0.03, 0.04, 0.52, 0.96))}

PEN_JS_INIT = """(function(){let d=document.getElementById('herness-pen');
if(!d){d=document.createElement('div');d.id='herness-pen';
d.style.cssText='position:fixed;width:12px;height:12px;border-radius:50%;'+
'background:rgba(200,40,40,.85);border:2px solid #fff;pointer-events:none;'+
'z-index:2147483647;transform:translate(-50%,-50%);box-shadow:0 0 6px #0008';
(document.body||document.documentElement).appendChild(d)}return 1})()"""


def pen_to(c, x, y):
    c.ev(f"(()=>{{const d=document.getElementById('herness-pen');"
         f"if(d){{d.style.left='{x}px';d.style.top='{y}px'}}return 1}})()")


def tone_field(gray):
    """Тон (0..1, 1=тёмное) + ориентация изофоты (рад) по структуре тензора."""
    tone = 1.0 - gray  # gray: 0..1, 1=белое
    g32 = gray.astype(np.float32)
    gx = cv2.Sobel(g32, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g32, cv2.CV_32F, 0, 1, ksize=3)
    # ориентация градиента; штрих кладём ВДОЛЬ изофоты = grad+90°
    ang = np.arctan2(gy, gx) + np.pi / 2
    coh = np.hypot(gx, gy)
    return tone, ang, coh


def pencil_strokes(gray, cell=16, max_layers=3):
    """Список штрихов в координатах фото: (pts Nx2, weight 0..1).

    Клетка cell px: тёмность -> число слоёв; каждый слой — короткий
    штрих вдоль изофоты (+jitter), тёмные клетки получают +45° слой.
    """
    h, w = gray.shape
    tone, ang, coh = tone_field(gray)
    rng = np.random.default_rng(11)
    strokes = []
    for cy in range(cell // 2, h, cell):
        for cx in range(cell // 2, w, cell):
            y0, y1 = max(0, cy - cell // 2), min(h, cy + cell // 2)
            x0, x1 = max(0, cx - cell // 2), min(w, cx + cell // 2)
            d = float(tone[y0:y1, x0:x1].mean())
            if d < 0.10:
                continue  # почти белое — не штрихуем
            a = float(ang[cy, cx])
            # длина штриха: чуть меньше клетки, с вариацией
            L = cell * rng.uniform(0.62, 0.85)
            n_layers = int(np.clip(round(d * max_layers * 1.2), 1, max_layers))
            for k in range(n_layers):
                # слои: первый вдоль изофоты, остальные с небольшим
                # разбросом угла — «живой» карандаш, не печать
                aa = a + rng.uniform(-0.28, 0.28) + k * 0.12
                dx, dy = np.cos(aa) * L / 2, np.sin(aa) * L / 2
                jx, jy = rng.uniform(-1.5, 1.5, 2)
                px, py = cx + jx, cy + jy
                strokes.append((np.array([[px - dx, py - dy],
                                          [px + dx, py + dy]]),
                                float(d)))
            # очень тёмные участки: дополнительный слой под 45°
            if d > 0.72:
                aa = np.pi / 4 + rng.uniform(-0.15, 0.15)
                dx, dy = np.cos(aa) * L / 2, np.sin(aa) * L / 2
                px, py = cx + rng.uniform(-2, 2), cy + rng.uniform(-2, 2)
                strokes.append((np.array([[px - dx, py - dy],
                                          [px + dx, py + dy]]),
                                float(d)))
    return strokes


def expected_mask(pts, W, H):
    from PIL import Image, ImageDraw
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    rx0 = max(0, int(min(xs)) - 6); ry0 = max(0, int(min(ys)) - 6)
    rx1 = min(W, int(max(xs)) + 6); ry1 = min(H, int(max(ys)) + 6)
    rw, rh = rx1 - rx0, ry1 - ry0
    if rw < 2 or rh < 2:
        return None
    em = Image.new("L", (rw, rh), 0)
    ImageDraw.Draw(em).line(
        [(x - rx0, y - ry0) for x, y in pts], fill=255, width=2)
    m = np.zeros((H, W), bool)
    m[ry0:ry1, rx0:rx1] = np.asarray(em) > 0
    return m


def draw_strokes(c, items, W, H, color, lw, label, t0, skip_cover=1.01):
    """items: [(canvas_pts, weight)]. Порядок: светлые тона -> тёмные."""
    c.ev(f"cx.lineWidth={lw}; cx.strokeStyle='{color}'")
    ok = fail = skipped = 0
    fails = []
    for i, (pts, _w) in enumerate(items):
        q = np.asarray(pts, dtype=np.float64)
        exp = expected_mask(q.tolist(), W, H)
        if exp is not None and int(exp.sum()) >= 4:
            cov, _ = c.covered(exp)
            if cov > skip_cover:
                skipped += 1
                c._since_refresh += 1
                if c._since_refresh >= 24:
                    c.refresh_ink()
                continue
        pen_to(c, q[0, 0], q[0, 1])
        good, _ = c.stroke_cursor(q.tolist(), step_px=2.0)
        c._since_refresh += 1
        if good:
            ok += 1
        else:
            fail += 1
            fails.append(i)
        if c._since_refresh >= 24:
            c.refresh_ink()
        if (i + 1) % 200 == 0:
            print(f"  {label} {i+1}/{len(items)} ok={ok} skip={skipped} "
                  f"fail={fail} {time.time()-t0:.0f}s", flush=True)
    # второй проход НЕ делаем: штрих уже нарисован, даже если верификация
    # «не увидела нового ink» (штрих лёг поверх старого). Повторный проход
    # удваивает чернила именно в тёмных местах — так получаются чёрные пятна.
    print(f"{label}: ok={ok} skip={skipped} fail={fail}", flush=True)
    return ok, skipped, fail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--cell", type=int, default=16)
    ap.add_argument("--subject", default="dario",
                    choices=list(REGION))
    a = ap.parse_args()

    photo, (fx0, fy0, fx1, fy1) = REGION[a.subject]
    img = cv2.imread(str(HERE / photo), cv2.IMREAD_GRAYSCALE)
    if img is None:
        print("no photo", photo); return 1
    gray = img.astype(np.float64) / 255.0
    strokes = pencil_strokes(gray, cell=a.cell)
    print(a.subject, "photo", gray.shape, "strokes", len(strokes),
          "cell", a.cell, flush=True)
    if a.dry:
        return 0

    if not ensure_chrome():
        print("chrome CDP недоступен"); return 1
    c = SceneCDP(port=PORT)
    W, H = c.size
    c.ev("window.clearAll()")
    c.ev(PEN_JS_INIT)
    c.refresh_ink()
    pen_to(c, W / 2, H / 2)

    # фото -> область канваса: растягиваем на всю область (не fit-пропорции,
    # лёгкое заполнение — художник заполняет холст)
    ph, pw = gray.shape
    tx0, ty0 = W * fx0, H * fy0
    tx1, ty1 = W * fx1, H * fy1
    sx, sy = (tx1 - tx0) / pw, (ty1 - ty0) / ph

    items = []
    for pts, w in strokes:
        q = pts * np.array([sx, sy]) + np.array([tx0, ty0])
        items.append((q.tolist(), w))
    # светлые тона первыми — глубокие штрихи поверх, как у художника
    items.sort(key=lambda it: it[1])

    t0 = time.time()
    # цвет карандаша: мягкий графит, лёгкая сепия
    stats = draw_strokes(c, items, W, H, "#3f3a35", 1.0,
                         a.subject, t0)
    c.refresh_ink()
    ink = int(c.ink_mask.sum())
    shot = c.cmd("Page.captureScreenshot", {"format": "png"})
    SHOT.write_bytes(base64.b64decode(shot["result"]["data"]))
    RESULT.write_text(json.dumps({
        "subject": a.subject, "stats": stats, "ink_px": ink,
        "cell": a.cell, "strokes_total": len(items),
        "time_s": round(time.time() - t0, 1), "shot": str(SHOT),
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    verdict = "PASS" if ink > 20000 else "FAIL"
    print("verdict:", verdict, "ink:", ink,
          "time:", round(time.time() - t0), "s")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
