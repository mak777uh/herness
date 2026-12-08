#!/usr/bin/env python3
"""E-0149 REFUSE-R1 (№47.3, фаза 4): отказ до соединения с причиной — прибор fail-closed.

--check [ROOT]  статические инварианты Refuse.lean и дерева (маркеры
                FR1–FR3, sorry красный, импорт в агрегате, негативы не в
                агрегате, ровно 4 негативных файла, lakefile defaultTargets)
--runs           детерминированное зеркало-свидетельство законов FR1–FR3
                на фиксированной матрице 16 пар пулов (без случайности)
--self-test     10 кейсов (2 позитивных + 3 мутанта + 5 fail-closed) на
                песочнице; мутанты через env REFUSE_GATE_MUT: witness,
                silent, false

Прибор читает, не действует: файлы дерева не пишет. Fail-closed:
отсутствие модуля/маркера/импорта/негатива = красный, НЕ N/A.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

MUT = os.environ.get("REFUSE_GATE_MUT", "")
NEGATIVES = ["BridgeNegative.lean", "CompositionNegative.lean",
             "Negative.lean", "PartBridgeNegative.lean"]
MARKERS = [
    "import Proofs.PartBridge",
    "theorem refuse_reason_exists",
    "theorem reason_refutes_bridge",
    "theorem compat_from_no_reason",
]
NEG_IMPORTS = ["import Proofs.Negative", "import Proofs.BridgeNegative",
               "import Proofs.PartBridgeNegative", "import Proofs.CompositionNegative"]


# ---- зеркало модели PartBridge (точное совпадение: clashes = duty/deny на общей цели) ----

def _rule(subject: str, action: str, resource: str, effect: str) -> dict:
    return {"subject": subject, "action": action, "resource": resource,
            "effect": effect}


def same_target(r: dict, s: dict) -> bool:
    return (r["subject"] == s["subject"] and r["action"] == s["action"]
            and r["resource"] == s["resource"])


def clashes(r: dict, s: dict) -> bool:
    if not same_target(r, s):
        return False
    return ((r["effect"] == "duty" and s["effect"] == "deny")
            or (r["effect"] == "deny" and s["effect"] == "duty"))


def compat_check(a_rules: list, b_rules: list) -> bool:
    return not any(clashes(ra, rb) for ra in a_rules for rb in b_rules)


def bridge_decision(a_rules: list, b_rules: list):
    """Вердикт моста до соединения: (ok, reason).

    Норма: несовместимость = отказ с причиной-свидетелем (FR1),
    совместимость = мост строится (FR3), свидетель опровергает мост (FR2).
    Мутанты REFUSE_GATE_MUT — нарушение одного из законов:
      witness — мост строится вопреки свидетелю (ломает FR2);
      silent  — отказ без причины (ломает FR1);
      false   — ложный отказ совместимой паре (ломает FR3).
    """
    for ra in a_rules:
        for rb in b_rules:
            if clashes(ra, rb):
                if MUT == "witness":
                    return (True, None)
                if MUT == "silent":
                    return (False, None)
                return (False, (ra, rb))
    if MUT == "false":
        return (False, None)
    return (True, None)


# ---- фиксированная матрица пулов 4×4 (детерминизм, без случайности) ----

A1 = [_rule("s", "read", "t1", "duty")]
A2 = [_rule("s", "read", "t2", "deny")]
A3 = [_rule("s", "read", "t1", "allow")]
A4 = [_rule("s", "read", "t3", "duty"), _rule("s", "read", "t1", "allow")]
B1 = [_rule("s", "read", "t1", "deny")]
B2 = [_rule("s", "read", "t2", "duty")]
B3 = [_rule("s", "read", "t2", "allow")]
B4 = [_rule("s", "read", "t3", "deny")]
AS = [A1, A2, A3, A4]
BS = [B1, B2, B3, B4]


def compute_laws() -> dict:
    ok = {"FR1": 0, "FR2": 0, "FR3": 0}
    total = {"FR1": 0, "FR2": 0, "FR3": 0}
    for a in AS:
        for b in BS:
            compatible = compat_check(a, b)
            # FR1: несовместимость = отказ с причиной-свидетелем
            if not compatible:
                total["FR1"] += 1
                okc, reason = bridge_decision(a, b)
                if (okc is False and reason is not None
                        and reason[0] in a and reason[1] in b
                        and clashes(reason[0], reason[1])):
                    ok["FR1"] += 1
            # FR2: каждая конфликтная пара правил опровергает мост
            for ra in a:
                for rb in b:
                    if clashes(ra, rb):
                        total["FR2"] += 1
                        okc2, _reason2 = bridge_decision(a, b)
                        if okc2 is False:
                            ok["FR2"] += 1
            # FR3: совместимость = мост строится (нет ложных отказов)
            if compatible:
                total["FR3"] += 1
                okc3, _reason3 = bridge_decision(a, b)
                if okc3 is True:
                    ok["FR3"] += 1
    return {"ok": ok, "total": total}


def run_runs() -> int:
    res = compute_laws()
    ok, total = res["ok"], res["total"]
    for law in ("FR1", "FR2", "FR3"):
        print(f"закон {law}: {ok[law]}/{total[law]}")
    if all(total[l] > 0 and ok[l] == total[l] for l in ("FR1", "FR2", "FR3")):
        print("итог: законы OK")
        return 0
    print("итог: законы КРАСНЫЕ")
    return 1


def run_check(root: Path) -> int:
    problems = 0
    rpath = root / "proofs" / "Proofs" / "Refuse.lean"
    if not rpath.is_file():
        print("[FAIL] proofs/Proofs/Refuse.lean отсутствует — fail-closed, НЕ N/A")
        return 1
    text = rpath.read_text(encoding="utf-8")
    if not text.strip():
        print("[FAIL] Refuse.lean пустой")
        problems += 1
    for marker in MARKERS:
        if marker not in text:
            print(f"[FAIL] маркер отсутствует: {marker}")
            problems += 1
    if "sorry" in text:
        print("[FAIL] sorry в Refuse.lean — незакрытая дыра красная")
        problems += 1
    agg_path = root / "proofs" / "Proofs.lean"
    agg = agg_path.read_text(encoding="utf-8") if agg_path.is_file() else ""
    if "import Proofs.Refuse" not in agg:
        print("[FAIL] Proofs.lean НЕ импортирует Proofs.Refuse — модуль вне агрегата")
        problems += 1
    for ni in NEG_IMPORTS:
        if ni in agg:
            print(f"[FAIL] агрегат импортирует негатив: {ni}")
            problems += 1
    proofs_dir = root / "proofs" / "Proofs"
    negs = sorted(p.name for p in proofs_dir.glob("*Negative*.lean")) if proofs_dir.is_dir() else []
    if negs != NEGATIVES:
        print(f"[FAIL] негативных файлов {len(negs)} (ожидаются ровно 4) — инвариант цикла 37")
        problems += 1
    lake = root / "proofs" / "lakefile.toml"
    ltext = lake.read_text(encoding="utf-8") if lake.is_file() else ""
    if 'defaultTargets = ["Proofs"]' not in ltext:
        print("[FAIL] lakefile defaultTargets != [Proofs]")
        problems += 1
    if problems:
        print(f"итог: инварианты КРАСНЫЕ ({problems})")
        return 1
    print("Refuse.lean: маркеры FR1–FR3 на месте, sorry нет; агрегат импортирует Refuse, негативы не в агрегате")
    print("негативных файлов: 4 (инвариант цикла 37); lakefile defaultTargets [Proofs]")
    print("итог: инварианты OK")
    return 0


FULL_REFUSE = "\n".join(MARKERS) + "\n/- синтетический модуль песочницы -/\n"


def make_sandbox(root: Path, mod_text, aggregate: str,
                 extra_negative: bool = False) -> Path:
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    if mod_text is not None:
        (root / "proofs" / "Proofs" / "Refuse.lean").write_text(mod_text, encoding="utf-8")
    (root / "proofs" / "Proofs.lean").write_text(aggregate, encoding="utf-8")
    for n in NEGATIVES:
        (root / "proofs" / "Proofs" / n).write_text("/- негатив -/\n", encoding="utf-8")
    if extra_negative:
        (root / "proofs" / "Proofs" / "ExtraNegative.lean").write_text("/- негатив -/\n", encoding="utf-8")
    (root / "proofs" / "lakefile.toml").write_text(
        'name = "proofs"\nversion = "0.1.0"\ndefaultTargets = ["Proofs"]\n\n'
        '[[lean_lib]]\nname = "Proofs"\n', encoding="utf-8")
    return root


def invoke(args, root=None, mut=None):
    env = dict(os.environ)
    env.pop("REFUSE_GATE_MUT", None)
    if mut:
        env["REFUSE_GATE_MUT"] = mut
    cmd = [sys.executable, str(Path(__file__).resolve()), *args]
    if root is not None:
        cmd.append(str(root))
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=180, env=env)


def run_self_test() -> int:
    results = []
    with tempfile.TemporaryDirectory(prefix="refuse-st-") as tmp:
        base = Path(tmp)
        sb = make_sandbox(base / "ok", FULL_REFUSE, "import Proofs.Refuse\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode == 0 and "инварианты OK" in r.stdout,
                        f"полный контракт: --check rc=0 инварианты OK (rc={r.returncode})"))
        r = invoke(["--runs"])
        results.append((r.returncode == 0 and "итог: законы OK" in r.stdout,
                        f"--runs без мутантов rc=0 законы OK (rc={r.returncode})"))
        for mut, law in (("witness", "FR2"), ("silent", "FR1"), ("false", "FR3")):
            r = invoke(["--runs"], mut=mut)
            results.append((r.returncode != 0 and law in r.stdout,
                            f"мутант {mut}: --runs красный, закон {law} ({r.returncode != 0})"))
        sb = make_sandbox(base / "nomod", None, "import Proofs.Refuse\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0 and "НЕ N/A" in r.stdout,
                        f"Refuse.lean отсутствует: --check красный fail-closed НЕ N/A ({r.returncode != 0})"))
        broken = FULL_REFUSE.replace("theorem refuse_reason_exists", "theorem removed_visible")
        sb = make_sandbox(base / "nomarker", broken, "import Proofs.Refuse\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0,
                        f"маркер refuse_reason_exists вырезан: --check красный ({r.returncode != 0})"))
        sorry = FULL_REFUSE + "theorem broken_syn : True := sorry\n"
        sb = make_sandbox(base / "sorry", sorry, "import Proofs.Refuse\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0,
                        f"sorry в модуле: --check красный ({r.returncode != 0})"))
        sb = make_sandbox(base / "noimp", FULL_REFUSE, "import Proofs.Policy\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0,
                        f"Proofs.lean без импорта Refuse: --check красный ({r.returncode != 0})"))
        sb = make_sandbox(base / "fifth", FULL_REFUSE, "import Proofs.Refuse\n",
                          extra_negative=True)
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0,
                        f"пятый негатив: --check красный — ровно 4, инвариант цикла 37 ({r.returncode != 0})"))
    failed = sum(0 if flag else 1 for flag, _ in results)
    for flag, message in results:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(results)}; провалов: {failed}")
    return 1 if failed else 0


def main(argv: list) -> int:
    if "--self-test" in argv:
        return run_self_test()
    if "--runs" in argv:
        return run_runs()
    if "--check" in argv:
        idx = argv.index("--check")
        root = Path(argv[idx + 1]) if len(argv) > idx + 1 else Path.cwd()
        return run_check(root)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
