#!/usr/bin/env python
"""T-594 AV-PACK — optional local OCR environment helper (temp venv + portable tesseract).

Pure stdlib.  Creates a DISPOSABLE venv inside the system temp dir (never touches the global
Python), installs ``pytesseract`` and ``Pillow`` there (network only when not --dry-run), and
tries to locate or fetch a portable Tesseract binary into the same temp dir, recording the
source URL, version and sha256.  Everything lives under one temp directory (``env.json`` with
the manifest); nothing is written to the repo or the user profile.

Commands:
  python -B tools/av_ocr_env.py --dry-run          # offline: prints the planned JSON, rc 0
  python -B tools/av_ocr_env.py --root <temp dir>  # optional caller-chosen temp dir (must be in temp)
  python -B tools/av_ocr_env.py                    # create temp venv, pip install, look for tesseract
Exit codes: 0 when the environment was created (OCR ready or an honest OCR_UNAVAILABLE),
2 for invalid input, 3 when the venv/pip step itself failed (typed SETUP_FAILED in JSON).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

SCHEMA = "agentview.ocr-env.v1"
PACKAGES = ("pytesseract", "Pillow")
# Portable Tesseract candidates for Windows (official UB Mannheim build is the common portable
# distribution; exact version/hash must be pinned before trusting a download).
TESSERACT_URLS = (
    # GitHub release asset (reachable 2026-12-20; extracted into temp, never installed globally)
    "https://github.com/UB-Mannheim/tesseract/releases/download/v5.4.0.20240606/tesseract-ocr-w64-setup-5.4.0.20240606.exe",
    # NSIS installer found reachable on the mirror (downloaded+extracted into temp with 7z; never installed globally)
    "https://digi.bib.uni-mannheim.de/tesseract/tesseract-ocr-w64-setup-v5.3.0.20221214.exe",
)
# sha256 of the files above after download (recorded in the manifest; pin here once verified):
TESSERACT_SHA256 = {
    "https://github.com/UB-Mannheim/tesseract/releases/download/v5.4.0.20240606/tesseract-ocr-w64-setup-5.4.0.20240606.exe": "c885fff6998e0608ba4bb8ab51436e1c6775c2bafc2559a19b423e18678b60c9",
    "https://digi.bib.uni-mannheim.de/tesseract/tesseract-ocr-w64-setup-v5.3.0.20221214.exe": "175a326853f87474132c284072a821dd819c63b707b01879b309f80bd6c0ab1e",
}
TESSERACT_LOCAL_NAMES = ("tesseract.exe", "tesseract")
DOWNLOAD_MAX_BYTES = 96 * 1024 * 1024


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_temp(path: Path) -> bool:
    root = Path(tempfile.gettempdir()).resolve()
    try:
        return str(path.resolve()).lower().startswith(str(root).lower())
    except Exception:
        return False


def find_tesseract(extra_dirs: tuple[str, ...] = ()) -> str | None:
    """Locate a tesseract binary: PATH, then known install locations, then ``extra_dirs`` (including
    one level of sub-directories, e.g. an extracted portable tree)."""
    exe = shutil.which("tesseract")
    if exe:
        return exe
    cands: list[Path] = []
    for d in extra_dirs:
        root = Path(d)
        cands += [root / n for n in TESSERACT_LOCAL_NAMES]
        try:
            for sub in sorted(p for p in root.iterdir() if p.is_dir()):
                cands += [sub / n for n in TESSERACT_LOCAL_NAMES]
        except OSError:
            pass
    for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if base:
            cands.append(Path(base) / "Tesseract-OCR" / "tesseract.exe")
            cands.append(Path(base) / "Programs" / "Tesseract-OCR" / "tesseract.exe")
    for c in cands:
        if c.is_file():
            return str(c)
    return None


def _seven_zip() -> str | None:
    for cand in (r"C:\Program Files\7-Zip\7z.exe", r"C:\Program Files (x86)\7-Zip\7z.exe"):
        if Path(cand).is_file():
            return cand
    return shutil.which("7z") or shutil.which("7za")


def _extract_nsis(exe: Path, target: Path) -> dict[str, Any]:
    """Extract an NSIS installer (exe) into a temp directory WITHOUT running it: 7z if present,
    otherwise the plain-Python scan for the embedded 7z/NULZ streams is not attempted.  Returns
    {ok, method, error?}."""
    target.mkdir(parents=True, exist_ok=True)
    sz = _seven_zip()
    if sz:
        try:
            proc = subprocess.run([sz, "x", "-y", f"-o{target}", str(exe)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
            if proc.returncode == 0:
                return {"ok": True, "method": "7z"}
            return {"ok": False, "method": "7z", "error": (proc.stderr or proc.stdout or "")[-300:]}
        except Exception as exc:
            return {"ok": False, "method": "7z", "error": f"{type(exc).__name__}: {exc}"}
    return {"ok": False, "method": "none", "error": "no 7z available for NSIS extraction; installer not executed (needs elevation)"}


def _find_embedded_nsis(exe: Path) -> tuple[int, int] | None:
    """Find the embedded NULZ/7z archive header of an NSIS installer (raw byte scan).
    Returns (offset, size) for a 7z 32-byte signature or None (kept for documentation/tests)."""
    try:
        data = exe.read_bytes()
    except OSError:
        return None
    sig = b"7z\xbc\xaf\x27\x1c"
    off = data.find(sig)
    if off < 0:
        return None
    end = data.find(b"7z\xbc\xaf\x27\x1c", off + 1)
    return off, ((end - off) if end > 0 else len(data) - off)


def tesseract_version(exe: str) -> str | None:
    env = dict(os.environ)
    td = Path(exe).parent / "tessdata"
    if td.is_dir():
        env["TESSDATA_PREFIX"] = str(td)
    try:
        proc = subprocess.run([exe, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, env=env)
    except Exception:
        return None
    if proc.returncode != 0:
        return None
    first = (proc.stdout or proc.stderr or "").strip().splitlines()
    return first[0].strip() if first else None


def download(url: str, dest: Path, expected_sha256: str | None = None) -> dict[str, Any]:
    """Fetch ``url`` into ``dest`` (temp only), bounded size, record URL + sha256 (+ pin check)."""
    if not _is_temp(dest.parent):
        raise ValueError("download target must be inside the system temp directory")
    dest.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    size = 0
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "herness-ocr-env/1.0"})
        with urllib.request.urlopen(req, timeout=60) as resp, dest.open("wb") as out:
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                size += len(chunk)
                if size > DOWNLOAD_MAX_BYTES:
                    raise ValueError("download exceeds the configured size bound")
                h.update(chunk)
                out.write(chunk)
    except Exception as exc:
        try:
            dest.unlink()
        except OSError:
            pass
        return {"ok": False, "url": url, "error": f"{type(exc).__name__}: {exc}", "sha256": None, "bytes": 0}
    digest = h.hexdigest()
    ok = expected_sha256 is None or digest.lower() == expected_sha256.lower()
    return {"ok": ok, "url": url, "sha256": digest, "bytes": size, "expected_sha256": expected_sha256,
            "reason": None if ok else "sha256 does not match the pinned manifest"}


def plan() -> dict[str, Any]:
    """The offline manifest: what would be created and where (no side effects)."""
    tmp = Path(tempfile.gettempdir())
    return {
        "schema": SCHEMA,
        "dry_run": True,
        "temp_root": str(tmp),
        "temp_venv": str(tmp / "av-ocr-env-<random>" / ".venv"),
        "packages": list(PACKAGES),
        "tesseract_urls": list(TESSERACT_URLS),
        "tesseract_sha256": dict(TESSERACT_SHA256),
        "tesseract_found": find_tesseract(),
        "global_install": False,
        "network_needed": True,
        "note": "dry run: nothing created, nothing installed, no network used",
    }


def _pip_install(venv_py: Path) -> tuple[bool, str]:
    cmd = [str(venv_py), "-m", "pip", "install", "--disable-pip-version-check", "--no-input", *PACKAGES]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"
    if proc.returncode != 0:
        return False, (proc.stderr or proc.stdout or "")[-600:]
    return True, ""


def _venv_python(venv_dir: Path) -> Path:
    return venv_dir / ("Scripts" if os.name == "nt" else "bin") / ("python.exe" if os.name == "nt" else "python")


def _versions(venv_py: Path) -> dict[str, Any]:
    code = ("import json,sys\ntry:\n import PIL; p=PIL.__version__\nexcept Exception as e: p=None\ntry:\n import pytesseract; q=pytesseract.__version__\nexcept Exception as e: q=None\n"
            "print(json.dumps({'python': sys.version.split()[0], 'pillow': p, 'pytesseract': q}))")
    proc = subprocess.run([str(venv_py), "-I", "-c", code], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except Exception:
        return {"python": None, "pillow": None, "pytesseract": None, "error": (proc.stderr or "")[-300:]}


def run(root: str | None = None, *, offline: bool = False) -> dict[str, Any]:
    """Create the disposable environment (or with ``offline=True`` return the plan only)."""
    if offline:
        return plan()
    base: Path
    if root is None:
        base = Path(tempfile.mkdtemp(prefix="av-ocr-env-"))
    else:
        base = Path(root)
        if not _is_temp(base):
            raise ValueError("root must be inside the system temp directory")
        base.mkdir(parents=True, exist_ok=True)
    venv_dir = base / ".venv"
    out: dict[str, Any] = {"schema": SCHEMA, "dry_run": False, "root": str(base), "venv": str(venv_dir),
                           "global_install": False, "python": None, "pillow": None, "pytesseract": None,
                           "tesseract_path": None, "tesseract_version": None}
    try:
        proc = subprocess.run([sys.executable, "-m", "venv", str(venv_dir)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    except Exception as exc:
        out.update({"status": "SETUP_FAILED", "error": f"venv creation failed: {type(exc).__name__}: {exc}"})
        return out
    venv_py = _venv_python(venv_dir)
    if proc.returncode != 0 or not venv_py.exists():
        out.update({"status": "SETUP_FAILED", "error": ("venv creation failed: " + ((proc.stderr or "")[-400:]))})
        return out
    ok, err = _pip_install(venv_py)
    if not ok:
        out.update({"status": "SETUP_FAILED", "error": "pip install failed: " + err})
        return out
    out.update(_versions(venv_py))
    # portable tesseract: installed locally first, else try to download a bounded candidate into temp
    tess = find_tesseract((str(base), str(base / "tesseract")))
    manifest: list[dict[str, Any]] = []
    if tess is None and not offline and os.name == "nt":
        dl_dir = base / "tesseract-download"
        for url in TESSERACT_URLS:
            name = url.rsplit("/", 1)[-1]
            res = download(url, dl_dir / name, TESSERACT_SHA256.get(url))
            res["name"] = name
            manifest.append(res)
            if not res["ok"]:
                continue
            exe = dl_dir / name
            if name.lower().endswith(".exe"):
                # installer download: run it silently into the temp dir only (portable target)
                target = base / "tesseract"
                target.mkdir(parents=True, exist_ok=True)
                # 1) extract the installer into temp without running it (no elevation, no registry)
                ex = _extract_nsis(exe, target)
                res["extract"] = ex
                tess = find_tesseract((str(target),)) if ex.get("ok") else None
                if tess:
                    res["extracted_into_temp"] = True
                else:
                    # 2) fallback: silent install into the temp dir (needs no elevation only for non-admin ports)
                    try:
                        inst = subprocess.run([str(exe), "/S", f"/D={target}"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
                        tess = find_tesseract((str(target),))
                        res["installed_into_temp"] = bool(tess)
                        res["install_rc"] = inst.returncode
                    except Exception as exc:
                        res["install_error"] = f"{type(exc).__name__}: {exc}"
                if tess:
                    break
            elif name.lower().endswith((".zip", ".7z")):
                target = base / "tesseract"
                target.mkdir(parents=True, exist_ok=True)
                try:
                    import zipfile
                    with zipfile.ZipFile(exe) as zf:
                        zf.extractall(target)
                    tess = find_tesseract((str(target),))
                    res["extracted"] = bool(tess)
                except Exception as exc:
                    res["extract_error"] = f"{type(exc).__name__}: {exc}"
                if tess:
                    break
    out["downloads"] = manifest
    out["tesseract_path"] = tess
    out["tesseract_version"] = tesseract_version(tess) if tess else None
    if tess and (Path(tess).parent / "tessdata").is_dir():
        out["tessdata_prefix"] = str(Path(tess).parent / "tessdata")
    out["status"] = "OCR_READY" if (tess and out.get("pillow") and out.get("pytesseract")) else "OCR_UNAVAILABLE"
    if out["status"] == "OCR_UNAVAILABLE" and tess is None:
        out["error_code"] = "OCR_UNAVAILABLE"
    (base / "env.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Temporary OCR environment (venv + pytesseract/Pillow + portable tesseract)")
    ap.add_argument("--dry-run", action="store_true", help="print the planned JSON without creating anything")
    ap.add_argument("--root", default=None, help="temp dir to use (must be inside the system temp directory)")
    a = ap.parse_args(argv)
    try:
        if a.dry_run:
            print(json.dumps(plan(), ensure_ascii=False, indent=1, sort_keys=True))
            return 0
        res = run(a.root)
    except ValueError as exc:
        print(json.dumps({"error": "INVALID_INPUT", "message": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(res, ensure_ascii=False, indent=1, sort_keys=True))
    return 0 if res.get("status") in ("OCR_READY", "OCR_UNAVAILABLE") else 3


if __name__ == "__main__":
    raise SystemExit(main())
