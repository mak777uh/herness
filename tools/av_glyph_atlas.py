#!/usr/bin/env python
"""T-618 EXP-GLYPH — glyph-atlas + render-and-verify experiment for 10pt UI text (pure stdlib core).

Hypothesis (audit): a prebuilt glyph atlas for the UI font at the UI size lets us OCR at 10 pt
with a high hit rate.  The experiment renders CONTROL LINES with PIL ImageDraw (Segoe UI, 10 pt
= 14 px via points*96/72 after PIL's FreeType units) on a solid background (no screen capture, no
Tk input), segments glyphs by column projections, matches each glyph bitmap against an atlas by
exact hash and near (Hamming) hash, and reports hit-rate / character accuracy / CER / ns per line.
A render-and-verify option re-renders the decoded hypothesis with the same font and compares the
normalised pixels with the source lines.

The pure-stdlib part (atlas build / projection segmentation / lookup / scoring) is importable
without Pillow; `render_lines(...)` needs Pillow (PIL is optional; a temp env Pillow from
tools/av_ocr_env.py or the interpreter's own PIL).  CLI prints one JSON report; `--out` saves it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from typing import Any, Iterable

ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]
ATLAS_SCHEMA = "agentview.glyph-atlas.v1"
REPORT_SCHEMA = "agentview.glyph-experiment.v1"
FONT_CANDIDATES = (
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\tahoma.ttf",
)
LATIN = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,;:!?'\"-()[]/&%+=_@#"
CYRILLIC = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя"
SPACE = " "
# glyphs that are ambiguous with space/hyphen/dot are kept as-is; every character gets its own atlas entry


# =========================================================================== pure stdlib core
def _norm_rows(rows: Iterable[str]) -> list[str]:
    rows = [list(r) for r in rows]
    w = max((len(r) for r in rows), default=0)
    if w == 0:
        return []
    return ["".join((r[i] if i < len(r) else "0") for i in range(w)) for r in rows]


def glyph_hash(rows: list[str]) -> str:
    """Stable bitmap hash of a normalised glyph (rows of '0'/'1'), prefixed with its shape."""
    r = _norm_rows(rows)
    if not r:
        return "empty"
    return f"{len(r[0])}x{len(r)}:" + hashlib.sha1("\n".join(r).encode("ascii")).hexdigest()[:16]


def normalize_bitmap(rows: Iterable[str]) -> list[str]:
    """Trim all-zero columns/rows so bitmaps with different side bearings compare equal."""
    r = [list(x) for x in rows]
    if not r:
        return []
    w = max((len(x) for x in r), default=0)
    if w == 0:
        return []
    r = [[(x[i] if i < len(x) else "0") for i in range(w)] for x in r]
    cols = [c for c in range(w) if any(row[c] == "1" for row in r)]
    if not cols:
        return []
    top = 0
    while top < len(r) and "1" not in r[top]:
        top += 1
    bot = len(r) - 1
    while bot > top and "1" not in r[bot]:
        bot -= 1
    return ["".join(r[y][c] for c in cols) for y in range(top, bot + 1)]


def hamming(a: str, b: str) -> int:
    """Hamming distance of two equal-length binary strings (or row-joined bitmaps)."""
    if len(a) != len(b):
        return max(len(a), len(b))
    return sum(1 for x, y in zip(a, b) if x != y)


def distance(a: list[str], b: list[str]) -> int:
    """Bitmap Hamming distance after numeric normalisation; different shapes -> big penalty."""
    na, nb = normalize_bitmap(a), normalize_bitmap(b)
    if not na and not nb:
        return 0
    if not na or not nb or len(na) != len(nb) or len(na[0]) != len(nb[0]):
        return 10 ** 6 + abs(len(na) - len(nb)) * 100 + abs((len(na[0]) if na else 0) - (len(nb[0]) if nb else 0))
    return sum(hamming(x, y) for x, y in zip(na, nb))


class Atlas:
    """Character -> normalised bitmap rows.  ``build_from_glyphs`` takes {char: rows or None}."""

    def __init__(self, glyphs: dict[str, list[str]] | None = None):
        self.glyphs: dict[str, list[str]] = {}
        self.hashes: dict[str, str] = {}
        self.index: dict[str, list[str]] = {}
        for ch, rows in (glyphs or {}).items():
            self.add(ch, rows)

    def add(self, ch: str, rows: list[str] | None) -> None:
        if not ch:
            return
        r = normalize_bitmap(rows or [])
        if not r:
            return
        self.glyphs[ch] = r
        h = glyph_hash(r)
        self.hashes[ch] = h
        self.index.setdefault(h, []).append(ch)

    def lookup_exact(self, rows: list[str]) -> str | None:
        r = normalize_bitmap(rows)
        if not r:
            return None
        for ch in self.index.get(glyph_hash(r), []):
            return ch
        return None

    def lookup_near(self, rows: list[str], max_distance: int = 6) -> tuple[str | None, int]:
        r = normalize_bitmap(rows)
        if not r:
            return None, 10 ** 6
        best: tuple[int, str] | None = None
        for ch, g in self.glyphs.items():
            d = distance(r, g)
            if d > max_distance:
                continue
            if best is None or d < best[0] or (d == best[0] and ch < best[1]):
                best = (d, ch)
        if best is None:
            return None, 10 ** 6
        return best[1], best[0]

    def lookup(self, rows: list[str], max_distance: int = 6) -> tuple[str | None, int, str]:
        """Returns (char or None, distance, 'exact'|'near'|'miss')."""
        ex = self.lookup_exact(rows)
        if ex is not None:
            return ex, 0, "exact"
        ch, d = self.lookup_near(rows, max_distance)
        if ch is not None:
            return ch, d, "near"
        return None, d, "miss"

    def __len__(self) -> int:
        return len(self.glyphs)


def segment_columns(rows: list[str], *, gap_px: int = 1) -> list[tuple[int, int]]:
    """Column-projection segmentation: runs of columns containing ink ('1'), separated by at least
    one blank column (gap_px).  Returns [(x0, x1)] inclusive start, exclusive end."""
    if not rows:
        return []
    w = max(len(r) for r in rows)
    ink = [False] * w
    for r in rows:
        for x, c in enumerate(r):
            if c == "1":
                ink[x] = True
    segs: list[tuple[int, int]] = []
    x = 0
    while x < w:
        if ink[x]:
            x0 = x
            while x < w and ink[x]:
                x += 1
            segs.append((x0, x))
            x += gap_px - 1 if gap_px > 1 else 0
        else:
            x += 1
    return segs


def split_segments(rows: list[str], segs: list[tuple[int, int]]) -> list[list[str]]:
    """Crop each segment [x0,x1) into its own bitmap (normalised)."""
    out = []
    for x0, x1 in segs:
        crop = [r[x0:x1] for r in rows]
        out.append(normalize_bitmap(crop))
    return out


def split_words(rows: list[str], *, word_gap: int = 3) -> list[tuple[int, int]]:
    """Word boxes: ink runs separated by blank column gaps >= word_gap."""
    if not rows:
        return []
    w = max(len(r) for r in rows)
    ink = [any((r[x] == "1") for r in rows) for x in range(w)]
    boxes: list[tuple[int, int]] = []
    x = 0
    while x < w:
        if not ink[x]:
            x += 1
            continue
        # find the run end (a gap >= word_gap ends the word)
        start = x
        end = x + 1
        while x < w:
            if ink[x]:
                end = x + 1
                x += 1
                continue
            g = 0
            while x < w and not ink[x]:
                g += 1
                x += 1
            if g >= word_gap:
                break
        boxes.append((start, end))
    return boxes


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = cur
    return prev[-1]


def cer(reference: str, hypothesis: str) -> float:
    return round(levenshtein(reference, hypothesis) / max(1, len(reference)), 6)


def char_accuracy(reference: str, hypothesis: str) -> float:
    """1 - CER (positional accuracy after alignment is not implied; simple 1 - edit/L)."""
    return round(max(0.0, 1.0 - levenshtein(reference, hypothesis) / max(1, len(reference))), 6)


def reconstruct(segs_crops: list[list[str]], atlas: Atlas, *, max_distance: int = 6, word_gap_segments: set[int] | None = None) -> dict[str, Any]:
    """Decode a list of segmented glyph bitmaps into text; returns {text, hits, total, details}."""
    out: list[str] = []
    hits = 0
    exact = 0
    near = 0
    miss = 0
    details = []
    for i, crop in enumerate(segs_crops):
        ch, d, how = atlas.lookup(crop, max_distance=max_distance)
        if ch is None:
            miss += 1
            out.append("?")
            details.append({"index": i, "how": "miss", "distance": d})
            continue
        hits += 1
        if how == "exact":
            exact += 1
        else:
            near += 1
        out.append(ch)
        details.append({"index": i, "char": ch, "how": how, "distance": d})
    return {"text": "".join(out), "hits": hits, "misses": miss, "exact": exact, "near": near, "total": len(segs_crops), "details": details}


# =========================================================================== Pillow rendering (optional)
def _pil():
    from PIL import Image, ImageDraw, ImageFont  # type: ignore
    return Image, ImageDraw, ImageFont


def pt_to_px(pt: float, dpi: int = 96) -> int:
    """10 pt at 96 dpi = 14 px (13.33 rounded).  Matches Tk (-size 10 => 13 px) within 1 px."""
    return int(round(pt * dpi / 72.0))


def render_line_image(text: str, font_path: str, size_pt: float = 10, *, dpi: int = 96, background: int = 255, ink: int = 0,
                      tracking: float = 0.0) -> Any:
    """Render one control line into an L-mode PIL image on a solid background (no capture, pure drawing)."""
    Image, ImageDraw, ImageFont = _pil()
    px = pt_to_px(size_pt, dpi)
    font = ImageFont.truetype(font_path, px)
    # measure
    widths = [font.getlength(ch) for ch in text]
    w = int(sum(widths) + tracking * len(text)) + 24
    asc, desc = font.getmetrics()
    h = asc + desc + 16
    img = Image.new("L", (w, h), background)
    d = ImageDraw.Draw(img)
    x = 8.0
    for ch, cw in zip(text, widths):
        d.text((x, 8), ch, font=font, fill=ink)
        x += cw + tracking
    return img


def image_to_rows(img: Any, threshold: int = 128) -> list[str]:
    """Convert an L-mode image into rows of '0'/'1' (ink = darker than threshold)."""
    w, h = img.size
    px = img.load()
    return ["".join("1" if px[x, y] < threshold else "0" for x in range(w)) for y in range(h)]


def build_atlas(font_path: str, size_pt: float = 10, *, dpi: int = 96, charset: str | None = None, tracking: float = 0.0) -> tuple[Atlas, dict[str, Any]]:
    """Render each charset character separately and build an Atlas with exact + near lookup."""
    Image, ImageDraw, ImageFont = _pil()
    px = pt_to_px(size_pt, dpi)
    font = ImageFont.truetype(font_path, px)
    chars = charset if charset is not None else (LATIN + CYRILLIC)
    atlas = Atlas()
    missing: list[str] = []
    for ch in chars:
        if ch == SPACE:
            continue
        try:
            im = render_line_image(ch, font_path, size_pt, dpi=dpi)
            rows = normalize_bitmap(image_to_rows(im))
            if not rows:
                missing.append(ch)
                continue
            atlas.add(ch, rows)
        except Exception:
            missing.append(ch)
    meta = {"font_path": font_path, "font_name": " ".join(font.getname()), "size_pt": size_pt, "size_px": px, "dpi": dpi,
            "charset_size": len(chars), "glyphs": len(atlas), "missing": "".join(missing), "tracking": tracking}
    return atlas, meta


def segment_line(img: Any, *, threshold: int = 128) -> dict[str, Any]:
    """Segment a rendered line into glyph and word boxes using column projections."""
    rows = image_to_rows(img, threshold)
    segs = segment_columns(rows)
    crops = split_segments(rows, segs)
    words = split_words(rows)
    return {"rows": rows, "segments": segs, "crops": crops, "words": words, "width": img.size[0]}


def decode_line(img: Any, atlas: Atlas, *, threshold: int = 128, max_distance: int = 6) -> dict[str, Any]:
    """Segment + decode one rendered line; spaces are inferred from segment gaps (>= 0.6 * glyph height)."""
    seg = segment_line(img, threshold=threshold)
    rows = seg["rows"]
    segs = seg["segments"]
    crops = seg["crops"]
    h = len(rows)
    # space detection: Segoe UI 10pt/13px space advance is 4px; inter-letter gaps are 1-2px, so a gap >= 4px
    # between consecutive ink segments is a word break (measured gaps: letters 1-2 px, spaces 5-6 px)
    out = []
    hits = exact = near = miss = 0
    prev_end = None
    details = []
    for i, (crop, (x0, x1)) in enumerate(zip(crops, segs)):
        if prev_end is not None:
            gap = x0 - prev_end
            if gap >= 4:
                out.append(" ")
        prev_end = x1
        ch, d, how = atlas.lookup(crop, max_distance=max_distance)
        if ch is None:
            miss += 1; out.append("?")
        else:
            hits += 1
            if how == "exact":
                exact += 1
            else:
                near += 1
            out.append(ch)
        details.append({"index": i, "x0": x0, "x1": x1, "char": ch, "distance": d, "how": how})
    return {"text": "".join(out), "hits": hits, "exact": exact, "near": near, "misses": miss, "total": len(crops),
            "segments": segs, "words": seg["words"], "details": details, "rows": rows}


def normalized_pixels(rows: list[str]) -> list[str]:
    """Normalise a line bitmap for render-and-verify: crop to the ink bounding box (keeps rows/cols)."""
    r = [list(x) for x in rows]
    cols = [c for c in range(len(r[0])) if any(row[c] == "1" for row in r)] if r else []
    if not cols:
        return []
    ys = [y for y in range(len(r)) if any(v == "1" for v in r[y])]
    return ["".join(r[y][c] for c in range(cols[0], cols[-1] + 1)) for y in range(ys[0], ys[-1] + 1)]


def render_and_verify(reference_rows: list[str], hypothesis: str, font_path: str, size_pt: float = 10, *, dpi: int = 96, threshold: int = 128) -> dict[str, Any]:
    """Re-render the decoded hypothesis with the same font/size and compare normalised pixels with the source line."""
    Image, _, _ = _pil()
    hyp_img = render_line_image(hypothesis, font_path, size_pt, dpi=dpi)
    hyp_rows = normalized_pixels(image_to_rows(hyp_img, threshold))
    ref_rows = normalized_pixels(reference_rows)
    same_shape = len(hyp_rows) == len(ref_rows) and (not ref_rows or len(hyp_rows[0]) == len(ref_rows[0]))
    if same_shape:
        dist = sum(hamming(a, b) for a, b in zip(ref_rows, hyp_rows))
        total = sum(len(a) for a in ref_rows)
        bit_acc = round(1.0 - dist / max(1, total), 6)
    else:
        dist = None
        bit_acc = 0.0
    return {"exact_same_pixels": bool(same_shape and dist == 0), "same_shape": same_shape, "bit_accuracy": bit_acc,
            "hamming_bits": dist, "ref_shape": [len(ref_rows), len(ref_rows[0]) if ref_rows else 0], "hyp_shape": [len(hyp_rows), len(hyp_rows[0]) if hyp_rows else 0]}


# =========================================================================== experiment
CONTROL_LINES = ["Export saved. Invoice 2026.", "Save", "Status: OK (100%)", "Invoice 2026"]


def experiment(font_path: str | None = None, size_pt: float = 10, lines: list[str] | None = None, *, near_max: int = 6) -> dict[str, Any]:
    """Run the atlas experiment on control lines.  Returns a JSON-able report."""
    lines = list(lines if lines is not None else CONTROL_LINES)
    if font_path is None:
        for c in FONT_CANDIDATES:
            try:
                if __import__("pathlib").Path(c).is_file():
                    font_path = c; break
            except Exception:
                pass
    if font_path is None:
        return {"schema": REPORT_SCHEMA, "status": "FONT_UNAVAILABLE", "font_path": None}
    atlas, meta = build_atlas(font_path, size_pt)
    t0 = time.perf_counter_ns()
    atlas_build_ns = time.perf_counter_ns() - t0
    per_line = []
    total_hits = total_chars = total_exact = total_near = total_miss = 0
    total_ns = 0
    for text in lines:
        img = render_line_image(text, font_path, size_pt)
        ref_rows = image_to_rows(img)
        t = time.perf_counter_ns()
        dec = decode_line(img, atlas, max_distance=near_max)
        dt = time.perf_counter_ns() - t
        exp_chars = [c for c in text if c != " "]
        hyp_chars = [c for c in dec["text"] if c != " "]
        # exact hits over expected glyph count (non-space characters)
        hits = sum(1 for c in hyp_chars if c != "?")
        n_exp = len(exp_chars)
        # positional correct chars (alignment-insensitive score: edit distance between no-space strings)
        ed = levenshtein("".join(exp_chars), "".join(hyp_chars))
        char_acc = max(0.0, 1.0 - ed / max(1, n_exp))
        line_cer = cer(text, dec["text"])
        rv = render_and_verify(ref_rows, dec["text"], font_path, size_pt)
        per_line.append({"line": text, "decoded": dec["text"], "expected_glyphs": n_exp, "segments": dec["total"],
                         "hits": min(hits, n_exp), "hit_rate": round(min(hits, n_exp) / max(1, n_exp), 4), "exact": dec["exact"], "near": dec["near"],
                         "misses": dec["misses"], "char_accuracy": round(char_acc, 4), "cer": line_cer, "ns_per_line": dt,
                         "us_per_line": round(dt / 1000.0, 2), "render_and_verify": rv})
        total_hits += min(hits, n_exp)
        total_chars += n_exp
        total_exact += dec["exact"]
        total_near += dec["near"]
        total_miss += dec["misses"]
        total_ns += dt
    n_lines = len(per_line)
    return {
        "schema": REPORT_SCHEMA,
        "status": "DONE",
        "hypothesis": "glyph atlas + exact/near bitmap match + render-and-verify reaches hit-rate >= 85% at 10 pt",
        "font": meta,
        "atlas_build_ms": round(atlas_build_ns / 1e6, 2),
        "lines": per_line,
        "totals": {"lines": n_lines, "expected_glyphs": total_chars, "hits": total_hits, "hit_rate": round(total_hits / max(1, total_chars), 4),
                   "exact": total_exact, "near": total_near, "misses": total_miss, "mean_char_accuracy": round(sum(l["char_accuracy"] for l in per_line) / max(1, n_lines), 4),
                   "mean_cer": round(sum(l["cer"] for l in per_line) / max(1, n_lines), 4),
                   "ns_per_line_mean": round(total_ns / max(1, n_lines)), "us_per_line_mean": round(total_ns / max(1, n_lines) / 1000.0, 2)},
        "hypothesis_supported": round(total_hits / max(1, total_chars), 4) >= 0.85,
        "note": "rendered control lines with PIL (ImageDraw.text, Segoe UI, 10pt = 14px at 96 dpi) on a solid background; no screen capture, no Tk input",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-618 EXP-GLYPH: glyph atlas + render-and-verify for 10pt UI text")
    ap.add_argument("--font", default=None)
    ap.add_argument("--size-pt", type=float, default=10.0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--lines", nargs="*", default=None)
    a = ap.parse_args(argv)
    rep = experiment(a.font, a.size_pt, a.lines)
    text = json.dumps(rep, ensure_ascii=False, indent=1)
    if a.out:
        __import__("pathlib").Path(a.out).write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)
    return 0 if rep.get("status") == "DONE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
