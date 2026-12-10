"""E-0153 ASSUMPTIONS-REGISTRY-R1 (№78, S, P0, блок М, волна 0):
машино-проверяемый реестр допущений — lab/assumptions.jsonl (append-only,
6 сид-записей четвёртого аудита), карта lab/assumptions-map.json (стиль
E-0134: каждая строка CLAIMS.md → >=1 допущение ИЛИ assumption-free, обе
стороны), прибор bin/assumptions_registry.py fail-closed, генерируемый
docs/ASSUMPTIONS.md (сверка байт-в-байт).

RED на baseline 45a1def (прогноз prereg — 0/6): все шесть красные
отсутствием инструментации среза — прибора/реестра/карты/docs нет,
suite в манифесте отсутствует (132).

GREEN 6/6: self-test 10/10, живой --check rc=0 (допущений 6, инвариант
mapped + assumption-free == строки >= 427, docs сверка ок), песочница
(3 порчи → RED, восстановление → зелёный), docs-дрейф/N/A-контроль,
статика (области J-01, 0 сетевых вызовов, seed 6), манифест 133.

Структура: def main() + __Main__-гейт — контракт custom-main манифеста.

Запуск: python3 tests/test_assumptions_registry.py (чистый Python,
cargo/lake не нужны; живой lean НЕ требуется).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "assumptions_registry.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"
REGISTRY = ROOT / "lab" / "assumptions.jsonl"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def invoke(args, timeout=300):
    return subprocess.run([sys.executable, str(INSTRUMENT), *args],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


def load_module():
    """Прибор как модуль: песочница self-test берётся из него самого."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import bin.assumptions_registry as mod  # noqa: PLC0415
    return mod


def _parse_summary(out: str) -> dict:
    """«допущений: 6; строк: N; mapped: M; assumption-free: F; ссылок: R; docs: …»."""
    data: dict[str, str] = {}
    for part in out.replace("\n", " ").split(";"):
        if ":" in part:
            key, _, value = part.partition(":")
            data[key.strip()] = value.strip()
    return data


def main() -> int:
    # 1. прибор существует; --self-test 10/10 rc=0 (fail-closed)
    if INSTRUMENT.is_file():
        proc = invoke(["--self-test"])
        ok = proc.returncode == 0 and "мутантов: 10; провалов: 0" in proc.stdout
        check(ok, f"прибор assumptions_registry.py: self-test 10/10 rc=0 (rc={proc.returncode})")
    else:
        check(False, "прибор bin/assumptions_registry.py существует (fail-closed)")

    # 2. живой --check rc=0: допущений 6, инвариант mapped+free == строки (>= 427), docs сверка ок
    proc = invoke(["--check"])
    data = _parse_summary(proc.stdout or "")
    rows = data.get("строк", "?")
    mapped = data.get("mapped", "x")
    free = data.get("assumption-free", "y")
    invariant = False
    try:
        invariant = int(rows) >= 427 and int(mapped) + int(free) == int(rows)
    except ValueError:
        pass
    ok = (proc.returncode == 0 and data.get("допущений") == "6"
          and "сверка ок" in (proc.stdout or "") and invariant)
    check(ok, f"живой --check rc=0: допущений 6; строк {rows} (>= 427); "
              f"mapped {mapped} + assumption-free {free} == строк; docs сверка ок (rc={proc.returncode})")

    # 3. песочница: три порчи → RED; восстановление → зелёный (фикстуры прибора)
    try:
        mod = load_module()
        with tempfile.TemporaryDirectory(prefix="assum-suite-") as base0:
            base = Path(base0)
            reds = []
            for corrupt in ("claim-missing", "stranger-id", "unknown-assumption"):
                rc = invoke(["--check", "--root",
                             str(mod._sandbox(base, corrupt))]).returncode
                reds.append(rc == 1)
            green = invoke(["--check", "--root", str(mod._sandbox(base))]).returncode == 0
            check(all(reds) and green,
                  f"песочница: строка без записи → RED ({reds[0]}); чужой id → RED ({reds[1]}); "
                  f"неизвестное допущение → RED ({reds[2]}); восстановление → зелёный ({green})")
    except (AttributeError, ImportError, OSError) as exc:
        check(False, f"песочница: фикстуры прибора доступны ({type(exc).__name__}: {exc})")

    # 4. docs-дрейф → RED; --docs регенерирует; нет корпуса → rc=2 N/A, не зелёный
    try:
        mod = load_module()
        with tempfile.TemporaryDirectory(prefix="assum-suite-") as base0:
            base = Path(base0)
            rc_drift = invoke(["--check", "--root",
                               str(mod._sandbox(base, "docs-drift"))]).returncode
            root_restore = mod._sandbox(base, "docs-drift")
            rc_docs = invoke(["--docs", "--root", str(root_restore)]).returncode
            rc_after = invoke(["--check", "--root", str(root_restore)]).returncode
            rc_noclaims = invoke(["--check", "--root",
                                  str(mod._sandbox(base, "no-claims"))])
            ok_na = (rc_noclaims.returncode == 2 and "N/A, не зелёный" in rc_noclaims.stdout)
            check(rc_drift == 1 and rc_docs == 0 and rc_after == 0 and ok_na,
                  f"docs-дрейф → RED ({rc_drift == 1}); --docs регенерирует и --check зелёный "
                  f"({rc_docs == 0 and rc_after == 0}); нет корпуса → rc=2 честный N/A ({ok_na})")
    except (AttributeError, ImportError, OSError) as exc:
        check(False, f"docs/N/A-контроль: фикстуры прибора доступны ({type(exc).__name__}: {exc})")

    # 5. статика: области J-01 в docstring, 0 сетевых вызовов, seed 6 записей A-0001..A-0006
    src = INSTRUMENT.read_text(encoding="utf-8") if INSTRUMENT.is_file() else ""
    ok_domain = ("domain: claims+registry" in src and "quantifier: ∀" in src
                 and "empty: FAIL" in src)
    net_hits = len(re.findall(r"socket|urllib|requests|http", src))
    seed_ids: set[str] = set()
    seed_ok = False
    try:
        ids = [json.loads(line)["id"] for line in
               REGISTRY.read_text(encoding="utf-8").splitlines() if line.strip()]
        seed_ids = set(ids)
        seed_ok = (ids == ["A-0001", "A-0002", "A-0003", "A-0004", "A-0005", "A-0006"])
    except (json.JSONDecodeError, KeyError, OSError):
        pass
    check(ok_domain and net_hits == 0 and seed_ok,
          f"статика: области J-01 объявлены ({ok_domain}); сетевых вызовов {net_hits} (0); "
          f"сид 6 записей A-0001..A-0006 по порядку ({seed_ok})")

    # 6. манифест 133 + свой entry custom-main minimum_checks 6
    entry = None
    count = 0
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entry = next((row for row in data["python"]
                      if row.get("id") == "test_assumptions_registry.py"), None)
        count = len(data["python"])
    except (json.JSONDecodeError, KeyError, OSError):
        pass
    ok_manifest = (entry is not None and entry.get("runner") == "custom-main"
                   and entry.get("minimum_checks") == 6 and count == 142)
    check(ok_manifest,
          f"манифест: test_assumptions_registry.py custom-main minimum_checks 6, "
          f"Python {count}/142")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
