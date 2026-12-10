"""E-0146 LEAN-CI-NEGATIVE-R1 (№46, S): CI-джоба «Proofs.Negative обязан упасть».

RED на baseline ae63d93 (прогноз prereg — 0/6): все шесть красные отсутствием
инструментации среза — прибора bin/lean_ci_negative.py нет, джобы lean в
gates.yml нет, манифест 125 не содержит suite.

GREEN 6/6: self-test прибора 10/10 (8 негативных пойманы), песочница пина
(точный зелёный, floating красный, восстановление зелёное — урок №60),
инверсия fake lake (негатив rc=0 → прибор красный; негатив rc=1 → инверсия
зелёная), fail-closed (нет lake → красный НЕ N/A; gates.yml без джобы →
красный), мутационная гигиена (импорт негатива в агрегат → red; отсутствие
negative-файла → red), манифест 126 + живое дерево --check rc=0.

Структура: def main() + __main__-гейт — контракт custom-main манифеста тестов.

Запуск: python3 tests/test_lean_negative_gate.py (чистый Python, cargo не нужен).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "lean_ci_negative.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"
PROOFS_REL = "proofs"
WORKFLOW_REL = ".github/workflows/gates.yml"
DEFAULT_TARGETS = 'defaultTargets = ["Proofs"]'
NEGATIVES = [
    ("Proofs.Negative", "Negative.lean"),
    ("Proofs.BridgeNegative", "BridgeNegative.lean"),
    ("Proofs.PartBridgeNegative", "PartBridgeNegative.lean"),
    ("Proofs.CompositionNegative", "CompositionNegative.lean"),
]

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def invoke(args: list[str], root: Path | None = None,
           env_extra: dict | None = None) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(INSTRUMENT), *args]
    if root is not None:
        cmd.append(str(root))
    env = dict(os.environ)
    env.update(env_extra or {})
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=600, env=env)


def make_sandbox(root: Path, pin: str = "leanprover/lean4:v4.36.0-rc2", neg_files: bool = True,
                 import_negative: bool = False, workflow: bool = True,
                 default_targets: bool = True) -> None:
    (root / PROOFS_REL / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
    (root / PROOFS_REL / "lean-toolchain").write_text(pin + "\n", encoding="utf-8")
    targets = DEFAULT_TARGETS if default_targets else 'defaultTargets = ["Proofs", "Extra"]'
    (root / PROOFS_REL / "lakefile.toml").write_text(
        'name = "proofs"\nversion = "0.1.0"\n' + targets
        + '\n\n[[lean_lib]]\nname = "Proofs"\n', encoding="utf-8")
    agg = "import Proofs.Policy\n" + ("import Proofs.Negative\n" if import_negative else "")
    (root / PROOFS_REL / "Proofs.lean").write_text(agg, encoding="utf-8")
    files = NEGATIVES if neg_files else NEGATIVES[:3]
    for _t, fname in files:
        (root / PROOFS_REL / "Proofs" / fname).write_text("/- негатив -/\n", encoding="utf-8")
    wf = ["name: gates", "jobs:"]
    if workflow:
        wf += ["  lean:", "    steps:",
               "      - run: python3 bin/lean_ci_negative.py --run",
               "      # ПОЛИТИКА ТУЛЧЕЙНА: единственный источник пина",
               '      - run: elan toolchain install "$(cat proofs/lean-toolchain)"']
    (root / WORKFLOW_REL).write_text("\n".join(wf) + "\n", encoding="utf-8")


def write_fake_lake(path: Path, mode: str) -> None:
    body = {
        "good": '#!/bin/bash\nif [ "$1" = "build" ] && [ "$#" -eq 1 ]; then exit 0; fi\nexit 1\n',
        "neg_compiles": "#!/bin/bash\nexit 0\n",
        "pos_fails": "#!/bin/bash\nexit 1\n",
    }[mode]
    path.write_text(body, encoding="utf-8")
    path.chmod(0o755)


def main() -> int:
    # 1. прибор существует; --self-test 10/10 rc=0 (fail-closed)
    if INSTRUMENT.exists():
        proc = invoke(["--self-test"])
        ok = proc.returncode == 0 and "проверок: 10; провалов: 0" in proc.stdout
        check(ok, f"прибор lean_ci_negative.py: self-test 10/10 rc=0 (rc={proc.returncode})")
    else:
        check(False, "прибор bin/lean_ci_negative.py существует (fail-closed)")

    # 2. песочница пина: точный зелёный, floating красный, восстановление зелёное (урок №60)
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="lcn-suite-") as base:
            d = Path(base)
            sb = d / "pin"
            make_sandbox(sb)
            ok_valid = invoke(["--check"], sb).returncode == 0
            tcf = sb / PROOFS_REL / "lean-toolchain"
            saved = tcf.read_text(encoding="utf-8")
            tcf.write_text("leanprover/lean4:stable\n", encoding="utf-8")
            ok_floating = invoke(["--check"], sb).returncode != 0
            tcf.write_text(saved, encoding="utf-8")
            ok_restored = invoke(["--check"], sb).returncode == 0
            check(ok_valid and ok_floating and ok_restored,
                  f"песочница пина: точный зелёный ({ok_valid}), floating красный "
                  f"({ok_floating}), восстановление зелёное ({ok_restored}) — урок №60")
    else:
        check(False, "песочница пина: прибор существует (fail-closed)")

    # 3. инверсия: негатив rc=0 → прибор красный; негатив rc=1 → зелёная
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="lcn-suite-") as base:
            d = Path(base)
            good = d / "inv"
            make_sandbox(good)
            fk_neg0 = d / "lake_neg0.sh"
            write_fake_lake(fk_neg0, "neg_compiles")
            r1 = invoke(["--run"], good, {"LEAN_CI_LAKE_BIN": str(fk_neg0)})
            fk_good = d / "lake_good.sh"
            write_fake_lake(fk_good, "good")
            r2 = invoke(["--run"], good, {"LEAN_CI_LAKE_BIN": str(fk_good)})
            check(r1.returncode != 0 and "ПРОВЕРКА НЕ РАБОТАЕТ" in r1.stdout
                  and r2.returncode == 0,
                  f"инверсия: негатив собирается → прибор красный ({r1.returncode != 0}); "
                  f"негатив падает → инверсия зелёная ({r2.returncode == 0})")
    else:
        check(False, "инверсия fake lake: прибор существует (fail-closed)")

    # 4. fail-closed: нет lake → красный НЕ N/A; gates.yml без джобы lean → красный
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="lcn-suite-") as base:
            d = Path(base)
            good = d / "fc"
            make_sandbox(good)
            r3 = invoke(["--run"], good, {"LEAN_CI_LAKE_BIN": str(d / "lake-missing.sh")})
            nojob = d / "nojob"
            make_sandbox(nojob, workflow=False)
            r4 = invoke(["--check"], nojob)
            check(r3.returncode != 0 and "fail-closed" in r3.stdout
                  and "НЕ N/A" in r3.stdout and r4.returncode != 0,
                  f"fail-closed: нет lake → красный НЕ N/A ({r3.returncode != 0}); "
                  f"gates.yml без джобы lean → красный ({r4.returncode != 0})")
    else:
        check(False, "fail-closed: прибор существует (fail-closed)")

    # 5. мутационная гигиена: импорт негатива в агрегат → red; отсутствие файла → red
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="lcn-suite-") as base:
            d = Path(base)
            leak = d / "leak"
            make_sandbox(leak, import_negative=True)
            r5 = invoke(["--check"], leak)
            miss = d / "miss"
            make_sandbox(miss, neg_files=False)
            r6 = invoke(["--check"], miss)
            check(r5.returncode != 0 and r6.returncode != 0,
                  f"мутационная гигиена: импорт негатива в агрегат → красный "
                  f"({r5.returncode != 0}); отсутствие negative-файла → красный "
                  f"({r6.returncode != 0})")
    else:
        check(False, "мутационная гигиена: прибор существует (fail-closed)")

    # 6. манифест: suite зарегистрирован (custom-main), 126 Python + живое дерево --check rc=0
    entry = None
    count = 0
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entry = next((row for row in data["python"]
                      if row.get("id") == "test_lean_negative_gate.py"), None)
        count = len(data["python"])
    except (json.JSONDecodeError, KeyError, OSError):
        pass
    ok_manifest = (entry is not None and entry.get("runner") == "custom-main"
                   and entry.get("minimum_checks") == 6 and count == 146)
    ok_live = False
    if INSTRUMENT.exists():
        proc = invoke(["--check"])
        ok_live = proc.returncode == 0
    check(ok_manifest and ok_live,
          f"манифест: test_lean_negative_gate.py custom-main minimum_checks 6, "
          f"Python {count}/146; живое дерево --check rc=0 ({ok_live})")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
