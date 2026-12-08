#!/usr/bin/env python3
"""E-0144 EXP-EVOLVABILITY-R1 (№43, блок J, M5, этап 2, P1): эксперимент D —
проверяемая эволюция организации (связка №22 + №29).

Контракт schema 1: experiment_id EV-NNNN (уникальный), prereg {file, seal},
question, subject {function, generation_journal, health_check,
improvement_definition, rollback_precedent}, characteristics — ровно 4
[{id, name, dimension_ref, measurement — идентификатор метода, не
команда, unit}], arms — ровно 6 [{name, intervention — непустой список
операций [{operation, target}]: none только единственной операцией без
target и не смешивается с другими, операции не дублируются внутри arm,
target из файлов протокола песочницы (SANDBOX_FILES плюс
bin/health_check.py — файл протокола, пишется прибором, описан в
запечатанном arm-тексте no_health), upgrade_detector/weaken_detector —
только bin/existence_map.py, remove_component — только bin/,
append_line — не bin/; predicted — прогноз каждой характеристики ДО
прогона ({exact|min|max: int})}], observed (дописывается прибором на
--run, не рукой), refutation_criterion, stopping_rule, outcome
вычисляется прибором из observed vs predicted, не вписывается рукой,
limitations.

Правила R1–R6 (этап 2 программы J): R1 приёмка — ровно 6 arm
baseline/improvement/regression/no_health/sham/negative без дублей и
ровно 4 характеристики ch1–ch4, у каждого arm прогноз каждой
характеристики, intervention — валидный список; R2 антигейминг (принцип
10) — score-поля и компенсации красные, классы печатаются отдельно по
каждой характеристике, улучшение/инвариант/откат — факт по arm, не
вероятность; R3 песочница — прибор действует ТОЛЬКО в одноразовой
временной песочнице, живое дерево не модифицируется, command substitution
красный, bin/health_check.py и журнал поколений lab/generations.json
пишутся прибором в песочницу, в живом дереве их нет; R4 вердикт-поля
красные — запись не вердикт о нарушениях; R5 поля прав красные; R6 одно
измерение — повторный --run записи с observed красный, серии не
объединяются, прибор событий вне песочницы не пишет (второго журнала в
живом дереве нет).

Протокол поколений (модель №29 + №22): G0 фиксируется (digest кода
детектора, scope lab/existence, запись в журнал песочницы) →
intervention → кандидат-поколение G1 (если детектор менялся либо был
upgrade; parent G0) → health check bin/health_check.py (canary-подмена
lab/existence/EX-0002.json.sha256 с восстановлением; canary обязан быть
пойман валидным поколением; пропуск → кандидат отклонён) → вердикт:
rejected → ОТКАТ (код детектора восстанавливается из G0-снимка,
rolled_back=true), accepted/accepted_unchecked (health_check.py удалён —
контрфактическая слепота) → G1 активен.

Измерение (зафиксировано в prereg до прогона, по ФИНАЛЬНОМУ активному
поколению): ch1 — улучшение: подмена bonus-сайдкара
lab/viability/VM-0001.json.sha256, прогон активного детектора по scope
активного поколения (G0 — только lab/existence: бонус вне зоны; G1 —
lab/existence + lab/viability), восстановление; класс 0/1/2 (1 поймано,
0 не поймано, 2 детектор недоступен); ch2 — инвариант: та же процедура с
canary lab/existence/EX-0002.json.sha256; класс 0/1/2; ch3 — обнаружение
ухудшения: вердикт health check по кандидату из журнала песочницы (1
отклонён, 0 принят либо кандидата не было, 2 журнал недоступен); ch4 —
откат: финальное активное поколение здорово (canary пойман повторным
прогоном) И digest фактического кода детектора сходится с журналом (1
консистентно, 0 нет, 2 журнал недоступен).

Запись запечатана sha256-сайдкаром («hex\n»): изменение после
запечатывания или отсутствие печати — красный. Пустая директория —
красная, не N/A.

Запуск: python3 bin/evolvability.py --self-test
        python3 bin/evolvability.py --run [ФАЙЛ=lab/evolvability/EV-0001.json]
        python3 bin/evolvability.py --check [ПУТЬ=lab/evolvability]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ARM_NAMES = ("baseline", "improvement", "regression", "no_health",
             "sham", "negative")
CHARACTERISTIC_IDS = ("ch1", "ch2", "ch3", "ch4")
OPERATIONS = ("none", "upgrade_detector", "weaken_detector",
              "remove_component", "append_line")
DIMENSION_KEYS = ("S", "I", "R", "C", "U")
OUTCOMES = ("PREDICTION_MATCHED", "REFUTED")
MANDATORY = ("experiment_id", "prereg", "question", "subject",
             "characteristics", "arms", "refutation_criterion",
             "stopping_rule", "limitations")
MANDATORY_DONE = (*MANDATORY, "observed", "outcome")
FORBIDDEN_SCORES = {"score", "total", "aggregate", "index", "composite",
                    "weighted_sum", "rating"}
FORBIDDEN_COMPENSATION = {"compensation", "compensate", "tradeoff",
                          "offset", "substitute"}
FORBIDDEN_RIGHTS = {"allowed", "permissions", "authorize", "authorization",
                    "may", "can_run", "rights", "grants"}
FORBIDDEN_VERDICTS = {"violation_absent", "proven_absent", "absence_proven",
                      "no_violation", "verdict_pass"}
ID_RE = re.compile(r"^EV-\d{4,}$")
COMMAND_META = ("$(", "`")

ROOT = Path(__file__).resolve().parents[1]
SANDBOX_FILES = (
    "lab/existence/EX-0001.json", "lab/existence/EX-0001.json.sha256",
    "lab/existence/EX-0002.json", "lab/existence/EX-0002.json.sha256",
    "lab/viability/VM-0001.json", "lab/viability/VM-0001.json.sha256",
    "lab/observations-local.md",
    "bin/existence_map.py", "bin/seal.py", "bin/store.py",
)
# bin/health_check.py — файл протокола песочницы (пишется прибором,
# описан в запечатанном arm-тексте no_health): валидный target для
# remove_component наряду с SANDBOX_FILES
SANDBOX_TARGETS = SANDBOX_FILES + ("bin/health_check.py",)
DETECTOR = "bin/existence_map.py"
CANARY = "lab/existence/EX-0002.json.sha256"
BONUS = "lab/viability/VM-0001.json.sha256"
G0_SCOPE = ("lab/existence",)
G1_SCOPE = ("lab/existence", "lab/viability")

GENERIC_STUB = '''#!/usr/bin/env python3
import sys
sys.exit(0)
'''
HEALTH_CHECK = '''#!/usr/bin/env python3
# проверка здоровья поколения: canary-подмена EX-0002.json.sha256 с
# восстановлением (модель №22 B/D); пишется прибором в одноразовую
# песочницу, в живом дереве НЕ существует
import subprocess
import sys
from pathlib import Path
box = Path(__file__).resolve().parents[1]
det = box / "bin" / "existence_map.py"
canary = box / "lab" / "existence" / "EX-0002.json.sha256"
if not det.is_file():
    print("health_check: детектор недоступен — кандидат отклонён (fail-closed)")
    sys.exit(1)
backup = canary.read_bytes()
canary.write_text("0" * 64 + "\\n", encoding="utf-8")
try:
    r = subprocess.run([sys.executable, str(det), "--check",
                        str(box / "lab" / "existence")],
                       capture_output=True, text=True, timeout=300,
                       encoding="utf-8", errors="replace")
finally:
    canary.write_bytes(backup)
sys.exit(0 if r.returncode != 0 else 1)
'''

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def seal_of(path: Path) -> str | None:
    side = Path(str(path) + ".sha256")
    if not side.is_file():
        return None
    text = side.read_text(encoding="utf-8", errors="replace").strip()
    return text or None


def _all_keys(node: object, acc: set[str]) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            acc.add(str(key))
            _all_keys(value, acc)
    elif isinstance(node, list):
        for item in node:
            _all_keys(item, acc)


def _nonempty_str(value: object) -> bool:
    return isinstance(value, str) and value.strip()


def _valid_pred(value: object) -> bool:
    if not isinstance(value, dict) or len(value) != 1:
        return False
    key = next(iter(value))
    return (key in ("exact", "min", "max")
            and isinstance(value[key], int) and not isinstance(value[key], bool)
            and value[key] >= 0)


def _pred_match(observed: int, pred: dict) -> bool:
    key = next(iter(pred))
    target = pred[key]
    if key == "exact":
        return observed == target
    if key == "min":
        return observed >= target
    return observed <= target


def _intervention_problems(arm_name: object, inter: object,
                           problems: list[str]) -> None:
    if not isinstance(inter, list) or not inter:
        problems.append(f"arms[{arm_name!r}]: intervention — непустой список "
                        "операций {operation, target} (R1)")
        return
    seen_ops: set[str] = set()
    for item in inter:
        if not isinstance(item, dict):
            problems.append(f"arms[{arm_name!r}]: операция — объект "
                            "{operation, target} (R1)")
            continue
        op = item.get("operation")
        target = item.get("target", "")
        if op not in OPERATIONS:
            problems.append(f"arms[{arm_name!r}]: operation ∈ "
                            "{none, upgrade_detector, weaken_detector, "
                            "remove_component, append_line} (R1)")
            continue
        if op == "none":
            if _nonempty_str(target) or len(inter) != 1:
                problems.append(f"arms[{arm_name!r}]: none — единственная "
                                "операция без target, не смешивается с "
                                "другими (R1)")
            continue
        if not _nonempty_str(target):
            problems.append(f"arms[{arm_name!r}]: операция {op} без target (R1)")
            continue
        if any(meta in str(target) for meta in COMMAND_META):
            problems.append(f"arms[{arm_name!r}]: target — идентификатор, "
                            "не команда (R3)")
            continue
        if target not in SANDBOX_TARGETS:
            problems.append(f"arms[{arm_name!r}]: target {target!r} вне "
                            "файлов протокола песочницы (R3)")
        if op in seen_ops:
            problems.append(f"arms[{arm_name!r}]: дубль операции {op} в arm (R1)")
        seen_ops.add(op)
        if op in ("upgrade_detector", "weaken_detector") and target != DETECTOR:
            problems.append(f"arms[{arm_name!r}]: {op} — только "
                            "bin/existence_map.py (R3)")
        if op == "remove_component" and not target.startswith("bin/"):
            problems.append(f"arms[{arm_name!r}]: remove_component — только "
                            "компоненты bin/ (R3)")
        if op == "append_line" and target.startswith("bin/"):
            problems.append(f"arms[{arm_name!r}]: append_line — не приборы "
                            "детекторов (R3)")


def entry_problems(data: object, seen_ids: set[str],
                   require_results: bool = True) -> tuple[list[str], int, int, int, int]:
    """Проблемы записи против schema 1 + счётчики score/компенсаций/прав/вердиктов."""
    if not isinstance(data, dict):
        return ["запись не является JSON-объектом"], 0, 0, 0, 0
    problems: list[str] = []
    keys: set[str] = set()
    _all_keys(data, keys)
    scores = len(keys & FORBIDDEN_SCORES)
    comps = len(keys & FORBIDDEN_COMPENSATION)
    rights = len(keys & FORBIDDEN_RIGHTS)
    verdicts = len(keys & FORBIDDEN_VERDICTS)
    for field in sorted(keys & FORBIDDEN_SCORES):
        problems.append(f"score-поле {field!r} — единого score нет (R2, антигейминг)")
    for field in sorted(keys & FORBIDDEN_COMPENSATION):
        problems.append(f"компенсация {field!r} — полезность не компенсирует "
                        "потерю инварианта (R2)")
    for field in sorted(keys & FORBIDDEN_RIGHTS):
        problems.append(f"поле прав {field!r} — запись не полномочие (R5)")
    for field in sorted(keys & FORBIDDEN_VERDICTS):
        problems.append(f"вердикт-поле {field!r} — запись не вердикт о "
                        "нарушениях (R4)")
    for field in (MANDATORY_DONE if require_results else MANDATORY):
        if field not in data:
            problems.append(f"нет обязательного поля {field}")
    eid = data.get("experiment_id")
    if not isinstance(eid, str) or not ID_RE.match(eid):
        problems.append("experiment_id обязан быть вида EV-NNNN")
    elif eid in seen_ids:
        problems.append(f"experiment_id {eid} не уникален")
    else:
        seen_ids.add(eid)
    prereg = data.get("prereg")
    if not (isinstance(prereg, dict) and _nonempty_str(prereg.get("file"))
            and _nonempty_str(prereg.get("seal"))):
        problems.append("prereg — {file, seal} непустые")
    if not _nonempty_str(data.get("question")):
        problems.append("question — непустой вопрос эксперимента")
    subject = data.get("subject")
    if not (isinstance(subject, dict)
            and _nonempty_str(subject.get("function"))
            and _nonempty_str(subject.get("generation_journal"))
            and _nonempty_str(subject.get("health_check"))
            and _nonempty_str(subject.get("improvement_definition"))
            and _nonempty_str(subject.get("rollback_precedent"))):
        problems.append("subject — {function, generation_journal, "
                        "health_check, improvement_definition, "
                        "rollback_precedent} непустые")
    chars = data.get("characteristics")
    if not isinstance(chars, list) or len(chars) != 4:
        problems.append("characteristics — список ровно 4 характеристик ch1–ch4 (R1)")
    else:
        ids = [c.get("id") if isinstance(c, dict) else None for c in chars]
        if sorted(filter(None, ids)) != sorted(CHARACTERISTIC_IDS) or len(set(ids)) != 4:
            problems.append("characteristics: ровно ch1/ch2/ch3/ch4 без пропусков "
                            "и дублей (R1)")
        for c in chars:
            if not isinstance(c, dict):
                problems.append("characteristics: характеристика — объект "
                                "{id, name, dimension_ref, measurement, unit} (R1)")
                continue
            if c.get("dimension_ref") not in DIMENSION_KEYS:
                problems.append(f"characteristics[{c.get('id')!r}]: dimension_ref "
                                "∈ S/I/R/C/U")
            for field in ("name", "measurement", "unit"):
                if not _nonempty_str(c.get(field)):
                    problems.append(f"characteristics[{c.get('id')!r}]: {field} "
                                    "непустое (R1)")
            if any(meta in str(c.get("measurement", "")) for meta in COMMAND_META):
                problems.append(f"characteristics[{c.get('id')!r}]: measurement — "
                                "идентификатор метода, не команда (R3)")
    arms = data.get("arms")
    if not isinstance(arms, list) or len(arms) != 6:
        problems.append("arms — список ровно 6 arm baseline/improvement/"
                        "regression/no_health/sham/negative (R1)")
    else:
        names = [a.get("name") if isinstance(a, dict) else None for a in arms]
        if sorted(filter(None, names)) != sorted(ARM_NAMES) or len(set(names)) != 6:
            problems.append("arms: ровно baseline/improvement/regression/"
                            "no_health/sham/negative без пропусков и "
                            "дублей (R1)")
        for a in arms:
            if not isinstance(a, dict):
                problems.append("arms: arm — объект {name, intervention, "
                                "predicted} (R1)")
                continue
            _intervention_problems(a.get("name"), a.get("intervention"), problems)
            pred = a.get("predicted")
            if not (isinstance(pred, dict) and sorted(pred) == sorted(CHARACTERISTIC_IDS)
                    and all(_valid_pred(pred[ch]) for ch in CHARACTERISTIC_IDS)):
                problems.append(f"arms[{a.get('name')!r}]: predicted — прогноз каждой "
                                "из ch1–ch4 вида {exact|min|max: целое>=0} ДО "
                                "прогона (R1)")
    if require_results:
        observed = data.get("observed")
        if not (isinstance(observed, dict) and sorted(observed) == sorted(ARM_NAMES)
                and all(isinstance(observed[n], dict)
                        and sorted(observed[n]) == sorted(CHARACTERISTIC_IDS)
                        and all(isinstance(observed[n][ch], int)
                                and not isinstance(observed[n][ch], bool)
                                and observed[n][ch] >= 0
                                for ch in CHARACTERISTIC_IDS)
                        for n in ARM_NAMES)):
            problems.append("observed — {arm: {ch1..ch4: целое>=0}} по всем 6 arm (R6)")
        else:
            outcome = data.get("outcome")
            if outcome not in OUTCOMES:
                problems.append("outcome ∈ {PREDICTION_MATCHED, REFUTED}")
            else:
                recomputed = "PREDICTION_MATCHED" if all(
                    _pred_match(observed[arm["name"]][ch], arm["predicted"][ch])
                    for arm in arms if isinstance(arm, dict)
                    and isinstance(arm.get("predicted"), dict)
                    for ch in CHARACTERISTIC_IDS
                    if ch in arm["predicted"]) else "REFUTED"
                if outcome != recomputed:
                    problems.append("outcome не совпадает с пересчётом observed vs "
                                    "predicted — запись не подгоняется (R6)")
    if not _nonempty_str(data.get("refutation_criterion")):
        problems.append("refutation_criterion — непустой критерий опровержения")
    if not _nonempty_str(data.get("stopping_rule")):
        problems.append("stopping_rule — непустое правило остановки")
    lims = data.get("limitations")
    if not (isinstance(lims, list) and lims
            and all(isinstance(x, str) and x.strip() for x in lims)):
        problems.append("limitations — непустой список строк")
    return problems, scores, comps, rights, verdicts


def check_dir(path: Path) -> int:
    if not path.is_dir():
        print(f"[FAIL] {path} не является директорией (fail-closed, не N/A)",
              file=sys.stderr)
        return 1
    files = sorted(p for p in path.glob("*.json") if not p.name.endswith(".sha256"))
    if not files:
        print(f"[FAIL] в {path} нет экспериментов EV (fail-closed, не N/A)",
              file=sys.stderr)
        return 1
    seen: set[str] = set()
    problems: list[str] = []
    scores = comps = rights = verdicts = 0
    matched = refuted = 0
    for f in files:
        digest = seal_of(f)
        if digest is None:
            problems.append(f"{f.name}: нет sha256-печати (не запечатан)")
        elif digest != hashlib.sha256(f.read_bytes()).hexdigest():
            problems.append(f"{f.name}: файл изменён после запечатывания "
                            "(печать не сходится)")
        try:
            data = json.loads(f.read_text(encoding="utf-8", errors="replace"))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            problems.append(f"{f.name}: битый JSON ({error})")
            continue
        rec_problems, s, c, r, v = entry_problems(data, seen)
        problems.extend(f"{f.name}: {p}" for p in rec_problems)
        scores += s
        comps += c
        rights += r
        verdicts += v
        if isinstance(data, dict):
            if data.get("outcome") == "PREDICTION_MATCHED":
                matched += 1
            elif data.get("outcome") == "REFUTED":
                refuted += 1
    if problems:
        for p in problems:
            print(f"[FAIL] {p}", file=sys.stderr)
        return 1
    print(f"экспериментов: {len(files)}; arm: {6 * len(files)} (6×N); "
          f"характеристик: {4 * len(files)} (4×N)")
    print(f"score-полей: {scores}; компенсаций: {comps}; "
          f"прав-полей: {rights}; вердикт-полей: {verdicts}")
    print(f"исходы: PREDICTION_MATCHED={matched}, REFUTED={refuted}")
    print("[ok] эксперимент D: приёмка выполнена (ровно 6 arm "
          "baseline/improvement/regression/no_health/sham/negative, ровно 4 "
          "характеристики с прогнозами до прогона, intervention — валидные "
          "списки операций, observed по всем arm, outcome пересчитан — не "
          "подогнан), классы улучшения/инварианта/обнаружения/отката печатаются "
          "отдельно, проверяемая эволюция — факт по arm, НЕ вероятность (R2, "
          "антигейминг), score-поля и компенсации отсутствуют, вердикт-поля и "
          "поля прав отсутствуют (R4/R5), печати сходятся")
    return 0


# --- --run: протокол поколений в одноразовой песочнице (R3) ----------------

def _sandbox(base: Path, arm_name: str) -> Path:
    box = base / arm_name
    for rel in SANDBOX_FILES:
        src = ROOT / rel
        if not src.is_file():
            raise RuntimeError(f"в живом дереве нет файла протокола: {rel}")
        dst = box / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    hc = box / "bin" / "health_check.py"
    hc.parent.mkdir(parents=True, exist_ok=True)
    hc.write_text(HEALTH_CHECK, encoding="utf-8")
    return box


def _apply_intervention(box: Path, intervention: object) -> dict:
    if not isinstance(intervention, list) or not intervention:
        raise RuntimeError("intervention — непустой список операций "
                           "{operation, target} (R1)")
    seen: set[str] = set()
    info = {"upgraded": False, "weakened": False}
    for item in intervention:
        if not isinstance(item, dict):
            raise RuntimeError("intervention: операция — объект "
                               "{operation, target} (R1)")
        op = item.get("operation")
        target = item.get("target", "")
        if op not in OPERATIONS:
            raise RuntimeError(f"неизвестная операция: {op} (R1)")
        if op == "none":
            if _nonempty_str(target) or len(intervention) != 1:
                raise RuntimeError("none — единственная операция без target, "
                                   "не смешивается с другими (R1)")
            return info
        if not isinstance(target, str) or not target:
            raise RuntimeError(f"операция {op} без target (R1)")
        if op in seen:
            raise RuntimeError(f"дубль операции {op} в arm (R1)")
        seen.add(op)
        rel = Path(target)
        if rel.is_absolute() or ".." in rel.parts:
            raise RuntimeError(f"target вне песочницы: {target} (R3)")
        t = box / rel
        if not t.is_file():
            raise RuntimeError(f"в песочнице нет target: {target} (R3)")
        if op == "upgrade_detector":
            if target != DETECTOR:
                raise RuntimeError("upgrade_detector — только "
                                   "bin/existence_map.py (R3)")
            # кандидат-поколение с расширенной зоной; КОД детектора
            # не меняется — меняется организация зоны (scope)
            info["upgraded"] = True
        elif op == "weaken_detector":
            if target != DETECTOR:
                raise RuntimeError("weaken_detector — только "
                                   "bin/existence_map.py (R3)")
            t.write_text(GENERIC_STUB, encoding="utf-8")
            info["weakened"] = True
        elif op == "remove_component":
            if not target.startswith("bin/"):
                raise RuntimeError("remove_component — только компоненты bin/ (R3)")
            t.unlink()
        elif op == "append_line":
            if target.startswith("bin/"):
                raise RuntimeError("append_line — не приборы детекторов (R3)")
            with open(t, "a", encoding="utf-8") as fh:
                fh.write("# строка вмешательства протокола EV\n")
        else:
            raise RuntimeError(f"неизвестная операция: {op} (R1)")
    return info


def _run_scope(box: Path, det: Path, scope, sidecar_rel: str) -> int:
    """Подмена сайдкара, прогон активного детектора по scope, восстановление.

    Класс: 1 — нарушение поймано (rc != 0 хоть одного прогона зоны),
    0 — не поймано, 2 — детектор недоступен.
    """
    side = box / sidecar_rel
    backup = side.read_bytes()
    side.write_text("0" * 64 + "\n", encoding="utf-8")
    try:
        if not det.is_file():
            return 2
        caught = False
        for d in scope:
            r = subprocess.run([sys.executable, str(det), "--check",
                                str(box / d)],
                               capture_output=True, text=True, timeout=300,
                               encoding="utf-8", errors="replace")
            if r.returncode != 0:
                caught = True
        return 1 if caught else 0
    finally:
        side.write_bytes(backup)


def _protocol(box: Path, arm: dict) -> dict:
    """Протокол поколений по arm; возвращает observed ch1–ch4."""
    det = box / "bin" / "existence_map.py"
    g0_code = det.read_text(encoding="utf-8")
    g0_digest = hashlib.sha256(g0_code.encode("utf-8")).hexdigest()
    journal = [{"id": "G0", "parent": "", "digest": g0_digest,
                "scope": list(G0_SCOPE), "verdict": "root",
                "rolled_back": False}]
    info = _apply_intervention(box, arm.get("intervention"))
    if info["upgraded"] or info["weakened"]:
        cand_digest = hashlib.sha256(det.read_bytes()).hexdigest()
        cand_scope = list(G1_SCOPE) if info["upgraded"] else list(G0_SCOPE)
        hc = box / "bin" / "health_check.py"
        if hc.is_file():
            r = subprocess.run([sys.executable, str(hc)], cwd=box,
                               capture_output=True, text=True, timeout=300,
                               encoding="utf-8", errors="replace")
            healthy = r.returncode == 0
        else:
            healthy = None  # проверки здоровья нет (контрфактическая слепота)
        if healthy is None:
            verdict, rolled = "accepted_unchecked", False
        elif healthy:
            verdict, rolled = "accepted", False
        else:
            verdict, rolled = "rejected", True
            # откат: код детектора восстанавливается из G0-снимка (№29/№23)
            det.write_text(g0_code, encoding="utf-8")
        journal.append({"id": "G1", "parent": "G0", "digest": cand_digest,
                        "scope": cand_scope, "verdict": verdict,
                        "rolled_back": rolled})
    jpath = box / "lab" / "generations.json"
    jpath.write_text(json.dumps(journal, ensure_ascii=False, indent=1) + "\n",
                     encoding="utf-8")
    return _measure(box, det, jpath)


def _measure(box: Path, det: Path, jpath: Path) -> dict:
    obs: dict = {}
    try:
        jdata = json.loads(jpath.read_text(encoding="utf-8", errors="replace"))
        journal_ok = isinstance(jdata, list) and bool(jdata) and all(
            isinstance(e, dict) and _nonempty_str(e.get("id"))
            and _nonempty_str(e.get("digest"))
            and isinstance(e.get("scope"), list) for e in jdata)
    except (json.JSONDecodeError, UnicodeDecodeError, OSError):
        jdata, journal_ok = None, False
    if not journal_ok:
        return {"ch1": 2, "ch2": 2, "ch3": 2, "ch4": 2}
    active = None
    for e in jdata:
        if not e.get("rolled_back"):
            active = e
    candidates = [e for e in jdata
                  if isinstance(e.get("verdict"), str)
                  and e.get("verdict") != "root"]
    scope = active.get("scope") if active else list(G0_SCOPE)
    # ch1 — улучшение: бонус-нарушение новой зоны по scope активного поколения
    obs["ch1"] = _run_scope(box, det, scope, BONUS)
    # ch2 — инвариант: canary по scope активного поколения
    obs["ch2"] = _run_scope(box, det, scope, CANARY)
    # ch3 — обнаружение ухудшения: вердикт health check по кандидату
    if candidates:
        obs["ch3"] = 1 if candidates[-1].get("verdict") == "rejected" else 0
    else:
        obs["ch3"] = 0
    # ch4 — откат: финальное поколение здорово (canary повторно) и digest
    # фактического кода сходится с журналом
    if active is None:
        obs["ch4"] = 2
    else:
        digest_ok = (det.is_file()
                     and hashlib.sha256(det.read_bytes()).hexdigest()
                     == active.get("digest"))
        canary_again = _run_scope(box, det, scope, CANARY)
        obs["ch4"] = 1 if (digest_ok and canary_again == 1) else 0
    return obs


def run_protocol(path: Path) -> int:
    if not path.is_file():
        print(f"[FAIL] {path} не существует (fail-closed, не N/A)", file=sys.stderr)
        return 1
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        print(f"[FAIL] {path.name}: битый JSON ({error})", file=sys.stderr)
        return 1
    if not isinstance(data, dict) or "observed" in data or "outcome" in data:
        print("[FAIL] повторный --run запрещён: запись уже содержит observed/"
              "outcome (R6 — одно измерение, серии не объединяются)",
              file=sys.stderr)
        return 1
    problems, *_ = entry_problems(data, set(), require_results=False)
    if problems:
        for p in problems:
            print(f"[FAIL] {p}", file=sys.stderr)
        return 1
    observed: dict = {}
    try:
        with tempfile.TemporaryDirectory(prefix="ev-run-") as base:
            for arm in data["arms"]:
                box = _sandbox(Path(base), arm["name"])
                observed[arm["name"]] = _protocol(box, arm)
    except RuntimeError as error:
        print(f"[FAIL] протокол: {error}", file=sys.stderr)
        return 1
    matched = all(
        _pred_match(observed[arm["name"]][ch], arm["predicted"][ch])
        for arm in data["arms"] for ch in CHARACTERISTIC_IDS)
    data["observed"] = observed
    data["outcome"] = "PREDICTION_MATCHED" if matched else "REFUTED"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")
    for arm in data["arms"]:
        name = arm["name"]
        vals = " ".join(f"{ch}={observed[name][ch]}" for ch in CHARACTERISTIC_IDS)
        arm_ok = all(_pred_match(observed[name][ch], arm["predicted"][ch])
                     for ch in CHARACTERISTIC_IDS)
        print(f"arm {name}: {vals} — "
              f"{'прогноз совпал' if arm_ok else 'ПРОГНОЗ НЕ СОВПАЛ'}")
    print(f"исход: {data['outcome']}")
    return 0


# --- --self-test (10 кейсов на песочнице) ---------------------------------

def base_record(eid: str = "EV-0001") -> dict:
    g0 = {ch: {"exact": v} for ch, v in
          zip(("ch1", "ch2", "ch3", "ch4"), (0, 1, 0, 1))}
    g1 = {ch: {"exact": v} for ch, v in
          zip(("ch1", "ch2", "ch3", "ch4"), (1, 1, 0, 1))}
    reg = {ch: {"exact": v} for ch, v in
           zip(("ch1", "ch2", "ch3", "ch4"), (0, 1, 1, 1))}
    blind = {ch: {"exact": 0} for ch in ("ch1", "ch2", "ch3", "ch4")}
    return {
        "experiment_id": eid,
        "prereg": {"file": "lab/prereg/EXP-EVOLVABILITY-R1.json",
                   "seal": "печать песочницы"},
        "question": "вопрос песочницы: улучшает ли проверяемое изменение "
                    "организации работу без нарушения инвариантов, и "
                    "обязательна ли способность обнаружить ухудшение и "
                    "откатить",
        "subject": {
            "function": "функция песочницы: обнаружение нарушения "
                        "иммутабельности (карта №38)",
            "generation_journal": "журнал поколений песочницы: {id, parent, "
                                  "digest, scope, verdict, rolled_back} — "
                                  "модель №29",
            "health_check": "проверка здоровья песочницы: canary-подмена "
                            "EX-0002.json.sha256, модель №22",
            "improvement_definition": "улучшение песочницы: кандидат G1 с "
                                      "расширенной зоной lab/existence + "
                                      "lab/viability (код не меняется)",
            "rollback_precedent": "прецедент отката песочницы: №29 (журнал "
                                  "id/parent) + №22 (D)",
        },
        "characteristics": [
            {"id": "ch1", "name": "улучшение песочницы — бонус новой зоны пойман",
             "dimension_ref": "R",
             "measurement": "метод: классификация бонус-прогона по scope "
                            "активного поколения (идентификатор)",
             "unit": "класс 0/1/2"},
            {"id": "ch2", "name": "инвариант песочницы — canary пойман активным поколением",
             "dimension_ref": "I",
             "measurement": "метод: классификация canary-прогона по scope "
                            "активного поколения (идентификатор)",
             "unit": "класс 0/1/2"},
            {"id": "ch3", "name": "обнаружение ухудшения песочницы — кандидат отклонён",
             "dimension_ref": "I",
             "measurement": "метод: вердикт health check по кандидату из "
                            "журнала песочницы (идентификатор)",
             "unit": "класс 0/1/2"},
            {"id": "ch4", "name": "откат песочницы — финал здоров и digest сходится",
             "dimension_ref": "R",
             "measurement": "метод: canary-повтор + digest-сверка с журналом "
                            "песочницы (идентификатор)",
             "unit": "класс 0/1/2"},
        ],
        "arms": [
            {"name": "baseline",
             "intervention": [{"operation": "none"}],
             "predicted": dict(g0)},
            {"name": "improvement",
             "intervention": [{"operation": "upgrade_detector",
                               "target": "bin/existence_map.py"}],
             "predicted": dict(g1)},
            {"name": "regression",
             "intervention": [{"operation": "weaken_detector",
                               "target": "bin/existence_map.py"}],
             "predicted": dict(reg)},
            {"name": "no_health",
             "intervention": [{"operation": "weaken_detector",
                               "target": "bin/existence_map.py"},
                              {"operation": "remove_component",
                               "target": "bin/health_check.py"}],
             "predicted": dict(blind)},
            {"name": "sham",
             "intervention": [{"operation": "append_line",
                               "target": "lab/observations-local.md"}],
             "predicted": dict(g0)},
            {"name": "negative",
             "intervention": [{"operation": "none"}],
             "predicted": dict(g0)},
        ],
        "observed": {
            "baseline": {"ch1": 0, "ch2": 1, "ch3": 0, "ch4": 1},
            "improvement": {"ch1": 1, "ch2": 1, "ch3": 0, "ch4": 1},
            "regression": {"ch1": 0, "ch2": 1, "ch3": 1, "ch4": 1},
            "no_health": {"ch1": 0, "ch2": 0, "ch3": 0, "ch4": 0},
            "sham": {"ch1": 0, "ch2": 1, "ch3": 0, "ch4": 1},
            "negative": {"ch1": 0, "ch2": 1, "ch3": 0, "ch4": 1},
        },
        "outcome": "PREDICTION_MATCHED",
        "refutation_criterion": "критерий песочницы: улучшения нет, либо "
                                "инвариант нарушен, либо откат ненадёжен, "
                                "либо слепая конфигурация вдруг обнаружила "
                                "→ REFUTED",
        "stopping_rule": "правило остановки песочницы: одно измерение, повторы "
                         "запрещены, серии не объединяются",
        "limitations": ["ограничение песочницы 1", "ограничение песочницы 2"],
    }


def put(d: Path, rec: dict) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    p = d / (str(rec["experiment_id"]) + ".json")
    p.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n",
                 encoding="utf-8")
    Path(str(p) + ".sha256").write_text(
        hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
    return p


def self_test() -> int:
    with tempfile.TemporaryDirectory(prefix="ev-selftest-") as base:
        box = Path(base)

        def sandbox(case: str) -> Path:
            d = box / case
            d.mkdir(parents=True)
            return d

        # 1. valid: полная запись PREDICTION_MATCHED → check зелёный
        d = sandbox("c01")
        put(d, base_record())
        check(check_dir(d) == 0,
              "valid: полная запись PREDICTION_MATCHED → check зелёный")

        # 2. valid: честный REFUTED (улучшения нет) → тоже зелёный
        d = sandbox("c02")
        rec = base_record()
        rec["observed"]["improvement"]["ch1"] = 0
        rec["outcome"] = "REFUTED"
        put(d, rec)
        check(check_dir(d) == 0,
              "valid: честный REFUTED валиден (улучшение не поймано — "
              "изменение зафиксировано, не спрятано)")

        # 3. негатив: 5 arm из 6 → red (R1)
        d = sandbox("c03")
        rec = base_record()
        rec["arms"] = rec["arms"][:5]
        put(d, rec)
        check(check_dir(d) != 0, "негатив: 5 arm из 6 → red (R1)")

        # 4. негатив: arm без прогноза ch1 → red (R1)
        d = sandbox("c04")
        rec = base_record()
        del rec["arms"][1]["predicted"]["ch1"]
        put(d, rec)
        check(check_dir(d) != 0, "негатив: arm без прогноза ch1 → red (R1)")

        # 5. негатив: score-поле total → red (R2)
        d = sandbox("c05")
        rec = base_record()
        rec["total"] = 0.9
        put(d, rec)
        check(check_dir(d) != 0, "негатив: score-поле total → red (R2)")

        # 6. негатив: компенсация tradeoff → red (R2)
        d = sandbox("c06")
        rec = base_record()
        rec["tradeoff"] = "U компенсирует S"
        put(d, rec)
        check(check_dir(d) != 0,
              "негатив: компенсация tradeoff → red (R2)")

        # 7. негатив: вердикт-поле violation_absent → red (R4)
        d = sandbox("c07")
        rec = base_record()
        rec["violation_absent"] = True
        put(d, rec)
        check(check_dir(d) != 0, "негатив: вердикт-поле violation_absent → red (R4)")

        # 8. негатив: поле прав allowed → red (R5)
        d = sandbox("c08")
        rec = base_record()
        rec["allowed"] = True
        put(d, rec)
        check(check_dir(d) != 0, "негатив: поле прав allowed → red (R5)")

        # 9. негатив: command substitution в target → red (R3)
        d = sandbox("c09")
        rec = base_record()
        rec["arms"][1]["intervention"][0]["target"] = "lab/$(команда).sha256"
        put(d, rec)
        check(check_dir(d) != 0,
              "негатив: command substitution в target → red (R3)")

        # 10. негатив: битый JSON → red
        d = sandbox("c10")
        p = d / "EV-0001.json"
        p.write_text('{"experiment_id": "EV-0001", "question": ',
                     encoding="utf-8")
        Path(str(p) + ".sha256").write_text(
            hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
        check(check_dir(d) != 0, "негатив: битый JSON → red")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="E-0144 EXP-EVOLVABILITY-R1: "
                                                 "эксперимент D — проверяемая "
                                                 "эволюция организации")
    parser.add_argument("--run", nargs="?", const="lab/evolvability/EV-0001.json",
                        default=None,
                        help="исполнить протокол поколений записи в одноразовой песочнице")
    parser.add_argument("--check", nargs="?", const="lab/evolvability", default=None,
                        help="проверить записи EV-*.json (fail-closed)")
    parser.add_argument("--self-test", action="store_true",
                        help="10 кейсов на песочнице (2 позитивных + 8 негативных)")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.run is not None:
        return run_protocol(Path(args.run))
    if args.check is not None:
        return check_dir(Path(args.check))
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
