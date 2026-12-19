#!/usr/bin/env python3
"""T-355/D-142 goal/task history + inline comment box screenshots (synthetic temp-home)."""
from __future__ import annotations
import hashlib, json, os, shutil, subprocess, time
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-355-evidence"
BASE = Path(r"C:\111\herness-lab\temp-ui-t355")
TEMPLATE = BASE / "template"
EXE = Path(r"C:\111\herness-ui-rs\target\release\herness-ui.exe")
SCREENS = EV / "screens"

STANDARD = {
    "HERNESS_UI_KEEP_LAST": "3",
    "HERNESS_UI_NO_AUTOMIN": "1",
    "HERNESS_UI_REDUCE_MOTION": "1",
    "HERNESS_WARM_PORT": "8799",
    "HERNESS_UI_GOALMAP": "1",
    "HERNESS_UI_GOALMAP_HISTORY": "1",
}
CASES = [
    ("history-goal-1280x720", "1280x720", 1280, 720,
     {"HERNESS_UI_GOALMAP_SELECT": "g-root", "HERNESS_UI_GOALMAP_VIEW": "tree"}),
    ("history-goal-narrow-900x700", "900x700", 900, 700,
     {"HERNESS_UI_GOALMAP_SELECT": "g-root", "HERNESS_UI_GOALMAP_VIEW": "tree"}),
    ("history-task-1280x720", "1280x720", 1280, 720,
     {"HERNESS_UI_GOALMAP_SELECT": "g-1-3", "HERNESS_UI_GOALMAP_VIEW": "queue",
      "HERNESS_UI_HISTORY_TASK": "tq-1"}),
    ("history-map-1280x720", "1280x720", 1280, 720,
     {"HERNESS_UI_GOALMAP_SELECT": "g-root", "HERNESS_UI_GOALMAP_VIEW": "map"}),
    ("history-queue-badges-1280x720", "1280x720", 1280, 720,
     {"HERNESS_UI_GOALMAP_SELECT": "g-1-3", "HERNESS_UI_GOALMAP_VIEW": "queue",
      "HERNESS_UI_QUEUE_SCROLL_Y": "285", "HERNESS_UI_GOALMAP_HISTORY": "0"}),
    ("history-draft-1280x720", "1280x720", 1280, 720,
     {"HERNESS_UI_GOALMAP_SELECT": "g-root", "HERNESS_UI_GOALMAP_VIEW": "queue",
      "HERNESS_UI_HISTORY_DRAFT": "Быстрый комментарий владельца к истории цели…"}),
    ("history-sent-1280x720", "1280x720", 1280, 720,
     {"HERNESS_UI_GOALMAP_SELECT": "g-root", "HERNESS_UI_GOALMAP_VIEW": "tree",
      "HERNESS_UI_HISTORY_DRAFT": "Комментарий владельца из быстрого поля инспектора.",
      "HERNESS_UI_HISTORY_AUTOSEND": "1"}),
]

def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main() -> int:
    SCREENS.mkdir(parents=True, exist_ok=True)
    rawdir = EV / "raw"; rawdir.mkdir(exist_ok=True)
    out = []
    for name, logical, w, h, extra in CASES:
        run = BASE / "runs" / ("run-" + name)
        if run.exists(): shutil.rmtree(run)
        shutil.copytree(TEMPLATE, run)
        raw = rawdir / (name + "-raw.png")
        if raw.exists(): raw.unlink()
        env = {k: v for k, v in os.environ.items() if not k.startswith("HERNESS_")}
        env.update({"HERNESS_UI_HOME": str(run / "home"), "HERNESS_ROOT": str(run / "root"),
                    "HERNESS_ENV_DIR": str(run / "env")})
        env.update(STANDARD); env.update(extra)
        cmd = [str(EXE), "--root", str(run / "root"), "--screenshot", str(raw),
               "--size", logical, "--screenshot-delay-ms", "4000"]
        t0 = time.time()
        try:
            p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=50)
            rc = p.returncode; err = p.stderr
        except subprocess.TimeoutExpired as exc:
            rc = -999; err = str(exc)
        raw_size = None
        if raw.exists():
            with Image.open(raw) as im:
                raw_size = list(im.size)
                dest = SCREENS / (name + ".png")
                if im.size != (w, h): im.resize((w, h), Image.Resampling.LANCZOS).save(dest, optimize=True)
                else: shutil.copyfile(raw, dest)
        dest = SCREENS / (name + ".png")
        out.append({"name": name, "file": f"screens/{name}.png", "width": w, "height": h,
                    "raw_size": raw_size, "logical_size": logical, "env": extra, "exit": rc,
                    "elapsed_s": round(time.time() - t0, 2), "bytes": dest.stat().st_size if dest.exists() else 0,
                    "sha256": sha(dest) if dest.exists() else "", "stderr_tail": err[-300:] if rc != 0 else ""})
        print(name, raw_size, dest.stat().st_size if dest.exists() else 0, "rc", rc)
        shutil.rmtree(run, ignore_errors=True)
    index = {"captured_at_utc": datetime.now(timezone.utc).isoformat(),
             "task": "T-355 / D-142 goal/task history screenshots",
             "ui_worktree_head": subprocess.check_output(["git", "-C", r"C:\111\herness-ui-rs", "rev-parse", "HEAD"], text=True).strip(),
             "exe": str(EXE), "exe_sha256": sha(EXE),
             "fixture": "T-345 synthetic temp-home/root + taskqueue 10 tasks + taskcomments legacy tq-2 (voice) + taskhistory g-root (comment/comment/action/link/evidence, one unread agent comment) + tq-1 (agent+owner comments); synthetic only",
             "cases": out}
    (EV / "capture-manifest.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("TOTAL", len(out), "failures", sum(1 for x in out if x["exit"] != 0 or x["bytes"] == 0))
    return 0 if all(x["exit"] == 0 and x["bytes"] > 0 for x in out) else 1

if __name__ == "__main__":
    raise SystemExit(main())
