#!/usr/bin/env python3
"""T-343: fresh temp-home UI visual audit capture (no /ask, no active data)."""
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
EV = ROOT / "lab" / "tasks" / "T-343-evidence"
OUT = ROOT / "lab" / "reports" / "UI-VISUAL-20261218T1700Z"
SCREENS = OUT / "screens"
BASE = Path(r"C:\111\herness-lab\temp-ui-t343")
TEMPLATE = BASE / "template"
EXE = Path(r"C:\111\herness-ui-rs\target\debug\herness-ui.exe")

SIZES = [("1280x720", 1280, 720), ("1536x864", 1536, 864), ("narrow-900x700", 900, 700)]

STATES = [
    ("feed", {"HERNESS_UI_KEEP_LAST": "3"}, "chat feed, row Детали collapsed, archive collapsed"),
    ("composer-single", {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_DEMO_INPUT": "Короткий вопрос одним сообщением"}, "single-line composer draft"),
    ("composer-multiline", {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_DEMO_INPUT": "long"}, "multi-line composer draft (internal scroll)"),
    ("pending", {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_DEMO_PENDING": "1"}, "pending assistant state"),
    ("live", {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_DEMO_LIVE": "1"}, "live/demo streaming state"),
    ("error-retry", {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_DEMO_ERROR": "1"}, "error banner and retry"),
    ("archive-collapsed", {"HERNESS_UI_KEEP_LAST": "2"}, "archive button collapsed"),
    ("archive-expanded", {"HERNESS_UI_KEEP_LAST": "2", "HERNESS_UI_SHOW_ARCHIVE": "1"}, "archive button expanded"),
    ("board", {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_BOARD_OPEN": "completed"}, "board/tasks sidebar"),
    ("settings", {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_OPEN_PANEL": "settings"}, "settings right panel"),
    ("spend", {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_OPEN_USAGE": "1"}, "Расход/usage right panel"),
    ("plus-menu", {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_OPEN_MENU": "1"}, "plus-menu open"),
    ("sessions", {"HERNESS_UI_KEEP_LAST": "3", "HERNESS_UI_SIDEBAR": "history"}, "sessions/history sidebar"),
    ("goalmap-tree-selected", {"HERNESS_UI_GOALMAP": "1", "HERNESS_UI_GOALMAP_SELECT": "g-1-3"}, "Goal Map R2 tree, deep child selected, breadcrumb + history inspector"),
    ("goalmap-tree-collapsed", {"HERNESS_UI_GOALMAP": "1", "HERNESS_UI_GOALMAP_SELECT": "g-1-3", "HERNESS_UI_GOALMAP_COLLAPSE": "g-2"}, "Goal Map R2 tree with g-2 collapsed"),
    ("goalmap-map-selected", {"HERNESS_UI_GOALMAP": "1", "HERNESS_UI_GOALMAP_SELECT": "g-1-3", "HERNESS_UI_GOALMAP_VIEW": "map"}, "Goal Map R2 «Карта связей» selected path"),
    ("goalmap-map-collapsed", {"HERNESS_UI_GOALMAP": "1", "HERNESS_UI_GOALMAP_SELECT": "g-1-3", "HERNESS_UI_GOALMAP_VIEW": "map", "HERNESS_UI_GOALMAP_COLLAPSE": "g-2"}, "Goal Map R2 «Карта связей» with g-2 collapsed"),
    ("inbox-selected", {"HERNESS_UI_GTD": "1", "HERNESS_UI_GTD_SELECT": "in-20261218-1540"}, "GTD Входящие modal, item with two decisions selected"),
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    SCREENS.mkdir(parents=True, exist_ok=True)
    raw_dir = EV / "raw"
    log_dir = EV / "logs"
    raw_dir.mkdir(exist_ok=True)
    log_dir.mkdir(exist_ok=True)
    results = []
    failures = 0
    for state, env_add, note in STATES:
        for size_name, width, height in SIZES:
            name = f"{state}-{size_name}"
            run = BASE / "runs" / ("run-" + name)
            if run.exists():
                shutil.rmtree(run)
            shutil.copytree(TEMPLATE, run)
            raw = raw_dir / f"{name}-raw.png"
            shot = SCREENS / f"{name}.png"
            for p in (raw, shot):
                if p.exists():
                    p.unlink()
            env = {
                k: v for k, v in os.environ.items()
                if not k.startswith("HERNESS_")
                and k not in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY")
            }
            env.update({
                "HERNESS_UI_HOME": str(run / "home"),
                "HERNESS_ROOT": str(run / "root"),
                "HERNESS_ENV_DIR": str(run / "env"),
                "HERNESS_UI_REDUCE_MOTION": "1",
                "HERNESS_UI_NO_AUTOMIN": "1",
                "HERNESS_WARM_PORT": "8799",
            })
            env.update(env_add)
            cmd = [
                str(EXE), "--root", str(run / "root"), "--screenshot", str(raw),
                "--screenshot-delay-ms", "2500", "--size", f"{width}x{height}",
            ]
            t0 = time.time()
            try:
                p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=40)
                rc, stdout, stderr = p.returncode, p.stdout, p.stderr
            except subprocess.TimeoutExpired as exc:
                rc, stdout, stderr = -999, str(exc.stdout or ""), str(exc.stderr or "") + " TIMEOUT"
            elapsed = round(time.time() - t0, 2)
            raw_size = None
            if raw.exists():
                with Image.open(raw) as im:
                    raw_size = list(im.size)
                    if im.size != (width, height):
                        im.resize((width, height), Image.Resampling.LANCZOS).save(shot, optimize=True)
                if not shot.exists():
                    shutil.copyfile(raw, shot)
                rec = {
                    "name": name, "state": state, "width": width, "height": height,
                    "raw_size": raw_size, "raw_bytes": raw.stat().st_size,
                    "file": f"screens/{shot.name}", "bytes": shot.stat().st_size,
                    "sha256": sha(shot), "env": env_add, "note": note,
                    "exit": rc, "elapsed_s": elapsed,
                }
                print(f"OK {name} raw={raw_size} {shot.stat().st_size}b {elapsed}s")
            else:
                failures += 1
                rec = {
                    "name": name, "state": state, "width": width, "height": height,
                    "env": env_add, "note": note, "exit": rc, "elapsed_s": elapsed,
                    "error": "NO_SCREENSHOT",
                }
                print(f"FAIL {name} rc={rc} {elapsed}s")
                ld = log_dir / name
                ld.mkdir(parents=True, exist_ok=True)
                (ld / "stdout.txt").write_text(stdout, encoding="utf-8", errors="replace")
                (ld / "stderr.txt").write_text(stderr, encoding="utf-8", errors="replace")
            results.append(rec)
            shutil.rmtree(run, ignore_errors=True)
    index = {
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "task": "T-343", "kind": "D-77 daily UI visual audit screenshot capture only",
        "ui_head": subprocess.check_output(
            ["git", "-C", r"C:\111\herness-ui-rs", "rev-parse", "HEAD"], text=True
        ).strip(),
        "exe": str(EXE), "exe_sha256": sha(EXE),
        "fixture_template": str(TEMPLATE),
        "sizes": [{"name": n, "width": w, "height": h} for n, w, h in SIZES],
        "states": [s[0] for s in STATES],
        "notes": "Synthetic temp home/root only; no /ask; no active GUI/root/keys; HERNESS_ENV_DIR=dummy, HERNESS_WARM_PORT=8799; raw physical DPI capture resized (LANCZOS) to requested logical size. Screens are product captures, not live CUA evidence.",
        "scenarios": results,
    }
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"TOTAL {len(results)} failures={failures}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
