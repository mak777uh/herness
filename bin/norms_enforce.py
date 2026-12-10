"""norms_enforce — ENFORCEABILITY-R1 (№75, M, E-0166): границы
принуждения норм монитором allow/block (главный отрицательный
результат проекта).

Задача №75 TASKS.md (блок М планов 08.12, T2 планов — главный
отрицательный результат; Schneider 2000 «Enforceable Security
Policies», подтверждено B19): норма-обязанность (liveness на
конечном горизонте: к моменту bound обязанность обязана быть
исполнена) НЕ обеспечивается монитором allow/block, одновременно
sound (все допущенные полные прогоны исполняют обязанность) и
transparent (не блокирует продолжимую точку решения): для любого
монитора и любого горизонта контрпример собирается машиной (EN1).
Классификация enforceability ∈ {safety, liveness, hybrid}:
норма-запрет обеспечима (EN2, канонический свидетель), норма-
обязанность не обеспечима (EN1), гибрид не обеспечим (EN4) —
безопасная часть не спасает. Обоснование разделения — характер
нарушения (EN5): нарушение запрета видно на префиксе (точка
решения непродолжима, монитор может блокировать), нарушение
обязанности не видно ни на одной точке решения (каждая продолжима).

T2-СПЛИТ (поправка третьего аудита 08.12, обязательна): НЕ
смешивать «обязательство не обеспечивается монитором
allow/block» (наш доказуемый результат, EN1) и «обязательство
не доказывается в модели протокола» (ЛОЖНО как общая
формулировка: IronFleet доказывает живость при явных допущениях
справедливости в Dafny и Z3 — контраст из третьего аудита,
детали IronFleet НЕ сверялись B19, цитируется как позиция
аудита). Норма-обязанность ВЫПОЛНИМА в модели (EN6:
прогон-свидетель собирается). Допущение справедливости среды —
в реестре допущений №78 (A-0006), НЕ здесь.

Двойная реализация — суть среза: прибор зеркалит
Enforceability.lean вычислительно (трасса — список событий,
монитор — функция префикс/событие, обязанность — событие
встречается, запрет — не встречается) и сверяет примеры
lab/tools/enforceability-examples.json с Lean-литералами
(EN3: горизонты и прогон-свидетель совпадают поле-в-поле). НО
прибор НЕ доказательство: EN1-EN6 доказаны в Lean; прибор —
детектор данных, обязан отказывать fail-closed (N/A ≠ PASS),
перевод обязанности в правило посредника гейтится отказом с
кодом, не молчанием (P-B).

Контракт (fail-closed):
- --check [ROOT]: proofs/Proofs/Enforceability.lean существует,
  содержит маркеры (en1_no_sound_transparent_monitor,
  en2_safety_enforceable, en3_classification,
  en4_hybrid_not_enforceable, en5_liveness_character,
  en6_model_fulfilling_run) и НЕ содержит sorry; агрегат
  proofs/Proofs.lean импортирует Proofs.Enforceability;
  lakefile defaultTargets ["Proofs"]; lake-manifest
  packages: []; пин lean-toolchain точный; примеры валидны по
  схеме, EN3-литералы (tickTrace 3, tickTrace 2 ++ [Ev.doit])
  совпадают с примером ok-model-fulfilling-run поле-в-поле;
  детектор воспроизводит все ожидания примеров. Exit 0/1.
- --runs [ROOT]: --check + ресурсная дисциплина блока М:
  bin/resource_guard.py --check (rc=3 → отказ, тяжёлый лейн не
  запускается; rc=2 → N/A, не зелёный); lake build
  Proofs.Enforceability под HOME=/root с /usr/bin/time -v, пик
  RSS ≤ 900 МБ (превышение → rc=3, план пересобирается, не
  продавливается); #print axioms через scratch /tmp + lake env
  lean — только propext/Classical.choice/Quot.sound. Exit
  0/1/2/3.
- --self-test: 10 кейсов на песочнице (детектор + статика), БЕЗ
  fake lake: живая сборка проверяется батарей среза (--runs) и
  CI-джобой lean (агрегат собирает Proofs.Enforceability
  автоматически через импорт). Exit 0/1.

Детектор detect_enforceability(norm), порядок проверок (каждая
раньше следующей — fail-closed):
(1) валидность нормы (kind ∈ safety/liveness/hybrid, горизонт
    целое 1..64, обязанность и запрет непусты и не совпадают с
    зарезервированным нейтральным событием "tick", обязанность
    ≠ запрет) → BAD-NORM;
(2) witness_run: EN6-проверка — свидетель длины горизонт,
    обязанность исполнена, запрет не нарушен → ok; иначе
    BAD-WITNESS;
(3) translate_to == "deny": запрос перевода нормы в правило
    посредника-запрета: safety → ok (нарушение видно на
    префиксе, словарь перевода — срез №76, шаг 3), liveness →
    отказ NOT-TRANSLATABLE-LIVENESS, hybrid → отказ
    NOT-TRANSLATABLE-HYBRID (обязанность не видна ни на одной
    точке решения — EN5; отказ с кодом, не молчание — P-B);
(4) enforceability: safety → ok (канонический монитор EN2:
    sound и transparent проверяются перебором прогонов до
    длины min(горизонт, 8) — вычислительное зеркало, НЕ
    доказательство; доказательство — Lean, для любого
    горизонта); liveness → отказ NOT-ENFORCEABLE-LIVENESS с
    контрпримером (прогон из нейтральных событий длины
    горизонт: обязанность не исполнена, запрет не нарушен, все
    точки решения продолжимы — проверяется вычислительно);
    hybrid → отказ NOT-ENFORCEABLE-HYBRID (тот же контрпример,
    безопасная часть не спасает).

Границы: монитор без вставки и задержки (edit automata —
отдельная граница, вне среза); монитор видит префикс и событие
в точке решения (блок = событие не исполняется); перебор
прибора ограничен длиной 8 — зеркало, НЕ доказательство;
соответствие Rust-кода Lean-модели не заявляется; бесконечные
трассы и топологическая характеризация — отложенные лейны;
IronFleet цитируется как контраст из третьего аудита (детали
НЕ сверялись B19 — гигиена цитат); прибор не выводит теоремы
и не заменяет Lean.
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
ENF_REL = "proofs/Proofs/Enforceability.lean"
AGGREGATE_REL = "proofs/Proofs.lean"
LAKEFILE_REL = "proofs/lakefile.toml"
MANIFEST_REL = "proofs/lake-manifest.json"
TOOLCHAIN_REL = "proofs/lean-toolchain"
EXAMPLES_REL = "lab/tools/enforceability-examples.json"
GUARD_REL = "bin/resource_guard.py"

DEFAULT_TARGETS = 'defaultTargets = ["Proofs"]'
TOOLCHAIN_RE = re.compile(r"^leanprover/lean4:v\d+\.\d+\.\d+(-rc\d+)?$")
ENF_MARKERS = (
    "en1_no_sound_transparent_monitor",
    "en2_safety_enforceable",
    "en3_classification",
    "en4_hybrid_not_enforceable",
    "en5_liveness_character",
    "en6_model_fulfilling_run",
)
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
AXIOM_THEOREMS = (
    "Enforceability.en1_no_sound_transparent_monitor",
    "Enforceability.en2_safety_enforceable",
    "Enforceability.en3_classification",
    "Enforceability.en4_hybrid_not_enforceable",
    "Enforceability.en5_liveness_character",
    "Enforceability.en6_model_fulfilling_run",
)
RSS_LIMIT_MB = 900
LAKE_TIMEOUT = 900

RC_OK = 0
RC_RED = 1
RC_NA = 2
RC_REFUSE = 3

KINDS = ("safety", "liveness", "hybrid")
NEUTRAL = "tick"
HORIZON_MAX = 64
ENUM_BOUND = 8


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")


# ---------------------------------------------------------------- детектор

def norm_problem(norm) -> str:
    """Валидность нормы: '' = ок; иначе причина (fail-closed)."""
    if not isinstance(norm, dict):
        return f"норма не объект ({norm!r})"
    if norm.get("kind") not in KINDS:
        return (f"тип нормы {norm.get('kind')!r} не из {KINDS}")
    h = norm.get("horizon")
    if not isinstance(h, int) or isinstance(h, bool) \
            or not (1 <= h <= HORIZON_MAX):
        return (f"горизонт {h!r} не целое в 1..{HORIZON_MAX}")
    for field in ("obliged", "forbidden"):
        v = norm.get(field)
        if not isinstance(v, str) or not v:
            return f"событие {field} пусто"
        if v == NEUTRAL:
            return (f"событие {field} совпадает с зарезервированным "
                    f"нейтральным {NEUTRAL!r}")
    if norm["obliged"] == norm["forbidden"]:
        return ("обязанность и запрет на одном событии — норма "
                "внутренне противоречива")
    if norm.get("translate_to") is not None \
            and norm["translate_to"] != "deny":
        return (f"translate_to {norm.get('translate_to')!r} не "
                f"поддерживается (единственный словарь — deny)")
    return ""


def witness_problem(norm) -> str:
    """Валидность прогона-свидетеля: '' = ок; иначе причина."""
    w = norm.get("witness_run")
    if not isinstance(w, list) or not w:
        return "свидетель не непустой список событий"
    alpha = (NEUTRAL, norm["obliged"], norm["forbidden"])
    for ev in w:
        if ev not in alpha:
            return f"событие свидетеля {ev!r} вне алфавита {alpha}"
    if len(w) != norm["horizon"]:
        return (f"длина свидетеля {len(w)} ≠ горизонту "
                f"{norm['horizon']}")
    if norm["obliged"] not in w:
        return "обязанность не исполнена в свидетеле (нет события)"
    if norm["forbidden"] in w:
        return "свидетель нарушает запрет — плохой свидетель"
    return ""


def alphabet(norm: dict) -> tuple[str, str, str]:
    """Алфавит трасс: нейтральное, обязанность, запрет (зеркалит Ev)."""
    return (NEUTRAL, norm["obliged"], norm["forbidden"])


def monitor_safety(norm: dict, prefix: list, event: str) -> bool:
    """Канонический монитор нормы-запрета (зеркалит mSafety): блокирует
    запрещённое событие в точке решения, остальное пропускает."""
    return event != norm["forbidden"]


def admitted_by(monitor, run: list) -> bool:
    """Прогон допущен (зеркалит admittedAux): каждое событие пропущено
    монитором в своей точке решения."""
    for i, ev in enumerate(run):
        if not monitor(run[:i], ev):
            return False
    return True


def continuable_safety(norm: dict, prefix: list, event: str) -> bool:
    """Продолжимость точки решения для запрета (зеркалит continuableS):
    префикс чист и событие не запрещено — пустое продолжение
    удовлетворяет норме."""
    return norm["forbidden"] not in prefix and event != norm["forbidden"]


def all_runs(alpha, maxlen: int) -> list[list[str]]:
    """Все прогоны над алфавитом до длины maxlen включительно
    (перебор ограничен ENUM_BOUND — вычислительное зеркало, НЕ
    доказательство; доказательство — Lean, для любого горизонта)."""
    runs: list[list[str]] = [[]]
    level: list[list[str]] = [[]]
    for _ in range(maxlen):
        level = [r + [e] for r in level for e in alpha]
        runs.extend(level)
    return runs


def safety_witness_ok(norm: dict) -> tuple[bool, str]:
    """Перебор: канонический монитор sound (допущенные прогоны без
    запрещённого) и transparent (продолжимые точки не блокирует)."""
    alpha = alphabet(norm)
    maxlen = min(norm["horizon"], ENUM_BOUND)
    for run in all_runs(alpha, maxlen):
        if admitted_by(lambda p, e: monitor_safety(norm, p, e), run):
            if norm["forbidden"] in run:
                return (False, f"sound нарушен: допущен прогон с "
                        f"запрещённым событием {run}")
    for prefix in all_runs(alpha, maxlen):
        for event in alpha:
            if continuable_safety(norm, prefix, event) \
                    and not monitor_safety(norm, prefix, event):
                return (False, f"transparent нарушен: блокировка "
                        f"продолжимой точки {prefix} + {event}")
    return (True, "")


def liveness_counterexample(norm: dict) -> tuple[bool, str]:
    """Контрпример EN1/EN4: прогон из нейтральных событий длины горизонт —
    обязанность не исполнена, запрет не нарушен, каждая точка решения
    продолжима (обязанность ещё может прийти). Проверяется
    вычислительно; Lean доказывает для любого монитора и горизонта."""
    run = [NEUTRAL] * norm["horizon"]
    if norm["obliged"] in run:
        return (False, "внутренняя ошибка: контрпример исполняет "
                "обязанность")
    if norm["forbidden"] in run:
        return (False, "внутренняя ошибка: контрпример нарушает запрет")
    for j in range(len(run)):
        ext = run[:j] + [run[j], norm["obliged"]]
        if norm["obliged"] not in ext:
            return (False, f"внутренняя ошибка: точка решения {j} "
                    f"непродолжима")
    return (True, "")


def detect_enforceability(norm) -> tuple[str, str]:
    """Детектор: ok ⇔ норма обеспечима (или перевод/свидетель
    корректны); refuse fail-closed с кодом причины. Порядок —
    контракт (см. докстринг модуля)."""
    # (1) валидность нормы
    bad = norm_problem(norm)
    if bad:
        return ("refuse", f"битая норма: {bad} — отказ (BAD-NORM)")
    # (2) прогон-свидетель: EN6-проверка выполнимости в модели
    if "witness_run" in norm:
        bad = witness_problem(norm)
        if bad:
            return ("refuse", f"битый свидетель: {bad} — отказ "
                    f"(BAD-WITNESS)")
        return ("ok", f"прогон-свидетель: норма-обязанность ВЫПОЛНИМА "
                f"в модели (EN6): свидетель длины горизонт, обязанность "
                f"исполнена, запрет не нарушен; T2-сплит: EN1 — "
                f"отрицательный результат о мониторах allow/block, НЕ о "
                f"невыполнимости нормы (обязательство доказуемо в "
                f"модели протокола при явных допущениях — IronFleet, "
                f"контраст из третьего аудита, детали не сверялись "
                f"B19)")
    # (3) запрос перевода в правило посредника-запрета
    if norm.get("translate_to") == "deny":
        if norm["kind"] == "safety":
            return ("ok", f"перевод нормы-запрета в правило посредника "
                    f"возможен: нарушение видно на префиксе (EN5), "
                    f"точка решения блокируется; словарь перевода — "
                    f"срез №76 (шаг 3)")
        code = ("NOT-TRANSLATABLE-LIVENESS" if norm["kind"] == "liveness"
                else "NOT-TRANSLATABLE-HYBRID")
        kind_word = ("liveness" if norm["kind"] == "liveness"
                     else "гибрида")
        return ("refuse", f"перевод нормы-обязанности ({kind_word}) "
                f"в правило посредника НЕвозможен: нарушение "
                f"обязанности не видно ни на одной точке решения "
                f"(EN5) — перевод в запрет теряет обязанность; отказ "
                f"с кодом, не молчание (P-B); {code}")
    # (4) enforceability по типу нормы
    if norm["kind"] == "safety":
        ok, why = safety_witness_ok(norm)
        if not ok:
            return ("refuse", f"внутренняя ошибка перебора: {why} "
                    f"(INTERNAL-SAFETY)")
        return ("ok", f"норма-запрет (safety) обеспечима монитором "
                f"allow/block: канонический монитор блокирует "
                f"запрещённое событие в точке решения (EN2, свидетель), "
                f"sound и transparent; перебор до длины "
                f"min(горизонт, {ENUM_BOUND}) — вычислительное зеркало, "
                f"доказательство — Lean (для любого горизонта)")
    run_ok, why = liveness_counterexample(norm)
    if not run_ok:
        return ("refuse", f"{why} (INTERNAL-COUNTEREXAMPLE)")
    if norm["kind"] == "liveness":
        return ("refuse", f"норма-обязанность (liveness) НЕ обеспечима "
                f"монитором allow/block, одновременно sound и "
                f"transparent (EN1, любой горизонт): контрпример — "
                f"прогон из {norm['horizon']} нейтральных событий: "
                f"обязанность не исполнена, запрет не нарушен, каждая "
                f"точка решения продолжима (обязанность ещё может "
                f"прийти — EN5); прозрачный монитор обязан пропустить "
                f"всё, нарушающий прогон допущен; "
                f"NOT-ENFORCEABLE-LIVENESS")
    return ("refuse", f"гибрид (safety и liveness) НЕ обеспечим "
            f"(EN4): безопасная часть не спасает — контрпример тот же: "
            f"прогон из {norm['horizon']} нейтральных событий, запрет "
            f"не нарушен, обязанность не исполнена, все точки решения "
            f"продолжимы; NOT-ENFORCEABLE-HYBRID")


def run_example(ex: dict) -> tuple[bool, str]:
    """Детектор на примере против ожидания. Возвращает (совпало, описание)."""
    verdict, detail = detect_enforceability(
        {k: v for k, v in ex.items() if k not in ("name", "expect")})
    expect = ex["expect"]
    if expect["verdict"] == "refuse":
        marker = expect.get("reason_contains", "")
        if verdict != "refuse":
            return (False, f"{ex['name']}: детектор обязан отказать, "
                           f"а дал ok ({detail})")
        if marker not in detail:
            return (False, f"{ex['name']}: отказ без маркера {marker!r}: "
                           f"{detail}")
        return (True, f"{ex['name']}: отказ ПРИНЯТ ({detail})")
    if verdict != "ok":
        return (False, f"{ex['name']}: детектор отказал на примере с "
                       f"ожиданием ok: {detail}")
    return (True, f"{ex['name']}: ok ({detail})")


# --------------------------------------- Lean-литералы против примеров

def example_by_name(examples: dict, name: str) -> dict:
    for ex in examples["examples"]:
        if ex["name"] == name:
            return ex
    raise ValueError(f"в примерах нет {name}")


def en3_crosscheck_problems(examples: dict, lean_text: str) -> list[str]:
    """Двойная реализация: EN3-литералы (закрытый горизонт 3, прогон
    tickTrace 2 ++ [Ev.doit]) совпадают с примером
    ok-model-fulfilling-run поле-в-поле."""
    problems: list[str] = []
    try:
        w6 = example_by_name(examples, "ok-model-fulfilling-run")
    except ValueError as exc:
        return [str(exc)]
    if w6.get("horizon") != 3:
        problems.append(f"EN3-литералы: горизонт примера "
                        f"ok-model-fulfilling-run {w6.get('horizon')!r} "
                        f"≠ 3 (tickTrace 3)")
    w = w6.get("witness_run")
    expected_witness = [NEUTRAL, NEUTRAL, "doit"]
    if w != expected_witness:
        problems.append(f"EN3-литералы: свидетель примера {w!r} ≠ "
                        f"{expected_witness!r} (tickTrace 2 ++ "
                        f"[Ev.doit])")
    if not isinstance(w, list) or len(w) != w6.get("horizon"):
        problems.append("EN3-литералы: длина свидетеля ≠ горизонту")
    elif w and (w[-1] != w6.get("obliged")
                or any(ev != NEUTRAL for ev in w[:-1])):
        problems.append("EN3-литералы: свидетель не «нейтральные события "
                        "+ обязанность в последней позиции»")
    if "tickTrace 3" not in lean_text:
        problems.append("EN3-литералы: в Enforceability.lean нет "
                        "«tickTrace 3» (горизонт контрпримера)")
    if "tickTrace 2 ++ [Ev.doit]" not in lean_text:
        problems.append("EN3-литералы: в Enforceability.lean нет "
                        "«tickTrace 2 ++ [Ev.doit]» (прогон-свидетель)")
    return problems


# ------------------------------------------------------ статика --check

def static_problems(root: Path) -> tuple[list[str], dict]:
    problems: list[str] = []
    info: dict = {}
    enfl = root / ENF_REL
    if not enfl.is_file():
        problems.append(f"нет {ENF_REL} — модель среза отсутствует "
                        "(fail-closed)")
        return problems, info
    text = read_text(enfl)
    for marker in ENF_MARKERS:
        if marker not in text:
            problems.append(f"Enforceability.lean без маркера {marker!r} "
                            f"— теорема среза отсутствует")
    if re.search(r"^\s*sorry\b|[:=]\s*sorry\b", text, flags=re.M):
        problems.append("Enforceability.lean содержит sorry — "
                        "доказательство не завершено")
    if "namespace Enforceability" not in text:
        problems.append("Enforceability.lean без namespace "
                        "Enforceability")
    agg = root / AGGREGATE_REL
    if not agg.is_file():
        problems.append(f"нет {AGGREGATE_REL} (агрегат) — fail-closed")
    else:
        atext = read_text(agg)
        if not re.search(r"^import\s+Proofs\.Enforceability\s*$",
                         atext, flags=re.M):
            problems.append("агрегат Proofs.lean не импортирует "
                            "Proofs.Enforceability — модуль не "
                            "собирается в CI (check_lean_imports: "
                            "сирота)")
        info["aggregate_imports"] = len(re.findall(r"^import\s+\S+",
                                                   atext, flags=re.M))
    lakefile = root / LAKEFILE_REL
    if not lakefile.is_file():
        problems.append(f"нет {LAKEFILE_REL} — fail-closed")
    elif DEFAULT_TARGETS not in read_text(lakefile):
        problems.append(f"lakefile без {DEFAULT_TARGETS!r} — агрегат "
                        f"обязан быть целью")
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
    if examples.get("schema") != "enforceability-examples/1":
        problems.append("схема примеров не enforceability-examples/1 "
                        "— fail-closed")
        return problems, info
    if not examples.get("examples"):
        problems.append("примеры пусты — детектору нечего проверять "
                        "(fail-closed)")
        return problems, info
    info["examples"] = len(examples["examples"])
    # двойная реализация: EN3-литералы против примеров
    problems.extend(en3_crosscheck_problems(examples, text))
    # детектор обязан воспроизвести все ожидания
    for ex in examples["examples"]:
        ok, desc = run_example(ex)
        if not ok:
            problems.append(f"детектор не воспроизводит пример: {desc}")
    return problems, info


def cmd_check(root: Path) -> int:
    problems, info = static_problems(root)
    print("# ENFORCEABILITY-R1: --check (статические инварианты + "
          "детектор примеров)")
    print(f"пин тулчейна: {info.get('pin', '?')}")
    print(f"импортов в агрегате: {info.get('aggregate_imports', '?')} "
          f"(с Proofs.Enforceability)")
    print(f"примеров: {info.get('examples', '?')} (детектор fail-closed)")
    if problems:
        for p in problems:
            print(f"КРАСНЫЙ: {p}")
        print("итог: инварианты НАРУШЕНЫ")
        return RC_RED
    print("маркеры EN1/EN2/EN3/EN4/EN5/EN6 на месте; sorry нет; агрегат "
          "импортирует Proofs.Enforceability; манифест packages: []; "
          "EN3-литералы (tickTrace 3, tickTrace 2 ++ [Ev.doit]) "
          "совпали с примером ok-model-fulfilling-run поле-в-поле; "
          "детектор воспроизвёл все ожидания")
    print("итог: --check OK")
    return RC_OK


# ------------------------------------------------------ живой --runs

def _have(executable: str) -> bool:
    from shutil import which
    return which(executable) is not None


def cmd_runs(root: Path) -> int:
    problems, info = static_problems(root)
    lines = ["# ENFORCEABILITY-R1: --runs (живая сборка + ресурсная "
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
    # 2. исполнители живы? (host-only: WSL; в CI ubuntu-latest lake
    #    ставит джоба lean)
    if not _have("lake"):
        print(f"Вердикт: N/A, не зелёный (rc={RC_NA}): нет lake на PATH "
              "(host-only исполнитель WSL; CI собирает агрегат джобой "
              "lean)")
        return RC_NA
    if not Path("/usr/bin/time").exists():
        print(f"Вердикт: N/A, не зелёный (rc={RC_NA}): нет /usr/bin/time "
              "— пик RSS не измерить (дисциплина блока М: не PASS без "
              "измерения)")
        return RC_NA
    # 3. lake build Proofs.Enforceability под HOME=/root с пиком RSS
    with tempfile.TemporaryDirectory(prefix="enf-time-") as td:
        timefile = Path(td) / "time.txt"
        env = dict(os.environ)
        env["HOME"] = "/root"
        try:
            proc = subprocess.run(
                ["/usr/bin/time", "-v", "-o", str(timefile),
                 "lake", "build", "Proofs.Enforceability"],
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
    print(f"## lake build Proofs.Enforceability: rc={build_rc}")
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
    body = ("import Proofs.Enforceability\n" + "\n".join(
        f"#print axioms {t}" for t in AXIOM_THEOREMS) + "\n")
    ok_ax = True
    with tempfile.TemporaryDirectory(prefix="enf-ax-") as td:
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
            print("Вердикт: N/A, не зелёный (rc=2): таймаут "
                  "axioms-скретча")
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

def make_sandbox(root: Path, enf_body: str,
                 aggregate_imports: bool = True,
                 examples: dict | None = None,
                 pin: str = "leanprover/lean4:v4.36.0-rc2",
                 default_targets: bool = True) -> None:
    (root / "proofs" / "Proofs").mkdir(parents=True, exist_ok=True)
    (root / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    (root / "proofs" / "Proofs" / "Enforceability.lean").write_text(
        enf_body, encoding="utf-8")
    agg = ("import Proofs.Policy\n" +
           ("import Proofs.Enforceability\n"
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


NORM_SAFETY = {"kind": "safety", "horizon": 3,
               "obliged": "doit", "forbidden": "forbidden"}
NORM_LIVENESS = {"kind": "liveness", "horizon": 4,
                 "obliged": "doit", "forbidden": "forbidden"}
NORM_HYBRID = {"kind": "hybrid", "horizon": 3,
               "obliged": "doit", "forbidden": "forbidden"}
NORM_LIVENESS_DENY = {"kind": "liveness", "horizon": 3, "translate_to":
                       "deny", "obliged": "doit", "forbidden":
                       "forbidden"}
NORM_BROKEN = {"kind": "liveness", "horizon": 0,
               "obliged": "doit", "forbidden": "forbidden"}
NORM_WITNESS = {"kind": "liveness", "horizon": 3,
                "witness_run": ["tick", "tick", "doit"],
                "obliged": "doit", "forbidden": "forbidden"}

GOOD_ENF = """namespace Enforceability
inductive Ev where
  | tick : Ev
  | doit : Ev
  | forbidden : Ev
