"""refinement_registry — LEAN-RUST-EQUIVALENCE-R1 (№25, M, E-0163): лестница
refinement норма-спека → policy.json → Rust-посредник → бинарник + forward
simulation моста Impl↔Spec.

Задача №25 TASKS.md (расширение третьего аудита 08.12,
docs/PLAN-ADEQUACY-REFINEMENT-LOWMEM-2026-12-08.md): docs/REFINEMENT.md —
лестница со статусами proved/measured/absent на каждой ступени + команда;
proofs/Proofs/Simulation.lean — forward simulation моста Impl↔Spec на
конечных трассах (словарь №74) + негативный контроль (одно отличающееся
observable-поле — симуляция не выводится); прибор обязан красить ступень
без статуса (fail-closed). Доктрина: seL4 — лестница refinement, CompCert —
forward simulation; честность бюджета F18/F56: бюджет попыток/ретраев/
таймаутов фиксируется в протоколе закрытия среза.

Прибор НЕ доказательство: FS1-FS6 доказаны в Lean; прибор — детектор
данных и реестр лестницы, обязан отказывать fail-closed (N/A ≠ PASS):
битые данные, недет-рёбра, ghost-ветки, свидетель симуляции не покрывающий
шаг, различающий observable-шаг, ступень без статуса, статус без
команды-прибора.

Контракт (fail-closed):
- --check [ROOT]: proofs/Proofs/Simulation.lean существует, содержит
  маркеры (fs1_sim_trace_incl, fs2_sim_trans, fs3_no_sim_of_trace_diff,
  fs4_negative, fs5_interchange_refinement,
  fs6_refine_after_interchange) и НЕ содержит sorry (вкл. тактик-форму
  := sorry); агрегат proofs/Proofs.lean импортирует Proofs.Simulation;
  lakefile defaultTargets ["Proofs"]; lake-manifest packages: []; пин
  lean-toolchain точный; docs/REFINEMENT.md — лестница: ровно 4 ступени,
  у каждой ровно один статус из {proved, measured, absent} (ступень без
  статуса — RED) и ровно одна непустая команда; proved/measured-команда
  обязана ссылаться на существующий файл репо (статус без прибора —
  нечестен), absent-команда обязана честно содержать «нет прибора»;
  примеры lab/tools/refinement-examples.json валидны по схеме
  refinement-examples/1, ячейки implCell/specCell совпадают с
  Lean-литералами поле-в-поле (баланс скобок — урок 3356); детектор
  воспроизводит все ожидания примеров. Exit 0/1.
- --runs [ROOT]: --check + ресурсная дисциплина блока М:
  bin/resource_guard.py --check (rc=3 → отказ, тяжёлый лейн не
  запускается; rc=2 → N/A, не зелёный); lake build Proofs.Simulation под
  HOME=/root с /usr/bin/time -v, пик RSS ≤ 900 МБ (превышение → rc=3,
  план пересобирается, не продавливается); #print axioms через scratch
  /tmp + lake env lean — только propext/Classical.choice/Quot.sound.
  Exit 0/1/2/3.
- --self-test: 10 кейсов на песочнице (детектор + лестница + статика),
  БЕЗ lake: живая сборка проверяется батарей среза (--runs) и CI-джобой
  lean (агрегат собирает Proofs.Simulation автоматически через импорт).
  Exit 0/1.

Границы: прибор судит МОДЕЛЬ, ДАННЫЕ и ЛЕСТНИЦУ-документ, не
соответствие Rust-кода модели; соответствие Rust-кода Lean-модели не
заявляется (граница №74); детерминизм живой комнаты — недоказанное
допущение (контракт данных прибора, НЕ гипотеза теорем FS1-FS6);
бесконечные трассы не рассматриваются; systemd-run MemoryMax вне
прибора (прибор измеряет RSS фактического запуска).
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
SIM_REL = "proofs/Proofs/Simulation.lean"
AGGREGATE_REL = "proofs/Proofs.lean"
LAKEFILE_REL = "proofs/lakefile.toml"
MANIFEST_REL = "proofs/lake-manifest.json"
TOOLCHAIN_REL = "proofs/lean-toolchain"
LADDER_REL = "docs/REFINEMENT.md"
EXAMPLES_REL = "lab/tools/refinement-examples.json"
GUARD_REL = "bin/resource_guard.py"

DEFAULT_TARGETS = 'defaultTargets = ["Proofs"]'
TOOLCHAIN_RE = re.compile(r"^leanprover/lean4:v\d+\.\d+\.\d+(-rc\d+)?$")
SIM_MARKERS = (
    "fs1_sim_trace_incl",
    "fs2_sim_trans",
    "fs3_no_sim_of_trace_diff",
    "fs4_negative",
    "fs5_interchange_refinement",
    "fs6_refine_after_interchange",
)
AXIOM_THEOREMS = (
    "Simulation.fs1_sim_trace_incl",
    "Simulation.fs2_sim_trans",
    "Simulation.fs3_no_sim_of_trace_diff",
    "Simulation.fs4_negative",
    "Simulation.fs5_interchange_refinement",
    "Simulation.fs6_refine_after_interchange",
)
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
RSS_LIMIT_MB = 900
LAKE_TIMEOUT = 900

RC_OK = 0
RC_RED = 1
RC_NA = 2
RC_REFUSE = 3

LADDER_STEP_RE = re.compile(r"^## Ступень (\d):(.*)$", re.M)
STATUS_RE = re.compile(r"^- статус:\s*(\S+)", re.M)
COMMAND_RE = re.compile(r"^- команда:\s*(.+)$", re.M)
PATH_TOKEN_RE = re.compile(
    r"(?:bin|tests|core-rs|proofs|lab|docs)/[A-Za-z0-9_\-./]+")
ALLOWED_STATUSES = ("proved", "measured", "absent")
STEP_TITLES = ("норм", "policy.json", "Impl", "бинарник")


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
    """Детерминизм: '' = ок; иначе пара (источник, метка) с разными
    целями. Контракт данных прибора (в №74 — гипотезы det теоремы
    замены; в №25 теоремы FS1-FS6 от det не зависят — прибор всё равно
    обязан отказать на недет-данных ДО прогона, прецедент №73/№74)."""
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


def run_trace(cell: dict, trace: list) -> str | None:
    """Прогон трассы из старта (зеркало Lean runTo); None — не шагается."""
    s = cell["start"]
    for l in trace:
        nxt = step(cell, s, l)
        if nxt is None:
            return None
        s = nxt
    return s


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


def detect_pair(impl: dict, spec: dict, witness: list | None = None,
                trace: list | None = None) -> tuple[str, str]:
    """Детектор пары Impl/Spec: ok ⇔ свидетель симуляции верен;
    refuse fail-closed: битые данные, недет, ghost, свидетель не
    покрывает шаг, различающий observable-шаг, вердикт не вычислим.

    Зеркалит Lean Sim (№74, public): S связывает старты и переносит
    шаги реализации в шаги спецификации. Свидетель проверяем
    вычислимо: каждая S-пара достижима из стартовой пары шагами
    реализации; всякий шаг реализации на S-паре покрыт парой целей.
    Негатив: различающая трасса (исполняется в Impl, не в Spec) —
    свидетель невозможен по FS3 (контрапозиция FS1).
    """
    for name, cell in (("Impl", impl), ("Spec", spec)):
        bad = validate(cell)
        if bad:
            return ("refuse", f"битая ячейка {name}: {bad}")
    for name, cell in (("Impl", impl), ("Spec", spec)):
        conflict = det_conflict(cell)
        if conflict:
            return ("refuse", f"ячейка {name} не детерминирована: {conflict}")
    for name, cell in (("Impl", impl), ("Spec", spec)):
        ghosts = ghost_states(cell)
        if ghosts:
            return ("refuse", f"ghost-ветка, ячейка {name}: "
                              f"недостижимые состояния {', '.join(ghosts)}")
    if witness is not None and trace is not None:
        return ("refuse", "пример несёт и свидетеля, и различающую трассу — "
                          "неоднозначный кейс, отказ")
    if trace is not None:
        impl_end = run_trace(impl, trace)
        spec_end = run_trace(spec, trace)
        if impl_end is None:
            return ("refuse", "негатив недействителен: трасса не исполняется "
                              "в реализации — различать нечем")
        if spec_end is not None:
            return ("refuse", "негатив недействителен: трасса исполняется и "
                              "в спецификации — различающего поля нет")
        return ("refuse", "различающий observable-шаг: трасса "
                          f"{' → '.join(trace)!r} исполняется в реализации, "
                          "но не в спецификации (свидетель невозможен, FS3)")
    if witness is not None:
        pairs = [(str(s), str(t)) for s, t in witness]
        if len(set(pairs)) != len(pairs):
            return ("refuse", "свидетель содержит дубликат пары")
        root = (impl["start"], spec["start"])
        if root not in pairs:
            return ("refuse", "свидетель не связывает старты "
                              f"{root[0]!r}/{root[1]!r} — Sim.root нарушен")
        for s, t in pairs:
            if s not in impl["states"]:
                return ("refuse", f"свидетель вне состояний реализации: {s!r}")
            if t not in spec["states"]:
                return ("refuse", f"свидетель вне состояний спецификации: {t!r}")
        seen = {root}
        frontier = [root]
        while frontier:
            s, t = frontier.pop(0)
            for l in labels_of(impl):
                s2 = step(impl, s, l)
                if s2 is None:
                    continue
                t2 = step(spec, t, l)
                if t2 is None:
                    return ("refuse", "свидетель не покрывает шаг: реализация "
                                      f"шагает ({s} → {s2}) по метке {l!r}, "
                                      "спецификация не шагает — симуляции нет")
                if (s2, t2) not in pairs:
                    return ("refuse", "свидетель не покрывает шаг: пара целей "
                                      f"({s2}, {t2}) по метке {l!r} не в "
                                      "свидетеле — перенос Sim.move нарушен")
                if (s2, t2) not in seen:
                    seen.add((s2, t2))
                    frontier.append((s2, t2))
        return ("ok", "")
    return ("refuse", "нет ни свидетеля симуляции, ни различающей трассы — "
                      "вердикт не вычислим, отказ")


def run_example(ex: dict) -> tuple[bool, str]:
    """Детектор на примере против ожидания. Возвращает (совпало, описание)."""
    verdict, detail = detect_pair(ex["impl"], ex["spec"],
                                  ex.get("witness"), ex.get("trace"))
    expect = ex["expect"]
    if expect["verdict"] == "refuse":
        marker = expect.get("reason_contains", "")
        if verdict != "refuse":
            return (False, f"{ex['name']}: детектор обязан отказать, а дал ok")
        if marker not in detail:
            return (False, f"{ex['name']}: отказ без маркера {marker!r}: {detail}")
        return (True, f"{ex['name']}: отказ ПРИНЯТ ({detail})")
    if verdict != "ok":
        return (False, f"{ex['name']}: детектор не воспроизводит ожидание ok — "
                       f"отказ: {detail}")
    return (True, f"{ex['name']}: свидетель симуляции верен (шаги покрыты)")


# --------------------------------------- Lean-литералы против примеров

STATES_RE = re.compile(r"states\s*:=\s*\[")
START_RE = re.compile(r'start\s*:=\s*"([^"]+)"')
EDGES_RE = re.compile(r"edges\s*:=\s*\[")
EDGE_RE = re.compile(
    r'\{\s*src\s*:=\s*"([^"]+)"\s*,\s*label\s*:=\s*"([^"]+)"\s*,\s*'
    r'dst\s*:=\s*"([^"]+)"\s*\}')


def _balanced(text: str, start: int) -> tuple:
    """Тело списка [ ... ] по парному балансу скобок (non-greedy обрезался
    бы на вложенных литералах — урок №73, дефект 3356)."""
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
        raise ValueError(f"в Simulation.lean нет public def {name} : Cell")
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


# ------------------------------------------------ лестница REFINEMENT.md

def parse_ladder(text: str) -> tuple[list[dict], list[str]]:
    """Лестница docs/REFINEMENT.md: ровно 4 ступени, у каждой ровно один
    статус из {proved, measured, absent} и ровно одна непустая команда.
    Возвращает (ступени, проблемы); ступень без статуса — RED."""
    problems: list[str] = []
    steps_raw = LADDER_STEP_RE.findall(text)
    if len(steps_raw) != 4:
        problems.append(f"ступеней {len(steps_raw)} ≠ 4 — лестница обязана "
                        "иметь 4 ступени (норма → политика → посредник → "
                        "бинарник)")
        return [], problems
    nums = [n for n, _ in steps_raw]
    if nums != ["1", "2", "3", "4"]:
        problems.append(f"нумерация ступеней {nums} ≠ [1, 2, 3, 4]")
        return [], problems
    bounds = [m.span() for m in LADDER_STEP_RE.finditer(text)]
    sections = []
    for i, (num, title) in enumerate(steps_raw):
        start = bounds[i][1]
        end = bounds[i + 1][0] if i + 1 < len(bounds) else len(text)
        sections.append((num, title.strip(), text[start:end]))
    steps: list[dict] = []
    for num, title, body in sections:
        step_problems: list[str] = []
        statuses = STATUS_RE.findall(body)
        if len(statuses) == 0:
            problems.append(f"ступень {num} без статуса — RED (лестница "
                            "обязана фиксировать proved/measured/absent)")
            continue
        if len(statuses) > 1:
            problems.append(f"ступень {num}: статусов {len(statuses)} > 1")
            continue
        status = statuses[0]
        if status not in ALLOWED_STATUSES:
            problems.append(f"ступень {num}: статус {status!r} не из "
                            "{proved, measured, absent}")
            continue
        commands = COMMAND_RE.findall(body)
        if len(commands) == 0:
            problems.append(f"ступень {num} без команды — статус без "
                            "команды нечестен")
            continue
        if len(commands) > 1:
            problems.append(f"ступень {num}: команд {len(commands)} > 1")
            continue
        command = commands[0].strip()
        keyword = STEP_TITLES[int(num) - 1]
        if keyword not in title:
            problems.append(f"ступень {num}: заголовок без ключевого слова "
                            f"{keyword!r} — лестница обязана следовать цепочке "
                            "норма-спека → policy.json → Rust-посредник → бинарник")
            continue
        steps.append({"num": num, "title": title, "status": status,
                      "command": command})
    return steps, problems


def ladder_command_problems(root: Path, steps: list[dict]) -> list[str]:
    """Контракт команд: proved/measured обязаны ссылаться на существующий
    файл репо; absent обязан честно содержать «нет прибора» + ссылку на
    задачу-план (№…)."""
    problems: list[str] = []
    for st in steps:
        command = st["command"]
        if st["status"] in ("proved", "measured"):
            paths = PATH_TOKEN_RE.findall(command)
            if not paths:
                problems.append(f"ступень {st['num']} ({st['status']}): "
                                f"команда {command!r} не ссылается на файл репо")
                continue
            if not any((root / p).exists() for p in paths):
                problems.append(f"ступень {st['num']} ({st['status']}): "
                                f"команда {command!r} ссылается на "
                                "несуществующие файлы — статус без прибора")
        else:  # absent
            if "нет прибора" not in command or "№" not in command:
                problems.append(f"ступень {st['num']} (absent): команда "
                                f"{command!r} обязана честно содержать "
                                "«нет прибора» и ссылку на задачу-план №")
    return problems


# ------------------------------------------------------ статика --check

def static_problems(root: Path) -> tuple[list[str], dict]:
    problems: list[str] = []
    info: dict = {}
    sim = root / SIM_REL
    if not sim.is_file():
        problems.append(f"нет {SIM_REL} — модель среза отсутствует (fail-closed)")
        return problems, info
    text = read_text(sim)
    for marker in SIM_MARKERS:
        if marker not in text:
            problems.append(f"Simulation.lean без маркера {marker!r} — "
                            "теорема среза отсутствует")
    if re.search(r"^\s*sorry\b|[:=]\s*sorry\b", text, flags=re.M):
        problems.append("Simulation.lean содержит sorry — доказательство "
                        "не завершено")
    if "namespace Simulation" not in text:
        problems.append("Simulation.lean без namespace Simulation")
    agg = root / AGGREGATE_REL
    if not agg.is_file():
        problems.append(f"нет {AGGREGATE_REL} (агрегат) — fail-closed")
    else:
        atext = read_text(agg)
        if not re.search(r"^import\s+Proofs\.Simulation\s*$", atext, flags=re.M):
            problems.append("агрегат Proofs.lean не импортирует "
                            "Proofs.Simulation — модуль не собирается "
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
    ladder = root / LADDER_REL
    if not ladder.is_file():
        problems.append(f"нет {LADDER_REL} — лестница среза отсутствует "
                        "(fail-closed)")
        return problems, info
    steps, ladder_problems = parse_ladder(read_text(ladder))
    problems.extend(ladder_problems)
    if steps:
        problems.extend(ladder_command_problems(root, steps))
        info["ladder_steps"] = len(steps)
        info["ladder_statuses"] = [st["status"] for st in steps]
    exf = root / EXAMPLES_REL
    if not exf.is_file():
        problems.append(f"нет {EXAMPLES_REL} — примеры среза отсутствуют")
        return problems, info
    try:
        examples = json.loads(read_text(exf))
    except json.JSONDecodeError as exc:
        problems.append(f"примеры не JSON: {exc} — fail-closed")
        return problems, info
    if examples.get("schema") != "refinement-examples/1":
        problems.append("схема примеров не refinement-examples/1 — fail-closed")
        return problems, info
    if not examples.get("examples"):
        problems.append("примеры пусты — детектору нечего проверять (fail-closed)")
        return problems, info
    info["examples"] = len(examples["examples"])
    # двойная реализация: implCell/specCell совпадают с Lean-литералами
    try:
        for lean_name, ex_name, side in (("implCell", "refuse-differ-one-field", "impl"),
                                         ("specCell", "refuse-differ-one-field", "spec")):
            lc = lean_cell(text, lean_name)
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
    print("# LEAN-RUST-EQUIVALENCE-R1: --check (статика + лестница + детектор)")
    print(f"пин тулчейна: {info.get('pin', '?')}")
    print(f"импортов в агрегате: {info.get('aggregate_imports', '?')} "
          f"(с Proofs.Simulation)")
    statuses = info.get("ladder_statuses", [])
    print(f"ступеней: {info.get('ladder_steps', '?')} "
          f"(статусы: {', '.join(statuses) if statuses else '?'})")
    print(f"примеров: {info.get('examples', '?')} (детектор fail-closed)")
    if problems:
        for p in problems:
            print(f"КРАСНЫЙ: {p}")
        print("итог: инварианты НАРУШЕНЫ")
        return RC_RED
    print("маркеры FS1-FS6 на месте; sorry нет; агрегат импортирует "
          "Proofs.Simulation; манифест packages: []; лестница: 4 ступени, "
          "у каждой статус + команда (absent честно «нет прибора»); "
          "implCell/specCell совпали с Lean-литералами поле-в-поле; "
          "детектор воспроизвёл все ожидания")
    print("итог: --check OK")
    return RC_OK


# ------------------------------------------------------ живой --runs

def _have(executable: str) -> bool:
    from shutil import which
    return which(executable) is not None


def cmd_runs(root: Path) -> int:
    problems, info = static_problems(root)
    lines = ["# LEAN-RUST-EQUIVALENCE-R1: --runs (живая сборка + ресурсная "
             "дисциплина блока М)", ""]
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
    # 3. lake build Proofs.Simulation под HOME=/root с пиком RSS
    with tempfile.TemporaryDirectory(prefix="refsim-time-") as td:
        timefile = Path(td) / "time.txt"
        env = dict(os.environ)
        env["HOME"] = "/root"
        try:
            proc = subprocess.run(
                ["/usr/bin/time", "-v", "-o", str(timefile),
                 "lake", "build", "Proofs.Simulation"],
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
    print(f"## lake build Proofs.Simulation: rc={build_rc}")
    for ln in build_out.splitlines():
        if "error" in ln.lower() or "Build completed" in ln:
            print(f"   {ln.strip()}")
    if build_rc != 0:
        print("итог: --runs КРАСНЫЙ (сборка)")
        return RC_RED
    if rss_mb is None:
        print(f"Вердикт: N/A, не зелёный (rc=2): пик RSS не прочитан")
        return RC_NA
    over = rss_mb > RSS_LIMIT_MB
    print(f"## Пик RSS: {rss_mb:.0f} МБ (порог {RSS_LIMIT_MB} МБ): "
          f"{'ПРЕВЫШЕН — план пересобирается, не продавливается' if over else 'ок'}")
    if over:
        print(f"Вердикт: ОТКАЗ (rc={RC_REFUSE}): пик RSS {rss_mb:.0f} МБ "
              f"> {RSS_LIMIT_MB} МБ")
        return RC_REFUSE
    # 4. #print axioms через scratch /tmp (репо не трогается)
    body = ("import Proofs.Simulation\n" + "\n".join(
        f"#print axioms {t}" for t in AXIOM_THEOREMS) + "\n")
    ok_ax = True
    with tempfile.TemporaryDirectory(prefix="refsim-ax-") as td:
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
    # 5. лестница и детектор уже зелёные статикой — финальный вердикт
    print(f"## Лестница: {info.get('ladder_steps', '?')} ступени "
          f"({', '.join(info.get('ladder_statuses', []))}); "
          f"детектор примеров: {info.get('examples', '?')} — OK (статикой выше)")
    print("итог: --runs OK (сборка + RSS + аксиомы + лестница + детектор)")
    return RC_OK


# ------------------------------------------------------ self-test

IMPL_CELL = {"states": ["i0", "i1", "i2"], "start": "i0",
             "edges": [{"src": "i0", "label": "read", "dst": "i1"},
                       {"src": "i1", "label": "audit", "dst": "i2"}]}
SPEC_CELL = {"states": ["s0", "s1", "s2"], "start": "s0",
             "edges": [{"src": "s0", "label": "read", "dst": "s1"},
                       {"src": "s1", "label": "write", "dst": "s2"}]}
IMPL_RENAME = {"states": ["x0", "x1", "x2"], "start": "x0",
               "edges": [{"src": "x0", "label": "read", "dst": "x1"},
                         {"src": "x1", "label": "audit", "dst": "x2"}]}
SPEC_RENAME = {"states": ["y0", "y1", "y2"], "start": "y0",
               "edges": [{"src": "y0", "label": "read", "dst": "y1"},
                         {"src": "y1", "label": "audit", "dst": "y2"}]}

GOOD_SIM = """import Proofs.Interchangeability
namespace Simulation
open Interchange (Cell Edge det step runTo Sim BisimTransfer ObsEquiv)
public def implCell : Cell where
  states := ["i0", "i1", "i2"]
  start := "i0"
  edges := [ { src := "i0", label := "read", dst := "i1" },
             { src := "i1", label := "audit", dst := "i2" } ]
