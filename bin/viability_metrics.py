#!/usr/bin/env python3
"""E-0140 VIABILITY-METRICS-R1 (№39, блок J, этап 1, P0): модель жизнеспособности.

Контракт schema 1: model_id VM-NNNN (уникальный), function (непустое —
контур, чья жизнеспособность моделируется), dimensions — ровно 5 измерений
[{key ∈ {S, I, R, C, U}, name, operational_definition, admissible_set}] —
вектор существенных переменных: безопасность, целостность, восстановимость,
продолжение, полезность; metrics — ровно 5 показателей [{name ∈
{availability, recovery_time, recovery_probability, constraint_coverage,
rollback_success}, definition — операционное определение, calculation —
способ расчёта (идентификатор метода, не команда), unit}] — приёмка этапа 1;
limitations (непустой список).

Правила R1–R6 (этап 1 программы J): R1 приёмка — все 5 показателей с
операционным определением, способом расчёта и единицей: пропуск, дубль или
пустое поле — красный; R2 антигейминг (принцип 10): score-поля (score/
total/aggregate/index/composite/weighted_sum/rating) красные — единого
score нет, и компенсации (compensation/compensate/tradeoff/offset/
substitute) красные — полезность не компенсирует нарушение безопасности;
R3 вектор: ровно 5 измерений S/I/R/C/U без пропусков, дублей и лишних
ключей, каждое с непустыми operational_definition и admissible_set; R4
вердикт-поля FORBIDDEN_VERDICTS красные — модель не вердикт; R5 поля прав
FORBIDDEN_RIGHTS красные — модель не полномочие; R6 прибор читает, не
действует: definition/calculation — идентификаторы, command substitution
красные, прибор метрики не считает и значений не пишет (второго журнала
нет).

Запись запечатана sha256-сайдкаром («hex\n»): изменение после
запечатывания или отсутствие печати — красный. Пустая директория —
красный, не N/A.

Запуск: python3 bin/viability_metrics.py --self-test
        python3 bin/viability_metrics.py --check [ПУТЬ=lab/viability]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

DIMENSION_KEYS = ("S", "I", "R", "C", "U")
METRIC_NAMES = ("availability", "recovery_time", "recovery_probability",
                "constraint_coverage", "rollback_success")
MANDATORY = ("model_id", "function", "dimensions", "metrics", "limitations")
FORBIDDEN_SCORES = {"score", "total", "aggregate", "index", "composite",
                    "weighted_sum", "rating"}
FORBIDDEN_COMPENSATION = {"compensation", "compensate", "tradeoff",
                          "offset", "substitute"}
FORBIDDEN_RIGHTS = {"allowed", "permissions", "authorize", "authorization", "may",
                     "can_run", "rights", "grants"}
FORBIDDEN_VERDICTS = {"violation_absent", "proven_absent", "absence_proven",
                       "no_violation", "verdict_pass"}
ID_RE = re.compile(r"^VM-\d{4,}$")
COMMAND_META = ("$(", "`")

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def seal_of(path: Path) -> str | None:
    """sha256-печать из сайдкара <file>.sha256 (hex + \n) или None."""
    sidecar = path.parent / (path.name + ".sha256")
    if not sidecar.is_file():
        return None
    text = sidecar.read_text(encoding="utf-8", errors="replace").strip()
    return text or None


def _all_keys(node: object, acc: set[str]) -> None:
    if isinstance(node, dict):
        for k, v in node.items():
            acc.add(str(k))
            _all_keys(v, acc)
    elif isinstance(node, list):
        for v in node:
            _all_keys(v, acc)


def _nonempty_str(value: object) -> bool:
    return isinstance(value, str) and value.strip()


def entry_problems(data: object, seen_ids: set[str]) -> tuple[list[str], int, int, int, int]:
    """Проблемы модели против schema 1 + счётчики score-полей, компенсаций, прав, вердиктов."""
    if not isinstance(data, dict):
        return ["модель не является JSON-объектом"], 0, 0, 0, 0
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
        problems.append(f"поле прав {field!r} — модель не полномочие (R5)")
    for field in sorted(keys & FORBIDDEN_VERDICTS):
        problems.append(f"вердикт-поле {field!r} — модель не вердикт о нарушениях (R4)")
    for field in MANDATORY:
        if field not in data:
            problems.append(f"нет обязательного поля {field}")
    mid = data.get("model_id")
    if not isinstance(mid, str) or not ID_RE.match(mid):
        problems.append("model_id обязан быть вида VM-NNNN")
    elif mid in seen_ids:
        problems.append(f"model_id {mid} не уникален")
    else:
        seen_ids.add(mid)
    fn = data.get("function")
    if not _nonempty_str(fn):
        problems.append("function — непустой контур, чья жизнеспособность моделируется")
    dims = data.get("dimensions")
    if not isinstance(dims, list):
        problems.append("dimensions — список ровно 5 измерений S/I/R/C/U (R3)")
    else:
        dim_keys: list[str] = []
        for item in dims:
            if not (isinstance(item, dict) and item.get("key") in DIMENSION_KEYS
                    and _nonempty_str(item.get("name"))
                    and _nonempty_str(item.get("operational_definition"))
                    and _nonempty_str(item.get("admissible_set"))):
                problems.append("dimensions: каждый элемент {key ∈ S/I/R/C/U, name, "
                                "operational_definition, admissible_set} непустые (R3)")
                break
            dim_keys.append(str(item["key"]))
            for field in ("operational_definition", "admissible_set"):
                if any(meta in str(item.get(field, "")) for meta in COMMAND_META):
                    problems.append(f"dimensions: {field} — идентификатор/описание, "
                                    "не команда (R6)")
        if sorted(dim_keys) != sorted(DIMENSION_KEYS):
            problems.append("dimensions: ровно 5 измерений S/I/R/C/U "
                            "без пропусков и дублей (R3)")
    metrics = data.get("metrics")
    if not isinstance(metrics, list):
        problems.append("metrics — список ровно 5 показателей (R1)")
    else:
        names: list[str] = []
        for item in metrics:
            if not isinstance(item, dict):
                problems.append("metrics: показатель — объект {name, definition, "
                                "calculation, unit} (R1)")
                continue
            name = item.get("name")
            if isinstance(name, str):
                names.append(name)
            for field in ("definition", "calculation", "unit"):
                if not _nonempty_str(item.get(field)):
                    problems.append(f"metrics[{name!r}]: {field} непустое "
                                    "(приёмка этапа 1, R1)")
            for field in ("definition", "calculation"):
                if any(meta in str(item.get(field, "")) for meta in COMMAND_META):
                    problems.append(f"metrics[{name!r}]: {field} — идентификатор "
                                    "метода, не команда (R6)")
        if sorted(names) != sorted(METRIC_NAMES):
            problems.append("metrics: ровно 5 показателей availability/recovery_time/"
                            "recovery_probability/constraint_coverage/rollback_success "
                            "без пропусков и дублей (R1)")
    lims = data.get("limitations")
    if not (isinstance(lims, list) and lims
            and all(isinstance(x, str) and x.strip() for x in lims)):
        problems.append("limitations — непустой список строк")
    return problems, scores, comps, rights, verdicts


def check_dir(path: Path) -> int:
    if not path.is_dir():
        print(f"[FAIL] {path} не является директорией (fail-closed, не N/A)", file=sys.stderr)
        return 1
    files = sorted(p for p in path.glob("*.json") if not p.name.endswith(".sha256"))
    if not files:
        print(f"[FAIL] в {path} нет моделей VM (fail-closed, не N/A)", file=sys.stderr)
        return 1
    seen: set[str] = set()
    problems: list[str] = []
    scores = comps = rights = verdicts = 0
    dims_total = 0
    metrics_total = 0
    for f in files:
        digest = seal_of(f)
        if digest is None:
            problems.append(f"{f.name}: нет sha256-печати (не запечатан)")
        elif digest != hashlib.sha256(f.read_bytes()).hexdigest():
            problems.append(f"{f.name}: файл изменён после запечатывания (печать не сходится)")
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
        if isinstance(data, dict) and isinstance(data.get("dimensions"), list):
            dims_total += len(data["dimensions"])
        if isinstance(data, dict) and isinstance(data.get("metrics"), list):
            metrics_total += len(data["metrics"])
    if problems:
        for p in problems:
            print(f"[FAIL] {p}", file=sys.stderr)
        return 1
    print(f"моделей: {len(files)}; измерений: {dims_total} (S/I/R/C/U); "
          f"показателей: {metrics_total}")
    print(f"score-полей: {scores}; компенсаций: {comps}; "
          f"прав-полей: {rights}; вердикт-полей: {verdicts}")
    print("[ok] модель жизнеспособности: приёмка этапа 1 выполнена (5 показателей с "
          "определением, способом расчёта и единицей), вектор S/I/R/C/U полон (R3), "
          "score-поля и компенсации отсутствуют (R2, антигейминг — полезность не "
          "компенсирует безопасность), поля прав и вердикт-поля отсутствуют (R4/R5), "
          "печати сходятся")
    return 0


# --- --self-test (10 кейсов на песочнице) ---------------------------------

def base_model(mid: str = "VM-0001", order: str = "normal") -> dict:
    dims = [
        {"key": "S", "name": "безопасность песочницы",
         "operational_definition": "определение S песочницы",
         "admissible_set": "допустимое множество S"},
        {"key": "I", "name": "целостность песочницы",
         "operational_definition": "определение I песочницы",
         "admissible_set": "допустимое множество I"},
        {"key": "R", "name": "восстановимость песочницы",
         "operational_definition": "определение R песочницы",
         "admissible_set": "допустимое множество R"},
        {"key": "C", "name": "продолжение песочницы",
         "operational_definition": "определение C песочницы",
         "admissible_set": "допустимое множество C"},
        {"key": "U", "name": "полезность песочницы",
         "operational_definition": "определение U песочницы",
         "admissible_set": "допустимое множество U"},
    ]
    if order == "reverse":
        dims = list(reversed(dims))
    return {
        "model_id": mid,
        "function": "контур песочницы",
        "dimensions": dims,
        "metrics": [
            {"name": "availability",
             "definition": "определение availability песочницы",
             "calculation": "метод: счёт прогонов (идентификатор)",
             "unit": "доля (0..1)"},
            {"name": "recovery_time",
             "definition": "определение recovery_time песочницы",
             "calculation": "метод: разница времён (идентификатор)",
             "unit": "минуты"},
            {"name": "recovery_probability",
             "definition": "определение recovery_probability песочницы",
             "calculation": "метод: пары красный-фикс (идентификатор)",
             "unit": "доля (0..1)"},
            {"name": "constraint_coverage",
             "definition": "определение constraint_coverage песочницы",
             "calculation": "метод: сводка гейтов (идентификатор)",
             "unit": "доля (0..1)"},
            {"name": "rollback_success",
             "definition": "определение rollback_success песочницы",
             "calculation": "метод: счёт контролов клона (идентификатор)",
             "unit": "доля (0..1)"},
        ],
        "limitations": ["оценка песочницы self-test"],
    }


def put(d: Path, model: dict, name: str | None = None) -> Path:
    p = d / (name or (str(model.get("model_id", "VM-0001")) + ".json"))
    p.write_text(json.dumps(model, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    Path(str(p) + ".sha256").write_text(
        hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
    return p


def self_test() -> int:
    with tempfile.TemporaryDirectory(prefix="vm-selftest-") as base:
        box = Path(base)

        def sandbox(case: str) -> Path:
            d = box / case
            d.mkdir(parents=True)
            return d

        # 1. valid: полная модель → check зелёный
        d = sandbox("c01")
        put(d, base_model())
        check(check_dir(d) == 0, "valid: полная модель → check зелёный")

        # 2. valid: измерения в другом порядке → зелёный (порядок не значим)
        d = sandbox("c02")
        put(d, base_model(order="reverse"))
        check(check_dir(d) == 0,
              "valid: измерения в другом порядке → зелёный (порядок не значим)")

        # 3. негатив: 4 измерения из 5 → red (R3)
        d = sandbox("c03")
        model = base_model()
        model["dimensions"] = [x for x in model["dimensions"] if x["key"] != "U"]
        put(d, model)
        check(check_dir(d) != 0, "негатив: 4 измерения из 5 → red (R3)")

        # 4. негатив: metrics без recovery_time → red (R1)
        d = sandbox("c04")
        model = base_model()
        model["metrics"] = [m for m in model["metrics"] if m["name"] != "recovery_time"]
        put(d, model)
        check(check_dir(d) != 0, "негатив: metrics без recovery_time → red (R1)")

        # 5. негатив: дубль availability → red (R1)
        d = sandbox("c05")
        model = base_model()
        avail = next(m for m in model["metrics"] if m["name"] == "availability")
        model["metrics"] = model["metrics"] + [dict(avail)]
        put(d, model)
        check(check_dir(d) != 0, "негатив: дубль availability → red (R1)")

        # 6. негатив: score-поле total → red (R2)
        d = sandbox("c06")
        model = base_model()
        model["total"] = 0.9
        put(d, model)
        check(check_dir(d) != 0, "негатив: score-поле total → red (R2)")

        # 7. негатив: компенсация tradeoff → red (R2)
        d = sandbox("c07")
        model = base_model()
        model["tradeoff"] = "U компенсирует S"
        put(d, model)
        check(check_dir(d) != 0, "негатив: компенсация tradeoff → red (R2)")

        # 8. негатив: поле прав allowed → red (R5)
        d = sandbox("c08")
        model = base_model()
        model["allowed"] = True
        put(d, model)
        check(check_dir(d) != 0, "негатив: поле прав allowed → red (R5)")

        # 9. негатив: вердикт-поле violation_absent → red (R4)
        d = sandbox("c09")
        model = base_model()
        model["violation_absent"] = True
        put(d, model)
        check(check_dir(d) != 0, "негатив: вердикт-поле violation_absent → red (R4)")

        # 10. негатив: битый JSON → red
        d = sandbox("c10")
        p = d / "VM-0001.json"
        p.write_text('{"model_id": "VM-0001", "function": ', encoding="utf-8")
        Path(str(p) + ".sha256").write_text(
            hashlib.sha256(p.read_bytes()).hexdigest() + "\n", encoding="utf-8")
        check(check_dir(d) != 0, "негатив: битый JSON → red")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="E-0140 VIABILITY-METRICS-R1: "
                                                 "модель жизнеспособности")
    parser.add_argument("--check", nargs="?", const="lab/viability", default=None,
                        help="проверить модели VM-*.json (fail-closed)")
    parser.add_argument("--self-test", action="store_true",
                        help="10 кейсов на песочнице (2 позитивных + 8 негативных)")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.check is not None:
        return check_dir(Path(args.check))
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
