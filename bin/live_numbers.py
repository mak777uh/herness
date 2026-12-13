"""live_numbers — счётчики «N <юнит>» в доках обязаны совпадать с деревом.

Принцип 17 (marfagenez doc_numbers, прецедент checks/doc_numbers.py): документ,
цитирующий вчерашнее число, устарел, а устаревшее число выглядит как результат.
Трижды за три цикла marfagenez находил доки, отрицающие существующее; herness на
базе 4b641a3 имел то же самое: README «19 правил» при 23 в policy.json, «Все 356
утверждений» при 358 строках, «125 слабых из 357» при живом пересчёте 128 из 358,
REQUIREMENTS «30 из 30 гейтов» при 33.

Договор: упоминание «N <юнит>» в живом доке либо совпадает с деревом, либо
помечено историей («на тот момент» в том же предложении). Источник каждого
счётчика — тот же, что у audit.py/readme_numbers.py: инструмент НЕ запускает
проверок, только читает дерево.

Границы (fail-closed, никогда не пишутся --fix):
* docs/WHERE-I-STOPPED.md целиком exempt: каждая запись датирована
  «Обновление DD.MM.YYYY» — это журнал истории, а не текущее состояние;
* строки-утверждения CLAIMS.md — sealed history: проверяется только проза
  до первой строки «| C-»;
* «инструментов» — НЕ юнит: 6 инструментов комнаты против 8 субъектов политики
  (loopmod.rs) — два определения, инструмент не гадает (B7 marfagenez);
* числа больше 5000 — данные, не счётчики;
* «--fix» заменяет только ЧИСЛО: слово и склонение не трогаются.

    python bin/live_numbers.py            # сверка (rc=1 при расхождении)
    python bin/live_numbers.py --fix      # синхронизировать числа на месте
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin.claim_strength import looks_checkable  # noqa: E402

# Живые доки: текущее состояние, а не датированная история.
DOCS = ["README.md", "AGENTS.md", "NOT-CLAIMED.md", "REQUIREMENTS.md"]
# CLAIMS.md — отдельно: только проза до первой строки-утверждения.
CLAIMS = "CLAIMS.md"

MAX_ARTEFACT = 5000

# Юнит → ключ счётчика. Стемы подобраны так, чтобы не задевать похожие слова:
# «правил(а|о|ы)?» не ловит «правильных» (после корня идёт «ь»), «проб(ы|а)?» —
# не ловит «проблем», «печат(ей|и|ь)?» — не ловит «напечатал».
UNIT_PATTERN = (
    r"утверждени\w*"
    r"|правил(?:а|о|ы|е|ам|ах|ами)?\b"
    r"|эксперимент\w*"
    r"|гипотез\w*"
    r"|пререгистраци\w*"
    r"|пре-регистраци\w*"
    r"|печат(?:ей|и|ь|ями)?\b"
    r"|отказов\b"
    r"|гейт\w*"
    r"|проб(?:ы|а|ами|ам|ах)?\b"
    r"|suite['’]?\w*"
    r"|сьют\w*"
    r"|job['’]?\w*"
)
COUNT_CLAIM = re.compile(r"\b(\d{1,4})\s+(" + UNIT_PATTERN + r")", re.IGNORECASE)

UNIT_TO_KEY = [
    ("утверждени", "claims"),
    ("правил", "policy_rules"),
    ("эксперимент", "experiments"),
    ("гипотез", "hypotheses"),
    ("пре-регистраци", "prereg"),
    ("пререгистраци", "prereg"),
    ("печат", "seals"),
    ("отказов", "failures"),
    ("гейт", "gates"),
    ("проб", "probes"),
    ("suite", "manifest_python"),
    ("сьют", "manifest_python"),
    ("job", "ci_jobs"),  # job'ы CI: блок jobs: в .github/workflows/gates.yml
]

# Спец-паттерны herness: составные счётчики, которых нет в словаре юнитов.
PY_RUST = re.compile(r"(\d{1,4})\s+Python\s*\+\s*(\d{1,4})\s+Rust")
WEAK_OF = re.compile(r"(\d{1,4})\s+слабых из (\d{1,4})")

GATES_RE = re.compile(r"\(\"([^\"]+)\", gate_[a-z_]+\)")
PROBES_RE = re.compile(r"\"([^\"]+)\": \(hs\.gate_")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""


def _json(path: Path) -> dict:
    try:
        return json.loads(_read(path) or "{}")
    except json.JSONDecodeError:
        return {}


JOBS_RE = re.compile(r"^jobs:\s*$")
JOB_KEY_RE = re.compile(r"^  ([A-Za-z_][\w-]*):\s*$")


def _ci_jobs(root: Path) -> int | None:
    """Число job'ов CI: ключи блока jobs: в .github/workflows/gates.yml
    (отступ ровно 2 пробела — шаги джобы глубже). Нет файла или пустой блок —
    None: счётчик без источника — красная строка «нет источника», не молчание."""
    text = _read(root / ".github" / "workflows" / "gates.yml")
    if not text:
        return None
    count = 0
    in_jobs = False
    for line in text.splitlines():
        if JOBS_RE.match(line):
            in_jobs = True
            continue
        if not in_jobs:
            continue
        if not line.strip():
            continue
        if JOB_KEY_RE.match(line):
            count += 1
            continue
        if not line.startswith(" "):
            break
    return count if count else None


def tree_counts(root: Path) -> dict[str, int | None]:
    """Счётчики дерева; источники те же, что у audit.py (одни регэкспы — один смысл)."""
    root = Path(root)
    claims_text = _read(root / CLAIMS)
    hs_text = _read(root / "bin" / "hs.py")
    probe_text = _read(root / "bin" / "gate_probe.py")
    manifest = _json(root / "tests" / "test-manifest.json")
    policy = _json(root / "lab" / "tools" / "policy.json")
    registry = _json(root / "lab" / "registry.json")
    return {
        "claims": len(re.findall(r"\| (C-\d{4}) \|", claims_text)),
        "policy_rules": len(policy.get("rules") or []),
        "experiments": len(registry.get("experiments") or []),
        "hypotheses": len((registry.get("program") or {}).get("next_hypotheses") or []),
        "prereg": len(list((root / "lab" / "prereg").glob("*.json"))),
        "seals": len([p for p in root.rglob("*.sha256") if "parts" not in p.parts]),
        "failures": len(list((root / "lab" / "failures").glob("F-*.md"))),
        "gates": len(set(GATES_RE.findall(hs_text))),
        "probes": len(PROBES_RE.findall(probe_text)),
        "manifest_python": len(manifest.get("python") or []),
        "manifest_rust": len(manifest.get("rust") or []),
        "ci_jobs": _ci_jobs(root),
    }


def claims_audit_counts(root: Path) -> tuple[int, int]:
    """Живой пересчёт claims_audit: строки и слабые ожидания (без запуска проверок)."""
    rows = 0
    weak = 0
    for line in _read(Path(root) / CLAIMS).splitlines():
        if not line.startswith("| C-"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 7:
            continue
        rows += 1
        if not looks_checkable(cells[6].strip("`")):
            weak += 1
    return rows, weak


def _unit_key(unit_word: str) -> str | None:
    low = unit_word.lower()
    for stem, key in UNIT_TO_KEY:
        if low.startswith(stem):
            return key
    return None


def _is_historical(text: str, start: int, end: int) -> bool:
    """Маркер «на тот момент» обязан стоять в ТОМ ЖЕ предложении, что и число.

    Широкое окно когда-то оправдало устаревшее число, стоявшее рядом с
    историческим предложением (поймано selftest'ом marfagenez B7).
    """
    separators = re.compile(r"[.!?\n]")
    bstart = 0
    for m in separators.finditer(text, 0, start):
        i = m.start()
        if (m.group(0) == "." and 0 < i + 1 < len(text)
                and text[i - 1].isdigit() and text[i + 1].isdigit()):
            continue  # десятичная точка, не конец предложения
        bstart = m.end()
    bend = len(text)
    for m in separators.finditer(text, end):
        i = m.start()
        if (m.group(0) == "." and 0 < i + 1 < len(text)
                and text[i - 1].isdigit() and text[i + 1].isdigit()):
            continue
        bend = m.end()
        break
    sentence = text[bstart:bend].lower()
    return "на тот момент" in sentence


def _doc_windows(root: Path) -> list[tuple[str, str, str]]:
    """Живые окна: DOCS целиком (tail — пустая строка); CLAIMS — проза до первой
    строки-утверждения, строки-утверждения (sealed history) уходят в tail и
    никогда не проверяются и не пишутся."""
    root = Path(root)
    windows = []
    for rel in DOCS:
        path = root / rel
        if path.exists():
            text = _read(path)
            windows.append((rel, text, ""))
    claims_path = root / CLAIMS
    if claims_path.exists():
        lines = _read(claims_path).splitlines(keepends=True)
        cut = next((i for i, line in enumerate(lines) if line.startswith("| C-")),
                   len(lines))
        windows.append((CLAIMS, "".join(lines[:cut]), "".join(lines[cut:])))
    return windows


def _doc_texts(root: Path) -> list[tuple[str, str]]:
    return [(rel, text) for rel, text, _tail in _doc_windows(root)]


def collect_problems(root: Path) -> list[str]:
    """Красный список: каждый дрейф — строка с документом, числом и фактом дерева."""
    root = Path(root)
    counts = tree_counts(root)
    audit_rows, audit_weak = claims_audit_counts(root)
    problems: list[str] = []
    for rel, text in _doc_texts(root):
        for m in COUNT_CLAIM.finditer(text):
            num = int(m.group(1))
            if num > MAX_ARTEFACT:
                continue
            key = _unit_key(m.group(2))
            if key is None:
                continue
            real = counts.get(key)
            if real is None:
                problems.append(f"{rel}: нет источника счётчика «{key}» (fail-closed)")
                continue
            if num != real and not _is_historical(text, m.start(), m.end()):
                line = text.count("\n", 0, m.start()) + 1
                problems.append(
                    f"{rel}:{line}: {num} {m.group(2)} — в дереве {real} ({key})"
                )
        for m in PY_RUST.finditer(text):
            py, rust = int(m.group(1)), int(m.group(2))
            if (py, rust) != (counts["manifest_python"], counts["manifest_rust"]) \
                    and not _is_historical(text, m.start(), m.end()):
                line = text.count("\n", 0, m.start()) + 1
                problems.append(
                    f"{rel}:{line}: {py} Python + {rust} Rust — в дереве "
                    f"{counts['manifest_python']} Python + {counts['manifest_rust']} Rust (manifest)"
                )
        for m in WEAK_OF.finditer(text):
            weak, rows = int(m.group(1)), int(m.group(2))
            if (weak, rows) != (audit_weak, audit_rows) \
                    and not _is_historical(text, m.start(), m.end()):
                line = text.count("\n", 0, m.start()) + 1
                problems.append(
                    f"{rel}:{line}: {weak} слабых из {rows} — живой пересчёт "
                    f"{audit_weak} слабых из {audit_rows} (claims_audit)"
                )
    return problems


def fix_numbers(root: Path) -> list[str]:
    """Синхронизировать числа на месте. Заменяется ТОЛЬКО число.

    Возвращается список изменений «документ: было → стало». Исторические
    помеченные числа, неоднозначные юниты и формулировки не пишутся никогда;
    строки-утверждения CLAIMS (sealed history) не пишутся: правится только то же
    окно, что проверяет collect_problems (DOCS целиком, проза CLAIMS до таблицы).
    """
    root = Path(root)
    counts = tree_counts(root)
    audit_rows, audit_weak = claims_audit_counts(root)
    changed: list[str] = []

    for rel, text, tail in _doc_windows(root):
        path = root / rel
        original = text

        def sub_count(m: re.Match) -> str:
            num = int(m.group(1))
            key = _unit_key(m.group(2))
            if key is None or num > MAX_ARTEFACT:
                return m.group(0)
            real = counts.get(key)
            if real is None or num == real or _is_historical(text, m.start(), m.end()):
                return m.group(0)
            changed.append(f"{rel}: {num} {m.group(2)} -> {real}")
            return m.group(0).replace(m.group(1), str(real), 1)

        text = COUNT_CLAIM.sub(sub_count, text)

        def sub_pyrust(m: re.Match) -> str:
            if (int(m.group(1)), int(m.group(2))) == \
                    (counts["manifest_python"], counts["manifest_rust"]) \
                    or _is_historical(text, m.start(), m.end()):
                return m.group(0)
            changed.append(f"{rel}: {m.group(1)} Python + {m.group(2)} Rust -> "
                           f"{counts['manifest_python']} Python + {counts['manifest_rust']} Rust")
            return (f"{counts['manifest_python']} Python + {counts['manifest_rust']} Rust")

        text = PY_RUST.sub(sub_pyrust, text)

        def sub_weak(m: re.Match) -> str:
            if (int(m.group(1)), int(m.group(2))) == (audit_weak, audit_rows) \
                    or _is_historical(text, m.start(), m.end()):
                return m.group(0)
            changed.append(f"{rel}: {m.group(1)} слабых из {m.group(2)} -> "
                           f"{audit_weak} слабых из {audit_rows}")
            return f"{audit_weak} слабых из {audit_rows}"

        text = WEAK_OF.sub(sub_weak, text)

        if text != original:
            path.write_text(text + tail, encoding="utf-8", newline="")
    return changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="живые числа доков против дерева")
    parser.add_argument("--fix", action="store_true", help="заменить числа на месте")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])

    counts = tree_counts(ROOT)
    rows, weak = claims_audit_counts(ROOT)
    print("дерево: " + ", ".join(f"{k} {v}" for k, v in counts.items())
          + f", claims_audit {weak} слабых из {rows}")

    if args.fix:
        changed = fix_numbers(ROOT)
        for item in changed:
            print("исправлено: " + item)
        print(f"исправлений: {len(changed)}")
        return 0

    problems = collect_problems(ROOT)
    for problem in problems:
        print("РАСХОЖДЕНИЕ: " + problem)
    print(f"проблем: {len(problems)}")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
