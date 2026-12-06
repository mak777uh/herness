"""policy_binary — дайджест политики, зашитый в бинарник комнаты (ADMIT-R1, E-0129).

Зачем. С переносом политики до «посредника на уровне компилятора» дайджест policy.json
вшивается в бинарник через build.rs (HS_POLICY_SHA256) и печатается комнатой.
Если policy.json сменился, а бинарник не пересобрали, комната живёт со старой
политикой — и все гейты по исходникам молча зелёные. Это тот же класс дефекта,
что F-0087 (формат журнала), но для политики: «смена политики не завершена,
пока не пересобран каждый исполнитель».

Проверка считает sha256 `lab/tools/policy.json` и ищет ту же hex-строку в бинарнике.
Расхождение — бинарник отстал от политики; отсутствие — бинарник собран не из
этого кода (build.rs не ran) или обрезан. policy.json заморожен (2f135171),
поэтому ожидаемая строка стабильна.

    python bin/policy_binary.py --check     # 0 — вшит, 1 — расхождение, 3 — бинарника нет
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY_REL = "lab/tools/policy.json"
BINARIES = (
    "core-rs/target/x86_64-unknown-linux-musl/release/hs-core",
    "core-rs/target/release/hs-core",
    "core-rs/target/release/hs-core.exe",
)


class MissingData(Exception):
    """Standalone fallback; gate runner передаёт свой класс явно (как binary_version)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def policy_digest(root: Path = ROOT) -> str | None:
    path = root / POLICY_REL
    if not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def find_binary(root: Path = ROOT) -> Path | None:
    for rel in BINARIES:
        candidate = root / rel
        if candidate.exists():
            return candidate
    return None


def binary_has_digest(path: Path, digest: str) -> bool:
    data = path.read_bytes()[:8_000_000]
    return digest.encode("ascii") in data


def problems(root: Path = ROOT, missing_data: type[Exception] = MissingData) -> list[str]:
    """Расхождения политики. Пусто — вшит; MissingData — проверять нечего."""
    expected = policy_digest(root)
    if expected is None:
        return [f"{POLICY_REL}: нет файла — дайджест политики нечем ждать в бинарнике"]
    binary = find_binary(root)
    if binary is None:
        raise missing_data("нет собранного hs-core: дайджест политики в бинарнике проверить нечем")
    if binary_has_digest(binary, expected):
        return []
    return [
        f"{binary.name}: дайджест политики {expected[:12]}… в бинарнике не найден — "
        f"бинарник собран не из этой политики (build.rs/HS_POLICY_SHA256, ADMIT-R1)"
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="дайджест политики: policy.json против бинарника")
    parser.add_argument("--check", action="store_true", help="проверить и вернуть код")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    expected = policy_digest()
    if expected is None:
        print(f"[FAIL] нет {POLICY_REL}")
        return 1
    binary = find_binary()
    if binary is None:
        print("бинарь не собран: python bin/rust_tests.py --build")
        return 3
    if binary_has_digest(binary, expected):
        print(f"дайджест политики вшит: {expected[:12]}… (policy.json и {binary.name})")
        return 0
    print(f"[FAIL] дайджест политики {expected[:12]}… в {binary.name} не найден")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
