#!/usr/bin/env python
"""T-652 POLISH-OCR-TOPO — OCR accuracy on SMALL own Tk labels (our 560x220 window, as av_shell_v1).

Renders N frames of our own Tk window (via PrintWindow of our own hwnd, or DXGI dxcam if requested;
own window only) and crops the known sub-regions (title line, Save, Clear, Auto-export) into small PNGs.
Then the SAME crops are fed to several Tesseract configurations and compared against the known strings:
  baseline        eng psm6
  sparse          eng psm11
  single line     eng psm7
  up2x psm6/11, up3x psm6/11   (PIL bicubic upscale)
  gray psm6, gray+threshold psm6/7/11, up2x gray psm6, up2x gray+threshold psm6/7/11
Metrics per config x region: exact matches (normalised equality) / CER (median) / hit-rate (1-CER, or exact),
median ms per call; "reads Save/Clear/Auto-export" = exact match of the region's label text.
Also a simple heuristic / voting combiner: for each region take the mode of the normalised outputs of
a chosen subset of configs (or first exact match among ranked configs); report its exact count and CER.

Usage:
  python -B tools/av_ocr_topo.py --out <dir> [--frames 5] [--tesseract path] [--capture dxcam|printwindow]
  python -B -m unittest tests.test_av_ocr_topo -v
Pure-stdlib helpers (normalise, cer, exact, vote, choose, parse_tsv) are importable for tests.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

SCHEMA = "agentview.ocr-topo.v1"
DEFAULT_TESS = Path(os.environ.get("TEMP", "")) / "dsh-t592-ocr" / "portable" / "tesseract.exe"
TITLE = "AV ocr topo probe"
LABEL_TITLE = "Invoice export"
LABEL_SAVE = "Save"
LABEL_CLEAR = "Clear"
LABEL_CHECK = "Auto-export"
WIN_W, WIN_H = 560, 220
BG, FG, BTN = "#f4f4f4", "#101010", "#e1e1e1"
# known geometry of the own window (from av_shell_v1 / av_shell_task): rects in client coordinates [x,y,w,h]
REGIONS = {"title": [20, 20, 130, 24], "save": [20, 56, 64, 30], "clear": [100, 56, 64, 30], "check": [20, 100, 130, 24]}
EXPECTED = {"title": LABEL_TITLE, "save": LABEL_SAVE, "clear": LABEL_CLEAR, "check": LABEL_CHECK}


# =========================================================================== pure stdlib helpers
def norm(s: str) -> str:
    """Whitespace/case-normalised OCR text (single spaces, lower)."""
    return " ".join(str(s or "").replace("\r", " ").replace("\n", " ").split()).strip().lower()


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
    r, h = norm(reference), norm(hypothesis)
    if not r:
        return 0.0 if not h else 1.0
    return round(min(1.0, levenshtein(r, h) / len(r)), 4)


def exact(reference: str, hypothesis: str) -> bool:
    return norm(reference) == norm(hypothesis) and bool(norm(reference))


def vote(texts: list[str]) -> tuple[str, int, int]:
    """Majority (mode) of normalised texts; returns (winner, votes_for_winner, total).  Tie -> longest
    winner, then first seen.  Empty texts are kept (so an empty vote means nothing was read)."""
    normed = [norm(t) for t in texts]
    if not normed:
        return "", 0, 0
    counts: dict[str, int] = {}
    for t in normed:
        counts[t] = counts.get(t, 0) + 1
    best = sorted(counts.items(), key=lambda kv: (-kv[1], -len(kv[0]), normed.index(kv[0])))[0]
    return best[0], best[1], len(normed)


def first_exact(reference: str, ranked: list[tuple[str, str]]) -> str:
    """ranked: [(config_name, text)] in priority order → first text that is exactly the reference,
    else the highest-ranked non-empty text, else ''."""
    for _, t in ranked:
        if exact(reference, t):
            return t
    for _, t in ranked:
        if norm(t):
            return t
    return ""


def parse_tsv(tsv: str) -> dict[str, Any]:
    """Parse Tesseract TSV output: returns {text, mean_conf, lines}.  Tolerates empty/garbled output."""
    lines = []
    for raw in (tsv or "").splitlines():
        parts = raw.split("\t")
        if len(parts) < 12 or not parts[0].strip().isdigit():
            continue
        try:
            conf = float(parts[10]) if parts[10].strip() not in ("", "-1") else -1.0
        except ValueError:
            conf = -1.0
        lines.append({"text": parts[11], "conf": conf, "left": int(parts[6]) if parts[6].isdigit() else 0, "top": int(parts[7]) if parts[7].isdigit() else 0})
    text = " ".join(l["text"] for l in lines if l["text"].strip())
    confs = [l["conf"] for l in lines if l["conf"] >= 0]
    return {"text": text, "mean_conf": round(sum(confs) / len(confs), 1) if confs else None, "lines": len(lines)}


def summarize_config(rows: list[dict[str, Any]], region: str) -> dict[str, Any]:
    """rows: [{region, config, text, ok, cer, ms}] → per config/region summary.  Pure aggregation."""
    rs = [r for r in rows if r["region"] == region]
    if not rs:
        return {"n": 0, "exact": 0, "exact_rate": 0.0, "cer_median": None, "cer_mean": None, "ms_median": None, "texts": []}
    return {"n": len(rs), "exact": sum(1 for r in rs if r["ok"]), "exact_rate": round(sum(1 for r in rs if r["ok"]) / len(rs), 4),
            "cer_median": round(statistics.median(r["cer"] for r in rs), 4), "cer_mean": round(sum(r["cer"] for r in rs) / len(rs), 4),
            "ms_median": round(statistics.median(r["ms"] for r in rs), 2), "texts": [r["text"] for r in rs]}


# =========================================================================== Tk own window render + capture
def _tk_render(out_dir: str, frames: int, interval: float, capture: str) -> list[dict[str, Any]]:
    """Show our own Tk window (as av_shell_v1), capture its client area N times into a temp PNG per frame."""
    import tkinter as tk
    import ctypes as C
    from PIL import Image
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    root = tk.Tk(); root.title(TITLE); root.geometry(f"{WIN_W}x{WIN_H}+80+80"); root.resizable(False, False); root.configure(bg=BG)
    lbl = tk.Label(root, text=LABEL_TITLE, bg=BG, fg=FG, font=("Segoe UI", 11)); lbl.place(x=20, y=20)
    tk.Button(root, text=LABEL_SAVE, bg=BTN, fg=FG, font=("Segoe UI", 11), relief="raised", bd=1, activebackground="#d0d0d0").place(x=20, y=56, width=64, height=30)
    tk.Button(root, text=LABEL_CLEAR, bg=BTN, fg=FG, font=("Segoe UI", 11), relief="raised", bd=1, activebackground="#d0d0d0").place(x=100, y=56, width=64, height=30)
    tk.Checkbutton(root, text=LABEL_CHECK, bg=BG, fg=FG, activebackground=BG, selectcolor="#ffffff", font=("Segoe UI", 11)).place(x=20, y=100)
    root.update_idletasks(); root.deiconify()
    for _ in range(8):
        root.update_idletasks(); root.update(); time.sleep(0.03)
    time.sleep(0.2); root.update()
    hwnd = int(root.winfo_id()); w, h = root.winfo_width(), root.winfo_height()
    out_frames = []
    try:
        if capture == "dxcam":
            import numpy as np  # type: ignore
            import dxcam  # type: ignore
            root.wm_attributes("-topmost", 1); root.update(); time.sleep(0.05); root.wm_attributes("-topmost", 0); root.update(); time.sleep(0.12); root.update()
            x0, y0 = root.winfo_rootx(), root.winfo_rooty()
            cam = dxcam.create(output_idx=0, processor_backend="numpy")
            for i in range(frames):
                root.update_idletasks(); root.update(); f = cam.grab(region=(x0, y0, x0 + w, y0 + h))
                while f is None:
                    time.sleep(0.05); root.update(); f = cam.grab(region=(x0, y0, x0 + w, y0 + h))
                img = Image.fromarray(np.asarray(f)[:, :, :3].copy())
                png = out / f"frame_{i}.png"; img.save(png); out_frames.append({"png": str(png), "w": w, "h": h})
                time.sleep(interval); root.update()
        else:
            from tools.av_glyph_tk_probe import _capture  # noqa: E402  (PrintWindow PW_RENDERFULLCONTENT of our hwnd)
            for i in range(frames):
                root.update_idletasks(); root.update()
                img = _capture(hwnd, w, h, Image)
                png = out / f"frame_{i}.png"; img.save(png); out_frames.append({"png": str(png), "w": w, "h": h})
                time.sleep(interval); root.update()
    finally:
        try: root.destroy()
        except Exception: pass
    return out_frames


def _tess_cmd(tess: str, png: str, psm: int, tsv: bool = False) -> list[str]:
    cmd = [tess, png, "stdout", "-l", "eng", "--oem", "3", "--psm", str(psm)]
    if tsv:
        cmd.append("tsv")
    return cmd


def _run_tess(tess: str, png: str, psm: int, env: dict[str, str], *, tsv: bool = False) -> tuple[str, float]:
    t0 = time.perf_counter_ns()
    proc = subprocess.run(_tess_cmd(tess, png, psm, tsv), capture_output=True, timeout=60, env=env, stdin=subprocess.DEVNULL)
    ms = (time.perf_counter_ns() - t0) / 1e6
    return proc.stdout.decode("utf-8", "replace").strip(), ms


def _variants(img: Any) -> dict[str, Any]:
    """PIL preprocessing variants of one crop: RGB, gray, gray+threshold (Otsu-ish binary at 128), 2x/3x bicubic."""
    from PIL import Image, ImageOps  # type: ignore
    out = {"rgb": img, "gray": img.convert("L")}
    g = out["gray"]
    out["thr"] = g.point(lambda v: 255 if v > 128 else 0, mode="L")
    out["up2"] = g.resize((g.width * 2, g.height * 2), Image.BICUBIC)
    out["up3"] = g.resize((g.width * 3, g.height * 3), Image.BICUBIC)
    out["up2_rgb"] = img.resize((img.width * 2, img.height * 2), Image.BICUBIC)
    return out


def configs() -> list[tuple[str, str, int]]:
    """(name, variant, psm)."""
    return [
        ("baseline_rgb_psm6", "rgb", 6), ("sparse_rgb_psm11", "rgb", 11), ("single_rgb_psm7", "rgb", 7),
        ("gray_psm6", "gray", 6), ("gray_psm7", "gray", 7), ("gray_psm11", "gray", 11),
        ("thr_psm6", "thr", 6), ("thr_psm7", "thr", 7), ("thr_psm11", "thr", 11),
        ("up2_psm6", "up2", 6), ("up2_psm11", "up2", 11), ("up2_psm7", "up2", 7),
        ("up3_psm6", "up3", 6), ("up3_psm11", "up3", 11), ("up3_psm7", "up3", 7),
        ("up2_rgb_psm6", "up2_rgb", 6), ("up2_rgb_psm11", "up2_rgb", 11),
    ]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-652 POLISH-OCR-TOPO: Tesseract configs on small own Tk label crops")
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", type=int, default=5)
    ap.add_argument("--interval", type=float, default=0.08)
    ap.add_argument("--capture", choices=["printwindow", "dxcam"], default="printwindow")
    ap.add_argument("--tesseract", default=None)
    a = ap.parse_args(argv)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    crops_dir = out / "crops"; crops_dir.mkdir(exist_ok=True)
    from PIL import Image  # type: ignore
    frames = _tk_render(str(crops_dir), a.frames, a.interval, a.capture)
    tess = a.tesseract or str(DEFAULT_TESS)
    env = dict(os.environ, TESSDATA_PREFIX=str(Path(tess).parent / "tessdata"))
    # warm-up Tesseract once (not measured)
    _run_tess(tess, frames[0]["png"], 6, env)
    rows: list[dict[str, Any]] = []
    cfgs = configs()
    for fi, fr in enumerate(frames):
        img = Image.open(fr["png"]).convert("RGB")
        for region, rect in REGIONS.items():
            x, y, w, h = rect
            crop = img.crop((x, y, x + w, y + h))
            variants = _variants(crop)
            # save one PNG per (region, variant) (first frame only is enough? save every variant every frame for audit)
            for vname, vimg in variants.items():
                png = crops_dir / f"f{fi}_{region}_{vname}.png"
                vimg.save(png)
                variants[vname] = str(png)
            for name, vname, psm in cfgs:
                text, ms = _run_tess(tess, variants[vname], psm, env)
                ref = EXPECTED[region]
                rows.append({"frame": fi, "region": region, "config": name, "psm": psm, "variant": vname, "text": text, "ok": exact(ref, text),
                             "cer": cer(ref, text), "ms": round(ms, 2)})
    # summaries
    summary: dict[str, dict[str, dict[str, Any]]] = {}
    for name, _, _ in cfgs:
        cfg_rows = [r for r in rows if r["config"] == name]
        summary[name] = {region: summarize_config(cfg_rows, region) for region in REGIONS}
        # aggregate over regions (weighted by n)
        rs = [r for r in rows if r["config"] == name]
        summary[name]["ALL"] = {"n": len(rs), "exact": sum(1 for r in rs if r["ok"]), "exact_rate": round(sum(1 for r in rs if r["ok"]) / len(rs), 4),
                                "cer_median": round(statistics.median(r["cer"] for r in rs), 4), "ms_median": round(statistics.median(r["ms"] for r in rs), 2)}
    # heuristic / voting: per region and frame, collect the texts from a subset of configs; vote mode; also first-exact ranking
    all_names = [c[0] for c in cfgs]
    vote_results: dict[str, Any] = {}
    for region in REGIONS:
        per_frame_votes = []
        per_frame_first = []
        for fi in range(len(frames)):
            texts = [r["text"] for r in rows if r["config"] in all_names and r["region"] == region and r["frame"] == fi]
            win, votes, total = vote(texts)
            per_frame_votes.append({"frame": fi, "text": win, "ok": exact(EXPECTED[region], win), "votes": votes, "total": total})
            ranked = [(n, next((r["text"] for r in rows if r["config"] == n and r["region"] == region and r["frame"] == fi), "")) for n in all_names]
            fe = first_exact(EXPECTED[region], ranked)
            per_frame_first.append({"frame": fi, "text": fe, "ok": exact(EXPECTED[region], fe)})
        vote_results[region] = {"vote_all_configs": {"exact": sum(1 for v in per_frame_votes if v["ok"]), "n": len(per_frame_votes), "frames": per_frame_votes},
                                "first_exact_ranked": {"exact": sum(1 for v in per_frame_first if v["ok"]), "n": len(per_frame_first), "frames": per_frame_first}}
    # best configs by ALL exact_rate then lowest CER then lowest ms
    ranked = sorted(all_names, key=lambda n: (-summary[n]["ALL"]["exact_rate"], summary[n]["ALL"]["cer_median"] if summary[n]["ALL"]["cer_median"] is not None else 9, summary[n]["ALL"]["ms_median"] or 9))
    report = {"schema": SCHEMA, "frames": len(frames), "regions": REGIONS, "expected": EXPECTED, "tesseract": tess, "configs": [c[0] for c in cfgs],
              "summary": summary, "vote": vote_results, "ranked_best": ranked[:6], "rows": rows, "capture": a.capture}
    (out / "ocr-topo-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    # markdown table (per config: exact counts per region, CER median, ms median)
    lines = ["| config | title exact | save exact | clear exact | check exact | ALL exact | CER median | ms median |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for n in ranked:
        s = summary[n]
        lines.append(f"| {n} | {s['title']['exact']}/{s['title']['n']} | {s['save']['exact']}/{s['save']['n']} | {s['clear']['exact']}/{s['clear']['n']} | {s['check']['exact']}/{s['check']['n']} | {s['ALL']['exact']}/{s['ALL']['n']} | {s['ALL']['cer_median']} | {s['ALL']['ms_median']} |")
    (out / "ocr-topo-table.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
