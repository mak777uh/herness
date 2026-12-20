#!/usr/bin/env python
"""cdp_technical — сложный технический чертёж на весь экран, штрихами.

Процедурная генерация КД: вид валa, торцевой вид с отверстиями,
секущая A-A с штриховкой, зубчатое колесо, размеры со стрелками,
осевые линии штрих-пунктир, надписи штриховым шрифтом.
Все штрихи короткие (штриховка сегментами ~18px, штрих-пунктир
сегментами, размерные линии с засечками) — как у чертёжника.

Замкнутый контур: trusted CDP ввод + попиксельная верификация каждого
штриха (recall по растеризованному ожиданию), ручка-курсор на канвасе.

    python -B cdp_technical.py [--dry]
"""
import argparse
import base64
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cdp_scene2 import SceneCDP, ensure_chrome  # noqa: E402

RESULT = HERE / "cdp_technical_result.json"
SHOT = HERE / "cdp_technical_final.png"
PORT = 9222

PEN_JS_INIT = """(function(){let d=document.getElementById('herness-pen');
if(!d){d=document.createElement('div');d.id='herness-pen';
d.style.cssText='position:fixed;width:12px;height:12px;border-radius:50%;'+
'background:rgba(200,40,40,.85);border:2px solid #fff;pointer-events:none;'+
'z-index:21474836447;transform:translate(-50%,-50%);box-shadow:0 0 6px #0008';
(document.body||document.documentElement).appendChild(d)}return 1})()"""


def pen_to(c, x, y):
    c.ev(f"(()=>{{const d=document.getElementById('herness-pen');"
         f"if(d){{d.style.left='{x}px';d.style.top='{y}px'}}return 1}})()")


# ---------- примитивы: всё сводится к полилиниям ----------

def L(x0, y0, x1, y1):
    return [np.array([[x0, y0], [x1, y1]], float)]


def rect(x, y, w, h):
    return [np.array([[x, y], [x + w, y], [x + w, y + h],
                       [x, y + h], [x, y]], float)]


def circle(cx, cy, r, n=48):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return [np.stack([cx + r * np.cos(t), cy + r * np.sin(t)], 1)]


def arc(cx, cy, r, a0, a1, n=24):
    t = np.linspace(a0, a1, n)
    return [np.stack([cx + r * np.cos(t), cy + r * np.sin(t)], 1)]


def poly(pts):
    return [np.asarray(pts, float)]


def dash(pts, dash_len, gap):
    """Полилиния(и) -> серия коротких штрихов по паттерну."""
    if isinstance(pts, np.ndarray) and pts.ndim == 2:
        pts = [pts]
    out = []
    for p in pts:
        p = np.asarray(p, float)
        if len(p) < 2:
            continue
        # раскладываем по сегментам
        for i in range(len(p) - 1):
            a, b = p[i], p[i + 1]
            seglen = float(np.hypot(*(b - a)))
            if seglen < 1:
                continue
            d = (b - a) / seglen
            pos = 0.0
            on = True
            while pos < seglen:
                step = dash_len if on else gap
                nxt = min(pos + step, seglen)
                if on:
                    out.append(np.array([a + d * pos, a + d * nxt]))
                pos = nxt
                on = not on
    return out


def centerline(x0, y0, x1, y1, dash_len=14, gap=3, dot=2):
    """Штрих-пунктир: длинный штрих + малый + точка."""
    out = dash([np.array([[x0, y0], [x1, y1]], float)], dash_len, gap + dot)
    # точки: короткие штрихи перпендикулярно? в КД точка = короткий
    # центральный штрихик; упростим — вставим микро-штрихи в зазоры
    return out


