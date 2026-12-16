"""D-92/task-43 slice 2: изолированный read-only воркер ячейки.

Запускается ТОЛЬКО как subprocess из `core.cell_forge.run_cell` в temp-песочнице:
`python -B bin/cell_worker.py --sandbox <dir> --input input --tools read,list
--max-calls N [--query ...]`. Результат — один JSON в stdout; файлы не пишутся,
сеть/shell/ctypes запрещены audit-hook'ом (`core.cell_sandbox`). Воркер не знает
промпт/LLM/UI и не является полноценной ОС-изоляцией: это срез 2.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.cell_sandbox import (  # noqa: E402
    ALLOWED_TOOLS, FORBIDDEN_TOOLS, SandboxViolation, install_guard,
)

MAX_LIST_ENTRIES = 200
MAX_READ_FILES = 8
MAX_READ_BYTES = 65536
MAX_SEARCH_FILES = 50
MAX_SEARCH_MATCHES = 50
MAX_QUERY = 200


def _under(path: Path, base: Path) -> bool:
    return path == base or base in path.parents


def _iter_files(input_path: Path) -> list[Path]:
    if input_path.is_file():
        return [input_path]
    out: list[Path] = []
    if input_path.is_dir():
        for root, dirs, files in os.walk(input_path, followlinks=False):
            dirs.sort()
            for name in sorted(files):
                path = Path(root) / name
                if path.is_symlink() or not path.is_file():
                    continue
                out.append(path)
                if len(out) >= max(MAX_SEARCH_FILES, MAX_READ_FILES):
                    return out
    return out


def _list_entries(input_path: Path) -> list[dict]:
    entries: list[dict] = []
    base = input_path if input_path.is_dir() else input_path.parent
    if input_path.is_file():
        entries.append({"path": input_path.name, "type": "file", "size": input_path.stat().st_size})
        return entries
    for root, dirs, files in os.walk(input_path, followlinks=False):
        dirs.sort()
        rel_root = Path(root).relative_to(base)
        for name in sorted(dirs):
            path = Path(root) / name
            if len(entries) < MAX_LIST_ENTRIES:
                entries.append({"path": str((rel_root / name).as_posix()) + "/",
                                "type": "dir", "size": 0})
        for name in sorted(files):
            path = Path(root) / name
            if len(entries) >= MAX_LIST_ENTRIES:
                return entries
            if path.is_symlink():
                entries.append({"path": str((rel_root / name).as_posix()),
                                "type": "symlink", "size": 0})
                continue
            try:
                size = path.stat().st_size
            except OSError:
                size = None
            entries.append({"path": str((rel_root / name).as_posix()), "type": "file",
                            "size": size})
    return entries


def _read_file(path: Path, rel: str) -> dict:
    with path.open("rb") as handle:
        data = handle.read(MAX_READ_BYTES + 1)
    truncated = len(data) > MAX_READ_BYTES
    data = data[:MAX_READ_BYTES]
    return {"path": rel, "size": path.stat().st_size, "truncated": truncated,
            "content": data.decode("utf-8", errors="replace")}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sandbox", required=True)
    parser.add_argument("--input", default="input")
    parser.add_argument("--tools", required=True)
    parser.add_argument("--query", default="")
    parser.add_argument("--max-calls", type=int, required=True)
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 2
    tools = [item.strip() for item in args.tools.split(",") if item.strip()]
    denied: list[str] = []
    if not tools or len(set(tools)) != len(tools):
        denied.append("tools")
    for tool in tools:
        if tool in FORBIDDEN_TOOLS or tool not in ALLOWED_TOOLS:
            denied.append(tool)
    if args.max_calls < 1 or args.max_calls > 8:
        denied.append("max_calls")
    if isinstance(args.query, str) and len(args.query) > MAX_QUERY:
        denied.append("query")
    if denied:
        print(json.dumps({"status": "denied", "violation": "forbidden_tool",
                          "denied": denied, "calls": 0, "max_calls": args.max_calls}, ensure_ascii=False))
        return 5

    sandbox = Path(args.sandbox).resolve()
    input_path = (sandbox / args.input).resolve()
    if not _under(input_path, sandbox):
        print(json.dumps({"status": "denied", "violation": "path_outside_sandbox",
                          "calls": 0, "max_calls": args.max_calls}, ensure_ascii=False))
        return 5

    install_guard(sandbox, tools)
    calls = 0
    exhausted = False
    result: dict = {
        "status": "ok", "calls": 0, "max_calls": args.max_calls, "tools": tools,
        "list": None, "files": [], "search": None, "search_skipped": False,
        "budget_exhausted": False, "denied": [],
    }
    query = (args.query or "")[:MAX_QUERY]

    def take_call() -> bool:
        nonlocal calls, exhausted
        if calls >= args.max_calls:
            exhausted = True
            return False
        calls += 1
        return True

    try:
        if "list" in tools:
            if take_call():
                result["list"] = _list_entries(input_path)
        if "read" in tools:
            base = input_path if input_path.is_dir() else input_path.parent
            for file_path in _iter_files(input_path):
                if calls >= args.max_calls:
                    exhausted = True
                    break
                if not take_call():
                    break
                rel = file_path.relative_to(base).as_posix()
                result["files"].append(_read_file(file_path, rel))
        if "search" in tools:
            if not query:
                result["search_skipped"] = True
            elif take_call():
                base = input_path if input_path.is_dir() else input_path.parent
                matches: list[dict] = []
                needle = query.lower()
                for file_path in _iter_files(input_path)[:MAX_SEARCH_FILES]:
                    if len(matches) >= MAX_SEARCH_MATCHES:
                        break
                    try:
                        with file_path.open("r", encoding="utf-8", errors="replace") as handle:
                            for number, line in enumerate(handle, 1):
                                if needle in line.lower():
                                    matches.append({
                                        "path": file_path.relative_to(base).as_posix(),
                                        "line": number, "text": line.strip()[:200],
                                    })
                                    if len(matches) >= MAX_SEARCH_MATCHES:
                                        break
                    except OSError:
                        continue
                result["search"] = {"query": query, "matches": matches}
    except SandboxViolation as error:
        print(json.dumps({"status": "denied", "violation": error.code,
                          "calls": calls, "max_calls": args.max_calls}, ensure_ascii=False))
        return 5
    except Exception as error:  # noqa: BLE001 — без текста исключения/путей
        print(json.dumps({"status": "error", "error": type(error).__name__,
                          "calls": calls, "max_calls": args.max_calls}, ensure_ascii=False))
        return 1

    result["calls"] = calls
    result["budget_exhausted"] = exhausted
    result["status"] = "budget_exhausted" if exhausted else "ok"
    print(json.dumps(result, ensure_ascii=False))
    return 4 if exhausted else 0


if __name__ == "__main__":
    sys.exit(main())
