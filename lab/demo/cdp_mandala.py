#!/usr/bin/env python
"""CDP-мандала на painter.html (hidden desktop): геометрический узор
цветными trusted-штрихами с попиксельной верификацией (cdp_draw.CDP).

Запуск: python -B cdp_mandala.py [--dry]
"""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import cdp_draw as cd  # noqa: E402
import paint_draw as pd  # arc()

HERE = Path(__file__).resolve().parent
RESULT = HERE / "cdp_mandala_result.json"
SHOT = HERE / "cdp_mandala_final.png"

COLORS = {
    "garland": "#2f6df6", "rings": "#e8590c", "petals": "#2b8a3e",
    "rays": "#862e9c", "rosette": "#d6336c",
}


def mandala_strokes(w, h):
    """Генератор (group, color, pts) — мандала в координатах canvas."""
    cx, cy = w / 2, h / 2
    R = min(w, h) / 2 - 30
    # 1) внешняя гирлянда: 24 кружка
    for k in range(24):
        a = 2 * math.pi * k / 24
        px, py = cx + R * 0.92 * math.cos(a), cy + R * 0.92 * math.sin(a)
        yield "garland", COLORS["garland"], pd.arc(px, py, 16, 16, 0, 360, n=14)
    # 2) два кольца
    for rr, n in ((R * 0.72, 64), (R * 0.55, 48)):
        yield "rings", COLORS["rings"], pd.arc(cx, cy, rr, rr, 0, 360, n=n)
    # 3) 16 лепестков
    for k in range(16):
        a = 2 * math.pi * k / 16
        px = cx + R * 0.63 * math.cos(a)
        py = cy + R * 0.63 * math.sin(a)
        yield "petals", COLORS["petals"], pd.arc(
            px, py, R * 0.09, R * 0.16, 0, 360, n=20)
    # 4) 24 луча
    for k in range(24):
        a = 2 * math.pi * k / 24
        yield "rays", COLORS["rays"], [
            (cx + R * 0.18 * math.cos(a), cy + R * 0.18 * math.sin(a)),
            (cx + R * 0.86 * math.cos(a), cy + R * 0.86 * math.sin(a))]
    # 5) центральная розетка: 8 лепестков + сердцевина
    for k in range(8):
        a = 2 * math.pi * k / 8
        px = cx + R * 0.30 * math.cos(a)
        py = cy + R * 0.30 * math.sin(a)
        yield "rosette", COLORS["rosette"], pd.arc(
            px, py, R * 0.05, R * 0.11, 0, 360, n=16)
    yield "rosette", COLORS["rosette"], pd.arc(cx, cy, R * 0.07, R * 0.07,
                                              0, 360, n=24)


def main():
    ap = cd.argparse.ArgumentParser() if hasattr(cd, "argparse") else None
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    c = cd.CDP()  # bringToFront внутри
    w, h = c.size
    strokes = list(mandala_strokes(w, h))
    if a.dry:
        print(json.dumps({"dry": True, "strokes": len(strokes),
                          "size": [w, h]}))
        return 0

    c.ev("window.clearAll()")
    t0 = time.perf_counter()
    stats = {"strokes": 0, "ok": 0, "fail": 0, "by_group": {}}
    cur_color = None
    for group, color, pts in strokes:
        if color != cur_color:
            c.ev(f"window.setColor('{color}')")
            cur_color = color
        g = stats["by_group"].setdefault(group, {"ok": 0, "fail": 0})
        ok, _ = c.stroke([tuple(p) for p in pts])
        stats["strokes"] += 1
        stats["ok" if ok else "fail"] += 1
        g["ok" if ok else "fail"] += 1
        if stats["strokes"] % 50 == 0:
            print(f"[{stats['strokes']}/{len(strokes)}] "
                  f"ok={stats['ok']} fail={stats['fail']} "
                  f"{time.perf_counter()-t0:.0f}s", flush=True)

    el = time.perf_counter() - t0
    ink = c.ink()
    shot = c.cmd("Page.captureScreenshot", {"format": "png"})
    import base64
    if shot.get("result", {}).get("data"):
        SHOT.write_bytes(base64.b64decode(shot["result"]["data"]))
    out = {"verdict": "PASS" if stats["ok"] > len(strokes) * 0.5 else "FAIL",
           "stats": stats, "elapsed_s": round(el, 1), "ink_all": ink,
           "size": [w, h], "shot": str(SHOT)}
    print(json.dumps(out, ensure_ascii=False))
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