public def specCell : Cell where
  states := ["s0", "s1", "s2"]
  start := "s0"
  edges := [ { src := "s0", label := "read", dst := "s1" },
             { src := "s1", label := "write", dst := "s2" } ]
public theorem fs1_sim_trace_incl : True := trivial
public theorem fs2_sim_trans : True := trivial
public theorem fs3_no_sim_of_trace_diff : True := trivial
public theorem fs4_negative : True := trivial
public theorem fs5_interchange_refinement : True := trivial
public theorem fs6_refine_after_interchange : True := trivial
end Simulation
"""

GOOD_LADDER = """# REFINEMENT (фикстура)

## Ступень 1: норма-спека → policy.json
- статус: absent
- команда: нет прибора (№79 ADEQUACY-R1 — todo, TASKS.md)

## Ступень 2: policy.json → Rust-посредник (core-rs)
- статус: measured
- команда: python3 bin/policy_diff.py --templates

## Ступень 3: Rust-посредник ↔ Lean-модель (мост Impl↔Spec)
- статус: proved
- команда: python3 bin/refinement_registry.py --runs

## Ступень 4: Rust-посредник → бинарник
- статус: measured
- команда: cargo build --release --manifest-path core-rs/Cargo.toml (CI-джоба)
"""

GOOD_EXAMPLES = {
    "schema": "refinement-examples/1",
    "examples": [
        {"name": "ok-witness-reindex",
         "impl": IMPL_RENAME, "spec": SPEC_RENAME,
         "witness": [["x0", "y0"], ["x1", "y1"], ["x2", "y2"]],
         "expect": {"verdict": "ok"}},
        {"name": "refuse-differ-one-field",
         "impl": IMPL_CELL, "spec": SPEC_CELL,
         "trace": ["read", "audit"],
         "expect": {"verdict": "refuse",
                    "reason_contains": "различающий observable"}},
    ],
}


def make_sandbox(root: Path, sim_body: str, aggregate_imports: bool = True,
                 ladder: str | None = None, examples: dict | None = None,
                 pin: str = "leanprover/lean4:v4.36.0-rc2",
                 default_targets: bool = True) -> None:
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    (root / "bin").mkdir(parents=True, exist_ok=True)
    (root / "core-rs").mkdir(parents=True, exist_ok=True)
    (root / "proofs" / "Proofs" / "Simulation.lean").write_text(
        sim_body, encoding="utf-8")
    agg = ("import Proofs.Policy\n" +
           ("import Proofs.Simulation\n" if aggregate_imports else ""))
    (root / AGGREGATE_REL).write_text(agg, encoding="utf-8")
    targets = DEFAULT_TARGETS if default_targets else 'defaultTargets = ["Other"]'
    (root / LAKEFILE_REL).write_text(
        'name = "proofs"\nversion = "0.1.0"\n' + targets +
        '\n\n[[lean_lib]]\nname = "Proofs"\n', encoding="utf-8")
    (root / MANIFEST_REL).write_text(
        '{"version": "1.3.0", "packages": [], "name": "proofs"}\n', encoding="utf-8")
    (root / TOOLCHAIN_REL).write_text(pin + "\n", encoding="utf-8")
    (root / LADDER_REL).write_text(
        ladder if ladder is not None else GOOD_LADDER, encoding="utf-8")
    (root / EXAMPLES_REL).write_text(
        json.dumps(examples if examples is not None else GOOD_EXAMPLES,
                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    # заглушки файлов, на которые ссылается лестница (команда-контракт)
    (root / "bin" / "policy_diff.py").write_text("# заглушка\n", encoding="utf-8")
    (root / "bin" / "refinement_registry.py").write_text("# заглушка\n", encoding="utf-8")
    (root / "core-rs" / "Cargo.toml").write_text("# заглушка\n", encoding="utf-8")


def invoke(args: list[str], root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(Path(__file__).resolve()), *args, str(root)],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)


def cmd_self_test() -> int:
    results: list[tuple[bool, str]] = []

    def case(ok: bool, name: str) -> None:
        results.append((bool(ok), name))

    # 1. свидетель симуляции: переименование состояний → ok
    v, d = detect_pair(IMPL_RENAME, SPEC_RENAME,
                      witness=[["x0", "y0"], ["x1", "y1"], ["x2", "y2"]])
    case(v == "ok", f"1 свидетель симуляции (переименование): ok (получил {v}, {d})")
    # 2. одно отличающееся observable-поле: трасса различает → отказ
    v, d = detect_pair(IMPL_CELL, SPEC_CELL, trace=["read", "audit"])
    case(v == "refuse" and "различающий observable" in d,
         f"2 различающий observable-шаг → отказ ({d})")
    # 3. недетерминированные рёбра → отказ ДО прогона
    nondet = {"states": ["x0", "x1", "x2"], "start": "x0",
              "edges": [{"src": "x0", "label": "go", "dst": "x1"},
                        {"src": "x0", "label": "go", "dst": "x2"}]}
    v, d = detect_pair(nondet, IMPL_CELL, witness=[["x0", "i0"]])
    case(v == "refuse" and "не детерминирована" in d,
         f"3 недет-ребро → отказ ({d})")
    # 4. битая ячейка: старт не в состояниях → отказ
    broken = {"states": ["x0", "x1"], "start": "x-nope",
              "edges": [{"src": "x0", "label": "go", "dst": "x1"}]}
    v, d = detect_pair(broken, IMPL_CELL, witness=[["x0", "i0"]])
    case(v == "refuse" and "битая ячейка" in d, f"4 битая ячейка → отказ ({d})")
    # 5. ghost-ветка: недостижимое состояние → отказ (детектор строже теоремы)
    ghost = {"states": ["x0", "x1", "x-ghost"], "start": "x0",
             "edges": [{"src": "x0", "label": "go", "dst": "x1"}]}
    v, d = detect_pair(ghost, IMPL_CELL, witness=[["x0", "i0"]])
    case(v == "refuse" and "недостижим" in d, f"5 ghost-ветка → отказ ({d})")
    # 6. свидетель не покрывает шаг → отказ (planted неполный свидетель)
    v, d = detect_pair(IMPL_RENAME, SPEC_RENAME,
                      witness=[["x0", "y0"], ["x1", "y1"]])
    case(v == "refuse" and "не покрывает шаг" in d,
         f"6 свидетель без пары целей → отказ ({d})")
    # 7. --check зелёный на песочнице (маркеры + импорт + лестница + примеры)
    with tempfile.TemporaryDirectory(prefix="lr-good-") as td:
        good = Path(td)
        make_sandbox(good, GOOD_SIM)
        p = invoke(["--check"], good)
        case(p.returncode == 0 and "итог: --check OK" in p.stdout,
             f"7 --check песочницы зелёный (rc={p.returncode})")
    # 8. --check красный: sorry в Simulation.lean
    with tempfile.TemporaryDirectory(prefix="lr-sorry-") as td:
        bad = Path(td)
        make_sandbox(bad, GOOD_SIM.replace(
            "fs1_sim_trace_incl : True := trivial",
            "fs1_sim_trace_incl : True := sorry"))
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "sorry" in p.stdout,
             "8 sorry в Simulation.lean → --check красный")
    # 9. --check красный: ступень без статуса (лестница RED — требование аудита)
    with tempfile.TemporaryDirectory(prefix="lr-nostatus-") as td:
        bad = Path(td)
        make_sandbox(bad, GOOD_SIM,
                     ladder=GOOD_LADDER.replace("- статус: measured\n",
                                                "- сводка: нет\n", 1))
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "без статуса" in p.stdout,
             "9 ступень без статуса → --check красный (лестница RED)")
    # 10. --check красный: planted ложное ожидание (различающее поле при ok)
    with tempfile.TemporaryDirectory(prefix="lr-planted-") as td:
        bad = Path(td)
        planted = json.loads(json.dumps(GOOD_EXAMPLES, ensure_ascii=False))
        planted["examples"].append({
            "name": "differ-expected-ok",
            "impl": IMPL_CELL, "spec": SPEC_CELL,
            "expect": {"verdict": "ok"}})
        make_sandbox(bad, GOOD_SIM, examples=planted)
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "не воспроизводит" in p.stdout,
             "10 planted ложное ожидание (без свидетеля при ожидании ok) → "
             "--check красный")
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
