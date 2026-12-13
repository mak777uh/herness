"""E-0172 POINTER-RATCHET-SET-R1: храповик указателей — множество пар вместо
счётчика, резолв по tracked-индексу вместо живого дерева (И-1 аудита 13.12).

RED на baseline 8a7a83f (прогноз prereg — итог 0/12, ровно 12 красных, зелёных
нет, без traceback; прецедент №21/№73/№74/№75/№76/№18):
  T1 у прибора v1 нет параметра tracked и tracked-резолва — untracked-файл
     каталога на живом дереве маскирует битый указатель (инциденты
     3370/3372: свежий worktree краснел 168>167 при «проблем: 0» на живом);
  T2 v1 резолвит Path.exists кейс-нечувствительно Windows — case-несовпадения
     (docs/cycle.md vs CYCLE.md) CI видит битыми, прибор живого дерева — нет;
  T3 v1 хранит СЧЁТЧИК (baseline buckets broken/ee): подмена старого долга
     новым не меняет число — гейт слеп (ядро находки И-1);
  T4-T5 нет множества — «новый долг» и «убывание» неотличимы от baseline-числа;
  T6-T8 v1 не различает schema v1/v2 и не требует freeze;
  T9-T10 v1 не помечает корень без .git и не fail-closed на ошибку git;
  T11-T12 нет множеств долга из ячеек таблиц/каталогов и freeze-режима.

GREEN: bin/pointers.py v2 — резолв по tracked-индексу (git ls-files,
кейс-чувствителен как Linux CI), долг = МНОЖЕСТВО пар (файл, токен) в
research/pointer-ratchet.json (schema pointer-ratchet-v2): новая пара вне
baseline красит поимённо, убывание разрешено; git-ошибка — fail-closed;
корень без .git — честная пометка; v1-счётчик отвергнут; freeze замораживает
множество детерминированно.

Запуск: python3 tests/test_pointer_ratchet_set_r1.py (чистый Python, git
нужен только T12 freeze).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "pointers.py"
RESULTS: list[tuple[bool, str]] = []


def rec(ok: bool, desc: str) -> None:
    RESULTS.append((bool(ok), desc))


def load_instrument(root: Path):
    """Исполнить source bytes прибора из root (не кэш другого checkout), без .pyc."""
    path = root / "bin" / "pointers.py"
    data = path.read_bytes()
    import importlib.util
    spec = importlib.util.spec_from_file_location("_ptr22_instr", path)
    mod = importlib.util.module_from_spec(spec)
    prev = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        exec(compile(data, str(path), "exec", dont_inherit=True), mod.__dict__)
    finally:
        sys.dont_write_bytecode = prev
    return mod


def idx(mod, files):
    return mod._index_from(files)


def mk_ratchet(root: Path, broken, ee=()):
    p = root / "research" / "pointer-ratchet.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({
        "schema": "pointer-ratchet-v2", "updated": "2026-12-14",
        "experiment": "E-0172", "baseline_head": "probe" * 10,
        "note": "fixture",
        "broken": [list(x) for x in sorted(broken)],
        "exists_elsewhere": [list(x) for x in sorted(ee)],
    }, ensure_ascii=False, indent=1), encoding="utf-8")


def mini():
    base = Path(tempfile.mkdtemp())
    (base / "bin").mkdir()
    (base / "docs").mkdir()
    (base / "a").mkdir()
    return base


def check_1_tracked_masking() -> None:
    try:
        mod = load_instrument(ROOT)
        base = mini()
        (base / "docs" / "d.md").write_text(
            "см. `a/ghost.md` и `bin/__pycache__`\n", encoding="utf-8")
        # untracked-сущности на живом диске, которых НЕТ в tracked-индексе:
        (base / "a" / "ghost.md").write_text("untracked", encoding="utf-8")
        (base / "bin" / "__pycache__").mkdir()
        tracked = idx(mod, ["docs/d.md", "bin/pointers.py"])
        _c, _f, debt, source = mod._scan_full(base, tracked)
        ok = (source == "injected"
              and ("docs/d.md", "a/ghost.md") in debt["broken"]
              and ("docs/d.md", "bin/__pycache__") in debt["broken"])
        rec(ok, "T1 tracked-резолв: untracked-файл и untracked-каталог живого "
                "дерева НЕ маскируют битые указатели (ядро И-1, инциденты 3370/3372)")
    except Exception as exc:  # noqa: BLE001 — RED-гвард прибора v1
        rec(False, f"T1 прибор не даёт tracked-резолв: {type(exc).__name__}")


def check_2_case_sensitive() -> None:
    try:
        mod = load_instrument(ROOT)
        base = mini()
        (base / "docs" / "CYCLE.md").write_text("x", encoding="utf-8")
        (base / "docs" / "d.md").write_text("см. `docs/cycle.md`\n", encoding="utf-8")
        tracked = idx(mod, ["docs/CYCLE.md", "docs/d.md"])
        _c, _f, debt, _s = mod._scan_full(base, tracked)
        rec(("docs/d.md", "docs/cycle.md") in debt["broken"],
            "T2 кейс-чувствительность = Linux CI: docs/cycle.md при tracked "
            "docs/CYCLE.md — битый указатель (v1 Path.exists Windows прощал)")
    except Exception as exc:  # noqa: BLE001
        rec(False, f"T2 прибор не даёт кейс-чувствительный резолв: {type(exc).__name__}")


def check_3_substitution() -> None:
    try:
        mod = load_instrument(ROOT)
        base = mini()
        (base / "docs" / "d.md").write_text("см. `no/new.md`\n", encoding="utf-8")
        mk_ratchet(base, broken=[("docs/d.md", "no/old.md")])
        tracked = idx(mod, ["docs/d.md", "bin/pointers.py"])
        probs = mod.problems(base, tracked)
        named = [p for p in probs if "no/new.md" in p and "новый" in p]
        rec(len(named) == 1,
            "T3 подмена долга ловится: старая пара убрана из дерева, новая "
            "добавлена — РАЗМЕР множества не изменился (счётчик v1 был слеп), "
            "пара вне baseline красит поимённо")
    except Exception as exc:  # noqa: BLE001
        rec(False, f"T3 прибор не хранит множество: {type(exc).__name__}")


def check_4_new_debt() -> None:
    try:
        mod = load_instrument(ROOT)
        base = mini()
        (base / "docs" / "d.md").write_text("см. `no/debt.md`\n", encoding="utf-8")
        mk_ratchet(base, broken=[])
        tracked = idx(mod, ["docs/d.md", "bin/pointers.py"])
        probs = mod.problems(base, tracked)
        rec(any("no/debt.md" in p and "новый" in p for p in probs),
            "T4 новый битый указатель вне baseline — красная строка поимённо")
    except Exception as exc:  # noqa: BLE001
        rec(False, f"T4 нет реакции на новый долг: {type(exc).__name__}")


def check_5_decrease_green() -> None:
    try:
        mod = load_instrument(ROOT)
        base = mini()
        (base / "docs" / "d.md").write_text("см. `no/kept.md`\n", encoding="utf-8")
        mk_ratchet(base, broken=[("docs/d.md", "no/kept.md"),
                                  ("docs/d.md", "no/paid.md")])
        tracked = idx(mod, ["docs/d.md", "bin/pointers.py"])
        probs = mod.problems(base, tracked)
        rec(len(probs) == 0,
            f"T5 убывание долга — зелёный (чинить историю не запрещено): {probs}")
    except Exception as exc:  # noqa: BLE001
        rec(False, f"T5 нет множества для убывания: {type(exc).__name__}")


def check_6_ambiguous() -> None:
    try:
        mod = load_instrument(ROOT)
        base = mini()
        (base / "notes.md").write_text("цель", encoding="utf-8")
        (base / "docs" / "doc.md").write_text("см. `../notes.md`\n", encoding="utf-8")
        mk_ratchet(base, broken=[])
        tracked = idx(mod, ["notes.md", "docs/doc.md", "bin/pointers.py"])
        probs = mod.problems(base, tracked)
        rec(sum("S_PATH_AMBIGUOUS" in p for p in probs) == 1,
            "T6 docrel-двусмысленность красит всегда (∀, вне храповика)")
    except Exception as exc:  # noqa: BLE001
        rec(False, f"T6 прибор не загружается: {type(exc).__name__}")


def check_7_missing_data() -> None:
    try:
        mod = load_instrument(ROOT)
        base = mini()
        (base / "docs" / "d.md").write_text("см. `a/b.md`\n", encoding="utf-8")
        tracked = idx(mod, ["docs/d.md", "a/b.md", "bin/pointers.py"])
        probs = mod.problems(base, tracked)
        rec(any("MissingData" in p for p in probs),
            "T7 нет храповика — MissingData, не вакуумный PASS (J-02)")
    except Exception as exc:  # noqa: BLE001
        rec(False, f"T7 прибор не загружается: {type(exc).__name__}")


def check_8_v1_rejected() -> None:
    try:
        mod = load_instrument(ROOT)
        base = mini()
        (base / "docs" / "d.md").write_text("см. `a/b.md`\n", encoding="utf-8")
        p = base / "research" / "pointer-ratchet.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({
            "schema": "pointer-ratchet-v1", "updated": "2026-12-04",
            "experiment": "E-0107", "note": "fixture v1",
            "buckets": {"broken": 167, "exists_elsewhere": 22},
        }, ensure_ascii=False, indent=1), encoding="utf-8")
        tracked = idx(mod, ["docs/d.md", "a/b.md", "bin/pointers.py"])
        probs = mod.problems(base, tracked)
        rec(any("pointer-ratchet-v1" in p and "freeze" in p for p in probs),
            "T8 v1-счётчик отвергнут fail-closed: множества нет, заморозить --freeze")
    except Exception as exc:  # noqa: BLE001
        rec(False, f"T8 прибор не различает schema: {type(exc).__name__}")


def check_9_walk_marker_selftest_invariant() -> None:
    try:
        mod = load_instrument(ROOT)
        base = mini()
        shutil.copy2(INSTRUMENT, base / "bin" / "pointers.py")
        (base / "notes.md").write_text("цель", encoding="utf-8")
        (base / "docs" / "doc.md").write_text("см. `../notes.md`\n", encoding="utf-8")
        # нет research/pointer-ratchet.json, нет .git — сценарий selftest hs.py
        probs = mod.problems(base)
        amb = sum("S_PATH_AMBIGUOUS" in p for p in probs)
        md = sum("MissingData" in p for p in probs)
        marker = any("нет .git" in p for p in probs)
        rec(amb == 1 and md == 1 and marker,
            f"T9 корень без .git: честная пометка walk-резолва + инвариант "
            f"selftest hs.py (S_PATH_AMBIGUOUS={amb}, MissingData={md}, пометка={marker})")
    except Exception as exc:  # noqa: BLE001
        rec(False, f"T9 прибор не помечает среду: {type(exc).__name__}")


def check_10_git_fail_closed() -> None:
    try:
        mod = load_instrument(ROOT)
        base = mini()
        (base / ".git").mkdir()  # битый .git: git ls-files обязан упасть
        probs = mod.problems(base)
        rec(any("git ls-files вернул ошибку" in p or "git не найден" in p for p in probs),
            "T10 ошибка git ls-files — fail-closed красной строкой, не walk-молчание")
    except Exception as exc:  # noqa: BLE001
        rec(False, f"T10 нет fail-closed на git-ошибку: {type(exc).__name__}")


def check_11_cells_dirs_debt() -> None:
    try:
        mod = load_instrument(ROOT)
        base = mini()
        (base / "docs" / "CYCLE.md").write_text("x", encoding="utf-8")
        (base / "docs" / "d.md").write_text(
            "| путь | смысл |\n|---|---|\n| no/cell.md | долг из ячейки |\n\n"
            "каталог `docs/` ок, битый `a/nope/`\n", encoding="utf-8")
        tracked = idx(mod, ["docs/CYCLE.md", "docs/d.md", "bin/pointers.py"])
        _c, _f, debt, _s = mod._scan_full(base, tracked)
        cells = ("docs/d.md", "no/cell.md") in debt["broken"]
        dirs_ok = ("docs/d.md", "docs/") not in debt["broken"]
        dirs_bad = ("docs/d.md", "a/nope/") in debt["broken"]
        rec(cells and dirs_ok and dirs_bad,
            "T11 ячейки таблиц и каталоги: битая ячейка и битый каталог в долге, "
            "резолв каталога docs/ — ок")
    except Exception as exc:  # noqa: BLE001
        rec(False, f"T11 нет множеств долга ячеек/каталогов: {type(exc).__name__}")


def check_12_freeze_roundtrip() -> None:
    if shutil.which("git") is None:
        rec(False, "T12 git недоступен — freeze непроверяем (fail честно)")
        return
    try:
        mod = load_instrument(ROOT)
        base = mini()
        (base / "docs" / "d.md").write_text("см. `docs/cycle.md`\n", encoding="utf-8")
        (base / "docs" / "CYCLE.md").write_text("x", encoding="utf-8")
        env = dict(os.environ)
        rc_init = subprocess.run(
            ["git", "-C", str(base), "init", "-q"],
            capture_output=True, env=env)
        subprocess.run(["git", "-C", str(base), "add", "-A"], capture_output=True)
        subprocess.run(["git", "-C", str(base), "-c", "user.email=t@t",
                        "-c", "user.name=t", "commit", "-qm", "init"],
                       capture_output=True)
        if rc_init.returncode != 0:
            rec(False, "T12 git init не удался")
            return
        rc1 = mod.freeze(base)
        p = base / "research" / "pointer-ratchet.json"
        d1 = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        rc2 = mod.freeze(base)
        d2 = json.loads(p.read_text(encoding="utf-8"))
        frozen = (rc1 == 0 and rc2 == 0 and d1.get("schema") == "pointer-ratchet-v2"
                  and d1.get("broken") == [["docs/d.md", "docs/cycle.md"]]
                  and d2 == d1)
        (base / "docs" / "d.md").write_text(
            "см. `docs/cycle.md` и `no/after-freeze.md`\n", encoding="utf-8")
        probs = mod.problems(base)
        named = any("no/after-freeze.md" in p and "новый" in p for p in probs)
        rec(frozen and named,
            "T12 freeze: ratchet v2 замораживает множество детерминированно "
            "(повторный freeze байт-идентичен), новый долг после freeze красит "
            "поимённо")
    except Exception as exc:  # noqa: BLE001
        rec(False, f"T12 нет freeze-режима: {type(exc).__name__}")


def main() -> int:
    check_1_tracked_masking()
    check_2_case_sensitive()
    check_3_substitution()
    check_4_new_debt()
    check_5_decrease_green()
    check_6_ambiguous()
    check_7_missing_data()
    check_8_v1_rejected()
    check_9_walk_marker_selftest_invariant()
    check_10_git_fail_closed()
    check_11_cells_dirs_debt()
    check_12_freeze_roundtrip()
    for ok, desc in RESULTS:
        print(("[ok] " if ok else "[FAIL] ") + desc)
    failed = sum(1 for ok, _ in RESULTS if not ok)
    print(f"итог: {len(RESULTS) - failed}/{len(RESULTS)}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
