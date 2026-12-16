"""T-175: host-only prestart preflight/stamp checks (no sealed/active changes)."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import room_ui  # noqa: E402

CASES = []


def check(name, cond):
    CASES.append((name, bool(cond)))


def main() -> int:
    old_root = room_ui.ROOT
    try:
        with tempfile.TemporaryDirectory() as td:
            r = Path(td)
            (r / "runs" / "accept").mkdir(parents=True)
            (r / "docs").mkdir()
            stamp = r / "runs" / "accept" / "room-check.ok"
            doc = r / "docs" / "a.md"
            img = r / "core-rs" / "acc.img"
            img.parent.mkdir(parents=True)
            img.write_text("img", encoding="utf-8")
            doc.write_text("doc", encoding="utf-8")
            (r / "README.md").write_text("readme", encoding="utf-8")
            rt = r / "runtime"
            rt.mkdir()
            room_ui.ROOT = r
            check("missing stamp → not fresh", room_ui._room_stamp_fresh() is False)
            stamp.write_text("2026-12-17T00:00:00+00:00", encoding="ascii")
            for p in (doc, img, r / "README.md"):
                os.utime(p, (stamp.stat().st_mtime - 5, stamp.stat().st_mtime - 5))
            check("stamp newer than inputs → fresh", room_ui._room_stamp_fresh() is True)
            os.utime(doc, (stamp.stat().st_mtime + 5, stamp.stat().st_mtime + 5))
            check("newer docs input → not fresh (recheck required)", room_ui._room_stamp_fresh() is False)
            os.utime(doc, (stamp.stat().st_mtime - 5, stamp.stat().st_mtime - 5))
            os.utime(img, (stamp.stat().st_mtime + 5, stamp.stat().st_mtime + 5))
            check("newer acc.img → not fresh (QEMU touch cannot skip drift)", room_ui._room_stamp_fresh() is False)
            os.utime(img, (stamp.stat().st_mtime - 5, stamp.stat().st_mtime - 5))
            with mock.patch("subprocess.run") as run:
                run.return_value = SimpleNamespace(returncode=0)
                room_ui._refresh_room_stamp_after_prestart()
                check("fresh stamp → prestart helper does not spawn build_room", run.call_count == 0)
            stamp.unlink()
            old_rt = os.environ.get("HERNESS_RUNTIME_ROOT")
            os.environ["HERNESS_RUNTIME_ROOT"] = str(rt)
            try:
                with mock.patch("subprocess.run") as run:
                    run.return_value = SimpleNamespace(returncode=0)
                    room_ui._refresh_room_stamp_after_prestart()
                    cmd = run.call_args[0][0] if run.call_args else []
                    env = (run.call_args.kwargs.get("env") if run.call_args else {}) or {}
                    check("missing stamp → helper runs existing build_room --check in prestart",
                          run.call_count == 1 and cmd and cmd[0] == sys.executable
                          and cmd[1].endswith("build_room.py") and "--check" in cmd)
                    check("helper gives runtime shim env to build_room (root WSL loop-mount capable)",
                          str(rt) in env.get("PYTHONPATH", "") and str(rt) in env.get("PATH", ""))
            finally:
                if old_rt is None:
                    os.environ.pop("HERNESS_RUNTIME_ROOT", None)
                else:
                    os.environ["HERNESS_RUNTIME_ROOT"] = old_rt
            with mock.patch("subprocess.run", side_effect=OSError("boom")):
                room_ui._refresh_room_stamp_after_prestart()  # must not throw: first ask still enforces
                check("helper failure is swallowed; accept-run remains the enforcement", True)
    finally:
        room_ui.ROOT = old_root
    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"T-175 speed: {len(CASES) - failed}/{len(CASES)} ok")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
