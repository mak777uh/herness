#!/usr/bin/env python
"""screen_sim — turn a (hidden) desktop into a TEXT model an agent can read.

Runs ON the target desktop (launched via lpDesktop). For every visible window:
  - UIA tree via uia_dump.ps1 (powershell inherits this desktop) -> roles/names/bounds
  - PrintWindow(PW_RENDERFULLCONTENT) capture -> ASCII luminance thumbnail + Tesseract TSV words
Output: one compact text "frame" on stdout (and .txt file) — the agent's eyes.

Usage (inside hidden desktop):  python -B screen_sim.py [out_txt] [workdir]
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
u32 = ctypes.windll.user32
g32 = ctypes.windll.gdi32
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "screen_sim.txt"
WORK = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "sim_work"
WORK.mkdir(exist_ok=True)
TESS = Path(os.environ.get("TEMP", "")) / "dsh-t592-ocr" / "portable" / "tesseract.exe"
PS = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
DUMP = HERE / "uia_dump.ps1"

RAMP = " .:-=+*#%@"
ASCII_W = 72


def win_list():
    out = []
    WNDENUM = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, _):
        if not u32.IsWindowVisible(h):
            return True
        n = u32.GetWindowTextLengthW(h)
        if n == 0:
            return True
        b = ctypes.create_unicode_buffer(n + 1)
        u32.GetWindowTextW(h, b, n + 1)
        r = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
        out.append({"hwnd": int(h), "title": b.value,
                    "rect": [r.left, r.top, r.right - r.left, r.bottom - r.top]})
        return True
    u32.EnumWindows(WNDENUM(cb), 0)
    return out


def capture(hwnd, w, h, path):
    hdc = u32.GetDC(0)
    mem = g32.CreateCompatibleDC(hdc)
    bmp = g32.CreateCompatibleBitmap(hdc, w, h)
    g32.SelectObject(mem, bmp)
    PW = 0x00000002
    ok = u32.PrintWindow(hwnd, mem, PW)
    class BIH(ctypes.Structure):
        _fields_ = [("biSize", wt.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                    ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                    ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", ctypes.c_long),
                    ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", wt.DWORD),
                    ("biClrImportant", wt.DWORD)]
    bih = BIH(); bih.biSize = ctypes.sizeof(BIH); bih.biWidth = w
    bih.biHeight = -h; bih.biPlanes = 1; bih.biBitCount = 32
    buf = (ctypes.c_ubyte * (w * h * 4))()
    g32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bih), 0)
    g32.DeleteObject(bmp); g32.DeleteDC(mem); u32.ReleaseDC(0, hdc)
    if not ok:
        return None
    try:
        from PIL import Image
        import numpy as np
        arr = np.frombuffer(buf, dtype=np.uint8).reshape(h, w, 4)[:, :, [2, 1, 0]]
        Image.fromarray(arr).save(path)
        return arr
    except Exception:
        return None


def ascii_map(arr, maxw=ASCII_W):
    import numpy as np
    h, w = arr.shape[:2]
    scale = maxw / w
    nw, nh = maxw, max(1, int(h * scale * 0.5))
    small = np.asarray(__import__("PIL.Image", fromlist=["Image"]).fromarray(arr)
                       .resize((nw, nh)))
    lum = small.mean(axis=2)
    lines = []
    for row in lum:
        lines.append("".join(RAMP[min(len(RAMP)-1, int(v / 256 * len(RAMP)))] for v in row))
    return "\n".join(lines)


def ocr_words(png):
    """Tesseract TSV -> words with centers (screen coords = window rect origin + local)."""
    if not TESS.exists() or not png.exists():
        return []
    tsv = png.with_suffix(".tsv")
    env = dict(os.environ, TESSDATA_PREFIX=str(TESS.parent / "tessdata"))
    try:
        subprocess.run([str(TESS), str(png), str(tsv.with_suffix("")), "--psm", "11",
                        "-l", "eng", "-c", "tessedit_create_tsv=1"],
                       capture_output=True, timeout=20, env=env)
    except Exception:
        return []
    if not tsv.exists():
        return []
    words = []
    for line in tsv.read_text(encoding="utf8", errors="replace").splitlines()[1:]:
        c = line.split("\t")
        if len(c) >= 12 and c[11].strip() and float(c[10]) > 25:
            try:
                l, t, w, h = int(c[6]), int(c[7]), int(c[8]), int(c[9])
                words.append({"t": c[11].strip(), "cx": l + w // 2, "cy": t + h // 2,
                              "conf": round(float(c[10]))})
            except ValueError:
                pass
    return words


def uia_for(hwnd, title):
    """uia_dump.ps1 searches by title substring; powershell inherits our desktop."""
    try:
        q = subprocess.run([PS, "-NoProfile", "-ExecutionPolicy", "Bypass",
                            "-File", str(DUMP), "-Title", title[:30]],
                           capture_output=True, encoding="utf8", errors="replace",
                           timeout=40)
        d = json.loads(q.stdout)
        if "items" not in d:
            return None
        return d["items"]
    except Exception:
        return None


def main():
    t0 = time.perf_counter()
    lines = [f"# SCREEN_SIM desktop-frames={time.strftime('%H:%M:%S')}"]
    wins = win_list()
    lines.append(f"windows={len(wins)}")
    for i, w in enumerate(wins):
        x, y, ww, wh = w["rect"]
        lines.append(f"\n== WIN[{i}] hwnd={w['hwnd']} '{w['title']}' "
                     f"rect=({x},{y} {ww}x{wh}) ==")
        # capture
        png = WORK / f"w{i}.png"
        arr = capture(w["hwnd"], ww, wh, png) if 0 < ww <= 4000 and 0 < wh <= 4000 else None
        if arr is not None:
            lines.append("-- ascii --")
            lines.append(ascii_map(arr))
            words = ocr_words(png)
            if words:
                lines.append("-- ocr words (cx,cy local) --")
                lines.append(" ".join(f"{wd['t']}@{wd['cx']},{wd['cy']}" for wd in words[:80]))
        else:
            lines.append("-- capture: FAIL/blank --")
        # UIA
        items = uia_for(w["hwnd"], w["title"])
        if items:
            lines.append("-- uia --")
            for it in items[:80]:
                cx, cy = it["cx"], it["cy"]
                lines.append(f"  {it['ct']:<10} '{it['name'][:38]}' aid={it['aid'][:20]} @{cx},{cy}")
        else:
            lines.append("-- uia: none --")
    txt = "\n".join(lines)
    OUT.write_text(txt, encoding="utf-8")
    print(txt[:6000])
    print(f"\n[screen_sim {time.perf_counter()-t0:.1f}s -> {OUT}]")


if __name__ == "__main__":
    main()
