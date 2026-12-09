"""interchange — INTERCHANGE-R1 (№74, S, E-0162): теорема замены для детерминированного посредника.

Задача №74 TASKS.md (блок М планов 08.12, T4 = теорема замены; источник: цель фазы 4
(№47) + план 08.12 T4): proofs/Proofs/Interchangeability.lean — для детерминированного
посредника совпадение конечных трасс журнала ⇒ наблюдательная эквивалентность ячейки;
assume-guarantee: A ⊑ C, B ⊑ C ⇒ инварианты сети; критерий ацикличности — мост к №73
(NP1); негативный контроль: ячейка с одним различающимся observable-шагом —
эквивалентность не выводится (машиностроимый негатив по образцу HML-различающей
формулы из cslib-digest.md). Словарь LTS/simulation/bisimulation — из cslib-digest,
БЕЗ lake-зависимости; Deterministic.bisim_tfae (Mathlib) — отложенный лейн.

Двойная реализация — суть среза: прибор зеркалит семантику Interchangeability.lean
вычислимо (step/runTo/traceEq поле-в-поле: шаг = первое ребро пары (источник, метка),
прогон = свёртка шагов, эквивалентность = согласованность шагов на каждой достижимой
паре состояний) и сверяет примеры lab/tools/interchange-examples.json с Lean-литералами
cellA/cellB. НО прибор НЕ доказательство: IC1-IC3/SIM доказаны в Lean; прибор —
детектор данных, обязан отказывать fail-closed (N/A ≠ PASS): битые данные (старт/состояния/
рёбра), недетерминированные рёбра, ghost-ветки (недостижимые состояния — подозрительные
данные, прецедент отказа «ничья» №73: детектор строже теоремы), различающий шаг.

Контракт (fail-closed):
- --check [ROOT]: proofs/Proofs/Interchangeability.lean существует, содержит маркеры
  (ic1_interchange, ic2_bisim_traceEq, ic3_negative, interchangeability,
  sim_preserves_trace_safety, acyclic_priority_singleton) и НЕ содержит sorry; агрегат
  proofs/Proofs.lean импортирует Proofs.Interchangeability; lakefile defaultTargets
  ["Proofs"]; lake-manifest packages: []; пин lean-toolchain точный; примеры валидны
  по схеме, ячейки cellA/cellB совпадают с Lean-литералами поле-в-поле; детектор
  воспроизводит все ожидания примеров (ok → эквивалентность; refuse → отказ с маркером
  причины). Exit 0/1.
- --runs [ROOT]: --check + ресурсная дисциплина блока М: bin/resource_guard.py --check
  (rc=3 → отказ, тяжёлый лейн не запускается; rc=2 → N/A, не зелёный); lake build
  Proofs.Interchangeability под HOME=/root с /usr/bin/time -v, пик RSS ≤ 900 МБ
  (превышение → rc=3, план пересобирается, не продавливается); #print axioms через
  scratch /tmp + lake env lean — только propext/Classical.choice/Quot.sound.
  Exit 0/1/2/3.
- --self-test: 10 кейсов на песочнице (детектор + статика + детерминизм), БЕЗ lake:
  живая сборка проверяется батарей среза (--runs) и CI-джобой lean (агрегат собирает
  Proofs.Interchangeability автоматически через импорт). Exit 0/1.

Границы: прибор судит МОДЕЛЬ и ДАННЫЕ, не соответствие Rust-кода модели; детерминизм
живой комнаты — недоказанное допущение (в Lean — гипотеза теоремы, здесь — контракт
данных прибора); подъём C→A для модели, не для кода; соответствие Rust-кода модели не
заявляется; слабая бисимуляция (τ-переходы) и композиция ячеек — вне среза; HML —
образец негатива, не полная логика; Mathlib-версии — отложенный лейн; systemd-run
MemoryMax вне прибора (прибор измеряет RSS фактического запуска).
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
INTERCHANGE_REL = "proofs/Proofs/Interchangeability.lean"
AGGREGATE_REL = "proofs/Proofs.lean"
LAKEFILE_REL = "proofs/lakefile.toml"
MANIFEST_REL = "proofs/lake-manifest.json"
TOOLCHAIN_REL = "proofs/lean-toolchain"
EXAMPLES_REL = "lab/tools/interchange-examples.json"
GUARD_REL = "bin/resource_guard.py"

DEFAULT_TARGETS = 'defaultTargets = ["Proofs"]'
TOOLCHAIN_RE = re.compile(r"^leanprover/lean4:v\d+\.\d+\.\d+(-rc\d+)?$")
INTERCHANGE_MARKERS = (
    "ic1_interchange",
    "ic2_bisim_traceEq",
    "ic3_negative",
    "interchangeability",
    "sim_preserves_trace_safety",
    "acyclic_priority_singleton",
)
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
AXIOM_THEOREMS = (
    "Interchange.ic1_interchange",
    "Interchange.ic2_bisim_traceEq",
    "Interchange.ic3_negative",
    "Interchange.interchangeability",
    "Interchange.sim_preserves_trace_safety",
    "Interchange.acyclic_priority_singleton",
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

def validate(cell: dict) -> str:
    """Валидность данных ячейки: '' = ок; иначе причина (fail-closed)."""
    states = list(cell["states"])
    if not states:
        return "пуст список состояний"
    if len(set(states)) != len(states):
        return "дубликат состояния: " + ", ".join(
            sorted({s for s in states if states.count(s) > 1}))
    if cell["start"] not in states:
        return f"старт {cell['start']!r} не в списке состояний"
    for e in cell["edges"]:
        if not e.get("label"):
            return "пустая метка ребра"
        if e["src"] not in states:
            return f"ребро из неизвестного состояния {e['src']!r}"
        if e["dst"] not in states:
            return f"ребро в неизвестное состояние {e['dst']!r}"
    return ""


def det_conflict(cell: dict) -> str:
    """Детерминизм: '' = ок; иначе пара (источник, метка) с разными целями.

    Зеркалит Lean det: все рёбра с парой (src, label) ведут в одно состояние;
    step берёт первое совпадающее — конфликт рёбер обязан быть отвергнут
    ДО прогона (в Lean — гипотеза hda/hdb, здесь — контракт данных).
    """
    edges = list(cell["edges"])
    for i, e in enumerate(edges):
        for f in edges[i + 1:]:
            if e["src"] == f["src"] and e["label"] == f["label"] and e["dst"] != f["dst"]:
                return (f"пара ({e['src']}, {e['label']}) ведёт в "
                        f"{e['dst']!r} и {f['dst']!r}")
    return ""


def step(cell: dict, s: str, l: str) -> str | None:
    """Шаг как в Lean: цель первого ребра (источник, метка); нет — None."""
    for e in cell["edges"]:
        if e["src"] == s and e["label"] == l:
            return e["dst"]
    return None


def reachable(cell: dict) -> set:
    """Достижимые из старта состояния (конечная ячейка — замыкание конечно)."""
    seen = {cell["start"]}
    frontier = [cell["start"]]
    while frontier:
        s = frontier.pop()
        for e in cell["edges"]:
            if e["src"] == s and e["dst"] not in seen:
                seen.add(e["dst"])
                frontier.append(e["dst"])
    return seen


def ghost_states(cell: dict) -> list:
    """Ghost-ветка: объявленное, но недостижимое состояние (подозрительные
    данные — детектор строже теоремы, прецедент отказа «ничья» №73)."""
    return sorted(s for s in cell["states"] if s not in reachable(cell))


def labels_of(cell: dict) -> list:
    return sorted({e["label"] for e in cell["edges"]})


def detect_pair(a: dict, b: dict) -> tuple[str, str]:
    """Детектор пары: ok ⇔ трассы журнала совпадают (обе ячейки шагают
    одинаково на каждой достижимой паре состояний — BFS по произведению);
    refuse fail-closed: битые данные, недет, ghost, различающий шаг.
    Зеркалит Lean TraceEq: ∀ ls, (runTo a a.start ls).isSome =
    (runTo b b.start ls).isSome — различающая метка на достижимой паре
    (образец HML-различающей формулы) обязана быть поймана.
    """
    for name, cell in (("A", a), ("B", b)):
        bad = validate(cell)
        if bad:
            return ("refuse", f"битая ячейка {name}: {bad}")
    for name, cell in (("A", a), ("B", b)):
        conflict = det_conflict(cell)
        if conflict:
            return ("refuse", f"ячейка {name} не детерминирована: {conflict}")
    for name, cell in (("A", a), ("B", b)):
        ghosts = ghost_states(cell)
        if ghosts:
            return ("refuse", f"ghost-ветка, ячейка {name}: "
                              f"недостижимые состояния {', '.join(ghosts)}")
    lab = sorted(set(labels_of(a)) | set(labels_of(b)))
    seen = set()
    frontier = [(a["start"], b["start"])]
    while frontier:
        sa, sb = frontier.pop(0)
        if (sa, sb) in seen:
            continue
        seen.add((sa, sb))
        for l in lab:
            ta = step(a, sa, l)
            tb = step(b, sb, l)
            if (ta is None) != (tb is None):
                who = ("A может, B не может" if ta is not None
                       else "B может, A не может")
                return ("refuse", f"различающий шаг: из пары ({sa}, {sb}) "
                                  f"по метке {l!r} {who}")
            if ta is not None and (ta, tb) not in seen:
                frontier.append((ta, tb))
    return ("ok", "")


def run_example(ex: dict) -> tuple[bool, str]:
    """Детектор на примере против ожидания. Возвращает (совпало, описание)."""
    verdict, detail = detect_pair(ex["a"], ex["b"])
    expect = ex["expect"]
    if expect["verdict"] == "refuse":
        marker = expect.get("reason_contains", "")
        if verdict != "refuse":
            return (False, f"{ex['name']}: детектор обязан отказать, а дал ok")
        if marker not in detail:
            return (False, f"{ex['name']}: отказ без маркера {marker!r}: {detail}")
        return (True, f"{ex['name']}: отказ ПРИНЯТ ({detail})")
    if verdict != "ok":
        return (False, f"{ex['name']}: детектор отказал на эквивалентной паре: {detail}")
    return (True, f"{ex['name']}: пара эквивалентна (трассы совпадают)")


# --------------------------------------- Lean-литералы против примеров

STATES_RE = re.compile(r"states\s*:=\s*\[")
START_RE = re.compile(r'start\s*:=\s*"([^"]+)"')
EDGES_RE = re.compile(r"edges\s*:=\s*\[")
EDGE_RE = re.compile(
    r'\{\s*src\s*:=\s*"([^"]+)"\s*,\s*label\s*:=\s*"([^"]+)"\s*,\s*'
    r'dst\s*:=\s*"([^"]+)"\s*\}')


def _balanced(text: str, start: int) -> tuple:
    """Тело списка [ ... ] по парному балансу скобок (non-greedy обрезался
    бы на вложенных литералах — урок №73, defect 3356)."""
    depth = 0
    for j in range(start, len(text)):
        if text[j] == "[":
            depth += 1
        elif text[j] == "]":
            depth -= 1
            if depth == 0:
                return (text[start + 1:j], j)
    raise ValueError("скобки не сбалансированы (fail-closed)")


def lean_cell(text: str, name: str) -> dict:
    """Ячейка из Lean-литералов public def <name> : Cell where
    (fail-closed на любом дефекте)."""
    m = re.search(rf"public def {re.escape(name)} : Cell where", text)
    if not m:
        raise ValueError(f"в Interchangeability.lean нет public def {name} : Cell")
    ms = STATES_RE.search(text, m.end())
    mst = START_RE.search(text, m.end())
    me = EDGES_RE.search(text, m.end())
    if not (ms and mst and me):
        raise ValueError(f"литералы {name}: states/start/edges не найдены (fail-closed)")
    if not (ms.end() < mst.start() < me.start()):
        raise ValueError(f"литералы {name}: порядок полей нарушен (fail-closed)")
    states_body, _ = _balanced(text, ms.end() - 1)
    edges_body, _ = _balanced(text, me.end() - 1)
    states = [p.strip().strip('"') for p in states_body.split(",") if p.strip()]
    edges = [{"src": s, "label": l, "dst": d}
             for s, l, d in EDGE_RE.findall(edges_body)]
    if not states:
        raise ValueError(f"литералы {name}: состояния пусты (fail-closed)")
    if not edges:
        raise ValueError(f"литералы {name}: рёбра не разбираются (fail-closed)")
    return {"states": states, "start": mst.group(1), "edges": edges}


def example_pair(examples: dict, name: str) -> dict:
    for ex in examples["examples"]:
        if ex["name"] == name:
            return ex
    raise ValueError(f"в примерах нет {name}")


# ------------------------------------------------------ статика --check

def static_problems(root: Path) -> tuple[list[str], dict]:
    problems: list[str] = []
    info: dict = {}
    icl = root / INTERCHANGE_REL
    if not icl.is_file():
        problems.append(f"нет {INTERCHANGE_REL} — модель среза отсутствует (fail-closed)")
        return problems, info
    text = read_text(icl)
    for marker in INTERCHANGE_MARKERS:
        if marker not in text:
            problems.append(f"Interchangeability.lean без маркера {marker!r} — "
                            "теорема среза отсутствует")
    if re.search(r"^\s*sorry\b|[:=]\s*sorry\b", text, flags=re.M):
        problems.append("Interchangeability.lean содержит sorry — доказательство "
                        "не завершено")
    if "namespace Interchange" not in text:
        problems.append("Interchangeability.lean без namespace Interchange")
    agg = root / AGGREGATE_REL
    if not agg.is_file():
        problems.append(f"нет {AGGREGATE_REL} (агрегат) — fail-closed")
    else:
        atext = read_text(agg)
        if not re.search(r"^import\s+Proofs\.Interchangeability\s*$", atext,
                         flags=re.M):
            problems.append("агрегат Proofs.lean не импортирует "
                            "Proofs.Interchangeability — модуль не собирается "
                            "в CI (check_lean_imports: сирота)")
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
    if examples.get("schema") != "interchange-examples/1":
        problems.append("схема примеров не interchange-examples/1 — fail-closed")
        return problems, info
    if not examples.get("examples"):
        problems.append("примеры пусты — детектору нечего проверять (fail-closed)")
        return problems, info
    info["examples"] = len(examples["examples"])
    # двойная реализация: cellA/cellB совпадают с Lean-литералами поле-в-поле
    try:
        for lean_name, ex_name in (("cellA", "refuse-differ-one-step"),
                                   ("cellB", "refuse-differ-one-step")):
            lc = lean_cell(text, lean_name)
            side = "a" if lean_name == "cellA" else "b"
            xc = example_pair(examples, ex_name)[side]
            if lc != xc:
                problems.append(f"ячейка {lean_name} разошлась с примером "
                                f"{ex_name}.{side}: {xc} ≠ {lc}")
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
    print("# INTERCHANGE-R1: --check (статические инварианты + детектор примеров)")
    print(f"пин тулчейна: {info.get('pin', '?')}")
    print(f"импортов в агрегате: {info.get('aggregate_imports', '?')} "
          f"(с Proofs.Interchangeability)")
    print(f"примеров: {info.get('examples', '?')} (детектор fail-closed)")
    if problems:
        for p in problems:
            print(f"КРАСНЫЙ: {p}")
        print("итог: инварианты НАРУШЕНЫ")
        return RC_RED
    print("маркеры IC1/IC2/IC3/interchangeability/SIM/BRIDGE на месте; sorry нет; "
          "агрегат импортирует Proofs.Interchangeability; манифест packages: []; "
          "cellA/cellB совпали с Lean-литералами поле-в-поле; детектор воспроизвёл "
          "все ожидания")
    print("итог: --check OK")
    return RC_OK


# ------------------------------------------------------ живой --runs

def _have(executable: str) -> bool:
    from shutil import which
    return which(executable) is not None


def cmd_runs(root: Path) -> int:
    problems, info = static_problems(root)
    lines = ["# INTERCHANGE-R1: --runs (живая сборка + ресурсная дисциплина блока М)",
             ""]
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
    # 2. исполнители живы? (host-only: WSL; в CI ubuntu-latest lake ставит джоба lean)
    if not _have("lake"):
        print(f"Вердикт: N/A, не зелёный (rc={RC_NA}): нет lake на PATH "
              "(host-only исполнитель WSL; CI собирает агрегат джобой lean)")
        return RC_NA
    if not Path("/usr/bin/time").exists():
        print(f"Вердикт: N/A, не зелёный (rc={RC_NA}): нет /usr/bin/time — пик RSS "
              "не измерить (дисциплина блока М: не PASS без измерения)")
        return RC_NA
    # 3. lake build Proofs.Interchangeability под HOME=/root с пиком RSS
    with tempfile.TemporaryDirectory(prefix="interchange-time-") as td:
        timefile = Path(td) / "time.txt"
        env = dict(os.environ)
        env["HOME"] = "/root"
        try:
            proc = subprocess.run(
                ["/usr/bin/time", "-v", "-o", str(timefile),
                 "lake", "build", "Proofs.Interchangeability"],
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
    print(f"## lake build Proofs.Interchangeability: rc={build_rc}")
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
        print(f"Вердикт: ОТКАЗ (rc={RC_REFUSE}): пик RSS {rss_mb:.0f} МБ "
              f"> {RSS_LIMIT_MB} МБ")
        return RC_REFUSE
    # 4. #print axioms через scratch /tmp (репо не трогается)
    body = ("import Proofs.Interchangeability\n" + "\n".join(
        f"#print axioms {t}" for t in AXIOM_THEOREMS) + "\n")
    ok_ax = True
    with tempfile.TemporaryDirectory(prefix="interchange-ax-") as td:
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

def make_sandbox(root: Path, icl_body: str, aggregate_imports: bool = True,
                 examples: dict | None = None, pin: str = "leanprover/lean4:v4.36.0-rc2",
                 default_targets: bool = True) -> None:
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    (root / "proofs" / "Proofs" / "Interchangeability.lean").write_text(
        icl_body, encoding="utf-8")
    agg = ("import Proofs.Policy\n" +
           ("import Proofs.Interchangeability\n" if aggregate_imports else ""))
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


CELL_A = {"states": ["a0", "a1", "a2"], "start": "a0",
          "edges": [{"src": "a0", "label": "read", "dst": "a1"},
                    {"src": "a1", "label": "write", "dst": "a2"}]}
CELL_B = {"states": ["b0", "b1", "b2"], "start": "b0",
          "edges": [{"src": "b0", "label": "read", "dst": "b1"},
                    {"src": "b1", "label": "drop", "dst": "b2"}]}
CELL_B_RENAME = {"states": ["b0", "b1", "b2"], "start": "b0",
                 "edges": [{"src": "b0", "label": "read", "dst": "b1"},
                           {"src": "b1", "label": "write", "dst": "b2"}]}

GOOD_ICL = """import Proofs.Norms
namespace Interchange
public structure Edge where
  src : String
  label : String
  dst : String
