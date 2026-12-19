#!/usr/bin/env python3
"""UR-review static checks: type-scale census, WCAG contrast (incl. alpha blends),
narrow-width layout matrix, Inter font metrics. No Rust needed.
Exit: 0 PASS, 1 violations, 2 N/A/stale (fail-closed). --inject = negative control.
Artifact: --out JSON. Source of truth for geometry = composer.rs (parity-guarded)."""
import argparse, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # herness-ui/
SRC  = ROOT / "src"

def lum(c):
    def f(v):
        s = v/255.0
        return s/12.92 if s <= 0.03928 else ((s+0.055)/1.055)**2.4
    return 0.2126*f(c[0]) + 0.7152*f(c[1]) + 0.0722*f(c[2])

def ratio(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi+0.05)/(lo+0.05)

def blend(tint, base):
    a = tint[3]/255.0
    return tuple(round(tint[i]*a + base[i]*(1-a)) for i in range(3))

def parse_theme():
    txt = (SRC/"theme.rs").read_text(encoding="utf-8")
    d = {}
    for m in re.finditer(r'pub const (\w+): Color32 = Color32::from_rgb\((0x[0-9a-f]+), (0x[0-9a-f]+), (0x[0-9a-f]+)\)', txt):
        d[m[1]] = (int(m[2],16), int(m[3],16), int(m[4],16), 255)
    for m in re.finditer(r'pub const (\w+): Color32 = Color32::from_rgba_unmultiplied_const\((\d+), (\d+), (\d+), (\d+)\)', txt):
        d[m[1]] = tuple(int(m[i]) for i in range(2,6))
    return d

def token_sizes():
    txt = (SRC/"typography.rs").read_text(encoding="utf-8")
    return {float(m[1]) for m in re.finditer(r'pub const (?:TITLE|SECTION|BODY|NAV|BUTTON|META|SMALL|MONO): f32 = ([\d.]+)', txt)}

SIZE_RE = re.compile(r'(?:\.size\(|FontId::(?:proportional|monospace)\()\s*(?:[\w:]*typography::)?px\((\d+(?:\.\d+)?)\)', re.S)

def census(inject=False):
    allowed = token_sizes()
    if not allowed:
        return {"status":"N/A","reason":"typography.rs tokens not parsed"}
    hits, off = 0, []
    for p in sorted(SRC.glob("*.rs")):
        txt = p.read_text(encoding="utf-8")
        for m in SIZE_RE.finditer(txt):
            hits += 1
            v = float(m[1])
            if v not in allowed:
                off.append({"file":p.name,"line":txt[:m.start()].count("\n")+1,"px":v})
    if inject:
        off.append({"file":"_planted.rs","line":1,"px":11.0})
    return {"status":"FAIL" if off else "PASS","text_sizes":hits,"off_token":off,
            "allowed":sorted(allowed)}

# --- layout port (mirror of composer.rs; parity-guarded below) ---
MAX_WIDTH, SIDE_MARGIN, NARROW_SIDE, PANEL_MARGIN_X, FEED_MARGIN_X = 760.0, 24.0, 12.0, 14.0, 16.0

def feed_column(avail):
    avail = max(avail, 0.0)
    side = NARROW_SIDE if avail < 420.0 else SIDE_MARGIN
    min_w = 120.0 if avail < 204.0 else 180.0
    width = min(max(avail - side*2.0, min_w), MAX_WIDTH)
    width = min(width, max(avail, min_w))
    return width, max((avail-width)/2.0, 0.0), side

def layout_with_right(content_avail, sidebar_w, right_w):
    window_w = content_avail + PANEL_MARGIN_X*2.0
    feed_outer = max(window_w - sidebar_w - right_w, 180.0)
    feed_content = max(feed_outer - FEED_MARGIN_X*2.0, 120.0)
    w, _, side = feed_column(feed_content)
    width = min(w, max(content_avail, 180.0))
    chat_center = sidebar_w + feed_outer/2.0 - PANEL_MARGIN_X
    left = min(max(chat_center - width/2.0, 0.0), max(content_avail-width, 0.0))
    return {"width":width,"left":left,"side":side}

def layout_check(inject=False):
    comp = (SRC/"composer.rs").read_text(encoding="utf-8")
    vectors = [(1252.0,250.0,0.0,760.0,"assert_eq!(l.width, 760.0"),
               (1252.0,280.0,330.0,590.0,"assert_eq!(l.width, 590.0")]
    for ca,s,r,exp,needle in vectors:
        if needle not in comp:
            return {"status":"N/A","reason":f"parity vector stale: {needle!r} gone from composer.rs"}
        got = layout_with_right(ca,s,r)["width"]
        if abs(got-exp) > 0.01:
            return {"status":"FAIL","reason":f"port drift: layout({ca},{s},{r})={got}, expected {exp}"}
    theme = (SRC/"theme.rs").read_text(encoding="utf-8")
    msb = re.search(r'pub const SIDEBAR_W: f32 = ([\d.]+)', theme)
    app = (SRC/"app.rs").read_text(encoding="utf-8")
    mrp = re.search(r'Panel::right\("right-panel"\)\s*\.resizable\(false\)\s*\.exact_size\(([\d.]+)\)', app)
    mmin = re.search(r'with_min_inner_size\(\[([\d.]+), ([\d.]+)\]\)', (SRC/"main.rs").read_text(encoding="utf-8"))
    if not (msb and mrp and mmin):
        return {"status":"N/A","reason":"SIDEBAR_W / right-panel exact_size / min_inner_size not found"}
    sb, rp, minw = float(msb[1]), float(mrp[1]), float(mmin[1])
    rows, worst = [], []
    for w in [minw, 960, 1024, 1152, 1280, 1440, 1600]:
        for z in [1.0, 1.15, 1.3, 1.5]:
            for right in [0.0, rp]:
                central = w/z - sb - right
                if central <= 0:
                    worst.append({"window":w,"zoom":z,"right":right,"central":round(central,1),"verdict":"FAIL"})
                elif central < 200:
                    rows.append({"window":w,"zoom":z,"right":right,"central":round(central,1),"verdict":"WARN"})
    if inject:
        worst.append({"window":0,"zoom":1.0,"right":0,"central":-1,"verdict":"FAIL(_planted)"})
    return {"status":"FAIL" if worst else ("WARN" if rows else "PASS"),
            "sidebar":sb,"right_panel":rp,"min_window":minw,
            "zero_or_negative_feed":worst,"narrow_feed_lt200":rows}

