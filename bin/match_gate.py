#!/usr/bin/env python3
"""E-0150 REFINEMENT-CLOSURE-R1 (№48, дополнение к №25): glob-матчинг внутри
Lean-ядра — прибор fail-closed.

--check [ROOT]  статические инварианты Match.lean и дерева (маркеры
                MT1–MT4, sorry красный, импорт в агрегате, негативы не в
                агрегате, ровно 4 негативных файла, lakefile defaultTargets;
                rename-гварды Bridge.lean/bin/bridge_lean.py:
                respond_body_eq на месте, token_not_in_body отсутствует)
--runs           детерминированное зеркало законов MT1–MT4 на фиксированной
                матрице 6 шаблонов × 12 ресурсов (без случайности); публикует
                и ДОЛЮ ОТСЕЯННОГО матрицей (мера фильтрации, не только успех)
--self-test     11 кейсов (2 позитивных + 4 мутанта + 5 fail-closed) на
                песочнице; мутанты через env MATCH_GATE_MUT: exact, bypass,
                implicit, empty

Прибор читает, не действует: файлы дерева не пишет. Fail-closed:
отсутствие модуля/маркера/импорта/негатива = красный, НЕ N/A.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

MUT = os.environ.get("MATCH_GATE_MUT", "")
NEGATIVES = ["BridgeNegative.lean", "CompositionNegative.lean",
             "Negative.lean", "PartBridgeNegative.lean"]
MARKERS = [
    "import Proofs.Policy",
    "theorem glob_match_refl",
    "theorem deny_beats_allow_glob",
    "theorem no_allow_means_denied_glob",
    "theorem empty_policy_denies_glob",
]
NEG_IMPORTS = ["import Proofs.Negative", "import Proofs.BridgeNegative",
               "import Proofs.PartBridgeNegative", "import Proofs.CompositionNegative"]

SCHEMES = ("file:", "dir:", "net:")


# ---- зеркало resource_matches/glob_segments из core-rs/src/admit.rs ----

def split_scheme(text: str) -> tuple[str, str]:
    for scheme in SCHEMES:
        if text.startswith(scheme):
            return scheme, text[len(scheme):]
    return "", text


def has_dot_segments(path: str) -> bool:
    return any(segment in (".", "..") for segment in path.split("/"))


def glob_segments(pattern: list, resource: list) -> bool:
    if not pattern:
        return not resource
    head, rest = pattern[0], pattern[1:]
    if head == "**":
        if glob_segments(rest, resource):
            return True
        return bool(resource) and glob_segments(pattern, resource[1:])
    if head == "*":
        if resource and resource[0] != "":
            return glob_segments(rest, resource[1:])
        return False
    if resource and resource[0] == head:
        return glob_segments(rest, resource[1:])
    return False


def resource_matches(pattern: str, resource: str) -> bool:
    """Дословный перенос resource_matches из core-rs/src/admit.rs.

    Мутант MATCH_GATE_MUT=exact ломает литеральный матч (закон MT1:
    точное совпадение перестаёт быть частным случаем матчера).
    """
    p_scheme, p_path = split_scheme(pattern)
    r_scheme, r_path = split_scheme(resource)
    if p_scheme != r_scheme:
        return False
    if has_dot_segments(r_path):
        return False
    negated = p_path.startswith("!")
    if negated:
        p_path = p_path[1:]
    matched = glob_segments(p_path.split("/"), r_path.split("/"))
    if MUT == "exact":
        # литеральный сегмент перестаёт совпадать сам с собой
        if p_path.split("/") and r_path.split("/"):
            ph, pt = p_path.split("/")[0], p_path.split("/")[1:]
            rh, rt = r_path.split("/")[0], r_path.split("/")[1:]
            if ph not in ("**", "*") and ph == rh:
                return False if not negated else True
        return not matched if negated else matched
    return not matched if negated else matched


def policy_allows(rules: list, tool: str, action: str, resource: str) -> bool:
    """Дословный перенос policy_allows из core-rs/src/admit.rs.

    Мутанты MATCH_GATE_MUT нарушают один закон каждый:
      bypass   — deny перестаёт бить allow (ломает MT2);
      implicit — нет allow, но разрешение есть (ломает MT3: неявные
                 разрешения появились);
      empty    — пустая политика разрешает (ломает MT4).
    """
    if MUT == "empty" and not rules:
        return True
    allowed = False
    for rule in rules:
        if rule["tool"] != tool or rule["action"] != action:
            continue
        if not resource_matches(rule["resource"], resource):
            continue
        if rule["effect"] == "deny":
            if MUT == "bypass":
                continue
            return False
        allowed = True
    if MUT == "implicit" and not allowed:
        return True
    return allowed


# ---- фиксированная матрица 6×12 (детерминизм, без случайности) ----

PATTERNS = [
    "file:/mnt/**",        # P1: ** — любой хвост
    "file:/mnt/*",         # P2: * — ровно один сегмент
    "file:/mnt/a.md",      # P3: точный литерал
    "net:10.0.2.2:8790",   # P4: точный литерал net
    "dir:/work",           # P5: точный литерал dir
    "file:!/mnt/a.md",     # P6: отрицание — всё file, кроме /mnt/a.md
]
RESOURCES = [
    "file:/mnt/a.md",      # R1
    "file:/mnt/b.md",      # R2
    "file:/mnt/x/y.md",    # R3: двойная глубина
    "file:/mnt",           # R4: сам каталог
    "file:/etc/passwd",    # R5: другой путь
    "net:10.0.2.2:8790",   # R6
    "net:1.1.1.1:53",      # R7: другой net
    "file:/mnt/../a.md",   # R8: .. — отказ до матчера
    "file:./x",            # R9: . — отказ до матчера
    "file:/x/a.md",        # R10
    "dir:/work",           # R11
    "dir:/work/deep",      # R12: глубже P5
]
# self-match для MT1: без dot-сегментов, без "!" в шаблоне
SELF_MATCH = [r for r in RESOURCES if not has_dot_segments(split_scheme(r)[1])]


def _rule(resource: str, effect: str) -> dict:
    return {"tool": "read", "action": "read", "resource": resource,
            "effect": effect}


def compute_laws() -> dict:
    ok = {"MT1": 0, "MT2": 0, "MT3": 0, "MT4": 0}
    total = {"MT1": 0, "MT2": 0, "MT3": 0, "MT4": 0}
    # MT1: точное совпадение — частный случай матчера (globMatch ps ps = true)
    for r in SELF_MATCH:
        total["MT1"] += 1
        if resource_matches(r, r):
            ok["MT1"] += 1
    # MT2: deny бьёт allow под матчером — на каждом совпадении шаблона
    for p in PATTERNS:
        for r in RESOURCES:
            if resource_matches(p, r):
                total["MT2"] += 1
                if not policy_allows([_rule(p, "allow"), _rule(p, "deny")],
                                     "read", "read", r):
                    ok["MT2"] += 1
    # MT3: нет неявных разрешений — ресурс вне всех allow ⇒ отказ
    allow_policy = [_rule(p, "allow") for p in PATTERNS]
    for r in RESOURCES:
        if not any(resource_matches(p, r) for p in PATTERNS):
            total["MT3"] += 1
            if not policy_allows(allow_policy, "read", "read", r):
                ok["MT3"] += 1
    # MT4: пустая политика ничего не разрешает
    for r in RESOURCES:
        total["MT4"] += 1
        if not policy_allows([], "read", "read", r):
            ok["MT4"] += 1
    return {"ok": ok, "total": total}


def matched_pairs() -> int:
    return sum(1 for p in PATTERNS for r in RESOURCES if resource_matches(p, r))


def run_runs() -> int:
    res = compute_laws()
    ok, total = res["ok"], res["total"]
    for law in ("MT1", "MT2", "MT3", "MT4"):
        print(f"закон {law}: {ok[law]}/{total[law]}")
    matched = matched_pairs()
    all_pairs = len(PATTERNS) * len(RESOURCES)
    filtered = all_pairs - matched
    print(f"матрица: {all_pairs} пар; совпало: {matched}; "
          f"отсеяно: {filtered}/{all_pairs} — мера фильтрации публикуется, "
          f"не только успех")
    if all(total[l] > 0 and ok[l] == total[l] for l in ("MT1", "MT2", "MT3", "MT4")):
        print("итог: законы OK")
        return 0
    print("итог: законы КРАСНЫЕ")
    return 1


def run_check(root: Path) -> int:
    problems = 0
    rpath = root / "proofs" / "Proofs" / "Match.lean"
    if not rpath.is_file():
        print("[FAIL] proofs/Proofs/Match.lean отсутствует — fail-closed, НЕ N/A")
        return 1
    text = rpath.read_text(encoding="utf-8")
    if not text.strip():
        print("[FAIL] Match.lean пустой")
        problems += 1
    for marker in MARKERS:
        if marker not in text:
            print(f"[FAIL] маркер отсутствует: {marker}")
            problems += 1
    if "sorry" in text:
        print("[FAIL] sorry в Match.lean — незакрытая дыра красная")
        problems += 1
    agg_path = root / "proofs" / "Proofs.lean"
    agg = agg_path.read_text(encoding="utf-8") if agg_path.is_file() else ""
    if "import Proofs.Match" not in agg:
        print("[FAIL] Proofs.lean НЕ импортирует Proofs.Match — модуль вне агрегата")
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
    # rename-гварды (аудит 06.12: token_not_in_body обещал больше теоремы)
    bpath = root / "proofs" / "Proofs" / "Bridge.lean"
    if bpath.is_file():
        btext = bpath.read_text(encoding="utf-8")
        if "token_not_in_body" in btext:
            print("[FAIL] Bridge.lean: token_not_in_body остался — имя обещало больше теоремы")
            problems += 1
        if "theorem respond_body_eq" not in btext:
            print("[FAIL] Bridge.lean: respond_body_eq отсутствует — rename не завершён")
            problems += 1
    blpath = root / "bin" / "bridge_lean.py"
    if blpath.is_file():
        bltext = blpath.read_text(encoding="utf-8")
        if "token_not_in_body" in bltext:
            print("[FAIL] bin/bridge_lean.py: token_not_in_body остался — прибор моста не согласован")
            problems += 1
        if "respond_body_eq" not in bltext:
            print("[FAIL] bin/bridge_lean.py: respond_body_eq отсутствует — прибор моста не согласован")
            problems += 1
    if problems:
        print(f"итог: инварианты КРАСНЫЕ ({problems})")
        return 1
    print("Match.lean: маркеры MT1–MT4 на месте, sorry нет; агрегат импортирует Match, негативы не в агрегате")
    print("негативных файлов: 4 (инвариант цикла 37); lakefile defaultTargets [Proofs]")
    if bpath.is_file():
        print("Bridge.lean: respond_body_eq на месте, token_not_in_body удалён (rename согласован)")
    print("итог: инварианты OK")
    return 0


FULL_MATCH = "\n".join(MARKERS) + "\n/- синтетический модуль песочницы -/\n"
FULL_BRIDGE = "theorem respond_body_eq (cfg : String) (body : String) : True := trivial\n"


def make_sandbox(root: Path, mod_text, aggregate: str,
                 extra_negative: bool = False) -> Path:
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    if mod_text is not None:
        (root / "proofs" / "Proofs" / "Match.lean").write_text(mod_text, encoding="utf-8")
    (root / "proofs" / "Proofs" / "Bridge.lean").write_text(FULL_BRIDGE, encoding="utf-8")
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
    env.pop("MATCH_GATE_MUT", None)
    if mut:
        env["MATCH_GATE_MUT"] = mut
    cmd = [sys.executable, str(Path(__file__).resolve()), *args]
    if root is not None:
        cmd.append(str(root))
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=180, env=env)


def run_self_test() -> int:
    results = []
    with tempfile.TemporaryDirectory(prefix="match-st-") as tmp:
        base = Path(tmp)
        sb = make_sandbox(base / "ok", FULL_MATCH, "import Proofs.Match\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode == 0 and "инварианты OK" in r.stdout,
                        f"полный контракт: --check rc=0 инварианты OK (rc={r.returncode})"))
        r = invoke(["--runs"])
        results.append((r.returncode == 0 and "итог: законы OK" in r.stdout,
                        f"--runs без мутантов rc=0 законы OK (rc={r.returncode})"))
        for mut, law in (("exact", "MT1"), ("bypass", "MT2"),
                         ("implicit", "MT3"), ("empty", "MT4")):
            r = invoke(["--runs"], mut=mut)
            results.append((r.returncode != 0 and law in r.stdout,
                            f"мутант {mut}: --runs красный, закон {law} ({r.returncode != 0})"))
        sb = make_sandbox(base / "nomod", None, "import Proofs.Match\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0 and "НЕ N/A" in r.stdout,
                        f"Match.lean отсутствует: --check красный fail-closed НЕ N/A ({r.returncode != 0})"))
        broken = FULL_MATCH.replace("theorem glob_match_refl", "theorem removed_refl")
        sb = make_sandbox(base / "nomarker", broken, "import Proofs.Match\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0,
                        f"маркер glob_match_refl вырезан: --check красный ({r.returncode != 0})"))
        sorry = FULL_MATCH + "theorem broken_syn : True := sorry\n"
        sb = make_sandbox(base / "sorry", sorry, "import Proofs.Match\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0,
                        f"sorry в модуле: --check красный ({r.returncode != 0})"))
        sb = make_sandbox(base / "noimp", FULL_MATCH, "import Proofs.Policy\n")
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0,
                        f"Proofs.lean без импорта Match: --check красный ({r.returncode != 0})"))
        sb = make_sandbox(base / "fifth", FULL_MATCH, "import Proofs.Match\n",
                          extra_negative=True)
        r = invoke(["--check"], sb)
        results.append((r.returncode != 0,
                        f"пятый негатив: --check красный — ровно 4, инвариант цикла 37 ({r.returncode != 0})"))
    failed = sum(0 if flag else 1 for flag, _ in results)
    for flag, message in results:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(results)}; провалов: {failed}")
    print(f"отсеяно негатив-кейсов: {len(results) - 2}/{len(results)} "
          f"(2 позитивных + {len(results) - 2} негативных — мера ложных "
          f"срабатываний публикуется, не только успех)")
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
