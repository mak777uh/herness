"""T-665 OCR ROI batching probe: measure, don't assume.

Compares OCR strategies on COMMITTED evidence crops with KNOWN expected text:
  A. baseline   - one tesseract call per ROI crop, psm 6 (current approach)
  B. batched    - all ROIs of one frame composited into ONE PNG grid (white
                  separators) -> ONE tesseract call (psm 6 and psm 11, TSV
                  word boxes) -> per-cell text by y-position
  C. psm sweep  - psm 6/7/11/12 on single ROIs (psm 6 reuses variant A data)
  D. upscale    - 1x/2x/3x LANCZOS on the same crops, psm 6
  NEG           - blank/solid PNGs must NOT yield any expected string

Crop sets (real fixture crops, expected strings from sibling reports):
  t652-5frames : lab/tasks/T-652-evidence/run/crops/f{0..4}_{title,save,clear,check}_rgb.png
                 expected from T-652 ocr-topo-report.json (check='Auto-export' is
                 a KNOWN-HARD cell: T-652/T-658 show the indicator glyph poisons
                 exact match; kept for honesty, reported per-region).
  t664-runs    : lab/tasks/T-664-evidence/run-{clean2,stealth,inject4}/s*_*_{title,caption}.png
                 only runs whose report.json shows ALL steps CONFIRMED, so the
                 deterministic sequence ground truth holds:
                 titles: Invoice export -> Export saved. Invoice 2026. -> ...2027. -> Invoice export
                 captions: 'Auto-export' (exact-match is expected to fail - the
                 live path uses calibrated fuzzy rules, T-658/T-659).

Offline only: reads PNG files, spawns tesseract.exe, writes evidence. No GUI,
no capture, no network. Timing = wall ms of one tesseract CLI call
(stdout text or tsv), warm-up call excluded.

Run:
  python -B tools/av_ocr_batch_probe.py --out lab/tasks/T-665-evidence --reps 3
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENGINE = Path(os.environ.get("TEMP", "")) / "dsh-t592-ocr" / "portable" / "tesseract.exe"
SCHEMA = "agentview.ocr-roi-batch.r0"
SEP_PX = 8

T652_DIR = ROOT / "lab/tasks/T-652-evidence/run/crops"
T652_EXPECTED = {"title": "Invoice export", "save": "Save", "clear": "Clear", "check": "Auto-export"}
T664_DIR = ROOT / "lab/tasks/T-664-evidence"
T664_RUNS = ["run-clean2", "run-stealth", "run-inject4"]
T664_CAPTION_EXPECTED = "Auto-export"
# deterministic title chain for a fully-CONFIRMED T-664 run
T664_TITLE_CHAIN = ["Invoice export", "Export saved. Invoice 2026.",
                    "Export saved. Invoice 2027.", "Invoice export"]


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def norm(s: str) -> str:
    return " ".join(s.split())


def build_crop_sets() -> dict:
    """Return {'t652-5frames': {'frames':[{region,crops:[{id,path,expected}]}]},
               't664-runs': {'crops':[{id,path,expected,region,run}]}}."""
    sets = {}
    frames = []
    for i in range(5):
        crops = []
        for region in ["title", "save", "clear", "check"]:
            p = T652_DIR / f"f{i}_{region}_rgb.png"
            assert p.is_file(), p
            crops.append({"id": f"f{i}_{region}", "path": p,
                          "expected": T652_EXPECTED[region], "region": region})
        frames.append({"frame": i, "crops": crops})
    sets["t652-5frames"] = {"kind": "frames", "frames": frames}

    crops = []
    for run in T664_RUNS:
        rep = T664_DIR / run / "report.json"
        assert rep.is_file(), rep
        report = json.loads(rep.read_text(encoding="utf-8"))
        verdicts = {s["step"]: s["verdict"]["verdict"] for s in report["steps"]}
        # title ground truth only trustworthy if every title step CONFIRMED
        title_ok = all(v == "CONFIRMED" for k, v in verdicts.items()
                       if k in ("save_2026", "save_2027", "clear"))
        cap_ok = all(v == "CONFIRMED" for k, v in verdicts.items()
                     if k in ("check_on", "check_off"))
        for f in sorted((T664_DIR / run).glob("s*a1_*.png")):
            if f.name.endswith(("_up2x.png", "_up3x.png")):
                continue
            stem = f.stem  # s{step}a1_{before|after}_{title|caption}
            parts = stem.split("_")
            phase, kind = parts[1], parts[2]
            if kind == "title":
                if not title_ok:
                    continue
                step_idx = int(stem[1])  # s2 -> third title transition boundary
                # boundaries: before s2 = chain[0], after s2 = chain[1], ...
                # title files exist for steps 2,3,4 -> before/after pairs
                # map: s2 before->chain[0], s2 after->chain[1], s3 before->chain[1],
                #      s3 after->chain[2], s4 before->chain[2], s4 after->chain[3]
                si = int(stem.split("a")[0][1:])
                boundary = si - 1  # s2 -> boundary 1 (between chain[0],chain[1])
                idx = boundary - 1 if phase == "before" else boundary
                expected = T664_TITLE_CHAIN[idx]
            else:
                if not cap_ok:
                    continue
                expected = T664_CAPTION_EXPECTED
            crops.append({"id": f"{run}/{f.stem}", "path": f,
                          "expected": expected, "region": kind, "run": run,
                          "phase": phase})
    sets["t664-runs"] = {"kind": "flat", "crops": crops}
    return sets


def ocr(engine: Path, img: Path, psm: int, tsv: bool = False,
        timeout: int = 60) -> tuple[str, float, str]:
    cmd = [str(engine), str(img), "stdout", "-l", "eng", "--oem", "3", "--psm", str(psm)]
    if tsv:
        cmd += ["-c", "tessedit_create_tsv=1"]
    t0 = time.perf_counter_ns()
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          stdin=subprocess.DEVNULL) as p:
        out, err = p.communicate(timeout=timeout)
    ms = (time.perf_counter_ns() - t0) / 1e6
    if p.returncode:
        raise RuntimeError(f"tesseract rc={p.returncode} {err.decode('utf8','replace')[:200]}")
    return out.decode("utf-8", "replace"), ms, err.decode("utf-8", "replace")


def parse_tsv_words(tsv_text: str) -> list[dict]:
    words = []
    for line in tsv_text.splitlines()[1:]:
        c = line.split("\t")
        if len(c) < 12 or c[0] != "5":
            continue
        try:
            words.append({"left": int(c[6]), "top": int(c[7]),
                          "w": int(c[8]), "h": int(c[9]),
                          "conf": float(c[10]), "text": c[11]})
        except ValueError:
            continue
    return [w for w in words if w["text"].strip()]


def composite_frame(crops: list[dict], out_dir: Path, tag: str):
    """Stack crops vertically on white, SEP_PX white gaps. Returns (png_path, cell_y_ranges)."""
    from PIL import Image
    imgs = []
    for c in crops:
        im = Image.open(c["path"]).convert("RGB")
        imgs.append((c, im))
    w = max(im.width for _, im in imgs)
    h = sum(im.height for _, im in imgs) + SEP_PX * (len(imgs) - 1)
    canvas = Image.new("RGB", (w, h), (255, 255, 255))
    y = 0
    ranges = []
    for c, im in imgs:
        canvas.paste(im, (0, y))
        ranges.append({"id": c["id"], "expected": c["expected"],
                       "region": c["region"], "y0": y, "y1": y + im.height})
        y += im.height + SEP_PX
    out = out_dir / "composites" / f"{tag}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, "PNG")
    return out, ranges


def batch_cell_texts(tsv_text: str, ranges: list[dict]) -> dict:
    words = parse_tsv_words(tsv_text)
    res = {r["id"]: [] for r in ranges}
    for w in words:
        cy = w["top"] + w["h"] / 2
        for r in ranges:
            if r["y0"] <= cy < r["y1"]:
                res[r["id"]].append(w)
                break
    out = {}
    for r in ranges:
        ws = sorted(res[r["id"]], key=lambda w: (w["top"], w["left"]))
        out[r["id"]] = " ".join(w["text"] for w in ws)
    return out


def upscale_png(src: Path, factor: int, out_dir: Path, tag: str) -> Path:
    from PIL import Image
    im = Image.open(src).convert("RGB")
    im2 = im.resize((im.width * factor, im.height * factor), Image.Resampling.LANCZOS)
    out = out_dir / "variants" / f"{tag}_x{factor}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    im2.save(out, "PNG")
    return out


def summarize(records: list[dict]) -> dict:
    by = {}
    for r in records:
        key = (r["variant"], r["set"], r.get("region", "-"))
        b = by.setdefault(key, {"n": 0, "exact": 0, "exact_ci": 0, "ms": []})
        b["n"] += 1
        b["ms"].append(r["ms"])
        if r.get("exact"):
            b["exact"] += 1
        if r.get("exact_ci"):
            b["exact_ci"] += 1
    out = {}
    for (v, s, reg), b in sorted(by.items()):
        ms = sorted(b["ms"])
        out[f"{v}|{s}|{reg}"] = {
            "calls": b["n"], "exact": f"{b['exact']}/{b['n']}",
            "exact_ci": f"{b['exact_ci']}/{b['n']}",
            "ms_mean": round(sum(ms) / len(ms), 2),
            "ms_median": round(ms[len(ms) // 2], 2),
            "ms_min": round(ms[0], 2), "ms_max": round(ms[-1], 2),
        }
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine", default=str(DEFAULT_ENGINE))
    ap.add_argument("--out", type=Path, default=ROOT / "lab/tasks/T-665-evidence")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--sets", nargs="+", default=["t652-5frames", "t664-runs"])
    ap.add_argument("--only", choices=["all", "single", "batch"], default="all")
    args = ap.parse_args(argv)
    args.out = args.out.resolve()

    engine = Path(args.engine)
    assert engine.is_file(), engine
    assert (engine.parent / "tessdata" / "eng.traineddata").is_file()
    args.out.mkdir(parents=True, exist_ok=True)

    sets = build_crop_sets()
    records: list[dict] = []
    composites_meta: list[dict] = []
    neg: list[dict] = []

    # warm-up (excluded from timing stats but recorded)
    first = sets["t652-5frames"]["frames"][0]["crops"][0]
    _, warm_ms, _ = ocr(engine, first["path"], 6)

    all_crops = []  # (set_name, crop dict, group key or None)
    for sname in args.sets:
        s = sets[sname]
        if s["kind"] == "frames":
            for fr in s["frames"]:
                for c in fr["crops"]:
                    all_crops.append((sname, c, f"frame{fr['frame']}"))
        else:
            for c in s["crops"]:
                all_crops.append((sname, c, None))

    # ---------- variant A + C(psm 7/11/12) + D(2x/3x) on single crops ----------
    if args.only in ("all", "single"):
      for sname, c, _grp in all_crops:
        cid = c["id"]
        # A: psm 6 baseline
        for rep in range(args.reps):
            text, ms, _ = ocr(engine, c["path"], 6)
            records.append({"variant": "A_psm6", "set": sname, "id": cid,
                            "region": c["region"], "expected": c["expected"],
                            "rep": rep, "ms": round(ms, 2), "text": text,
                            "exact": norm(text) == c["expected"],
                            "exact_ci": norm(text).casefold() == c["expected"].casefold(),
                            "png": str(c["path"].relative_to(ROOT)).replace("\\", "/")})
        # C: psm sweep extras
        for psm in (7, 11, 12):
            for rep in range(args.reps):
                text, ms, _ = ocr(engine, c["path"], psm)
                records.append({"variant": f"C_psm{psm}", "set": sname, "id": cid,
                                "region": c["region"], "expected": c["expected"],
                                "rep": rep, "ms": round(ms, 2), "text": text,
                                "exact": norm(text) == c["expected"],
                                "exact_ci": norm(text).casefold() == c["expected"].casefold(),
                                "png": str(c["path"].relative_to(ROOT)).replace("\\", "/")})
        # D: upscale sweep (1x is variant A)
        for factor in (2, 3):
            up = upscale_png(c["path"], factor, args.out, cid.replace("/", "__"))
            for rep in range(args.reps):
                text, ms, _ = ocr(engine, up, 6)
                records.append({"variant": f"D_up{factor}x", "set": sname, "id": cid,
                                "region": c["region"], "expected": c["expected"],
                                "rep": rep, "ms": round(ms, 2), "text": text,
                                "exact": norm(text) == c["expected"],
                                "exact_ci": norm(text).casefold() == c["expected"].casefold(),
                                "png": str(up.relative_to(ROOT)).replace("\\", "/")})

    # ---------- variant B: batched composite per frame (t652 set only) ----------
    if args.only in ("all", "batch") and "t652-5frames" in args.sets:
        for fr in sets["t652-5frames"]["frames"]:
            comp, ranges = composite_frame(fr["crops"], args.out, f"frame{fr['frame']}")
            composites_meta.append({"frame": fr["frame"],
                                    "png": str(comp.relative_to(ROOT)).replace("\\", "/"),
                                    "sha256": sha(comp), "cells": ranges})
            for psm in (6, 11):
                for rep in range(args.reps):
                    tsv, ms, _ = ocr(engine, comp, psm, tsv=True)
                    cells = batch_cell_texts(tsv, ranges)
                    for r in ranges:
                        text = cells[r["id"]]
                        records.append({"variant": f"B_batch_psm{psm}", "set": "t652-5frames",
                                        "id": r["id"], "region": r["region"],
                                        "expected": r["expected"], "rep": rep,
                                        "ms": round(ms, 2), "text": text,
                                        "ms_note": "shared call: ms is the FULL composite call, "
                                                   "attributed to each cell; compare per-frame totals",
                                        "exact": norm(text) == r["expected"],
                                        "exact_ci": norm(text).casefold() == r["expected"].casefold(),
                                        "png": str(comp.relative_to(ROOT)).replace("\\", "/")})
                    # stash raw tsv of first rep for audit
                    if rep == 0:
                        (args.out / "composites" / f"frame{fr['frame']}_psm{psm}.tsv").write_text(
                            tsv, encoding="utf-8")

    # ---------- negative control: blank PNGs must not produce expected strings ----------
    from PIL import Image, ImageDraw
    blank_dir = args.out / "negctl"
    blank_dir.mkdir(parents=True, exist_ok=True)
    expected_all = {c["expected"] for _, c, _ in all_crops}
    for name, size, color in [("blank_white", (130, 24), (255, 255, 255)),
                              ("blank_gray", (64, 30), (128, 128, 128))]:
        bp = blank_dir / f"{name}.png"
        Image.new("RGB", size, color).save(bp, "PNG")
        for rep in range(2):
            text, ms, _ = ocr(engine, bp, 6)
            hit = [e for e in expected_all if norm(e).casefold() in norm(text).casefold()]
            neg.append({"id": name, "rep": rep, "ms": round(ms, 2),
                        "text": text, "expected_hits": hit})

    # merge with previous partial run if this is a --only rerun
    out_json = args.out / "ocr-batch-results.json"
    if args.only != "all" and out_json.is_file():
        prev = json.loads(out_json.read_text(encoding="utf-8"))
        prev_variants = {r["variant"] for r in records}
        records = [r for r in prev.get("records", []) if r["variant"] not in prev_variants] + records
        neg = prev.get("negative_control", neg) if not neg else neg
        composites_meta = prev.get("composites", composites_meta) if args.only == "single" else composites_meta

    report = {
        "schema": SCHEMA,
        "status": "RECORDED",
        "engine": str(engine),
        "engine_sha256": sha(engine),
        "tessdata_sha256": sha(engine.parent / "tessdata" / "eng.traineddata"),
        "warmup_ms": round(warm_ms, 2),
        "reps": args.reps,
        "sep_px": SEP_PX,
        "normalization": "collapse whitespace, strip; exact = norm(text)==expected (case-sensitive); exact_ci also recorded",
        "timing_scope": "wall ms of one tesseract CLI call (communicate); excludes PNG write, PIL, process spawn setup",
        "crop_sets": {s: {"kind": sets[s]["kind"],
                          "n_crops": (sum(len(f["crops"]) for f in sets[s]["frames"])
                                      if sets[s]["kind"] == "frames" else len(sets[s]["crops"]))}
                      for s in args.sets},
        "negative_control": neg,
        "composites": composites_meta,
        "summary": summarize(records),
        "records": records,
    }
    tmp = out_json.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, out_json)
    print(json.dumps({"out": str(out_json), "records": len(records),
                      "warmup_ms": report["warmup_ms"],
                      "neg_hits": sum(len(n["expected_hits"]) for n in neg)}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
