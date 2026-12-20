#!/usr/bin/env python
"""T-599 AV-OCR-E2E — one reproducible read → OCR → verify pass on our own temp Tk window (CLI).

Flow (Windows only for the live pass; pure verification helpers are offline):
  1. Launch a child process: our own disposable Tk Toplevel (title "AV OCR e2e") with a Label
     "Export saved. Invoice 2026." and a Button "Save" (command does nothing; no input simulated).
  2. The child captures its OWN client area with PrintWindow(PW_RENDERFULLCONTENT) into a DIB
     (GDI, read-only; no screen grab, no external HWND) and saves the PNG to --out dir.
  3. The child runs portable Tesseract (explicit path from a temp env, e.g. the T-594 env or the
     T-592 env) on that PNG: ``tesseract img stdout -l eng --oem 3 --psm 3``.
  4. Verify: the raw OCR text must contain the Label text and the Button text (whitespace-tolerant
     substring check); rc 0 only when both match.  The child exits, everything else is ours.

JSON output (agentview.ocr-e2e.v1): {window_title, ocr_text_blocks, word_recall, raw_cer, ms,
source_layer: "ocr", degraded: true, degraded_reason: "UIA_UNAVAILABLE ...", evidence{...},
expected{label, button}, matched{label, button}, verdict PASS|FAIL|UNAVAILABLE, ...}.
The OCR text is a degraded evidence layer — NOT UIA evidence.  UIA is unavailable on this host
(CUIAutomation not registered); the win32 fallback sees no Tk text (T-597); OCR on rendered
pixels is the read route.
"""
from __future__ import annotations

import argparse
import ctypes as C
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "agentview.ocr-e2e.v1"
TITLE = "AV OCR e2e"
LABEL = "Export saved. Invoice 2026."
BUTTON = "Save"
WIDTH, HEIGHT = 640, 204
PW_RENDERFULLCONTENT = 2

