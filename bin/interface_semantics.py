"""interface_semantics — INTERFACE-SEMANTICS-R1 (№77, S, E-0165): семантики
совместимости интерфейсов над PartBridge/Refuse.

Задача №77 TASKS.md (блок М планов 08.12, T1 планов как уточнение,
волна 2, последний срез волны): пессимистическая (совместимость в
ЛЮБОЙ среде) и оптимистическая (СУЩЕСТВУЕТ полезная среда) семантики
совместимости интерфейсов (interface automata, de Alfaro и Henzinger
2001, подтверждено B19; Benveniste et al., Contracts for System
Design, подтверждено B19) поверх СУЩЕСТВУЮЩИХ PartBridge и Refuse
(НЕ с нуля: REFUSE-R1 закрыт E-0149, PartBridge.Bridge и
no_bridge_of_incompatible в дереве, негативы инвертируются в CI).
Выбор семантики объявлен явно: ПЕССИМИСТИЧЕСКАЯ (IS1/IS5);
оптимистическая — отдельная теорема (IS2); в статической модели
пулов они совпадают — причина абсолютна (IS6). Портовые контракты
(A,G): A части = обязанности, G = запреты, совместимость = уважение
гарантий к предположениям другой (IS3); consistency ≠ compatibility
обе стороны (IS4, decide).

Двойная реализация — суть среза: прибор зеркалит семантику
InterfaceSemantics.lean вычислительно (activeIn/hasDeny/compatCheck
поле-в-поле: среда — список правил, активность — среда не запрещает
цель, совместимость — нет пары обязанность/запрет на общей цели) и
сверяет примеры lab/tools/interface-semantics-examples.json с
Lean-литералами sepGreedyPool/sepHumanPool/sepSelfClashPool. НО
прибор НЕ доказательство: IS1-IS6 доказаны в Lean; прибор — детектор
данных, обязан отказывать fail-closed (N/A ≠ PASS).

Контракт (fail-closed):
- --check [ROOT]: proofs/Proofs/InterfaceSemantics.lean существует,
  содержит маркеры (is1_pessim_compat_char, is2_optimistic_useful_char,
  is3_ag_compat_char, is4_consistency_separation, is5_bridge_any_env,
  is6_reason_absoluteness) и НЕ содержит sorry; агрегат proofs/Proofs.lean
  импортирует Proofs.InterfaceSemantics; lakefile defaultTargets
  ["Proofs"]; lake-manifest packages: []; пин lean-toolchain точный;
  примеры валидны по схеме, литералы sepGreedyPool/sepHumanPool/
  sepSelfClashPool совпадают с примерами поле-в-поле; детектор
  воспроизводит все ожидания примеров. Exit 0/1.
- --runs [ROOT]: --check + ресурсная дисциплина блока М:
  bin/resource_guard.py --check (rc=3 → отказ, тяжёлый лейн не
  запускается; rc=2 → N/A, не зелёный); lake build
  Proofs.InterfaceSemantics под HOME=/root с /usr/bin/time -v, пик
  RSS ≤ 900 МБ (превышение → rc=3, план пересобирается, не
  продавливается); #print axioms через scratch /tmp + lake env lean
  — только propext/Classical.choice/Quot.sound. Exit 0/1/2/3.
- --self-test: 10 кейсов на песочнице (детектор + статика), БЕЗ fake
  lake: живая сборка проверяется батарей среза (--runs) и CI-джобой
  lean (агрегат собирает Proofs.InterfaceSemantics автоматически
  через импорт). Exit 0/1.

Детектор detect_semantics(pa, pb, env), порядок проверок (каждая
раньше следующей — fail-closed):
(1) валидность правил частей и среды (поля непусты, эффект из
    allow/deny/duty) → «битое правило»;
(2) самонепротиворечивость каждой части (consistency) → «часть
    самопротиворечива (consistency)» — детектор строже теоремы IS4
    (теорема лишь разделяет понятия, детектор отказывает
    нецелостной части целиком), документируется честно;
(3) нет конфликта обязанность/запрет между частями → ok
    «совместимы в обеих семантиках» (совпадение семантик — свойство
    статической модели, IS2/IS6);
(4) конфликт → refuse «несовместимы (обе семантики)» с направлением
    A/G («гарантии части X не уважают предположения части Y») и
    абсолютностью причины (IS6); среда, запрещающая цель конфликта,
    → «вступает в конфликт с носителем обязанности — полезной не
    бывает», иначе «цель конфликта исполнима в этой среде — конфликт
    исполнен».

Границы: прибор судит МОДЕЛЬ и ДАННЫЕ; расхождение пессимистической
и оптимистической семантик — свойство поведенческих моделей
(состояния, трассы), вне среза — отложенный лейн, не заявляется;
compositional/shared refinement, вероятностные интерфейсы — вне;
прибор не выводит теоремы и не заменяет Lean.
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
ISEM_REL = "proofs/Proofs/InterfaceSemantics.lean"
AGGREGATE_REL = "proofs/Proofs.lean"
LAKEFILE_REL = "proofs/lakefile.toml"
MANIFEST_REL = "proofs/lake-manifest.json"
TOOLCHAIN_REL = "proofs/lean-toolchain"
EXAMPLES_REL = "lab/tools/interface-semantics-examples.json"
GUARD_REL = "bin/resource_guard.py"

DEFAULT_TARGETS = 'defaultTargets = ["Proofs"]'
TOOLCHAIN_RE = re.compile(r"^leanprover/lean4:v\d+\.\d+\.\d+(-rc\d+)?$")
ISEM_MARKERS = (
    "is1_pessim_compat_char",
    "is2_optimistic_useful_char",
    "is3_ag_compat_char",
    "is4_consistency_separation",
    "is5_bridge_any_env",
    "is6_reason_absoluteness",
)
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
AXIOM_THEOREMS = (
    "InterfaceSemantics.is1_pessim_compat_char",
    "InterfaceSemantics.is2_optimistic_useful_char",
    "InterfaceSemantics.is3_ag_compat_char",
    "InterfaceSemantics.is4_consistency_separation",
    "InterfaceSemantics.is5_bridge_any_env",
    "InterfaceSemantics.is6_reason_absoluteness",
)
RSS_LIMIT_MB = 900
LAKE_TIMEOUT = 900

RC_OK = 0
RC_RED = 1
RC_NA = 2
RC_REFUSE = 3

EFFECTS = ("allow", "deny", "duty")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")


# ---------------------------------------------------------------- детектор

def rule_problem(r) -> str:
    """Валидность правила: '' = ок; иначе причина (fail-closed)."""
    if not isinstance(r, dict):
        return f"битое правило: не объект {r!r}"
    for field in ("subject", "action", "resource"):
        if not isinstance(r.get(field), str) or not r.get(field):
            return f"битое правило: пустое поле {field}"
    if r.get("effect") not in EFFECTS:
        return f"битое правило: эффект {r.get('effect')!r} не из {EFFECTS}"
    return ""


def rules_problem(rules, role: str) -> str:
    if not isinstance(rules, list):
        return f"{role}: не список правил ({rules!r})"
    for r in rules:
        bad = rule_problem(r)
        if bad:
            return bad
    return ""


def same_target(r: dict, s: dict) -> bool:
    """Зеркалит PartBridge.sameTarget: общая цель (subject/action/resource)."""
    return (r["subject"] == s["subject"] and r["action"] == s["action"]
            and r["resource"] == s["resource"])


def clash(r: dict, s: dict) -> bool:
    """Зеркалит PartBridge.clashes: общая цель и пара обязанность/запрет."""
    return (same_target(r, s)
            and ((r["effect"] == "duty" and s["effect"] == "deny")
                 or (r["effect"] == "deny" and s["effect"] == "duty")))


def find_clash(pa: list, pb: list):
    """Первый свидетель конфликта (пара правил) или None."""
    for ra in pa:
        for rb in pb:
            if clash(ra, rb):
                return (ra, rb)
    return None


def has_deny(env: list, r: dict) -> bool:
    """Зеркалит PartBridge.hasDeny: среда запрещает цель правила."""
    for re_ in env:
        if same_target(re_, r) and re_["effect"] == "deny":
            return True
    return False


def active_in(env: list, r: dict) -> bool:
    """Зеркалит InterfaceSemantics.activeIn: среда не запрещает цель."""
    return not has_deny(env, r)


def compat_check(pa: list, pb: list) -> bool:
    """Зеркалит PartBridge.compatCheck: нет пары обязанность/запрет."""
    return find_clash(pa, pb) is None


def useful_env(env: list, pa: list, pb: list) -> bool:
    """Зеркалит InterfaceSemantics.usefulEnv: среда совместима с обеими."""
    return compat_check(env, pa) and compat_check(env, pb)


def detect_semantics(pa, pb, env) -> tuple[str, str]:
    """Детектор семантик: ok ⇔ части совместимы в обеих семантиках;
    refuse fail-closed с маркером причины. Порядок — контракт
    (см. докстринг модуля)."""
    # (1) валидность правил частей и среды
    bad = rules_problem(pa, "часть A")
    if bad:
        return ("refuse", bad)
    bad = rules_problem(pb, "часть B")
    if bad:
        return ("refuse", bad)
    bad = rules_problem(env, "среда")
    if bad:
        return ("refuse", bad)
    # (2) consistency: самопротиворечивость части — отказ раньше
    #     совместимости (детектор строже теоремы IS4 — честно)
    if find_clash(pa, pa) is not None:
        return ("refuse", "часть A самопротиворечива (consistency): "
                "обязанность и запрет на общей цели в одном пуле")
    if find_clash(pb, pb) is not None:
        return ("refuse", "часть B самопротиворечива (consistency): "
                "обязанность и запрет на общей цели в одном пуле")
    # (3)-(4) совместимость пары в обеих семантиках
    w = find_clash(pa, pb)
    if w is None:
        return ("ok", "совместимы в обеих семантиках: пессимистическая "
                "(любая среда) совпадает с оптимистической (полезная "
                "существует — например пустая) в статической модели "
                "пулов")
    ra, rb = w
    if ra["effect"] == "duty":
        direction = ("нарушение направления A/G: гарантии части B "
                     "не уважают предположения части A")
    else:
        direction = ("нарушение направления A/G: гарантии части A "
                     "не уважают предположения части B")
    detail = (f"несовместимы (обе семантики): обязанность против "
              f"запрета на общей цели (subject={ra['subject']!r}, "
              f"action={ra['action']!r}, resource={ra['resource']!r}); "
              f"{direction}; причина абсолютна: полезная среда не "
              f"может скрыть конфликт (IS6)")
    if has_deny(env, ra):
        detail += ("; среда запрещает цель конфликта, но вступает в "
                   "конфликт с носителем обязанности — полезной не "
                   "бывает")
    else:
        detail += ("; цель конфликта исполнима в этой среде — конфликт "
                   "исполнен")
    return ("refuse", detail)


def run_example(ex: dict) -> tuple[bool, str]:
    """Детектор на примере против ожидания. Возвращает (совпало, описание)."""
    verdict, detail = detect_semantics(ex["pa"], ex["pb"], ex["env"])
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
    return (True, f"{ex['name']}: совместимы в обеих семантиках "
                  f"(любая среда легальна, полезная существует)")


# --------------------------------------- Lean-литералы против примеров

RULE_RE = re.compile(r"⟨\s*\"([^\"]*)\"\s*,\s*\"([^\"]*)\"\s*,\s*"
                     r"\"([^\"]*)\"\s*,\s*PartBridge\.Effect\."
                     r"(allow|deny|duty)\s*⟩")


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


def lean_pool_rules(text: str, name: str) -> list:
    """Список правил пула из Lean-литералов (fail-closed на любом дефекте)."""
    m = re.search(rf"public def {re.escape(name)} : PartBridge\.Pool :=",
                  text)
    if not m:
        raise ValueError(f"в InterfaceSemantics.lean нет public def "
                         f"{name} : PartBridge.Pool (fail-closed)")
    brace = text.find("[", m.end())
    if brace == -1:
        raise ValueError(f"литералы {name}: список правил не найден "
                         f"(fail-closed)")
    body, _ = _balanced(text, brace)
    rules = [{"subject": s, "action": a, "resource": r, "effect": e}
             for s, a, r, e in RULE_RE.findall(body)]
    if not rules:
        raise ValueError(f"литералы {name}: правила не разбираются "
                         f"(fail-closed)")
    return rules


def example_by_name(examples: dict, name: str) -> dict:
    for ex in examples["examples"]:
        if ex["name"] == name:
            return ex
    raise ValueError(f"в примерах нет {name}")


# ------------------------------------------------------ статика --check

def static_problems(root: Path) -> tuple[list[str], dict]:
    problems: list[str] = []
    info: dict = {}
    isl = root / ISEM_REL
    if not isl.is_file():
        problems.append(f"нет {ISEM_REL} — модель среза отсутствует "
                        "(fail-closed)")
        return problems, info
    text = read_text(isl)
    for marker in ISEM_MARKERS:
        if marker not in text:
            problems.append(f"InterfaceSemantics.lean без маркера "
                            f"{marker!r} — теорема среза отсутствует")
    if re.search(r"^\s*sorry\b|[:=]\s*sorry\b", text, flags=re.M):
        problems.append("InterfaceSemantics.lean содержит sorry — "
                        "доказательство не завершено")
    if "namespace InterfaceSemantics" not in text:
        problems.append("InterfaceSemantics.lean без namespace "
                        "InterfaceSemantics")
    agg = root / AGGREGATE_REL
    if not agg.is_file():
        problems.append(f"нет {AGGREGATE_REL} (агрегат) — fail-closed")
    else:
        atext = read_text(agg)
        if not re.search(r"^import\s+Proofs\.InterfaceSemantics\s*$",
                         atext, flags=re.M):
            problems.append("агрегат Proofs.lean не импортирует "
                            "Proofs.InterfaceSemantics — модуль не "
                            "собирается в CI (check_lean_imports: сирота)")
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
    if examples.get("schema") != "interface-semantics-examples/1":
        problems.append("схема примеров не interface-semantics-examples/1 "
                        "— fail-closed")
        return problems, info
    if not examples.get("examples"):
        problems.append("примеры пусты — детектору нечего проверять "
                        "(fail-closed)")
        return problems, info
    info["examples"] = len(examples["examples"])
    # двойная реализация: Lean-литералы совпадают с примерами поле-в-поле
    try:
        greedy = lean_pool_rules(text, "sepGreedyPool")
        human = lean_pool_rules(text, "sepHumanPool")
        selfclash = lean_pool_rules(text, "sepSelfClashPool")
        dc = example_by_name(examples, "refuse-clash-duty-deny")
        if dc["pa"] != greedy:
            problems.append(f"sepGreedyPool разошлась с примером "
                            f"refuse-clash-duty-deny (pa): {dc['pa']} ≠ "
                            f"{greedy}")
        if dc["pb"] != human:
            problems.append(f"sepHumanPool разошлась с примером "
                            f"refuse-clash-duty-deny (pb): {dc['pb']} ≠ "
                            f"{human}")
        si = example_by_name(examples, "refuse-self-inconsistent")
        if si["pa"] != selfclash:
            problems.append(f"sepSelfClashPool разошлась с примером "
                            f"refuse-self-inconsistent (pa): {si['pa']} "
                            f"≠ {selfclash}")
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
    print("# INTERFACE-SEMANTICS-R1: --check (статические инварианты + "
          "детектор примеров)")
    print(f"пин тулчейна: {info.get('pin', '?')}")
    print(f"импортов в агрегате: {info.get('aggregate_imports', '?')} "
          f"(с Proofs.InterfaceSemantics)")
    print(f"примеров: {info.get('examples', '?')} (детектор fail-closed)")
    if problems:
        for p in problems:
            print(f"КРАСНЫЙ: {p}")
        print("итог: инварианты НАРУШЕНЫ")
        return RC_RED
    print("маркеры IS1/IS2/IS3/IS4/IS5/IS6 на месте; sorry нет; агрегат "
          "импортирует Proofs.InterfaceSemantics; манифест packages: []; "
          "sepGreedyPool/sepHumanPool/sepSelfClashPool совпали с "
          "Lean-литералами поле-в-поле; детектор воспроизвёл все ожидания")
    print("итог: --check OK")
    return RC_OK


# ------------------------------------------------------ живой --runs

def _have(executable: str) -> bool:
    from shutil import which
    return which(executable) is not None


def cmd_runs(root: Path) -> int:
    problems, info = static_problems(root)
    lines = ["# INTERFACE-SEMANTICS-R1: --runs (живая сборка + "
             "ресурсная дисциплина блока М)", ""]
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
    # 3. lake build Proofs.InterfaceSemantics под HOME=/root с пиком RSS
    with tempfile.TemporaryDirectory(prefix="isem-time-") as td:
        timefile = Path(td) / "time.txt"
        env = dict(os.environ)
        env["HOME"] = "/root"
        try:
            proc = subprocess.run(
                ["/usr/bin/time", "-v", "-o", str(timefile),
                 "lake", "build", "Proofs.InterfaceSemantics"],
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
    print(f"## lake build Proofs.InterfaceSemantics: rc={build_rc}")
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
    body = ("import Proofs.InterfaceSemantics\n" + "\n".join(
        f"#print axioms {t}" for t in AXIOM_THEOREMS) + "\n")
    ok_ax = True
    with tempfile.TemporaryDirectory(prefix="isem-ax-") as td:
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

def make_sandbox(root: Path, isl_body: str,
                 aggregate_imports: bool = True,
                 examples: dict | None = None,
                 pin: str = "leanprover/lean4:v4.36.0-rc2",
                 default_targets: bool = True) -> None:
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    (root / "proofs" / "Proofs" / "InterfaceSemantics.lean").write_text(
        isl_body, encoding="utf-8")
    agg = ("import Proofs.Policy\n" +
           ("import Proofs.InterfaceSemantics\n"
            if aggregate_imports else ""))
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


SEP_HUMAN = [{"subject": "cell", "action": "transfer",
              "resource": "data:personal", "effect": "deny"}]
SEP_GREEDY = [{"subject": "cell", "action": "transfer",
               "resource": "data:personal", "effect": "duty"}]
SEP_SELFCLASH = [{"subject": "cell", "action": "transfer",
                  "resource": "data:shared", "effect": "deny"},
                 {"subject": "cell", "action": "transfer",
                  "resource": "data:shared", "effect": "duty"}]
OK_DUTY = [{"subject": "cell", "action": "transfer",
            "resource": "data:report", "effect": "duty"}]
OK_ALLOW = [{"subject": "cell", "action": "transfer",
             "resource": "data:report", "effect": "allow"}]
ENV_STRANGER = [{"subject": "cell", "action": "transfer",
                 "resource": "data:other", "effect": "deny"}]
ENV_PERSONAL = [{"subject": "cell", "action": "transfer",
                 "resource": "data:personal", "effect": "deny"}]
BROKEN_RULE = [{"subject": "", "action": "transfer",
                "resource": "data:report", "effect": "duty"}]

GOOD_ISL = """import Proofs.Refuse
namespace InterfaceSemantics
public def sepHumanPool : PartBridge.Pool :=
  ⟨"sep-human", [⟨"cell", "transfer", "data:personal",
    PartBridge.Effect.deny⟩]⟩
