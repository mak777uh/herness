#!/usr/bin/env python3
"""T-361 proof: synthetic UI assigns goal g-1-3 to slot-1 via chooser
(dev-only autosend), writes assignments.json, and leaves goalmap/taskqueue intact."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

BASE = Path(r"C:\111\herness-lab\temp-ui-t361")
TEMPLATE = BASE / "template"
RUN = BASE / "runs" / "run-assign-autosend-proof"
EXE = Path(r"C:\111\herness-ui-rs\target\release\herness-ui.exe")
EV = Path(r"C:\111\herness\lab\tasks\T-361-evidence")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    if RUN.exists():
        shutil.rmtree(RUN)
    shutil.copytree(TEMPLATE, RUN)
    data = RUN / "home" / "data"
    for name in ("assignments.json",):
        p = data / name
        if p.exists():
            p.unlink()
    before_goal = sha(data / "goalmap.json")
    before_queue = sha(data / "taskqueue.json")
    env = {k: v for k, v in os.environ.items() if not k.startswith("HERNESS_")}
    env.update({
        "HERNESS_UI_HOME": str(RUN / "home"),
        "HERNESS_ROOT": str(RUN / "root"),
        "HERNESS_ENV_DIR": str(RUN / "env"),
        "HERNESS_UI_NO_AUTOMIN": "1",
        "HERNESS_UI_REDUCE_MOTION": "1",
        "HERNESS_UI_GOALMAP": "1",
        "HERNESS_UI_GOALMAP_SELECT": "g-1-3",
        "HERNESS_UI_GOALMAP_VIEW": "tree",
        "HERNESS_UI_ASSIGN_GOAL": "g-1-3",
        "HERNESS_UI_ASSIGN_AGENT": "slot-1",
        "HERNESS_UI_ASSIGN_AUTOSEND": "1",
    })
    shot = EV / "raw" / "assign-autosend-proof-raw.png"
    p = subprocess.run(
        [str(EXE), "--root", str(RUN / "root"), "--screenshot", str(shot),
         "--size", "1280x720", "--screenshot-delay-ms", "4000"],
        env=env, capture_output=True, text=True, timeout=60,
    )
    apath = data / "assignments.json"
    after = json.loads(apath.read_text(encoding="utf-8")) if apath.exists() else None
    rec = after["assignments"][0] if after and after.get("assignments") else None
    proof = {
        "task": "T-361 UI assign chooser -> assignments.json proof (synthetic temp-home)",
        "exe": str(EXE), "exe_sha256": sha(EXE),
        "ui_exit": p.returncode,
        "assignments_file_created": after is not None,
        "revision": after.get("revision") if after else None,
        "count": len(after.get("assignments", [])) if after else 0,
        "record": rec,
        "record_goal": bool(rec) and rec.get("scope_kind") == "goal" and rec.get("root_goal_id") == "g-1-3",
        "record_include_self": bool(rec) and rec.get("include_self") is True,
        "record_slot": bool(rec) and rec.get("agent") == "slot-1",
        "record_active_owner": bool(rec) and rec.get("state") == "active" and rec.get("created_by") == "owner",
        "goalmap_unchanged": sha(data / "goalmap.json") == before_goal,
        "taskqueue_unchanged": sha(data / "taskqueue.json") == before_queue,
    }
    (EV / "assign-autosend-proof.json").write_text(
        json.dumps(proof, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(proof, ensure_ascii=False, indent=2))
    shutil.rmtree(RUN, ignore_errors=True)
    return 0 if (
        proof["ui_exit"] == 0
        and proof["assignments_file_created"]
        and proof["count"] == 1
        and proof["record_goal"]
        and proof["record_include_self"]
        and proof["record_slot"]
        and proof["record_active_owner"]
        and proof["goalmap_unchanged"]
        and proof["taskqueue_unchanged"]
    ) else 1


if __name__ == "__main__":
    raise SystemExit(main())
