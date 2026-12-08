#!/usr/bin/env python3
"""resource_guard — дисциплина ресурсов перед тяжёлым лейном (E-0152 RESOURCE-GUARD-R1,
docs см. lab/prereg/RESOURCE-GUARD-R1.json; задача №72, блок М планов 08.12).

Зачем: тяжёлые лейны (Lean-сборки, solver-прогоны) стартовали без машино-проверки
ресурсов, а df внутри WSL показывает виртуальный VHDX, не физический носитель C:
(урок VHDX PROBE=44; компакция VHDX отклонена владельцем). Прибор измеряет два
ресурса ДО старта лейна и отказывает fail-closed:

  1. MemAvailable из /proc/meminfo (строка «MemAvailable: N kB»), порог по
     умолчанию 2048 МБ (--mem-mb).
  2. Свободное место ФИЗИЧЕСКОГО тома через os.statvfs("/mnt/c") (DrvFs даёт
     реальные числа тома C:), порог по умолчанию 2 ГБ (--disk-gb). НЕ df WSL:
     виртуальный диск VHDX растёт в файле на C:, свободное место WSL не значит
     свободное место носителя.

Контракт возвратов (fail-closed, N/A не PASS):
  rc=0 — пороги пройдены (граница >= включительна), тяжёлый лейн разрешён;
  rc=3 — порог НЕ пройден: отказ с причиной, числами и указанием порога
         (тяжёлый лейн не запускается; причина не замалчивается);
  rc=2 — N/A, не зелёный: нет /proc/meminfo, нет строки MemAvailable,
         нечисловое/отрицательное значение, том отсутствует или statvfs
         ошибся. Это контракт CI (ubuntu-latest без /mnt/c), не дефект.

Пороги по умолчанию 2048 МБ / 2 ГБ — объявленная граница применимости: лейны
с бОльшими потребностями передают свои пороги флагами; per-lane триггеры
(8 ГБ/12 ГБ CSLib, MEMLIM=256 SPIN и пр.) живут данными в lab/deferred.jsonl
(unblock_trigger), этот прибор их для конкретного лейна НЕ проверяет.

Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: N/A.
Что НЕ делает: не запускает и не планирует сборки (только измеряет и отказывает);
ничего не скачивает (suite грепит socket/urllib/requests/http = 0); не пишет
файлы в дерево (только stdout; фикстуры self-test живут в tempfile).

    python3 bin/resource_guard.py --check [--mem-mb N] [--disk-gb N]
                                   [--meminfo PATH] [--mount PATH]
    python3 bin/resource_guard.py --self-test        # 10 кейсов, песочница
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

DEFAULT_MEM_MB = 2048
DEFAULT_DISK_GB = 2
DEFAULT_MEMINFO = "/proc/meminfo"
DEFAULT_MOUNT = "/mnt/c"
KB = 1024
MB = KB * KB
GB = MB * KB

RC_OK = 0
RC_NA = 2
RC_REFUSE = 3


def read_meminfo_mb(path: str) -> float:
    """MemAvailable в МБ; любые дефекты входа — ValueError (fail-closed)."""
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if not line.startswith("MemAvailable:"):
                continue
            parts = line.split()
            if len(parts) < 2:
                raise ValueError("строка MemAvailable без значения")
            try:
                kb = float(parts[1])
            except ValueError as exc:
                raise ValueError(f"нечисловое MemAvailable: {parts[1]!r}") from exc
            if kb < 0:
                raise ValueError(f"отрицательное MemAvailable: {parts[1]!r}")
            return kb * KB / MB
    raise ValueError(f"нет строки MemAvailable в {path}")


def free_disk_gb(mount: str) -> float:
    """Свободно на ФИЗИЧЕСКОМ томе (DrVfs), ГБ; ошибки — ValueError (fail-closed)."""
    try:
        stat = os.statvfs(mount)
    except OSError as exc:
        raise ValueError(f"том недоступен: {mount} ({exc})") from exc
    free = stat.f_bavail * stat.f_frsize
    if free < 0:
        raise ValueError(f"отрицательный свободный объём: {free}")
    return free / GB


def check(mem_mb: float, disk_gb: float, meminfo: str, mount: str,
          print_out=print) -> int:
    """Живой контракт прибора. Возвращает rc (0 / 3 / 2); вывод детерминирован."""
    try:
        mem = read_meminfo_mb(meminfo)
    except (OSError, ValueError) as exc:
        print_out(f"Вердикт: N/A, не зелёный (rc={RC_NA}): MemAvailable недоступен: {exc}")
        return RC_NA
    except Exception as exc:  # noqa: BLE001 — fail-closed на любом неожиданном входе
        print_out(f"Вердикт: N/A, не зелёный (rc={RC_NA}): неожиданная ошибка памяти: {type(exc).__name__}: {exc}")
        return RC_NA
    try:
        disk = free_disk_gb(mount)
    except ValueError as exc:
        print_out(f"Вердикт: N/A, не зелёный (rc={RC_NA}): {exc}")
        return RC_NA
    except Exception as exc:  # noqa: BLE001
        print_out(f"Вердикт: N/A, не зелёный (rc={RC_NA}): неожиданная ошибка тома: {type(exc).__name__}: {exc}")
        return RC_NA
    lines = [
        f"MemAvailable: {int(mem)} МБ (порог {int(mem_mb)} МБ): "
        + ("ок" if mem >= mem_mb else "НИЖЕ ПОРОГА"),
        f"Диск {mount}: свободно {disk:.1f} ГБ (порог {disk_gb:.0f} ГБ): "
        + ("ок" if disk >= disk_gb else "НИЖЕ ПОРОГА"),
    ]
    for line in lines:
        print_out(line)
    if mem < mem_mb:
        print_out(f"Вердикт: ОТКАЗ (rc={RC_REFUSE}): тяжёлый лейн не запускается — память")
        return RC_REFUSE
    if disk < disk_gb:
        print_out(f"Вердикт: ОТКАЗ (rc={RC_REFUSE}): тяжёлый лейн не запускается — диск")
        return RC_REFUSE
    print_out("Вердикт: PASS (тяжёлый лейн разрешён)")
    return RC_OK


def _fixture_meminfo(mb: float) -> str:
    return f"MemFree: {int(mb) * 1024} kB\nMemAvailable: {int(mb) * 1024} kB\n"


def self_test() -> int:
    """10 кейсов на tmp-песочнице; живое дерево не трогается. rc=0 iff 10/10."""
    results: list[tuple[bool, str]] = []

    def run_case(name: str, expect_rc: int, expect_sub: str | None,
                 mem_mb: float | None = None, disk_gb: float | None = None,
                 meminfo: str | None = None, mount: str | None = None) -> None:
        with tempfile.TemporaryDirectory(prefix="rg-case-") as tmp:
            mem_path = meminfo or str(Path(tmp) / "meminfo")
            if meminfo is None:
                Path(mem_path).write_text(_fixture_meminfo(8192), encoding="utf-8")
            mount_path = mount or tmp
            buffer: list[str] = []
            rc = check(
                mem_mb if mem_mb is not None else DEFAULT_MEM_MB,
                disk_gb if disk_gb is not None else DEFAULT_DISK_GB,
                mem_path, mount_path, print_out=buffer.append)
            text = "\n".join(buffer)
            ok = rc == expect_rc and (expect_sub is None or expect_sub in text)
            results.append((ok, f"{name}: rc={rc} (ожидался {expect_rc}){'' if expect_sub is None else f', подстрока {expect_sub!r}'}"))

    # 1. зелёный: 8192 МБ >= 2048, tmp-том >= 2 ГБ (ext4 /tmp), + детерминизм байт-в-байт
    with tempfile.TemporaryDirectory(prefix="rg-det-") as det:
        mem_path = str(Path(det) / "meminfo")
        Path(mem_path).write_text(_fixture_meminfo(8192), encoding="utf-8")
        first: list[str] = []
        second: list[str] = []
        rc1 = check(DEFAULT_MEM_MB, DEFAULT_DISK_GB, mem_path, det, print_out=first.append)
        rc2 = check(DEFAULT_MEM_MB, DEFAULT_DISK_GB, mem_path, det, print_out=second.append)
        same = "\n".join(first) == "\n".join(second)
        results.append((rc1 == RC_OK and rc2 == RC_OK and same,
                        f"зелёный + детерминизм: rc={rc1}/{rc2}, повтор байт-в-байт ({same})"))

    # 2. память ниже порога
    run_case("mem-ниже-порога", RC_REFUSE, "память", mem_mb=999999)
    # 3. диск ниже порога
    run_case("disk-ниже-порога", RC_REFUSE, "диск", disk_gb=999999)
    # 4. оба ниже (первая причина — память)
    run_case("оба-ниже", RC_REFUSE, "память", mem_mb=999999, disk_gb=999999)
    # 5. нет meminfo
    run_case("нет-meminfo", RC_NA, "N/A, не зелёный", meminfo="/nonexistent-rg-meminfo")
    # 6. нет строки MemAvailable
    with tempfile.TemporaryDirectory(prefix="rg-mal-") as mal:
        bad = Path(mal) / "meminfo"
        bad.write_text("MemFree: 100 kB\nSwapTotal: 0 kB\n", encoding="utf-8")
        run_case("нет-строки-MemAvailable", RC_NA, "N/A, не зелёный", meminfo=str(bad))
    # 7. отрицательное значение
    with tempfile.TemporaryDirectory(prefix="rg-neg-") as neg:
        bad = Path(neg) / "meminfo"
        bad.write_text("MemAvailable: -5 kB\n", encoding="utf-8")
        run_case("отрицательное-значение", RC_NA, "N/A, не зелёный", meminfo=str(bad))
    # 8. том отсутствует
    run_case("нет-тома", RC_NA, "N/A, не зелёный", mount="/nonexistent-rg-mount-xyz")
    # 9. граница: ровно на пороге 2048 МБ (>= включительно)
    with tempfile.TemporaryDirectory(prefix="rg-bnd-") as bnd:
        bad = Path(bnd) / "meminfo"
        bad.write_text(_fixture_meminfo(DEFAULT_MEM_MB), encoding="utf-8")
        run_case("граница-ровно-на-пороге", RC_OK, "PASS", meminfo=str(bad))
    # 10. переопределение порога флагом
    run_case("переопределение-порога", RC_REFUSE, "память", mem_mb=999999)

    failed = sum(0 if flag else 1 for flag, _ in results)
    for flag, message in results:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(results)}; провалов: {failed}")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Дисциплина ресурсов перед тяжёлым лейном")
    parser.add_argument("--check", action="store_true", help="измерить и решить (rc 0/3/2)")
    parser.add_argument("--mem-mb", type=float, default=DEFAULT_MEM_MB,
                        help=f"порог MemAvailable, МБ (по умолчанию {DEFAULT_MEM_MB})")
    parser.add_argument("--disk-gb", type=float, default=DEFAULT_DISK_GB,
                        help=f"порог свободного места тома, ГБ (по умолчанию {DEFAULT_DISK_GB})")
    parser.add_argument("--meminfo", default=DEFAULT_MEMINFO,
                        help=f"путь к meminfo (по умолчанию {DEFAULT_MEMINFO})")
    parser.add_argument("--mount", default=DEFAULT_MOUNT,
                        help=f"точка монтирования физического тома (по умолчанию {DEFAULT_MOUNT})")
    parser.add_argument("--self-test", action="store_true", help="10 кейсов на песочнице")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.check:
        return check(args.mem_mb, args.disk_gb, args.meminfo, args.mount)
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
