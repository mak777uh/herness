"""mosaic_render — экран как код: half-block truecolor мозаик + ANSI + inkmap.

Каждая ячейка терминала = 2 субпикселя по вертикали (верхний = fg,
нижний = bg). PNG-выход рисует ячейки как блоки — выглядит как
настоящий терминальный рендер. ANSI-выход — escape-поток для
Windows Terminal/WezTerm. inkmap — текстовая карта для агента.

Usage: python mosaic_render.py in.png [--cols 160] [--cell 8x16] [-o outbase]
"""
import argparse
import sys

import numpy as np
from PIL import Image


def load_rgb(path):
    return np.array(Image.open(path).convert("RGB"))


def mosaic_arrays(img, cols):
    """img HxWx3 -> cells: top/bottom subpixel colors per cell."""
    h, w, _ = img.shape
    # ячейка ~2x выше ширины (пропорция знакоместа)
    rows = max(1, int(round(h / w * cols * 0.5)))
    small = np.array(
        Image.fromarray(img).resize((cols, rows * 2), Image.LANCZOS))
    top = small[0::2]
    bot = small[1::2]
    return top, bot, cols, rows


def render_png(top, bot, cols, rows, cell_w=8, cell_h=16, out="mosaic.png"):
    """Рисуем ячейки: верхняя половина cell = top-цвет, нижняя = bot."""
    hh = cell_h // 2
    canvas = np.zeros((rows * cell_h, cols * cell_w, 3), dtype=np.uint8)
    for y in range(rows):
        for half, src in ((0, top[y]), (1, bot[y])):
            blk = np.broadcast_to(
                src[None, :, :], (hh, cols, 3)).copy()
            blk = np.repeat(blk, cell_w, axis=1)            # (hh, cols*cw, 3)
            canvas[y * cell_h + half * hh:
                  y * cell_h + (half + 1) * hh] = blk
    Image.fromarray(canvas).save(out)
    return out


def render_ansi(top, bot, out="mosaic.ans"):
    lines = []
    for y in range(top.shape[0]):
        s = []
        for x in range(top.shape[1]):
            t, b = top[y, x], bot[y, x]
            s.append(f"\x1b[38;2;{t[0]};{t[1]};{t[2]}m"
                     f"\x1b[48;2;{b[0]};{b[1]};{b[2]}m▀")
        lines.append("".join(s) + "\x1b[0m")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return out


def render_inkmap(img, cols=118, rows=46):
    g = np.array(Image.fromarray(img).convert("L"))
    mean = float(g.mean())
    thresh = mean * 3.2 if mean < 128 else 170
    ink = (g > thresh) if mean < 128 else (g < thresh)
    h, w = ink.shape
    ch, cw = max(1, h // rows), max(1, w // cols)
    chars = " .:-=+*#%@"
    out = []
    for y in range(rows):
        line = ""
        for x in range(cols):
            d = float(ink[y * ch:(y + 1) * ch, x * cw:(x + 1) * cw].mean())
            line += chars[min(9, int(d * 40))] if d > 0.015 else " "
        out.append(line.rstrip())
    return "\n".join(out), mean, thresh


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("png")
    ap.add_argument("--cols", type=int, default=160)
    ap.add_argument("--cell", default="8x16")
    ap.add_argument("-o", "--out", default=None)
    a = ap.parse_args()
    cw, ch = (int(v) for v in a.cell.split("x"))
    base = a.out or a.png.rsplit(".", 1)[0] + "_mosaic"
    img = load_rgb(a.png)
    top, bot, cols, rows = mosaic_arrays(img, a.cols)
    p_png = render_png(top, bot, cols, rows, cw, ch, base + ".png")
    p_ans = render_ansi(top, bot, base + ".ans")
    ink, mean, thr = render_inkmap(img)
    with open(base + ".ink.txt", "w", encoding="utf-8") as f:
        f.write(f"# inkmap mean={mean:.1f} thresh={thr:.1f}\n{ink}\n")
    print(f"cells={cols}x{rows} subpx={cols}x{rows*2} "
          f"png={p_png} ans={p_ans} ink={base}.ink.txt")


if __name__ == "__main__":
    main()
