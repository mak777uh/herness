"""noninterference — NONINTERFERENCE-R1 (№81, S, E-0164): нетранзитивная ненаблюдаемость через посредника.

Задача №81 TASKS.md (блок М планов 08.12, центральный тезис ячейки; волна 2,
рядом с №74 и №25): intransitive noninterference «только через посредника»
(Rushby 1992, SRI-CSL-92-2, подтверждено B19; Greve, Wilding, Vanfleet для
ядер разделения, подтверждено B19) на конечных трассах: Dom
(cellA/mediator/cellB), Allowed (прямые каналы между ячейками запрещены
объявлением), purge, теорема «наблюдение ячейки не зависит от скрытых
событий другой» + mediator_obligation_profile_only: аргумент необходимости
посредника зависит ТОЛЬКО от объявленного профиля (№80 KERNEL-PROFILE-R1,
lab/kernel_profile.json), не от конкретного Linux; негативный контроль:
прямое ребро cellA→cellB в объявлении — теорема ломается, witness-трасса
из одного события утечки — готовая проба-дефект.

Двойная реализация — суть среза: прибор зеркалит семантику
Noninterference.lean вычислимо (profAllows/purge/obsLabels поле-в-поле:
профиль — список пар доменов, purge — вычёркивание событий источника,
наблюдение — метки событий с целью наблюдателя) и сверяет примеры
lab/tools/noninterference-examples.json с Lean-литералами
mediatorProfile/directProfile/leakEvent. НО прибор НЕ доказательство:
NI1-NI6 доказаны в Lean; прибор — детектор данных, обязан отказывать
fail-closed (N/A ≠ PASS).

Контракт (fail-closed):
- --check [ROOT]: proofs/Proofs/Noninterference.lean существует, содержит
  маркеры (ni1_noninterference_purge, ni2_mediator_obligation_profile_only,
  ni3_no_direct_flow, ni4_negative, ni5_interchange_noninterference,
  ni6_view_invariance_purge) и НЕ содержит sorry; агрегат proofs/Proofs.lean
  импортирует Proofs.Noninterference; lakefile defaultTargets ["Proofs"];
  lake-manifest packages: []; пин lean-toolchain точный; примеры валидны
  по схеме, литералы mediatorProfile/directProfile/leakEvent совпадают с
  примерами поле-в-поле; детектор воспроизводит все ожидания примеров
  (ok → ненаблюдаемость держится; refuse → отказ с маркером причины).
  Exit 0/1.
- --runs [ROOT]: --check + ресурсная дисциплина блока М: bin/resource_guard.py
  --check (rc=3 → отказ, тяжёлый лейн не запускается; rc=2 → N/A, не
  зелёный); lake build Proofs.Noninterference под HOME=/root с
  /usr/bin/time -v, пик RSS ≤ 900 МБ (превышение → rc=3, план
  пересобирается, не продавливается); #print axioms через scratch /tmp +
  lake env lean — только propext/Classical.choice/Quot.sound.
  Exit 0/1/2/3.
- --self-test: 10 кейсов на песочнице (детектор + статика), БЕЗ fake lake:
  живая сборка проверяется батарей среза (--runs) и CI-джобой lean (агрегат
  собирает Proofs.Noninterference автоматически через импорт). Exit 0/1.

Детектор detect_trace(profile, trace, hidden, observed), порядок проверок
(каждая раньше следующей — fail-closed):
(1) валидность события (домен источника и цели из {cellA, mediator, cellB},
    метка непуста) → «битое событие»; валидность профиля и доменов
    наблюдения → «битый профиль»/«битый домен»;
(2) профиль разрешает прямое влияние hidden→observed → «профиль разрешает
    прямое влияние: ненаблюдаемость не заявляется» (покрывает и прямой
    канал в объявлении, и претензию ненаблюдаемости относительно
    посредника — легитимное влияние посредника не скрывается);
(3) событие вне профиля → «событие вне профиля» (трасса обязана уважать
    объявление);
(4) вычислительная проверка NI: obsLabels(observed, trace) должен
    совпадать с obsLabels(observed, purge(hidden, trace)), иначе «скрытое
    событие достигает наблюдателя» — защита в глубину: при корректном
    порядке проверок (2)-(3) недостижима (детектор строже теоремы),
    документируется честно; в self-test достигается юнит-вызовом
    внутренней функции;
(5) ok.

Границы: прибор судит МОДЕЛЬ и ДАННЫЕ, не соответствие Rust-кода модели;
связь объявленного профиля ядра (№80) с профилем каналов — доктринальная,
не побайтовая; слабая ненаблюдаемость (τ-переходы), бесконечные трассы,
вероятностные и тайминговые каналы, композитные сети — вне среза; что
злоумышленник МОЖЕТ — №54 THREAT-MODEL (срезы НЕ сливаются, здесь — что
НЕ может течь); systemd-run MemoryMax вне прибора (прибор измеряет RSS
фактического запуска).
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
NONINT_REL = "proofs/Proofs/Noninterference.lean"
AGGREGATE_REL = "proofs/Proofs.lean"
LAKEFILE_REL = "proofs/lakefile.toml"
MANIFEST_REL = "proofs/lake-manifest.json"
TOOLCHAIN_REL = "proofs/lean-toolchain"
EXAMPLES_REL = "lab/tools/noninterference-examples.json"
GUARD_REL = "bin/resource_guard.py"

DEFAULT_TARGETS = 'defaultTargets = ["Proofs"]'
TOOLCHAIN_RE = re.compile(r"^leanprover/lean4:v\d+\.\d+\.\d+(-rc\d+)?$")
NONINT_MARKERS = (
    "ni1_noninterference_purge",
    "ni2_mediator_obligation_profile_only",
    "ni3_no_direct_flow",
    "ni4_negative",
    "ni5_interchange_noninterference",
    "ni6_view_invariance_purge",
)
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
AXIOM_THEOREMS = (
    "Noninterference.ni1_noninterference_purge",
    "Noninterference.ni2_mediator_obligation_profile_only",
    "Noninterference.ni3_no_direct_flow",
    "Noninterference.ni4_negative",
    "Noninterference.ni5_interchange_noninterference",
    "Noninterference.ni6_view_invariance_purge",
)
RSS_LIMIT_MB = 900
LAKE_TIMEOUT = 900

RC_OK = 0
RC_RED = 1
RC_NA = 2
RC_REFUSE = 3

DOMS = ("cellA", "mediator", "cellB")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")


# ---------------------------------------------------------------- детектор

def profile_problem(profile) -> str:
    """Валидность профиля: '' = ок; иначе причина (fail-closed)."""
    if not isinstance(profile, list) or not profile:
        return "профиль не список пар или пуст"
    for pair in profile:
        if (not isinstance(pair, (list, tuple)) or len(pair) != 2
                or pair[0] not in DOMS or pair[1] not in DOMS):
            return f"битая пара профиля: {pair!r}"
    return ""


def event_problem(e) -> str:
    """Валидность события: домены из модели, метка непуста (fail-closed)."""
    if not isinstance(e, dict):
        return f"событие не объект: {e!r}"
    if e.get("src") not in DOMS:
        return f"битое событие: неизвестный домен источника {e.get('src')!r}"
    if e.get("dst") not in DOMS:
        return f"битое событие: неизвестный домен цели {e.get('dst')!r}"
    if not e.get("label"):
        return "битое событие: пустая метка"
    return ""


def dom_problem(d, role: str) -> str:
    if d not in DOMS:
        return f"битый домен {role}={d!r}"
    return ""


def prof_allows(profile, a: str, b: str) -> bool:
    """Зеркалит Lean profAllows: пара разрешена объявлением."""
    for x, y in profile:
        if x == a and y == b:
            return True
    return False


def purge(hidden: str, trace: list) -> list:
    """Зеркалит Lean purge: вычёркивание событий источника hidden."""
    return [e for e in trace if e["src"] != hidden]


def obs_labels(observed: str, trace: list) -> list:
    """Зеркалит Lean obsLabels: метки событий с целью observed."""
    return [e["label"] for e in trace if e["dst"] == observed]


def ni_violation_detail(trace: list, hidden: str, observed: str) -> str:
    """Вычислительная проверка NI (защита в глубину, шаг 4): '' = цела;
    иначе маркер «скрытое событие достигает наблюдателя». При
    корректном порядке проверок (2)-(3) недостижима — детектор строже
    теоремы; в self-test достигается прямым вызовом."""
    before = obs_labels(observed, trace)
    after = obs_labels(observed, purge(hidden, trace))
    if before != after:
        return (f"скрытое событие достигает наблюдателя: purge {hidden} "
                f"меняет наблюдение {observed}: {before!r} → {after!r}")
    return ""


def detect_trace(profile, trace, hidden: str, observed: str) -> tuple[str, str]:
    """Детектор трассы: ok ⇔ наблюдение observed не зависит от скрытых
    событий hidden при уважении профиля; refuse fail-closed с маркером
    причины. Порядок проверок — контракт (см. докстринг модуля)."""
    # (1) валидность профиля, доменов, событий
    bad = profile_problem(profile)
    if bad:
        return ("refuse", f"битый профиль: {bad}")
    bad = dom_problem(hidden, "hidden")
    if bad:
        return ("refuse", bad)
    bad = dom_problem(observed, "observed")
    if bad:
        return ("refuse", bad)
    if not isinstance(trace, list):
        return ("refuse", f"трасса не список: {trace!r}")
    for e in trace:
        bad = event_problem(e)
        if bad:
            return ("refuse", bad)
    # (2) прямое влияние в профиле: ненаблюдаемость не заявляется
    if prof_allows(profile, hidden, observed):
        return ("refuse", f"профиль разрешает прямое влияние "
                          f"({hidden}→{observed}): ненаблюдаемость "
                          f"не заявляется")
    # (3) трасса обязана уважать объявление
    for e in trace:
        if not prof_allows(profile, e["src"], e["dst"]):
            return ("refuse", f"событие вне профиля: "
                              f"({e['src']}→{e['dst']}, метка "
                              f"{e['label']!r}) не разрешено объявлением")
    # (4) защита в глубину: вычислительная ненаблюдаемость
    hit = ni_violation_detail(trace, hidden, observed)
    if hit:
        return ("refuse", hit)
    # (5) ok
    return ("ok", "")


def run_example(ex: dict) -> tuple[bool, str]:
    """Детектор на примере против ожидания. Возвращает (совпало, описание)."""
    verdict, detail = detect_trace(ex["profile"], ex["trace"],
                                   ex["hidden"], ex["observed"])
    expect = ex["expect"]
    if expect["verdict"] == "refuse":
        marker = expect.get("reason_contains", "")
        if verdict != "refuse":
            return (False, f"{ex['name']}: детектор обязан отказать, "
                           f"а дал ok")
        if marker not in detail:
            return (False, f"{ex['name']}: отказ без маркера {marker!r}: "
                            f"{detail}")
        return (True, f"{ex['name']}: отказ ПРИНЯТ ({detail})")
    if verdict != "ok":
        return (False, f"{ex['name']}: детектор отказал на примере с "
                       f"ожиданием ok: {detail}")
    return (True, f"{ex['name']}: ненаблюдаемость держится "
                  f"(наблюдение не зависит от скрытых)")


# --------------------------------------- Lean-литералы против примеров

PAIR_RE = re.compile(r"\(\s*Dom\.(cellA|mediator|cellB)\s*,\s*"
                     r"Dom\.(cellA|mediator|cellB)\s*\)")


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


def _def_section(text: str, name: str) -> int:
    m = re.search(rf"public def {re.escape(name)} : List \(Dom × Dom\) :=",
                  text)
    if not m:
        raise ValueError(f"в Noninterference.lean нет public def {name} : "
                          f"List (Dom × Dom)")
    return m.end()


def lean_pairs(text: str, name: str, require_append: bool = False) -> list:
    """Список пар профиля из Lean-литералов (fail-closed на любом дефекте).

    directProfile := mediatorProfile ++ [(Dom.cellA, Dom.cellB)] —
    пары прямого добавления разбираются из скобочного литерала,
    require_append требует явного mediatorProfile ++ (объявление
    расширения, не переписывание).
    """
    pos = _def_section(text, name)
    brace = text.find("[", pos)
    if brace == -1:
        raise ValueError(f"литералы {name}: список пар не найден "
                          f"(fail-closed)")
    if require_append and "mediatorProfile ++" not in text[pos:brace]:
        raise ValueError(f"литералы {name}: нет объявления расширения "
                          f"mediatorProfile ++ (fail-closed)")
    body, _ = _balanced(text, brace)
    pairs = [[a, b] for a, b in PAIR_RE.findall(body)]
    if not pairs:
        raise ValueError(f"литералы {name}: пары не разбираются "
                         f"(fail-closed)")
    return pairs


def lean_mediator_profile(text: str) -> list:
    return lean_pairs(text, "mediatorProfile")


def lean_direct_profile(text: str) -> list:
    """Полный профиль негативного контроля: объявление + прямое ребро."""
    return lean_mediator_profile(text) + lean_pairs(text, "directProfile",
                                                   require_append=True)


def lean_leak_event(text: str) -> dict:
    """Событие утечки из Lean-литералов (fail-closed)."""
    m = re.search(r"public def leakEvent : Ev where", text)
    if not m:
        raise ValueError("в Noninterference.lean нет public def leakEvent : "
                        "Ev where")
    section = text[m.end():m.end() + 400]
    ms = re.search(r"src\s*:=\s*Dom\.(cellA|mediator|cellB)", section)
    ml = re.search(r'label\s*:=\s*"([^"]+)"', section)
    md = re.search(r"dst\s*:=\s*Dom\.(cellA|mediator|cellB)", section)
    if not (ms and ml and md):
        raise ValueError("литералы leakEvent: src/label/dst не найдены "
                          "(fail-closed)")
    return {"src": ms.group(1), "label": ml.group(1), "dst": md.group(1)}


def example_by_name(examples: dict, name: str) -> dict:
    for ex in examples["examples"]:
        if ex["name"] == name:
            return ex
    raise ValueError(f"в примерах нет {name}")


# ------------------------------------------------------ статика --check

def static_problems(root: Path) -> tuple[list[str], dict]:
    problems: list[str] = []
    info: dict = {}
    nil = root / NONINT_REL
    if not nil.is_file():
        problems.append(f"нет {NONINT_REL} — модель среза отсутствует "
                        "(fail-closed)")
        return problems, info
    text = read_text(nil)
    for marker in NONINT_MARKERS:
        if marker not in text:
            problems.append(f"Noninterference.lean без маркера {marker!r} — "
                            "теорема среза отсутствует")
    if re.search(r"^\s*sorry\b|[:=]\s*sorry\b", text, flags=re.M):
        problems.append("Noninterference.lean содержит sorry — "
                        "доказательство не завершено")
    if "namespace Noninterference" not in text:
        problems.append("Noninterference.lean без namespace Noninterference")
    agg = root / AGGREGATE_REL
    if not agg.is_file():
        problems.append(f"нет {AGGREGATE_REL} (агрегат) — fail-closed")
    else:
        atext = read_text(agg)
        if not re.search(r"^import\s+Proofs\.Noninterference\s*$", atext,
                         flags=re.M):
            problems.append("агрегат Proofs.lean не импортирует "
                            "Proofs.Noninterference — модуль не собирается "
                            "в CI (check_lean_imports: сирота)")
        info["aggregate_imports"] = len(re.findall(r"^import\s+\S+", atext,
                                                   flags=re.M))
    lakefile = root / LAKEFILE_REL
    if not lakefile.is_file():
        problems.append(f"нет {LAKEFILE_REL} — fail-closed")
    elif DEFAULT_TARGETS not in read_text(lakefile):
        problems.append(f"lakefile без {DEFAULT_TARGETS!r} — агрегат обязан "
                        "быть целью")
    manifest = root / MANIFEST_REL
    if not manifest.is_file():
        problems.append(f"нет {MANIFEST_REL} — fail-closed")
    else:
        try:
            packs = json.loads(read_text(manifest)).get("packages",
                                                        ["MISSING"])
        except json.JSONDecodeError as exc:
            packs = [f"BROKEN: {exc}"]
        if packs != []:
            problems.append(f"lake-manifest packages != [] (инвариант "
                            f"среза): {packs}")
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
    if examples.get("schema") != "noninterference-examples/1":
        problems.append("схема примеров не noninterference-examples/1 — "
                        "fail-closed")
        return problems, info
    if not examples.get("examples"):
        problems.append("примеры пусты — детектору нечего проверять "
                        "(fail-closed)")
        return problems, info
    info["examples"] = len(examples["examples"])
    # двойная реализация: Lean-литералы совпадают с примерами поле-в-поле
    try:
        med = lean_mediator_profile(text)
        direct = lean_direct_profile(text)
        leak = lean_leak_event(text)
        chain = example_by_name(examples, "ok-mediated-chain")
        if chain["profile"] != med:
            problems.append(f"mediatorProfile разошлась с примером "
                            f"ok-mediated-chain: {chain['profile']} ≠ {med}")
        dc = example_by_name(examples, "refuse-direct-channel")
        if dc["profile"] != direct:
            problems.append(f"directProfile разошлась с примером "
                            f"refuse-direct-channel: {dc['profile']} ≠ "
                            f"{direct}")
        if dc["trace"] != [leak]:
            problems.append(f"трасса refuse-direct-channel разошлась с "
                            f"литералом leakEvent: {dc['trace']} ≠ [{leak}]")
        if dc["hidden"] != leak["src"] or dc["observed"] != leak["dst"]:
            problems.append("пример refuse-direct-channel не согласован с "
                            "leakEvent (hidden/observed против src/dst)")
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
    print("# NONINTERFERENCE-R1: --check (статические инварианты + "
          "детектор примеров)")
    print(f"пин тулчейна: {info.get('pin', '?')}")
    print(f"импортов в агрегате: {info.get('aggregate_imports', '?')} "
          f"(с Proofs.Noninterference)")
    print(f"примеров: {info.get('examples', '?')} (детектор fail-closed)")
    if problems:
        for p in problems:
            print(f"КРАСНЫЙ: {p}")
        print("итог: инварианты НАРУШЕНЫ")
        return RC_RED
    print("маркеры NI1/NI2/NI3/NI4/NI5/NI6 на месте; sorry нет; агрегат "
          "импортирует Proofs.Noninterference; манифест packages: []; "
          "mediatorProfile/directProfile/leakEvent совпали с Lean-"
          "литералами поле-в-поле; детектор воспроизвёл все ожидания")
    print("итог: --check OK")
    return RC_OK


# ------------------------------------------------------ живой --runs

def _have(executable: str) -> bool:
    from shutil import which
    return which(executable) is not None


def cmd_runs(root: Path) -> int:
    problems, info = static_problems(root)
    lines = ["# NONINTERFERENCE-R1: --runs (живая сборка + ресурсная "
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
        print("Вердикт: ОТКАЗ (rc=3): тяжёлый лейн не запускается — "
              "ресурсный гейт")
        return RC_REFUSE
    if g.returncode != 0:
        print(f"Вердикт: N/A, не зелёный (rc={RC_NA}): resource_guard "
              f"rc={g.returncode}")
        return RC_NA
    # 2. исполнители живы? (host-only: WSL; в CI ubuntu-latest lake ставит
    #    джоба lean)
    if not _have("lake"):
        print(f"Вердикт: N/A, не зелёный (rc={RC_NA}): нет lake на PATH "
              "(host-only исполнитель WSL; CI собирает агрегат джобой lean)")
        return RC_NA
    if not Path("/usr/bin/time").exists():
        print(f"Вердикт: N/A, не зелёный (rc={RC_NA}): нет /usr/bin/time — "
              "пик RSS не измерить (дисциплина блока М: не PASS без "
              "измерения)")
        return RC_NA
    # 3. lake build Proofs.Noninterference под HOME=/root с пиком RSS
    with tempfile.TemporaryDirectory(prefix="nonint-time-") as td:
        timefile = Path(td) / "time.txt"
        env = dict(os.environ)
        env["HOME"] = "/root"
        try:
            proc = subprocess.run(
                ["/usr/bin/time", "-v", "-o", str(timefile),
                 "lake", "build", "Proofs.Noninterference"],
                cwd=str(proofs), capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=LAKE_TIMEOUT,
                env=env)
        except subprocess.TimeoutExpired:
            print(f"Вердикт: КРАСНЫЙ (rc={RC_RED}): таймаут lake "
                  f"{LAKE_TIMEOUT}s")
            return RC_RED
        build_rc, build_out = proc.returncode, (proc.stdout or "") + \
            (proc.stderr or "")
        rss_mb = None
        m = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)",
                      read_text(timefile) if timefile.exists() else "")
        if m:
            rss_mb = int(m.group(1)) / 1024
    print(f"## lake build Proofs.Noninterference: rc={build_rc}")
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
    body = ("import Proofs.Noninterference\n" + "\n".join(
        f"#print axioms {t}" for t in AXIOM_THEOREMS) + "\n")
    ok_ax = True
    with tempfile.TemporaryDirectory(prefix="nonint-ax-") as td:
        scratch = Path(td) / "Axioms.lean"
        scratch.write_text(body, encoding="utf-8")
        env = dict(os.environ)
        env["HOME"] = "/root"
        try:
            proc = subprocess.run(["lake", "env", "lean", str(scratch)],
                                  cwd=str(proofs), capture_output=True,
                                  text=True, encoding="utf-8",
                                  errors="replace", timeout=600, env=env)
        except subprocess.TimeoutExpired:
            print("Вердикт: N/A, не зелёный (rc=2): таймаут axioms-скретча")
            return RC_NA
        if proc.returncode != 0:
            print(f"## Аксиомы: скретч НЕ прошёл (rc={proc.returncode})")
            print((proc.stdout or "") + (proc.stderr or ""))
            return RC_RED
        ax_out = (proc.stdout or "") + (proc.stderr or "")
    print("## Аксиомы теорем среза (допустимо только "
          "propext/Classical.choice/Quot.sound)")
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
    print(f"## Детектор примеров: {info.get('examples', '?')} — OK "
          "(статикой выше)")
    print("итог: --runs OK (сборка + RSS + аксиомы + детектор)")
    return RC_OK


# ------------------------------------------------------ self-test

def make_sandbox(root: Path, nil_body: str,
                 aggregate_imports: bool = True,
                 examples: dict | None = None,
                 pin: str = "leanprover/lean4:v4.36.0-rc2",
                 default_targets: bool = True) -> None:
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    (root / "proofs" / "Proofs" / "Noninterference.lean").write_text(
        nil_body, encoding="utf-8")
    agg = ("import Proofs.Policy\n" +
           ("import Proofs.Noninterference\n" if aggregate_imports else ""))
    (root / AGGREGATE_REL).write_text(agg, encoding="utf-8")
    targets = DEFAULT_TARGETS if default_targets else \
        'defaultTargets = ["Other"]'
    (root / LAKEFILE_REL).write_text(
        'name = "proofs"\nversion = "0.1.0"\n' + targets +
        '\n\n[[lean_lib]]\nname = "Proofs"\n', encoding="utf-8")
    (root / MANIFEST_REL).write_text(
        '{"version": "1.3.0", "packages": [], "name": "proofs"}\n',
        encoding="utf-8")
    (root / TOOLCHAIN_REL).write_text(pin + "\n", encoding="utf-8")
    (root / EXAMPLES_REL).write_text(
        json.dumps(examples if examples is not None else GOOD_EXAMPLES,
                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


MEDIATOR_PROFILE = [["cellA", "cellA"], ["cellA", "mediator"],
                    ["mediator", "cellA"], ["mediator", "mediator"],
                    ["mediator", "cellB"], ["cellB", "mediator"],
                    ["cellB", "cellB"]]
DIRECT_PROFILE = MEDIATOR_PROFILE + [["cellA", "cellB"]]
LEAK_EVENT = {"src": "cellA", "label": "leak", "dst": "cellB"}

GOOD_NIL = """import Proofs.Interchangeability
namespace Noninterference
public inductive Dom where
  | cellA : Dom
  | mediator : Dom
  | cellB : Dom