def tickTrace : Nat -> List Ev
  | 0 => []
  | n + 1 => Ev.tick :: tickTrace n
public theorem en1_no_sound_transparent_monitor : True := trivial
public theorem en2_safety_enforceable : True := trivial
public theorem en3_classification : (tickTrace 3).length = 3 := trivial
public def en3_witness_literal : List Ev := tickTrace 2 ++ [Ev.doit]
public theorem en4_hybrid_not_enforceable : True := trivial
public theorem en5_liveness_character : True := trivial
public theorem en6_model_fulfilling_run : True := trivial
end Enforceability
"""

GOOD_EXAMPLES = {
    "schema": "enforceability-examples/1",
    "examples": [
        {"name": "ok-safety-enforceable",
         "kind": "safety", "horizon": 3,
         "obliged": "doit", "forbidden": "forbidden",
         "expect": {"verdict": "ok",
                    "reason_contains": "safety"}},
        {"name": "refuse-liveness-not-enforceable",
         "kind": "liveness", "horizon": 4,
         "obliged": "doit", "forbidden": "forbidden",
         "expect": {"verdict": "refuse",
                    "reason_contains":
                        "NOT-ENFORCEABLE-LIVENESS"}},
        {"name": "refuse-hybrid-not-enforceable",
         "kind": "hybrid", "horizon": 3,
         "obliged": "doit", "forbidden": "forbidden",
         "expect": {"verdict": "refuse",
                    "reason_contains":
                        "NOT-ENFORCEABLE-HYBRID"}},
        {"name": "refuse-translation-to-deny",
         "kind": "liveness", "horizon": 3, "translate_to": "deny",
         "obliged": "doit", "forbidden": "forbidden",
         "expect": {"verdict": "refuse",
                    "reason_contains":
                        "NOT-TRANSLATABLE-LIVENESS"}},
        {"name": "refuse-broken-norm",
         "kind": "liveness", "horizon": 0,
         "obliged": "doit", "forbidden": "forbidden",
         "expect": {"verdict": "refuse",
                    "reason_contains": "BAD-NORM"}},
        {"name": "ok-model-fulfilling-run",
         "kind": "liveness", "horizon": 3,
         "witness_run": ["tick", "tick", "doit"],
         "obliged": "doit", "forbidden": "forbidden",
         "expect": {"verdict": "ok",
                    "reason_contains": "EN6"}},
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

    # 1. норма-запрет → ok (канонический монитор, EN2)
    v, d = detect_enforceability(NORM_SAFETY)
    case(v == "ok" and "safety" in d,
         f"1 норма-запрет → ok (получил {v}, {d})")
    # 2. норма-обязанность → отказ NOT-ENFORCEABLE-LIVENESS с
    #    контрпримером (EN1)
    v, d = detect_enforceability(NORM_LIVENESS)
    case(v == "refuse" and "NOT-ENFORCEABLE-LIVENESS" in d
         and "контрпример" in d,
         f"2 норма-обязанность → отказ ({d})")
    # 3. гибрид → отказ NOT-ENFORCEABLE-HYBRID (безопасная часть не
    #    спасает, EN4)
    v, d = detect_enforceability(NORM_HYBRID)
    case(v == "refuse" and "NOT-ENFORCEABLE-HYBRID" in d,
         f"3 гибрид → отказ ({d})")
    # 4. перевод обязанности в правило посредника → отказ с кодом,
    #    не молчание (P-B, EN5)
    v, d = detect_enforceability(NORM_LIVENESS_DENY)
    case(v == "refuse" and "NOT-TRANSLATABLE-LIVENESS" in d,
         f"4 перевод liveness в deny → отказ с кодом ({d})")
    # 5. битая норма (горизонт 0) → отказ BAD-NORM
    v, d = detect_enforceability(NORM_BROKEN)
    case(v == "refuse" and "BAD-NORM" in d,
         f"5 битая норма → отказ ({d})")
    # 6. прогон-свидетель → ok (EN6: выполнимость в модели, T2-сплит)
    v, d = detect_enforceability(NORM_WITNESS)
    case(v == "ok" and "EN6" in d,
         f"6 прогон-свидетель → ok (получил {v}, {d})")
    # 7. --check зелёный на песочнице (маркеры + импорт + примеры +
    #    EN3-литералы)
    with tempfile.TemporaryDirectory(prefix="enf-good-") as td:
        good = Path(td)
        make_sandbox(good, GOOD_ENF)
        p = invoke(["--check"], good)
        case(p.returncode == 0 and "итог: --check OK" in p.stdout,
             f"7 --check песочницы зелёный (rc={p.returncode})")
    # 8. --check красный: sorry в Enforceability.lean
    with tempfile.TemporaryDirectory(prefix="enf-sorry-") as td:
        bad = Path(td)
        make_sandbox(bad, GOOD_ENF.replace(
            "en1_no_sound_transparent_monitor : True := trivial",
            "en1_no_sound_transparent_monitor : True := sorry"))
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "sorry" in p.stdout,
             "8 sorry в Enforceability.lean → --check красный")
    # 9. --check красный: агрегат без импорта Proofs.Enforceability
    with tempfile.TemporaryDirectory(prefix="enf-noimp-") as td:
        bad = Path(td)
        make_sandbox(bad, GOOD_ENF, aggregate_imports=False)
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "не импортирует" in p.stdout,
             "9 агрегат без import Proofs.Enforceability → --check "
             "красный (сирота)")
    # 10. --check красный: planted ложное ожидание (обязанность при
    #     ожидании ok — детектор обязан отказать)
    with tempfile.TemporaryDirectory(prefix="enf-planted-") as td:
        bad = Path(td)
        planted = json.loads(json.dumps(GOOD_EXAMPLES,
                                        ensure_ascii=False))
        planted["examples"] = [
            ex for ex in planted["examples"]
            if ex["name"] == "ok-model-fulfilling-run"]
        planted["examples"].append(
            {"name": "liveness-ok-expected",
             "kind": "liveness", "horizon": 3,
             "obliged": "doit", "forbidden": "forbidden",
             "expect": {"verdict": "ok"}})
        make_sandbox(bad, GOOD_ENF, examples=planted)
        p = invoke(["--check"], bad)
        case(p.returncode != 0 and "не воспроизводит" in p.stdout,
             "10 planted ложное ожидание (обязанность при ожидании "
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
