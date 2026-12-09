"""norms_priority — NORM-PRIORITY-R1 (№73, S, E-0161): детерминизм строгого ацикличного приоритета.

Задача №73 TASKS.md (блок М планов 08.12, T3): proofs/Proofs/Norms.lean — конечная NormBase
(applicable/conflicts/priority), строгий ацикличный приоритет ⇒ детерминированное разрешение
конфликта (NP1); цикл приоритетов ⇒ единственности нет (NP2, негатив); цикл ломает
транзитивность (NP3); цикл делегирования = тот же каркас ацикличности (DEL, поглощает
плановый Delegation.lean). lex superior/specialis/posterior — доктринальные мета-правила,
юридическая сила не заявляется; ссылки [М, B19] — доктринальные, публичные только после
проверки B19.

Двойная реализация — суть среза: прибор зеркалит семантику Norms.lean вычислимо (beats/
applicable/beaten/winners/translated поле-в-поле) и сверяет примеры
lab/tools/norms-priority-examples.json с Lean-литералами cycle3/delCycle3. НО прибор НЕ
доказательство: NP1-NP3/DEL доказаны в Lean; прибор — детектор данных, обязан отказывать
fail-closed на циклах/ничьих/дубликатах id (N/A ≠ PASS).

Контракт (fail-closed):
- --check [ROOT]: proofs/Proofs/Norms.lean существует, содержит маркеры
  (np1_deterministic, np2_cycle_no_unique_winner, np3_cycle_breaks_transitivity,
  del_cycle_no_unique_winner, cycle3_total, delCycle3_translated_total) и НЕ содержит
  sorry; агрегат proofs/Proofs.lean импортирует Proofs.Norms; lakefile defaultTargets
  ["Proofs"]; lake-manifest packages: []; пин lean-toolchain точный; примеры валидны по
  схеме, базы cycle3/delCycle3 совпадают с Lean-литералами поле-в-поле; детектор
  воспроизводит все ожидания примеров (ok → победители совпали; refuse → отказ с маркером
  причины). Exit 0/1.
- --runs [ROOT]: --check + ресурсная дисциплина блока М: bin/resource_guard.py --check
  (rc=3 → отказ, тяжёлый лейн не запускается; rc=2 → N/A, не зелёный); lake build
  Proofs.Norms под HOME=/root с /usr/bin/time -v, пик RSS ≤ 900 МБ (превышение → rc=3,
  план пересобирается, не продавливается); #print axioms через scratch /tmp + lake env
  lean — только propext/Classical.choice/Quot.sound. Exit 0/1/2/3.
- --self-test: 10 кейсов на песочнице (детектор + статика + детерминизм), БЕЗ lake:
  живая сборка проверяется батарей среза (--runs) и CI-джобой lean (агрегат собирает
  Proofs.Norms автоматически через импорт). Exit 0/1.

Границы: прибор судит МОДЕЛЬ и ДАННЫЕ, не соответствие Rust-кода модели; применимость дана
внешней моделью, не выводится; детерминизм живой комнаты — недоказанное допущение (№74);
Mathlib-версии теорем — отложенный лейн; systemd-run MemoryMax вне прибора (дисциплина
формулируется в артефакте среза, прибор измеряет RSS фактического запуска).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT_DEFAULT = Path(__file__).resolve().parents[1]
PROOFS_REL = "proofs"
NORMS_REL = "proofs/Proofs/Norms.lean"
AGGREGATE_REL = "proofs/Proofs.lean"
LAKEFILE_REL = "proofs/lakefile.toml"
MANIFEST_REL = "proofs/lake-manifest.json"
TOOLCHAIN_REL = "proofs/lean-toolchain"
EXAMPLES_REL = "lab/tools/norms-priority-examples.json"
GUARD_REL = "bin/resource_guard.py"

DEFAULT_TARGETS = 'defaultTargets = ["Proofs"]'
TOOLCHAIN_RE = re.compile(r"^leanprover/lean4:v\d+\.\d+\.\d+(-rc\d+)?$")
NORMS_MARKERS = (
    "np1_deterministic",
    "np2_cycle_no_unique_winner",
    "np3_cycle_breaks_transitivity",
    "del_cycle_no_unique_winner",
    "cycle3_total",
    "delCycle3_translated_total",
)
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
AXIOM_THEOREMS = (
    "Norms.np1_deterministic",
    "Norms.np2_cycle_no_unique_winner",
    "Norms.np3_cycle_breaks_transitivity",
    "Norms.del_cycle_no_unique_winner",
    "Norms.cycle3_total",
    "Norms.delCycle3_translated_total",
)
RSS_LIMIT_MB = 900
LAKE_TIMEOUT = 900

RC_OK = 0
RC_RED = 1
RC_NA = 2
RC_REFUSE = 3


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")


# ---------------------------------------------------------------- детектор

def beats(a: dict, b: dict) -> bool:
    return bool(a["applies"]) and bool(b["applies"]) and b["id"] in a["higher"]


def applicable(base: list) -> list:
    return [n for n in base if n["applies"]]


def beaten(base: list, n: dict) -> bool:
    return any(beats(m, n) for m in base)


def winners(base: list) -> list:
    return [n for n in applicable(base) if not beaten(base, n)]


def delegators(base: list, n: dict) -> list:
    return [m["id"] for m in base if n["id"] in m["delegates"]]


def translated(base: list) -> list:
    return [dict(n, higher=list(n["higher"]) + delegators(base, n)) for n in base]


def detect(base: list) -> tuple[str, str]:
    """Детектор данных: отказ fail-closed на дубликатах/ничьих/циклах; иначе ok.

    bounded self-reach: достижимость себя через рёбра beats не длиннее |base|
    (конечная база — цикл обязан уместиться в |base| шагов).
    """
    ids = [n["id"] for n in base]
    if len(set(ids)) != len(ids):
        return ("refuse", "дубликат id в базе: " + ", ".join(
            sorted({i for i in ids if ids.count(i) > 1})))
    for n in base:
        if beats(n, n):
            return ("refuse", f"цикл приоритетов: петля {n['id']} → {n['id']}")
    for i, x in enumerate(base):
        for y in base[i + 1:]:
            if x["id"] == y["id"]:
                return ("refuse", f"дубликат id: {x['id']}")
            f, r = beats(x, y), beats(y, x)
            if f and r:
                return ("refuse", f"оба ребра: {x['id']} бьёт {y['id']} и наоборот")
            if not f and not r:
                return ("refuse", f"ничья: пара {x['id']}/{y['id']} не сравнима "
                                   "(строгий порядок обязан сравнивать каждую пару)")
    limit = len(base)
    by_id = {n["id"]: n for n in base}
    for start in base:
        seen = {start["id"]}
        frontier = [start["id"]]
        for _ in range(limit):
            nxt = []
            for nid, x in by_id.items():
                if nid in seen:
                    continue
                if any(beats(by_id[f], x) for f in frontier):
                    # обратное ребро в start из достигнутого узла = цикл
                    if beats(x, start):
                        return ("refuse", f"цикл приоритетов: достижимость "
                                          f"{start['id']} → … → {start['id']}")
                    nxt.append(nid)
            if not nxt:
                break
            seen.update(nxt)
            frontier = nxt
    return ("ok", "")


def run_example(ex: dict) -> tuple[bool, str]:
    """Детектор на примере против ожидания. Возвращает (совпало, описание)."""
    base = ex["base"]
    if ex.get("translate"):
        base = translated(base)
    verdict, detail = detect(base)
    expect = ex["expect"]
    if expect["verdict"] == "refuse":
        marker = expect.get("reason_contains", "")
        if verdict != "refuse":
            return (False, f"{ex['name']}: детектор обязан отказать, а дал ok")
        if marker not in detail:
            return (False, f"{ex['name']}: отказ без маркера {marker!r}: {detail}")
        return (True, f"{ex['name']}: отказ ПРИНЯТ ({detail})")
    if verdict != "ok":
        return (False, f"{ex['name']}: детектор отказал на ацикличной базе: {detail}")
    got = [n["id"] for n in winners(base)]
    want = list(expect.get("winners", []))
    if got != want:
        return (False, f"{ex['name']}: победители {got} ≠ ожидание {want}")
    return (True, f"{ex['name']}: победители {got} совпали")


# --------------------------------------- Lean-литералы против примеров

LITERAL_RE = re.compile(
    r'id\s*:=\s*"([^"]+)"\s*,\s*applies\s*:=\s*(true|false)\s*,\s*'
    r'higher\s*:=\s*\[([^\]]*)\]\s*,\s*delegates\s*:=\s*\[([^\]]*)\]')


def _lean_list(raw: str) -> list:
    return [p.strip().strip('"') for p in raw.split(",") if p.strip()]


def lean_base(text: str, name: str) -> list:
    """База из Lean-литералов public def <name> (fail-closed на любом дефекте).

    Тело базы — сбалансированные [ ... ] (внутри есть вложенные ["id"]-списки:
    non-greedy до первого ] обрезался бы на higher — берём парный баланс).
    """
    m = re.search(rf"public def {re.escape(name)} : Base :=", text)
    if not m:
        raise ValueError(f"в Norms.lean нет public def {name} : Base с литералами")
    i = text.index("[", m.end())
    depth = 0
    body = None
    for j in range(i, len(text)):
        if text[j] == "[":
            depth += 1
        elif text[j] == "]":
            depth -= 1
            if depth == 0:
                body = text[i + 1:j]
                break
    if body is None:
        raise ValueError(f"литералы {name}: скобки не сбалансированы (fail-closed)")
    found = LITERAL_RE.findall(body)
    if not found:
        raise ValueError(f"литералы {name} не разбираются (fail-closed)")
    return [{"id": i_, "applies": a == "true",
             "higher": _lean_list(h), "delegates": _lean_list(d)}
            for i_, a, h, d in found]


def example_base(examples: dict, name: str) -> list:
    for ex in examples["examples"]:
        if ex["name"] == name:
            return ex["base"]
    raise ValueError(f"в примерах нет {name}")


# ------------------------------------------------------ статика --check

def static_problems(root: Path) -> tuple[list[str], dict]:
    problems: list[str] = []
    info: dict = {}
    norms = root / NORMS_REL
    if not norms.is_file():
        problems.append(f"нет {NORMS_REL} — модель среза отсутствует (fail-closed)")
        return problems, info
    text = read_text(norms)
    for marker in NORMS_MARKERS:
        if marker not in text:
            problems.append(f"Norms.lean без маркера {marker!r} — теорема среза отсутствует")
    if re.search(r"^\s*sorry\b|[:=]\s*sorry\b", text, flags=re.M):
        problems.append("Norms.lean содержит sorry — доказательство не завершено")
    if "namespace Norms" not in text:
        problems.append("Norms.lean без namespace Norms")
    agg = root / AGGREGATE_REL
    if not agg.is_file():
        problems.append(f"нет {AGGREGATE_REL} (агрегат) — fail-closed")
    else:
        atext = read_text(agg)
        if not re.search(r"^import\s+Proofs\.Norms\s*$", atext, flags=re.M):
            problems.append("агрегат Proofs.lean не импортирует Proofs.Norms — "
                            "модуль не собирается в CI (check_lean_imports: сирота)")
        info["aggregate_imports"] = len(re.findall(r"^import\s+\S+", atext, flags=re.M))
    lakefile = root / LAKEFILE_REL
    if not lakefile.is_file():
        problems.append(f"нет {LAKEFILE_REL} — fail-closed")
    elif DEFAULT_TARGETS not in read_text(lakefile):
        problems.append(f"lakefile без {DEFAULT_TARGETS!r} — агрегат обязан быть целью")
    manifest = root / MANIFEST_REL
    if not manifest.is_file():
        problems.append(f"нет {MANIFEST_REL} — fail-closed")
    else:
        try:
            packs = json.loads(read_text(manifest)).get("packages", ["MISSING"])
        except json.JSONDecodeError as exc:
            packs = [f"BROKEN: {exc}"]
        if packs != []:
            problems.append(f"lake-manifest packages != [] (инвариант среза): {packs}")
    tcf = root / TOOLCHAIN_REL
    if not tcf.is_file():
        problems.append(f"нет {TOOLCHAIN_REL} — fail-closed (НЕ N/A)")
    else:
        pin = read_text(tcf).strip()
        info["pin"] = pin
        if not TOOLCHAIN_RE.match(pin):
            problems.append(f"пин тулчейна не точный: {pin!r} — красный")
    exf = root / EXAMPLES_REL
    if not exf.is_file():
        problems.append(f"нет {EXAMPLES_REL} — примеры среза отсутствуют")
        return problems, info
    try:
        examples = json.loads(read_text(exf))
    except json.JSONDecodeError as exc:
        problems.append(f"примеры не JSON: {exc} — fail-closed")
        return problems, info
    if examples.get("schema") != "norms-priority-examples/1":
        problems.append("схема примеров не norms-priority-examples/1 — fail-closed")
        return problems, info
    if not examples.get("examples"):
        problems.append("примеры пусты — детектору нечего проверять (fail-closed)")
        return problems, info
    info["examples"] = len(examples["examples"])
    # двойная реализация: базы совпадают с Lean-литералами поле-в-поле
    try:
        for lean_name, ex_name in (("cycle3", "cycle3"), ("delCycle3", "delCycle3-translated")):
            lb = lean_base(text, lean_name)
            xb = example_base(examples, ex_name)
            if lb != xb:
                problems.append(f"база {ex_name} разошлась с Lean-литералом {lean_name}: "
                                f"{xb} ≠ {lb}")
    except ValueError as exc:
        problems.append(str(exc))
    # детектор обязан воспроизвести все ожидания
    for ex in examples["examples"]:
        ok, desc = run_example(ex)
        if not ok:
            problems.append(f"детектор не воспроизводит пример: {desc}")
    return problems, info


def cmd_check(root: Path) -> int:
    problems, info = static_problems(root)
    print("# NORM-PRIORITY-R1: --check (статические инварианты + детектор примеров)")
    print(f"пин тулчейна: {info.get('pin', '?')}")
    print(f"импортов в агрегате: {info.get('aggregate_imports', '?')} "
          f"(с Proofs.Norms)")
    print(f"примеров: {info.get('examples', '?')} (детектор fail-closed)")
    if problems:
        for p in problems:
            print(f"КРАСНЫЙ: {p}")
        print("итог: инварианты НАРУШЕНЫ")
        return RC_RED
    print("маркеры NP1/NP2/NP3/DEL на месте; sorry нет; агрегат импортирует "
          "Proofs.Norms; манифест packages: []; примеры совпали с Lean-литералами "
          "поле-в-поле; детектор воспроизвёл все ожидания")
    print("итог: --check OK")
    return RC_OK


# ------------------------------------------------------ живой --runs

def _have(executable: str) -> bool:
    from shutil import which
    return which(executable) is not None


def cmd_runs(root: Path) -> int:
    problems, info = static_problems(root)
    lines = ["# NORM-PRIORITY-R1: --runs (живая сборка + ресурсная дисциплина блока М)", ""]
    lines.append(f"## Статика: {'OK' if not problems else 'НАРУШЕНА'}")
    for p in problems:
        lines.append(f"   - {p}")
    print("\n".join(lines))
    if problems:
        print("итог: --runs КРАСНЫЙ (статика)")
        return RC_RED
    proofs = root / PROOFS_REL
    # 1. ресурсная дисциплина: отказ ДО тяжёлого лейна
    guard = root / GUARD_REL
    if not guard.is_file():
        print(f"Вердикт: N/A, не зелёный (rc={RC_NA}): нет {GUARD_REL}")
        return RC_NA
    g = subprocess.run([sys.executable, str(guard), "--check"],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120)
    print(g.stdout.rstrip())
    if g.returncode == 3:
        print("Вердикт: ОТКАЗ (rc=3): тяжёлый лейн не запускается — ресурсный гейт")
        return RC_REFUSE
    if g.returncode != 0:
        print(f"Вердикт: N/A, не зелёный (rc={RC_NA}): resource_guard rc={g.returncode}")
        return RC_NA
    # 2. исполнители живы? (host-only: WSL; в CI ubuntu-latest lake ставит джоба lean,
    #    но /proc/meminfo/mount — контракт гейта выше уже решил)
    if not _have("lake"):
        print(f"Вердикт: N/A, не зелёный (rc={RC_NA}): нет lake на PATH "
              "(host-only исполнитель WSL; CI собирает агрегат джобой lean)")
        return RC_NA
    if not Path("/usr/bin/time").exists():
        print(f"Вердикт: N/A, не зелёный (rc={RC_NA}): нет /usr/bin/time — пик RSS "
              "не измерить (дисциплина блока М: не PASS без измерения)")
        return RC_NA
    # 3. lake build Proofs.Norms под HOME=/root с пиком RSS
    with tempfile.TemporaryDirectory(prefix="normspriority-time-") as td:
        timefile = Path(td) / "time.txt"
        env = dict(os.environ)
        env["HOME"] = "/root"
        try:
            proc = subprocess.run(
                ["/usr/bin/time", "-v", "-o", str(timefile),
                 "lake", "build", "Proofs.Norms"],
                cwd=str(proofs), capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=LAKE_TIMEOUT, env=env)
        except subprocess.TimeoutExpired:
            print(f"Вердикт: КРАСНЫЙ (rc={RC_RED}): таймаут lake {LAKE_TIMEOUT}s")
            return RC_RED
        build_rc, build_out = proc.returncode, (proc.stdout or "") + (proc.stderr or "")
        rss_mb = None
        m = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)",
                     read_text(timefile) if timefile.exists() else "")
        if m:
            rss_mb = int(m.group(1)) / 1024
    print(f"## lake build Proofs.Norms: rc={build_rc}")
    for ln in build_out.splitlines():
        if "error" in ln.lower() or "Build completed" in ln:
            print(f"   {ln.strip()}")
    if build_rc != 0:
        print("итог: --runs КРАСНЫЙ (сборка)")
        return RC_RED
    if rss_mb is None:
        print("Вердикт: N/A, не зелёный (rc=2): пик RSS не прочитан")
        return RC_NA
    over = rss_mb > RSS_LIMIT_MB
    print(f"## Пик RSS: {rss_mb:.0f} МБ (порог {RSS_LIMIT_MB} МБ): "
          f"{'ПРЕВЫШЕН — план пересобирается, не продавливается' if over else 'ок'}")
    if over:
        print(f"Вердикт: ОТКАЗ (rc={RC_REFUSE}): пик RSS {rss_mb:.0f} МБ > {RSS_LIMIT_MB} МБ")
        return RC_REFUSE
    # 4. #print axioms через scratch /tmp (репо не трогается)
    body = "import Proofs.Norms\n" + "\n".join(
        f"#print axioms {t}" for t in AXIOM_THEOREMS) + "\n"
    ok_ax = True
    with tempfile.TemporaryDirectory(prefix="normspriority-ax-") as td:
        scratch = Path(td) / "Axioms.lean"
        scratch.write_text(body, encoding="utf-8")
        env = dict(os.environ)
        env["HOME"] = "/root"
        try:
            proc = subprocess.run(["lake", "env", "lean", str(scratch)],
                                  cwd=str(proofs), capture_output=True, text=True,
                                  encoding="utf-8", errors="replace",
                                  timeout=600, env=env)
        except subprocess.TimeoutExpired:
            print("Вердикт: N/A, не зелёный (rc=2): таймаут axioms-скретча")
            return RC_NA
        if proc.returncode != 0:
            print(f"## Аксиомы: скретч НЕ прошёл (rc={proc.returncode})")
            print((proc.stdout or "") + (proc.stderr or ""))
            return RC_RED
        ax_out = (proc.stdout or "") + (proc.stderr or "")
    print("## Аксиомы теорем среза (допустимо только propext/Classical.choice/Quot.sound)")
    for ln in ax_out.splitlines():
        if "depends on axioms" not in ln:
            continue
        name = ln.split("'")[1]
        used = set(ln.split("[")[1].rstrip("]").replace(" ", "").split(","))
        extra = used - ALLOWED_AXIOMS
        if extra:
            ok_ax = False
            print(f"- {name}: НЕСТАНДАРТНЫЕ: {', '.join(sorted(extra))}")
        else:
            print(f"- {name}: {', '.join(sorted(used))}")
    if not ok_ax:
        print("итог: --runs КРАСНЫЙ (нестандартные аксиомы)")
        return RC_RED
    # 5. детектор примеров уже зелёный статикой — финальный вердикт
    print(f"## Детектор примеров: {info.get('examples', '?')} — OK (статикой выше)")
    print("итог: --runs OK (сборка + RSS + аксиомы + детектор)")
    return RC_OK


# ------------------------------------------------------ self-test

def make_sandbox(root: Path, norms_body: str, aggregate_imports: bool = True,
                 examples: dict | None = None, pin: str = "leanprover/lean4:v4.36.0-rc2",
                 default_targets: bool = True) -> None:
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    (root / "proofs" / "Proofs" / "Norms.lean").write_text(norms_body, encoding="utf-8")
    agg = "import Proofs.Policy\n" + ("import Proofs.Norms\n" if aggregate_imports else "")
    (root / AGGREGATE_REL).write_text(agg, encoding="utf-8")
    targets = DEFAULT_TARGETS if default_targets else 'defaultTargets = ["Other"]'
    (root / LAKEFILE_REL).write_text(
        'name = "proofs"\nversion = "0.1.0"\n' + targets +
        '\n\n[[lean_lib]]\nname = "Proofs"\n', encoding="utf-8")
    (root / MANIFEST_REL).write_text(
        '{"version": "1.3.0", "packages": [], "name": "proofs"}\n', encoding="utf-8")
    (root / TOOLCHAIN_REL).write_text(pin + "\n", encoding="utf-8")
    (root / EXAMPLES_REL).write_text(
        json.dumps(examples if examples is not None else GOOD_EXAMPLES,
                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


GOOD_NORMS = """module
namespace Norms
public structure Norm where
  id : String
  applies : Bool
  higher : List String
  delegates : List String
