"""E-0135 PREDICTION-CONTRACT-R1 (№59, EPI-02, блок Л): предсказательный контракт.

RED на baseline 991050f (research/outputs/PREDICTION-CONTRACT-R1-RED.txt, прогноз
prereg — 0/6): все шесть красные отсутствием инструментации среза — прибора
bin/prediction_contract.py нет (проверки песочницы/словаря/иммутабельности/запрета
прав красные fail-closed), манифест 114 не содержит suite.

GREEN 6/6: прибор в дереве (self-test 10/10, 8 негативных пойманы), схема на
песочнице (полный набор полей зелёный, пропуск поля красный), словарь
expected_events ⊆ decode_event живого loopmod.rs (мини-прогноз с run/ghost → red;
тот же re.S-regex, что в №58 — урок цикла 25), иммутабельность (порча запечатанного
файла → red), запрет полей прав (Authorization ≠ PredictionConfidence) +
ретроспективная маркировка (retrospective без run_completed → red), манифест 118
(custom-main).

Структура: def main() + __main__-гейт — контракт custom-main манифеста тестов.

Запуск: python3 tests/test_prediction.py (чистый Python, cargo не нужен).
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "prediction_contract.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=str(cwd), capture_output=True,
                          text=True, timeout=300, encoding="utf-8", errors="replace")


def mini_tree(base: Path) -> Path:
    """Синтетическое мини-дерево: словарь 4 события + 1 S-код (как у прибора №58)."""
    root = base / "mini"
    (root / "core-rs" / "src").mkdir(parents=True)
    (root / "core-rs" / "src" / "loopmod.rs").write_text(
        'fn decode_event() {\n    match raw {\n        "run/start" => "run/start",\n'
        '        "step" => "step",\n        "claim/anchored" => "claim/anchored",\n'
        '        "run/end" => "run/end",\n        _ => "?",\n    }\n}\n', encoding="utf-8")
    (root / "core-rs" / "src" / "head.rs").write_text(
        '// мини\nconst X: &str = "S1_SCHEMA: mini";\n', encoding="utf-8")
    return root


def valid_prediction(retrospective: bool = False) -> dict:
    payload = {
        "prediction_id": "PRED-9001",
        "run_id": "mini-run",
        "model_version": "mini-model",
        "context": "мини: что известно на момент прогноза",
        "expected_events": ["run/start", "step", "claim/anchored"],
        "predicted_outcomes": [{"event": "suite", "outcome": "мини: исход заявлен"}],
        "uncertainty": {"aleatoric": [], "epistemic": ["мини: модель занижала дрейф"],
                        "observability": ["мини: карта №58 ещё не существовала"]},
        "limitations": ["мини: запись не имеет предиктивной силы"],
        "created_before_run": not retrospective,
        "retrospective": retrospective,
    }
    if retrospective:
        payload["run_completed"] = True
    return payload


def write_sealed(directory: Path, name: str, payload: object,
                 seal: bool = True, corrupt: bool = False) -> Path:
    """Записать прогноз + sha256-печать (контракт иммутабельности).

    corrupt=True: печать делается ДО изменения файла — прибор обязан поймать
    расхождение (изменён после запечатывания).
    """
    path = directory / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    if seal:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        (directory / (name + ".sha256")).write_text(digest + "\n", encoding="utf-8")
    if corrupt:
        changed = dict(payload)  # type: ignore[call-overload]
        changed["model_version"] = "изменено после запечатывания"
        path.write_text(json.dumps(changed, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def probe(root: Path) -> subprocess.CompletedProcess:
    return run([str(INSTRUMENT), "--check", "--root", str(root)], root)


def main() -> int:
    # 1. прибор существует; --self-test 10/10 rc=0 (fail-closed)
    if INSTRUMENT.exists():
        proc = run([str(INSTRUMENT), "--self-test"], ROOT)
        ok = proc.returncode == 0 and "проверок: 10; провалов: 0" in proc.stdout
        check(ok, f"прибор prediction_contract.py: self-test 10/10 rc=0 (rc={proc.returncode})")
    else:
        check(False, "прибор bin/prediction_contract.py существует (fail-closed)")

    # 2. схема на песочнице: полный набор полей зелёный, пропуск поля красный
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="pred-suite-") as base:
            root = mini_tree(Path(base))
            good = write_sealed(root / "lab" / "predictions", "PRED-9001.json",
                                valid_prediction())
            ok_full = probe(root).returncode == 0
            broken = valid_prediction()
            broken["prediction_id"] = "PRED-9002"
            broken.pop("model_version")
            write_sealed(root / "lab" / "predictions", "PRED-9002.json", broken)
            ok_missing = probe(root).returncode != 0
            check(ok_full and ok_missing,
                  "схема: полный набор полей зелёный, пропуск поля красный "
                  f"(полный={ok_full}, пропуск={ok_missing})")
    else:
        check(False, "схема песочницы: прибор существует (fail-closed)")

    # 3. словарь: expected_events ⊆ decode_event живого дерева (run/ghost → red)
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="pred-suite-") as base:
            root = mini_tree(Path(base))
            ghost = valid_prediction()
            ghost["expected_events"] = ["run/start", "run/ghost"]
            write_sealed(root / "lab" / "predictions", "PRED-9001.json", ghost)
            ok_ghost = probe(root).returncode != 0
            write_sealed(root / "lab" / "predictions", "PRED-9001.json",
                         valid_prediction())
            ok_vocab = probe(root).returncode == 0
            check(ok_ghost and ok_vocab,
                  "словарь: событие вне decode_event красное, события словаря зелёные "
                  f"(чужое={ok_ghost}, словарь={ok_vocab})")
    else:
        check(False, "словарь expected_events: прибор существует (fail-closed)")

    # 4. иммутабельность: порча запечатанного файла → red (sha256 не сходится)
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="pred-suite-") as base:
            root = mini_tree(Path(base))
            write_sealed(root / "lab" / "predictions", "PRED-9001.json",
                         valid_prediction(), corrupt=True)
            ok_corrupt = probe(root).returncode != 0
        with tempfile.TemporaryDirectory(prefix="pred-suite-") as base:
            root = mini_tree(Path(base))
            write_sealed(root / "lab" / "predictions", "PRED-9001.json",
                         valid_prediction(), seal=False)
            ok_unsealed = probe(root).returncode != 0
            check(ok_corrupt and ok_unsealed,
                  f"иммутабельность: порча запечатанного → red ({ok_corrupt}), "
                  f"без печати → red ({ok_unsealed})")
    else:
        check(False, "иммутабельность: прибор существует (fail-closed)")

    # 5. запрет полей прав + ретроспективная маркировка
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="pred-suite-") as base:
            root = mini_tree(Path(base))
            rights = valid_prediction()
            rights["allowed"] = ["core-rs:write"]  # прогноз не авторизация
            write_sealed(root / "lab" / "predictions", "PRED-9001.json", rights)
            ok_rights = probe(root).returncode != 0
            unmarked = valid_prediction(retrospective=True)
            unmarked.pop("run_completed")
            write_sealed(root / "lab" / "predictions", "PRED-9001.json", unmarked)
            ok_unmarked = probe(root).returncode != 0
            check(ok_rights and ok_unmarked,
                  f"запрет полей прав ({ok_rights}) + ретроспектива без run_completed "
                  f"красная ({ok_unmarked})")
    else:
        check(False, "запрет прав/маркировка: прибор существует (fail-closed)")

    # 6. манифест: suite зарегистрирован (custom-main), 118 Python
    entry = None
    count = None
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entry = next((row for row in data["python"] if row.get("id") == "test_prediction.py"), None)
        count = len(data["python"])
    except (json.JSONDecodeError, KeyError):
        pass
    check(entry is not None and entry.get("runner") == "custom-main"
          and entry.get("minimum_checks") == 6 and count == 118,
          f"манифест: test_prediction.py custom-main minimum_checks 6, Python {count}/118")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
