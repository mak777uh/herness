"""E-0151 POLICY-DIFF-TEMPLATES-R1 (№48-хвост, дополнение к №25/E-0150):
сверка политики на ШАБЛОННЫХ правилах — живой Lean-оракул
Match.policyAllowsG на полной политике (23 правила, `**`/`*`/`!` и
implied) против дословного Python-переноса из core-rs/src/admit.rs.

RED на baseline 4013dbb (прогноз prereg — 0/6): все шесть красные
отсутствием инструментации среза — режимов --templates/--self-test в
приборе нет, docstring ещё ссылается на устаревший loopmod.rs, suite в
манифесте отсутствует (130).

GREEN 6/6: self-test 5/5 (stub-подмены оракула пойманы: переворот
значения → rc=1, неверное число → rc=2, отсутствие lean → rc=2 честный
N/A), живое дерево статика (policy.json 23/21, матрица 18x16=288
фиксирована, docstring admit.rs), артефакт-разделение (старый
policy-diff.txt «Lean недоступен» не тронут — C-0277 replay жив) +
контур цикла 37 (match_gate --check, lean_ci_negative --check),
песочница зелёная через stub (18/18, артефакт байт-в-байт),
негатив-контроль, манифест 131.

Структура: def main() + __Main__-гейт — контракт custom-main манифеста.

Запуск: python3 tests/test_policy_diff_templates.py (чистый Python,
cargo/lake не нужны; живой lean НЕ требуется — stub-песочница).
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "policy_diff.py"
MATCH_GATE = ROOT / "bin" / "match_gate.py"
LEAN_CI = ROOT / "bin" / "lean_ci_negative.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"
POLICY = ROOT / "lab" / "tools" / "policy.json"
OLD_ARTIFACT = ROOT / "research" / "outputs" / "policy-diff.txt"
AGG = ROOT / "proofs" / "Proofs.lean"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def invoke(args, env_extra=None, timeout=300):
    import os
    env = dict(os.environ)
    env.pop("HERNESS_LEAN_BIN", None)
    if env_extra:
        env.update(env_extra)
    return subprocess.run([sys.executable, str(INSTRUMENT), *args],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, env=env)


def load_module():
    """Прибор как модуль: фикстуры песочницы берутся из него самого."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import bin.policy_diff as mod  # noqa: PLC0415
    return mod


