"""T-276: build_room --check must be read-only and leave a strictly newer stamp.

Offline temp fixture with a fake WSL loop-mount: an rw mount updates acc.img
mtime (the real failure), while the fixed check uses `mount -o loop,ro` and
leaves the image untouched. Repeated checks need no manual stamp touch.
"""
from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import time
from pathlib import Path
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
    try:
        with tempfile.TemporaryDirectory() as td:
            r = Path(td)
            (r / "docs").mkdir()
            (r / "core-rs").mkdir()
            (r / "lab").mkdir()
            readme = r / "README.md"
            doc = r / "docs" / "a.md"
            image = r / "core-rs" / "acc.img"
            readme.write_text("t276 fixture readme", encoding="utf-8")
            doc.write_text("t276 fixture doc", encoding="utf-8")
            image.write_bytes(b"t276 fixture image")
            old_mtime = time.time_ns() - 5_000_000_000
            os.utime(image, ns=(old_mtime, old_mtime))
            manifest = {
                "image": "core-rs/acc.img",
                "copy": {"README.md": "README.md", "docs": "docs"},
                "verify": ["README.md", "docs"],
                "forbidden": ["research", "runs/accept"],
            }
            build_room.ROOT = r
            scripts = []

            def fake_wsl(script: str):
                scripts.append(script)
                # T-277: a warm QEMU leaves the ext4 journal dirty; plain `ro`
                # cannot mount read-only (no journal replay without writes).
                if "mount -o loop,ro" in script and "noload" not in script:
                    return 1, "mount: /tmp/room: cannot mount /dev/loop0 read-only.\n"
                # Emulate the old read-write mount side effect: if a future edit
                # drops the read-only options, check mutates acc.img mtime and this
                # fixture goes RED on both unchanged-mtime and repeated-fast tests.
                if "mount -o loop,ro,noload " not in script:
                    now_ns = time.time_ns()
                    os.utime(image, ns=(now_ns, now_ns))
                files = ["README.md", "docs/a.md"]
                hashes = []
                for rel in files:
                    digest = hashlib.sha256((r / rel).read_bytes()).hexdigest()
                    hashes.append(f"{digest}  ./{rel}")
                out = ("\n".join(files) + "\n---файлы-конец---\n"
                       + "\n".join(hashes) + "\n---хеши-конец---\n")
                return 0, out

            stamp = r / "runs" / "accept" / "room-check.ok"
            with mock.patch.object(build_room, "wsl", side_effect=fake_wsl):
                before_ns = image.stat().st_mtime_ns
                check("fixture starts with no stamp", not stamp.exists())
                for i in range(3):
                    rc = build_room.check(manifest)
                    time.sleep(0.02)
                    img_now = image.stat().st_mtime_ns
                    stamp_now = stamp.stat().st_mtime_ns if stamp.exists() else -1
                    check(f"repeated check {i + 1}: rc0", rc == 0)
                    check(f"repeated check {i + 1}: check never touches acc.img mtime",
                          img_now == before_ns)
                    check(f"repeated check {i + 1}: stamp strictly newer than acc.img",
                          stamp_now > img_now)
                    check(f"repeated check {i + 1}: stamp_fresh true without manual touch",
                          build_room.stamp_fresh() is True)
                check("all check WSL scripts mounted the image read-only",
                      scripts and all("mount -o loop,ro,noload " in s for s in scripts)
                      and all("mount -o loop /" not in s for s in scripts))
                check("check uses ro,noload (read-only; no journal replay/write), not freshness relaxation",
                      "mount -o loop,ro,noload " in scripts[0])

                # Freshness is not weakened: a real newer input still invalidates
                # the stamp; the next successful check heals without manual touch.
                later = time.time_ns() + 50_000_000
                os.utime(readme, ns=(later, later))
                time.sleep(0.08)
                check("newer README invalidates freshness", build_room.stamp_fresh() is False)
                rc = build_room.check(manifest)
                time.sleep(0.02)
                check("next real check restores fresh stamp without manual touch",
                      rc == 0 and build_room.stamp_fresh() is True
                      and image.stat().st_mtime_ns == before_ns)

                # Still strictly rejects a newer acc.img.
                newer = time.time_ns() + 200_000_000
                os.utime(image, ns=(newer, newer))
                time.sleep(0.02)
                check("newer acc.img still not fresh (strict > preserved)",
                      build_room.stamp_fresh() is False)
                # Restore old mtime for clean temp cleanup only; no stamp touch.
                os.utime(image, ns=(old_mtime, old_mtime))
    finally:
        build_room.ROOT = old_root

    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"\nT-276 stamp RO: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
