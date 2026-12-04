"""Указатели в документации: backtick-пути, ячейки таблиц, конвенция от корня (J-03).

Класс дефекта (инцидент 04.12.2026, коммиты 78530eb/ad98608): документация ссылается
на файлы не только markdown-ссылками, но и путями в backticks и ячейках таблиц;
гейт ссылок видел только markdown-ссылки и резолвил их ОТ ДОКУМЕНТА, тогда как
конвенция репозитория — пути ОТ КОРНЯ. Именно из-за этого 12 корне-относительных
ссылок в docs/PLAN-AUTONOMY.md легли в CI как «битые»: гейт считал их от документа.

Семантика прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: N/A.

Что проверяется:
  * backtick-токены вида `a/b/c.ext` (строгий тест «указателя»): резолв от корня —
    норма; резолв только от документа, или от корня и от документа в РАЗНЫЕ цели —
    S_PATH_AMBIGUOUS, красит всегда (∀, вне храповика);
  * ячейки таблиц без backticks — только если токен резолвится (rr или dr):
    та же двусмысленность красит; неразрешимые bare-токены считаются прозой;
  * каталоги (токен с хвостовым `/`): проверяется резолв от корня (конвенция);
  * битые указатели (не резолвятся ни от корня, ни от документа) — храповик
    research/pointer-ratchet.json: больше baseline — красит; меньше — можно,
    чинить историю не запрещено;
  * нет или бит research/pointer-ratchet.json — MissingData, rc=1 (не вакуумный
    PASS): пустой/отсутствующий знаменатель не имеет права быть успехом (J-02).

N/A-классы (считаются счётчиком, не красят):
  * data-зоны: runs/, parts/, target/, proofs/ — рабочие данные, путь не контракт;
  * плейсхолдеры: `lab/prereg/H-XXXX…`, диапазоны ID `lab/failures/F-0001..F-0015`;
  * приват-зоны владельца: room/, home/;
  * ID-ссылки: `docs/ADR-NNN`, `lab/experiments/E-NNN` (имя-идентификатор, не файл);
  * внешние хосты: `www.kernel.org/...` и т.п.

Исключённые скоупы (со счётчиком): docs/research/external/ (сырые внешние
ответы-свидетельства, байт-в-байт), cross-audit/ (ревью ДРУГИХ репо с указателями
на их деревья), parts/ (субпроекты).

Граница: гейт проверяет резолвимость и однозначность конвенции, а не истинность
прозы вокруг указателя; храповик фиксирует текущий долг исторических указателей
и не даёт ему расти, но не утверждает, что весь он чинится.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

RATCHET_REL = "research/pointer-ratchet.json"
DATA_ZONES = ("runs/", "parts/", "target/", "proofs/")
SCOPE_EXCLUDE = ("docs/research/external/", "cross-audit/", "parts/")
# Каталоги, которые walk не обходит (та же дисциплина, что SKIP_DIRS в bin/hs.py):
SKIP_DIRS = {".git", "node_modules", "home", "runs", "refs-cache", "__pycache__",
             ".venv", "dist", "build", "sessions", "out", ".secrets", "parts"}

BACKTICK_RE = re.compile(r"`([^`\n]+)`")
TOKEN_RE = re.compile(r"^[A-Za-z0-9_.\-/]+$")
EXTERNAL_RE = re.compile(r"^[A-Za-z0-9.-]+\.(org|com|net|io|ru|dev|date|ai)(/|$)")
NA_PATTERNS = (
    (re.compile(r"^lab/prereg/H-"), "плейсхолдер prereg"),
    (re.compile(r"^lab/failures/F-\d+\.\."), "диапазон ID отказов"),
    (re.compile(r"^(room|home)/"), "приват-зона владельца"),
    (re.compile(r"^docs/ADR-\d+$"), "ID-ссылка на ADR"),
    (re.compile(r"^lab/experiments/E-\d+$"), "ID-ссылка на эксперимент"),
)
POINTER_EXTS = {".md", ".py", ".json", ".rs", ".toml", ".yml", ".yaml", ".txt",
                ".sh", ".bin", ".lake", ".csv", ".tsv", ".svg", ".png", ".lock"}

__all__ = ["scan", "problems", "main"]


def _walk(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            p = Path(dirpath) / name
            if p.suffix.lower() in POINTER_EXTS and p.stat().st_size < 1_000_000:
                yield p


def _is_pointer(token: str, top: set) -> bool:
    """Строгий тест «указателя»: есть /, нет пробелов/обратных слэшей, известное
    расширение или первая компонента — реальный верхний путь дерева."""
    if not token or token.startswith("/") or "\\" in token or " " in token:
        return False
    if not TOKEN_RE.fullmatch(token) or "/" not in token:
        return False
    base = token.rstrip("/").rsplit("/", 1)[-1]
    if "." in base and ("." + base.rsplit(".", 1)[-1].lower()) in POINTER_EXTS:
        return True
    return token.split("/", 1)[0] in top


def _classify(token: str, doc_dir: Path, root: Path, index: set, by_base: dict,
              counters: Counter) -> str:
    """Класс одного указателя: 'ok' | 'ambiguous' | 'broken_elsewhere' | 'broken'."""
    if token.endswith("/"):
        # Каталог: конвенция — от корня; только документный резолв красит.
        if (root / token).exists():
            counters["ok_rootrel"] += 1
            return "ok"
        if (doc_dir / token).exists():
            counters["ambiguous"] += 1
            return "ambiguous"
        counters["broken"] += 1
        return "broken"
    rr = (root / token).exists()
    dr = (doc_dir / token).exists()
    if rr and dr and (doc_dir / token).resolve() != (root / token).resolve():
        counters["ambiguous"] += 1
        return "ambiguous"
    if rr:
        counters["ok_rootrel"] += 1
        return "ok"
    if dr:
        counters["ambiguous"] += 1
        return "ambiguous"
    base = token.rsplit("/", 1)[-1]
    if by_base.get(base):
        counters["exists_elsewhere"] += 1
        return "broken_elsewhere"
    counters["broken"] += 1
    return "broken"


def scan(root: Path) -> tuple[Counter, list[str]]:
    """Счётчики по классам + список проблем (S_PATH_AMBIGUOUS, вне храповика)."""
    root = Path(root).resolve()
    counters: Counter = Counter()
    problems: list[str] = []
    index: set = set()
    by_base: dict = {}
    for p in _walk(root):
        rel = p.relative_to(root).as_posix()
        index.add(rel)
        by_base.setdefault(rel.rsplit("/", 1)[-1], []).append(rel)
    top = {e.name for e in root.iterdir()}
    for path in _walk(root):
        if path.suffix.lower() != ".md":
            continue
        rel = path.relative_to(root).as_posix()
        if rel.startswith(SCOPE_EXCLUDE):
            counters["scope_excluded"] += 1
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        doc_dir = path.parent
        tokens = list(BACKTICK_RE.finditer(text))
        checked_cells = False
        for line in text.splitlines():
            stripped = line.strip()
            if not (stripped.startswith("|") and stripped.endswith("|")):
                continue
            checked_cells = True
            for cell in stripped.strip("|").split("|"):
                raw = cell.strip()
                if "`" in raw:
                    continue  # backtick-токены считаются отдельным проходом (без двойного счёта)
                token = raw.split("#", 1)[0].strip()
                if not token or not _is_pointer(token, top):
                    continue
                if _bucket(token, counters) is not None:
                    continue
                result = _classify(token, doc_dir, root, index, by_base, counters)
                if result == "ambiguous":
                    problems.append(
                        f"{rel}: S_PATH_AMBIGUOUS в ячейке таблицы -> `{token}` "
                        "(резолвится не от корня; конвенция репозитория — от корня)"
                    )
        for match in tokens:
            token = match.group(1).strip().split("#", 1)[0]
            if not _is_pointer(token, top):
                continue
            kind = _bucket(token, counters)
            if kind is not None:
                continue
            result = _classify(token, doc_dir, root, index, by_base, counters)
            if result == "ambiguous":
                problems.append(
                    f"{rel}: S_PATH_AMBIGUOUS -> `{token}` "
                    "(резолвится не от корня; конвенция репозитория — от корня)"
                )
        if checked_cells:
            counters["md_with_tables"] += 1
    return counters, problems


def _bucket(token: str, counters: Counter):
    """N/A-класс указателя или None (нужна классификация резолва)."""
    parts = token.split("/")
    if token.startswith(DATA_ZONES) or any(c in ("target", "boot") for c in parts[:-1]):
        # data-зоны: рабочие данные и сборочные артефакты (runs/, parts/, target/,
        # proofs/, а также core-rs/target/, core-rs/boot/ — gitignored, checkout
        # их не содержит, живое Windows-дерево содержит; путь не контракт).
        counters["na_datazone"] += 1
        return "na_datazone"
    for pattern, label in NA_PATTERNS:
        if pattern.match(token):
            counters["na_" + label] += 1
            return "na"
    if EXTERNAL_RE.match(token):
        counters["na_external"] += 1
        return "na_external"
    return None


def problems(root: Path) -> list[str]:
    """Гейт-вид: двусмысленности (∀) + храповик битых указателей + MissingData."""
    counters, found = scan(root)
    out = list(found)
    ratchet_path = Path(root) / RATCHET_REL
    if not ratchet_path.exists():
        out.append(
            f"нет {RATCHET_REL} (MissingData: храповик указателей отсутствует, "
            "пустой знаменатель не даёт вакуумный PASS)"
        )
        return out
    try:
        ratchet = json.loads(ratchet_path.read_text(encoding="utf-8"))
        buckets = ratchet["buckets"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        out.append(f"{RATCHET_REL}: не читается ({exc})")
        return out
    for bucket in ("broken", "exists_elsewhere"):
        stored = int(buckets.get(bucket, -1))
        if stored < 0:
            out.append(f"{RATCHET_REL}: нет бакета {bucket!r}")
            continue
        current = int(counters.get(bucket, 0))
        if current > stored:
            out.append(
                f"храповик указателей: {bucket} {current} против baseline {stored} "
                "(долг битых указателей вырос)"
            )
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Указатели документации (J-03)")
    parser.add_argument("--report", action="store_true", help="счётчики классов JSON")
    parser.add_argument("--check", action="store_true", help="гейт-вид (rc=1 при проблемах)")
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args()
    root = Path(args.root)
    counters, found = scan(root)
    if args.report or not args.check:
        print(json.dumps({"counters": dict(counters), "ambiguous": found}, ensure_ascii=False, indent=1))
    if args.check:
        gate = problems(root)
        for line in gate:
            print(line)
        print(f"проблем: {len(gate)}")
        return 1 if gate else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