# ---------------------------------------------------------------- pure helpers (offline testable)
def canonical(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def normalise_for_cer(text: str) -> str:
    t = canonical(text)
    t = t.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return t


def levenshtein(a: str, b: str, limit: int | None = None) -> int:
    """Plain DP edit distance (chars); optional early bound for huge inputs."""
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


def raw_cer(reference: str, hypothesis: str) -> float:
    """Raw character error rate = edit distance / len(reference) on whitespace-canonical strings."""
    ref, hyp = normalise_for_cer(reference), normalise_for_cer(hypothesis)
    if not ref:
        return 0.0 if not hyp else 1.0
    return round(levenshtein(ref, hyp) / len(ref), 6)


def _match_ratio(expected: str, text: str) -> float:
    """Fraction of the expected word tokens found in the OCR text (whitespace-normalised, case-insensitive)."""
    want = [w for w in re.split(r"\s+", canonical(expected).lower()) if w]
    have = set(re.findall(r"[a-z0-9]+", canonical(text).lower()))
    if not want:
        return 0.0
    return sum(1 for w in want if w in have) / len(want)


def word_recall(expected: str, text: str) -> float:
    return round(_match_ratio(expected, text), 4)


def expected_substrings() -> list[str]:
    return [LABEL, BUTTON]


def contains_expected(text: str, expected: str) -> bool:
    """Whitespace/case tolerant containment: the expected text must appear as a contiguous token sequence
    bounded by non-alphanumerics on both sides, so the button "Save" is never satisfied by "saved"."""
    want = canonical(expected).lower()
    have = canonical(text).lower()
    if not want:
        return False
    # token sequence match with word boundaries (alnum runs); punctuation/case insensitive
    pat = r"(?<![a-z0-9])" + re.escape(want) + r"(?![a-z0-9])"
    if re.search(pat, have):
        return True
    return False


def verify_text(ocr_text: str, *, label: str = LABEL, button: str = BUTTON,
                reference: str | None = None) -> dict[str, Any]:
    """Pure verification of raw OCR text against the expected Label and Button."""
    matched = {"label": contains_expected(ocr_text, label), "button": contains_expected(ocr_text, button)}
    ref = reference if reference is not None else f"{label} {button}"
    return {
        "matched": matched,
        "both_matched": bool(matched["label"] and matched["button"]),
        "word_recall": {"label": word_recall(label, ocr_text), "button": word_recall(button, ocr_text),
                        "all": word_recall(f"{label} {button}", ocr_text)},
        "raw_cer": raw_cer(ref, ocr_text),
        "raw_cer_definition": "Levenshtein(reference, ocr_text) / len(reference) after whitespace canonicalisation",
        "reference": ref,
    }


def ocr_text_blocks(text: str) -> list[dict[str, Any]]:
    """Structured agent-view-like blocks: one block per non-empty OCR line with bbox-less rows."""
    blocks = []
    for i, line in enumerate((text or "").splitlines()):
        s = line.strip()
        if s:
            blocks.append({"block_id": i, "kind": "text_line", "text": s, "source_layer": "ocr", "evidence_class": "degraded"})
    return blocks


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def find_tesseract_from_env(env_root: str | None = None) -> Path | None:
    """Locate a portable tesseract.exe from a temp env root (T-594 layout: <root>/tesseract/tesseract.exe
    or <root>/tesseract-extracted/tesseract.exe or <root>/tesseract-*/tesseract.exe) or PATH."""
    roots: list[str] = []
    if env_root:
        roots.append(env_root)
    roots += [str(p) for p in sorted(Path(tempfile.gettempdir()).glob("av-ocr-env-*"))]
    for r in roots:
        base = Path(r)
        cands = [base / "tesseract" / "tesseract.exe", base / "tesseract-extracted" / "tesseract.exe"]
        cands += sorted(base.glob("tesseract*/tesseract.exe"))
        for c in cands:
            if c.is_file() and (c.parent / "tessdata" / "eng.traineddata").is_file():
                return c
    import shutil
    exe = shutil.which("tesseract")
    return Path(exe) if exe else None


# ---------------------------------------------------------------- capture (child process, own window only)
def _capture_printwindow(hwnd: int, width: int, height: int, Image):
    """Copy our own window's client pixels via PrintWindow(PW_RENDERFULLCONTENT) into a DIB."""
    u = C.WinDLL("user32", use_last_error=True)
    g = C.WinDLL("gdi32", use_last_error=True)
    u.PrintWindow.argtypes = [C.c_void_p, C.c_void_p, C.c_uint]; u.PrintWindow.restype = C.c_int
    u.GetWindowDC.argtypes = [C.c_void_p]; u.GetWindowDC.restype = C.c_void_p
    u.ReleaseDC.argtypes = [C.c_void_p, C.c_void_p]; u.ReleaseDC.restype = C.c_int
    g.CreateCompatibleDC.argtypes = [C.c_void_p]; g.CreateCompatibleDC.restype = C.c_void_p
    g.DeleteDC.argtypes = [C.c_void_p]; g.DeleteDC.restype = C.c_int
    g.CreateDIBSection.argtypes = [C.c_void_p, C.c_void_p, C.c_uint, C.POINTER(C.c_void_p), C.c_void_p, C.c_uint]; g.CreateDIBSection.restype = C.c_void_p
    g.SelectObject.argtypes = [C.c_void_p, C.c_void_p]; g.SelectObject.restype = C.c_void_p
    g.DeleteObject.argtypes = [C.c_void_p]; g.DeleteObject.restype = C.c_int
    g.GdiFlush.restype = C.c_int
    class BI(C.Structure):
        _fields_ = [("biSize", C.c_uint32), ("biWidth", C.c_int32), ("biHeight", C.c_int32), ("biPlanes", C.c_uint16), ("biBitCount", C.c_uint16),
                    ("biCompression", C.c_uint32), ("biSizeImage", C.c_uint32), ("biXPelsPerMeter", C.c_int32), ("biYPelsPerMeter", C.c_int32),
                    ("biClrUsed", C.c_uint32), ("biClrImportant", C.c_uint32)]
    bmi = BI(); bmi.biSize = C.sizeof(BI); bmi.biWidth = width; bmi.biHeight = -height; bmi.biPlanes = 1; bmi.biBitCount = 32; bmi.biCompression = 0
    src = u.GetWindowDC(C.c_void_p(hwnd))
    mem = None; bmp = None
    try:
        mem = g.CreateCompatibleDC(C.c_void_p(src))
        bits = C.c_void_p()
        bmp = g.CreateDIBSection(C.c_void_p(src), C.byref(bmi), 0, C.byref(bits), None, 0)
        if not (src and mem and bmp and bits):
            raise RuntimeError(f"GDI objects not created (last_error={C.get_last_error()})")
        g.SelectObject(C.c_void_p(mem), C.c_void_p(bmp))
        ok = False
        for attempt in range(3):
            ok = bool(u.PrintWindow(C.c_void_p(hwnd), C.c_void_p(mem), PW_RENDERFULLCONTENT))
            if ok:
                break
            time.sleep(0.075)
        g.GdiFlush()
        if not ok:
            raise RuntimeError(f"PrintWindow returned 0 (last_error={C.get_last_error()})")
        raw = C.string_at(bits, width * height * 4)
        img = Image.frombuffer("RGB", (width, height), raw, "raw", "BGRX", 0, 1).copy()
        return img
    finally:
        if bmp:
            g.DeleteObject(C.c_void_p(bmp))
        if mem:
            g.DeleteDC(C.c_void_p(mem))
        if src:
            u.ReleaseDC(C.c_void_p(hwnd), C.c_void_p(src))


def run_child(out_dir: str, tesseract: str | None, *, screenshot_only: bool = False) -> dict[str, Any]:
    """The child process entry: show own Tk window, capture, OCR, print JSON."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    result: dict[str, Any] = {"role": "child", "pid": os.getpid(), "title": TITLE, "label": LABEL, "button": BUTTON}
    t0 = time.perf_counter()
    import tkinter as tk
    root = tk.Tk()
    try:
        root.title(TITLE)
        root.geometry(f"{WIDTH}x{HEIGHT}+40+40")
        root.resizable(False, False)
        root.configure(bg="#edf2f7")
        try:
            root.tk.call("tk", "scaling", 4 / 3)
        except tk.TclError:
            pass
        label = tk.Label(root, text=LABEL, font=("Segoe UI", 22, "bold"), foreground="#111827", background="#edf2f7", padx=20, pady=22)
        label.pack(anchor="w", padx=20, pady=(16, 8))
        button = tk.Button(root, text=BUTTON, font=("Segoe UI", 12), foreground="#111827", background="#ffffff", command=lambda: None, padx=6, pady=2)
        button.pack(anchor="w", padx=24, pady=(0, 12))
        root.update_idletasks()
        root.deiconify()
        for _ in range(8):
            root.update_idletasks(); root.update(); time.sleep(0.03)
        root.update()
        hwnd = int(root.winfo_id())
        # Tk returns the client child hwnd here; PrintWindow on it renders the client area (T-596 verified)
        result["hwnd"] = hwnd
        result["tk_version"] = str(root.tk.call("info", "patchlevel"))
        from PIL import Image  # must come from the explicit temp include dir or the env's venv python
        img = _capture_printwindow(hwnd, img_w := root.winfo_width(), img_h := root.winfo_height(), Image)
        png = out / "ui.png"
        img.save(png, format="PNG")
        ext = img.getextrema()
        result["capture"] = {"method": "PrintWindow(PW_RENDERFULLCONTENT)", "width": img.width, "height": img.height,
                             "uniform": all(lo == hi for lo, hi in ext), "png_sha256": sha256_file(png),
                             "capture_ms": round((time.perf_counter() - t0) * 1000, 3)}
        result["png"] = str(png)
        if screenshot_only or not tesseract:
            return result
        tess_bin = tesseract
        tdir = Path(tess_bin).parent / "tessdata"
        env = dict(os.environ, TESSDATA_PREFIX=str(tdir))
        t1 = time.perf_counter()
        proc = subprocess.run([tess_bin, str(png), "stdout", "-l", "eng", "--oem", "3", "--psm", "3"], capture_output=True,
                              timeout=60, env=env, stdin=subprocess.DEVNULL)
        ocr_ms = (time.perf_counter() - t1) * 1000
        text = proc.stdout.decode("utf-8", "replace")
        result["ocr"] = {"returned": proc.returncode, "text": text, "stderr": proc.stderr.decode("utf-8", "replace")[:400], "ms": round(ocr_ms, 3),
                         "tesseract": tess_bin, "tesseract_version": _version(tess_bin, env)}
        return result
    finally:
        try:
            root.destroy()
        except Exception:
            pass


def _version(tess_bin: str, env: dict[str, str]) -> str | None:
    try:
        r = subprocess.run([tess_bin, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15, env=env)
        lines = (r.stdout or r.stderr or "").strip().splitlines()
        return lines[0].strip() if lines else None
    except Exception:
        return None


# ---------------------------------------------------------------- main pass (parent process)
def run_pass(out_dir: str, tesseract: str | None = None, *, timeout_s: float = 120.0) -> dict[str, Any]:
    """Launch the child (own Tk window), get its capture+OCR JSON, verify, and return the transcript."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    child_py = str(out / "_child_result.json")
    cmd = [sys.executable, "-B", str(Path(__file__).resolve()), "--child", "--out-dir", str(out)]
    if tesseract:
        cmd += ["--tesseract", tesseract]
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return _transcript(out={}, out_dir=out, error="CHILD_TIMEOUT", ms=round((time.perf_counter() - t0) * 1000, 3))
    total_ms = round((time.perf_counter() - t0) * 1000, 3)
    child: dict[str, Any] = {}
    stdout = proc.stdout or ""
    # the child prints one JSON object (last non-empty line or the whole stdout)
    try:
        child = json.loads(stdout[stdout.find("{"):stdout.rfind("}") + 1]) if "{" in stdout else {}
    except Exception:
        child = {}
    if not child:
        return _transcript(out={}, out_dir=out, error=f"CHILD_FAILED rc={proc.returncode} stderr={proc.stderr[-300:]}", ms=total_ms)
    return _transcript(child=child, out_dir=out, child_rc=proc.returncode, ms=total_ms)


def _base_degraded() -> dict[str, Any]:
    return {"source_layer": "ocr", "degraded": True, "evidence_class": "degraded",
            "degraded_reason": "UIA_UNAVAILABLE: CUIAutomation not registered on this host; Win32 fallback cannot read Tk labels (T-597); OCR on rendered pixels is the read route"}


def _transcript(*, child: dict[str, Any] | None = None, out: dict[str, Any] | None = None, out_dir: Path | None = None,
                error: str | None = None, ms: float = 0.0, child_rc: int | None = None) -> dict[str, Any]:
    child = child or {}
    png = Path(child["png"]) if child.get("png") else None
    ocr = child.get("ocr") or {}
    text = ocr.get("text", "") if ocr else ""
    ver = verify_text(text) if (ocr and ocr.get("returned") == 0) else None
    blocks = ocr_text_blocks(text)
    out_json = out if out is not None else {}
    # the capture is the client area only (caption bar not included), so the window title is recorded
    # from the Tk window but is NOT required in the OCR text; rc0 depends on Label and Button only
    title_ok = contains_expected(text, child.get("title", "")) if child.get("title") else None
    verdict = "UNAVAILABLE"
    if ver is not None:
        verdict = "PASS" if ver["both_matched"] else "FAIL"
    if not child:
        verdict = "UNAVAILABLE"
    t = {
        "schema": SCHEMA,
        "verdict": verdict,
        **_base_degraded(),
        "window_title": child.get("title", TITLE),
        "window_title_ocr_matched": title_ok,
        "ocr_text_blocks": blocks,
        "ocr_text": text,
        "word_recall": (ver or {}).get("word_recall", {"label": 0.0, "button": 0.0, "all": 0.0}),
        "raw_cer": (ver or {}).get("raw_cer"),
        "raw_cer_definition": "Levenshtein(reference, ocr_text)/len(reference) after whitespace canonicalisation; reference = '<label> <button>'",
        "expected": {"label": LABEL, "button": BUTTON, "title": TITLE},
        "matched": (ver or {}).get("matched", {"label": False, "button": False}),
        "ms": {"total": ms, "capture": (child.get("capture") or {}).get("capture_ms"), "ocr": ocr.get("ms") if ocr else None},
        "evidence": {
            "capture_method": "PrintWindow(PW_RENDERFULLCONTENT) on own Tk window in child process",
            "child_pid": child.get("pid"), "child_rc": child_rc, "child_hwnd": child.get("hwnd"),
            "tk_version": child.get("tk_version"),
            "png": str(png) if png else None,
            "png_sha256": sha256_file(png) if png and png.exists() else None,
            "uniform_capture": (child.get("capture") or {}).get("uniform"),
            "ocr_returned": ocr.get("returned") if ocr else None,
            "tesseract": ocr.get("tesseract") if ocr else None,
            "tesseract_version": ocr.get("tesseract_version") if ocr else None,
            "ocr_stderr": (ocr.get("stderr") or "")[:300],
            "error": error,
            "thread_of_evidence": "OCR text from own rendered Tk pixels; NOT UIA evidence; no external window, no input simulated",
        },
        "uia_available": False,
    }
    return t


def plan(out_dir: str | None = None) -> dict[str, Any]:
    """Offline plan (no capture): what would be done and which tesseract would be used."""
    tess = find_tesseract_from_env()
    return {"schema": SCHEMA, "dry_run": True, "title": TITLE, "label": LABEL, "button": BUTTON, "window": [WIDTH, HEIGHT],
            "expected_substrings": expected_substrings(), "tesseract": str(tess) if tess else None,
            "tesseract_available": bool(tess), "out_dir": out_dir, "uia_available": False,
            "note": "live run launches its own temp Tk window in a child process; PrintWindow(PW_RENDERFULLCONTENT) → PNG → portable Tesseract; rc0 only when Label and Button match (window title is recorded and checked as informational: the client capture excludes the caption bar)"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="AV-OCR-E2E: own temp Tk window → PrintWindow PNG → Tesseract → verify")
    ap.add_argument("--out", default=None, help="directory for transcript.json + ui.png (default: temp dir)")
    ap.add_argument("--transcript", default=None, help="path of the transcript JSON (default: <out>/transcript.json)")
    ap.add_argument("--tesseract", default=None, help="explicit tesseract.exe path (else found in temp envs / PATH)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--out-dir", default=None, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.child:
        tess = a.tesseract or (str(find_tesseract_from_env()) if find_tesseract_from_env() else None)
        res = run_child(a.out_dir, tess)
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ocr", {}).get("returned") in (0, None) else 1
    if a.dry_run:
        print(json.dumps(plan(a.out), ensure_ascii=False, indent=1))
        return 0
    out = Path(a.out) if a.out else Path(tempfile.mkdtemp(prefix="av-ocr-e2e-"))
    out.mkdir(parents=True, exist_ok=True)
    tess = a.tesseract or (str(find_tesseract_from_env()) if find_tesseract_from_env() else None)
    t = run_pass(str(out), tess)
    transcript = Path(a.transcript) if a.transcript else out / "transcript.json"
    transcript.parent.mkdir(parents=True, exist_ok=True)
    transcript.write_text(json.dumps(t, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(t, ensure_ascii=False, indent=1))
    if t["verdict"] == "PASS":
        return 0
    if t["verdict"] == "UNAVAILABLE":
        return 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