public structure Ev where
  src : Dom
  label : String
  dst : Dom
public def mediatorProfile : List (Dom × Dom) :=
  [(Dom.cellA, Dom.cellA), (Dom.cellA, Dom.mediator),
   (Dom.mediator, Dom.cellA), (Dom.mediator, Dom.mediator),
   (Dom.mediator, Dom.cellB), (Dom.cellB, Dom.mediator),
   (Dom.cellB, Dom.cellB)]
public def directProfile : List (Dom × Dom) :=
  mediatorProfile ++ [(Dom.cellA, Dom.cellB)]
public def leakEvent : Ev where
  src := Dom.cellA
  label := "leak"
  dst := Dom.cellB
public theorem ni1_noninterference_purge : True := trivial
public theorem ni2_mediator_obligation_profile_only : True := trivial
public theorem ni3_no_direct_flow : True := trivial
public theorem ni4_negative : True := trivial
public theorem ni5_interchange_noninterference : True := trivial
public theorem ni6_view_invariance_purge : True := trivial
end Noninterference
"""

GOOD_EXAMPLES = {
    "schema": "noninterference-examples/1",
    "examples": [
        {"name": "ok-mediated-chain",
         "profile": MEDIATOR_PROFILE,
         "trace": [{"src": "cellA", "label": "req", "dst": "mediator"},
                   {"src": "cellB", "label": "note", "dst": "mediator"},
                   {"src": "mediator", "label": "resp", "dst": "cellA"},
                   {"src": "mediator", "label": "fwd", "dst": "cellB"}],
         "hidden": "cellB", "observed": "cellA",
         "expect": {"verdict": "ok"}},
        {"name": "refuse-direct-channel",
         "profile": DIRECT_PROFILE,
         "trace": [LEAK_EVENT],
         "hidden": "cellA", "observed": "cellB",
         "expect": {"verdict": "refuse",
                    "reason_contains": "разрешает прямое влияние"}},
    ],
}


def invoke(args: list[str], root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(Path(__file__).resolve()),
                           *args, str(root)],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)


def cmd_self_test() -> int:
    results: list[tuple[bool, str]] = []

    def case(ok: bool, name: str) -> None:
        results.append((bool(ok), name))

    # 1. цепочка через посредника → ok: наблюдение cellA не зависит от
    #    скрытых событий cellB
    v, d = detect_trace(MEDIATOR_PROFILE, GOOD_EXAMPLES["examples"][0]
                        ["trace"], "cellB", "cellA")
    case(v == "ok", f"1 цепочка через посредника: ok (получил {v}, {d})")
    # 2. прямой канал в объявлении → отказ «разрешает прямое влияние»
    v, d = detect_trace(DIRECT_PROFILE, [LEAK_EVENT], "cellA", "cellB")
    case(v == "refuse" and "разрешает прямое влияние" in d,
         f"2 прямой канал → отказ ({d})")
    # 3. событие вне профиля → отказ «вне профиля»
    v, d = detect_trace(MEDIATOR_PROFILE,
                        [{"src": "cellA", "label": "req", "dst": "mediator"},
                         {"src": "cellA", "label": "x", "dst": "cellB"}],
                        "cellB", "cellA")
    case(v == "refuse" and "вне профиля" in d,
         f"3 событие вне профиля → отказ ({d})")
    # 4. битое событие (пустая метка) → отказ «битое событие»
    v, d = detect_trace(MEDIATOR_PROFILE,
                        [{"src": "cellA", "label": "", "dst": "mediator"}],
                        "cellB", "cellA")
    case(v == "refuse" and "битое событие" in d,
         f"4 битое событие → отказ ({d})")
    # 5. легитимное влияние посредника (hidden=mediator, observed=cellA)
    #    → отказ «разрешает прямое влияние»: посредник не скрывается
    v, d = detect_trace(MEDIATOR_PROFILE,
                        [{"src": "mediator", "label": "ctrl",
                          "dst": "cellA"}],
                        "mediator", "cellA")
    case(v == "refuse" and "разрешает прямое влияние" in d,
         f"5 влияние посредника → отказ ({d})")
    # 6. вычислительная NI-проверка (шаг 4, защита в глубину):
    #    через detect_trace недостижима (шаги 2-3 отказывают раньше) —
    #    прямой юнит-вызов внутренней функции на прямице-утечке
    leak_ba = [{"src": "cellB", "label": "leak", "dst": "cellA"}]
    hit = ni_violation_detail(leak_ba, "cellB", "cellA")
    case(hit != "" and "скрытое событие достигает наблюдателя" in hit,
         f"6 NI-проверка в глубину ловит утечку (юнит-вызов: {hit})")
    # 7. --check зелёный на песочнице (маркеры + импорт + примеры +
    #    Lean-литералы)
    with tempfile.TemporaryDirectory(prefix="nonint-good-") as td:
        good = Path(td)
        make_sandbox(good, GOOD_NIL)
        p = invoke(["--check"], good)
        case(p.returncode == 0 and "итог: --check OK" in p.stdout,
             f"7 --check песочницы зелёный (rc={p.returncode})")
    # 8. --check красный: sorry в Noninterference.lean
    with tempfile.TemporaryDirectory(prefix="nonint-sorry-") as td:
        bad = Path(td)
        make_sandbox(bad, GOOD_NIL.replace(
            "ni1_noninterference_purge : True := trivial",
            "ni1_noninterference_purge : True := sorry"))
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "sorry" in p.stdout,
             "8 sorry в Noninterference.lean → --check красный")
    # 9. --check красный: агрегат без импорта Proofs.Noninterference
    with tempfile.TemporaryDirectory(prefix="nonint-noimp-") as td:
        bad = Path(td)
        make_sandbox(bad, GOOD_NIL, aggregate_imports=False)
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "не импортирует" in p.stdout,
             "9 агрегат без import Proofs.Noninterference → --check "
             "красный (сирота)")
    # 10. --check красный: planted ложное ожидание (прямой канал при
    #     ожидании ok)
    with tempfile.TemporaryDirectory(prefix="nonint-planted-") as td:
        bad = Path(td)
        planted = json.loads(json.dumps(GOOD_EXAMPLES,
                                        ensure_ascii=False))
        planted["examples"] = [
            {"name": "direct-ok-expected",
             "profile": DIRECT_PROFILE,
             "trace": [LEAK_EVENT],
             "hidden": "cellA", "observed": "cellB",
             "expect": {"verdict": "ok"}}]
        make_sandbox(bad, GOOD_NIL, examples=planted)
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "не воспроизводит" in p.stdout,
             "10 planted ложное ожидание (прямой канал при ожидании "
             "ok) → --check красный")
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
