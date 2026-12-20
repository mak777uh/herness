"""Указатели в документации: backtick-пути, ячейки таблиц, конвенция от корня (J-03).

Храповик v2 (POINTER-RATCHET-SET-R1, E-0172, внешний аудит 13.12.2026 И-1,
независимо подтверждён инцидентами мостов 3370/3372/3374): baseline — МНОЖЕСТВО
пар (файл, токен), а не счётчик. Счётчик слеп к подмене долга: старый долг убрали,
новый добавили — число не меняется, гейт молчит. Резолв — по tracked-индексу
(git ls-files), а не Path.exists() по живому дереву: живое дерево маскирует
битые указатели gitignored-каталогами (токен bin/__pycache__ в прозе C-0369
резолвился на живом дереве и красил свежий worktree «168 против 167» при
«проблем: 0» на живом) и скрывает case-несовпадения. Tracked-резолв
кейс-чувствителен как Linux CI: вердикт платформо-независим и зависит только от
закоммиченного содержимого.

Семантика прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: N/A.

Что проверяется:
  * backtick-токены вида `a/b/c.ext` (строгий тест «указателя»): резолв от корня —
    норма; резолв только от документа, или от корня и от документа в РАЗНЫЕ цели —
    S_PATH_AMBIGUOUS, красит всегда (∀, вне храповика);
  * ячейки таблиц без backticks — только если токен резолвится (rr или dr):
    та же двусмысленность красит; неразрешимые bare-токены считаются прозой;
  * каталоги (токен с хвостовым `/`): проверяется резолв от корня (конвенция);
  * битые указатели (не резолвятся ни от корня, ни от документа) — храповик
    research/pointer-ratchet.json (schema pointer-ratchet-v2, МНОЖЕСТВО пар):
    пара (файл, токен) вне baseline-множества красит поимённо; долг может
    убывать — чинить историю не запрещено;
  * резолв — tracked-индекс при живом .git; ошибка git ls-files — fail-closed
    (красная строка, не вакуумный PASS); корень без .git — честная пометка
    «резолв по живому дереву» (среда копии/мини-дерева), не молчание;
  * нет или бит research/pointer-ratchet.json — MissingData, rc=1 (не вакуумный
    PASS): пустой/отсутствующий знаменатель не имеет права быть успехом (J-02);
  * schema pointer-ratchet-v1 (счётчик без множества) — красит: заморозить
    baseline заново (--freeze).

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
(включая case-несовпадения, видимые Linux CI) и не даёт ему расти, но не
утверждает, что весь он чинится. Tracked-резолв требует git: живое дерево и
CI-checkout его содержат; корень без .git (мини-дерево негативного теста,
disposable-копия) получает честную пометку, а не безмолвный walk-вердикт.
"""

from __future__ import annotations

import argparse
import json
import os
import posixpath
import re
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

RATCHET_REL = "research/pointer-ratchet.json"
RATCHET_SCHEMA = "pointer-ratchet-v2"
DATA_ZONES = ("runs/", "parts/", "target/", "proofs/")
SCOPE_EXCLUDE = ("docs/research/external/", "cross-audit/", "parts/",
                 "docs/incoming/", "skills/")
# raw-капчуры evidence (lab/tasks/<ID>-evidence/raw/...) — байт-в-байт копии
# чужих деревьев, как docs/research/external/: их указатели — не наши контракты.
SCOPE_EXCLUDE_RE = re.compile(r"^lab/tasks/[^/]+-evidence/raw/")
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


class MissingTrackedIndex(Exception):
    """git ls-files не дал tracked-индекс — резолв невозможен (fail-closed, J-02)."""


def _walk(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            p = Path(dirpath) / name
            if p.suffix.lower() in POINTER_EXTS and p.stat().st_size < 1_000_000:
                yield p


def _dirs_of(files) -> set:
    dirs: set = set()
    for rel in files:
        parts = rel.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            dirs.add("/".join(parts[:i]) + "/")
    return dirs


def _index_from(files) -> tuple:
    files = list(files)  # генератор итерируется один раз — материализуем до трёх проходов
    index = set(files)
    by_base: dict = {}
    for rel in files:
        # parts/ — вендоренные субпроекты (D-104). VecDHT исторически tracked и его
        # basename уже входит в baseline-долг; новые flowguard/lexspec/nomos не должны
        # делать старые ссылки herness docs «exists_elsewhere» — это чужая поверхность,
        # а не корневое пространство имён. Точный путь `parts/...` резолвится через index.
        if rel.startswith(("parts/flowguard-spec/", "parts/lexspec/", "parts/nomos/")):
            continue
        by_base.setdefault(rel.rsplit("/", 1)[-1], []).append(rel)
    return index, by_base, _dirs_of(files)


def _walk_index(root: Path):
    """Индекс живого дерева (fallback для корней без .git): файлы + каталоги."""
    return _index_from(
        p.relative_to(root).as_posix() for p in _walk(root))


def _git_index(root: Path):
    """Tracked-индекс: ровно то, что видит CI (кейс-чувствительно, без untracked)."""
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z"],
            capture_output=True, text=False,
        )
    except FileNotFoundError:
        raise MissingTrackedIndex("git не найден в PATH (tracked-резолв невозможен)")
    if proc.returncode != 0:
        raise MissingTrackedIndex(
            proc.stderr.decode("utf-8", errors="replace").strip()[:200]
        )
    return _index_from(
        f.decode("utf-8", errors="replace") for f in proc.stdout.split(b"\0") if f)


