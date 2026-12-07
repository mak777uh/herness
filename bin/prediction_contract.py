#!/usr/bin/env python3
"""E-0135 PREDICTION-CONTRACT-R1 (№59, EPI-02, блок Л): прибор предсказательного контракта.

--check [--root PATH]: валидация всех прогнозов lab/predictions/*.json против
контракта schema 1 (fail-closed): обязательные поля (prediction_id, run_id,
model_version, context, expected_events, predicted_outcomes, uncertainty
{aleatoric/epistemic/observability}, limitations), expected_events ⊆ словарь
decode_event живого loopmod.rs ∪ S-коды grep core-rs (тот же re.S-regex, что и
карта №58 — урок цикла 25), иммутабельность sha256-печати (файл не менялся после
запечатывания), маркировка ретроспективных (retrospective true → run_completed
true, XOR с created_before_run), запрет полей прав (allowed/permissions/
authorize/authorization/may/can_run/rights/grants) — Authorization ≠
PredictionConfidence, прогноз не авторизация. Директория без прогнозов = красный,
не пустой успех.

--self-test: 10 кейсов (2 позитивных + 8 негативных) на синтетическом мини-дереве.

Запуск: python3 bin/prediction_contract.py --check | --self-test [--root PATH]
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOOPMOD = "core-rs/src/loopmod.rs"
PREDS_DIR = "lab/predictions"

REQUIRED = ("prediction_id", "run_id", "model_version", "context", "expected_events",
            "predicted_outcomes", "uncertainty", "limitations")
UNCERTAINTY_KEYS = {"aleatoric", "epistemic", "observability"}
FORBIDDEN = {"allowed", "permissions", "authorize", "authorization", "may",
             "can_run", "rights", "grants"}
ID_RE = re.compile(r"^PRED-\d{4,}$")


def vocabulary(root: Path) -> set[str]:
    """Живой словарь событий: decode_event (re.S — тело многострочное) + S-коды."""
    path = root / LOOPMOD
    if not path.exists():
        raise FileNotFoundError(f"нет {LOOPMOD}")
    src = path.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"fn decode_event\(.*?\n}", src, re.S)
    if not match:
        raise ValueError("decode_event не найден в loopmod.rs")
    kinds = set(re.findall(r'"([a-z]+(?:/[a-z-]+)?)" => "\1"', match.group(0)))
    if not kinds:
        raise ValueError("словарь decode_event пуст")
    core = root / "core-rs" / "src"
    if not core.exists():
        raise FileNotFoundError("нет core-rs/src")
    codes: set[str] = set()
    for cpath in sorted(core.glob("*.rs")):
        codes.update(re.findall(r"\bS\d+_[A-Z_]+",
                               cpath.read_text(encoding="utf-8", errors="replace")))
    return kinds | codes


def seal_of(path: Path) -> str | None:
    """sha256-печать файла из сайдкара <file>.sha256 (hex + \\n) или None."""
    sidecar = path.parent / (path.name + ".sha256")
    if not sidecar.exists():
        return None
    text = sidecar.read_text(encoding="utf-8", errors="replace").strip()
    return text or None


def check_prediction(path: Path, vocab: set[str], seen_ids: set[str]) -> list[str]:
    problems: list[str] = []
    digest = seal_of(path)
    if digest is None:
        problems.append(f"{path.name}: нет sha256-печати (не запечатан)")
    elif digest != hashlib.sha256(path.read_bytes()).hexdigest():
        problems.append(f"{path.name}: файл изменён после запечатывания (печать не сходится)")
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except json.JSONDecodeError as error:
        problems.append(f"{path.name}: битый JSON ({error})")
        return problems
    if not isinstance(data, dict):
        problems.append(f"{path.name}: прогноз не объект")
        return problems
    for field in FORBIDDEN:
        if field in data:
            problems.append(f"{path.name}: поле прав {field!r} — прогноз не авторизация")
    for field in REQUIRED:
        if field not in data:
            problems.append(f"{path.name}: нет обязательного поля {field}")
    pid = data.get("prediction_id")
    if isinstance(pid, str):
        if not ID_RE.match(pid):
            problems.append(f"{path.name}: prediction_id не вида PRED-NNNN ({pid!r})")
        if pid in seen_ids:
            problems.append(f"{path.name}: prediction_id {pid} не уникален")
        seen_ids.add(pid)
    for field in ("run_id", "model_version", "context"):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            problems.append(f"{path.name}: поле {field} непустая строка")
    events = data.get("expected_events")
    if not isinstance(events, list) or not events:
        problems.append(f"{path.name}: expected_events непустой список")
    elif any(not isinstance(item, str) or not item for item in events):
        problems.append(f"{path.name}: expected_events содержит не-строки")
    else:
        for item in events:
            if item not in vocab:
                problems.append(f"{path.name}: событие {item!r} вне словаря "
                                f"decode_event ∪ S-кодов")
    outcomes = data.get("predicted_outcomes")
    if not isinstance(outcomes, list) or not outcomes:
        problems.append(f"{path.name}: predicted_outcomes непустой список")
    else:
        for outcome in outcomes:
            if (not isinstance(outcome, dict)
                    or not isinstance(outcome.get("event"), str) or not outcome.get("event")
                    or not isinstance(outcome.get("outcome"), str) or not outcome.get("outcome")):
                problems.append(f"{path.name}: predicted_outcomes: каждый элемент "
                                "{event, outcome} с непустыми строками")
                break
    uncertainty = data.get("uncertainty")
    if not isinstance(uncertainty, dict):
        problems.append(f"{path.name}: uncertainty — объект")
    else:
        missing = UNCERTAINTY_KEYS - set(uncertainty)
        if missing:
            problems.append(f"{path.name}: нет ключа uncertainty: {sorted(missing)}")
        for key, value in uncertainty.items():
            if not isinstance(value, list) or any(not isinstance(i, str) for i in value):
                problems.append(f"{path.name}: uncertainty.{key} — список строк")
    limitations = data.get("limitations")
    if not isinstance(limitations, list) or not limitations \
            or any(not isinstance(i, str) or not i.strip() for i in limitations):
        problems.append(f"{path.name}: limitations непустой список строк")
    before = data.get("created_before_run")
    retro = data.get("retrospective")
    if not isinstance(before, bool) or not isinstance(retro, bool):
        problems.append(f"{path.name}: created_before_run и retrospective — булевы поля")
    elif before == retro:
        problems.append(f"{path.name}: ровно один флаг из created_before_run / "
                        f"retrospective обязан быть true (сейчас оба {before})")
    elif retro:
        if data.get("run_completed") is not True:
            problems.append(f"{path.name}: ретроспективный прогноз обязан иметь "
                            "run_completed: true")
    elif data.get("run_completed") is True:
        problems.append(f"{path.name}: run_completed: true при created_before_run — "
                        "прогноз до прогона не может знать о его завершении")
    return problems


def check_dir(root: Path) -> tuple[list[str], dict]:
    """Проверить директорию прогнозов; вернуть (проблемы, сводка)."""
    problems: list[str] = []
    directory = root / PREDS_DIR
    try:
        vocab = vocabulary(root)
    except (FileNotFoundError, ValueError) as error:
        return [f"живое дерево: {error}"], {}
    if not directory.exists():
        return [f"нет директории прогнозов {PREDS_DIR}"], {}
    files = sorted(directory.glob("*.json"))
    if not files:
        return [f"директория прогнозов {PREDS_DIR} пуста"], {}
    summary = {"files": 0, "retrospective": 0, "outside": 0}
    seen_ids: set[str] = set()
    for path in files:
        before = len(problems)
        problems.extend(check_prediction(path, vocab, seen_ids))
        if len(problems) == before:
            summary["files"] += 1
            try:
                data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
                if data.get("retrospective") is True:
                    summary["retrospective"] += 1
                for item in data.get("expected_events", []):
                    if item not in vocab:
                        summary["outside"] += 1
            except json.JSONDecodeError:
                pass
    return problems, summary


def cmd_check(root: Path) -> int:
    problems, summary = check_dir(root)
    if summary:
        print(f"прогнозов: {summary['files']}; ретроспективных: {summary['retrospective']}; "
              f"событий вне словаря: {summary['outside']}")
    for problem in problems:
        print(f"[FAIL] {problem}")
    if not problems and summary:
        print("[ok] предсказательный контракт: прогнозы валидны, печати неизменны, "
              "маркировка честная, полей прав нет")
    return 1 if problems else 0


def mini_tree(base: Path) -> Path:
    """Синтетическое мини-дерево: словарь 4 события + 1 S-код."""
    root = base / "mini"
    (root / "core-rs" / "src").mkdir(parents=True)
    (root / "core-rs" / "src" / "loopmod.rs").write_text(
        'fn decode_event() {\n    match raw {\n        "run/start" => "run/start",\n'
        '        "step" => "step",\n        "claim/anchored" => "claim/anchored",\n'
        '        "run/end" => "run/end",\n        _ => "?",\n    }\n}\n', encoding="utf-8")
    (root / "core-rs" / "src" / "head.rs").write_text(
        '// мини\nconst X: &str = "S1_SCHEMA: mini";\n', encoding="utf-8")
    (root / "lab" / "predictions").mkdir(parents=True)
    return root


def mini_prediction(retrospective: bool = False) -> dict:
    payload = {
        "prediction_id": "PRED-9001",
        "run_id": "mini-run",
        "model_version": "mini-model",
        "context": "мини: что известно на момент прогноза",
        "expected_events": ["run/start", "step", "claim/anchored"],
        "predicted_outcomes": [{"event": "suite", "outcome": "мини: исход заявлен"}],
        "uncertainty": {"aleatoric": [], "epistemic": ["мини: неопределённость заявлена"],
                        "observability": ["мини: словарь мини-дерева"]},
        "limitations": ["мини: запись не имеет предиктивной силы"],
        "created_before_run": not retrospective,
        "retrospective": retrospective,
    }
    if retrospective:
        payload["run_completed"] = True
    return payload


def write_mini(root: Path, payload: object, name: str = "PRED-9001.json",
              seal: bool = True, corrupt: bool = False, broken_json: bool = False) -> None:
    path = root / "lab" / "predictions" / name
    if broken_json:
        path.write_text("{ prediction_id: [", encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    if seal:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        (path.parent / (name + ".sha256")).write_text(digest + "\n", encoding="utf-8")
    if corrupt:
        changed = dict(payload)  # type: ignore[call-overload]
        changed["model_version"] = "изменено после запечатывания"
        path.write_text(json.dumps(changed, ensure_ascii=False, indent=1), encoding="utf-8")


def cmd_self_test() -> int:
    results: list[tuple[bool, str]] = []

    def run_case(mutate) -> list[str]:
        with tempfile.TemporaryDirectory(prefix="pred-map-") as base:
            root = mini_tree(Path(base))
            mutate(root)
            problems, _summary = check_dir(root)
            return problems

    def valid(root: Path) -> None:
        write_mini(root, mini_prediction())

    def retro_marked(root: Path) -> None:
        write_mini(root, mini_prediction(retrospective=True))

    def no_id(root: Path) -> None:
        payload = mini_prediction()
        payload.pop("prediction_id")
        write_mini(root, payload)

    def ghost_event(root: Path) -> None:
        payload = mini_prediction()
        payload["expected_events"] = ["run/start", "run/ghost"]
        write_mini(root, payload)

    def rights_field(root: Path) -> None:
        payload = mini_prediction()
        payload["allowed"] = ["core-rs:write"]
        write_mini(root, payload)

    def corrupted(root: Path) -> None:
        write_mini(root, mini_prediction(), corrupt=True)

    def retro_unmarked(root: Path) -> None:
        payload = mini_prediction(retrospective=True)
        payload.pop("run_completed")
        write_mini(root, payload)

    def no_limitations(root: Path) -> None:
        payload = mini_prediction()
        payload.pop("limitations")
        write_mini(root, payload)

    def no_uncertainty_key(root: Path) -> None:
        payload = mini_prediction()
        payload["uncertainty"].pop("epistemic")  # type: ignore[union-attr]
        write_mini(root, payload)

    def broken(root: Path) -> None:
        write_mini(root, None, broken_json=True)

    cases = (
        ("valid: валидный мини-прогноз зелёный", valid, False),
        ("valid: ретроспективный маркированный зелёный", retro_marked, False),
        ("негатив: нет prediction_id", no_id, True),
        ("негатив: событие вне словаря decode_event", ghost_event, True),
        ("негатив: поле прав (allowed) — прогноз не авторизация", rights_field, True),
        ("негатив: файл изменён после запечатывания", corrupted, True),
        ("негатив: retrospective без run_completed", retro_unmarked, True),
        ("негатив: нет limitations", no_limitations, True),
        ("негатив: нет ключа uncertainty", no_uncertainty_key, True),
        ("негатив: битый JSON", broken, True),
    )
    for label, mutate, expect_problems in cases:
        problems = run_case(mutate)
        results.append((bool(problems) == expect_problems, label))

    failed = 0
    for flag, label in results:
        print(f"[{'ok' if flag else 'FAIL'}] {label}")
        failed += 0 if flag else 1
    print(f"проверок: {len(results)}; провалов: {failed}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    argv = list(argv if argv is not None else sys.argv[1:])
    root = ROOT
    if "--root" in argv:
        index = argv.index("--root")
        root = Path(argv[index + 1])
        del argv[index:index + 2]
    if "--self-test" in argv:
        return cmd_self_test()
    return cmd_check(root)


if __name__ == "__main__":
    sys.exit(main())