def stub_case(base: Path, stub_values=None, no_lean=False):
    """Песочница прибора + stub-оракул; возвращает (rc, вывод, артефакт)."""
    mod = load_module()
    root = mod._fixture_sandbox(base)
    import os
    env = dict(os.environ)
    if no_lean:
        empty = base / "nolean-bin"
        empty.mkdir(exist_ok=True)
        env["HERNESS_LEAN_BIN"] = str(empty)
    else:
        stubdir = base / "stub-bin"
        mod._stub_lean(stubdir,
                       stub_values if stub_values is not None else mod.HAND_EXPECTED)
        env["HERNESS_LEAN_BIN"] = str(stubdir)
    proc = subprocess.run(
        [sys.executable, str(INSTRUMENT), "--templates", str(root)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=env, timeout=300)
    artifact = (root / "research" / "outputs" / "policy-diff-templates.txt")
    text = artifact.read_text(encoding="utf-8") if artifact.is_file() else ""
    return proc.returncode, (proc.stdout or "") + (proc.stderr or ""), text


def main() -> int:
    # 1. прибор существует; --self-test 5/5 rc=0 (fail-closed)
    if INSTRUMENT.exists():
        proc = invoke(["--self-test"])
        ok = proc.returncode == 0 and "проверок: 5; провалов: 0" in proc.stdout
        check(ok, f"прибор policy_diff.py: self-test 5/5 rc=0 (rc={proc.returncode})")
    else:
        check(False, "прибор bin/policy_diff.py существует (fail-closed)")

    # 2. живое дерево статика: policy.json 23/21, матрица 288, docstring admit.rs
    try:
        mod = load_module()
        rules = json.loads(POLICY.read_text(encoding="utf-8"))["rules"]
        exact = len(mod.exact_rules(rules))
        pairs = len(mod.template_pairs(rules))
        resources = len(mod.TEMPLATE_RESOURCES)
        src = INSTRUMENT.read_text(encoding="utf-8")
        ok_matrix = (len(rules) == 23 and exact == 2 and pairs == 18
                      and resources == 16 and pairs * resources == 288)
        ok_random = "import random" not in src
        ok_doc = ("admit.rs" in src) and ("loopmod.rs (после R8)" not in src)
        check(ok_matrix and ok_random and ok_doc,
              f"статика: policy.json правил {len(rules)} (точных {exact}, "
              f"шаблонных {len(rules) - exact}), пары {pairs} x ресурсы "
              f"{resources} = {pairs * resources} фиксированы ({ok_matrix}); "
              f"без случайности ({ok_random}); docstring admit.rs, устаревшая "
              f"ссылка «loopmod.rs (после R8)» убрана ({ok_doc})")
    except (AttributeError, ImportError, OSError, json.JSONDecodeError) as exc:
        check(False, f"статика: прибор несёт матрицу среза ({type(exc).__name__}: {exc})")

    # 3. артефакт-разделение + контур цикла 37 (match_gate --check, lean_ci_negative --check)
    src = INSTRUMENT.read_text(encoding="utf-8") if INSTRUMENT.is_file() else ""
    old_text = OLD_ARTIFACT.read_text(encoding="utf-8") if OLD_ARTIFACT.is_file() else ""
    ok_sep = ("policy-diff-templates.txt" in src) and ("Lean недоступен" in old_text)
    rc_mg = subprocess.run([sys.executable, str(MATCH_GATE), "--check", str(ROOT)],
                           capture_output=True, text=True, timeout=300).returncode
    rc_lci = subprocess.run([sys.executable, str(LEAN_CI), "--check", str(ROOT)],
                            capture_output=True, text=True, timeout=300).returncode
    check(ok_sep and rc_mg == 0 and rc_lci == 0,
          f"артефакт-разделение: policy-diff-templates.txt в приборе, старый "
          f"policy-diff.txt «Lean недоступен» не тронут ({ok_sep}); "
          f"match_gate --check rc=0 ({rc_mg == 0}); lean_ci_negative --check "
          f"rc=0 — контур цикла 37 ({rc_lci == 0})")

    # 4. песочница зелёная через stub: 18/18 + артефакт байт-в-байт
    try:
        with tempfile.TemporaryDirectory(prefix="pdft-suite-") as base0:
            base = Path(base0)
            rc1, out1, art1 = stub_case(base / "a")
            rc2, _, art2 = stub_case(base / "b")
            ok = (rc1 == 0 and "совпало: 18 из 18" in out1
                  and "совпало: 18 из 18" in art1 and rc2 == 0 and art1 == art2)
            check(ok, f"песочница через stub: rc=0 18/18 ({rc1 == 0}); артефакт "
                      f"повтор байт-в-байт ({art1 == art2})")
    except (AttributeError, ImportError, OSError) as exc:
        check(False, f"песочница: прибор несёт режим --templates ({type(exc).__name__}: {exc})")

    # 5. негатив-контроль: переворот → rc=1; число → rc=2; отсутствие lean → rc=2 N/A
    try:
        with tempfile.TemporaryDirectory(prefix="pdft-suite-") as base0:
            base = Path(base0)
            mod = load_module()
            rcf, _, _ = stub_case(base / "f", [not mod.HAND_EXPECTED[0]] + mod.HAND_EXPECTED[1:])
            rcc, _, _ = stub_case(base / "c", mod.HAND_EXPECTED[:-1])
            rcn, outn, _ = stub_case(base / "n", no_lean=True)
            ok = (rcf == 1 and rcc == 2 and rcn == 2 and "N/A, не зелёный" in outn)
            check(ok, f"негатив-контроль: переворот → rc=1 ({rcf == 1}); неверное "
                      f"число → rc=2 ({rcc == 2}); lean отсутствует → rc=2 честный "
                      f"N/A ({rcn == 2 and 'N/A, не зелёный' in outn})")
    except (AttributeError, ImportError, OSError) as exc:
        check(False, f"негатив-контроль: фикстуры прибора доступны ({type(exc).__name__}: {exc})")

    # 6. манифест 131 + свой entry + агрегат импортирует Match
    entry = None
    count = 0
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entry = next((row for row in data["python"]
                      if row.get("id") == "test_policy_diff_templates.py"), None)
        count = len(data["python"])
    except (json.JSONDecodeError, KeyError, OSError):
        pass
    ok_manifest = (entry is not None and entry.get("runner") == "custom-main"
                   and entry.get("minimum_checks") == 6 and count == 138)
    agg = AGG.read_text(encoding="utf-8") if AGG.is_file() else ""
    ok_agg = "import Proofs.Match" in agg
    check(ok_manifest and ok_agg,
          f"манифест: test_policy_diff_templates.py custom-main minimum_checks 6, "
          f"Python {count}/138; Proofs.lean импортирует Match ({ok_agg})")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