def _resolve_index(root: Path):
    """(index, by_base, dirs, источник) — tracked при .git, иначе walk-fallback."""
    root = Path(root)
    if (root / ".git").exists():
        index, by_base, dirs = _git_index(root)
        return index, by_base, dirs, "tracked"
    index, by_base, dirs = _walk_index(root)
    return index, by_base, dirs, "walk"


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


def _classify(token: str, doc_rel: str, index: set, by_base: dict, dirs: set,
              counters: Counter) -> tuple:
    """Класс одного указателя по индексу (без обращения к живому дереву):
    ('ok' | 'ambiguous' | 'broken_elsewhere' | 'broken', ключ пары | None)."""
    doc_dir = posixpath.dirname(doc_rel)
    if token.endswith("/"):
        # Каталог: конвенция — от корня; только документный резолв красит.
        rr = token in dirs
        if doc_dir:
            dr_dir = posixpath.normpath(posixpath.join(doc_dir, token)) + "/"
        else:
            dr_dir = token
        dr = dr_dir in dirs
        if rr and dr and token != dr_dir:
            counters["ambiguous"] += 1
            return "ambiguous", None
        if rr:
            counters["ok_rootrel"] += 1
            return "ok", None
        if dr:
            counters["ambiguous"] += 1
            return "ambiguous", None
        counters["broken"] += 1
        return "broken", (doc_rel, token)
    rr = token in index
    if doc_dir:
        dr_rel = posixpath.normpath(posixpath.join(doc_dir, token))
    else:
        dr_rel = token
    dr = dr_rel in index
    if rr and dr and token != dr_rel:
        counters["ambiguous"] += 1
        return "ambiguous", None
    if rr:
        counters["ok_rootrel"] += 1
        return "ok", None
    if dr:
        counters["ambiguous"] += 1
        return "ambiguous", None
    base = token.rsplit("/", 1)[-1]
    if by_base.get(base):
        counters["exists_elsewhere"] += 1
        return "broken_elsewhere", (doc_rel, token)
    counters["broken"] += 1
    return "broken", (doc_rel, token)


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


