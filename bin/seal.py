"""Печать методологии: хеш канонического префикса файла, sidecar и проверка.

Взято у MethodSeal (OSF 10.17605/OSF.IO/H64GM): всё, что до маркера, — замороженная методология;
всё после — печать и поздние правки, они в хеш не входят. Отличие: их хук fail-open (при ошибке
разрешает вызов), наш — fail-closed: нет sidecar или он не сходится — это провал.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin.store import write_text  # noqa: E402

DEFAULT_MARKER = "## Seal"


def canonical(text: str, marker: str = DEFAULT_MARKER) -> str:
    """CRLF/CR -> LF, префикс до маркера, rstrip и один перевод строки."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    index = normalized.find(marker)
    prefix = normalized[:index] if index >= 0 else normalized
    return prefix.rstrip() + "\n"


def digest(path: Path, marker: str = DEFAULT_MARKER) -> str:
    text = path.read_text(encoding="utf-8")
    return hashlib.sha256(canonical(text, marker).encode("utf-8")).hexdigest()


def sidecar(path: Path) -> Path:
    return path.with_suffix(path.suffix + ".sha256")


def seal(path: Path, marker: str = DEFAULT_MARKER) -> str:
    value = digest(path, marker)
    write_text(sidecar(path), value + "\n")
    return value


def verify(path: Path, marker: str = DEFAULT_MARKER) -> tuple[bool, str]:
    store = sidecar(path)
    if not store.exists():
        return False, f"{path}: нет печати (fail-closed)"
    expected = store.read_text(encoding="utf-8").strip()
    actual = digest(path, marker)
    if expected != actual:
        return False, f"{path}: печать не совпала ({expected[:12]}… != {actual[:12]}…)"
    return True, f"{path}: печать сходится ({actual[:12]}…)"


def verify_all(root: Path = ROOT) -> list[str]:
    problems = []
    for store in sorted(root.rglob("*.sha256")):
        # Части — независимые репозитории: у них свои печати и свои проверки.
        if "parts" in store.parts:
            continue
        target = Path(str(store)[: -len(".sha256")])
        if not target.exists():
            problems.append(f"{store}: файла {target.name} нет")
            continue
        ok, message = verify(target)
        if not ok:
            problems.append(message)
    return problems


COVERAGE_REL = "lab/prereg-coverage.json"
DISPOSITIONS = ("sealed-retro", "open", "withdrawn")


def registry_statuses(root: Path) -> dict[str, str]:
    """Имя файла prereg -> статус связанного эксперимента реестра (J-02)."""
    path = root / "lab" / "registry.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    statuses: dict[str, str] = {}
    for exp in data.get("experiments", []):
        prereg = str(exp.get("prereg", "")).replace("lab/prereg/", "")
        if prereg:
            statuses[prereg] = str(exp.get("status", ""))
    return statuses


def coverage(root: Path = ROOT) -> list[str]:
    """Покрытие печатями пре-регистраций (J-02 SEAL-COVERAGE-R1).

    Знаменатель — lab/prereg/*.json. Семантика ∀ (ADR-0063, flip gate_seals):
    закрытый эксперимент обязан иметь печать (closed_unsealed красит); незапечатанный
    prereg обязан иметь disposition {sealed-retro, open, withdrawn} в
    lab/prereg-coverage.json с кодом, присутствующим в NOT-CLAIMED.md (молчаливое
    допечатывание запрещено); sealed-retro без sidecar и open/withdrawn при наличии
    sidecar — противоречие. Пустая область — MissingData, не вакуумный PASS.
    """
    directory = root / "lab" / "prereg"
    preregs = sorted(directory.glob("*.json"))
    if not preregs:
        return ["MissingData: lab/prereg пуст — знаменатель печатей нулевой, проверка не состоялась"]
    statuses = registry_statuses(root)
    triage_path = root / COVERAGE_REL
    triage: dict = {}
    if triage_path.exists():
        try:
            data = json.loads(triage_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return [f"{COVERAGE_REL}: не читается ({exc}) — триаж обязан быть машиночитаемым"]
        if isinstance(data, dict):
            items = data.get("items", {})
            if isinstance(items, dict):
                triage = items
    not_claimed = (root / "NOT-CLAIMED.md").read_text(encoding="utf-8", errors="replace")
    problems = []
    for path in preregs:
        name = path.name
        try:
            head = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            head = None
        if isinstance(head, dict) and not isinstance(head.get("schema", 1), int):
            continue  # чужая система пре-регистраций (нечисловой schema) — не этот реестр
        if sidecar(path).exists():
            continue  # сходимость хеша уже проверена verify_all
        if statuses.get(name) == "closed":
            problems.append(f"closed_unsealed: {name} — эксперимент закрыт, печати нет")
        item = triage.get(name)
        if item is None:
            problems.append(f"{name}: нет disposition в {COVERAGE_REL} (триаж J-02)")
            continue
        if item.get("disposition") not in DISPOSITIONS:
            problems.append(f"{name}: disposition вне словаря {list(DISPOSITIONS)}")
        code = str(item.get("not_claimed", ""))
        if code and code not in not_claimed:
            problems.append(f"{name}: код {code} не найден в NOT-CLAIMED.md")
    for name, item in sorted(triage.items()):
        path = directory / name
        if not path.exists():
            problems.append(f"triage stale: {name} — файла prereg нет")
            continue
        has_seal = sidecar(path).exists()
        disposition = item.get("disposition")
        if disposition == "sealed-retro" and not has_seal:
            problems.append(f"{name}: disposition sealed-retro без печати — запечатай или смени disposition")
        if has_seal and disposition in ("open", "withdrawn"):
            problems.append(f"{name}: disposition {disposition} противоречит наличию печати")
    return problems


def main(argv: list[str]) -> int:
    if not argv:
        print("seal <файл> [--marker M] | verify <файл> | verify-all")
        return 2
    command, *rest = argv
    marker = DEFAULT_MARKER
    paths = []
    for arg in rest:
        if arg.startswith("--marker="):
            marker = arg.split("=", 1)[1]
        else:
            paths.append(arg)

    if command == "verify-all":
        problems = verify_all()
        for problem in problems:
            print(f"[FAIL] {problem}")
        print(f"печатей проверено: {len(list(ROOT.rglob('*.sha256')))}, проблем: {len(problems)}")
        return 0 if not problems else 1

    if not paths:
        print("нужен путь к файлу")
        return 2

    for raw in paths:
        target = Path(raw)
        if not target.is_absolute():
            target = ROOT / raw
        if not target.exists():
            print(f"{target}: файла нет")
            return 2
        if command == "seal":
            print(f"{target}: запечатано {seal(target, marker)[:16]}…")
        elif command == "verify":
            ok, message = verify(target, marker)
            print(message)
            if not ok:
                return 1
        else:
            print(f"неизвестная команда: {command}")
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
