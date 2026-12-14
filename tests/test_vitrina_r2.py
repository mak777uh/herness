"""E-0170 VITRINA-R2: блок чисел README сверен с артефактами fail-closed (F-0096).

RED на baseline cc351de (прогноз prereg — итог 0/6, ровно 6 красных, зелёных нет,
без traceback; прецедент №73/№74/№75/№79/№76/№18):
  T1 устаревший блок, у всех чисел есть владельцы: гейт «README» baseline проверяет
     только владельцев — дрейф блок↔артефакты не ловится (F-0096, живой снимок 11.12:
     блок 423/0.52/87 при артефактах 457/0.48/88 и зелёном CI, внешний аудит);
  T2 свежий блок: у прибора baseline нет problems(root) — MOD_OK-гвард красит
     отсутствием сверки, не исключением;
  T3 нет артефактов сверки: baseline молчит — пустая сверка не является PASS;
  T4 детерминизм problems(): прибора сверки на baseline нет — красный;
  T5 достижимость гейт-обещаний доки: docs/README-POLICY.md R2 называет
     readme_numbers.py прибором гейта README, а bin/hs.py на baseline гейт его
     не вызывает — обещанный прибор без провода (класс F-0096);
  T6 манифест baseline насчитывает 147 Python-тестов (не 148), entry нет.

GREEN: гейт «README» контура B врезает сверку блок↔артефакты (bin/readme_numbers.py
problems(root), fail-closed: расхождение / нет блока / нет артефактов — проблема,
не молчание; N/A ≠ PASS), проба «README-артефакты» (подложенный устаревший блок в
disposable-копии → гейт красный), блок перегенерирован --fix из артефактов.

Запуск: python3 tests/test_vitrina_r2.py (чистый Python, cargo не нужен).
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "readme_numbers.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"
POLICY = ROOT / "docs" / "README-POLICY.md"
HS = ROOT / "bin" / "hs.py"
GATES_DIR = ROOT / ".github" / "workflows"
BEGIN = "<!-- numbers:begin -->"
END = "<!-- numbers:end -->"

RESULTS: list[tuple[bool, str]] = []


def rec(ok: bool, desc: str) -> None:
    RESULTS.append((bool(ok), desc))


if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import bin.hs as hs  # noqa: E402


def load_instrument(root: Path):
    """Исполнить source bytes прибора из root (не кэш другого checkout), без .pyc."""
    path = root / "bin" / "readme_numbers.py"
    data = path.read_bytes()
    spec = importlib.util.spec_from_file_location("_vitr_r2_instr", path)
    mod = importlib.util.module_from_spec(spec)
    prev = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        exec(compile(data, str(path), "exec", dont_inherit=True), mod.__dict__)
    finally:
        sys.dont_write_bytecode = prev
    return mod


AUDIT_FIXTURE = (
    "утверждений: 100 (дублей 0) · ядро: 17\n"
    "покрытие: 1.0 (якорено) · строгое: 0.50 · вердикт: ANCHORED_WEAK\n"
    "отказов: 0 · гейтов: 44 · проб: 35 · гейтов с контролем: 32\n"
)
METRICS_FIXTURE = (
    "pass@1 (по всем прогонам): 0.72\n"
    "pass^2 (сводка по всем прогонам): 0.50\n"
    "false_completion_rate: 0.03\n"
    "цена принятого: 0.0052\n"
)
PROBES_FIXTURE = "# Пробы гейтов\n\nнабор: 37 проб\n\nпоймали: 35 из 35\n"
SERIES_FIXTURE = "задач: 50\nPASS: 49\n"
CLAIMS_FIXTURE = (
    "| C-0001 | владельцы чисел снимка мини-репо: 100 17 1 0 44 32 35 135 3 72 49 50 0052 99 148 457 423 | "
    "test | `true` | README.md | 11.12.2026 | `x` |\n"
)


def build_tree(base: Path, *, artifacts: bool, stale: bool) -> Path:
    """Мини-дерево: README с блоком чисел, CLAIMS с владельцами, прибор, артефакты."""
    root = base
    (root / "bin").mkdir(parents=True, exist_ok=True)
    (root / "bin" / "readme_numbers.py").write_bytes(INSTRUMENT.read_bytes())
    (root / "CLAIMS.md").write_text(CLAIMS_FIXTURE, encoding="utf-8")
    (root / "lab").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "adoptions.json").write_text('[{"a": 1}, {"b": 2}, {"c": 3}]', encoding="utf-8")
    values = {
        "утверждений": "99" if stale else "100",
        "ядро": "17",
        "покрытие": "1.0",
        "строгое покрытие": "0.50",
        "гейтов": "44",
        "проб гейтов": "35 из 35",
        "журналов в индексе": "135",
        "отказов": "0",
        "решений": "3",
        "pass@1": "0.72",
        "pass^2": "0.50",
        "ложных «готово»": "0.03",
        "цена принятого": "0.0052",
        "серия 50 задач": "49 из 50",
    }
    if artifacts:
        out = root / "research" / "outputs"
        out.mkdir(parents=True, exist_ok=True)
        (out / "audit-report.txt").write_text(AUDIT_FIXTURE, encoding="utf-8")
        (out / "acceptance-metrics.txt").write_text(METRICS_FIXTURE, encoding="utf-8")
        (out / "gate-probes.txt").write_text(PROBES_FIXTURE, encoding="utf-8")
        (out / "runs-index-count.txt").write_text("135\n", encoding="utf-8")
        (out / "series50.txt").write_text(SERIES_FIXTURE, encoding="utf-8")
    lines = [BEGIN, "| показатель | значение |", "|---|---|"]
    for name, value in values.items():
        lines.append(f"| {name} | {value} |")
    lines.append(END)
    (root / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return root


def check_1_stale_block() -> None:
    with tempfile.TemporaryDirectory(prefix="vitr2-t1-") as tmp:
        root = build_tree(Path(tmp), artifacts=True, stale=True)
        found = hs.gate_readme_numbers(root)
        caught = any("расходится с артефактами" in item for item in found)
        owner_clean = not any("без владельца" in item for item in found)
        rec(caught and owner_clean,
            "T1 устаревший блок с владельцами у чисел → гейт «README» красный по сверке "
            "блок↔артефакты (F-0096: проверка владельцев молчит, ловит сверка)")


def check_2_fresh_block() -> None:
    try:
        mod = load_instrument(ROOT)
    except Exception as exc:  # noqa: BLE001 — MOD_OK-гвард: красим без traceback
        rec(False, f"T2 прибор не загружается: {type(exc).__name__}")
        return
    if not hasattr(mod, "problems"):
        rec(False, "T2 свежий блок → гейт зелёный: у прибора нет problems(root) — "
                   "сверка не подключена (MOD_OK)")
        return
    with tempfile.TemporaryDirectory(prefix="vitr2-t2-") as tmp:
        root = build_tree(Path(tmp), artifacts=True, stale=True)
        fresh_block = mod.block(mod.facts(root))
        (root / "README.md").write_text(fresh_block + "\n", encoding="utf-8")
        found = hs.gate_readme_numbers(root)
        rec(found == [],
            "T2 свежий блок (перегенерирован из артефактов) → гейт «README» зелёный; "
            "problems(root) у прибора есть")


def check_3_no_artifacts() -> None:
    with tempfile.TemporaryDirectory(prefix="vitr2-t3-") as tmp:
        root = build_tree(Path(tmp), artifacts=False, stale=False)
        found = hs.gate_readme_numbers(root)
        rec(bool(found) and any("артефакт" in item for item in found),
            "T3 нет артефактов сверки → проблема с описанием, не PASS (fail-closed)")


def check_4_determinism() -> None:
    try:
        mod = load_instrument(ROOT)
    except Exception as exc:  # noqa: BLE001 — MOD_OK-гвард
        rec(False, f"T4 прибор не загружается: {type(exc).__name__}")
        return
    if not hasattr(mod, "problems"):
        rec(False, "T4 детерминизм problems(): сверка не подключена (MOD_OK)")
        return
    with tempfile.TemporaryDirectory(prefix="vitr2-t4-") as tmp:
        stale_root = build_tree(Path(tmp) / "stale", artifacts=True, stale=True)
        fresh_root = build_tree(Path(tmp) / "fresh", artifacts=True, stale=False)
        (fresh_root / "README.md").write_text(mod.block(mod.facts(fresh_root)) + "\n", encoding="utf-8")
        p1 = list(mod.problems(stale_root))
        p2 = list(mod.problems(stale_root))
        p3 = list(mod.problems(fresh_root))
        p4 = list(mod.problems(fresh_root))
        rec(p1 == p2 and bool(p1) and p3 == p4 and p3 == [],
            "T4 детерминизм: повторные прогоны problems() идентичны (устаревший — "
            "стабильно красный, свежий — стабильно зелёный)")


def check_5_reachability() -> None:
    policy = POLICY.read_text(encoding="utf-8")
    hs_text = HS.read_text(encoding="utf-8")
    rows = re.findall(r"^\| R\d+ \|(.*?)\|(.*?)\|(.*?)\|", policy, re.M)
    gate_tools: set[str] = set()
    gate_names: set[str] = set()
    yml_files: set[str] = set()
    for _rule_cell, _how_cell, check_cell in rows:
        gate_tools |= set(re.findall(r"гейт[^|`]*?`([A-Za-z0-9_./-]+\.py)`", check_cell))
        for token in re.findall(r"`([^`]+)`", check_cell):
            if token.endswith(".yml"):
                yml_files.add(token)
                continue
            if "." in token:
                # процессные приборы и мерки (verify_repo.py, gate_probe.py,
                # readme_check.py без привязки «гейт … (`x.py`)») — вне T5, причина в prereg
                continue
            gate_names.add(token)
    tools_ok = all(tool in hs_text for tool in gate_tools)
    names_ok = all(f'("{name}", gate_' in hs_text for name in gate_names)
    yml_ok = all((GATES_DIR / name).is_file() for name in yml_files)
    rec(len(rows) >= 10 and bool(gate_tools) and tools_ok and names_ok and yml_ok,
        "T5 достижимость гейт-обещаний доки (README-POLICY, правила R0-R10): инструмент, "
        "названный проверкой гейта («гейт … (`инструмент.py`)»), обязан встречаться в "
        "bin/hs.py; имена гейтов из доки — в контурах; gates.yml существует")


def check_6_manifest_static() -> None:
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entries = data["python"]
        count = len(entries)
    except (OSError, ValueError, KeyError):
        rec(False, "T6 манифест не читается")
        return
    ids = [e.get("id") for e in entries]
    ok_count = count == 151 and "test_vitrina_r2.py" in ids
    entry_ok = False
    if "test_vitrina_r2.py" in ids:
        i = ids.index("test_vitrina_r2.py")
        e = entries[i]
        entry_ok = (e.get("minimum_checks") == 6
                    and e.get("runner") == "custom-main"
                    and e.get("path") == "tests/test_vitrina_r2.py"
                    and i > 0 and ids[i - 1] == "test_assurance_graph_r1.py")
    static_ok = False
    if INSTRUMENT.is_file():
        src = INSTRUMENT.read_text(encoding="utf-8")
        static_ok = all(t not in src for t in
                        ("import socket", "urllib", "requests", "http.client"))
    rec(ok_count and entry_ok and static_ok,
        "T6 манифест 151 + entry после test_assurance_graph_r1.py (custom-main, "
        "minimum_checks 6) + статика прибора: нет socket/urllib/requests/http.client")


def main() -> int:
    check_1_stale_block()
    check_2_fresh_block()
    check_3_no_artifacts()
    check_4_determinism()
    check_5_reachability()
    check_6_manifest_static()
    for ok, desc in RESULTS:
        print(("[ok] " if ok else "[FAIL] ") + desc)
    failed = sum(1 for ok, _ in RESULTS if not ok)
    print(f"итог: {len(RESULTS) - failed}/6")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