BLENDED_PAIRS = [  # (fg, tint, base) as actually painted in app.rs
    ("SUCCESS","BADGE_SUCCESS_BG","S1"), ("SUCCESS","BADGE_SUCCESS_BG","BG"),
    ("DANGER","BADGE_DANGER_BG","S1"),   ("DANGER","BADGE_DANGER_BG","BG"),
    ("WARN","BADGE_WARN_BG","S1"),       ("WARN","BADGE_WARN_BG","BG"),
    ("WARN","WARN_TINT","BG"),           ("DANGER","DANGER_TINT","BG"),
    ("ACCENT","INFO_TINT","S1"),         ("TEXT","ACCENT_SELECTION","BG"),
]

def contrast_check(inject=False):
    t = parse_theme()
    need = ["TEXT","TEXT2","TEXT3","BG","S1","S2","S3","ACCENT"]
    if any(k not in t for k in need):
        return {"status":"N/A","reason":"theme tokens missing"}
    out, bad = [], []
    for fg in ["TEXT","TEXT2","TEXT3","ACCENT"]:
        for bg in ["BG","S1","S2","S3"]:
            r = ratio(t[fg], t[bg])
            out.append({"pair":f"{fg}/{bg}","ratio":round(r,2)})
            if r < 4.5: bad.append(out[-1])
    for fg,tint,base in BLENDED_PAIRS:
        if fg not in t or tint not in t or base not in t: continue
        eff = blend(t[tint], t[base])
        r = ratio(t[fg], eff)
        out.append({"pair":f"{fg}/{tint}over{base}","ratio":round(r,2),"blended_bg":"#%02x%02x%02x"%eff})
        if r < 4.5: bad.append(out[-1])
    if inject:
        bad.append({"pair":"_planted","ratio":1.0})
    return {"status":"FAIL" if bad else "PASS","below_4_5":bad,"pairs":out}

def font_check(inject=False):
    fp = ROOT/"assets/fonts/Inter-Regular.ttf"
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return {"status":"N/A","reason":"fontTools not installed"}
    if not fp.exists():
        return {"status":"N/A","reason":"Inter-Regular.ttf missing"}
    f = TTFont(fp); cmap=f.getBestCmap(); hmtx=f["hmtx"]; upm=f["head"].unitsPerEm
    def w(s,px): return sum(hmtx[cmap[ord(c)]][0]/upm*px if ord(c) in cmap else px*0.5 for c in s)
    labels = ["Архивировать проект","Архивировать и удалить","Создать задачу","Сохранить настройки",
              "Добавить в расписание","Создать цель","Отправить"]
    rows, clip = [], []
    for s in labels + ["ПОДТВЕРДИТЬ ВЫПОЛНЕНИЕ"]:
        heur=len(s)*8.6+28; real=w(s,14.5)+28
        rows.append({"label":s,"heuristic":round(heur,1),"real":round(real,1),"margin":round(heur-real,1)})
        if heur < real: clip.append(rows[-1])
    freq={'о':.1097,'е':.0845,'а':.0801,'и':.0735,'н':.067,'т':.0626,'с':.0547,'р':.0473,'в':.0454,'л':.044,
          'к':.0349,'м':.0321,'д':.0298,'п':.0281,'у':.0262,'я':.0201,'ы':.019,'ь':.0174,'г':.017,'з':.0165,
          'б':.0159,'ч':.0144,'й':.0121,'х':.0097,'ж':.0094,'ш':.0073,'ю':.0064,'ц':.0048,'щ':.0036,'э':.0032,'ф':.0026,' ':.175}
    tot=sum(freq.values()); avg=sum(freq[c]/tot*(hmtx[cmap[ord(c)]][0]/upm*16) for c in freq)
    if inject: clip.append({"label":"_planted","heuristic":1,"real":2,"margin":-1})
    return {"status":"FAIL" if clip else "PASS","avg_ru_char_px_at16":round(avg,2),
            "cpl_at_760":round(760/avg),"cpl_at_680":round(680/avg),"labels":rows,"clipped":clip}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--inject",action="store_true",help="negative control: plant one violation per check")
    ap.add_argument("--out",default=None)
    a=ap.parse_args()
    res={"census":census(a.inject),"contrast":contrast_check(a.inject),
         "layout":layout_check(a.inject),"font":font_check(a.inject)}
    statuses=[v["status"] for v in res.values()]
    overall = "FAIL" if "FAIL" in statuses else ("N/A" if "N/A" in statuses else ("WARN" if "WARN" in statuses else "PASS"))
    res["overall"]=overall
    js=json.dumps(res,ensure_ascii=False,indent=1)
    if a.out: Path(a.out).write_text(js,encoding="utf-8")
    print(js)
    sys.exit(0 if overall in ("PASS","WARN") else (2 if overall=="N/A" else 1))

if __name__=="__main__":
    main()