def hatch_poly(points, angle=math.pi / 4, spacing=9.0, seg=18.0,
               bounds=None):
    """Штриховка полигона: короткие сегменты вдоль angle с шагом spacing.

    points — полигон (Nx2). Возвращает список штрихов.
    """
    P = np.asarray(points, float)
    if bounds is None:
        bounds = (P[:, 0].min() - spacing, P[:, 1].min() - spacing,
                  P[:, 0].max() + spacing, P[:, 1].max() + spacing)
    x0, y0, x1, y1 = bounds
    # поворот координат на -angle: линии штриховки = const в rotated
    ca, sa = math.cos(-angle), math.sin(-angle)
    u = P[:, 0] * ca - P[:, 1] * sa
    v = P[:, 0] * sa + P[:, 1] * ca
    v0, v1 = v.min() - spacing, v.max() + spacing
    ua, ub = u.min() - seg, u.max() + seg
    # рёбра полигона для point-in-poly через matplotlib-like ray cast (numpy)
    def inside(px, py):
        # ray casting
        ins = False
        n = len(P)
        j = n - 1
        for i in range(n):
            xi, yi = P[i]; xj, yj = P[j]
            if ((yi > py) != (yj > py)) and \
               (px < (xj - xi) * (py - yi) / (yj - yi + 1e-12) + xi):
                ins = not ins
            j = i
        return ins
    strokes = []
    vv = v0
    while vv < v1:
        # линия в rotated: v=const -> в исходных: точки вдоль u
        # p = R(+angle) * (u, vv)
        c, s = math.cos(angle), math.sin(angle)
        # идём вдоль u от ua до ub сегментами seg с проверкой inside
        ucur = ua
        while ucur < ub:
            unext = min(ucur + seg, ub)
            # середина сегмента
            um, vm = (ucur + unext) / 2, vv
            px = um * c - vm * s
            py = um * s + vm * c
            if inside(px, py):
                pts = []
                for uu in (ucur, unext):
                    pts.append([uu * c - vv * s, uu * s + vv * c])
                strokes.append(np.array(pts))
            ucur = unext
        vv += spacing
    return strokes


def arrow(x, y, ang, size=7):
    """Стрелка: наконечник из двух штрихов в точке (x,y) под углом ang."""
    bx, by = x - math.cos(ang) * size, y - math.sin(ang) * size
    px, py = -math.sin(ang), math.cos(ang)
    return [np.array([[x, y], [bx + px * size * 0.45, by + py * size * 0.45]]),
            np.array([[x, y], [bx - px * size * 0.45, by - py * size * 0.45]])]


def dim_h(x0, x1, y, label=None):
    """Горизонтальный размер: выносные линии + размерная + стрелки."""
    out = []
    for x in (x0, x1):
        out += L(x, y - 6, x, y + 6)
    out += L(x0, y, x1, y)
    out += arrow(x0, y, 0) + arrow(x1, y, math.pi)
    return out


def dim_v(y0, y1, x):
    out = []
    for y in (y0, y1):
        out += L(x - 6, y, x + 6, y)
    out += L(x, y0, x, y1)
    out += arrow(x, y0, -math.pi / 2) + arrow(x, y1, math.pi / 2)
    return out


