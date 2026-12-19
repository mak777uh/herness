#!/usr/bin/env python3
"""T-361/D-144 subtree-assignment screenshots (synthetic temp-home only)."""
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
EV = ROOT / "lab" / "tasks" / "T-361-evidence"
BASE = Path(r"C:\111\herness-lab\temp-ui-t361")
TEMPLATE = BASE / "template"
EXE = Path(r"C:\111\herness-ui-rs\target\release\herness-ui.exe")
SCREENS = EV / "screens"

STANDARD = {
    "HERNESS_UI_KEEP_LAST": "3",
    "HERNESS_UI_NO_AUTOMIN": "1",
    "HERNESS_UI_REDUCE_MOTION": "1",
    "HERNESS_WARM_PORT": "8799",
    "HERNESS_UI_GOALMAP": "1",
    "HERNESS_UI_GOALMAP_SELECT": "g-1-3",
}

ASSIGNED = {
    "schema": "herness.assignments.r1",
    "revision": 1,
    "updated_at": "2026-12-19T00:50:00Z",
    "updated_by": "owner",
    "assignments": [{
        "id": "as-fixture-1",
        "scope_kind": "goal",
        "root_goal_id": "g-1",
        "task_id": None,
        "include_self": True,
        "agent": "slot-1",
        "state": "active",
        "created_by": "owner",
        "created_at": "2026-12-19T00:50:00Z",
        "updated_at": "2026-12-19T00:50:00Z",
        "revision": 1,
    }],
}

# name, logical size, w, h, extra env, preexisting assignments
CASES = [
    ("tree-chooser-1280x720", "1280x720", 1280, 720, {
        "HERNESS_UI_GOALMAP_VIEW": "tree",
        "HERNESS_UI_ASSIGN_GOAL": "g-1-3",
        "HERNESS_UI_ASSIGN_AGENT": "slot-1",
    }, False),
    ("task-chooser-1280x720", "1280x720", 1280, 720, {
        "HERNESS_UI_GOALMAP_VIEW": "queue",
        "HERNESS_UI_ASSIGN_TASK": "tq-3",
        "HERNESS_UI_ASSIGN_AGENT": "slot-2",
    }, False),
    ("tree-assigned-1280x720", "1280x720", 1280, 720, {
        "HERNESS_UI_GOALMAP_VIEW": "tree",
    }, True),
    ("tree-assigned-narrow-900x700", "900x700", 900, 700, {
        "HERNESS_UI_GOALMAP_VIEW": "tree",
    }, True),
    ("map-assigned-1280x720", "1280x720", 1280, 720, {
        "HERNESS_UI_GOALMAP_VIEW": "map",
    }, True),
    ("queue-assigned-1280x720", "1280x720", 1280, 720, {
        "HERNESS_UI_GOALMAP_VIEW": "queue",
        "HERNESS_UI_QUEUE_SCROLL_Y": "290",
    }, True),
    ("chooser-narrow-900x700", "900x700", 900, 700, {
        "HERNESS_UI_GOALMAP_VIEW": "tree",
        "HERNESS_UI_ASSIGN_GOAL": "g-1-3",
        "HERNESS_UI_ASSIGN_AGENT": "slot-1",
    }, False),
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    SCREENS.mkdir(parents=True, exist_ok=True)
    rawdir = EV / "raw"
    rawdir.mkdir(exist_ok=True)
    out = []
    for name, logical, w, h, extra, assigned in CASES:
        run = BASE / "runs" / ("run-" + name)
        if run.exists():
            shutil.rmtree(run)
        shutil.copytree(TEMPLATE, run)
        apath = run / "home" / "data" / "assignments.json"
        if assigned:
            apath.write_text(json.dumps(ASSIGNED, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        elif apath.exists():
            apath.unlink()
        raw = rawdir / (name + "-raw.png")
        if raw.exists():
            raw.unlink()
        env = {k: v for k, v in os.environ.items() if not k.startswith("HERNESS_")}
        env.update({
            "HERNESS_UI_HOME": str(run / "home"),
            "HERNESS_ROOT": str(run / "root"),
            "HERNESS_ENV_DIR": str(run / "env"),
        })
        env.update(STANDARD)
        env.update(extra)
        # dev-only image cases never auto-assign
        env.pop("HERNESS_UI_ASSIGN_AUTOSEND", None)
        cmd = [str(EXE), "--root", str(run / "root"), "--screenshot", str(raw),
               "--size", logical, "--screenshot-delay-ms", "4000"]
        t0 = time.time()
        try:
            p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=50)
            rc = p.returncode
            err = p.stderr
        except subprocess.TimeoutExpired as exc:
            rc = -999
            err = str(exc)
        raw_size = None
        if raw.exists():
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
            "assigned_fixture": assigned,
            "exit": rc, "elapsed_s": round(time.time() - t0, 2),
            "bytes": (SCREENS / (name + ".png")).stat().st_size if (SCREENS / (name + ".png")).exists() else 0,
            "sha256": sha(SCREENS / (name + ".png")) if (SCREENS / (name + ".png")).exists() else "",
            "stderr_tail": err[-300:] if rc != 0 else "",
        })
        print(name, raw_size, (SCREENS / (name + ".png")).stat().st_size if (SCREENS / (name + ".png")).exists() else 0, "rc", rc)
        shutil.rmtree(run, ignore_errors=True)
    index = {
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "task": "T-361/D-144 subtree assignment S1 screenshots",
        "ui_worktree_head": subprocess.check_output(["git", "-C", r"C:\111\herness-ui-rs", "rev-parse", "HEAD"], text=True).strip(),
        "exe": str(EXE), "exe_sha256": sha(EXE),
        "fixture": "synthetic T-354 temp-home/root copied to T-361; assignments fixture is goal g-1 active slot-1 (subtree g-1 incl g-1-1..3, 3 queued tasks); no production/active data",
        "cases": out,
    }
    (EV / "capture-manifest.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("TOTAL", len(out), "failures", sum(1 for x in out if x["exit"] != 0 or x["bytes"] == 0))
    return 0 if all(x["exit"] == 0 and x["bytes"] > 0 for x in out) else 1


if __name__ == "__main__":
    raise SystemExit(main())
