"""E-0136 HSJ3-SEQUENCE-DATASET-R1 (№60, EPI-03, блок Л): датасет последовательностей из HSJ3.

RED на baseline 2f5b277 (прогноз prereg — 0/6): все шесть красные отсутствием
инструментации среза — прибора bin/sequence_dataset.py нет, датасетов
lab/datasets/ нет, манифест 115 не содержит suite.

GREEN 6/6: прибор в дереве (self-test 10/10, 8 негативных пойманы), build+check
на песочнице (полный набор полей зелёный, пропуск поля красный), словарь
sequences ⊆ decode_event живого loopmod.rs (чужое событие → red; тот же
re.S-regex, что №58/№59), хеш исходника (порча source после build → red) и
иммутабельность датасета (порча после запечатывания → red), скраб B18 (секрет
в payload не попадает в датасет; секрет в данных датасета → red), манифест 120
(custom-main).

Структура: def main() + __main__-гейт — контракт custom-main манифеста тестов.

Запуск: python3 tests/test_sequence_dataset.py (чистый Python, cargo не нужен).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTRUMENT = ROOT / "bin" / "sequence_dataset.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"

RESULTS: list[tuple[bool, str]] = []

MINI_LOOPMOD = (
    'fn decode_event() {\n    match raw {\n        "run/start" => "run/start",\n'
    '        "step" => "step",\n        "claim/anchored" => "claim/anchored",\n'
    '        "run/end" => "run/end",\n        _ => "?",\n    }\n}\n'
)


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=str(cwd), capture_output=True,
                          text=True, timeout=300, encoding="utf-8", errors="replace")


def mini_root(base: Path) -> Path:
    root = base / "mini"
    (root / "core-rs" / "src").mkdir(parents=True)
    (root / "core-rs" / "src" / "loopmod.rs").write_text(MINI_LOOPMOD, encoding="utf-8")
    (root / "lab" / "datasets").mkdir(parents=True)
    (root / "sources").mkdir(parents=True)
    return root


def journal_bytes(events: list[str], *, commit: bool = True) -> bytes:
    out = bytearray(b"HSJ3" + (3).to_bytes(4, "little"))
    records = [(1, text.encode("utf-8")) for text in events]
    if commit:
        records.append((2, b""))
    prev = b"\x00\x00\x00\x00"
    for seq, (kind, payload) in enumerate(records, start=1):
        head = len(payload).to_bytes(4, "little") + seq.to_bytes(8, "little")
        crc = int.from_bytes(hashlib.sha256(head + prev + bytes([kind]) + payload)
                             .digest()[:4], "little")
        out += head + crc.to_bytes(4, "little") + bytes([kind]) + payload
        prev = crc.to_bytes(4, "little")
    return bytes(out)


def build_ok(root: Path, idx: int) -> bool:
    src = root / "sources" / f"run-{idx}.bin"
    src.write_bytes(journal_bytes(["run/start t: мини", "step мини",
                                   "claim/anchored мини", "run/end done"]))
    return run([str(INSTRUMENT), "--build", str(src), "--id", f"SEQ-{idx:04d}",
                "--root", str(root)], root).returncode == 0


def probe(root: Path) -> subprocess.CompletedProcess:
    return run([str(INSTRUMENT), "--check", "--root", str(root)], root)


def main() -> int:
    # 1. прибор существует; --self-test 10/10 rc=0 (fail-closed)
    if INSTRUMENT.exists():
        proc = run([str(INSTRUMENT), "--self-test"], ROOT)
        ok = proc.returncode == 0 and "проверок: 10; провалов: 0" in proc.stdout
        check(ok, f"прибор sequence_dataset.py: self-test 10/10 rc=0 (rc={proc.returncode})")
    else:
        check(False, "прибор bin/sequence_dataset.py существует (fail-closed)")

    # 2. build+check на песочнице: полный набор полей зелёный, пропуск поля красный
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="seq-suite-") as base:
            root = mini_root(Path(base))
            ok_full = build_ok(root, 1) and probe(root).returncode == 0
            dataset_path = root / "lab" / "datasets" / "SEQ-0001.json"
            dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
            dataset.pop("scrub")
            dataset_path.write_text(json.dumps(dataset, ensure_ascii=False, indent=1),
                                    encoding="utf-8")
            Path(str(dataset_path) + ".sha256").write_text(
                hashlib.sha256(dataset_path.read_bytes()).hexdigest() + "\n", encoding="utf-8")
            ok_missing = probe(root).returncode != 0
            check(ok_full and ok_missing,
                  f"build+check: полный набор зелёный, пропуск поля красный "
                  f"(полный={ok_full}, пропуск={ok_missing})")
    else:
        check(False, "build+check песочницы: прибор существует (fail-closed)")

    # 3. словарь: sequences ⊆ decode_event живого дерева (run/ghost → red)
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="seq-suite-") as base:
            root = mini_root(Path(base))
            build_ok(root, 1)
            dataset_path = root / "lab" / "datasets" / "SEQ-0001.json"
            dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
            dataset["sequences"] = [["run/start", "run/ghost", "run/end"]]
            dataset_path.write_text(json.dumps(dataset, ensure_ascii=False, indent=1),
                                    encoding="utf-8")
            Path(str(dataset_path) + ".sha256").write_text(
                hashlib.sha256(dataset_path.read_bytes()).hexdigest() + "\n", encoding="utf-8")
            ok_ghost = probe(root).returncode != 0
            build_ok(root, 1)  # восстановить SEQ-0001 после негативной пробы
            ok_vocab = build_ok(root, 2) and probe(root).returncode == 0
            check(ok_ghost and ok_vocab,
                  f"словарь: чужое событие красное, события словаря зелёные "
                  f"(чужое={ok_ghost}, словарь={ok_vocab})")
    else:
        check(False, "словарь sequences: прибор существует (fail-closed)")

    # 4. хеш исходника + иммутабельность: порча source → red; порча датасета → red
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="seq-suite-") as base:
            root = mini_root(Path(base))
            build_ok(root, 1)
            src = root / "sources" / "run-1.bin"
            with src.open("ab") as fh:
                fh.write(b"\x00")
            ok_source = probe(root).returncode != 0
        with tempfile.TemporaryDirectory(prefix="seq-suite-") as base:
            root = mini_root(Path(base))
            build_ok(root, 1)
            dataset_path = root / "lab" / "datasets" / "SEQ-0001.json"
            dataset_path.write_text(dataset_path.read_text(encoding="utf-8") + " ",
                                    encoding="utf-8")
            ok_dataset = probe(root).returncode != 0
            check(ok_source and ok_dataset,
                  f"хеш исходника: порча source → red ({ok_source}); "
                  f"иммутабельность: порча датасета → red ({ok_dataset})")
    else:
        check(False, "хеш/иммутабельность: прибор существует (fail-closed)")

    # 5. B18-скраб: секрет в payload не попадает в датасет; секрет в данных → red
    if INSTRUMENT.exists():
        with tempfile.TemporaryDirectory(prefix="seq-suite-") as base:
            root = mini_root(Path(base))
            src = root / "sources" / "run-s.bin"
            src.write_bytes(journal_bytes(["run/start t: мини", "step key=SECRETxyz",
                                           "run/end done"]))
            proc = run([str(INSTRUMENT), "--build", str(src), "--id", "SEQ-0001",
                        "--root", str(root)], root)
            text = (root / "lab" / "datasets" / "SEQ-0001.json").read_text(encoding="utf-8")
            ok_scrub = proc.returncode == 0 and "SECRETxyz" not in text
            dataset = json.loads(
                (root / "lab" / "datasets" / "SEQ-0001.json").read_text(encoding="utf-8"))
            dataset["limitations"].append("канал скомпрометирован: bridge-host")
            dp = root / "lab" / "datasets" / "SEQ-0001.json"
            dp.write_text(json.dumps(dataset, ensure_ascii=False, indent=1), encoding="utf-8")
            Path(str(dp) + ".sha256").write_text(
                hashlib.sha256(dp.read_bytes()).hexdigest() + "\n", encoding="utf-8")
            ok_secret = probe(root).returncode != 0
            check(ok_scrub and ok_secret,
                  f"скраб B18: секрет из payload не попадает ({ok_scrub}), "
                  f"секрет в данных датасета → red ({ok_secret})")
    else:
        check(False, "скраб B18: прибор существует (fail-closed)")

    # 6. манифест: suite зарегистрирован (custom-main), 120 Python
    entry = None
    count = None
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        entry = next((row for row in data["python"]
                      if row.get("id") == "test_sequence_dataset.py"), None)
        count = len(data["python"])
    except (json.JSONDecodeError, KeyError):
        pass
    check(entry is not None and entry.get("runner") == "custom-main"
          and entry.get("minimum_checks") == 6 and count == 124,
          f"манифест: test_sequence_dataset.py custom-main minimum_checks 6, Python {count}/124")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