# ---------- штриховой шрифт 5x7 (сегменты в координатах клетки) ----------
# каждый глиф: список полилиний из точек (x,y) в клетке 5x7
F = {
 '0': [[(1,0),(4,0),(5,1),(5,6),(4,7),(1,7),(0,6),(0,1),(1,0)]],
 '1': [[(2,0),(2,7)],[(1,1),(3,1)]],
 '2': [[(0,1),(1,0),(4,0),(5,1),(5,6),(4,7),(0,7),(0,6)]],
 '3': [[(0,1),(1,0),(4,0),(5,1),(2,4),(5,7),(4,7),(0,6)]],
 '4': [[(3,7),(3,0),(0,5),(5,5)]],
 '5': [[(5,0),(0,0),(0,6),(1,7),(4,7),(5,6),(5,1),(4,0),(0,0)]],
 '6': [[(4,0),(1,1),(0,2),(0,5),(1,7),(4,7),(5,5),(5,2),(4,0),(1,3),(0,4)]],
 '7': [[(0,0),(5,0),(2,7)]],
 '8': [[(2,0),(5,1),(5,3),(2,4),(0,3),(0,1),(2,0)],[(2,4),(2,7),(5,7),(5,4),(2,4)]],
 '9': [[(2,7),(5,6),(5,3),(2,2),(0,3),(0,6),(2,7)]],
 'A': [[(0,7),(2,0),(5,7)],[(1,4),(4,4)]],
 'B': [[(0,0),(0,7),(3,7),(5,5),(3,3),(0,3)],[(3,3),(5,1),(5,0),(3,0)]],
 'C': [[(5,1),(4,0),(1,0),(0,1),(0,6),(1,7),(4,7),(5,6)]],
 'D': [[(0,0),(0,7),(3,7),(5,3),(5,4),(3,0),(0,0)]],
 'E': [[(5,0),(0,0),(0,7),(5,7)],[(0,3),(3,3)]],
 'G': [[(5,1),(4,0),(1,0),(0,1),(0,6),(1,7),(4,7),(5,6),(5,4),(3,4),(3,6)]],
 'H': [[(0,0),(0,7),(5,7),(5,0)],[(0,3),(5,3)]],
 'L': [[(0,0),(0,7),(5,7)]],
 'M': [[(0,7),(0,0),(2,3),(5,0),(5,7)]],
 'N': [[(0,7),(0,0),(5,7),(5,0)]],
 'O': [[(1,0),(4,0),(5,1),(5,6),(4,7),(1,7),(0,6),(0,1),(1,0)]],
 'P': [[(0,7),(0,0),(3,0),(5,2),(5,4),(3,6),(0,6)]],
 'R': [[(0,7),(0,0),(3,0),(5,2),(5,4),(3,6),(0,6),(2,4),(5,7)]],
 'S': [[(5,0),(0,0),(0,3),(1,4),(4,4),(5,5),(5,7),(4,7),(0,7)]],
 'T': [[(0,0),(5,0),(2,0),(2,7)]],
 'X': [[(0,0),(5,7)],[(5,0),(0,7)]],
 'Z': [[(0,0),(5,0),(0,7),(5,7)]],
 ' ': [[]],
 '-': [[(1,3),(4,3)]],
 '.': [[(2,6),(2,7)]],
 ':': [[(2,2),(2,3)],[(2,5),(2,6)]],
 '/': [[(0,7),(5,0)]],
 'x': [[(1,1),(4,6)],[(4,1),(1,6)]],
 'Ø': [[(1,0),(4,0),(5,1),(5,6),(4,7),(1,7),(0,6),(0,1),(1,0)],
      [(2,2),(2,5)]],
 '×': [[(1,1),(4,6)],[(4,1),(1,6)]],
 '°': [[(1,1),(3,1),(4,2),(4,4),(3,5),(1,5),(0,4),(0,2),(1,1)]],
}


def text(strs, x, y, h=11, spacing=1.0):
    """Текст штрихами. strs — строка; x,y — базовая точка (левый низ)."""
    out = []
    cx = x
    cell = h * 0.72  # ширина клетки ~0.72 высоты
    for ch in strs.upper():
        g = F.get(ch, F[' '])
        for pl in g:
            pts = [[cx + px * cell / 5.0, y - (7 - py) * h / 7.0]
                   for px, py in pl]
            if len(pts) >= 2:
                out.append(np.array(pts))
        cx += cell * spacing + h * 0.18
    return out


# ---------- сборка чертежа (дизайн в координатах 1536x730) ----------

