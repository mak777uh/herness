"""E-0134 OBSERVABILITY-MAP-R1 (№58, EPI-01, блок Л): матрица наблюдаемости.

RED на baseline 9e3a9f0 (research/outputs/OBSERVABILITY-MAP-R1-RED.txt, прогноз
prereg — 0/6): все шесть красные отсутствием инструментации среза — прибора
bin/observability_map.py нет (проверки прибора и песочницы красные, файл
отсутствует, fail-closed), карты lab/tools/observability-map.json нет (словарь
не с чем сверять, MonitoringGap не определён), манифест не содержит suite
(113 без test_observability.py). В отличие от VITRINA-R1, здесь нет красных
«дефектов самого дерева»: наблюдаемость была неявной, а не сломанной — это и
есть исход, который карта обязан сделать явным.

GREEN: 6/6 — прибор в дереве (self-test 10/10, 8 негативных пойманы), словарь
decode_event 16/16 покрыт строками карты (обе стороны), --check rc=0 на живом
дереве (все ссылки разрешимы, S-коды сверены с core-rs), MonitoringGap-честность
(каждый разрыв — объект с reason и source, молчаливых null нет), негативные
контроли прибора в песочнице (битая карта → red), манифест 120 (custom-main).

Структура: def main() + __main__-гейт — контракт custom-main манифеста тестов
(bin/test_manifest.py --check: top-level main() и guard обязательны; урок
VITRINA-R1 — candidate f2ed145 красили все три job статической проверкой).

Запуск: python3 tests/test_observability.py (чистый Python, cargo не нужен).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "observability_map.py"
MAP_PATH = ROOT / "lab" / "tools" / "observability-map.json"
LOOPMOD = ROOT / "core-rs" / "src" / "loopmod.rs"
MANIFEST = ROOT / "tests" / "test-manifest.json"
COLUMNS = ("generated", "journal", "checked", "negative_probe")

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run(args: list[str], cwd: Path = ROOT) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=str(cwd), capture_output=True,
                          text=True, timeout=300, encoding="utf-8", errors="replace")


def vocabulary() -> set[str]:
    """Живой словарь decode_event (тот же regex, что у прибора)."""
    src = LOOPMOD.read_text(encoding="utf-8", errors="replace")
    # re.S: тело decode_event многострочное; без него regex не матчит ни живой
    # loopmod.rs, ни мини-деревья песочницы (дефект прибора+suite, пойман до коммита).
    body = re.search(r"fn decode_event\(.*?\n}", src, re.S).group(0)
    return set(re.findall(r'"([a-z]+(?:/[a-z-]+)?)" => "\1"', body))


def main() -> int:
    # 1. прибор существует; --self-test 10/10 rc=0 (fail-closed)
    if INSTRUMENT.exists():
        probe = run([str(INSTRUMENT), "--self-test"])
        ok = probe.returncode == 0 and "проверок: 10; провалов: 0" in probe.stdout
        check(ok, f"прибор observability_map.py: self-test 10/10 rc=0 (rc={probe.returncode})")
    else:
        check(False, "прибор bin/observability_map.py существует (fail-closed)")

    # 2. словарь decode_event == строкам карты (обе стороны)
    map_ids: set[str] = set()
    if MAP_PATH.exists():
        try:
            data = json.loads(MAP_PATH.read_text(encoding="utf-8"))
            map_ids = {row["id"] for row in data["rows"] if row.get("category") == "journal-event"}
        except (json.JSONDecodeError, KeyError, TypeError):
            map_ids = set()
    try:
        vocab = vocabulary()
        missing = vocab - map_ids
        extra = map_ids - vocab
        # POST-RED (E-0155 JOURNAL-USAGE-R1): словарь событий вырос 13 → 14 —
        # decode_event знает «usage» (типизированный носитель расхода); T37.1 добавил
        # «run/chat» → 15; D-69 добавил «run/direct» → 16; карта получила строки usage/run/chat/run/direct.
        check(len(vocab) == 16 and not missing and not extra,
              f"словарь decode_event 16/16 покрыт картой (в словаре {len(vocab)}, "
              f"нет в карте: {sorted(missing) or '—'}, чужих: {sorted(extra) or '—'})")
    except (FileNotFoundError, AttributeError):
        check(False, "словарь decode_event читается (loopmod.rs на месте)")

    # 3. --check rc=0 на живом дереве (все ссылки разрешимы, S-коды сверены)
    if INSTRUMENT.exists():
        probe = run([str(INSTRUMENT), "--check"])
        check(probe.returncode == 0 and "[ok] карта наблюдаемости" in probe.stdout,
              f"прибор --check rc=0 на живом дереве (rc={probe.returncode})")
    else:
        check(False, "прибор --check зелёный на живом дереве")

    # 4. MonitoringGap-честность: каждый gap — объект {reason, source}; молчаливых null нет
    gaps = 0
    silent = 0
    if MAP_PATH.exists():
        try:
            data = json.loads(MAP_PATH.read_text(encoding="utf-8"))
            for row in data["rows"]:
                for column in COLUMNS:
                    value = row.get(column)
                    if isinstance(value, dict) and value.get("gap") is True \
                            and value.get("reason") and value.get("source"):
                        gaps += 1
                    elif isinstance(value, list) and value:
                        continue
                    else:
                        silent += 1
            instrument_gaps = None
            probe = run([str(INSTRUMENT), "--check"]) if INSTRUMENT.exists() else None
            if probe is not None:
                match = re.search(r"MonitoringGap: (\d+)", probe.stdout)
                instrument_gaps = int(match.group(1)) if match else None
            check(silent == 0 and instrument_gaps == gaps,
                  f"MonitoringGap: все разрывы объявлены (gaps={gaps}, прибор согласен "
                  f"({instrument_gaps}), молчаливых null={silent})")
        except (json.JSONDecodeError, KeyError, TypeError):
            check(False, "карта читается, разрывы считаются")
    else:
        check(False, "MonitoringGap-честность: карта наблюдаемости существует")

    # 5. негативные контроли прибора в песочнице: подложенная битая карта → red
    if INSTRUMENT.exists():
        broken_all = True
        with tempfile.TemporaryDirectory(prefix="obs-suite-") as base:
            base_path = Path(base)
            for label, mutate in (("нет события словаря", "remove_event"),
                                  ("битая ссылка", "dangling"),
                                  ("молчаливый null", "silent_null")):
                sandbox = base_path / label.replace(" ", "_")
                (sandbox / "core-rs" / "src").mkdir(parents=True)
                (sandbox / "core-rs" / "src" / "loopmod.rs").write_text(
                    'fn decode_event() {\n    match raw {\n        "run/start" => "run/start",\n'
                    '        _ => "?",\n    }\n}\n', encoding="utf-8")
                (sandbox / "core-rs" / "src" / "head.rs").write_text(
                    '// мини\nconst X: &str = "S1_SCHEMA: mini";\n', encoding="utf-8")
                scode_row = {"id": "S1_SCHEMA", "category": "refusal-code",
                             "generated": [{"kind": "code", "file": "core-rs/src/head.rs", "marker": "S1_SCHEMA"}],
                             "journal": [{"kind": "code", "file": "core-rs/src/head.rs", "marker": "S1_SCHEMA"}],
                             "checked": [{"kind": "code", "file": "core-rs/src/head.rs", "marker": "S1_SCHEMA"}],
                             "negative_probe": {"gap": True, "reason": "мини", "source": "self-test"}}
                row = {"id": "run/start", "category": "journal-event",
                       "generated": [{"kind": "code", "file": "core-rs/src/loopmod.rs",
                                       "marker": '"run/start" => "run/start"'}],
                       "journal": [{"kind": "code", "file": "core-rs/src/loopmod.rs",
                                    "marker": "fn decode_event"}],
                       "checked": [{"kind": "code", "file": "core-rs/src/loopmod.rs",
                                     "marker": "fn decode_event"}],
                       "negative_probe": [{"kind": "code", "file": "core-rs/src/loopmod.rs",
                                           "marker": "fn decode_event"}]}
                if mutate == "remove_event":
                    row["id"] = "run/ghost"
                elif mutate == "dangling":
                    row["checked"] = [{"kind": "code", "file": "core-rs/src/ghost.rs", "marker": "x"}]
                elif mutate == "silent_null":
                    row["checked"] = []
                map_dir = sandbox / "lab" / "tools"
                map_dir.mkdir(parents=True)
                (map_dir / "observability-map.json").write_text(
                    json.dumps({"schema": 1, "rows": [row, scode_row]}, ensure_ascii=False), encoding="utf-8")
                probe = run([str(INSTRUMENT), "--check", "--root", str(sandbox)])
                broken_all = broken_all and probe.returncode != 0
        check(broken_all, "негативные контроли в песочнице: три вида порчи карты → прибор red")
    else:
        check(False, "негативные контроли прибора (прибор существует)")

    # 6. манифест: suite зарегистрирован (custom-main), 120 Python
    entry = None
    count = None
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entry = next((row for row in data["python"] if row.get("id") == "test_observability.py"), None)
        count = len(data["python"])
    except (json.JSONDecodeError, KeyError):
        pass
    check(entry is not None and entry.get("runner") == "custom-main"
          and entry.get("minimum_checks") == 6 and count == 151,
          f"манифест: test_observability.py custom-main minimum_checks 6, Python {count}/151")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
