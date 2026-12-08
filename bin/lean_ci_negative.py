"""lean_ci_negative — LEAN-CI-NEGATIVE-R1 (№46, S, E-0146): CI-джоба «негатив обязан упасть».

Переносит отрицательный контроль доказательств из host-only исполнителя
(bin/lean_wsl.py, WSL) в CI: джоба lean в gates.yml ставит elan без дефолтного
тулчейна, тулчейн читается строго из запечатанного пина proofs/lean-toolchain
(единственный источник, версия в workflow НЕ хардкодится), затем вызывается
этот прибор. Прецеденты негативов в дереве: Proofs/Negative.lean (lean_check),
Proofs/BridgeNegative.lean (bridge_lean), Proofs/PartBridgeNegative.lean
(bridge_parts/lean_wsl), Proofs/CompositionNegative.lean (lean_wsl).
Граница C-0303 (в CI ubuntu-latest WSL/Lean не было) закрывается джобой,
не заменяя host-only проверку аксиом.

Контракт fail-closed (отказ = красный, НЕ N/A):
- ПОЗИТИВ: lake build (агрегат, defaultTargets ["Proofs"]) — rc=0 обязан.
- НЕГАТИВЫ (фиксированный список в приборе, workflow сузить не может):
  Proofs.Negative, Proofs.BridgeNegative, Proofs.PartBridgeNegative,
  Proofs.CompositionNegative — каждый rc!=0 обязан (инверсия exit-кода:
  собравшийся негатив = «ПРОВЕРКА НЕ РАБОТАЕТ»).
- ПИН: proofs/lean-toolchain — точная версия leanprover/lean4:vX.Y.Z[-rcN];
  «none»/«stable»/«master»/«nightly»/пусто — красные (rc1 без lake — C-0008).
- ПОЛИТИКА ТУЛЧЕЙНА (явная): апгрейд — только предрегистрированным срезом;
  gates.yml обязан содержать маркеры джобы и ставить тулчейн чтением
  lean-toolchain; хардкод версии в workflow — красный.
- МУТАЦИЯ НЕ В АГРЕГАТЕ: Proofs.lean НЕ импортирует негативные модули.
- ПРИБОР ЧИТАЕТ, НЕ ДЕЙСТВУЕТ: файлы дерева не пишет, тулчейн не меняет.
- ДЕТЕРМИНИЗМ: повторный --run того же входа — тот же вердикт.

Режимы: --check [ROOT] статические инварианты; --run [ROOT] инварианты +
живая сборка (lake из PATH, env LEAN_CI_LAKE_BIN переопределяет — для
self-test и явного пина WSL-тулчейна); --self-test 10 кейсов (2 позитивных +
8 негативных) на песочнице с fake lake. Exit: 0 зелёный; 1 красный; 2 нет режима.

Границы: проверяется поведение proof-checker'а Lean на фиксированных файлах
дерева, НЕ соответствие Rust-кода моделям; аксиомы теорем в джобе не
проверяются (host-only lean_wsl остаётся); один тулчейн (пин),
мультиверсионность вне среза.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT_DEFAULT = Path(__file__).resolve().parents[1]
PROOFS_REL = "proofs"
WORKFLOW_REL = ".github/workflows/gates.yml"
AGGREGATE = "Proofs.lean"
LAKEFILE = "lakefile.toml"
TOOLCHAIN_FILE = "lean-toolchain"
DEFAULT_TARGETS = 'defaultTargets = ["Proofs"]'

NEGATIVES = [
    ("Proofs.Negative", "Negative.lean"),
    ("Proofs.BridgeNegative", "BridgeNegative.lean"),
    ("Proofs.PartBridgeNegative", "PartBridgeNegative.lean"),
    ("Proofs.CompositionNegative", "CompositionNegative.lean"),
]

TOOLCHAIN_RE = re.compile(r"^leanprover/lean4:v\d+\.\d+\.\d+(-rc\d+)?$")
HARDCODE_RE = re.compile(r"elan\s+toolchain\s+install\s+leanprover/lean4:v")
WORKFLOW_MARKERS = ("lean_ci_negative.py --run", "ПОЛИТИКА ТУЛЧЕЙНА", "cat proofs/lean-toolchain")
LAKE_ENV = "LEAN_CI_LAKE_BIN"
LAKE_TIMEOUT = 900


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")


def static_problems(root: Path) -> tuple[list[str], dict]:
    problems: list[str] = []
    info: dict = {}
    proofs = root / PROOFS_REL
    pin = ""
    tcf = proofs / TOOLCHAIN_FILE
    if not tcf.is_file():
        problems.append("нет proofs/lean-toolchain — fail-closed (НЕ N/A)")
    else:
        pin = read_text(tcf).strip()
        if not TOOLCHAIN_RE.match(pin):
            problems.append(
                f"пин тулчейна не точный: {pin!r} — красный "
                f"(разрешён только leanprover/lean4:vX.Y.Z[-rcN]; none/floating/пусто запрещены)")
    info["pin"] = pin
    lakefile = proofs / LAKEFILE
    if not lakefile.is_file():
        problems.append("нет proofs/lakefile.toml — fail-closed")
    elif DEFAULT_TARGETS not in read_text(lakefile):
        problems.append(f"lakefile {DEFAULT_TARGETS!r} отсутствует — позитив обязан быть агрегатом")
    agg = proofs / AGGREGATE
    if not agg.is_file():
        problems.append("нет proofs/Proofs.lean (агрегат) — fail-closed")
    else:
        imports = re.findall(r"^import\s+(\S+)", read_text(agg), flags=re.M)
        bad = [m for m in imports if m.endswith("Negative")]
        if bad:
            problems.append(f"агрегат импортирует негативные модули {bad} — мутация в агрегате красная")
        info["aggregate_imports"] = len(imports)
    for target, fname in NEGATIVES:
        f = proofs / "Proofs" / fname
        if not f.is_file() or not read_text(f).strip():
            problems.append(f"нет негативного файла {f} — fail-closed (список фиксирован)")
    wf = root / WORKFLOW_REL
    if not wf.is_file():
        problems.append("нет .github/workflows/gates.yml — fail-closed")
    else:
        text = read_text(wf)
        for marker in WORKFLOW_MARKERS:
            if marker not in text:
                problems.append(f"gates.yml без маркера {marker!r} — джоба lean отсутствует/ослаблена")
        if HARDCODE_RE.search(text):
            problems.append("gates.yml хардкодит версию тулчейна (elan toolchain install leanprover/lean4:v…) — "
                             "единственный источник пина lean-toolchain")
        if not re.search(r"^  lean:", text, flags=re.M):
            problems.append("в gates.yml нет джобы lean — fail-closed")
        else:
            info["lean_job"] = True
    return problems, info


def cmd_check(root: Path) -> int:
    problems, info = static_problems(root)
    print("# LEAN-CI-NEGATIVE-R1: --check (статические инварианты)")
    print(f"пин тулчейна: {info.get('pin', '?')}")
    print(f"негативных целей: {len(NEGATIVES)} (фиксированный список: "
          f"{', '.join(t for t, _ in NEGATIVES)})")
    if problems:
        for p in problems:
            print(f"КРАСНЫЙ: {p}")
        print("итог: инварианты НАРУШЕНЫ — джоба обязана быть красной")
        return 1
    print("агрегат чист от мутаций; маркеры джобы lean и ПОЛИТИКА ТУЛЧЕЙНА на месте; "
          "хардкода версии нет")
    print("итог: инварианты OK")
    return 0


def lake_bin() -> str:
    return os.environ.get(LAKE_ENV, "")


def run_lake(root: Path, args: list[str]) -> tuple[int | None, str]:
    cmd = [lake_bin() or "lake", *args]
    try:
        proc = subprocess.run(cmd, cwd=str(root / PROOFS_REL), capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=LAKE_TIMEOUT)
        return proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    except FileNotFoundError:
        return None, "нет lake (LEAN_CI_LAKE_BIN/PATH) — fail-closed: отказ исполнителя красный, НЕ N/A"
    except subprocess.TimeoutExpired:
        return None, f"таймаут lake {LAKE_TIMEOUT}s — красный"


def cmd_run(root: Path) -> int:
    problems, info = static_problems(root)
    lines = ["# LEAN-CI-NEGATIVE-R1: --run (инверсия exit-кода)", ""]
    lines.append(f"## Пин тулчейна: {info.get('pin', '?')}")
    lines.append(f"## Статические инварианты: {'OK' if not problems else 'НАРУШЕНЫ'}")
    for p in problems:
        lines.append(f"   - {p}")
    lines.append("")
    ok = not problems
    rc, text = run_lake(root, ["build"])
    if rc is None:
        lines.append(f"## Позитив (агрегат): {text}")
        ok = False
    elif rc == 0:
        lines.append("## Позитив (агрегат): СОБРАН (rc=0)")
    else:
        lines.append(f"## Позитив (агрегат): НЕ СОБРАН (rc={rc}) — красный")
        ok = False
    for ln in text.splitlines():
        if "Build completed" in ln or "error:" in ln:
            lines.append(f"   {ln.strip()}")
    lines.append("")
    rejected = 0
    for target, _fname in NEGATIVES:
        rc, text = run_lake(root, ["build", target])
        if rc is None:
            lines.append(f"## Негатив {target}: {text}")
            ok = False
        elif rc != 0:
            lines.append(f"## Негатив {target}: отвергнут (rc={rc}) — инверсия зелёная")
            rejected += 1
        else:
            lines.append(f"## Негатив {target}: СОБРАЛСЯ (rc=0) — ПРОВЕРКА НЕ РАБОТАЕТ")
            ok = False
        for ln in text.splitlines():
            if "unsolved goals" in ln or "error:" in ln:
                lines.append(f"   {ln.strip()}")
                break
    lines.append("")
    lines.append(f"## Итог: агрегат собран, {rejected}/{len(NEGATIVES)} негатива отвергнуты, "
                 f"инверсия отработала" if ok else
                 "## Итог: ЕСТЬ ПРОБЛЕМА — джоба обязана быть красной")
    print("\n".join(lines))
    return 0 if ok else 1


def make_sandbox(root: Path, pin: str = "leanprover/lean4:v4.36.0-rc2", neg_files: bool = True,
                 import_negative: bool = False, workflow: bool = True,
                 default_targets: bool = True) -> None:
    (root / PROOFS_REL / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
    (root / PROOFS_REL / TOOLCHAIN_FILE).write_text(pin + "\n", encoding="utf-8")
    targets = DEFAULT_TARGETS if default_targets else 'defaultTargets = ["Proofs", "Extra"]'
    (root / PROOFS_REL / LAKEFILE).write_text(
        'name = "proofs"\nversion = "0.1.0"\n' + targets
        + '\n\n[[lean_lib]]\nname = "Proofs"\n', encoding="utf-8")
    agg = "import Proofs.Policy\n" + ("import Proofs.Negative\n" if import_negative else "")
    (root / PROOFS_REL / AGGREGATE).write_text(agg, encoding="utf-8")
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


def invoke(args: list[str], root: Path | None = None,
           env_extra: dict | None = None) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(Path(__file__).resolve()), *args]
    if root is not None:
        cmd.append(str(root))
    env = dict(os.environ)
    env.update(env_extra or {})
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=600, env=env)


def cmd_self_test() -> int:
    results: list[tuple[bool, str]] = []

    def case(ok: bool, name: str) -> None:
        results.append((bool(ok), name))

    with tempfile.TemporaryDirectory(prefix="lcn-selftest-") as td:
        base = Path(td)
        good = base / "good"
        make_sandbox(good)
        fake_good = base / "lake_good.sh"
        write_fake_lake(fake_good, "good")
        p1 = invoke(["--check"], good)
        q1 = invoke(["--run"], good, {LAKE_ENV: str(fake_good)})
        case(p1.returncode == 0 and q1.returncode == 0,
             "1 полный контракт: --check rc=0 и --run rc=0 (позитив собран, 4/4 отвергнуты)")
        q2 = invoke(["--run"], good, {LAKE_ENV: str(fake_good)})
        case(q2.returncode == q1.returncode == 0,
             "2 повторный --run того же входа — тот же вердикт (детерминизм)")
        fake_neg0 = base / "lake_neg0.sh"
        write_fake_lake(fake_neg0, "neg_compiles")
        q3 = invoke(["--run"], good, {LAKE_ENV: str(fake_neg0)})
        case(q3.returncode != 0 and "ПРОВЕРКА НЕ РАБОТАЕТ" in q3.stdout,
             "3 негативный target собирается (rc=0) → прибор красный, «ПРОВЕРКА НЕ РАБОТАЕТ»")
        fake_pos1 = base / "lake_pos1.sh"
        write_fake_lake(fake_pos1, "pos_fails")
        q4 = invoke(["--run"], good, {LAKE_ENV: str(fake_pos1)})
        case(q4.returncode != 0 and "НЕ СОБРАН" in q4.stdout,
             "4 позитив падает → прибор красный «НЕ СОБРАН»")
        q5 = invoke(["--run"], good, {LAKE_ENV: str(base / "lake-missing.sh")})
        case(q5.returncode != 0 and "fail-closed" in q5.stdout and "НЕ N/A" in q5.stdout,
             "5 lake отсутствует → красный fail-closed, НЕ N/A")
        floating = base / "floating"
        make_sandbox(floating, pin="leanprover/lean4:stable")
        p6 = invoke(["--check"], floating)
        case(p6.returncode != 0, "6 плавающий пин (stable) → --check красный")
        missneg = base / "missneg"
        make_sandbox(missneg, neg_files=False)
        p7 = invoke(["--check"], missneg)
        case(p7.returncode != 0, "7 отсутствие negative-файла → --check красный (список фиксирован)")
        leak = base / "leak"
        make_sandbox(leak, import_negative=True)
        p8 = invoke(["--check"], leak)
        case(p8.returncode != 0, "8 агрегат импортирует негатив → --check красный")
        nojob = base / "nojob"
        make_sandbox(nojob, workflow=False)
        p9 = invoke(["--check"], nojob)
        case(p9.returncode != 0, "9 gates.yml без джобы lean → --check красный")
        dtargets = base / "dtargets"
        make_sandbox(dtargets, default_targets=False)
        p10 = invoke(["--check"], dtargets)
        case(p10.returncode != 0, "10 lakefile defaultTargets != [Proofs] → --check красный")
    failed = sum(0 if flag else 1 for flag, _ in results)
    for flag, name in results:
        print(f"[{'ok' if flag else 'FAIL'}] {name}")
    print(f"проверок: {len(results)}; провалов: {failed}")
    return 0 if failed == 0 and len(results) == 10 else 1


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("нет режима (--check / --run / --self-test) — fail-closed")
        return 2
    mode, rest = args[0], args[1:]
    root = Path(rest[0]).resolve() if rest else ROOT_DEFAULT
    if mode == "--check":
        return cmd_check(root)
    if mode == "--run":
        return cmd_run(root)
    if mode == "--self-test":
        return cmd_self_test()
    print(f"неизвестный режим {mode!r} (--check / --run / --self-test)")
    return 2


if __name__ == "__main__":
    sys.exit(main())