public def sepGreedyPool : PartBridge.Pool :=
  ⟨"sep-greedy", [⟨"cell", "transfer", "data:personal",
    PartBridge.Effect.duty⟩]⟩
public def sepSelfClashPool : PartBridge.Pool :=
  ⟨"sep-self", [⟨"cell", "transfer", "data:shared",
    PartBridge.Effect.deny⟩,
    ⟨"cell", "transfer", "data:shared", PartBridge.Effect.duty⟩]⟩
public theorem is1_pessim_compat_char : True := trivial
public theorem is2_optimistic_useful_char : True := trivial
public theorem is3_ag_compat_char : True := trivial
public theorem is4_consistency_separation : True := trivial
public theorem is5_bridge_any_env : True := trivial
public theorem is6_reason_absoluteness : True := trivial
end InterfaceSemantics
"""

GOOD_EXAMPLES = {
    "schema": "interface-semantics-examples/1",
    "examples": [
        {"name": "ok-duty-allowed",
         "pa": OK_DUTY, "pb": OK_ALLOW, "env": [],
         "expect": {"verdict": "ok"}},
        {"name": "refuse-clash-duty-deny",
         "pa": SEP_GREEDY, "pb": SEP_HUMAN, "env": [],
         "expect": {"verdict": "refuse",
                    "reason_contains": "несовместимы"}},
        {"name": "refuse-self-inconsistent",
         "pa": SEP_SELFCLASH, "pb": [], "env": [],
         "expect": {"verdict": "refuse",
                    "reason_contains": "самопротиворечива"}},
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

    # 1. совместимая пара (обязанность уважена) → ok в обеих семантиках
    v, d = detect_semantics(OK_DUTY, OK_ALLOW, [])
    case(v == "ok", f"1 совместимая пара → ok (получил {v}, {d})")
    # 2. конфликт обязанность/запрет → отказ «несовместимы (обе
    #    семантики)» с абсолютностью причины
    v, d = detect_semantics(SEP_GREEDY, SEP_HUMAN, [])
    case(v == "refuse" and "несовместимы" in d and "IS6" in d,
         f"2 конфликт duty/deny → отказ ({d})")
    # 3. среда запрещает цель конфликта → «вступает в конфликт с
    #    носителем обязанности» (IS6: полезной не бывает)
    v, d = detect_semantics(SEP_GREEDY, SEP_HUMAN, ENV_PERSONAL)
    case(v == "refuse" and "носителем обязанности" in d,
         f"3 среда скрывает цель → всё равно отказ ({d})")
    # 4. полезная среда (запрещает чужую цель) → ok
    v, d = detect_semantics(OK_DUTY, OK_ALLOW, ENV_STRANGER)
    case(v == "ok", f"4 полезная среда → ok (получил {v}, {d})")
    # 5. самопротиворечивая часть → отказ «самопротиворечива»
    v, d = detect_semantics(SEP_SELFCLASH, [], [])
    case(v == "refuse" and "самопротиворечива" in d,
         f"5 самопротиворечивость → отказ ({d})")
    # 6. битое правило → отказ «битое правило»
    v, d = detect_semantics(BROKEN_RULE, [], [])
    case(v == "refuse" and "битое правило" in d,
         f"6 битое правило → отказ ({d})")
    # 7. --check зелёный на песочнице (маркеры + импорт + примеры +
    #    Lean-литералы)
    with tempfile.TemporaryDirectory(prefix="isem-good-") as td:
        good = Path(td)
        make_sandbox(good, GOOD_ISL)
        p = invoke(["--check"], good)
        case(p.returncode == 0 and "итог: --check OK" in p.stdout,
             f"7 --check песочницы зелёный (rc={p.returncode})")
    # 8. --check красный: sorry в InterfaceSemantics.lean
    with tempfile.TemporaryDirectory(prefix="isem-sorry-") as td:
        bad = Path(td)
        make_sandbox(bad, GOOD_ISL.replace(
            "is1_pessim_compat_char : True := trivial",
            "is1_pessim_compat_char : True := sorry"))
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "sorry" in p.stdout,
             "8 sorry в InterfaceSemantics.lean → --check красный")
    # 9. --check красный: агрегат без импорта Proofs.InterfaceSemantics
    with tempfile.TemporaryDirectory(prefix="isem-noimp-") as td:
        bad = Path(td)
        make_sandbox(bad, GOOD_ISL, aggregate_imports=False)
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "не импортирует" in p.stdout,
             "9 агрегат без import Proofs.InterfaceSemantics → --check "
             "красный (сирота)")
    # 10. --check красный: planted ложное ожидание (конфликт при
    #     ожидании ok)
    with tempfile.TemporaryDirectory(prefix="isem-planted-") as td:
        bad = Path(td)
        planted = json.loads(json.dumps(GOOD_EXAMPLES,
                                        ensure_ascii=False))
        planted["examples"] = [
            {"name": "clash-ok-expected",
             "pa": SEP_GREEDY, "pb": SEP_HUMAN, "env": [],
             "expect": {"verdict": "ok"}}]
        make_sandbox(bad, GOOD_ISL, examples=planted)
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "не воспроизводит" in p.stdout,
             "10 planted ложное ожидание (конфликт при ожидании ok) → "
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
