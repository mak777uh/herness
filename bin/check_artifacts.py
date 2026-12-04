"""check_artifacts — сверка утверждения с его свидетельством.

Нужен для утверждений, у которых нет исполняемой команды, но есть артефакт: тогда проверка —
«в этом файле действительно лежит то, на что утверждение ссылается».

    python bin/check_artifacts.py C-0017

Читает строку из CLAIMS.md, берёт колонку «артефакт» (файл или каталог прогона) и колонку
«ожидание» (регулярное выражение), ищет ожидание в свидетельстве. Выход 1, если не нашлось.

E-0092 (принцип 5 marfagenez): claim с артефактом-закрытием (имя файла содержит CLOSURE)
и датой не раньше CUTOVER обязан иметь в свидетельстве секцию границы — строку,
начинающуюся с «что это не доказывает» или «граница/границы». История не переписывается:
claims, закрытые раньше CUTOVER, остаются валидны без секции.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLAIMS = ROOT / "CLAIMS.md"
CUTOVER = (2026, 12, 3)
RECORD_CUTOVER = (2026, 12, 4)
BOUNDARY_RE = re.compile(r"(?im)^\s*(?:#+\s*)?(что это не доказывает|границ[аы])(?![а-яё])")


def row(claim_id: str) -> dict | None:
    for line in CLAIMS.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| " + claim_id + " |"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6:
            return None
        return {
            "id": cells[0],
            "artifact": cells[4],
            "date": cells[5] if len(cells) > 5 else "",
            "expect": cells[6].strip("`") if len(cells) > 6 else "",
        }
    return None


def evidence_text(artifact: str) -> str:
    """Собирает текст свидетельства: файл целиком или все файлы каталога прогона."""
    chunks: list[str] = []
    for part in re.split(r"[,;]\s*", artifact):
        candidate = (ROOT / part.strip()).resolve()
        if candidate.is_file():
            chunks.append(candidate.read_text(encoding="utf-8", errors="replace"))
        elif candidate.is_dir():
            for path in sorted(candidate.rglob("*")):
                if path.is_file() and path.suffix in {".txt", ".jsonl", ".json", ".md", ".log", ".sql"}:
                    chunks.append(path.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(chunks)


def is_closure(artifact: str) -> bool:
    """Артефакт-закрытие: хотя бы одна часть колонки содержит CLOSURE в имени."""
    return any("CLOSURE" in part for part in re.split(r"[,;]\s*", artifact))


def date_tuple(date: str) -> tuple[int, int, int] | None:
    """Дата CLAIMS в формате DD.MM.YYYY → (год, месяц, день); иначе None."""
    parts = date.strip().split(".")
    if len(parts) != 3:
        return None
    try:
        day, month, year = (int(part) for part in parts)
    except ValueError:
        return None
    return (year, month, day)


def boundary_required(claim: dict) -> bool:
    """Граница обязательна для closure-claim'ов, закрытых не раньше CUTOVER.

    Дата, которую не удалось разобрать, не доказывает старину — требование
    применяется (fail-closed); строки, закрытые раньше CUTOVER, остаются валидны.
    """
    if not is_closure(claim["artifact"]):
        return False
    parsed = date_tuple(claim.get("date", ""))
    return parsed is None or parsed >= CUTOVER


def record_required(claim: dict) -> bool:
    """Паспорт проверки (E-0102) обязателен для closure-claims не раньше RECORD_CUTOVER.

    Дата, которую не удалось разобрать, — fail-closed: требование применяется.
    """
    if not is_closure(claim["artifact"]):
        return False
    parsed = date_tuple(claim.get("date", ""))
    return parsed is None or parsed >= RECORD_CUTOVER


def check_record(claim: dict) -> int:
    """Валидация паспорта проверки рядом с closure-артефактом; 0 — ок, 1 — провал."""
    try:
        from bin import verification_record as vr  # пакетный импорт (suite/импорт модуля)
    except ModuleNotFoundError:
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from bin import verification_record as vr  # запуск скриптом: sys.path[0]=bin/

    parts = re.split(r"[,;]\s*", claim["artifact"])
    candidates: list[Path] = []
    for part in parts:
        path = (ROOT / part.strip()).resolve()
        if path.is_file():
            candidates.append(path.with_name(path.stem + vr.RECORD_SUFFIX))
        elif path.is_dir():
            candidates.extend(sorted(path.rglob("*" + vr.RECORD_SUFFIX)))
    if not candidates:
        print(f"{claim['id']}: closure-артефакт без паспорта проверки "
              f"(E-0102, claims с датой не раньше 04.12.2026) — нужен "
              f"*.verification-record.json рядом с артефактом")
        return 1
    for candidate in candidates:
        relative = candidate.relative_to(ROOT).as_posix()
        if vr.check(relative) != 0:
            return 1
    print(f"{claim['id']}: паспорт проверки валиден ({candidates[0].name})")
    return 0


def main(argv: list[str]) -> int:
    if not argv:
        print("укажите id утверждения", file=sys.stderr)
        return 2
    claim = row(argv[0])
    if claim is None:
        print(f"нет строки {argv[0]} в CLAIMS.md", file=sys.stderr)
        return 2
    pattern = claim["expect"]
    if not pattern:
        print(f"{claim['id']}: нет ожидания — сверять нечего", file=sys.stderr)
        return 1

    text = evidence_text(claim["artifact"])
    if not text:
        print(f"{claim['id']}: свидетельство не найдено ({claim['artifact']})", file=sys.stderr)
        return 1
    if not re.search(pattern, text, re.IGNORECASE):
        print(f"{claim['id']}: ожидание {pattern!r} НЕ найдено в свидетельстве", file=sys.stderr)
        return 1
    if boundary_required(claim) and not BOUNDARY_RE.search(text):
        print(f"{claim['id']}: closure-артефакт без секции границы — нужна строка, начинающаяся "
              f"с «что это не доказывает» или «граница/границы» (claims с датой не раньше 03.12.2026)",
              file=sys.stderr)
        return 1
    if record_required(claim) and check_record(claim) != 0:
        return 1
    print(f"{claim['id']}: ожидание {pattern!r} найдено в свидетельстве")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
