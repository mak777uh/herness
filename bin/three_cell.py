#!/usr/bin/env python3
"""E-0148 3CELL-R1 (№47.2, фаза 4): трёхъячеистый прогон — прибор fail-closed.

--check [ROOT]  статические инварианты ThreeCell.lean и дерева (маркеры
                R1-R3, sorry красный, импорт в агрегате, негативы не в
                агрегате, ровно 4 негативных файла, lakefile defaultTargets)
--runs           детерминированное зеркало-свидетельство законов R1-R3
                трёх ячеек (фиксированная матрица, без случайности)
--self-test     10 кейсов (2 позитивных + 8 негативных) на песочнице;
                мутанты через env THREE_CELL_MUT: remote, unit, regroup

Прибор читает, не действует: файлы дерева не пишет. Fail-closed:
отсутствие модуля/маркера/импорта/негатива = красный, НЕ N/A.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

MUT = os.environ.get("THREE_CELL_MUT", "")
NEGATIVES = ["BridgeNegative.lean", "CompositionNegative.lean",
             "Negative.lean", "PartBridgeNegative.lean"]
MARKERS = [
    "import Proofs.Policy",
    "import Proofs.Compose",
    "def chain3",
    "theorem remote_deny_visible",
    "theorem middle_unit_neutral",
    "theorem chain3_regroup",
]
NEG_IMPORTS = ["import Proofs.Negative", "import Proofs.BridgeNegative",
               "import Proofs.PartBridgeNegative", "import Proofs.CompositionNegative"]


# ---- зеркало модели Policy (точное совпадение, запрет сильнее разрешения) ----

def _match(rule: dict, tool: str, action: str, resource: str) -> bool:
    return (rule["tool"] == tool and rule["action"] == action
            and rule["resource"] == resource)


def has_allow(rules: list, tool: str, action: str, resource: str) -> bool:
    return any(_match(r, tool, action, resource) and r["effect"] == "allow"
               for r in rules)


def has_deny(rules: list, tool: str, action: str, resource: str) -> bool:
    return any(_match(r, tool, action, resource) and r["effect"] == "deny"
               for r in rules)


def policy_allows(rules: list, tool: str, action: str, resource: str) -> bool:
    if MUT == "remote":
        return has_allow(rules, tool, action, resource)
    return (has_allow(rules, tool, action, resource)
            and not has_deny(rules, tool, action, resource))


def mirror_unit_middle() -> list:
    if MUT == "unit":
        return [{"tool": "t1", "action": "read", "resource": "r1", "effect": "allow"}]
    return []


def mirror_chain3(a: list, b: list, c: list) -> list:
    if MUT == "regroup":
        return list(a) + list(b) + list(c) + list(c)
    return list(a) + list(b) + list(c)


# ---- фиксированная матрица трёх ячеек (детерминизм, без случайности) ----

A1 = [
    {"tool": "t1", "action": "read", "resource": "r1", "effect": "allow"},
    {"tool": "t2", "action": "write", "resource": "r2", "effect": "allow"},
]
A2 = []
B1 = [
    {"tool": "t2", "action": "write", "resource": "r2", "effect": "allow"},
]
B2 = []
B3 = [
    {"tool": "t1", "action": "read", "resource": "r1", "effect": "allow"},
    {"tool": "t2", "action": "read", "resource": "r2", "effect": "deny"},
]
C1 = [
    {"tool": "t1", "action": "read", "resource": "r1", "effect": "allow"},
    {"tool": "t3", "action": "read", "resource": "r2", "effect": "allow"},
]
C2 = [
    {"tool": "t1", "action": "read", "resource": "r1", "effect": "deny"},
    {"tool": "t2", "action": "write", "resource": "r2", "effect": "deny"},
]
C3 = []
AS = [A1, A2]
BS = [B1, B2, B3]
CS = [C1, C2, C3]
QUERIES = [(t, a, r) for t in ("t1", "t2", "t3")
           for a in ("read", "write") for r in ("r1", "r2")]


def compute_laws() -> dict:
    ok = {"R1": 0, "R2": 0, "R3": 0}
    total = {"R1": 0, "R2": 0, "R3": 0}
    for (tool, action, resource) in QUERIES:
        # R1: A видит ограничения C через B — кейсы, где горит ТОЛЬКО
        # запрет C (локальные allow A/B есть, локальных запретов нет)
        for a in AS:
            for b in BS:
                for c in CS:
                    if (has_deny(c, tool, action, resource)
                            and not has_deny(a, tool, action, resource)
                            and not has_deny(b, tool, action, resource)):
                        total["R1"] += 1
                        if policy_allows(
                                mirror_chain3(a, b, c),
                                tool, action, resource) is False:
                            ok["R1"] += 1
        # R2: пустая средняя ячейка нейтральна (структура + вердикт)
        for a in AS:
            for c in CS:
                total["R2"] += 1
                lhs = mirror_chain3(a, mirror_unit_middle(), c)
                rhs = list(a) + list(c)
                if (lhs == rhs
                        and policy_allows(lhs, tool, action, resource)
                        == policy_allows(rhs, tool, action, resource)):
                    ok["R2"] += 1
        # R3: группировка ячеек не влияет (структура + вердикт)
        for a in AS:
            for b in BS:
                for c in CS:
                    total["R3"] += 1
                    lhs = mirror_chain3(a, b, c)
                    rhs = list(a) + list(b) + list(c)
                    if (lhs == rhs
                            and policy_allows(lhs, tool, action, resource)
                            == policy_allows(rhs, tool, action, resource)):
                        ok["R3"] += 1
    return {"ok": ok, "total": total}


def run_runs() -> int:
    res = compute_laws()
    ok, total = res["ok"], res["total"]
    for law in ("R1", "R2", "R3"):
        print(f"закон {law}: {ok[law]}/{total[law]}")
    if all(total[l] > 0 and ok[l] == total[l] for l in ("R1", "R2", "R3")):
        print("итог: законы OK")
        return 0
    print("итог: законы КРАСНЫЕ")
    return 1


def run_check(root: Path) -> int:
    problems = 0
    cpath = root / "proofs" / "Proofs" / "ThreeCell.lean"
    if not cpath.is_file():
        print("[FAIL] proofs/Proofs/ThreeCell.lean отсутствует — fail-closed, НЕ N/A")
        return 1
    text = cpath.read_text(encoding="utf-8")
    if not text.strip():
        print("[FAIL] ThreeCell.lean пустой")
        problems += 1
    for marker in MARKERS:
        if marker not in text:
            print(f"[FAIL] маркер отсутствует: {marker}")
            problems += 1
    if "sorry" in text:
        print("[FAIL] sorry в ThreeCell.lean — незакрытая дыра красная")
        problems += 1
    agg_path = root / "proofs" / "Proofs.lean"
    agg = agg_path.read_text(encoding="utf-8") if agg_path.is_file() else ""
    if "import Proofs.ThreeCell" not in agg:
        print("[FAIL] Proofs.lean НЕ импортирует Proofs.ThreeCell — модуль вне агрегата")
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
    print("ThreeCell.lean: маркеры R1–R3 на месте, sorry нет; агрегат импортирует ThreeCell, негативы не в агрегате")
    print(f"негативных файлов: 4 (инвариант цикла 37); lakefile defaultTargets [Proofs]")
    print("итог: инварианты OK")
    return 0


FULL_THREE = "\n".join(MARKERS) + "\n/- синтетический модуль песочницы -/\n"


def make_sandbox(root: Path, cell_text, aggregate: str,
                 extra_negative: bool = False) -> Path:
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    if cell_text is not None:
        (root / "proofs" / "Proofs" / "ThreeCell.lean").write_text(cell_text, encoding="utf-8")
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
    env.pop("THREE_CELL_MUT", None)
    if mut:
        env["THREE_CELL_MUT"] = mut
    cmd = [sys.executable, str(Path(__file__).resolve()), *args]
    if root is not None:
        cmd.append(str(root))
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=180, env=env)


def run_self_test() -> int:
    results = []
    with tempfile.TemporaryDirectory(prefix="three-cell-st-") as tmp:
        base = Path(tmp)
        sb = make_sandbox(base / "ok", FULL_THREE, "import Proofs.ThreeCell\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode == 0 and "инварианты OK" in r.stdout,
                        f"полный контракт: --check rc=0 инварианты OK (rc={r.returncode})"))
        r = invoke(["--runs"])
        results.append((r.returncode == 0 and "итог: законы OK" in r.stdout,
                        f"--runs без мутантов rc=0 законы OK (rc={r.returncode})"))
        for mut, law in (("remote", "R1"), ("unit", "R2"), ("regroup", "R3")):
            r = invoke(["--runs"], mut=mut)
            results.append((r.returncode != 0 and law in r.stdout,
                            f"мутант {mut}: --runs красный, закон {law} ({r.returncode != 0})"))
        sb = make_sandbox(base / "nomod", None, "import Proofs.ThreeCell\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0 and "НЕ N/A" in r.stdout,
                        f"ThreeCell.lean отсутствует: --check красный fail-closed НЕ N/A ({r.returncode != 0})"))
        broken = FULL_THREE.replace("theorem remote_deny_visible", "theorem removed_visible")
        sb = make_sandbox(base / "nomarker", broken, "import Proofs.ThreeCell\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0,
                        f"маркер remote_deny_visible вырезан: --check красный ({r.returncode != 0})"))
        sorry = FULL_THREE + "theorem broken_syn : True := sorry\n"
        sb = make_sandbox(base / "sorry", sorry, "import Proofs.ThreeCell\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0,
                        f"sorry в модуле: --check красный ({r.returncode != 0})"))
        sb = make_sandbox(base / "noimp", FULL_THREE, "import Proofs.Policy\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0,
                        f"Proofs.lean без импорта ThreeCell: --check красный ({r.returncode != 0})"))
        sb = make_sandbox(base / "fifth", FULL_THREE, "import Proofs.ThreeCell\n",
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
