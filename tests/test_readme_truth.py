"""E-0171 README-TRUTH-R1: проза README о CI истинна — 7 job'ов цифрой, граница
Lean-джобы точная (агрегат + 4 негатива с инверсией, аксиомы host-only), быстрый
старт называет Python и jsonschema, отказ PYTHON_TOO_OLD поимённый (F-0097).

RED на baseline f14d61a (прогноз prereg — итог 0/6, ровно 6 красных, зелёных нет,
без traceback; прецедент №19/№73/№74/№75/№79/№76/№18):
  T1 дрейф числа job'ов: у live_numbers на baseline нет юнита job — «6 job'ов»
     при 7 job'ов в gates.yml не ловится гейтом «живые числа» (число словом
     «шесть» ускользает от приборов сверки; внешний аудит 11.12.2026 A2);
  T2 свежая проза: счётчика ci_jobs в tree_counts baseline нет — «7 job'ов»
     сверять нечем;
  T3 fail-closed: нет gates.yml — источник счётчика job'ов обязан быть красной
     строкой «нет источника», baseline молчит;
  T4 отказ PYTHON_TOO_OLD: у hs.py на baseline нет python_version_refusal —
     старый интерпретатор падает SyntaxError (PEP 701 в bin/verify_repo.py),
     а не отказывает поимённо;
  T5 host-only граница кода: у hs.py на baseline нет python_version_refusal —
     именованного отказа порога среды не существует;
  T6 манифест baseline насчитывает 148 Python-тестов (не 149), entry нет; проза
     README о CI — «шесть job'ов» и «Lean» в списке «что CI не проверяет»,
     быстрый старт без Python/jsonschema.

GREEN: README.md говорит правду о контуре: «CI гоняет 7 job'ов» цифрой (юнит job
в bin/live_numbers.py, ci_jobs из блока jobs: .github/workflows/gates.yml —
дрейф числа job'ов ловится гейтом «живые числа»), граница Lean-джобы названа
точно, быстрый старт требует Python >= 3.12 (CI 3.13) и pip install jsonschema,
hs.py отказывает поимённо PYTHON_TOO_OLD (fail-closed, до разбора аргументов).
Код PYTHON_TOO_OLD — host-only: порог интерпретатора хоста, вне словаря
отказов tool-card (словарь v3/28 НЕ тронут: «аддитивная» поправка вскрыта
разведкой 3330/3332 как каскад provenance.schema_digest карточек и
card_sha256 событий реестра — 4 claims C-0311/C-0316/C-0317/C-0336 краснеют;
пересинхронизация схемы/карточек/реестра — отдельный срез при необходимости).

Запуск: python3 tests/test_readme_truth.py (чистый Python, cargo не нужен).
"""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "live_numbers.py"
HS = ROOT / "bin" / "hs.py"
RC = ROOT / "bin" / "refusal_codes.py"
RC_JSON = ROOT / "lab" / "refusal-codes.json"
MANIFEST = ROOT / "tests" / "test-manifest.json"
README = ROOT / "README.md"

JOB_NAMES = ["gates", "claims", "selftest", "admission", "rust", "plugin", "lean"]

RESULTS: list[tuple[bool, str]] = []


def rec(ok: bool, desc: str) -> None:
    RESULTS.append((bool(ok), desc))


if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import bin.hs as hs  # noqa: E402


def load_instrument(root: Path):
    """Исполнить source bytes прибора из root (не кэш другого checkout), без .pyc."""
    path = root / "bin" / "live_numbers.py"
    data = path.read_bytes()
    spec = importlib.util.spec_from_file_location("_rt21_instr", path)
    mod = importlib.util.module_from_spec(spec)
    prev = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        exec(compile(data, str(path), "exec", dont_inherit=True), mod.__dict__)
    finally:
        sys.dont_write_bytecode = prev
    return mod


