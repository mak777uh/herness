"""initramfs с каталогом /mnt и файлом режима: write (писать журнал) или check (читать)."""

from __future__ import annotations

import gzip
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOT = ROOT / "core-rs" / "boot"
KERNEL_URL = "https://dl-cdn.alpinelinux.org/alpine/v3.20/releases/x86_64/netboot/vmlinuz-lts"
BINARY = ROOT / "core-rs" / "target" / "x86_64-unknown-linux-musl" / "release" / "hs-core"


def cpio_newc(entries: list[tuple[str, bytes, int]]) -> bytes:
    out = bytearray()
    inode = 1
    for name, data, mode in entries:
        name_bytes = name.encode() + b"\x00"
        header = b"070701" + b"".join(
            f"{value:08X}".encode()
            for value in (inode, mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(name_bytes), 0)
        )
        out += header + name_bytes
        out += b"\x00" * ((4 - (len(header) + len(name_bytes)) % 4) % 4)
        out += data
        out += b"\x00" * ((4 - len(data) % 4) % 4)
        inode += 1
    trailer_name = b"TRAILER!!!\x00"
    header = b"070701" + b"".join(
        f"{value:08X}".encode() for value in (0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, len(trailer_name), 0)
    )
    out += header + trailer_name
    out += b"\x00" * ((4 - (len(header) + len(trailer_name)) % 4) % 4)
    return bytes(out)


def entries(mode: str, payload: bytes) -> list[tuple[str, bytes, int]]:
    """Содержимое образа комнаты. Вынесено из main, чтобы это можно было проверить тестом.

    Ни задача, ни мост, ни критерии приёмки не «докидываются» сюда по умолчанию: критерий живёт
    на хосте (ADR-0049), иначе агент сможет подгоняться под его текст.
    """
    method = "гипотеза: система из ядра и харнесса\n## Seal\nпечать\n".encode()
    if bool(os.environ.get("HS_HOST_RUN")) != bool(os.environ.get("HS_HOST_SESSION")):
        raise ValueError("HS_HOST_RUN и HS_HOST_SESSION задаются вместе")
    return [
        ("init", payload, 0o100755),
        ("method.md", method, 0o100644),
        ("mode", mode.encode(), 0o100644),
        ("dev", b"", 0o040755),
        ("mnt", b"", 0o040755),
        # proc и sys нужны не «на всякий случай»: без /proc не работает std::env::current_exe(),
        # то есть инструмент не может запустить сам себя (найдено прогоном, F-0020).
        ("proc", b"", 0o040755),
        ("sys", b"", 0o040755),
        # resolv.conf нужен, чтобы проверить резолв имён в комнате: без файла musl идёт на loopback.
        ("etc", b"", 0o040755),
        ("etc/resolv.conf", b"nameserver 10.0.2.3\n", 0o100644),
        # токен моста нужен прогону loop-bridge: комната доказывает мосту, что она «своя»
        *([("bridge-token", os.environ["HS_BRIDGE_TOKEN"].encode(), 0o100644)]
          if os.environ.get("HS_BRIDGE_TOKEN") else []),
        *([("bridge-model", os.environ["HS_BRIDGE_MODEL"].encode(), 0o100644)]
          if os.environ.get("HS_BRIDGE_MODEL") else []),
        # Адрес моста внутри комнаты. При restrict=on guestfwd перехватывает ГОСТЕВОЙ адрес
        # (10.0.2.15), и цикл обязан стучаться туда; без restrict — на адрес хоста 10.0.2.2.
        # Без этой записи переменная до комнаты не доходила (план этап 1.3).
        *([("bridge-host", os.environ["HS_BRIDGE_HOST"].encode(), 0o100644)]
          if os.environ.get("HS_BRIDGE_HOST") else []),
        *([("task", os.environ["HS_TASK"].encode(), 0o100644)]
          if os.environ.get("HS_TASK") else []),
        # Бюджет прогона: шаги, секунды, деньги. Приходит из критерия приёмки, чтобы «сколько
        # разрешено работе» и «сколько требует приёмка» не расходились (F-0026).
        *([("budget", os.environ["HS_BUDGET"].encode(), 0o100644)]
          if os.environ.get("HS_BUDGET") else []),
        # Выдача инструментов: JSON-массив имён. Решает хост из критерия, а не модель: набор
        # инструментов — полномочие, и оно объявляется до начала работы.
        *([("tools", os.environ["HS_TOOLS"].encode(), 0o100644)]
          if os.environ.get("HS_TOOLS") else []),
        # Имя хостового прогона: события должны подтверждаться хостом (H-0007).
        *([("host-run", os.environ["HS_HOST_RUN"].encode(), 0o100644)]
          if os.environ.get("HS_HOST_RUN") else []),
        *([("host-session", os.environ["HS_HOST_SESSION"].encode(), 0o100644)]
          if os.environ.get("HS_HOST_SESSION") else []),
        # Рамки задачи: read-only файл, модель читает, но не может переписать (H-0010).
        *([("scope", os.environ["HS_SCOPE"].encode(), 0o100644)]
          if os.environ.get("HS_SCOPE") else []),
        # T37.1b/D-68: chat-режим (критерий chat=true) — естественный разговорный промпт.
        *([("chat", os.environ["HS_CHAT"].encode(), 0o100644)]
          if os.environ.get("HS_CHAT") else []),
    ]


def names(mode: str = "check") -> list[str]:
    """Имена записей образа — то, что вообще может увидеть комната."""
    return [name for name, _data, _mode in entries(mode, b"")]


def main() -> int:
    BOOT.mkdir(parents=True, exist_ok=True)


    kernel = BOOT / "vmlinuz-lts"
    if not kernel.exists():
        print("качаю ядро…")
        urllib.request.urlretrieve(KERNEL_URL, kernel)

    chosen = os.environ.get("HS_KERNEL", "vmlinuz-own")
    chosen_path = BOOT / chosen
    if chosen_path.exists():
        print(f"ядро для загрузки: {chosen} ({chosen_path.stat().st_size} байт)")
    else:
        print(f"ВНИМАНИЕ: ядра {chosen} нет в boot/")

    if not BINARY.exists():
        print(f"нет бинарника: {BINARY} — сначала cargo build")
        return 2
    payload = BINARY.read_bytes()

    mode = os.environ.get("HS_MODE", "check")
    archive = cpio_newc(entries(mode, payload))
    target = BOOT / "initramfs.cpio.gz"
    target.write_bytes(gzip.compress(archive, 9))
    print(f"initramfs: {target.stat().st_size} байт | режим: {mode}")
    return 0


if __name__ == "__main__":
    sys.exit(main())


