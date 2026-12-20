#!/usr/bin/env python
"""cdp_scene2 — замкнутый контур «фото -> штрихи» на ВИДИМОМ Chrome-канвасе.

Отличие от cdp_scene: неReplay, а perceive->compare->act цикл.
  * целевая маска — line-art из фото (нейросеть, локально);
  * фактическое состояние — inkBitmap канваса (попиксельно);
  * перед каждым штрихом считаем, какая доля его ожидаемой маски уже
    покрыта чернилами на экране: покрыто >75% -> штрих пропускается
    (уже нарисовано/перекрыто), иначе рисуем с per-stroke верификацией;
  * промахи собираются и проходят второй проход (detail) — тоже
    через сравнение с экраном, не слепой повтор.
Курсор: SetCursorPos синхронно ведёт реальный курсор по точкам штриха
(косметика; ввод остаётся trusted CDP, мышь пользователя не захвачена).

    python -B cdp_scene2.py [--dry] [--portrait-only|--horse-only]
"""
import argparse
import base64
import ctypes
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import websocket  # noqa: F401  (через cdp_draw)
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import agent_draw as ad  # noqa: E402
from cdp_draw import CDP  # noqa: E402

RESULT = HERE / "cdp_scene2_result.json"
SHOT = HERE / "cdp_scene2_final.png"
PORT = 9222

SUBJECTS = [
    {"name": "dario", "photo": "ref_dario.jpg", "min_len": 12,
     "fx": (0.02, 0.05, 0.475, 0.95), "color": "#2b2118", "lw": 1.6},
    {"name": "horse", "photo": "ref_horse.jpg", "min_len": 30,
     "fx": (0.525, 0.05, 0.98, 0.95), "color": "#33231a", "lw": 1.4},
]

REFRESH_EVERY = 24   # штрихов между полными снимками ink канваса
SKIP_COVER = 0.75    # доля ожидаемой маски, уже покрытая экраном
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PROFILE = r"C:\Users\Admin\AppData\Local\Temp\herness-demo-profile"
PAGER = "file:///C:/111/herness/lab/demo/painter.html"