def _scan_full(root: Path, tracked=None):
    """Счётчики по классам + S_PATH_AMBIGUOUS-проблемы + множества долга.

    tracked: (index, by_base, dirs) — внедрённый индекс (suite/мини-деревья);
    None — резолв по среде корня (tracked при .git, иначе walk с пометкой).
    """
    root = Path(root).resolve()
    if tracked is not None:
        index, by_base, dirs = tracked
        source = "injected"
    else:
        index, by_base, dirs, source = _resolve_index(root)
    counters: Counter = Counter()
    counters["index_source"] += {"tracked": 0, "walk": 0, "injected": 0}[source]
    found: list[str] = []
    debt = {"broken": set(), "exists_elsewhere": set()}
    top = {e.name for e in root.iterdir()}
    for path in _walk(root):
        if path.suffix.lower() != ".md":
            continue
        rel = path.relative_to(root).as_posix()
        if rel.startswith(SCOPE_EXCLUDE) or SCOPE_EXCLUDE_RE.match(rel):
            counters["scope_excluded"] += 1
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        doc_rel = rel
        tokens = list(BACKTICK_RE.finditer(text))
        checked_cells = False

        def _record(result: str, pair) -> None:
            if pair is not None:
                key = "broken" if result == "broken" else "exists_elsewhere"
                debt[key].add(pair)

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
                result, pair = _classify(token, doc_rel, index, by_base, dirs, counters)
                _record(result, pair)
                if result == "ambiguous":
                    found.append(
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
            result, pair = _classify(token, doc_rel, index, by_base, dirs, counters)
            _record(result, pair)
            if result == "ambiguous":
                found.append(
                    f"{rel}: S_PATH_AMBIGUOUS -> `{token}` "
                    "(резолвится не от корня; конвенция репозитория — от корня)"
                )
        if checked_cells:
            counters["md_with_tables"] += 1
    return counters, found, debt, source


def scan(root: Path, tracked=None):
    """Счётчики по классам + список проблем (S_PATH_AMBIGUOUS, вне храповика)."""
    counters, found, _debt, _source = _scan_full(root, tracked)
    return counters, found


def _baseline_sets(ratchet: dict) -> dict:
    sets = {}
    for bucket in ("broken", "exists_elsewhere"):
        entries = ratchet.get(bucket)
        if not isinstance(entries, list) or not all(
            isinstance(e, list) and len(e) == 2 for e in entries
        ):
            raise ValueError(f"нет списка пар {bucket!r} (schema {RATCHET_SCHEMA})")
        sets[bucket] = {(str(f), str(t)) for f, t in entries}
    return sets


def problems(root: Path, tracked=None) -> list[str]:
    """Гейт-вид: двусмысленности (∀) + храповик-множество + MissingData."""
    try:
        _counters, found, debt, source = _scan_full(root, tracked)
    except MissingTrackedIndex as exc:
        return [
            "tracked-резолв невозможен: git ls-files вернул ошибку "
            f"(fail-closed, J-02 — вердикт по живому дереву не выдаётся): {exc}"
        ]
    out = list(found)
    if source == "walk":
        out.append(
            "храповик указателей: резолв по живому дереву — нет .git "
            "(tracked-индекс недоступен; CI-checkout и живое дерево репозитория "
            "содержат .git, disposable-копия/мини-дерево — честная пометка среды)"
        )
    ratchet_path = Path(root) / RATCHET_REL
    if not ratchet_path.exists():
        out.append(
            f"нет {RATCHET_REL} (MissingData: храповик указателей отсутствует, "
            "пустой знаменатель не даёт вакуумный PASS)"
        )
        return out
    try:
        ratchet = json.loads(ratchet_path.read_text(encoding="utf-8"))
        schema = ratchet.get("schema", "")
        if schema != RATCHET_SCHEMA:
            out.append(
                f"{RATCHET_REL}: schema {schema!r} != {RATCHET_SCHEMA!r} — "
                "baseline-множества нет (v1-счётчик слеп к подмене долга, И-1 "
                "аудита 13.12.2026); заморозить заново: python3 bin/pointers.py --freeze"
            )
            return out
        baseline = _baseline_sets(ratchet)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        out.append(f"{RATCHET_REL}: не читается ({exc})")
        return out
    for bucket in ("broken", "exists_elsewhere"):
        new = sorted(debt[bucket] - baseline[bucket])
        for doc_rel, token in new:
            out.append(
                f"новый {bucket}-указатель: {doc_rel} -> `{token}` "
                "(нет в baseline-множестве храповика)"
            )
        if new:
            out.append(
                f"храповик указателей: новых {bucket} {len(new)} "
                f"(baseline {len(baseline[bucket])}, долг вырос)"
            )
    return out


def freeze(root: Path) -> int:
    """Заморозить текущие множества долга как baseline v2 (sorted, детерминизм)."""
    counters, found, debt, source = _scan_full(root)
    if source != "tracked":
        print("ABORT: freeze требует tracked-резолва (живое дерево с .git)")
        return 1
    if found:
        print(f"ABORT: S_PATH_AMBIGUOUS на дереве ({len(found)}) — чинить до freeze")
        return 1
    try:
        head = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True, text=True,
        )
    except FileNotFoundError:
        print("ABORT: git не найден в PATH (fail-closed)")
        return 1
    if head.returncode != 0:
        print("ABORT: git rev-parse HEAD не удался (fail-closed)")
        return 1
    baseline_head = head.stdout.strip()
    payload = {
        "schema": RATCHET_SCHEMA,
        "updated": date.today().isoformat(),
        "experiment": "E-0172 POINTER-RATCHET-SET-R1",
        "baseline_head": baseline_head,
        "note": (
            "Храповик v2 (И-1 аудита 13.12.2026, подтверждён инцидентами "
            "3370/3372/3374): baseline — МНОЖЕСТВО пар (файл, токен), долг имеет "
            "право только убывать; новая пара вне множества красит поимённо "
            "(подмену старого долга новым счётчик не ловил). Резолв — tracked"
            "-индекс (git ls-files): кейс-чувствителен как Linux CI, не зависит "
            "от gitignored-каталогов живого дерева (bin/__pycache__ прятал токен "
            "прозы C-0369). Case-несовпадения (docs/cycle.md vs CYCLE.md) видны "
            "Linux CI и заморожены здесь честно, как долг. Чинить историю не "
            "запрещено: убывание baseline — нормальный ход среза."
        ),
        "broken": sorted(list(pair) for pair in debt["broken"]),
        "exists_elsewhere": sorted(list(pair) for pair in debt["exists_elsewhere"]),
    }
    ratchet_path = Path(root) / RATCHET_REL
    ratchet_path.parent.mkdir(parents=True, exist_ok=True)
    ratchet_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
    print(
        f"freeze: broken {len(payload['broken'])}, "
        f"exists_elsewhere {len(payload['exists_elsewhere'])}, "
        f"baseline_head {baseline_head[:7]}"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Указатели документации (J-03, храповик v2)")
    parser.add_argument("--report", action="store_true", help="счётчики классов JSON")
    parser.add_argument("--check", action="store_true", help="гейт-вид (rc=1 при проблемах)")
    parser.add_argument("--freeze", action="store_true",
                        help="заморозить baseline-множество (tracked-резолв)")
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args()
    root = Path(args.root)
    if args.freeze:
        return freeze(root)
    if args.check:
        gate = problems(root)
        for line in gate:
            print(line)
        print(f"проблем: {len(gate)}")
        return 1 if gate else 0
    counters, found, debt, source = _scan_full(root)
    report = {
        "index_source": source,
        "counters": dict(counters),
        "ambiguous": found,
        "debt": {k: len(v) for k, v in debt.items()},
    }
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
