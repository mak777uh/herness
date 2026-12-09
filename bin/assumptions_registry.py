"""Прибор реестра допущений E-0153 ASSUMPTIONS-REGISTRY-R1 (№78, S, P0, блок М, волна 0).

Каждая строка-утверждение CLAIMS.md обязана ссылаться на >= 1 допущение
реестра lab/assumptions.jsonl ИЛИ быть помечена assumption-free — иначе RED.
Ссылки живут в карте lab/assumptions-map.json (стиль E-0134 observability-map:
машино-разрешаемые, прибор не верит тексту карты, обе стороны). Допущения НЕ
доказываются и НЕ закрываются этим прибором: реестр — витрина NOT-CLAIMED
(паттерн seL4), каждая запись объявляет, чем частично проверяется и что рушится
при её ложности. docs/ASSUMPTIONS.md ГЕНЕРИРУЕТСЯ прибором (--docs) и
сверяется байт-в-байт (--check): ручная правка = дрейф RED.

Область прибора (J-01/ADR-0063): domain: claims+registry; quantifier: ∀;
empty: FAIL (пустой реестр — провал, не N/A). Fail-closed: нет реестра/карты
при живом корпусе — красный; нет корпуса (CLAIMS.md) — rc=2 «N/A, не зелёный»
с причиной, не тихий зелёный. N/A ≠ PASS.

Правило карты (опора, не предмет) R-A1..R-A6 опубликовано в prereg E-0153 и
docs/ASSUMPTIONS.md; семантика карты — заявленная автором зависимость,
прибор проверяет ПОЛНОТУ (обе стороны) и РАЗРЕШИМОСТЬ (ссылки существуют).

--check [--root PATH]: реестр валиден (4 поля непустые, id A-NNNN уникальны),
карта валидна (schema 1, нет claim в обеих секциях, все A-ссылки существуют),
корпус покрыт ровно один раз (обе стороны), docs == регенерация.
--docs [--root PATH]: перезаписывает docs/ASSUMPTIONS.md — единственная
пишущая команда прибора.
--self-test: 10 кейсов на tmp-песочнице (1 положительный с повтором
байт-в-байт + 9 мутантов), rc=0 только при 10/10.

Прибор ничего не скачивает и не пишет в дерево вне --docs.
Запуск: python3 bin/assumptions_registry.py --check (чистый Python).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_REL = Path("lab/assumptions.jsonl")
MAP_REL = Path("lab/assumptions-map.json")
CLAIMS_REL = Path("CLAIMS.md")
DOCS_REL = Path("docs/ASSUMPTIONS.md")
FIELDS = ("id", "assumption", "verified_by", "breaks")
ID_RE = re.compile(r"^(?:A|C)-\d{4}$")


def load_registry(root: Path) -> tuple[list[dict], list[str]]:
    """Реестр допущений: (записи, проблемы). Пустой файл — FAIL, не N/A."""
    path = root / REGISTRY_REL
    problems: list[str] = []
    if not path.is_file():
        return [], [f"нет реестра {REGISTRY_REL} (fail-closed, не N/A)"]
    text = path.read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return [], [f"реестр {REGISTRY_REL} пуст: FAIL (empty: FAIL, не N/A)"]
    rows: list[dict] = []
    seen: set[str] = set()
    for num, line in enumerate(lines, 1):
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            problems.append(f"реестр строка {num}: битая JSON ({exc})")
            continue
        if not isinstance(row, dict):
            problems.append(f"реестр строка {num}: не JSON-объект")
            continue
        missing = [f for f in FIELDS if not isinstance(row.get(f), str) or not row[f].strip()]
        if missing:
            problems.append(f"реестр строка {num}: пустые/нечисловые поля: {', '.join(missing)}")
            continue
        aid = row["id"]
        if not ID_RE.match(aid):
            problems.append(f"реестр строка {num}: id «{aid}» не формата A-NNNN")
            continue
        if aid in seen:
            problems.append(f"реестр строка {num}: дубль id {aid}")
            continue
        seen.add(aid)
        rows.append(row)
    return rows, problems


def load_map(root: Path) -> tuple[dict[str, list[str]], list[str], list[str]]:
    """Карта: (mapped, free, проблемы)."""
    path = root / MAP_REL
    problems: list[str] = []
    empty: dict[str, list[str]] = {}, []
    if not path.is_file():
        return {}, [], [f"нет карты {MAP_REL} (fail-closed, не N/A)"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {}, [], [f"карта {MAP_REL}: битая JSON ({exc})"]
    if not isinstance(data, dict) or data.get("schema") != 1:
        return {}, [], [f"карта {MAP_REL}: schema 1 обязательна"]
    mapped = data.get("mapped")
    free = data.get("assumption_free")
    if not isinstance(mapped, dict) or not isinstance(free, list):
        return {}, [], [f"карта {MAP_REL}: секции mapped (объект) и assumption_free (список) обязательны"]
    seen_free: set[str] = set()
    for cid in free:
        if not isinstance(cid, str) or not ID_RE.match(cid):
            problems.append(f"карта assumption_free: id «{cid}» не формата C-NNNN")
            continue
        if cid in seen_free:
            problems.append(f"карта assumption_free: дубль {cid}")
            continue
        seen_free.add(cid)
    for cid, alist in mapped.items():
        if not isinstance(cid, str) or not ID_RE.match(cid):
            problems.append(f"карта mapped: id «{cid}» не формата C-NNNN")
            continue
        if not isinstance(alist, list) or not alist:
            problems.append(f"карта mapped: {cid} — пустой список допущений")
            continue
        for aid in alist:
            if not isinstance(aid, str) or not ID_RE.match(aid):
                problems.append(f"карта mapped: {cid} — id «{aid}» не формата A-NNNN")
    both = sorted(set(mapped) & seen_free)
    for cid in both:
        problems.append(f"карта: {cid} в ОБОИХ секциях (mapped и assumption_free)")
    return dict(mapped), sorted(seen_free), problems


def load_claims(root: Path) -> set[str] | None:
    """Живой корпус строк-утверждений: id из строк таблицы «| C-… |»."""
    path = root / CLAIMS_REL
    if not path.is_file():
        return None
    ids: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| C-"):
            continue
        cid = line.strip().strip("|").split("|")[0].strip()
        if ID_RE.match(cid):
            ids.add(cid)
    return ids


def generate_docs(registry: list[dict], mapped: dict[str, list[str]],
                  free: list[str], claims: set[str]) -> str:
    """Детерминированный текст docs/ASSUMPTIONS.md (без дат и живых чисел среды)."""
    refs = sum(len(alist) for alist in mapped.values())
    per: dict[str, list[str]] = {row["id"]: [] for row in registry}
    for cid, alist in mapped.items():
        for aid in alist:
            per.setdefault(aid, []).append(cid)
    out: list[str] = []
    out.append("# ASSUMPTIONS — реестр допущений (генерируется прибором)")
    out.append("")
    out.append("Файл генерируется: `python3 bin/assumptions_registry.py --docs`.")
    out.append("Ручная правка красит `--check` (дрейф RED). Реестр `lab/assumptions.jsonl` —")
    out.append("append-only; карта `lab/assumptions-map.json` — данные, обновляются в том же")
    out.append("срезе, что и строки CLAIMS.md.")
    out.append("")
    out.append("Граница (честная):")
    out.append("")
    out.append("- assumption-free = строка-утверждение не опирается ни на одно допущение")
    out.append("  реестра; это заявленная автором зависимость по правилу опоры-не-предмета")
    out.append("  R-A1..R-A6 (prereg E-0153), а не доказательство отсутствия зависимостей.")
    out.append("- Полнота и разрешимость карты проверяет прибор (обе стороны); семантика —")
    out.append("  предмет аудита, прибор семантику НЕ выводит.")
    out.append("- Инструментальные допущения (Lean-тулчейн, CPython, cargo, git) ВНЕ сида:")
    out.append("  реестр append-only, будущие записи добавляют срезы-владельцы.")
    out.append("- Допущения НЕ доказываются этим срезом: A-0003 закрывают Verus/Kani")
    out.append("  (отложенный лейн verus-z3, lab/deferred.jsonl), A-0002 уточняет №80,")
    out.append("  A-0006 нужна №75 ДО его prereg.")
    out.append("- N/A не PASS: отсутствие корпуса — rc=2 «N/A, не зелёный» с причиной.")
    out.append("")
    out.append("| id | допущение | чем проверяется | что рушится при ложности | строк | claims |")
    out.append("|---|---|---|---|---|---|")
    for row in sorted(registry, key=lambda r: r["id"]):
        cids = sorted(per.get(row["id"], []))
        out.append(f"| {row['id']} | {row['assumption']} | {row['verified_by']} | "
                   f"{row['breaks']} | {len(cids)} | {', '.join(cids) if cids else '—'} |")
    out.append("")
    out.append(f"Счётчики: допущений {len(registry)}; строк корпуса {len(claims)}; "
               f"mapped {len(mapped)}; assumption-free {len(free)}; ссылок {refs}.")
    out.append("")
    return "\n".join(out)


def check(root: Path) -> tuple[int, str]:
    """Полный прогон: реестр + карта + корпус (обе стороны) + docs-сверка."""
    claims = load_claims(root)
    if claims is None:
        return 2, (f"нет корпуса {CLAIMS_REL}: проверка не состоялась\n"
                  f"Вердикт: N/A, не зелёный (rc=2): нет корпуса утверждений\n")
    registry, problems = load_registry(root)
    mapped, free, map_problems = load_map(root)
    problems += map_problems
    known = {row["id"] for row in registry}
    for cid, alist in mapped.items():
        for aid in alist:
            if isinstance(aid, str) and ID_RE.match(aid) and aid not in known:
                problems.append(f"карта: {cid} ссылается на неизвестное допущение {aid}")
    covered = set(mapped) | set(free)
    for cid in sorted(claims - covered):
        problems.append(f"строка {cid} без записи в карте (ни mapped, ни assumption-free) — RED")
    for cid in sorted(covered - claims):
        problems.append(f"карта содержит {cid}, которого нет в корпусе (чужой id) — RED")
    docs_path = root / DOCS_REL
    docs_state = "нет"
    if docs_path.is_file():
        expected = generate_docs(registry, mapped, free, claims)
        actual = docs_path.read_text(encoding="utf-8")
        if actual != expected:
            problems.append(f"{DOCS_REL} дрейф: файл не равен регенерации (сверка байт-в-байт)")
            docs_state = "ДРЕЙФ"
        else:
            docs_state = "сверка ок"
    else:
        problems.append(f"нет {DOCS_REL} (генерируется --docs; отсутствие — RED, не N/A)")
        docs_state = "нет"
    refs = sum(len(alist) for alist in mapped.values())
    summary = (f"допущений: {len(registry)}; строк: {len(claims)}; "
               f"mapped: {len(mapped)}; assumption-free: {len(free)}; "
               f"ссылок: {refs}; docs: {docs_state}")
    if problems:
        text = "\n".join(f"[RED] {p}" for p in problems)
        text += f"\n{summary}\nВердикт: ОТКАЗ (rc=1): проблем {len(problems)}\n"
        return 1, text
    return 0, f"{summary}\nВердикт: PASS (реестр под контрактом; границы — docs/ASSUMPTIONS.md)\n"


def docs(root: Path) -> tuple[int, str]:
    """Регенерация docs/ASSUMPTIONS.md — единственная пишущая команда."""
    claims = load_claims(root)
    if claims is None:
        return 2, f"нет корпуса {CLAIMS_REL}\nВердикт: N/A, не зелёный (rc=2)\n"
    registry, problems = load_registry(root)
    mapped, free, map_problems = load_map(root)
    problems += map_problems
    known = {row["id"] for row in registry}
    for cid, alist in mapped.items():
        for aid in alist:
            if isinstance(aid, str) and aid not in known:
                problems.append(f"карта: {cid} ссылается на неизвестное допущение {aid}")
    covered = set(mapped) | set(free)
    problems += [f"строка {cid} без записи в карте" for cid in sorted(claims - covered)]
    problems += [f"карта содержит {cid}, которого нет в корпусе" for cid in sorted(covered - claims)]
    if problems:
        return 1, "\n".join(f"[RED] {p}" for p in problems) + f"\nВердикт: ОТКАЗ (rc=1)\n"
    text = generate_docs(registry, mapped, free, claims)
    docs_path = root / DOCS_REL
    docs_path.parent.mkdir(parents=True, exist_ok=True)
    docs_path.write_text(text, encoding="utf-8")
    return 0, (f"{DOCS_REL} перезаписан ({len(text.splitlines())} строк)\n"
               f"Вердикт: PASS (docs регенерирован)\n")


def _sandbox(base: Path, corrupt: str | None = None) -> Path:
    """Мини-дерево для self-test: 5 строк корпуса, 2 допущения, карта, docs."""
    root = base / ("green" if corrupt is None else corrupt)
    (root / "lab").mkdir(parents=True, exist_ok=True)
    (root / "docs").mkdir(parents=True, exist_ok=True)
    rows = []
    for cid, kind in (("C-0001", "test"), ("C-0002", "measurement"), ("C-0003", "test"),
                      ("C-0004", "observation"), ("C-0005", "test")):
        rows.append(f"| {cid} | мини-утверждение {cid} | {kind} | `python bin/check_artifacts.py {cid}` |"
                    f" research/outputs/a.txt | 09.12.2026 | `ok` |")
    if corrupt == "no-claims":
        pass  # кейс N/A проверяет suite, не self-test
    else:
        (root / CLAIMS_REL).write_text("# мини\n\n" + "\n".join(rows) + "\n", encoding="utf-8")
    entries = [
        {"id": "A-0001", "assumption": "мини-допущение один", "verified_by": "мини-проверка", "breaks": "мини-руины"},
        {"id": "A-0002", "assumption": "мини-допущение два", "verified_by": "мини-проверка", "breaks": "мини-руины"},
    ]
    if corrupt == "empty-field":
        entries[1] = {"id": "A-0002", "assumption": " ", "verified_by": "мини", "breaks": "мини"}
    if corrupt == "dup-id":
        entries.append(dict(entries[0]))
    if corrupt == "broken-json":
        (root / REGISTRY_REL).write_text(
            json.dumps(entries[0], ensure_ascii=False) + "\n{битая строка\n", encoding="utf-8")
    elif corrupt == "empty-registry":
        (root / REGISTRY_REL).write_text("\n", encoding="utf-8")
    else:
        (root / REGISTRY_REL).write_text(
            "\n".join(json.dumps(e, ensure_ascii=False) for e in entries) + "\n", encoding="utf-8")
    mapped = {"C-0001": ["A-0001"], "C-0002": ["A-0002", "A-0001"], "C-0003": ["A-0002"]}
    free = ["C-0004", "C-0005"]
    if corrupt == "claim-missing":
        free = ["C-0004"]
    if corrupt == "stranger-id":
        free = free + ["C-9999"]
    if corrupt == "unknown-assumption":
        mapped["C-0001"] = ["A-9999"]
    if corrupt == "both-sections":
        mapped["C-0004"] = ["A-0001"]
    (root / MAP_REL).write_text(json.dumps(
        {"schema": 1, "mapped": mapped, "assumption_free": free}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    registry = [{"id": e["id"], "assumption": e["assumption"], "verified_by": e["verified_by"],
                 "breaks": e["breaks"]} for e in entries if corrupt not in ("broken-json", "empty-registry")]
    text = generate_docs(registry, mapped, free, {f"C-000{i}" for i in range(1, 6)})
    if corrupt == "docs-drift":
        text = text.replace("строк корпуса 5", "строк корпуса 6")
    (root / DOCS_REL).write_text(text, encoding="utf-8")
    return root


def _run_check(root: Path) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, str(Path(__file__).resolve()),
                           "--check", "--root", str(root)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=120)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def self_test() -> tuple[int, str]:
    """10 кейсов: зелёный + повтор байт-в-байт, 9 мутантов; rc=0 только при 10/10."""
    results: list[tuple[bool, str]] = []
    with tempfile.TemporaryDirectory(prefix="assum-st-") as base0:
        base = Path(base0)
        rc1, out1 = _run_check(_sandbox(base))
        rc2, out2 = _run_check(_sandbox(base))
        results.append((rc1 == 0 and rc2 == 0 and out1 == out2 and "Вердикт: PASS" in out1,
                        f"зелёный мини-корпус rc=0 + повтор байт-в-байт (rc={rc1}/{rc2})"))
        for corrupt, label in (
            ("claim-missing", "строка без записи в карте → RED"),
            ("stranger-id", "чужой id (не в корпусе) → RED"),
            ("unknown-assumption", "неизвестное допущение A-9999 → RED"),
            ("empty-field", "пустое поле assumption → RED"),
            ("dup-id", "дубль id в реестре → RED"),
            ("broken-json", "битая JSON-строка реестра → RED"),
            ("empty-registry", "пустой реестр → FAIL (empty: FAIL, не N/A)"),
            ("docs-drift", "docs-дрейф (одна цифра) → RED"),
            ("both-sections", "claim в ОБОИХ секциях → RED"),
        ):
            rc, out = _run_check(_sandbox(base, corrupt))
            results.append((rc == 1 and "[RED]" in out, f"{label} (rc={rc})"))
    failed = sum(0 if flag else 1 for flag, _ in results)
    text = "\n".join(f"[{'ok' if flag else 'FAIL'}] {msg}" for flag, msg in results)
    text += f"\nмутантов: {len(results)}; провалов: {failed}\n"
    return (0 if failed == 0 else 1), text


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    root = ROOT
    if "--root" in argv:
        idx = argv.index("--root")
        root = Path(argv[idx + 1])
        del argv[idx:idx + 2]
    if "--self-test" in argv:
        rc, text = self_test()
        sys.stdout.write(text)
        return rc
    if "--docs" in argv:
        rc, text = docs(root)
        sys.stdout.write(text)
        return rc
    rc, text = check(root)
    sys.stdout.write(text)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
