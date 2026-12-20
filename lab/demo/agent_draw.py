#!/usr/bin/env python
"""agent_draw — ЗАМОКНУТЫЙ контур рисования на живом Paint.

Не имитация: каждый штрих — реальный SendInput в реальное окно,
после каждого — верификация ink-дельтой через DXGI-захват региона.
Штрих не подтверждён -> retry. Кнопка всегда отпускается (watchdog).

Пайплайн: фото -> ONNX line-art (informative-drawings) -> cv2 контуры
-> полилинии -> живой цикл perceive/act/verify.

Запуск: python -B agent_draw.py [--max-strokes N] [--dry]
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import paint_draw as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
PHOTO = HERE / "ref_dario.jpg"
MODEL = HERE / "model_lineart.onnx"
MOUSEEVENTF_MOVE = 0x0001
STATE = HERE / "agent_draw_result.json"


# ---------- line-art ----------

def lineart_mask(path):
    im = cv2.imread(str(path))
    im = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
    h, w = im.shape[:2]
    nh, nw = h // 32 * 32, w // 32 * 32
    im = cv2.resize(im, (nw, nh))
    x = im.astype(np.float32) / 255.0
    x = np.transpose(x, (2, 0, 1))[None]
    s = ort.InferenceSession(str(MODEL))
    y = s.run(None, {"input": x})[0][0, 0]
    ink = (1.0 - y)  # 1 = линия
    ink = cv2.GaussianBlur(ink, (3, 3), 0)
    mask = (ink > 0.35).astype(np.uint8) * 255
    return mask  # HxW, белое = линия


def contours_to_strokes(mask, eps_ratio=0.008, min_len=12):
    """findContours -> approxPolyDP -> список полилиний [(x,y)...] в px маски."""
    cnts, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    strokes = []
    for c in cnts:
        peri = cv2.arcLength(c, True)
        if peri < min_len:
            continue
        approx = cv2.approxPolyDP(c, eps_ratio * peri, True)
        pts = approx[:, 0, :].astype(np.float32)
        if len(pts) < 2:
            continue
        # длина полилинии
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
        strokes.append((seg, pts))
    strokes.sort(key=lambda t: -t[0])  # длинные первыми
    return [(pts, seg) for seg, pts in strokes]


# ---------- Paint window ----------

def find_paint():
    res = []
    u32 = ctypes.windll.user32
    WCB = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def cb(h, _):
        if u32.IsWindowVisible(h):
            n = u32.GetWindowTextLengthW(h)
            b = ctypes.create_unicode_buffer(n + 1)
            u32.GetWindowTextW(h, b, n + 1)
            if "paint" in b.value.lower() or "безымян" in b.value.lower():
                r = wt.RECT()
                u32.GetWindowRect(h, ctypes.byref(r))
                res.append({"hwnd": int(h), "name": b.value,
                            "rect": [r.left, r.top, r.right, r.bottom]})
        return True
    u32.EnumWindows(WCB(cb), 0)
    return res[-1] if res else None


def get_canvas(hwnd):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
    import av_perception
    for it in av_perception.subtree(hwnd, max_elems=900):
        if it["ct"] == "Group" and "холст" in (it.get("name") or ""):
            return it["rect"]
    return None


def set_topmost(hwnd, on=True):
    u32 = ctypes.windll.user32
    u32.SetWindowPos(hwnd, -1 if on else -2, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)


# ---------- PANIC: реальный ввод пользователя = пауза ----------
# WH_KEYBOARD_LL/WH_MOUSE_LL видят флаг INJECTED: наши SendInput помечены,
# настоящие клавиши/мышь владельца — нет. Любое реальное событие ->
# пауза PAUSE_S секунд, кнопка мыши принудительно отпускается.

PAUSE_S = 1.0      # rolling-пауза: реальный ввод -> +1с, продлевается
PANIC_KEY_S = 60.0  # Enter/F9 -> длинная пауза (время написать сообщение)


class Panic:
    """Перехват без хуков: опрос GetCursorPos ~40Гц.

    Агент знает, куда сам двинул курсор (LivePainter.cursor_target).
    Если фактическая позиция отклонилась >6px — это чужое движение
    (рука пользователя или другая программа) -> rolling-пауза PAUSE_S.
    Enter или F9 (физические, GetAsyncKeyState) -> пауза PANIC_KEY_S.
    """

    def __init__(self):
        self.until = 0.0
        self.cursor_target = None   # куда агент собирается/двинул курсор
        self._thr = None
        self._stop = False
        self._pt = wt.POINT()

    def paused(self):
        return time.time() < self.until

    def _release(self):
        try:
            pd._send(0x0004); pd._send(0x0010)
        except Exception:
            pass

    def start(self):
        import threading

        def loop():
            enter_was = False
            while not self._stop:
                # 1) курсор отклонился от нашей цели?
                if self.cursor_target is not None:
                    u32.GetCursorPos(ctypes.byref(self._pt))
                    dx = self._pt.x - self.cursor_target[0]
                    dy = self._pt.y - self.cursor_target[1]
                    if dx * dx + dy * dy > 36:  # >6px
                        self.until = max(self.until, time.time() + PAUSE_S)
                        self._release()
                # 2) Enter/F9 — длинная пауза (edge-trigger)
                for vk in (0x0D, 0x78):  # VK_RETURN, VK_F9
                    down = bool(u32.GetAsyncKeyState(vk) & 0x8000)
                    if vk == 0x0D:
                        if down and not enter_was:
                            self.until = max(self.until,
                                             time.time() + PANIC_KEY_S)
                            self._release()
                        enter_was = down
                    elif down:
                        self.until = max(self.until,
                                         time.time() + PANIC_KEY_S)
                        self._release()
                time.sleep(0.025)

        self._thr = threading.Thread(target=loop, daemon=True)
        self._thr.start()

    def stop(self):
        self._stop = True


u32 = ctypes.windll.user32


# ---------- живой цикл ----------

class LivePainter:
    def __init__(self, va, down, up):
        self.va = va
        self.down, self.up = down, up
        self.u32 = ctypes.windll.user32
        self.stats = {"strokes": 0, "ok": 0, "retry": 0, "fail": 0}

    def to_screen(self, pt, box):
        """pt в координатах маски -> экран. box=(x0,y0,pw,ph)."""
        x0, y0, pw, ph, mw, mh = box
        return (x0 + pt[0] / mw * pw, y0 + pt[1] / mh * ph)

    def grab_region(self, pts_screen, pad=6):
        xs = [p[0] for p in pts_screen]; ys = [p[1] for p in pts_screen]
        reg = (int(min(xs)) - pad, int(min(ys)) - pad,
               int(max(xs)) + pad, int(max(ys)) + pad)
        img = pd.grab(reg)
        return img, reg

    @staticmethod
    def expected_mask(pts_screen, reg):
        """Растеризовать ожидаемый штрих в маску региона (PIL)."""
        from PIL import Image, ImageDraw
        w = reg[2] - reg[0]; h = reg[3] - reg[1]
        im = Image.new("L", (max(w, 1), max(h, 1)), 0)
        d = ImageDraw.Draw(im)
        pts = [(x - reg[0], y - reg[1]) for x, y in pts_screen]
        if len(pts) >= 2:
            d.line(pts, fill=255, width=2)
        return np.asarray(im) > 0

    def draw_stroke(self, pts_screen, step_px=4.0, panic=None):
        """Штрих с геометрической верификацией: сравниваем фактический
        ink в регионе с растеризованным ожиданием (recall), а не просто
        'появились ли тёмные пиксели'."""
        if len(pts_screen) < 2:
            return False
        dense = [pts_screen[0]]
        acc = 0.0
        for a, b in zip(pts_screen, pts_screen[1:]):
            d = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
            acc += d
            if acc >= step_px:
                dense.append(b); acc = 0.0
        dense.append(pts_screen[-1])

        before, reg = self.grab_region(dense)
        if before is None:
            return False
        exp = self.expected_mask(dense, reg)
        if exp.sum() < 4:
            return False

        for attempt in range(2):
            if panic and panic.paused():
                time.sleep(0.3)
                return False
            self.u32.SetCursorPos(int(dense[0][0]), int(dense[0][1]))
            if panic:
                panic.cursor_target = (int(dense[0][0]), int(dense[0][1]))
            time.sleep(0.03)
            pd._send(self.down)
            time.sleep(0.05)
            px, py = dense[0]
            try:
                for x, y in dense[1:]:
                    if panic and panic.paused():
                        break  # перехват — прекращаем штрих
                    dx, dy = int(round(x - px)), int(round(y - py))
                    if dx or dy:
                        pd._send(MOUSEEVENTF_MOVE, dx, dy)
                        time.sleep(0.0012)
                    px, py = x, y
                    if panic:
                        panic.cursor_target = (int(px), int(py))
            finally:
                time.sleep(0.04)
                pd._send(self.up)  # watchdog: кнопка всегда вверх
            time.sleep(0.08)
            after, _ = self.grab_region(dense)
            if after is None:
                continue
            new_ink = (before.mean(axis=2) - after.mean(axis=2)) > 40
            hit = int((new_ink & exp).sum())
            recall = hit / max(int(exp.sum()), 1)
            if recall > 0.35 and hit > 3:
                return True
            if attempt == 0:
                self.stats["retry"] += 1
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-strokes", type=int, default=100000)
    ap.add_argument("--eps", type=float, default=0.008)
    ap.add_argument("--fx", type=float, default=0.04)
    ap.add_argument("--fy", type=float, default=0.08)
    ap.add_argument("--fw", type=float, default=0.44)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    mask = lineart_mask(PHOTO)
    strokes = contours_to_strokes(mask, eps_ratio=a.eps)
    print("mask", mask.shape, "strokes", len(strokes))
    if a.dry:
        print(json.dumps({"dry": True, "strokes": len(strokes)}))
        return 0

    w = find_paint()
    if not w:
        print(json.dumps({"verdict": "FAIL", "error": "no paint window"}))
        return 2
    hwnd = w["hwnd"]
    u32 = ctypes.windll.user32
    panic = Panic()
    panic.start()
    u32.SetForegroundWindow(hwnd)
    time.sleep(0.5)
    set_topmost(hwnd, True)
    try:
        # focus-клик по ЗАГОЛОВКУ (не по канвасу — не оставляет точки)
        wr = w["rect"]
        u32.SetCursorPos((wr[0] + wr[2]) // 2, wr[1] + 11)
        down0, up0 = pd._button_flags()
        pd._send(down0); time.sleep(0.05); pd._send(up0)
        time.sleep(0.4)
        fg = u32.GetForegroundWindow()
        print("foreground is paint:", fg == hwnd, hex(fg), hex(hwnd))
        c = get_canvas(hwnd)
        if not c:
            print(json.dumps({"verdict": "FAIL", "error": "no canvas"}))
            return 2
        mx = int((c[2] - c[0]) * 0.03); my = int((c[3] - c[1]) * 0.03)
        va = (c[0] + mx, c[1] + my, c[2] - mx, c[3] - my)
        W, H = va[2] - va[0], va[3] - va[1]
        mw, mh = mask.shape[1], mask.shape[0]
        pw = int(W * a.fw)
        ph = int(pw * mh / mw)
        if va[1] + int(H * a.fy) + ph > va[3] - 12:
            ph = va[3] - 12 - (va[1] + int(H * a.fy))
            pw = int(ph * mw / mh)
        box = (va[0] + int(W * a.fx), va[1] + int(H * a.fy), pw, ph, mw, mh)
        print("draw box", box)

        down, up = pd._button_flags()
        lp = LivePainter(va, down, up)
        t0 = time.perf_counter()

        for idx, (pts, seglen) in enumerate(strokes[: a.max_strokes]):
            if panic.paused():
                time.sleep(0.3)
                continue
            scr = [lp.to_screen(tuple(p), box) for p in pts]
            ok = lp.draw_stroke(scr, panic=panic)
            lp.stats["strokes"] += 1
            if ok:
                lp.stats["ok"] += 1
            else:
                lp.stats["fail"] += 1
            if idx % 25 == 0:
                el = time.perf_counter() - t0
                print(f"[{idx}/{len(strokes)}] ok={lp.stats['ok']} "
                      f"fail={lp.stats['fail']} {el:.0f}s", flush=True)

        el = time.perf_counter() - t0
        out = {"verdict": "PASS" if lp.stats["ok"] > 0 else "FAIL",
               "stats": lp.stats, "elapsed_s": round(el, 1),
               "box": box[:4]}
        print(json.dumps(out, ensure_ascii=False))
        STATE.write_text(json.dumps(out, ensure_ascii=False, indent=1))
        return 0 if out["verdict"] == "PASS" else 1
    finally:
        panic.stop()
        # ВСЕГДА: отпустить topmost и кнопку
        try:
            pd._send(0x0004); pd._send(0x0010)
        except Exception:
            pass
        set_topmost(hwnd, False)


if __name__ == "__main__":
    sys.exit(main())
