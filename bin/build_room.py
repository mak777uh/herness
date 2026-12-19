"""build_room — собрать образ комнаты по манифесту и проверить его на совпадение с репозиторием.

Зачем: дефект F-0035. Образ собирался руками и отстал от репозитория; задача стала невыполнимой,
а выглядело это как провал модели. Здесь сборка описана манифестом (`lab/room.json`), и после
сборки проверяется: каждый источник есть в образе, число файлов совпадает, а запрещённые каталоги
(выходы оценщика) отсутствуют.

    python bin/build_room.py --build     # пересобрать образ
    python bin/build_room.py --check     # только проверить текущий образ
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import active_guard  # noqa: E402 — D-90/BUG-017: guard активного root

sys.path.insert(0, ".")

ROOT = Path(__file__).resolve().parents[1]


def wsl_root_for(root) -> str:
    """POSIX-safe WSL path: Linux CI has root.drive == ''; never index it."""
    drive = getattr(root, "drive", "") or ""
    if os.name == "nt" and drive:
        return "/mnt/" + drive[0].lower() + root.as_posix()[2:]
    return root.as_posix()


WSL_ROOT = wsl_root_for(ROOT)
MANIFEST = ROOT / "lab" / "room.json"


def load() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def wsl(script: str) -> tuple[int, str]:
    result = subprocess.run(
        ["wsl", "-e", "bash", "-lc", script],
        capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT,
    )
    return result.returncode, (result.stdout or "") + (result.stderr or "")


def build(manifest: dict) -> int:
    """Собрать образ через staging и переименование (F-ROOM-5).

    Раньше сборка шла прямо в целевой файл: `rm -f share.img` и `dd` в него же.
    Прерванная сборка оставляла полуразрушенный образ, а `--check` этого не
    видел — он считает файлы. Теперь новый образ пишется рядом
    (`share.img.new`) и подменяет старый только после успешной сборки:
    либо прежний рабочий образ, либо новый целый, третьего нет.
    """
    image = manifest["image"]
    staging = f"{image}.new"
    size = manifest.get("size_mb", 160)
    copies = manifest["copy"]
    script = [
        f"cd {WSL_ROOT} && rm -f {staging} &&",
        f"dd if=/dev/zero of={staging} bs=1M count={size} status=none &&",
        f"mkfs.ext4 -q -F {staging} && mkdir -p /tmp/room && mount -o loop {staging} /tmp/room &&",
    ]
    for source, destination in copies.items():
        parent = str(Path(destination).parent)
        if parent not in (".", ""):
            script.append(f"mkdir -p /tmp/room/{parent} &&")
        script.append(f"cp -r {source} /tmp/room/{destination} &&")
    # Подмена только после того, как staging целиком собран и отмонтирован.
    # D-83/LKG: предыдущий образ сохраняем рядом как последнюю рабочую версию;
    # ошибка копирования/сборки не должна подменять рабочий acc.img.
    script.append(
        f"sync && umount /tmp/room && "
        f"if [ -f {image} ]; then cp -f {image} {image}.lkg || exit 1; fi && "
        f"mv -f {staging} {image} && echo собрано"
    )
    code, out = wsl(" ".join(script))
    tail = out.strip().splitlines()[-1] if out.strip() else ""
    print(tail)
    if code != 0:
        # Неудачный staging не должен остаться мусором рядом с образом.
        wsl(f"cd {WSL_ROOT} && rm -f {staging} && umount /tmp/room 2>/dev/null; true")
        print("сборка не удалась — прежний образ оставлен как был")
    return 0 if code == 0 else 1


def check(manifest: dict) -> int:
    """Проверить образ: наличие источников, запрещённые каталоги и СОДЕРЖИМОЕ.

    F-ROOM-6 (08.11.2026). Раньше проверялось только число файлов: подменённый
    файл при том же количестве проходил, и «образ совпадает» было неправдой —
    тихий пропуск, то есть UNKNOWN, выданный за PASS. Теперь для каждого
    источника считается SHA-256 на хосте и в образе, и сверяется.

    Заодно убран `head -5000`: на большом образе он молча обрезал список и
    давал ложное «в образе меньше файлов».
    """
    image = manifest["image"]
    # T-276/T-277: verification must be strictly read-only. A read-write loop
    # mount lets ext4 update the image/superblock mtime during check; that
    # invalidates the host readiness fingerprint (and can make the freshly
    # written stamp tie/older than acc.img on coarse timestamps). A warm QEMU
    # leaves the ext4 journal dirty, so a plain `ro` mount fails ("cannot mount
    # /dev/loop0 read-only"); `noload` keeps verification read-only without
    # replaying/writing the journal or touching the image.
    script = (
        f"cd {WSL_ROOT} && mkdir -p /tmp/room && mount -o loop,ro,noload {image} /tmp/room && "
        "cd /tmp/room && find . -type f | sed 's|^\\./||' | sort && "
        "echo '---файлы-конец---' && "
        "find . -type f -print0 | sort -z | xargs -0 -r sha256sum && "
        "echo '---хеши-конец---' && cd / && umount /tmp/room"
    )
    code, out = wsl(script)
    if "---хеши-конец---" not in out:
        print("образ не смонтировался или хеши не снялись:", out.strip()[-400:])
        return 1

    files_part, rest = out.split("---файлы-конец---", 1)
    hashes_part = rest.split("---хеши-конец---", 1)[0]
    inside = {line.strip() for line in files_part.splitlines() if line.strip()}
    # sha256sum печатает "<хеш>  ./путь"
    image_hashes: dict[str, str] = {}
    for line in hashes_part.splitlines():
        line = line.strip()
        if not line or "  " not in line:
            continue
        digest, path = line.split("  ", 1)
        # T-420 (F-21): canonical relative path — not lstrip("./") which corrupts ".env" -> "env" and "../"
        rel = path.strip().replace("\\", "/")
        while rel.startswith("./"):
            rel = rel[2:]
        image_hashes[rel] = digest

    problems: list[str] = []

    for source_in_image in manifest["verify"]:
        if not any(path == source_in_image or path.startswith(source_in_image.rstrip("/") + "/") for path in inside):
            problems.append(f"в образе нет источника {source_in_image}")

    for forbidden in manifest.get("forbidden", []):
        if any(path == forbidden or path.startswith(forbidden.rstrip("/") + "/") for path in inside):
            problems.append(f"в образе запрещённый каталог {forbidden}")

    print(f"файлов в образе: {len(inside)}, хешей снято: {len(image_hashes)}")
    expected_image_paths: set[str] = set()
    for source, destination in manifest["copy"].items():
        host = ROOT / source
        if not host.exists():
            problems.append(f"источника нет в репозитории: {source}")
            continue
        if host.is_file():
            pairs = [(destination, host)]
        else:
            pairs = []
            for path in sorted(host.rglob("*")):
                if path.is_file():
                    rel = path.relative_to(host).as_posix()
                    pairs.append((f"{destination.rstrip('/')}/{rel}", path))

        mismatched = 0
        missing = 0
        for image_path, host_path in pairs:
            expected_image_paths.add(image_path)
            if image_path not in image_hashes:
                missing += 1
                continue
            host_digest = hashlib.sha256(host_path.read_bytes()).hexdigest()
            if host_digest != image_hashes[image_path]:
                mismatched += 1
        print(f"  {source:24} файлов {len(pairs):>4}  нет в образе {missing:>3}  "
              f"разошлись по содержимому {mismatched:>3}")
        if missing:
            problems.append(f"{source}: в образе нет файлов ({missing} из {len(pairs)})")
        if mismatched:
            problems.append(f"{source}: содержимое расходится ({mismatched} из {len(pairs)})")

    # T-420 (F-25): unexpected extra files in image that are not in the manifest copy list are rejected
    # (stale/unlisted files in the room must not silently pass the check).
    unexpected = sorted(p for p in image_hashes.keys() if p not in expected_image_paths)
    for extra in unexpected:
        problems.append(f"в образе лишний файл вне манифеста: {extra}")

    if problems:
        print("ПРОБЛЕМЫ:")
        for problem in problems:
            print("  -", problem)
        return 1
    print("образ совпадает с манифестом по составу и содержимому")
    # D-56 speed: успешная проверка — это и есть условие для accept-run пропустить
    # повторный WSL loop-mount (~0.7с) на первом ask. Штамп не влияет на проверку
    # содержимого: любой новый вход новее штампа снова включает preflight.
    try:
        stamp = ROOT / "runs" / "accept" / "room-check.ok"
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(datetime.now(timezone.utc).isoformat(), encoding="ascii")
    except OSError:
        pass
    return 0


def stamp_fresh() -> bool:
    """T-182: cheap host-only freshness check (no WSL/mount); same inputs as accept-run."""
    stamp = ROOT / "runs" / "accept" / "room-check.ok"
    try:
        stamp_mtime = stamp.stat().st_mtime
    except OSError:
        return False
    newest = None
    # T-420 (F-16/F-17): stamp must cover ALL manifest inputs (copy sources, verify sources, image + manifest),
    # not a hardcoded short list — CLAIMS.md, NOT-CLAIMED.md, lab/failures, runs/dump, history/gitlog.txt included.
    try:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        sources = set(("core-rs/acc.img", "lab/room.json"))
        sources.update((manifest.get("copy") or {}).keys())
        # `verify` items are image-side paths (e.g. "failures"), not host paths; only add them if they
        # actually exist as host sources (legacy manifests listed host-relative names).
        sources.update(v for v in (manifest.get("verify") or []) if (ROOT / v).exists())
    except Exception:
        sources = {"core-rs/acc.img", "lab/room.json", "README.md", "docs", "CLAIMS.md", "NOT-CLAIMED.md", "lab/failures", "runs/dump", "history/gitlog.txt"}
    for source in sorted(sources):
        path = ROOT / source
        if not path.exists():
            # missing manifest input means stamp cannot be fresh (fail-closed)
            return False
        try:
            if path.is_file():
                ts = path.stat().st_mtime
                newest = ts if newest is None else max(newest, ts)
            elif path.is_dir():
                for item in path.rglob("*"):
                    try:
                        if item.is_file():
                            ts = item.stat().st_mtime
                            newest = ts if newest is None else max(newest, ts)
                    except OSError:
                        return False
        except OSError:
            return False
    return newest is not None and stamp_mtime > newest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="сборка и проверка комнаты")
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--stamp-fresh", action="store_true",
                        help="T-182: fast host-only freshness of runs/accept/room-check.ok (no WSL)")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    if args.stamp_fresh:
        return 0 if stamp_fresh() else 1
    manifest = load()
    if args.build:
        # D-90/BUG-017: никогда не пересобирать активный root во время прогона/pending intake.
        # --check и temp-root (без .git) не блокируются; проверки активного root — на temp.
        reasons = active_guard.detect(ROOT)
        if reasons:
            for reason in reasons:
                print(f"[BLOCK] {reason}", file=sys.stderr)
            print("пересборка активного root запрещена: идёт прогон или свежий pending intake "
                  "(D-90/BUG-017); используйте temp-root или дождитесь завершения", file=sys.stderr)
            return 1
        code = build(manifest)
        if code != 0:
            return code
    if args.build or args.check:
        return check(manifest)
    print("укажи --build или --check", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
