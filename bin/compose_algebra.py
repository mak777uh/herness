#!/usr/bin/env python3
"""E-0147 COMPOSE-R1 (№47.1, фаза 4): алгебра композиции политик — прибор fail-closed.

--check [ROOT]  статические инварианты Compose.lean и дерева (маркеры M1-M4,
                sorry красный, импорт в агрегате, негативы не в агрегате,
                ровно 4 негативных файла, lakefile defaultTargets)
--laws          детерминированное зеркало-свидетельство законов M1-M4
                (фиксированная матрица кейсов, без случайности)
--self-test     10 кейсов (2 позитивных + 8 негативных) на песочнице;
                мутанты через env COMPOSE_ALGEBRA_MUT: assoc, unit, deny, allow

Прибор читает, не действует: файлы дерева не пишет. Fail-closed:
отсутствие модуля/маркера/импорта/негатива = красный, НЕ N/A.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

MUT = os.environ.get("COMPOSE_ALGEBRA_MUT", "")
NEGATIVES = ["BridgeNegative.lean", "CompositionNegative.lean",
             "Negative.lean", "PartBridgeNegative.lean"]
MARKERS = [
    "import Proofs.Policy",
    "def unit",
    "def compose",
    "theorem compose_assoc",
    "theorem compose_unit_left",
    "theorem compose_unit_right",
    "theorem deny_inherits_left",
    "theorem deny_inherits_right",
    "theorem compose_needs_allow",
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
    if MUT == "deny":
        return has_allow(rules, tool, action, resource)
    if MUT == "allow":
        return not has_deny(rules, tool, action, resource)
    return (has_allow(rules, tool, action, resource)
            and not has_deny(rules, tool, action, resource))


def mirror_unit() -> list:
    if MUT == "unit":
        return [{"tool": "t1", "action": "read", "resource": "r1", "effect": "allow"}]
    return []


def mirror_compose(p: list, q: list) -> list:
    if MUT == "assoc":
        return list(p) + list(q) + list(q)
    return list(p) + list(q)


# ---- фиксированная матрица кейсов (детерминизм, без случайности) ----

P1 = [
    {"tool": "t1", "action": "read", "resource": "r1", "effect": "allow"},
    {"tool": "t1", "action": "write", "resource": "r2", "effect": "deny"},
]
P2 = [
    {"tool": "t1", "action": "read", "resource": "r1", "effect": "allow"},
    {"tool": "t2", "action": "read", "resource": "r1", "effect": "deny"},
    {"tool": "t2", "action": "write", "resource": "r2", "effect": "allow"},
]
P3 = [
    {"tool": "t1", "action": "read", "resource": "r1", "effect": "deny"},
    {"tool": "t3", "action": "read", "resource": "r1", "effect": "allow"},
]
POLICIES = [P1, P2, P3, []]
QUERIES = [(t, a, r) for t in ("t1", "t2", "t3")
           for a in ("read", "write") for r in ("r1", "r2")]
TRIPLES = [(P1, P2, P3), (P2, P3, P1), (P3, P1, P2)]


def compute_laws() -> dict:
    ok = {"M1": 0, "M2": 0, "M3": 0, "M4": 0}
    total = {"M1": 0, "M2": 0, "M3": 0, "M4": 0}
    for (tool, action, resource) in QUERIES:
        for (p, q, r) in TRIPLES:
            total["M1"] += 1
            left = mirror_compose(mirror_compose(p, q), r)
            right = mirror_compose(p, mirror_compose(q, r))
            if (left == right
                    and policy_allows(left, tool, action, resource)
                    == policy_allows(right, tool, action, resource)):
                ok["M1"] += 1
        for p in POLICIES:
            total["M2"] += 2
            lp = mirror_compose(mirror_unit(), p)
            if (lp == list(p)
                    and policy_allows(lp, tool, action, resource)
                    == policy_allows(p, tool, action, resource)):
                ok["M2"] += 1
            rp = mirror_compose(p, mirror_unit())
            if (rp == list(p)
                    and policy_allows(rp, tool, action, resource)
                    == policy_allows(p, tool, action, resource)):
                ok["M2"] += 1
        for p in POLICIES:
            for q in POLICIES:
                if has_deny(p, tool, action, resource):
                    total["M3"] += 1
                    if policy_allows(mirror_compose(p, q), tool, action, resource) is False:
                        ok["M3"] += 1
                if not has_allow(p, tool, action, resource) and not has_allow(q, tool, action, resource):
                    total["M4"] += 1
                    if policy_allows(mirror_compose(p, q), tool, action, resource) is False:
                        ok["M4"] += 1
    return {"ok": ok, "total": total}


def run_laws() -> int:
    res = compute_laws()
    ok, total = res["ok"], res["total"]
    for law in ("M1", "M2", "M3", "M4"):
        print(f"закон {law}: {ok[law]}/{total[law]}")
    if all(total[l] > 0 and ok[l] == total[l] for l in ("M1", "M2", "M3", "M4")):
        print("итог: законы OK")
        return 0
    print("итог: законы КРАСНЫЕ")
    return 1


def run_check(root: Path) -> int:
    problems = 0
    cpath = root / "proofs" / "Proofs" / "Compose.lean"
    if not cpath.is_file():
        print("[FAIL] proofs/Proofs/Compose.lean отсутствует — fail-closed, НЕ N/A")
        return 1
    text = cpath.read_text(encoding="utf-8")
    if not text.strip():
        print("[FAIL] Compose.lean пустой")
        problems += 1
    for marker in MARKERS:
        if marker not in text:
            print(f"[FAIL] маркер отсутствует: {marker}")
            problems += 1
    if "sorry" in text:
        print("[FAIL] sorry в Compose.lean — незакрытая дыра красная")
        problems += 1
    agg_path = root / "proofs" / "Proofs.lean"
    agg = agg_path.read_text(encoding="utf-8") if agg_path.is_file() else ""
    if "import Proofs.Compose" not in agg:
        print("[FAIL] Proofs.lean НЕ импортирует Proofs.Compose — модуль вне агрегата")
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
    print("Compose.lean: маркеры M1–M4 на месте, sorry нет; агрегат импортирует Compose, негативы не в агрегате")
    print(f"негативных файлов: 4 (инвариант цикла 37); lakefile defaultTargets [Proofs]")
    print("итог: инварианты OK")
    return 0


FULL_COMPOSE = "\n".join(MARKERS) + "\n/- синтетический модуль песочницы -/\n"


def make_sandbox(root: Path, compose_text, aggregate: str,
                 extra_negative: bool = False) -> Path:
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    if compose_text is not None:
        (root / "proofs" / "Proofs" / "Compose.lean").write_text(compose_text, encoding="utf-8")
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
    env.pop("COMPOSE_ALGEBRA_MUT", None)
    if mut:
        env["COMPOSE_ALGEBRA_MUT"] = mut
    cmd = [sys.executable, str(Path(__file__).resolve()), *args]
    if root is not None:
        cmd.append(str(root))
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=180, env=env)


def run_self_test() -> int:
    results = []
    with tempfile.TemporaryDirectory(prefix="compose-alg-st-") as tmp:
        base = Path(tmp)
        sb = make_sandbox(base / "ok", FULL_COMPOSE, "import Proofs.Compose\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode == 0 and "инварианты OK" in r.stdout,
                        f"полный контракт: --check rc=0 инварианты OK (rc={r.returncode})"))
        r = invoke(["--laws"])
        results.append((r.returncode == 0 and "итог: законы OK" in r.stdout,
                        f"--laws без мутантов rc=0 законы OK (rc={r.returncode})"))
        for mut, law in (("assoc", "M1"), ("unit", "M2"), ("deny", "M3"), ("allow", "M4")):
            r = invoke(["--laws"], mut=mut)
            results.append((r.returncode != 0 and law in r.stdout,
                            f"мутант {mut}: --laws красный, закон {law} ({r.returncode != 0})"))
        sb = make_sandbox(base / "nomod", None, "import Proofs.Compose\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0 and "НЕ N/A" in r.stdout,
                        f"Compose.lean отсутствует: --check красный fail-closed НЕ N/A ({r.returncode != 0})"))
        broken = FULL_COMPOSE.replace("theorem compose_assoc", "theorem removed_assoc")
        sb = make_sandbox(base / "nomarker", broken, "import Proofs.Compose\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0,
                        f"маркер compose_assoc вырезан: --check красный ({r.returncode != 0})"))
        sorry = FULL_COMPOSE + "theorem broken_syn : True := sorry\n"
        sb = make_sandbox(base / "sorry", sorry, "import Proofs.Compose\n")
        r1 = invoke(["--check"], sb)
        ok_sorry = r1.returncode != 0
        sb = make_sandbox(base / "noimp", FULL_COMPOSE, "import Proofs.Policy\n")
        r2 = invoke(["--check"], sb)
        results.append((ok_sorry and r2.returncode != 0,
                        f"sorry в модуле красный ({ok_sorry}); Proofs.lean без импорта Compose красный ({r2.returncode != 0})"))
        sb = make_sandbox(base / "fifth", FULL_COMPOSE, "import Proofs.Compose\n",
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
    if "--laws" in argv:
        return run_laws()
    if "--check" in argv:
        idx = argv.index("--check")
        root = Path(argv[idx + 1]) if len(argv) > idx + 1 else Path.cwd()
        return run_check(root)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