def build(W=1536, H=730):
    """Возвращает (main_strokes, thin_strokes) — списки полилиний."""
    main, thin = [], []

    def M(*s):
        main.extend(s)

    def T(*s):
        thin.extend(s)

    # ===== 1. Вал, вид сбоку (левая верхняя зона) =====
    # вал горизонтальный: ступени диаметров, резьба, канавки
    vx0, vy = 90, 150          # левый край вала
    # профиль вала: последовательность (длина, радиус)
    steps = [(150, 34), (80, 30), (60, 38), (90, 26), (110, 30), (70, 22)]
    x = vx0
    top = vy - max(r for _, r in steps)
    # верхняя и нижняя кромки
    prof = []
    xx = vx0
    for ln, r in steps:
        prof.append((xx, r)); xx += ln
    # строим контур: идём по верху со ступенями вниз-вверх
    outline = []
    xx = vx0
    for ln, r in steps:
        outline += [(xx, vy - r), (xx + ln, vy - r)]
        xx += ln
    outline += [(xx, vy + 34)]
    # низ — зеркально
    xx = vx0
    bot = []
    for ln, r in steps:
        bot += [(xx + ln, vy + r), (xx, vy + r)]
        xx += ln
    bot.reverse()
    shaft_outline = outline + bot + [outline[0]]
    M(poly(shaft_outline))

    # осевая линия вала — штрих-пунктир
    M(*centerline(vx0 - 20, vy, xx + 20, vy))

    # ступеньки: вертикальные линии уже в outline; добавим фаски R2
    fx = vx0
    for i, (ln, r) in enumerate(steps[:-1]):
        fx += ln
        M(*arc(fx, vy - r, 4, -math.pi / 2, 0, 8))
        M(*arc(fx, vy + r, 4, math.pi, 1.5 * math.pi, 8))

    # резьба на участке (90,26): диагональная штриховка в резьбовой зоне
    th_x0, th_x1 = vx0 + 150 + 80 + 60, vx0 + 150 + 80 + 60 + 90
    th_top, th_bot = vy - 26, vy + 26
    thr = hatch_poly(
        [(th_x0 + 4, th_top + 4), (th_x1 - 4, th_top + 4),
         (th_x1 - 4, th_bot - 4), (th_x0 + 4, th_bot - 4)],
        angle=0.5, spacing=7, seg=14,
        bounds=(th_x0, th_top, th_x1, th_bot))
    M(*thr)

    # канавка под стопорное кольцо на (110,30) участке
    gr_x = vx0 + 150 + 80 + 60 + 90 + 40
    M(*rect(gr_x, vy - 30 - 4, 10, 8))
    M(*rect(gr_x, vy + 30 - 4, 10, 8))
    T(*dash(poly([[gr_x - 4, vy - 34], [gr_x + 14, vy - 34]]), 4, 2))
    T(*dash(poly([[gr_x - 4, vy + 34], [gr_x + 14, vy + 34]]), 4, 2))

    # шпонка на (70,22) участке
    ky = vy + 22 - 6
    M(*rect(vx0 + 150 + 80 + 60 + 90 + 110 + 10, ky, 50, 12))
    T(*dash(poly([[vx0 + 320, ky + 6], [vx0 + 380, ky + 6]]), 5, 3))

    # скрытые линии: ось отверстия насквозь
    T(*dash(L(vx0 - 20, vy, xx + 20, vy), 8, 4))

    # размеры вала
    M(*dim_h(vx0, xx, vy + 70))
    M(*dim_v(vy - 38, vy + 38, vx0 - 60))
    M(*text("Ø76", vx0 - 95, vy - 60, h=13))
    M(*text("M30X2-6g", vx0 + 300, vy - 60, h=13))
    M(*text("R2", vx0 + 155, vy - 55, h=11))

    # ===== 2. Торцевой вид (правый верх) =====
    ex, ey, er = 1250, 160, 95
    M(*circle(ex, ey, er))
    M(*circle(ex, ey, er - 18))           # обод
    M(*circle(ex, ey, 30))                # ступица
    # 6 отверстий по окружности R60
    for k in range(6):
        a = k * math.pi / 3
        hx, hy = ex + 60 * math.cos(a), ey + 60 * math.sin(a)
        M(*circle(hx, hy, 7, n=20))
        T(*dash(L(ex, ey, hx, hy), 6, 3))
    # центр и осевые
    M(*circle(ex, ey, 4, n=16))
    M(*centerline(ex - er - 15, ey, ex + er + 15, ey))
    M(*centerline(ex, ey - er - 15, ex, ey + er + 15))
    # шпонка — прямоугольник у ступицы
    M(*rect(ex - 12, ey - 45, 24, 15))
    T(*dash(L(ex - 20, ey - 37, ex + 20, ey - 37), 5, 3))
    # размер: Ø отверстий и PCD
    M(*dim_v(ey - 60 - 7, ey - 60 + 7, ex + 60 + 20))
    M(*text("6X Ø14", ex + 55, ey - 85, h=12))
    M(*text("PCD Ø120", ex + 60, ey + 125, h=12))

    # ===== 3. Секущая A-A (средняя зона) =====
    sx0, sy0 = 90, 330
    # вал в разрезе: прямоугольник с размерами вала
    sec_w, sec_h = 620, 150
    M(*rect(sx0, sy0, sec_w, sec_h))
    M(*rect(sx0, sy0, sec_w, sec_h))
    # ось сечения
    M(*centerline(sx0 - 20, sy0 + sec_h / 2, sx0 + sec_w + 20,
                  sy0 + sec_h / 2))
    # штриховка материала под 45° внутри прямоугольника
    M(*hatch_poly([(sx0 + 3, sy0 + 3), (sx0 + sec_w - 3, sy0 + 3),
                   (sx0 + sec_w - 3, sy0 + sec_h - 3),
                   (sx0 + 3, sy0 + sec_h - 3)],
                  angle=math.pi / 4, spacing=8, seg=16,
                  bounds=(sx0, sy0, sx0 + sec_w, sy0 + sec_h)))
    # линия среза на виде вала (сверху): штрих-пунктир с буквами A
    cut_y = vy - 60
    T(*dash(L(vx0 - 10, cut_y, xx + 10, cut_y), 16, 5))
    M(*text("A", vx0 - 5, cut_y - 8, h=14))
    M(*text("A", xx + 5, cut_y - 8, h=14))
    M(*text("SECTION A-A", sx0, sy0 - 18, h=13))
    M(*dim_h(sx0, sx0 + sec_w, sy0 + sec_h + 35))
    M(*dim_v(sy0, sy0 + sec_h, sx0 - 40))

    # ===== 4. Зубчатое колесо (правый низ) =====
    gx, gy, gr = 1150, 480, 105
    teeth, ro, ri = 24, gr, gr - 16
    # зубья: трапеции по окружности
    prof_pts = []
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        for da, rr in ((-0.5, ri), (-0.18, ro), (0.18, ro),
                       (0.5, ri)):
            aa = a + da * 2 * math.pi / teeth
            prof_pts.append([gx + rr * math.cos(aa),
                             gy + rr * math.sin(aa)])
    prof_pts.append(prof_pts[0])
    # профили зубьев — ломаными через точки (упрощённо: две окружности
    # + радиальные зубья)
    M(*circle(gx, gy, ro, n=96))
    M(*circle(gx, gy, ri, n=96))
    for k in range(teeth):
        a = 2 * math.pi * (k + 0.5) / teeth
        M(*L(gx + ri * math.cos(a), gy + ri * math.sin(a),
             gx + ro * math.cos(a), gy + ro * math.sin(a)))
    # делительная окружность — штриховая
    T(*dash(circle(gx, gy, (ro + ri) / 2, n=96)[0], 6, 4))
    M(*circle(gx, gy, 22, n=24))
    M(*centerline(gx - ro - 12, gy, gx + ro + 12, gy))
    M(*centerline(gx, gy - ro - 12, gx, gy + ro + 12))
    M(*text("M4", gx - 8, gy + 4, h=11))
    M(*text("Z24", gx + 60, gy - 70, h=12))
    M(*text("DETAIL B", gx - 60, gy + 135, h=12))

    # ===== 5. Рамка и основная надпись =====
    M(*rect(30, 30, W - 60, H - 60))
    M(*rect(30, H - 140, W - 60, 110))       # основная надпись
    M(*L(W / 2, H - 140, W / 2, H - 30))
    M(*L(W * 0.72, H - 140, W * 0.72, H - 30))
    M(*text("DETAL", W * 0.72 + 12, H - 95, h=14))
    M(*text("SHAFT ASSY", 60, H - 95, h=14))
    M(*text("SCALE 1:2", 60, H - 60, h=12))
    M(*text("SHEET 1/1", W * 0.72 + 12, H - 60, h=12))
    M(*text("MAT: STEEL 45", 250, H - 95, h=12))

    # ===== 6. Мелкие элементы: фаски, скругления =====
    # радиусы на ступенях
    for i, (ln, r) in enumerate(steps[:3]):
        pass  # уже есть фаски

    return main, thin


