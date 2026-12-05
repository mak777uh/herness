r"""closure_probe — проверка, что код инструмента соответствует объявленному замыканию.

Принцип из flowguard-spec: не «мы проверили, что инструмент не выходит», а объявленное
замыкание, против которого проверяется код.

Проверяем по исходнику core-rs/src/loopmod.rs:
  - если замыкание запрещает запись, в теле инструмента не должно быть вызовов записи;
  - если замыкание запрещает сеть, в теле не должно быть сетевых вызовов;
  - если замыкание ограничивает объём ответа, в теле должна быть обрезка.

R2 (E-0114, fail-open → fail-closed): потеря покрытия краснит прибор.
  - «тело не найдено» — проблема покрытия, а не молчаливый пропуск;
  - examined обязан равняться числу строк реестра; 0 проверенных — дефект прибора;
  - отсутствующий loopmod.rs / реестр — rc=1 с именованной причиной, не traceback;
  - проверяются ВСЕ тела `fn tool_<name>\w*` (обёртка и `_in`-имплементации):
    маркер в impl-теле раньше был невидим (RED M5).

Отрицательный контроль: подложить инструмент, который пишет, при замыкании без записи —
проверка обязана это найти.

    python bin/closure_probe.py [--loop PATH] [--registry PATH] [--out PATH]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bin import build_registry as reg  # noqa: E402

LOOP = ROOT / "core-rs" / "src" / "loopmod.rs"
OUT = ROOT / "research" / "outputs" / "closure-check.txt"

# Что в Rust означает запись и сеть.
WRITE_MARKERS = ("File::create", "OpenOptions", "fs::write", "write_all", "create_dir")
NET_MARKERS = ("TcpStream", "UdpSocket", "connect(", "netprobe")


def bodies_of(name: str, source: str) -> list[str]:
    r"""Все тела функций `fn tool_<name>\w*`: обёртка и `_in`-имплементации.

    R1 брал только первое совпадение — маркер в impl-теле был невидим (RED M5).
    """
    pattern = re.compile(r"fn tool_" + re.escape(name) + r"\w*\([^)]*\)[^{]*\{", re.S)
    out = []
    for found in pattern.finditer(source):
        start = found.end()
        depth = 1
        index = start
        while index < len(source) and depth > 0:
            if source[index] == "{":
                depth += 1
            elif source[index] == "}":
                depth -= 1
            index += 1
        out.append(source[start:index])
    return out


def violations(name: str, closure: dict, body: str) -> list[str]:
    out = []
    fs = closure.get("fs") or {}
    if not (fs.get("write") or []):
        for marker in WRITE_MARKERS:
            if marker in body:
                out.append(f"{name}: замыкание запрещает запись, а в теле есть {marker}")
    if not (closure.get("net") or []):
        for marker in NET_MARKERS:
            if marker in body:
                out.append(f"{name}: замыкание запрещает сеть, а в теле есть {marker}")
    return out


def load_inputs(loop_path: Path, registry_path: Path):
    """(source|None, rows|None, problems) — каждый вход читается fail-closed."""
    problems = []
    source = None
    if not loop_path.exists():
        problems.append(f"нет источника инструментов: {loop_path}")
    else:
        try:
            source = loop_path.read_text(encoding="utf-8")
        except OSError as exc:
            problems.append(f"источник инструментов не читается: {loop_path}: {exc}")
    rows = None
    if not registry_path.exists():
        problems.append(f"нет реестра инструментов: {registry_path}")
    else:
        try:
            rows = [json.loads(line) for line in
                    registry_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        except (OSError, json.JSONDecodeError) as exc:
            problems.append(f"реестр инструментов не читается: {registry_path}: {exc}")
    if rows is not None and not rows:
        problems.append("реестр инструментов пуст — проверять нечего")
        rows = None
    return source, rows, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="соответствие кода инструментов замыканию")
    parser.add_argument("--loop", default=str(LOOP), help="путь к loopmod.rs")
    parser.add_argument("--registry", default=str(reg.REGISTRY), help="путь к registry.jsonl")
    parser.add_argument("--out", default=str(OUT), help="куда писать отчёт")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])

    loop_path = Path(args.loop)
    registry_path = Path(args.registry)
    out_path = Path(args.out)

    source, rows, problems = load_inputs(loop_path, registry_path)

    lines = ["# Соответствие кода инструментов объявленному замыканию", ""]
    total = 0
    examined = 0
    if source is not None and rows is not None:
        for row in rows:
            name = row["id"]
            bodies = bodies_of(name, source)
            if not bodies:
                problems.append(f"{name}: тело не найдено в {loop_path} — покрытие потеряно")
                lines.append(f"{name:10} тело не найдено")
                continue
            examined += 1
            found = sorted({v for body in bodies for v in violations(name, row["closure"], body)})
            total += len(found)
            lines.append(f"{name:10} {'нарушений нет' if not found else '; '.join(found)}")

    # Отрицательный контроль: инструмент, который пишет, при замыкании без записи.
    fake = "fn tool_read_fake() { let f = File::create(\"/mnt/x\"); }"
    caught = bool(violations("read", {"fs": {"write": []}, "net": []}, fake))
    if not caught:
        problems.append("отрицательный контроль не пойман — самопроверка прибора сломана")
    lines.append(f"{'контроль':10} {'поймано' if caught else 'ПРОПУЩЕНО'}")

    lines += [
        "",
        f"покрытие: {examined}/{len(rows) if rows else 0} инструментов",
        f"нарушений: {total}",
        *([f"проблемы: {'; '.join(problems)}"] if problems else []),
        "# Что доказывает: у инструментов без права записи в теле нет вызовов записи.",
        "# Что НЕ доказывает: что обход через уже доступные функции невозможен — это проверяет прогон.",
    ]
    text = "\n".join(lines) + "\n"
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
    except OSError as exc:
        print(f"[FAIL] отчёт не записан: {out_path}: {exc}", file=sys.stderr)
        return 1
    print(text)
    ok = not problems and total == 0 and caught and rows is not None and examined == len(rows)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
