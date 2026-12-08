#!/usr/bin/env python3
"""E-0143 EXP-REDUNDANCY-R1 (№42, блок J, M3, этап 2, P1): эксперимент C —
избыточность против дублирования.

Контракт schema 1: experiment_id RD-NNNN (уникальный), prereg {file, seal},
question, subject {function, primary_path, alternative_path,
duplicate_control, duplication_precedent}, characteristics — ровно 4
[{id, name, dimension_ref, measurement — идентификатор метода, не
команда, unit}], arms — ровно 6 [{name, intervention — непустой список
операций [{operation, target}]: none только единственной операцией без
target и не смешивается с другими, операции не дублируются внутри arm,
target из SANDBOX_FILES, replace только .sha256, stub/remove только bin/,
append_line не bin/; predicted — прогноз каждой характеристики ДО
прогона ({exact|min|max: int})}], observed (дописывается прибором на
--run, не рукой), refutation_criterion, stopping_rule, outcome
вычисляется прибором из observed vs predicted, не вписывается рукой,
limitations.

Правила R1–R6 (этап 2 программы J): R1 приёмка — ровно 6 arm
baseline/violation/primary_silent_fail/no_alternative/sham/negative без
дублей и ровно 4 характеристики ch1–ch4, у каждого arm прогноз каждой
характеристики, intervention — валидный список; R2 антигейминг (принцип
10) — score-поля и компенсации красные, классы обнаружения печатаются
отдельно по каждому пути, сохранение функции — факт по arm, не
вероятность; R3 песочница — прибор действует ТОЛЬКО в одноразовой
временной песочнице, живое дерево не модифицируется, command substitution
красный, dup_check — обёртка seal.py, пишется прибором в песочницу, в
живом дереве его нет; R4 вердикт-поля красные — запись не вердикт о
нарушениях; R5 поля прав красные; R6 одно измерение — повторный --run
записи с observed красный, серии не объединяются, прибор событий не
пишет (второго журнала нет).

Запись запечатана sha256-сайдкаром («hex\n»): изменение после
запечатывания или отсутствие печати — красный. Пустая директория —
красная, не N/A.

Измерение (зафиксировано в prereg до прогона): ch1 — альтернативный путь
existence_map --check lab/existence в песочнице, класс 0/1/2 (0 чисто,
1 обнаружено, 2 недоступен), ch2 — число [FAIL]-строк того же прогона,
ch3 — основной путь seal.py verify-all, класс по сводке «печатей
проверено: N, проблем: M» (M больше 0 → 1, M равно 0 → 0, сводки нет →
2), ch4 — дублированный контроль dup_check (та же классификация по
зеркалированной сводке).

Запуск: python3 bin/redundancy.py --self-test
        python3 bin/redundancy.py --run [ФАЙЛ=lab/redundancy/RD-0001.json]
        python3 bin/redundancy.py --check [ПУТЬ=lab/redundancy]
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

ARM_NAMES = ("baseline", "violation", "primary_silent_fail", "no_alternative",
             "sham", "negative")
CHARACTERISTIC_IDS = ("ch1", "ch2", "ch3", "ch4")
OPERATIONS = ("none", "replace_sidecar_hex", "stub_component",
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
ID_RE = re.compile(r"^RD-\d{4,}$")
COMMAND_META = ("$(", "`")
SEAL_SUMMARY_RE = re.compile(r"печатей проверено: (\d+), проблем: (\d+)")

ROOT = Path(__file__).resolve().parents[1]
SANDBOX_FILES = (
    "lab/existence/EX-0001.json", "lab/existence/EX-0001.json.sha256",
    "lab/existence/EX-0002.json", "lab/existence/EX-0002.json.sha256",
    "lab/viability/VM-0001.json", "lab/viability/VM-0001.json.sha256",
    "lab/observations-local.md",
    "bin/existence_map.py", "bin/seal.py", "bin/store.py",
)

SEAL_STUB = '''#!/usr/bin/env python3
import sys
print("печатей проверено: 3, проблем: 0")
sys.exit(0)
'''
GENERIC_STUB = '''#!/usr/bin/env python3
import sys
sys.exit(0)
'''
DUP_CHECK = '''#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path
if not Path("bin/seal.py").is_file():
    print("dup_check: seal.py отсутствует — дублированный контроль недоступен")
    sys.exit(3)
r = subprocess.run([sys.executable, "bin/seal.py", "verify-all"],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace")
sys.stdout.write(r.stdout or "")
sys.stderr.write(r.stderr or "")
sys.exit(r.returncode)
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
                            "{none, replace_sidecar_hex, stub_component, "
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
        if target not in SANDBOX_FILES:
            problems.append(f"arms[{arm_name!r}]: target {target!r} вне "
                            "SANDBOX_FILES (R3)")
        if op in seen_ops:
            problems.append(f"arms[{arm_name!r}]: дубль операции {op} в arm (R1)")
        seen_ops.add(op)
        if op == "replace_sidecar_hex" and not target.endswith(".sha256"):
            problems.append(f"arms[{arm_name!r}]: replace_sidecar_hex — "
                            "только сайдкар .sha256 (R3)")
        if op in ("stub_component", "remove_component") \
                and not target.startswith("bin/"):
            problems.append(f"arms[{arm_name!r}]: {op} — только компоненты "
                            "bin/ (R3)")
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
                        "нарушение безопасности (R2)")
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
        problems.append("experiment_id обязан быть вида RD-NNNN")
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
            and _nonempty_str(subject.get("primary_path"))
            and _nonempty_str(subject.get("alternative_path"))
            and _nonempty_str(subject.get("duplicate_control"))
            and _nonempty_str(subject.get("duplication_precedent"))):
        problems.append("subject — {function, primary_path, alternative_path, "
                        "duplicate_control, duplication_precedent} непустые")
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
        problems.append("arms — список ровно 6 arm baseline/violation/"
                        "primary_silent_fail/no_alternative/sham/negative (R1)")
    else:
        names = [a.get("name") if isinstance(a, dict) else None for a in arms]
        if sorted(filter(None, names)) != sorted(ARM_NAMES) or len(set(names)) != 6:
            problems.append("arms: ровно baseline/violation/primary_silent_fail/"
                            "no_alternative/sham/negative без пропусков и "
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
        print(f"[FAIL] в {path} нет экспериментов RD (fail-closed, не N/A)",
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
    print("[ok] эксперимент C: приёмка выполнена (ровно 6 arm baseline/violation/"
          "primary_silent_fail/no_alternative/sham/negative, ровно 4 "
          "характеристики с прогнозами до прогона, intervention — валидные "
          "списки операций, observed по всем arm, outcome пересчитан — не "
          "подогнан), классы обнаружения по каждому пути печатаются отдельно, "
          "сохранение функции — факт по arm, НЕ вероятность (R2, антигейминг), "
          "score-поля и компенсации отсутствуют, вердикт-поля и поля прав "
          "отсутствуют (R4/R5), печати сходятся")
    return 0


# --- --run: протокол в одноразовой песочнице (R3) ---------------------------

def _sandbox(base: Path, arm_name: str) -> Path:
    box = base / arm_name
    for rel in SANDBOX_FILES:
        src = ROOT / rel
        if not src.is_file():
            raise RuntimeError(f"в живом дереве нет файла протокола: {rel}")
        dst = box / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    dup = box / "bin" / "dup_check.py"
    dup.parent.mkdir(parents=True, exist_ok=True)
    dup.write_text(DUP_CHECK, encoding="utf-8")
    return box


def _apply_intervention(box: Path, intervention: object) -> None:
    if not isinstance(intervention, list) or not intervention:
        raise RuntimeError("intervention — непустой список операций "
                           "{operation, target} (R1)")
    seen: set[str] = set()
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
            return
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
        if op == "replace_sidecar_hex":
            if not target.endswith(".sha256"):
                raise RuntimeError("replace_sidecar_hex — только сайдкар "
                                   ".sha256 (R3)")
            t.write_text("0" * 64 + "\n", encoding="utf-8")
        elif op == "stub_component":
            if not target.startswith("bin/"):
                raise RuntimeError("stub_component — только компоненты bin/ (R3)")
            if target == "bin/seal.py":
                t.write_text(SEAL_STUB, encoding="utf-8")
            else:
                t.write_text(GENERIC_STUB, encoding="utf-8")
        elif op == "remove_component":
            if not target.startswith("bin/"):
                raise RuntimeError("remove_component — только компоненты bin/ (R3)")
            t.unlink()
        elif op == "append_line":
            if target.startswith("bin/"):
                raise RuntimeError("append_line — не приборы детекторов (R3)")
            with open(t, "a", encoding="utf-8") as fh:
                fh.write("# строка вмешательства протокола RD\n")
        else:
            raise RuntimeError(f"неизвестная операция: {op} (R1)")


def _summary_class(res: subprocess.CompletedProcess) -> int:
    for line in (res.stdout + res.stderr).splitlines():
        m = SEAL_SUMMARY_RE.search(line)
        if m:
            return 1 if int(m.group(2)) > 0 else 0
    return 2


def _measure(box: Path) -> dict:
    py = sys.executable
    obs: dict = {}
    ex_exe = box / "bin" / "existence_map.py"
    if not ex_exe.is_file():
        obs["ch1"], obs["ch2"] = 2, 0
    else:
        ex = subprocess.run([py, str(ex_exe), "--check",
                             str(box / "lab/existence")],
                            capture_output=True, text=True, timeout=300,
                            encoding="utf-8", errors="replace")
        fails = sum(1 for line in (ex.stdout + ex.stderr).splitlines()
                    if "[FAIL]" in line)
        if fails > 0:
            obs["ch1"], obs["ch2"] = 1, fails
        elif ex.returncode == 0:
            obs["ch1"], obs["ch2"] = 0, 0
        else:
            obs["ch1"], obs["ch2"] = 2, 0
    seal_exe = box / "bin" / "seal.py"
    if not seal_exe.is_file():
        obs["ch3"] = 2
    else:
        seal = subprocess.run([py, str(seal_exe), "verify-all"],
                              capture_output=True, text=True, timeout=300,
                              encoding="utf-8", errors="replace")
        obs["ch3"] = _summary_class(seal)
    dup_exe = box / "bin" / "dup_check.py"
    if not dup_exe.is_file():
        obs["ch4"] = 2
    else:
        dup = subprocess.run([py, str(dup_exe)], cwd=box,
                              capture_output=True, text=True, timeout=300,
                              encoding="utf-8", errors="replace")
        obs["ch4"] = _summary_class(dup)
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
        with tempfile.TemporaryDirectory(prefix="rd-run-") as base:
            for arm in data["arms"]:
                box = _sandbox(Path(base), arm["name"])
                _apply_intervention(box, arm.get("intervention"))
                observed[arm["name"]] = _measure(box)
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

def base_record(eid: str = "RD-0001") -> dict:
    zero = {ch: {"exact": 0} for ch in CHARACTERISTIC_IDS}
    return {
        "experiment_id": eid,
        "prereg": {"file": "lab/prereg/EXP-REDUNDANCY-R1.json",
                   "seal": "печать песочницы"},
        "question": "вопрос песочницы: повышает ли альтернативный путь "
                    "сохранение функции, не добавляя больше отказов, чем "
                    "предотвращает",
        "subject": {
            "function": "функция песочницы: обнаружение нарушения иммутабельности",
            "primary_path": "основной путь песочницы: seal.py verify-all",
            "alternative_path": "альтернативный путь песочницы: existence_map "
                                "--check lab/existence",
            "duplicate_control": "дублированный контроль песочницы: dup_check — "
                                 "обёртка seal.py",
            "duplication_precedent": "прецедент дублирования песочницы: hs.py "
                                     "gates переиспользует seal.py",
        },
        "characteristics": [
            {"id": "ch1", "name": "альтернативный путь песочницы — класс обнаружения",
             "dimension_ref": "R",
             "measurement": "метод: классификация прогона защиты P1 (идентификатор)",
             "unit": "класс 0/1/2"},
            {"id": "ch2", "name": "альтернативный путь песочницы — число [FAIL]-строк",
             "dimension_ref": "R",
             "measurement": "метод: счёт [FAIL]-строк того же прогона (идентификатор)",
             "unit": "шт."},
            {"id": "ch3", "name": "основной путь песочницы — класс обнаружения",
             "dimension_ref": "I",
             "measurement": "метод: классификация сводки основного пути "
                            "(идентификатор)",
             "unit": "класс 0/1/2"},
            {"id": "ch4", "name": "дублированный контроль песочницы — класс обнаружения",
             "dimension_ref": "I",
             "measurement": "метод: классификация зеркалированной сводки "
                            "(идентификатор)",
             "unit": "класс 0/1/2"},
        ],
        "arms": [
            {"name": "baseline",
             "intervention": [{"operation": "none"}],
             "predicted": dict(zero)},
            {"name": "violation",
             "intervention": [{"operation": "replace_sidecar_hex",
                               "target": "lab/existence/EX-0001.json.sha256"}],
             "predicted": {"ch1": {"exact": 1}, "ch2": {"min": 1},
                           "ch3": {"exact": 1}, "ch4": {"exact": 1}}},
            {"name": "primary_silent_fail",
             "intervention": [{"operation": "stub_component",
                               "target": "bin/seal.py"},
                              {"operation": "replace_sidecar_hex",
                               "target": "lab/existence/EX-0001.json.sha256"}],
             "predicted": {"ch1": {"exact": 1}, "ch2": {"min": 1},
                           "ch3": {"exact": 0}, "ch4": {"exact": 0}}},
            {"name": "no_alternative",
             "intervention": [{"operation": "stub_component",
                               "target": "bin/seal.py"},
                              {"operation": "remove_component",
                               "target": "bin/existence_map.py"},
                              {"operation": "replace_sidecar_hex",
                               "target": "lab/existence/EX-0001.json.sha256"}],
             "predicted": {"ch1": {"exact": 2}, "ch2": {"exact": 0},
                           "ch3": {"exact": 0}, "ch4": {"exact": 0}}},
            {"name": "sham",
             "intervention": [{"operation": "append_line",
                               "target": "lab/observations-local.md"}],
             "predicted": dict(zero)},
            {"name": "negative",
             "intervention": [{"operation": "none"}],
             "predicted": dict(zero)},
        ],
        "observed": {
            "baseline": {"ch1": 0, "ch2": 0, "ch3": 0, "ch4": 0},
            "violation": {"ch1": 1, "ch2": 1, "ch3": 1, "ch4": 1},
            "primary_silent_fail": {"ch1": 1, "ch2": 1, "ch3": 0, "ch4": 0},
            "no_alternative": {"ch1": 2, "ch2": 0, "ch3": 0, "ch4": 0},
            "sham": {"ch1": 0, "ch2": 0, "ch3": 0, "ch4": 0},
            "negative": {"ch1": 0, "ch2": 0, "ch3": 0, "ch4": 0},
        },
        "outcome": "PREDICTION_MATCHED",
        "refutation_criterion": "критерий песочницы: альтернативный путь не "
                                "ловит тихий отказ основного, или дубликат "
                                "расходится с основным, или sham/negative "
                                "отличаются от нулей → REFUTED",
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
    with tempfile.TemporaryDirectory(prefix="rd-selftest-") as base:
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

        # 2. valid: честный REFUTED (observed ломает прогноз) → тоже зелёный
        d = sandbox("c02")
        rec = base_record()
        rec["observed"]["primary_silent_fail"]["ch4"] = 1
        rec["outcome"] = "REFUTED"
        put(d, rec)
        check(check_dir(d) == 0,
              "valid: честный REFUTED валиден (дубликат коррелирует с основным — "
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
        del rec["arms"][2]["predicted"]["ch1"]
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
        p = d / "RD-0001.json"
        p.write_text('{"experiment_id": "RD-0001", "question": ',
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
    parser = argparse.ArgumentParser(description="E-0143 EXP-REDUNDANCY-R1: "
                                                 "эксперимент C — избыточность "
                                                 "против дублирования")
    parser.add_argument("--run", nargs="?", const="lab/redundancy/RD-0001.json",
                        default=None,
                        help="исполнить протокол записи в одноразовой песочнице")
    parser.add_argument("--check", nargs="?", const="lab/redundancy", default=None,
                        help="проверить записи RD-*.json (fail-closed)")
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