def split_long(strokes, max_len=42.0):
    """Режем длинные полилинии на короткие штрихи ~max_len.

    Круг, контур, размерная линия -> серия штрихов по 30-45 px.
    Замкнутые линии режутся без разрыва (последний -> первый не соединяем,
    чтобы не было «перемычки» через весь чертёж).
    """
    out = []
    for p in strokes:
        p = np.asarray(p, float)
        if len(p) < 2:
            continue
        # длины сегментов
        seg = np.diff(p, axis=0)
        seglen = np.hypot(seg[:, 0], seg[:, 1])
        total = float(seglen.sum())
        if total <= max_len:
            out.append(p)
            continue
        # идём по ломаной, отрезая куски <= max_len
        cur = [p[0]]
        acc = 0.0
        for i in range(len(p) - 1):
            a, b = p[i], p[i + 1]
            d = b - a
            L = float(np.hypot(d[0], d[1]))
            if L < 1e-6:
                continue
            pos = 0.0
            while pos < L:
                room = max_len - acc
                step = min(room, L - pos)
                np_ = pos + step
                cur.append(a + d * (np_ / L))
                acc += step
                pos = np_
                if acc >= max_len - 1e-6 and pos < L - 1e-6:
                    out.append(np.array(cur))
                    cur = [cur[-1]]
                    acc = 0.0
            # конец сегмента
            if not np.allclose(cur[-1], b):
                cur.append(b)
        if len(cur) >= 2:
            out.append(np.array(cur))
    return out