def build_tree(base: Path, *, prose_jobs: int, workflow_jobs: int | None) -> Path:
    """Мини-дерево: README со счётчиком job'ов, gates.yml с N job'ами, прибор."""
    root = base
    (root / "bin").mkdir(parents=True, exist_ok=True)
    (root / "bin" / "live_numbers.py").write_bytes(INSTRUMENT.read_bytes())
    (root / "CLAIMS.md").write_text("Проза мини-репо без счётчиков.\n", encoding="utf-8")
    readme = (
        "Мини-репо README-TRUTH-R1.\n"
        "\n"
        f"CI гоняет {prose_jobs} job'ов: гейты (`auto`), `verify_claims --fast`.\n"
    )
    (root / "README.md").write_text(readme, encoding="utf-8")
    if workflow_jobs is not None:
        lines = ["name: gates", "on:", "  push:", "jobs:"]
        for name in JOB_NAMES[:workflow_jobs]:
            lines.append(f"  {name}:")
        yml = root / ".github" / "workflows"
        yml.mkdir(parents=True, exist_ok=True)
        (yml / "gates.yml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return root


def check_1_job_drift() -> None:
    try:
        mod = load_instrument(ROOT)
    except Exception as exc:  # noqa: BLE001 — MOD_OK-гвард: красим без traceback
        rec(False, f"T1 прибор не загружается: {type(exc).__name__}")
        return
    with tempfile.TemporaryDirectory(prefix="rt21-t1-") as tmp:
        root = build_tree(Path(tmp), prose_jobs=6, workflow_jobs=7)
        problems = list(mod.collect_problems(root))
        caught = any("ci_jobs" in item for item in problems)
        rec(caught,
            "T1 дрейф числа job'ов: «6 job'ов» при 7 job'ов в gates.yml → проблема "
            "гейта «живые числа» (юнит job + счётчик ci_jobs; число словом на "
            "baseline не ловится — F-0097)")


def check_2_fresh_prose() -> None:
    try:
        mod = load_instrument(ROOT)
    except Exception as exc:  # noqa: BLE001 — MOD_OK-гвард
        rec(False, f"T2 прибор не загружается: {type(exc).__name__}")
        return
    counts = mod.tree_counts(ROOT)
    if "ci_jobs" not in counts:
        rec(False, "T2 свежая проза: счётчика ci_jobs в tree_counts нет — сверять "
                   "«7 job'ов» нечем (MOD_OK)")
        return
    with tempfile.TemporaryDirectory(prefix="rt21-t2-") as tmp:
        root = build_tree(Path(tmp), prose_jobs=7, workflow_jobs=7)
        problems = list(mod.collect_problems(root))
        rec(counts.get("ci_jobs") == 7 and problems == [],
            "T2 свежая проза: «7 job'ов» при 7 job'ов в живом gates.yml — 0 проблем; "
            "ci_jobs = 7 в tree_counts")


def check_3_fail_closed() -> None:
    try:
        mod = load_instrument(ROOT)
    except Exception as exc:  # noqa: BLE001 — MOD_OK-гвард
        rec(False, f"T3 прибор не загружается: {type(exc).__name__}")
        return
    with tempfile.TemporaryDirectory(prefix="rt21-t3-") as tmp:
        root = build_tree(Path(tmp), prose_jobs=7, workflow_jobs=None)
        problems = list(mod.collect_problems(root))
        rec(any("нет источника счётчика" in item and "ci_jobs" in item for item in problems),
            "T3 fail-closed: нет gates.yml → «нет источника счётчика «ci_jobs»» — "
            "красная строка, не молчание и не PASS")


def check_4_version_refusal() -> None:
    fn = getattr(hs, "python_version_refusal", None)
    if fn is None:
        rec(False, "T4 отказ PYTHON_TOO_OLD: у hs.py нет python_version_refusal — "
                   "старый интерпретатор падает SyntaxError, а не отказывает (MOD_OK)")
        return
    old = fn((3, 10, 5))
    old11 = fn((3, 11, 9))
    ok12 = fn((3, 12, 0)) is None
    ok14 = fn((3, 14, 4)) is None
    rec(bool(old) and "PYTHON_TOO_OLD" in old and bool(old11) and "PYTHON_TOO_OLD" in old11
        and ok12 and ok14,
        "T4 отказ PYTHON_TOO_OLD: 3.10/3.11 → сообщение с кодом, 3.12+ → None "
        "(fail-closed до разбора аргументов, не SyntaxError)")


def check_5_refusal_registry() -> None:
    fn = getattr(hs, "python_version_refusal", None)
    if fn is None:
        rec(False, "T5 host-only граница кода: у hs.py нет python_version_refusal — "
                   "именованного отказа порога среды не существует (MOD_OK)")
        return
    msg = fn((3, 11, 9)) or ""
    named = "PYTHON_TOO_OLD" in msg and "host-only" in msg
    try:
        spec = importlib.util.spec_from_file_location("_rt21_rc", RC)
        mod = importlib.util.module_from_spec(spec)
        sys.dont_write_bytecode = True
        spec.loader.exec_module(mod)
        absent_vocab = "PYTHON_TOO_OLD" not in mod.VOCABULARY
    except Exception as exc:  # noqa: BLE001 — MOD_OK-гвард
        rec(False, f"T5 словарь кодов не загружается: {type(exc).__name__}")
        return
    absent_json = False
    try:
        data = json.loads(RC_JSON.read_text(encoding="utf-8"))
        codes = {item["code"] for item in data.get("codes", [])}
        absent_json = "PYTHON_TOO_OLD" not in codes
    except (OSError, ValueError):
        absent_json = False
    rec(named and absent_vocab and absent_json,
        "T5 host-only граница кода: PYTHON_TOO_OLD назван в отказе hs.py (host-only), "
        "в словаре tool-card кода НЕТ — порог хоста вне контракта карточек (словарь "
        "v3/28 не тронут: разведка 3330/3332 — поправка словаря ломает "
        "provenance.schema_digest карточек и card_sha256 реестра)")


def check_6_readme_manifest_static() -> None:
    text = README.read_text(encoding="utf-8")
    prose_ok = ("7 job'ов" in text and "шесть job'ов" not in text
                and "Lean, QEMU-комнату" not in text)
    lean_ok = all(t in text for t in (
        "`Proofs.Negative`", "`Proofs.BridgeNegative`", "`Proofs.PartBridgeNegative`",
        "`Proofs.CompositionNegative`", "host-only", "`lean_wsl`",
        "`python bin/lean_ci_negative.py --run`"))
    start_ok = ("3.12" in text and "3.13" in text and "pip install jsonschema" in text)
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entries = data["python"]
        count = len(entries)
    except (OSError, ValueError, KeyError):
        rec(False, "T6 манифест не читается")
        return
    ids = [e.get("id") for e in entries]
    ok_count = count == 149 and "test_readme_truth.py" in ids
    entry_ok = False
    if "test_readme_truth.py" in ids:
        i = ids.index("test_readme_truth.py")
        e = entries[i]
        entry_ok = (e.get("minimum_checks") == 6
                    and e.get("runner") == "custom-main"
                    and e.get("path") == "tests/test_readme_truth.py"
                    and i > 0 and ids[i - 1] == "test_vitrina_r2.py")
    static_ok = False
    if INSTRUMENT.is_file():
        src = INSTRUMENT.read_text(encoding="utf-8")
        static_ok = all(t not in src for t in
                        ("import socket", "urllib", "requests", "http.client"))
    rec(prose_ok and lean_ok and start_ok and ok_count and entry_ok and static_ok,
        "T6 проза README истинна (7 job'ов цифрой, граница Lean точная, быстрый старт "
        "Python/jsonschema) + манифест 149 + entry после test_vitrina_r2.py (custom-main, "
        "minimum_checks 6) + статика прибора без socket/urllib/requests/http.client")


def main() -> int:
    check_1_job_drift()
    check_2_fresh_prose()
    check_3_fail_closed()
    check_4_version_refusal()
    check_5_refusal_registry()
    check_6_readme_manifest_static()
    for ok, desc in RESULTS:
        print(("[ok] " if ok else "[FAIL] ") + desc)
    failed = sum(1 for ok, _ in RESULTS if not ok)
    print(f"итог: {len(RESULTS) - failed}/6")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
