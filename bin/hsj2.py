"""hsj2 — сборка кадров журнала для проверок (зеркало `core-rs/src/journal.rs`).

Имя модуля историческое (формат рос HSJ1→HSJ2→HSJ3); текущий формат — HSJ3
(HSJ3-CHAIN-R1). Зачем: проверки плагина и хоста должны строить журнал **тем же**
форматом, что пишет комната. Иначе получается старая болезнь: прибор проверяет
формат, которого уже нет (F-0087).

    файл:  "HSJ3" + version u32 LE
    кадр:  len u32 | seq u64 | crc u32 | kind u8 | payload[len]
    crc = первые 4 байта SHA-256 от len || seq || prev_crc || kind || payload
    prev_crc первой записи — 4 нулевых байта (цепочка записей).

T-396 (H-018): HSJ3 CRC-chain — это **обнаружение порчи/случайных расхождений**
(integrity/corruption detection), а НЕ криптографическая защита от злонамеренной
подделки (adversarial authenticity): CRC/SHA-256-префикс не является подписью,
цепочка не защищена секретом и не доказывает авторство. Аутентичность хоста —
отдельная задача T-309 (host anchor). Не заявлять HSJ3 как proof of authenticity.
"""

from __future__ import annotations

import hashlib
import struct

MAGIC = b"HSJ3"
VERSION = 3
DATA = 1
COMMIT = 2

ZERO_CRC = b"\x00\x00\x00\x00"
# T-396: HSJ3 CRC-chain = corruption/integrity detection only; NOT adversarial authenticity proof.
INTEGRITY_ONLY = True  # authenticity is host anchor (T-309), not HSJ3


def frame(seq: int, kind: int, payload: bytes, prev: bytes = ZERO_CRC,
          *, allow_non_utf8: bool = False) -> bytes:
    if kind not in (DATA, COMMIT):
        raise ValueError(f"kind {kind}: ожидался 1 (Data) или 2 (Commit)")
    # K02-1 (ADR-K02-1): контракт «payload всегда UTF-8» — enforce на записи,
    # зеркало Journal::append в journal.rs. Legacy-файлы с не-UTF8 читаются
    # парсером как обрыв — контракт касается только сборки. allow_non_utf8 —
    # только для тестовых фикстур, симулирующих чужие/legacy журналы.
    if not allow_non_utf8:
        try:
            payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"payload кадра {seq} не UTF-8: {exc}") from exc
    head = struct.pack("<I", len(payload)) + struct.pack("<Q", seq)
    digest = hashlib.sha256(head + prev + bytes([kind]) + payload).digest()
    crc = struct.unpack("<I", digest[:4])[0]
    return head + struct.pack("<I", crc) + bytes([kind]) + payload


def journal(events: list[tuple[int, str | bytes]], *,
            allow_non_utf8: bool = False) -> bytes:
    out = MAGIC + struct.pack("<I", VERSION)
    prev = ZERO_CRC
    for index, (kind, payload) in enumerate(events, start=1):
        raw = payload.encode("utf-8") if isinstance(payload, str) else payload
        raw_frame = frame(index, kind, raw, prev, allow_non_utf8=allow_non_utf8)
        out += raw_frame
        prev = raw_frame[12:16]  # crc-поле кадра: head(12) + crc(4), до kind/payload
    return out


def run_start(task: str) -> tuple[int, str]:
    return DATA, f"run/start task: {task}"


def run_end(answer: str) -> tuple[int, str]:
    return COMMIT, f"run/end {answer}"