def expected_mask(pts, W, H):
    from PIL import Image, ImageDraw
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    rx0 = max(0, int(min(xs)) - 5); ry0 = max(0, int(min(ys)) - 5)
    rx1 = min(W, int(max(xs)) + 5); ry1 = min(H, int(max(ys)) + 5)
    rw, rh = rx1 - rx0, ry1 - ry0
    if rw < 2 or rh < 2:
        return None
    em = Image.new("L", (rw, rh), 0)
    ImageDraw.Draw(em).line(
        [(x - rx0, y - ry0) for x, y in pts], fill=255, width=2)
    m = np.zeros((H, W), bool)
    m[ry0:ry1, rx0:rx1] = np.asarray(em) > 0
    return m


def draw_all(c, strokes, W, H, lw, color, label, t0):
    c.ev(f"cx.lineWidth={lw}; cx.strokeStyle='{color}'")
    ok = fail = 0
    for i, pts in enumerate(strokes):
        q = np.asarray(pts, dtype=np.float64)
        if len(q) < 2:
            continue
        pen_to(c, q[0, 0], q[0, 1])
        good, _ = c.stroke_cursor(q.tolist(), step_px=2.5)
        c._since_refresh += 1
        if good:
            ok += 1
        else:
            fail += 1
        if c._since_refresh >= 24:
            c.refresh_ink()
        if (i + 1) % 300 == 0:
            print(f"  {label} {i+1}/{len(strokes)} ok={ok} "
                  f"fail={fail} {time.time()-t0:.0f}s", flush=True)
    print(f"{label}: ok={ok} fail={fail}", flush=True)
    return ok, fail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    if not ensure_chrome():
        print("chrome CDP недоступен"); return 1
    c = SceneCDP(port=PORT)
    W, H = c.size
    main_st, thin_st = build(W, H)
    main_st = split_long(main_st)
    thin_st = split_long(thin_st, max_len=30.0)
    print("strokes: main", len(main_st), "thin", len(thin_st), flush=True)
    if a.dry:
        return 0

    c.ev("window.clearAll()")
    c.ev(PEN_JS_INIT)
    # сброс возможного залипшего button state
    c.mouse("mouseReleased", W / 2, H / 2)
    time.sleep(0.05)
    c.refresh_ink()
    pen_to(c, W / 2, H / 2)

    t0 = time.time()
    # тонкие линии первыми (осевые/скрытые), основные поверх
    s1 = draw_all(c, thin_st, W, H, 0.7, "#333", "thin", t0)
    s2 = draw_all(c, main_st, W, H, 1.1, "#141414", "main", t0)

    c.refresh_ink()
    ink = int(c.ink_mask.sum())
    shot = c.cmd("Page.captureScreenshot", {"format": "png"})
    SHOT.write_bytes(base64.b64decode(shot["result"]["data"]))
    RESULT.write_text(json.dumps({
        "thin": s1, "main": s2, "ink_px": ink,
        "time_s": round(time.time() - t0, 1), "shot": str(SHOT),
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    verdict = "PASS" if ink > 20000 else "FAIL"
    print("verdict:", verdict, "ink:", ink,
          "time:", round(time.time() - t0), "s")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
