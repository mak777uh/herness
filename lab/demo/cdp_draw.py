#!/usr/bin/env python
"""cdp_draw — живой контур рисования на HIDDEN desktop через CDP.

Chrome (herness desktop, :9333) + painter.html canvas.
Каждый штрих: perceive (inkRect) -> act (Input.dispatchMouseEvent,
trusted) -> verify (inkRect delta vs ожидание) -> retry.
Пользователь ничего не видит и не может перехватить.

Запуск: python -B cdp_draw.py [--max-strokes N] [--dry]
"""
import argparse
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import websocket
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_draw as ad  # lineart_mask, contours_to_strokes

HERE = Path(__file__).resolve().parent
RESULT = HERE / "cdp_draw_result.json"
SHOT = HERE / "cdp_draw_final.png"
PORT = 9333


class CDP:
    def __init__(self, port=PORT):
        tabs = json.load(urllib.request.urlopen(
            f"http://127.0.0.1:{port}/json", timeout=5))
        pages = [t for t in tabs if t["type"] == "page"]
        page = next((t for t in pages if "painter" in t.get("url", "")),
                    pages[0])
        self.ws = websocket.create_connection(
            page["webSocketDebuggerUrl"], timeout=15)
        self._id = 0
        # фоновой вкладке Chrome троттлит mouse input (~5 с/событие) —
        # активируем painter перед рисованием
        self.cmd("Page.bringToFront")
        self.size = self.ev("window.size()")
        print("canvas size:", self.size)

    def cmd(self, method, params=None):
        self._id += 1
        self.ws.send(json.dumps({"id": self._id, "method": method,
                                 "params": params or {}}))
        while True:
            r = json.loads(self.ws.recv())
            if r.get("id") == self._id:
                return r

    def ev(self, expr):
        r = self.cmd("Runtime.evaluate",
                     {"expression": expr, "returnByValue": True})
        res = r.get("result", {}).get("result", {})
        return res.get("value")

    def ink(self, x0=0, y0=0, x1=None, y1=None):
        if x1 is None:
            return int(self.ev("window.inkAll()"))
        return int(self.ev(
            f"window.inkRect({int(x0)},{int(y0)},{int(x1)},{int(y1)})"))

    def mouse(self, etype, x, y, buttons=1):
        self.cmd("Input.dispatchMouseEvent", {
            "type": etype, "x": float(x), "y": float(y),
            "button": "left", "buttons": buttons,
            "clickCount": 1 if etype != "mouseMoved" else 0})

    def stroke(self, pts, step_px=4.0, verify_pad=8):
        """pts — экранные координаты канваса. Возвращает (ok, recall)."""
        if len(pts) < 2:
            return False, 0.0
        dense = [pts[0]]
        acc = 0.0
        for a, b in zip(pts, pts[1:]):
            d = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
            acc += d
            if acc >= step_px:
                dense.append(b); acc = 0.0
        dense.append(pts[-1])

        xs = [p[0] for p in dense]; ys = [p[1] for p in dense]
        rx0, ry0 = max(0, int(min(xs)) - verify_pad), max(0, int(min(ys)) - verify_pad)
        rx1 = min(self.size[0], int(max(xs)) + verify_pad)
        ry1 = min(self.size[1], int(max(ys)) + verify_pad)

        # ожидаемая маска в координатах региона
        from PIL import Image, ImageDraw
        rw, rh = rx1 - rx0, ry1 - ry0
        if rw < 2 or rh < 2:
            return False, 0.0
        em = Image.new("L", (rw, rh), 0)
        ImageDraw.Draw(em).line(
            [(x - rx0, y - ry0) for x, y in dense], fill=255, width=2)
        exp = np.asarray(em) > 0
        tiny = int(exp.sum()) < 4  # микро-контур: маска шумная, но рисуем

        before = self._region_pixels(rx0, ry0, rw, rh)
        if before is None:
            return False, 0.0
        for attempt in range(2):
            self.mouse("mousePressed", dense[0][0], dense[0][1])
            time.sleep(0.01)
            for x, y in dense[1:]:
                self.mouse("mouseMoved", x, y)
            self.mouse("mouseReleased", dense[-1][0], dense[-1][1])
            time.sleep(0.03)
            after = self._region_pixels(rx0, ry0, rw, rh)
            if after is None:
                continue
            after_b = after > 0
            new_ink = (after.astype(int) - before.astype(int)) > 100
            hit = int((new_ink & exp).sum())
            recall = hit / max(int(exp.sum()), 1)
            # cover-метрика: exp уже покрыт ink (включая ранее нарисованное) —
            # для контуров, перекрывающих dense-области, где diff слепнет
            cover = int((after_b & exp).sum()) / max(int(exp.sum()), 1)
            if tiny:
                # микро-контур: exp<4px — верим в любой новый ink в регионе
                if int(new_ink.sum()) > 0:
                    return True, cover
                continue
            if (recall > 0.35 and hit > 3) or cover > 0.55:
                return True, max(recall, cover)
        return False, max(recall, cover)

    def _region_pixels(self, x, y, w, h):
        """Бинарная карта ink региона (h,w) uint8 через inkBitmap."""
        import base64
        b64 = self.ev(
            f"window.inkBitmap({int(x)},{int(y)},{int(w)},{int(h)})")
        if not b64:
            return None
        return np.frombuffer(base64.b64decode(b64), dtype=np.uint8) \
            .reshape(h, w)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-strokes", type=int, default=100000)
    ap.add_argument("--eps", type=float, default=0.008)
    ap.add_argument("--fx", type=float, default=0.05)
    ap.add_argument("--fy", type=float, default=0.05)
    ap.add_argument("--fw", type=float, default=0.55)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--color", default=None, help="#rrggbb")
    ap.add_argument("--detail", action="store_true",
                    help="второй проход по fail-штрихам")
    a = ap.parse_args()

    mask = ad.lineart_mask(ad.PHOTO)
    strokes = ad.contours_to_strokes(mask, eps_ratio=a.eps)
    print("mask", mask.shape, "strokes", len(strokes))
    if a.dry:
        return 0

    c = CDP()
    if a.color:
        c.ev(f"window.setColor('{a.color}')")
        print("color:", a.ev("window.getColor()"))
    cw, ch = c.size
    # прямоугольник портрета с сохранением аспекта 960x1280
    pw = int(cw * a.fw)
    ph = int(pw * 1280 / 960)
    if ph > ch * 0.92:
        ph = int(ch * 0.92); pw = int(ph * 960 / 1280)
    px0 = int(cw * a.fx); py0 = int(ch * a.fy)
    box = (px0, py0, pw, ph, mask.shape[1], mask.shape[0])
    print("draw box", box)

    stats = {"strokes": 0, "ok": 0, "fail": 0, "retry": 0}
    t0 = time.perf_counter()

    def to_screen(pt):
        x0, y0, pw_, ph_, mw, mh = box
        return (x0 + pt[0] / mw * pw_, y0 + pt[1] / mh * ph_)

    failed = []
    for idx, (pts, seglen) in enumerate(strokes[: a.max_strokes]):
        scr = [to_screen(tuple(p)) for p in pts]
        ok, recall = c.stroke(scr)
        stats["strokes"] += 1
        stats["ok" if ok else "fail"] += 1
        if not ok:
            stats["retry"] += 1
            failed.append((idx, scr))
        if idx % 25 == 0:
            print(f"[{idx}/{len(strokes)}] ok={stats['ok']} "
                  f"fail={stats['fail']} {time.perf_counter()-t0:.0f}s",
                  flush=True)

    # detail-pass: повтор по неудачным (cover-метрика уже мягче)
    if a.detail and failed:
        ok2 = 0
        for _, scr in failed:
            ok, _ = c.stroke(scr)
            if ok:
                ok2 += 1
        stats["detail_ok"] = ok2
        stats["ok"] += ok2
        stats["fail"] -= ok2
        print(f"detail pass: {ok2}/{len(failed)} recovered", flush=True)
    fail_idxs = [i for i, _ in failed]

    el = time.perf_counter() - t0
    ink = c.ink()
    # финальный скриншот
    shot = c.cmd("Page.captureScreenshot", {"format": "png"})
    import base64
    if shot.get("result", {}).get("data"):
        SHOT.write_bytes(base64.b64decode(shot["result"]["data"]))
    out = {"verdict": "PASS" if stats["ok"] > len(strokes) * 0.5 else "FAIL",
           "stats": stats, "elapsed_s": round(el, 1), "ink_all": ink,
           "fail_idxs": fail_idxs, "shot": str(SHOT)}
    print(json.dumps(out, ensure_ascii=False))
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
