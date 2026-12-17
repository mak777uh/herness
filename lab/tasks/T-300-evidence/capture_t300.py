#!/usr/bin/env python3
"""T-300: fresh temp-home plus-menu screenshots after BUG-027 fix (no /ask/active/keys)."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-300-evidence"
BASE = Path(r"C:\111\herness-lab\temp-ui-t299")
TEMPLATE = BASE / "template"
EXE = ROOT / "herness-ui" / "target" / "release" / "herness-ui.exe"
STAMP = datetime.now(timezone.utc).strftime("%Y%m%dT%H%MZ")
REP = ROOT / "lab" / "reports" / f"UI-VISUAL-{STAMP}"
SCREENS = REP / "screens"
RAW = EV / "raw"
SCREENS.mkdir(parents=True, exist_ok=True)
RAW.mkdir(parents=True, exist_ok=True)

SCENARIOS = [
    ("plus-menu-1280x720", 1280, 720),
    ("plus-menu-1536x864", 1536, 864),
    ("plus-menu-narrow-960x720", 960, 720),
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


results = []
for name, w, h in SCENARIOS:
    run = BASE / "runs" / ("t300-" + name)
    if run.exists():
        shutil.rmtree(run)
    shutil.copytree(TEMPLATE, run)
    raw = RAW / f"{name}-raw.png"
    env = os.environ.copy()
    env.update({
        "HERNESS_UI_HOME": str(run / "home"), "HERNESS_ROOT": str(run / "root"),
        "HERNESS_ENV_DIR": str(run / "env"), "HERNESS_UI_REDUCE_MOTION": "1",
        "HERNESS_UI_NO_AUTOMIN": "1", "HERNESS_UI_KEEP_LAST": "3",
        "HERNESS_UI_OPEN_MENU": "1",
    })
    t0 = time.time()
    p = subprocess.run([
        str(EXE), "--root", str(run / "root"), "--screenshot", str(raw),
        "--screenshot-delay-ms", "3200", "--size", f"{w}x{h}",
    ], env=env, capture_output=True, text=True, timeout=35)
    shot = SCREENS / f"{name}.png"
    with Image.open(raw) as im:
        raw_size = list(im.size)
        im.resize((w, h), Image.Resampling.LANCZOS).save(shot, optimize=True)
    log = run / "home" / "logs" / "client.log"
    logdir = EV / "logs" / name
    logdir.mkdir(parents=True, exist_ok=True)
    if log.exists():
        shutil.copyfile(log, logdir / "client.log")
    (logdir / "stderr.txt").write_text(p.stderr, encoding="utf-8", errors="replace")
    results.append({
        "name": name, "width": w, "height": h, "raw_size": raw_size,
        "file": f"screens/{name}.png", "sha256": sha(shot), "bytes": shot.stat().st_size,
        "raw_file": str(raw.relative_to(EV)).replace("\\", "/"), "raw_sha256": sha(raw),
        "env": {"HERNESS_UI_OPEN_MENU": "1", "HERNESS_UI_KEEP_LAST": "3"},
        "exit": p.returncode, "elapsed_s": round(time.time() - t0, 2),
    })
    shutil.rmtree(run)
    print(name, p.returncode, raw_size, shot.stat().st_size)

manifest = {
    "task": "T-300", "stamp": STAMP, "captured_at_utc": datetime.now(timezone.utc).isoformat(),
    "ui_exe": str(EXE), "ui_exe_sha256": sha(EXE),
    "screens": results,
    "note": "fresh temp-home in-app screenshots after BUG-027 plus-menu placement fix; no /ask; synthetic fixture; no real keys",
}
(EV / "capture-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
(EV / "stamp.txt").write_text(STAMP + "\n", encoding="utf-8")
(REP / "index.json").write_text(json.dumps({
    "schema": "herness.ui-visual.index.v1", "id": f"UI-VISUAL-{STAMP}", "task": "T-300",
    "captured_at_utc": manifest["captured_at_utc"], "exe_sha256": manifest["ui_exe_sha256"],
    "screens": results,
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"stamp": STAMP, "rep": str(REP), "exe_sha256": manifest["ui_exe_sha256"]}))