public def beats (a b : Norm) : Bool :=
  a.applies && b.applies && a.higher.contains b.id
public def cycle3 : Base :=
  [ { id := "n-a", applies := true, higher := ["n-b"], delegates := [] },
    { id := "n-b", applies := true, higher := ["n-c"], delegates := [] },
    { id := "n-c", applies := true, higher := ["n-a"], delegates := [] } ]
public def delCycle3 : Base :=
  [ { id := "d-a", applies := true, higher := [], delegates := ["d-b"] },
    { id := "d-b", applies := true, higher := [], delegates := ["d-c"] },
    { id := "d-c", applies := true, higher := [], delegates := ["d-a"] } ]
public theorem np1_deterministic : True := trivial
public theorem np2_cycle_no_unique_winner : True := trivial
public theorem np3_cycle_breaks_transitivity : True := trivial
public theorem del_cycle_no_unique_winner : True := trivial
public theorem cycle3_total : True := trivial
public theorem delCycle3_translated_total : True := trivial
end Norms
"""

GOOD_EXAMPLES = {
    "schema": "norms-priority-examples/1",
    "examples": [
        {"name": "acyclic-two",
         "base": [{"id": "n-1", "applies": True, "higher": ["n-2"], "delegates": []},
                  {"id": "n-2", "applies": True, "higher": [], "delegates": []}],
         "expect": {"verdict": "ok", "winners": ["n-1"]}},
        {"name": "cycle3",
         "base": [{"id": "n-a", "applies": True, "higher": ["n-b"], "delegates": []},
                  {"id": "n-b", "applies": True, "higher": ["n-c"], "delegates": []},
                  {"id": "n-c", "applies": True, "higher": ["n-a"], "delegates": []}],
         "expect": {"verdict": "refuse", "reason_contains": "цикл"}},
        {"name": "delCycle3-translated",
         "base": [{"id": "d-a", "applies": True, "higher": [], "delegates": ["d-b"]},
                  {"id": "d-b", "applies": True, "higher": [], "delegates": ["d-c"]},
                  {"id": "d-c", "applies": True, "higher": [], "delegates": ["d-a"]}],
         "translate": True,
         "expect": {"verdict": "refuse", "reason_contains": "цикл"}},
    ],
}


def invoke(args: list[str], root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(Path(__file__).resolve()), *args, str(root)],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=300)


def cmd_self_test() -> int:
    results: list[tuple[bool, str]] = []

    def case(ok: bool, name: str) -> None:
        results.append((bool(ok), name))

    # 1. детектор: ацикличная база — победители по семантике Lean
    base = [{"id": "n-1", "applies": True, "higher": ["n-2"], "delegates": []},
            {"id": "n-2", "applies": True, "higher": [], "delegates": []}]
    v, d = detect(base)
    case(v == "ok" and [n["id"] for n in winners(base)] == ["n-1"],
         f"1 ацикличная база: ok, победители n-1 (получил {v}, {d})")
    # 2. цикл приоритетов → отказ «цикл»
    v, d = detect([{"id": "a", "applies": True, "higher": ["b"], "delegates": []},
                   {"id": "b", "applies": True, "higher": ["c"], "delegates": []},
                   {"id": "c", "applies": True, "higher": ["a"], "delegates": []}])
    case(v == "refuse" and "цикл" in d, f"2 цикл приоритетов → отказ ({d})")
    # 3. ничья → отказ
    v, d = detect([{"id": "x", "applies": True, "higher": [], "delegates": []},
                   {"id": "y", "applies": True, "higher": [], "delegates": []}])
    case(v == "refuse" and "ничья" in d, f"3 ничья → отказ ({d})")
    # 4. оба ребра → отказ
    v, d = detect([{"id": "x", "applies": True, "higher": ["y"], "delegates": []},
                   {"id": "y", "applies": True, "higher": ["x"], "delegates": []}])
    case(v == "refuse" and "оба ребра" in d, f"4 оба ребра → отказ ({d})")
    # 5. дубликат id → отказ
    v, d = detect([{"id": "d", "applies": True, "higher": [], "delegates": []},
                   {"id": "d", "applies": True, "higher": [], "delegates": []}])
    case(v == "refuse" and "дубликат" in d, f"5 дубликат id → отказ ({d})")
    # 6. DEL: цикл делегирования после перевода → отказ (тот же детектор)
    base = [{"id": "d-a", "applies": True, "higher": [], "delegates": ["d-b"]},
            {"id": "d-b", "applies": True, "higher": [], "delegates": ["d-c"]},
            {"id": "d-c", "applies": True, "higher": [], "delegates": ["d-a"]}]
    tr = translated(base)
    v, d = detect(tr)
    case(v == "refuse" and "цикл" in d,
         f"6 DEL: перевод делегирования → цикл приоритетов → отказ ({d})")
    # 7. детерминизм: повтор детектора байт-в-байт
    base = GOOD_EXAMPLES["examples"][1]["base"]
    first = detect(base)
    second = detect(base)
    case(first == second, "7 повторный детект того же входа — тот же вердикт")
    # 8. --check зелёный на песочнице (маркеры + импорт + примеры + совпадение с Lean)
    with tempfile.TemporaryDirectory(prefix="nps-good-") as td:
        good = Path(td)
        make_sandbox(good, GOOD_NORMS)
        p = invoke(["--check"], good)
        case(p.returncode == 0 and "итог: --check OK" in p.stdout,
             f"8 --check песочницы зелёный (rc={p.returncode})")
    # 9. --check красный: sorry в Norms.lean
    with tempfile.TemporaryDirectory(prefix="nps-sorry-") as td:
        bad = Path(td)
        make_sandbox(bad, GOOD_NORMS.replace("np1_deterministic : True := trivial",
                                            "np1_deterministic : True := sorry"))
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "sorry" in p.stdout,
             "9 sorry в Norms.lean → --check красный")
    # 10. --check красный: агрегат без импорта Proofs.Norms
    with tempfile.TemporaryDirectory(prefix="nps-noimp-") as td:
        bad = Path(td)
        make_sandbox(bad, GOOD_NORMS, aggregate_imports=False)
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "не импортирует" in p.stdout,
             "10 агрегат без import Proofs.Norms → --check красный (сирота)")
    failed = sum(0 if flag else 1 for flag, _ in results)
    for flag, name in results:
        print(f"[{'ok' if flag else 'FAIL'}] {name}")
    print(f"проверок: {len(results)}; провалов: {failed}")
    return 0 if failed == 0 and len(results) == 10 else 1


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("нет режима (--check / --runs / --self-test) — fail-closed")
        return 2
    mode, rest = args[0], args[1:]
    root = Path(rest[0]).resolve() if rest else ROOT_DEFAULT
    if mode == "--check":
        return cmd_check(root)
    if mode == "--runs":
        return cmd_runs(root)
    if mode == "--self-test":
        return cmd_self_test()
    print(f"неизвестный режим {mode!r} (--check / --runs / --self-test)")
    return 2


if __name__ == "__main__":
    sys.exit(main())
