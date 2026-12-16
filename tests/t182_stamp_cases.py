"""T-182: fast host-only room-check stamp freshness (build_room.stamp_fresh)."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path, PurePosixPath, PureWindowsPath
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import build_room  # noqa: E402

CASES = []


def check(name, cond):
    CASES.append((name, bool(cond)))


def main() -> int:
    old_root = build_room.ROOT
    check("POSIX root (drive='') imports and maps to its own posix path (Linux CI safe)",
          build_room.wsl_root_for(PurePosixPath("/tmp/herness")) == "/tmp/herness")
    with mock.patch.object(build_room.os, "name", "nt"):
        check("Windows drive root maps to /mnt/<drive>/...",
              build_room.wsl_root_for(PureWindowsPath("C:/Users/x/herness")) == "/mnt/c/Users/x/herness")
    try:
        with tempfile.TemporaryDirectory() as td:
            r = Path(td)
            (r / "runs" / "accept").mkdir(parents=True)
            (r / "docs").mkdir()
            (r / "core-rs").mkdir()
            stamp = r / "runs" / "accept" / "room-check.ok"
            img = r / "core-rs" / "acc.img"
            doc = r / "docs" / "a.md"
            readme = r / "README.md"
            room = r / "lab" / "room.json"
            room.parent.mkdir(parents=True)
            img.write_text("img", encoding="utf-8")
            doc.write_text("doc", encoding="utf-8")
            readme.write_text("readme", encoding="utf-8")
            room.write_text("{}", encoding="utf-8")
            build_room.ROOT = r
            check("missing stamp → not fresh", build_room.stamp_fresh() is False)
            stamp.write_text("stamp", encoding="ascii")
            for p in (img, doc, readme, room):
                os.utime(p, (stamp.stat().st_mtime - 5, stamp.stat().st_mtime - 5))
            check("stamp newer than acc.img/README/room.json/docs → fresh", build_room.stamp_fresh() is True)
            os.utime(doc, (stamp.stat().st_mtime + 5, stamp.stat().st_mtime + 5))
            check("newer docs file → not fresh (recheck)", build_room.stamp_fresh() is False)
            os.utime(doc, (stamp.stat().st_mtime - 5, stamp.stat().st_mtime - 5))
            os.utime(img, (stamp.stat().st_mtime + 5, stamp.stat().st_mtime + 5))
            check("newer acc.img → not fresh (QEMU touch cannot skip drift)", build_room.stamp_fresh() is False)
            os.utime(img, (stamp.stat().st_mtime - 5, stamp.stat().st_mtime - 5))
            newdoc = r / "docs" / "new.md"
            newdoc.write_text("new", encoding="utf-8")
            os.utime(newdoc, (stamp.stat().st_mtime + 5, stamp.stat().st_mtime + 5))
            check("new file under docs → not fresh", build_room.stamp_fresh() is False)
            newdoc.unlink()
            (r / "README.md").unlink()
            check("missing input is skipped like prior Get-ChildItem loop (still fresh)", build_room.stamp_fresh() is True)
    finally:
        build_room.ROOT = old_root
    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"T-182 stamp: {len(CASES) - failed}/{len(CASES)} ok")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
