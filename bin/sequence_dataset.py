#!/usr/bin/env python3
"""E-0136 HSJ3-SEQUENCE-DATASET-R1 (№60, EPI-03, блок Л): датасет последовательностей из HSJ3.

Контракт schema 1: dataset_id SEQ-NNNN (уникальный, монотонный), source
{path, sha256 — хеш исходного журнала, bytes, records, complete}, sequences
(список последовательностей видов событий; каждый вид ⊆ словарю decode_event
живого loopmod.rs — тот же re.S-regex, что №58/№59), scrub B18 (признаки:
вид события + порядок; payload-детали, bridge-host, env, пути, квитанции,
ключи каналов — секреты, в датасет не попадают), limitations. Исходные
журналы не изменяются: --build читает источник и пишет датасет отдельно;
--check перечитывает ЖИВОЙ исходник и сверяет sha256 (изменение исходника
после извлечения — красный). Отрицательный контроль B18: секрет-паттерн в
полях данных (sequences, limitations, source.path, dataset_id) — красный;
scrub-блок — схема контракта, не извлечённые данные, сканом не трогается.
Датасет запечатан sha256-сайдкаром: изменение после запечатывания — красный.

Формат HSJ3 (правила Rust-ядра, как accept.py): MAGIC b"HSJ3", VERSION 3,
запись len(4 LE) + seq(8 LE) + crc(4 LE) + kind(1) + payload;
crc = первые 4 байта sha256(len+seq + prev_crc + kind + payload), LE;
kinds: 1 — событие данных, 2 — commit; seq с 1, без пропусков.
Парсер останавливается на первой невалидной записи; хвост не «чинится».

Запуск: python3 bin/sequence_dataset.py --self-test
        python3 bin/sequence_dataset.py --write-fixture ПУТЬ
        python3 bin/sequence_dataset.py --build ИСТОЧНИК --id SEQ-NNNN [--root КОРЕНЬ]
        python3 bin/sequence_dataset.py --check [ПУТЬ] [--root КОРЕНЬ]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

MAGIC = b"HSJ3"
VERSION = 3
RECORD_HEADER = 17  # len(4) + seq(8) + crc(4) + kind(1)

# B18: секрет-паттерны по перечню docs/QUESTIONS.md (bridge-host, env, пути,
# квитанции, ключи каналов). Скан идёт по полям ДАННЫХ датасета, не по схеме.
SECRET_PATTERNS: list[tuple[str, str]] = [
    ("bridge-host", r"bridge-host"),
    ("env-значение", r"(?<![A-Za-z])env[=:]"),
    ("windows-путь", r"C:\\\\"),
    ("квитанция", r"receipt"),
    ("ключ-канала", r"channel[ _-]?key"),
    ("key-присваивание", r"(?<![A-Za-z])key[=:]"),
    ("token-присваивание", r"(?<![A-Za-z])token[=:]"),
    ("hex64-секрет", r"\b[0-9a-fA-F]{64}\b"),
]

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


# --- HSJ3: писатель и парсер (правила Rust-ядра) -------------------------

def journal_bytes(events: list[str], *, commit: bool = True,
                  version: int = VERSION, break_crc_at: int | None = None) -> bytes:
    """Собрать HSJ3-журнал; break_crc_at ломает crc записи (негативная проба)."""
    out = bytearray(MAGIC + version.to_bytes(4, "little"))
    records: list[tuple[int, bytes]] = [(1, text.encode("utf-8")) for text in events]
    if commit:
        records.append((2, b""))
    prev = b"\x00\x00\x00\x00"
    for seq, (kind, payload) in enumerate(records, start=1):
        head = len(payload).to_bytes(4, "little") + seq.to_bytes(8, "little")
        digest = hashlib.sha256(head + prev + bytes([kind]) + payload).digest()
        crc = int.from_bytes(digest[:4], "little")
        if break_crc_at is not None and seq == break_crc_at:
            crc ^= 0xFFFF
        out += head + crc.to_bytes(4, "little") + bytes([kind]) + payload
        prev = crc.to_bytes(4, "little")
    return bytes(out)


def parse_journal(data: bytes) -> tuple[list[tuple[int, str]], int, list[str]]:
    """Разобрать HSJ3: (записи (kind, payload), хвост, проблемы). Fail-closed."""
    problems: list[str] = []
    if len(data) < 8 or data[:4] != MAGIC:
        return [], len(data), ["нет заголовка HSJ3"]
    if int.from_bytes(data[4:8], "little") != VERSION:
        return [], len(data), ["версия не поддерживается (нужен HSJ3)"]
    records: list[tuple[int, str]] = []
    pos, expected_seq = 8, 1
    prev = b"\x00\x00\x00\x00"
    while pos < len(data):
        if len(data) - pos < RECORD_HEADER:
            break
        length = int.from_bytes(data[pos:pos + 4], "little")
        seq = int.from_bytes(data[pos + 4:pos + 12], "little")
        crc = int.from_bytes(data[pos + 12:pos + 16], "little")
        kind = data[pos + 16]
        if length > 64 * 1024 * 1024:
            break
        end = pos + RECORD_HEADER + length
        if end > len(data) or seq != expected_seq or kind not in (1, 2):
            break
        payload = data[pos + RECORD_HEADER:end]
        digest = hashlib.sha256(data[pos:pos + 12] + prev + bytes([kind]) + payload).digest()
        if int.from_bytes(digest[:4], "little") != crc:
            break
        try:
            text = payload.decode("utf-8")
        except UnicodeDecodeError:
            problems.append(f"invalid UTF-8 в записи {seq}")
            break
        records.append((kind, text))
        expected_seq += 1
        prev = crc.to_bytes(4, "little")
        pos = end
    tail = len(data) - pos
    if tail:
        problems.append(f"оборванный хвост {tail} байт")
    return records, tail, problems


def event_heads(records: list[tuple[int, str]]) -> list[str]:
    """Виды событий (head) записей kind=1; payload-детали не извлекаются (B18)."""
    return [text.partition(" ")[0] for kind, text in records if kind == 1]


# --- словарь decode_event (связка №58, re.S-урок цикла 25) --------------

def vocabulary(root: Path) -> set[str]:
    src = root / "core-rs" / "src" / "loopmod.rs"
    text = src.read_text(encoding="utf-8")
    m = re.search(r"fn decode_event\(.*?\n\}", text, re.S)
    if not m:
        raise SystemExit(f"словарь decode_event не найден в {src}")
    return set(re.findall(r'"([a-z]+(?:/[a-z]+)*)"', m.group(0)))


# --- скраб B18: скан секретов по полям данных ---------------------------
# Скан идёт по полям ДАННЫХ (dataset_id, source.path, sequences, limitations).
# source.sha256 — это печать исходника, не данные: исключена из скана,
# иначе hex64-паттерн срабатывал бы на собственный хеш (урок цикла 26).

def secret_findings(dataset: dict) -> list[str]:
    data = dict(dataset) if isinstance(dataset, dict) else {}
    src = dict(data.get("source") or {}) if isinstance(data.get("source"), dict) else {}
    src.pop("sha256", None)
    data["source"] = src
    data_text = json.dumps(
        {k: data.get(k) for k in ("dataset_id", "source", "sequences", "limitations")},
        ensure_ascii=False)
    found = []
    for name, pattern in SECRET_PATTERNS:
        if re.search(pattern, data_text):
            found.append(name)
    return found


# --- контракт schema 1 ----------------------------------------------------

MANDATORY = ("dataset_id", "source", "sequences", "scrub", "limitations")


def dataset_problems(dataset: object, vocab: set[str], root: Path,
                     seen_ids: set[str]) -> list[str]:
    if not isinstance(dataset, dict):
        return ["датасет не является JSON-объектом"]
    problems: list[str] = []
    for field in MANDATORY:
        if field not in dataset:
            problems.append(f"нет обязательного поля {field}")
    did = dataset.get("dataset_id")
    if not isinstance(did, str) or not re.fullmatch(r"SEQ-\d{4}", did):
        problems.append("dataset_id обязан быть SEQ-NNNN")
    elif did in seen_ids:
        problems.append(f"dataset_id {did} не уникален")
    else:
        seen_ids.add(did)
    src = dataset.get("source")
    if isinstance(src, dict):
        for field in ("path", "sha256", "bytes", "records", "complete"):
            if field not in src:
                problems.append(f"source без поля {field}")
        path = src.get("path")
        if isinstance(path, str) and path:
            live = Path(path) if Path(path).is_absolute() else root / path
            if not live.is_file():
                problems.append(f"исходник {path} не найден (fail-closed)")
            else:
                data = live.read_bytes()
                if hashlib.sha256(data).hexdigest() != src.get("sha256"):
                    problems.append(f"хеш исходника {path} не сходится — журнал изменён")
                if len(data) != src.get("bytes"):
                    problems.append(f"размер исходника {path} не сходится")
                records, tail, parse_problems = parse_journal(data)
                if parse_problems or tail:
                    problems.append(f"исходник {path} повреждён: {parse_problems or tail}")
                elif len(records) != src.get("records"):
                    problems.append(f"число записей исходника {path} не сходится")
    else:
        problems.append("source не является объектом")
    seqs = dataset.get("sequences")
    if isinstance(seqs, list) and seqs:
        for seq_list in seqs:
            if not (isinstance(seq_list, list) and seq_list
                    and all(isinstance(x, str) and x for x in seq_list)):
                problems.append("последовательность обязана быть непустым списком строк")
                break
        heads = [x for seq_list in seqs if isinstance(seq_list, list) for x in seq_list]
        outside = sorted({x for x in heads if x not in vocab})
        if outside:
            problems.append(f"события вне словаря decode_event: {outside}")
    else:
        problems.append("sequences обязана быть непустым списком последовательностей")
    lims = dataset.get("limitations")
    if not (isinstance(lims, list) and lims
            and all(isinstance(x, str) and x.strip() for x in lims)):
        problems.append("limitations обязана быть непустым списком строк")
    scrub = dataset.get("scrub")
    if not (isinstance(scrub, dict) and scrub.get("policy") == "B18"
            and isinstance(scrub.get("features"), list) and scrub.get("features")
            and isinstance(scrub.get("forbidden_features"), list)):
        problems.append("scrub: policy B18, features и forbidden_features обязательны")
    for name in secret_findings(dataset if isinstance(dataset, dict) else {}):
        problems.append(f"секрет-паттерн в данных датасета: {name} (B18 FAIL)")
    return problems


def sidecar_ok(dataset_path: Path) -> bool:
    side = Path(str(dataset_path) + ".sha256")
    if not side.is_file():
        return False
    expected = side.read_text(encoding="utf-8").strip()
    return expected == hashlib.sha256(dataset_path.read_bytes()).hexdigest()


# --- --build --------------------------------------------------------------

def build(source: Path, dataset_id: str, root: Path) -> int:
    vocab = vocabulary(root)
    data = source.read_bytes()
    records, tail, problems = parse_journal(data)
    if problems or tail:
        print(f"[FAIL] исходник повреждён: {problems or f'хвост {tail}'}", file=sys.stderr)
        return 1
    heads = event_heads(records)
    outside = sorted({x for x in heads if x not in vocab})
    if outside:
        print(f"[FAIL] события вне словаря decode_event: {outside}", file=sys.stderr)
        return 1
    if not heads:
        print("[FAIL] в журнале нет событий данных (kind=1)", file=sys.stderr)
        return 1
    dataset = {
        "dataset_id": dataset_id,
        "source": {
            "path": str(source),
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
            "records": len(records),
            "complete": True,
        },
        "sequences": [heads],
        "scrub": {
            "policy": "B18",
            "features": ["event", "order"],
            "forbidden_features": ["payload-details", "bridge-host", "env",
                                   "paths", "receipts", "channel-keys"],
        },
        "limitations": [
            "датасет извлечён из синтетической фикстуры, не из живого прогона: живых журналов с цепочками в дереве нет",
            "признаки — только вид события и порядок: payload-детали не извлекаются (скраб B18 по построению)",
            "скан секретов — паттерны B18 по известным классам, не гарантия от неизвестных форматов секрета",
        ],
    }
    problems = dataset_problems(dataset, vocab, root, set())
    if problems:
        for p in problems:
            print(f"[FAIL] {p}", file=sys.stderr)
        return 1
    out = root / "lab" / "datasets" / f"{dataset_id}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dataset, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    Path(str(out) + ".sha256").write_text(digest + "\n", encoding="utf-8")
    print(f"{out}: датасет {dataset_id} записан; исходник {source.name} "
          f"{len(data)} Б, записей {len(records)}, событий {len(heads)}")
    return 0


# --- --check --------------------------------------------------------------

def check_datasets(path: Path, root: Path) -> int:
    vocab = vocabulary(root)
    files = sorted(p for p in path.glob("*.json") if not p.name.endswith(".sha256"))
    if not files:
        print(f"[FAIL] в {path} нет датасетов (fail-closed, не N/A)", file=sys.stderr)
        return 1
    seen: set[str] = set()
    problems: list[str] = []
    total_heads = 0
    outside = 0
    secrets = 0
    for f in files:
        try:
            dataset = json.loads(f.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            problems.append(f"{f.name}: битый JSON")
            continue
        for p in dataset_problems(dataset, vocab, root, seen):
            problems.append(f"{f.name}: {p}")
        if not sidecar_ok(f):
            problems.append(f"{f.name}: sha256-сайдкар не сходится — датасет изменён после запечатывания")
        if isinstance(dataset, dict):
            heads = [x for s in dataset.get("sequences", []) if isinstance(s, list) for x in s]
            total_heads += len(heads)
            outside += sum(1 for x in heads if x not in vocab)
            secrets += len(secret_findings(dataset))
    if problems:
        for p in problems:
            print(f"[FAIL] {p}", file=sys.stderr)
        return 1
    print(f"датасетов: {len(files)}; событий: {total_heads}; вне словаря: {outside}; "
          f"секретов: {secrets}; хеши исходников сходятся: {len(files)}/{len(files)}")
    print("[ok] датасетный контракт: последовательности в словаре, секреты B18 не прошли, "
          "исходники неизменны, печати целы")
    return 0


# --- --self-test (10 кейсов на синтетических мини-журналах) --------------

MINI_LOOPMOD = (
    'fn decode_event() {\n    match raw {\n        "run/start" => "run/start",\n'
    '        "step" => "step",\n        "claim/anchored" => "claim/anchored",\n'
    '        "run/end" => "run/end",\n        _ => "?",\n    }\n}\n'
)


def self_test() -> int:
    with tempfile.TemporaryDirectory(prefix="seq-selftest-") as base:
        root = Path(base)
        (root / "core-rs" / "src").mkdir(parents=True)
        (root / "core-rs" / "src" / "loopmod.rs").write_text(MINI_LOOPMOD, encoding="utf-8")
        ds = root / "lab" / "datasets"
        ds.mkdir(parents=True)

        def write_journal(name: str, events: list[str], **kw) -> Path:
            p = root / name
            p.write_bytes(journal_bytes(events, **kw))
            return p

        def ds_path(idx: int) -> Path:
            return ds / f"SEQ-{idx:04d}.json"

        # 1. valid: мини-журнал → build → check зелёный
        src = write_journal("run-ok.bin", ["run/start t: мини", "step мини",
                                           "claim/anchored мини", "run/end done"])
        ok1 = build(src, "SEQ-0001", root) == 0 and check_datasets(ds, root) == 0
        check(ok1, "valid: мини-журнал → build → check зелёный")

        # 2. valid-скраб: секрет в payload не попадает в датасет
        src2 = write_journal("run-secret.bin", ["run/start t: мини",
                                                "step key=SECRET123abc",
                                                "run/end done"])
        ok2 = build(src2, "SEQ-0002", root) == 0
        text2 = ds_path(2).read_text(encoding="utf-8")
        check(ok2 and "SECRET123abc" not in text2,
              "valid-скраб: секрет в payload в датасет не попадает (B18)")

        # 3. негатив: секрет, внесённый в данные датасета → красный
        d3 = json.loads(ds_path(1).read_text(encoding="utf-8"))
        d3["limitations"].append("bridge-host leaked")
        ds_path(3).write_text(json.dumps(d3, ensure_ascii=False, indent=1), encoding="utf-8")
        Path(str(ds_path(3)) + ".sha256").write_text(
            hashlib.sha256(ds_path(3).read_bytes()).hexdigest() + "\n", encoding="utf-8")
        ok3 = check_datasets(ds, root) != 0
        check(ok3, "негатив: секрет-паттерн в данных датасета → red (B18 FAIL)")
        ds_path(3).unlink()
        Path(str(ds_path(3)) + ".sha256").unlink()

        # 4. негатив: исходник изменён после build → красный
        with src.open("ab") as fh:
            fh.write(b"\x00")
        ok4 = check_datasets(ds, root) != 0
        check(ok4, "негатив: изменённый после build исходник → red (sha256)")
        src.write_bytes(journal_bytes(["run/start t: мини", "step мини",
                                       "claim/anchored мини", "run/end done"]))

        # 5. негатив: датасет изменён после запечатывания → красный
        d5 = ds_path(1).read_text(encoding="utf-8") + " "
        ds_path(1).write_text(d5, encoding="utf-8")
        ok5 = check_datasets(ds, root) != 0
        check(ok5, "негатив: датасет изменён после запечатывания → red")
        build(src, "SEQ-0001", root)

        # 6. негатив: событие вне словаря в датасете → красный
        d6 = json.loads(ds_path(1).read_text(encoding="utf-8"))
        d6["sequences"] = [["run/start", "run/ghost", "run/end"]]
        ds_path(1).write_text(json.dumps(d6, ensure_ascii=False, indent=1), encoding="utf-8")
        Path(str(ds_path(1)) + ".sha256").write_text(
            hashlib.sha256(ds_path(1).read_bytes()).hexdigest() + "\n", encoding="utf-8")
        ok6 = check_datasets(ds, root) != 0
        check(ok6, "негатив: событие вне decode_event в датасете → red")
        build(src, "SEQ-0001", root)

        # 7. негатив: битый crc в журнале → build красный
        broken = write_journal("run-broken.bin", ["run/start t: мини", "step мини",
                                                  "run/end done"], break_crc_at=2)
        ok7 = build(broken, "SEQ-0007", root) != 0
        check(ok7, "негатив: битый crc-цепочки → build red")

        # 8. негатив: версия 2 (HSJ2) → build красный
        old = write_journal("run-hsj2.bin", ["run/start t: мини", "run/end done"], version=2)
        ok8 = build(old, "SEQ-0008", root) != 0
        check(ok8, "негатив: версия 2 (HSJ2, не HSJ3) → build red")

        # 9. негатив: нет dataset_id → check красный
        d9 = json.loads(ds_path(1).read_text(encoding="utf-8"))
        d9.pop("dataset_id")
        ds_path(9).write_text(json.dumps(d9, ensure_ascii=False, indent=1), encoding="utf-8")
        Path(str(ds_path(9)) + ".sha256").write_text(
            hashlib.sha256(ds_path(9).read_bytes()).hexdigest() + "\n", encoding="utf-8")
        ok9 = check_datasets(ds, root) != 0
        check(ok9, "негатив: нет dataset_id → red")
        ds_path(9).unlink()
        Path(str(ds_path(9)) + ".sha256").unlink()

        # 10. негатив: битый JSON → check красный
        ds_path(10).write_text("{ не json", encoding="utf-8")
        ok10 = check_datasets(ds, root) != 0
        check(ok10, "негатив: битый JSON датасета → red")

    failed = sum(0 if flag else 1 for flag, _ in RESULTS)
    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 1 if failed else 0


# --- CLI -------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--write-fixture")
    ap.add_argument("--build")
    ap.add_argument("--check", nargs="?", const="lab/datasets", default=None)
    ap.add_argument("--id")
    ap.add_argument("--root")
    args = ap.parse_args()
    root = Path(args.root) if args.root else Path(__file__).resolve().parents[1]
    if args.self_test:
        return self_test()
    if args.write_fixture:
        p = Path(args.write_fixture)
        p.parent.mkdir(parents=True, exist_ok=True)
        events = [
            "run/start task: SEQ-0001 синтетическая фикстура среза №60",
            "step извлечение последовательностей",
            "tool/call поиск словаря",
            "tool/result словарь decode_event 13",
            "step сборка датасета",
            "claim/anchored датасет собран",
            "step скраб B18",
            "run/end done",
        ]
        p.write_bytes(journal_bytes(events, commit=True))
        print(f"{p}: фикстура HSJ3 записана ({len(p.read_bytes())} Б, "
              f"событий {len(events)} + commit)")
        return 0
    if args.build:
        if not args.id or not re.fullmatch(r"SEQ-\d{4}", args.id):
            print("--build требует --id SEQ-NNNN", file=sys.stderr)
            return 2
        return build(Path(args.build), args.id, root)
    if args.check:
        return check_datasets(Path(args.check), root)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
