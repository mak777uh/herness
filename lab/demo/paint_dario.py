#!/usr/bin/env python
"""Paint: Дарио Амодеи и его конь — детальная сцена на чистом холсте.

Стадии:
  0) Ctrl+N новый таб, палитра
  1) лошадь (коричневый): контур, ноги, грива, хвост, штриховка
  2) человек (костюм индиго, кожа золотистый): фигура, лицо, жест к лошади
  3) земля + трава
  4) подписи Text-инструментом: "Dario Amodei" и строка кода

Запуск: python -B paint_dario.py [--from N]
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import paint_draw as pd  # noqa: E402
import agent  # noqa: E402
import av_perception  # noqa: E402

STATE = Path(__file__).with_name("paint_dario_state.json")
HWND = 4785930


def line(x0, y0, x1, y1, n=2):
    return [(x0 + (x1 - x0) * i / max(1, n - 1),
             y0 + (y1 - y0) * i / max(1, n - 1)) for i in range(n)]


def poly(pts, close=False):
    out = []
    seq = pts + ([pts[0]] if close else [])
    for a, b in zip(seq, seq[1:]):
        out += line(a[0], a[1], b[0], b[1])[:-1]
    out.append(seq[-1])
    return out


def ctrl_n():
    """Ctrl+N — новая вкладка Paint."""
    KI = ctypes.c_ushort

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", KI), ("wScan", KI), ("dwFlags", ctypes.c_ulong),
                    ("time", ctypes.c_ulong),
                    ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

    class INPUTUNION(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("union", INPUTUNION)]

    u32 = ctypes.windll.user32
    for vk, up in ((0x11, False), (0x4E, False), (0x4E, True), (0x11, True)):
        i = INPUT(1, INPUTUNION(KEYBDINPUT(vk, 0, 2 if up else 0, 0, None)))
        u32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))
        time.sleep(0.05)


def find_paint_hwnd():
    res = []
    u32 = ctypes.windll.user32
    WCB = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def cb(h, _):
        if u32.IsWindowVisible(h):
            n = u32.GetWindowTextLengthW(h)
            b = ctypes.create_unicode_buffer(n + 1)
            u32.GetWindowTextW(h, b, n + 1)
            if "paint" in b.value.lower():
                res.append(int(h))
        return True
    u32.EnumWindows(WCB(cb), 0)
    return res[-1] if res else None


def get_canvas(hwnd):
    for it in av_perception.subtree(hwnd, max_elems=900):
        if it["ct"] == "Group" and "холст" in (it.get("name") or ""):
            return it["rect"]
    return None


def set_color(name):
    """Клик по ListItem палитры -> Цвет 1."""
    for it in av_perception.subtree(HWND, max_elems=2000):
        if it["ct"] == "ListItem" and it.get("name") == name:
            r = it["rect"]
            agent.send_click((r[0] + r[2]) // 2, (r[1] + r[3]) // 2)
            time.sleep(0.3)
            return True
    print("color not found:", name)
    return False


def color1():
    for it in av_perception.subtree(HWND, max_elems=2000):
        if it["ct"] == "RadioButton" and (it.get("name") or "").startswith("Цвет 1"):
            return it["name"]
    return None


class Painter:
    def __init__(self, va):
        self.va = va
        self.moves = 0
        self.down, self.up = pd._button_flags()

    def X(self, f): return self.va[0] + int((self.va[2] - self.va[0]) * f)

    def Y(self, f): return self.va[1] + int((self.va[3] - self.va[1]) * f)

    def P(self, fx, fy): return (self.X(fx), self.Y(fy))

    def stroke(self, pts, delay=0.006):
        if len(pts) < 2:
            return
        self.moves += pd.stroke(pts, self.down, self.up, step_delay=delay)

    def line(self, x0, y0, x1, y1, n=2, delay=0.006):
        self.stroke(line(x0, y0, x1, y1, n), delay)

    def path(self, pts, delay=0.006):
        self.stroke(pts, delay)

    def poly(self, pts, close=False, delay=0.006):
        self.stroke(poly(pts, close), delay)

    def arc(self, cx, cy, rx, ry, a0, a1, n=40, delay=0.006):
        self.stroke(pd.arc(cx, cy, rx, ry, a0, a1, n), delay)

    def hatch(self, x0, y0, x1, y1, angle_deg=45, gap=14, length=None):
        """Штриховка внутри прямоугольника (screen coords)."""
        a = math.radians(angle_deg)
        ca, sa = math.cos(a), math.sin(a)
        diag = math.hypot(x1 - x0, y1 - y0)
        ln = length or diag
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        k = -diag
        while k < diag:
            px, py = cx + k * ca - (ln / 2) * (-sa), cy + k * sa - (ln / 2) * ca
            # упростим: штрих вдоль direction (ca,sa) длиной ln через точку смещения
            mx, my = cx + k * (-sa), cy + k * ca
            x_s, y_s = mx - (ln / 2) * ca, my - (ln / 2) * sa
            x_e, y_e = mx + (ln / 2) * ca, my + (ln / 2) * sa
            self.line(x_s, y_s, x_e, y_e, n=2, delay=0.003)
            k += gap


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="frm", type=int, default=0)
    a = ap.parse_args()

    global HWND
    HWND = find_paint_hwnd() or HWND

    if a.frm <= 0:
        ctrl_n()
        time.sleep(0.8)
        # фокус на окно
        u32 = ctypes.windll.user32
        u32.SetForegroundWindow(HWND)
        time.sleep(0.3)
    else:
        u32 = ctypes.windll.user32
        u32.SetForegroundWindow(HWND)
        time.sleep(0.3)

    c = get_canvas(HWND)
    if not c:
        print(json.dumps({"verdict": "FAIL", "error": "no canvas"}))
        return 2
    mx = int((c[2] - c[0]) * 0.03); my = int((c[3] - c[1]) * 0.03)
    va = (c[0] + mx, c[1] + my, c[2] - mx, c[3] - my)
    p = Painter(va)
    print("canvas", va, "hwnd", HWND)

    state = {"done": []}
    if STATE.exists():
        state = json.loads(STATE.read_text(encoding="utf-8"))
    done = set(state.get("done", []))
    t0 = time.perf_counter()

    def mark(n):
        done.add(n)
        STATE.write_text(json.dumps({"done": sorted(done)}), encoding="utf-8")
        print("stage", n, "done", round(time.perf_counter() - t0, 1), "s", flush=True)

    u32.SetCursorPos(*[(va[0] + va[2]) // 2, (va[1] + va[3]) // 2])
    pd._send(p.down); time.sleep(0.05); pd._send(p.up); time.sleep(0.3)

    # ---------- СТАДИЯ 1: ЛОШАДЬ (коричневый) ----------
    if 1 not in done and a.frm <= 1:
        set_color("Коричневый")
        # ключевые точки в долях канваса: морда(0.455,0.52) ... круп(0.85,0.36)
        # голова+шея: контур одной плавной линией
        head_neck = [
            p.P(0.470, 0.560),   # кончик морды
            p.P(0.452, 0.540),   # ноздря/верх губы
            p.P(0.458, 0.505),   # переносица
            p.P(0.482, 0.470),   # лоб
            p.P(0.500, 0.415),   # перед глазами
            p.P(0.512, 0.360),   # макушка/ухо база
            p.P(0.545, 0.330),   # верх шеи (грива линия)
            p.P(0.600, 0.325),   # холка
            p.P(0.680, 0.330),   # спина
            p.P(0.780, 0.340),   # круп
            p.P(0.845, 0.400),   # задняя точка крупа
            p.P(0.845, 0.480),   # зад бедра
            p.P(0.800, 0.545),   # живот сзади
            p.P(0.700, 0.575),   # живот
            p.P(0.600, 0.580),   # низ груди
            p.P(0.545, 0.540),   # горло/шея низ
            p.P(0.520, 0.590),   # нижняя челюсть
            p.P(0.495, 0.585),   # подбородок
        ]
        # сгладим head_neck: добавим промежуточные точки
        smooth = []
        for i in range(len(head_neck) - 1):
            a_, b_ = head_neck[i], head_neck[i + 1]
            for t in (0, 0.33, 0.66):
                smooth.append((a_[0] + (b_[0] - a_[0]) * t,
                               a_[1] + (b_[1] - a_[1]) * t))
        smooth.append(head_neck[-1])
        p.path(smooth, delay=0.005)

        # ухо
        p.poly([p.P(0.508, 0.345), p.P(0.500, 0.285), p.P(0.525, 0.330)], delay=0.005)
        # глаз
        p.arc(*p.P(0.492, 0.385), 7, 5, 0, 360, n=20, delay=0.004)
        # ноздря
        p.arc(*p.P(0.460, 0.545), 5, 4, 0, 360, n=14, delay=0.004)
        # рот: линия от ноздри вниз
        p.line(*p.P(0.458, 0.560), *p.P(0.480, 0.572), n=8, delay=0.004)

        # ноги: 4 шт, двойные контуры (ближние/дальние)
        legs = [
            # передняя ближняя: плечо->колено->путо->копыто
            [(0.585, 0.560), (0.580, 0.650), (0.572, 0.720), (0.568, 0.755)],
            # передняя дальняя (чуть сзади)
            [(0.615, 0.565), (0.615, 0.660), (0.618, 0.720), (0.620, 0.755)],
            # задняя ближняя: бедро->скак->путо->копыто (изгиб)
            [(0.775, 0.555), (0.800, 0.620), (0.795, 0.690), (0.790, 0.755)],
            # задняя дальняя
            [(0.745, 0.560), (0.760, 0.630), (0.755, 0.700), (0.748, 0.755)],
        ]
        for leg in legs:
            pts = [p.P(*q) for q in leg]
            p.path(pts, delay=0.005)
            # вторая сторона ноги (толщина)
            off = [ (x + 9, y) for x, y in pts ]
            p.path(off, delay=0.005)
            # копыто: короткая горизонталь
            hx, hy = pts[-1]
            p.line(hx - 4, hy, hx + 12, hy, n=6, delay=0.004)

        # хвост: от крупа вниз-влево с изгибом
        tail = [p.P(0.850, 0.380), p.P(0.875, 0.450), p.P(0.870, 0.540),
                p.P(0.850, 0.610), p.P(0.835, 0.650)]
        p.path(tail, delay=0.006)
        p.path([(x + 7, y) for x, y in tail], delay=0.006)

        # грива: зубчатая линия вдоль шеи (внутренняя граница)
        mane_pts = []
        for i in range(14):
            t = i / 13
            bx = 0.505 + (0.625 - 0.505) * t
            by = 0.345 + (0.330 - 0.345) * t
            # зубцы вниз от хребта
            zig = 10 + 6 * math.sin(i * 2.1)
            mane_pts.append(p.P(bx + 0.008, by + 0.010 + zig / 900))
            mane_pts.append(p.P(bx + 0.016, by + 0.014 + zig / 900))
        p.path(mane_pts, delay=0.004)

        # штриховка корпуса: под брюхом и на крупе
        set_color("Темно-красный")
        # под животом
        for i in range(7):
            fx = 0.60 + i * 0.035
            p.line(*p.P(fx, 0.565), *p.P(fx + 0.01, 0.590), n=4, delay=0.003)
        # круп/задняя нога штриховка
        p.hatch(*p.P(0.72, 0.40), *p.P(0.83, 0.53), angle_deg=60, gap=12, length=40)
        # шея тень
        p.hatch(*p.P(0.52, 0.40), *p.P(0.60, 0.50), angle_deg=100, gap=10, length=36)
        mark(1)

    # ---------- СТАДИЯ 2: ЧЕЛОВЕК ----------
    if 2 not in done and a.frm <= 2:
        # костюм — индиго
        set_color("Индиго")
        # торс: плечи->талия (человек лицом вправо к лошади)
        torso = [
            p.P(0.150, 0.430),  # левое плечо (спина)
            p.P(0.225, 0.415),  # правое плечо
            p.P(0.250, 0.470),  # правая ключица/грудь
            p.P(0.240, 0.570),  # талия справа
            p.P(0.165, 0.575),  # талия слева
            p.P(0.140, 0.500),  # левый бок
        ]
        p.poly(torso, close=True, delay=0.005)
        # лацкан/полы пиджака
        p.line(*p.P(0.225, 0.430), *p.P(0.195, 0.540), n=10, delay=0.004)
        p.line(*p.P(0.165, 0.445), *p.P(0.185, 0.545), n=10, delay=0.004)
        # ноги брюк
        p.poly([p.P(0.170, 0.575), p.P(0.200, 0.575), p.P(0.196, 0.720),
                p.P(0.172, 0.720)], close=True, delay=0.005)
        p.poly([p.P(0.215, 0.575), p.P(0.242, 0.575), p.P(0.246, 0.720),
                p.P(0.222, 0.720)], close=True, delay=0.005)
        # туфли
        p.line(*p.P(0.168, 0.720), *p.P(0.200, 0.720), n=6, delay=0.003)
        p.line(*p.P(0.218, 0.720), *p.P(0.250, 0.720), n=6, delay=0.003)
        # рука к лошади (правая, тянется вправо-вверх)
        arm = [p.P(0.245, 0.450), p.P(0.300, 0.470), p.P(0.350, 0.500),
               p.P(0.390, 0.505)]
        p.path(arm, delay=0.005)
        p.path([(x + 8, y + 2) for x, y in arm], delay=0.005)
        # кисть
        p.arc(*arm[-1], 10, 8, 0, 360, n=18, delay=0.004)
        # левая рука вниз
        larm = [p.P(0.155, 0.450), p.P(0.140, 0.540), p.P(0.150, 0.620)]
        p.path(larm, delay=0.005)
        p.path([(x - 8, y) for x, y in larm], delay=0.005)

        # рубашка+галстук (светло-серый/золотистый)
        set_color("Светло-серый")
        p.poly([p.P(0.195, 0.430), p.P(0.222, 0.432), p.P(0.212, 0.520),
                p.P(0.200, 0.520)], close=True, delay=0.004)
        # шея
        set_color("Золотистый")
        p.line(*p.P(0.205, 0.400), *p.P(0.212, 0.435), n=6, delay=0.003)
        # голова (профиль 3/4, лицом вправо)
        head = [
            p.P(0.185, 0.365),  # затылок
            p.P(0.215, 0.355),  # макушка
            p.P(0.238, 0.365),  # лоб
            p.P(0.248, 0.395),  # переносица
            p.P(0.245, 0.415),  # кончик носа
            p.P(0.232, 0.428),  # верх губы
            p.P(0.228, 0.445),  # подбородок
            p.P(0.205, 0.452),  # нижняя челюсть
            p.P(0.185, 0.440),  # шея спереди
        ]
        p.poly(head, close=True, delay=0.004)
        # глаз
        p.line(*p.P(0.222, 0.398), *p.P(0.236, 0.396), n=4, delay=0.003)
        # бровь
        p.line(*p.P(0.220, 0.385), *p.P(0.238, 0.383), n=4, delay=0.003)
        # волосы (черный)
        set_color("Черный")
        p.poly([p.P(0.180, 0.370), p.P(0.210, 0.345), p.P(0.240, 0.360),
                p.P(0.235, 0.378), p.P(0.200, 0.372)], close=True, delay=0.004)
        # галстук (темно-красный)
        set_color("Темно-красный")
        p.poly([p.P(0.208, 0.435), p.P(0.220, 0.437), p.P(0.216, 0.490),
                p.P(0.204, 0.490)], close=True, delay=0.004)
        p.poly([p.P(0.204, 0.490), p.P(0.216, 0.490), p.P(0.210, 0.525),
                p.P(0.200, 0.520)], close=True, delay=0.004)
        mark(2)

    # ---------- СТАДИЯ 3: ЗЕМЛЯ ----------
    if 3 not in done and a.frm <= 3:
        set_color("Сизый")
        gy = 0.745
        p.line(*p.P(0.04, gy), *p.P(0.96, gy), n=60, delay=0.003)
        # травка
        set_color("Зеленый")
        for i in range(24):
            fx = 0.05 + i * 0.038
            hgt = 0.012 + 0.008 * math.sin(i * 1.7)
            p.line(*p.P(fx, gy), *p.P(fx + 0.006, gy - hgt), n=3, delay=0.002)
        mark(3)

    # ---------- СТАДИЯ 4: ПОДПИСИ ----------
    if 4 not in done and a.frm <= 4:
        # Text tool
        agent.send_click(353, 89)  # кнопка 'Текст'
        time.sleep(0.5)
        # клик на холст -> текстовый бокс
        agent.send_click(*p.P(0.05, 0.80))
        time.sleep(0.3)
        agent.type_text(*p.P(0.05, 0.80), "Dario Amodei", cps=22)
        time.sleep(0.3)
        # код рядом (справа внизу)
        agent.send_click(*p.P(0.55, 0.86))
        time.sleep(0.3)
        agent.type_text(*p.P(0.55, 0.86),
                        "anthropic.messages.create()", cps=22)
        time.sleep(0.3)
        # клик в пустое место — зафиксировать текст
        agent.send_click(*p.P(0.5, 0.30))
        time.sleep(0.4)
        mark(4)

    # verify: скриншот области
    time.sleep(0.5)
    region = (va[0] - 10, va[1] - 10, va[2] + 10, va[3] + 10)
    after = pd.grab(region)
    ink = pd.ink_count(after) if after is not None else -1
    out = {"verdict": "PASS" if ink > 5000 else "UNKNOWN",
           "draw_s": round(time.perf_counter() - t0, 1), "moves": p.moves,
           "ink": ink, "stages": sorted(done)}
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
