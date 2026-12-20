#!/usr/bin/env python
"""cdp_scene — портрет Дарио Амодеи штрихами на ВИДИМОМ Chrome-канвасе.

Тот же контур, что cdp_draw (hidden desktop), но на обычном окне Chrome
(:9222, painter.html). Ввод — trusted CDP Input.dispatchMouseEvent:
системный курсор и мышь пользователя не захватываются, паники не нужны.

    python -B cdp_scene.py [--max-strokes N] [--dry] [--eps 0.008]
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import agent_draw as ad  # noqa: E402
from cdp_draw import CDP  # noqa: E402

RESULT = HERE / "cdp_scene_result.json"
SHOT = HERE / "cdp_scene_final.png"
PORT = 9222

# область портрета на канвасе: правая часть, с полями
FX0, FY0, FX1, FY1 = 0.50, 0.06, 0.97, 0.94
INK = "#2b2118"   # тёмный сепия — «карандаш»
LW = 1.6


def fit_strokes(strokes, W, H):
    """Масштабирует полилинии маски в прямоугольник канваса (aspect keep)."""
    xs = np.concatenate([p[:, 0] for p, _ in strokes])
    ys = np.concatenate([p[:, 1] for p, _ in strokes])
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    aw, ah = x1 - x0, y1 - y0
    tx0, ty0 = W * FX0, H * FY0
    tx1, ty1 = W * FX1, H * FY1
    tw, th = tx1 - tx0, ty1 - ty0
    s = min(tw / aw, th / ah)
    ox = tx0 + (tw - aw * s) / 2 - x0 * s
    oy = ty0 + (th - ah * s) / 2 - y0 * s
    out = []
    for pts, seg in strokes:
        q = (pts.astype(np.float64) * s) + np.array([ox, oy])
        out.append((q, seg * s))

    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-strokes", type=int, default=100000)
    ap.add_argument("--eps", type=float, default=0.008)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--detail", action="store_true")
    a = ap.parse_args()

    mask = ad.lineart_mask(ad.PHOTO)
    strokes = ad.contours_to_strokes(mask, eps_ratio=a.eps)
    print("mask", mask.shape, "strokes", len(strokes))
    if a.dry:
        return 0

    c = CDP(port=PORT)
    W, H = c.size
    c.ev("window.clearAll()")
    c.ev(f"cx.lineWidth={LW}; cx.strokeStyle='{INK}'")

    fitted = fit_strokes(strokes, W, H)
    fitted = fitted[:a.max_strokes]
    print("fitted to canvas", W, "x", H)

    ok = fail = 0
    t0 = time.time()
    fails = []
    for i, (pts, _seg) in enumerate(fitted):
        good, rec = c.stroke(pts.tolist(), step_px=3.0)
        if good:
            ok += 1
        else:
            fail += 1
            fails.append(i)
        if (i + 1) % 25 == 0:
            print(f"  {i+1}/{len(fitted)} ok={ok} fail={fail} "
                  f"{time.time()-t0:.0f}s", flush=True)

    ink = c.ink()
    print(f"DONE ok={ok} fail={fail} ink={ink} time={time.time()-t0:.0f}s")

    if a.detail and fails:
        print("detail pass on", len(fails), "fails")
        for i in fails:
            pts, _ = fitted[i]
            if c.stroke(pts.tolist(), step_px=2.0)[0]:
                ok += 1; fail -= 1
        print(f"after detail ok={ok} fail={fail}")

    shot = c.cmd("Page.captureScreenshot", {"format": "png"})
    import base64
    SHOT.write_bytes(base64.b64decode(shot["result"]["data"]))
    RESULT.write_text(json.dumps({
        "strokes": len(fitted), "ok": ok, "fail": fail,
        "ink": ink, "time_s": round(time.time() - t0, 1),
        "shot": str(SHOT),
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    verdict = "PASS" if ok > 0 and ink > 500 else "FAIL"
    print("verdict:", verdict)
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
