#!/usr/bin/env python3
"""T-345 Goal Map R3 / taskqueue screenshots (synthetic temp-home only)."""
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
EV = ROOT / "lab" / "tasks" / "T-345-evidence"
BASE = Path(r"C:\111\herness-lab\temp-ui-t345")
TEMPLATE = BASE / "template"
EXE = Path(r"C:\111\herness-ui-rs\target\debug\herness-ui.exe")
SCREENS = EV / "screens"

STANDARD = {
    "HERNESS_UI_KEEP_LAST": "3",
    "HERNESS_UI_NO_AUTOMIN": "1",
    "HERNESS_UI_REDUCE_MOTION": "1",
    "HERNESS_WARM_PORT": "8799",
    "HERNESS_UI_GOALMAP": "1",
    "HERNESS_UI_GOALMAP_SELECT": "g-1-3",
}

# name, logical --size, final w x h, extra env, remove taskqueue?
CASES = [
    ("tree-with-tasks-1477x1014", "1181.6x811.2", 1477, 1014, {"HERNESS_UI_GOALMAP_VIEW": "tree"}, False),
    ("tree-with-tasks-1280x720", "1280x720", 1280, 720, {"HERNESS_UI_GOALMAP_VIEW": "tree"}, False),
    ("tree-with-tasks-narrow-900x700", "900x700", 900, 700, {"HERNESS_UI_GOALMAP_VIEW": "tree"}, False),
    ("map-with-tasks-1477x1014", "1181.6x811.2", 1477, 1014, {"HERNESS_UI_GOALMAP_VIEW": "map"}, False),
    ("map-with-tasks-1280x720", "1280x720", 1280, 720, {"HERNESS_UI_GOALMAP_VIEW": "map"}, False),
    ("map-with-tasks-narrow-900x700", "900x700", 900, 700, {"HERNESS_UI_GOALMAP_VIEW": "map"}, False),
    ("queue-populated-1477x1014", "1181.6x811.2", 1477, 1014, {"HERNESS_UI_GOALMAP_VIEW": "queue"}, False),
    ("queue-populated-1280x720", "1280x720", 1280, 720, {"HERNESS_UI_GOALMAP_VIEW": "queue"}, False),
    ("queue-populated-narrow-900x700", "900x700", 900, 700, {"HERNESS_UI_GOALMAP_VIEW": "queue"}, False),
    ("queue-queued-1477x1014", "1181.6x811.2", 1477, 1014, {"HERNESS_UI_GOALMAP_VIEW": "queue", "HERNESS_UI_QUEUE_SCROLL_Y": "285"}, False),
    ("queue-queued-1280x720", "1280x720", 1280, 720, {"HERNESS_UI_GOALMAP_VIEW": "queue", "HERNESS_UI_QUEUE_SCROLL_Y": "285"}, False),
    ("queue-queued-narrow-900x700", "900x700", 900, 700, {"HERNESS_UI_GOALMAP_VIEW": "queue", "HERNESS_UI_QUEUE_SCROLL_Y": "285"}, False),
    ("queue-empty-1280x720", "1280x720", 1280, 720, {"HERNESS_UI_GOALMAP_VIEW": "queue"}, True),
    ("queue-running-animated-1280x720", "1280x720", 1280, 720, {"HERNESS_UI_GOALMAP_VIEW": "queue", "HERNESS_UI_REDUCE_MOTION": "0"}, False),
    ("queue-after-reorder-1280x720", "1280x720", 1280, 720, {"HERNESS_UI_GOALMAP_VIEW": "queue", "HERNESS_UI_QUEUE_SCROLL_Y": "285", "HERNESS_UI_QUEUE_MOVE": "tq-6:0"}, False),
    ("queue-done-collapsed-1280x720", "1280x720", 1280, 720, {"HERNESS_UI_GOALMAP_VIEW": "queue", "HERNESS_UI_QUEUE_SCROLL_BOTTOM": "1"}, False),
    ("queue-done-expanded-1280x720", "1280x720", 1280, 720, {"HERNESS_UI_GOALMAP_VIEW": "queue", "HERNESS_UI_QUEUE_SCROLL_BOTTOM": "1", "HERNESS_UI_QUEUE_DONE_OPEN": "1"}, False),
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    SCREENS.mkdir(parents=True, exist_ok=True)
    rawdir = EV / "raw"
    rawdir.mkdir(exist_ok=True)
    out = []
    for name, logical, w, h, extra, remove_queue in CASES:
        run = BASE / "runs" / ("run-" + name)
        if run.exists():
            shutil.rmtree(run)
        shutil.copytree(TEMPLATE, run)
        if remove_queue:
            q = run / "home/data/taskqueue.json"
            if q.exists():
                q.unlink()
        raw = rawdir / (name + "-raw.png")
        for p in (raw, rawdir / (name + "-raw.png")):
            if p.exists():
                p.unlink()
        env = {k: v for k, v in os.environ.items() if not k.startswith("HERNESS_")}
        env.update({
            "HERNESS_UI_HOME": str(run / "home"),
            "HERNESS_ROOT": str(run / "root"),
            "HERNESS_ENV_DIR": str(run / "env"),
        })
        env.update(STANDARD)
        env.update(extra)
        cmd = [str(EXE), "--root", str(run / "root"), "--screenshot", str(raw), "--size", logical, "--screenshot-delay-ms", "2500"]
        t0 = time.time()
        try:
            p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=40)
            rc = p.returncode
            err = p.stderr
        except subprocess.TimeoutExpired as exc:
            rc = -999
            err = str(exc)
        with Image.open(raw) as im:
            raw_size = list(im.size)
            dest = SCREENS / (name + ".png")
            if im.size != (w, h):
                im.resize((w, h), Image.Resampling.LANCZOS).save(dest, optimize=True)
            else:
                shutil.copyfile(raw, dest)
        out.append({
            "name": name, "file": f"screens/{name}.png", "width": w, "height": h,
            "raw_size": raw_size, "logical_size": logical, "env": extra,
            "remove_taskqueue": remove_queue, "exit": rc,
            "elapsed_s": round(time.time() - t0, 2),
            "bytes": (SCREENS / (name + ".png")).stat().st_size,
            "sha256": sha(SCREENS / (name + ".png")),
            "stderr_tail": err[-300:] if rc != 0 else "",
        })
        print(name, raw_size, (SCREENS / (name + ".png")).stat().st_size, "rc", rc)
        shutil.rmtree(run, ignore_errors=True)
    index = {
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "task": "T-345 Goal Map R3 / taskqueue screenshots",
        "ui_head": subprocess.check_output(["git", "-C", r"C:\111\herness-ui-rs", "rev-parse", "HEAD"], text=True).strip(),
        "exe": str(EXE), "exe_sha256": sha(EXE),
        "fixture": "T-299-derived temp home/root with current goalmap 7 goals/10 revisions + gtd 7/6 + fixture-taskqueue-10.json (10 tasks: running 1, waiting_owner 1, queued 4, blocked 1, done 3); synthetic only, no /ask/active data/keys",
        "cases": out,
    }
    (EV / "capture-manifest.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("TOTAL", len(out), "failures", sum(1 for x in out if x["exit"] != 0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