public structure Cell where
  states : List String
  start : String
  edges : List Edge
public def cellA : Cell where
  states := ["a0", "a1", "a2"]
  start := "a0"
  edges := [ { src := "a0", label := "read", dst := "a1" },
             { src := "a1", label := "write", dst := "a2" } ]
public def cellB : Cell where
  states := ["b0", "b1", "b2"]
  start := "b0"
  edges := [ { src := "b0", label := "read", dst := "b1" },
             { src := "b1", label := "drop", dst := "b2" } ]
public theorem ic1_interchange : True := trivial
public theorem ic2_bisim_traceEq : True := trivial
public theorem ic3_negative : True := trivial
public theorem interchangeability : True := trivial
public theorem sim_preserves_trace_safety : True := trivial
public theorem acyclic_priority_singleton : True := trivial
end Interchange
"""

GOOD_EXAMPLES = {
    "schema": "interchange-examples/1",
    "examples": [
        {"name": "reindex",
         "a": CELL_A, "b": CELL_B_RENAME,
         "expect": {"verdict": "ok"}},
        {"name": "refuse-differ-one-step",
         "a": CELL_A, "b": CELL_B,
         "expect": {"verdict": "refuse", "reason_contains": "различающий шаг"}},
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

    # 1. эквивалентная пара (переименование состояний) → ok
    v, d = detect_pair(CELL_A, CELL_B_RENAME)
    case(v == "ok", f"1 эквивалентная пара: ok (получил {v}, {d})")
    # 2. различающий шаг: метка «write» различает cellA/cellB → отказ
    v, d = detect_pair(CELL_A, CELL_B)
    case(v == "refuse" and "различающий шаг" in d,
         f"2 различающий шаг → отказ ({d})")
    # 3. недетерминированные рёбра → отказ ДО прогона
    nondet = {"states": ["x0", "x1", "x2"], "start": "x0",
              "edges": [{"src": "x0", "label": "go", "dst": "x1"},
                        {"src": "x0", "label": "go", "dst": "x2"}]}
    v, d = detect_pair(nondet, CELL_A)
    case(v == "refuse" and "не детерминирована" in d,
         f"3 недет-ребро → отказ ({d})")
    # 4. битая ячейка: старт не в состояниях → отказ
    broken = {"states": ["x0", "x1"], "start": "x-nope",
              "edges": [{"src": "x0", "label": "go", "dst": "x1"}]}
    v, d = detect_pair(broken, CELL_A)
    case(v == "refuse" and "битая ячейка" in d, f"4 битая ячейка → отказ ({d})")
    # 5. ghost-ветка: недостижимое состояние → отказ (детектор строже теоремы)
    ghost = {"states": ["x0", "x1", "x-ghost"], "start": "x0",
             "edges": [{"src": "x0", "label": "go", "dst": "x1"}]}
    v, d = detect_pair(ghost, CELL_A)
    case(v == "refuse" and "недостижим" in d, f"5 ghost-ветка → отказ ({d})")
    # 6. детерминизм: повторный детект того же входа — тот же вердикт
    first = detect_pair(CELL_A, CELL_B)
    second = detect_pair(CELL_A, CELL_B)
    case(first == second, "6 повторный детект того же входа — тот же вердикт")
    # 7. --check зелёный на песочнице (маркеры + импорт + примеры + Lean-литералы)
    with tempfile.TemporaryDirectory(prefix="icl-good-") as td:
        good = Path(td)
        make_sandbox(good, GOOD_ICL)
        p = invoke(["--check"], good)
        case(p.returncode == 0 and "итог: --check OK" in p.stdout,
             f"7 --check песочницы зелёный (rc={p.returncode})")
    # 8. --check красный: sorry в Interchangeability.lean
    with tempfile.TemporaryDirectory(prefix="icl-sorry-") as td:
        bad = Path(td)
        make_sandbox(bad, GOOD_ICL.replace(
            "ic1_interchange : True := trivial",
            "ic1_interchange : True := sorry"))
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "sorry" in p.stdout,
             "8 sorry в Interchangeability.lean → --check красный")
    # 9. --check красный: агрегат без импорта Proofs.Interchangeability
    with tempfile.TemporaryDirectory(prefix="icl-noimp-") as td:
        bad = Path(td)
        make_sandbox(bad, GOOD_ICL, aggregate_imports=False)
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "не импортирует" in p.stdout,
             "9 агрегат без import Proofs.Interchangeability → --check красный (сирота)")
    # 10. --check красный: planted ложное ожидание (ghost при ожидании ok)
    with tempfile.TemporaryDirectory(prefix="icl-planted-") as td:
        bad = Path(td)
        planted = json.loads(json.dumps(GOOD_EXAMPLES, ensure_ascii=False))
        planted["examples"].append({
            "name": "ghost-expected-ok",
            "a": {"states": ["x0", "x1", "x-ghost"], "start": "x0",
                  "edges": [{"src": "x0", "label": "go", "dst": "x1"}]},
            "b": CELL_A,
            "expect": {"verdict": "ok"}})
        make_sandbox(bad, GOOD_ICL, examples=planted)
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "не воспроизводит" in p.stdout,
             "10 planted ложное ожидание (ghost при ожидании ok) → --check красный")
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
