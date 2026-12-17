#!/usr/bin/env python3
"""T-276 host evidence repro (temp-only; no active root/GUI/intake changes).

Builds a tiny temp room using the old (38ebe3f4) vs fixed build_room.py, seeds
the installed herness-cli readiness cache with one --deep check, then runs
build_room --check repeatedly and records stamp/image mtimes + CLI --fast.
Requires Windows + installed CLI + WSL root loop access (runtime shim).
Not part of CI; unit tests are offline.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(r"C:\111\herness")
CLI = Path(r"C:\Users\Admin\herness-ui\herness-cli.exe")
RUNTIME_SRC = Path(r"C:\Users\Admin\AppData\Local\herness-ui\runtime")
OUT = Path(__file__).resolve().parent
BASE = "38ebe3f4"


def make_fixture(base: Path, code: Path) -> tuple[Path, Path]:
    root = base / "root"
    ui = base / "ui-home"
    (root / "bin").mkdir(parents=True)
    (root / "lab").mkdir()
    (root / "core-rs" / "boot").mkdir(parents=True)
    (root / "core-rs" / "target" / "x86_64-unknown-linux-musl" / "release").mkdir(parents=True)
    (root / "docs").mkdir()
    (ui / "runtime").mkdir(parents=True)
    (ui / "data").mkdir(parents=True)
    shutil.copy2(REPO / "bin" / "active_guard.py", root / "bin" / "active_guard.py")
    (root / "bin" / "build_room.py").write_bytes(code.read_bytes())
    for name in ("accept-run.ps1", "make_initramfs.py", "extract_journal.py", "accept.py", "host_journal.py"):
        (root / "bin" / name).write_text("placeholder T-276 temp\n", encoding="utf-8")
    (root / "core-rs" / "accept-run.ps1").write_text("placeholder T-276 temp\n", encoding="utf-8")
    (root / "README.md").write_text("t276 temp fixture readme\n", encoding="utf-8")
    (root / "docs" / "a.md").write_text("t276 temp fixture doc\n", encoding="utf-8")
    (root / "lab" / "room.json").write_text(
        json.dumps({"image": "core-rs/acc.img", "size_mb": 16,
                    "copy": {"README.md": "README.md", "docs": "docs"},
                    "verify": ["README.md", "docs"],
                    "forbidden": ["research", "runs/accept"]}), encoding="utf-8")
    for rel in ("core-rs/boot/vmlinuz-own-hardened2", "core-rs/hs-core",
                "core-rs/target/x86_64-unknown-linux-musl/release/hs-core"):
        (root / rel).write_text("placeholder\n", encoding="utf-8")
    for name in ("python.cmd", "sitecustomize.py", "vision_probe.py"):
        shutil.copy2(RUNTIME_SRC / name, ui / "runtime" / name)
    return root, ui


def run(cmd, cwd, env, timeout=120):
    proc = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=120)
    return proc


def run_arm(label: str, code: Path, base: Path) -> dict:
    root, ui = make_fixture(base, code)
    env = os.environ.copy()
    env["HERNESS_UI_HOME"] = str(ui)
    env["PYTHONPATH"] = str(ui / "runtime")
    py = sys.executable
    build = run([py, str(root / "bin" / "build_room.py"), "--build"], root, env)
    out = {"label": label, "base": BASE, "build_rc": build.returncode,
           "build_tail": build.stdout.strip().splitlines()[-1:]}
    def cli(*args):
        env2 = env.copy(); env2.pop("PYTHONPATH", None)
        p = run([str(CLI), "--root", str(root), "--check", *args], root, env2)
        return p.returncode, (p.stdout + p.stderr).strip().splitlines()
    def stamp_state():
        img = root / "core-rs" / "acc.img"; stamp = root / "runs" / "accept" / "room-check.ok"
        return img.stat().st_mtime_ns, stamp.stat().st_mtime_ns if stamp.exists() else None
    rc, lines = cli("--deep")
    out["deep1"] = {"rc": rc, "lines": lines[:4]}
    rc, lines = cli("--fast")
    out["fast_before_check"] = {"rc": rc, "lines": lines[:2]}
    img0, stamp0 = stamp_state()
    out["baseline"] = {"img_mtime_ns": img0, "stamp_mtime_ns": stamp0}
    checks = []
    for i in range(1, 4):
        p = run([py, str(root / "bin" / "build_room.py"), "--check"], root, env)
        fresh = run([py, str(root / "bin" / "build_room.py"), "--stamp-fresh"], root, env)
        img1, stamp1 = stamp_state()
        frc, flines = cli("--fast")
        checks.append({
            "iteration": i, "check_rc": p.returncode,
            "image_mtime_ns": img1, "stamp_mtime_ns": stamp1,
            "image_changed_from_baseline": img1 != img0,
            "stamp_strictly_newer_than_image": stamp1 is not None and stamp1 > img1,
            "delta_ns": (stamp1 - img1) if stamp1 is not None else None,
            "stamp_fresh_rc": fresh.returncode,
            "fast_rc": frc, "fast_lines": flines[:2],
        })
    out["checks"] = checks
    return out


def main() -> int:
    old = subprocess.check_output(["git", "show", f"{BASE}:bin/build_room.py"], cwd=REPO)
    old_file = OUT / "build_room.before.py"
    old_file.write_bytes(old)
    new_file = REPO / "bin" / "build_room.py"
    results = {"schema": "t276-repro-v1", "calls": 0, "old_commit": BASE}
    with tempfile.TemporaryDirectory(prefix="t276-repro-", dir=r"C:\111\herness-lab") as td:
        base = Path(td)
        results["before"] = run_arm("before", old_file, base / "before")
        results["after"] = run_arm("after", new_file, base / "after")
    (OUT / "repro.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for arm in ("before", "after"):
        a = results[arm]
        print(arm, "deep", a["deep1"]["rc"], "fast_before", a["fast_before_check"]["rc"])
        for c in a["checks"]:
            print(" ", c["iteration"], "check", c["check_rc"], "img_changed", c["image_changed_from_baseline"],
                  "delta_ns", c["delta_ns"], "stamp_fresh", c["stamp_fresh_rc"], "fast", c["fast_rc"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
