#!/usr/bin/env python3
"""T-299: temp-home in-app screenshot runner for UI-VISUAL (no /ask, no active root/keys)."""
from __future__ import annotations

import argparse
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
EV = ROOT / "lab" / "tasks" / "T-299-evidence"
BASE = Path(r"C:\111\herness-lab\temp-ui-t299")
TEMPLATE = BASE / "template"
EXE = ROOT / "herness-ui" / "target" / "release" / "herness-ui.exe"


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(EV / "explore"))
    ap.add_argument("--only", default="")
    ap.add_argument("--delay", type=int, default=3200)
    ap.add_argument("--timeout", type=int, default=35)
    return ap.parse_args()


# Env-only scenarios; interactive scenarios handled by capture_interactive.py.
SCENARIOS = [
    {"name": "feed-1280x720", "w": 1280, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3"}},
    {"name": "feed-1536x864", "w": 1536, "h": 864, "env": {"HERNESS_UI_KEEP_LAST": "3"}},
    {"name": "feed-narrow-960x720", "w": 960, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3"}},
    {"name": "composer-single-1280x720", "w": 1280, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_DEMO_INPUT": "Короткий вопрос одним сообщением"}},
    {"name": "composer-long-1280x720", "w": 1280, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_DEMO_INPUT": "long"}},
    {"name": "composer-long-1536x864", "w": 1536, "h": 864, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_DEMO_INPUT": "long"}},
    {"name": "composer-long-narrow-960x720", "w": 960, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_DEMO_INPUT": "long"}},
    {"name": "pending-1280x720", "w": 1280, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_DEMO_PENDING": "1"}},
    {"name": "live-1280x720", "w": 1280, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_DEMO_LIVE": "1"}},
    {"name": "error-demo-1280x720", "w": 1280, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_DEMO_ERROR": "1"}},
    {"name": "archive-collapsed-1280x720", "w": 1280, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "2"}},
    {"name": "archive-expanded-1280x720", "w": 1280, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "2", "HERNESS_UI_SHOW_ARCHIVE": "1"}},
    {"name": "board-1280x720", "w": 1280, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_BOARD_OPEN": "completed"}},
    {"name": "board-1536x864", "w": 1536, "h": 864, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_BOARD_OPEN": "completed"}},
    {"name": "board-narrow-960x720", "w": 960, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_BOARD_OPEN": "completed"}},
    {"name": "settings-1280x720", "w": 1280, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_OPEN_PANEL": "settings"}},
    {"name": "settings-1536x864", "w": 1536, "h": 864, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_OPEN_PANEL": "settings"}},
    {"name": "settings-narrow-960x720", "w": 960, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_OPEN_PANEL": "settings"}},
    {"name": "usage-1280x720", "w": 1280, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_OPEN_USAGE": "1"}},
    {"name": "usage-1536x864", "w": 1536, "h": 864, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_OPEN_USAGE": "1"}},
    {"name": "usage-narrow-960x720", "w": 960, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_OPEN_USAGE": "1"}},
    {"name": "plus-menu-1280x720", "w": 1280, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_OPEN_MENU": "1"}},
    {"name": "plus-menu-model-1536x864", "w": 1536, "h": 864, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_OPEN_MENU": "1", "HERNESS_UI_MENU_FOCUS_MODEL": "1"}},
    {"name": "sessions-1280x720", "w": 1280, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_SIDEBAR": "history"}},
    {"name": "sessions-1536x864", "w": 1536, "h": 864, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_SIDEBAR": "history"}},
    {"name": "shortcuts-focus-trap-1280x720", "w": 1280, "h": 720, "env": {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_DEMO_SHORTCUTS": "1"}},
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    args = parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    raw_dir = out / "raw"
    raw_dir.mkdir(exist_ok=True)
    results = []
    for sc in SCENARIOS:
        if args.only and args.only != sc["name"]:
            continue
        run = BASE / "runs" / ("explore-" + sc["name"])
        if run.exists():
            shutil.rmtree(run)
        shutil.copytree(TEMPLATE, run)
        raw = raw_dir / f"{sc['name']}-raw.png"
        env = os.environ.copy()
        env.update({
            "HERNESS_UI_HOME": str(run / "home"), "HERNESS_ROOT": str(run / "root"),
            "HERNESS_ENV_DIR": str(run / "env"), "HERNESS_UI_REDUCE_MOTION": "1",
            "HERNESS_UI_NO_AUTOMIN": "1",
        })
        env.update(sc.get("env", {}))
        cmd = [str(EXE), "--root", str(run / "root"), "--screenshot", str(raw),
               "--screenshot-delay-ms", str(args.delay), "--size", f"{sc['w']}x{sc['h']}"]
        t0 = time.time()
        try:
            p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=args.timeout)
            rc, stdout, stderr = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as e:
            rc, stdout, stderr = -999, str(e.stdout or ""), str(e.stderr or "") + " TIMEOUT"
        elapsed = round(time.time() - t0, 2)
        shot = out / f"{sc['name']}.png"
        if raw.exists():
            with Image.open(raw) as im:
                raw_size = list(im.size)
                if im.size != (sc["w"], sc["h"]):
                    im.resize((sc["w"], sc["h"]), Image.Resampling.LANCZOS).save(shot, optimize=True)
            if not shot.exists():
                shutil.copyfile(raw, shot)
            rec = {
                "name": sc["name"], "width": sc["w"], "height": sc["h"], "raw_size": raw_size,
                "raw_file": str(raw.relative_to(out)).replace("\\", "/"),
                "file": shot.name, "bytes": shot.stat().st_size, "sha256": sha(shot),
                "raw_sha256": sha(raw), "raw_bytes": raw.stat().st_size,
                "env": sc.get("env", {}), "exit": rc, "elapsed_s": elapsed,
                "note": sc.get("note", ""),
            }
        else:
            rec = {"name": sc["name"], "width": sc["w"], "height": sc["h"], "exit": rc,
                   "elapsed_s": elapsed, "env": sc.get("env", {}), "error": "NO_SCREENSHOT"}
        log = run / "home" / "logs" / "client.log"
        logdir = out / "logs" / sc["name"]
        logdir.mkdir(parents=True, exist_ok=True)
        if log.exists():
            shutil.copyfile(log, logdir / "client.log")
        (logdir / "stderr.txt").write_text(stderr, encoding="utf-8", errors="replace")
        (logdir / "stdout.txt").write_text(stdout, encoding="utf-8", errors="replace")
        # preserve modified temp state for diagnosis, but never active data
        state = run / "home" / "data" / "state.json"
        if state.exists():
            shutil.copyfile(state, logdir / "state-after.json")
        results.append(rec)
        print(json.dumps({k: rec.get(k) for k in ("name", "width", "height", "raw_size", "bytes", "exit", "elapsed_s")}, ensure_ascii=False))
        shutil.rmtree(run)
    (out / "manifest.json").write_text(json.dumps({
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "exe": str(EXE), "exe_sha256": sha(EXE),
        "scenarios": results,
        "note": "In-app --screenshot on synthetic temp-home; no /ask; raw is physical DPI capture; file is logical-size downscale.",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if all(r.get("exit") == 0 for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