def ensure_chrome(port=PORT, timeout=20):
    """Поднять Chrome с CDP, если порт не отвечает. Возвращает True."""
    import subprocess
    import urllib.request
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version",
                               timeout=2)
        return True
    except Exception:
        pass
    subprocess.Popen([
        CHROME, f"--remote-debugging-port={port}",
        f"--user-data-dir={PROFILE}", "--no-first-run",
        "--no-default-browser-check", "--start-maximized", PAGER],
        creationflags=getattr(subprocess, "DETACHED_PROCESS", 0)
        | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    for _ in range(timeout * 2):
        time.sleep(0.5)
        try:
            urllib.request.urlopen(
                f"http://127.0.0.1:{port}/json/version", timeout=2)
            return True
        except Exception:
            continue
    return False


class SceneCDP(CDP):
    """CDP + реальный курсор + адаптивный пропуск уже нарисованного."""

    def __init__(self, port=PORT):
        super().__init__(port=port)
        g = self.ev("({sx:window.screenX, sy:window.screenY,"
                    " ow:window.outerWidth, iw:window.innerWidth,"
                    " oh:window.outerHeight, ih:window.innerHeight,"
                    " dpr:window.devicePixelRatio||1})")
        self.vx = g["sx"] + (g["ow"] - g["iw"]) / 2
        self.vy = g["sy"] + (g["oh"] - g["ih"])
        self.dpr = g["dpr"]
        self.ink_mask = np.zeros((self.size[1], self.size[0]), bool)
        self.pending = np.zeros_like(self.ink_mask)
        self._since_refresh = 0
        self._cursor = None

    # ---- восприятие: фактический ink канваса ----
    def refresh_ink(self):
        b64 = self.ev(
            f"window.inkBitmap(0,0,{self.size[0]},{self.size[1]})")
        if b64:
            self.ink_mask = np.frombuffer(
                base64.b64decode(b64), dtype=np.uint8) \
                .reshape(self.size[1], self.size[0]) > 0
        self.pending[:] = False
        self._since_refresh = 0

    def covered(self, exp):
        """Доля exp-пикселей, уже покрытых экраном (ink dilate 2px)."""
        ink = self.ink_mask | self.pending
        if ink.any():
            ink = cv2.dilate(ink.astype(np.uint8),
                             np.ones((5, 5), np.uint8)).astype(bool)
        free = exp & ~ink
        return 1.0 - free.sum() / max(int(exp.sum()), 1), free

    # ---- действие: штрих с видимым курсором ----
    def stroke_cursor(self, pts, step_px=3.0):
        if len(pts) < 2:
            return False, 0.0
        dense = [pts[0]]
        acc = 0.0
        for a2, b in zip(pts, pts[1:]):
            acc += ((b[0] - a2[0]) ** 2 + (b[1] - a2[1]) ** 2) ** 0.5
            if acc >= step_px:
                dense.append(b); acc = 0.0
        dense.append(pts[-1])

        xs = [p[0] for p in dense]; ys = [p[1] for p in dense]
        rx0 = max(0, int(min(xs)) - 8); ry0 = max(0, int(min(ys)) - 8)
        rx1 = min(self.size[0], int(max(xs)) + 8)
        ry1 = min(self.size[1], int(max(ys)) + 8)
        rw, rh = rx1 - rx0, ry1 - ry0
        if rw < 2 or rh < 2:
            return False, 0.0

        em = Image.new("L", (rw, rh), 0)
        ImageDraw.Draw(em).line(
            [(x - rx0, y - ry0) for x, y in dense], fill=255, width=2)
        exp_small = np.asarray(em) > 0
        exp = np.zeros((self.size[1], self.size[0]), bool)
        exp[ry0:ry1, rx0:rx1] = exp_small
        tiny = int(exp_small.sum()) < 4

        before = self._region_bitmap(rx0, ry0, rw, rh)
        if before is None:
            return False, 0.0

        def cursor_to(x, y):
            ctypes.windll.user32.SetCursorPos(
                int(self.vx + x * self.dpr), int(self.vy + y * self.dpr))

        for attempt in range(2):
            cursor_to(*dense[0])
            self.mouse("mousePressed", dense[0][0], dense[0][1])
            time.sleep(0.01)
            for x, y in dense[1:]:
                cursor_to(x, y)
                self.mouse("mouseMoved", x, y)
            cursor_to(*dense[-1])
            self.mouse("mouseReleased", dense[-1][0], dense[-1][1])
            time.sleep(0.03)
            after = self._region_bitmap(rx0, ry0, rw, rh)
            if after is None:
                continue
            after_b = after > 0
            new_ink = (after.astype(int) - before.astype(int)) > 100
            sub = exp[ry0:ry1, rx0:rx1]
            hit = int((new_ink & sub).sum())
            recall = hit / max(int(sub.sum()), 1)
            cover = int((after_b & sub).sum()) / max(int(sub.sum()), 1)
            if tiny:
                if int(new_ink.sum()) > 0:
                    self.pending |= exp
                    return True, cover
                continue
            if (recall > 0.35 and hit > 3) or cover > 0.55:
                self.pending |= exp
                return True, max(recall, cover)
        return False, max(recall, cover)

    def _region_bitmap(self, x, y, w, h):
        b64 = self.ev(
            f"window.inkBitmap({int(x)},{int(y)},{int(w)},{int(h)})")
        if not b64:
            return None
        return np.frombuffer(base64.b64decode(b64), dtype=np.uint8) \
            .reshape(h, w)


def fit(strokes, subj, W, H):
    fx0, fy0, fx1, fy1 = subj["fx"]
    xs = np.concatenate([p[:, 0] for p, _ in strokes])
    ys = np.concatenate([p[:, 1] for p, _ in strokes])
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    aw, ah = x1 - x0, y1 - y0
    tx0, ty0, tx1, ty1 = W * fx0, H * fy0, W * fx1, H * fy1
    tw, th = tx1 - tx0, ty1 - ty0
    s = min(tw / aw, th / ah)
    ox = tx0 + (tw - aw * s) / 2 - x0 * s
    oy = ty0 + (th - ah * s) / 2 - y0 * s
    return [((p.astype(np.float64) * s) + np.array([ox, oy]), seg * s)
            for p, seg in strokes]


def expected_mask(pts, W, H):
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--only", default=None)
    ap.add_argument("--eps", type=float, default=0.008)
    a = ap.parse_args()

    subs = [s for s in SUBJECTS if not a.only or s["name"] == a.only]
    scenes = []
    for s in subs:
        mask = ad.lineart_mask(HERE / s["photo"])
        strokes = ad.contours_to_strokes(
            mask, eps_ratio=a.eps, min_len=s["min_len"])
        print(s["name"], "mask", mask.shape, "strokes", len(strokes),
              flush=True)
        scenes.append((s, strokes))
    if a.dry:
        return 0

    if not ensure_chrome():
        print("chrome CDP недоступен")
        return 1
    c = SceneCDP(port=PORT)
    W, H = c.size
    c.ev("window.clearAll()")
    c.refresh_ink()

    stats = {}
    t0 = time.time()
    for s, strokes in scenes:
        fitted = fit(strokes, s, W, H)
        c.ev(f"cx.lineWidth={s['lw']}; cx.strokeStyle='{s['color']}'")
        ok = fail = skipped = 0
        fails = []
        em_cache = {}
        for i, (pts, _seg) in enumerate(fitted):
            exp = expected_mask(pts.tolist(), W, H)
            if exp is not None and int(exp.sum()) >= 6:
                cov, _ = c.covered(exp)
                if cov > SKIP_COVER:
                    skipped += 1
                    c._since_refresh += 1
                    if c._since_refresh >= REFRESH_EVERY:
                        c.refresh_ink()
                    continue
            good, _rec = c.stroke_cursor(pts.tolist(), step_px=3.0)
            c._since_refresh += 1
            if good:
                ok += 1
            else:
                fail += 1
                fails.append(i)
            if c._since_refresh >= REFRESH_EVERY:
                c.refresh_ink()
            if (i + 1) % 50 == 0:
                print(f"  {s['name']} {i+1}/{len(fitted)} ok={ok} "
                      f"skip={skipped} fail={fail} "
                      f"{time.time()-t0:.0f}s", flush=True)
        # второй проход: только промахи, снова через сравнение с экраном
        if fails:
            d_ok = 0
            for i in fails:
                pts, _ = fitted[i]
                exp = expected_mask(pts.tolist(), W, H)
                if exp is not None:
                    cov, _ = c.covered(exp)
                    if cov > SKIP_COVER:
                        continue
                if c.stroke_cursor(pts.tolist(), step_px=2.0)[0]:
                    ok += 1; fail -= 1; d_ok += 1
                if c._since_refresh >= REFRESH_EVERY:
                    c.refresh_ink()
            print(f"  {s['name']} detail pass: +{d_ok}", flush=True)
        stats[s["name"]] = {"strokes": len(fitted), "ok": ok,
                            "fail": fail, "skipped": skipped}
        print(f"{s['name']}: ok={ok} skip={skipped} fail={fail}", flush=True)

    c.refresh_ink()
    ink = int(c.ink_mask.sum())
    shot = c.cmd("Page.captureScreenshot", {"format": "png"})
    SHOT.write_bytes(base64.b64decode(shot["result"]["data"]))
    RESULT.write_text(json.dumps({
        "subjects": stats, "ink_px": ink,
        "time_s": round(time.time() - t0, 1), "shot": str(SHOT),
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    verdict = "PASS" if ink > 2000 else "FAIL"
    print("verdict:", verdict, "ink:", ink,
          "time:", round(time.time() - t0), "s")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
