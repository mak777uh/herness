#!/usr/bin/env python3
"""T-409 evidence artifact store helper (slice): content-addressed external artifact manifest.
Does NOT touch existing tracked files; records sha256+size+link metadata for an evidence file
and validates digest before use. No network, no git history rewrite.
"""
from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / ".artifact-store" / "manifest.jsonl"

def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def record(src: Path, link: str | None = None, store: Path = STORE) -> dict:
    src = src.resolve()
    if not src.is_file() or not (str(src).startswith(str(ROOT.resolve()))):
        raise ValueError("artifact must be a file inside repo")
    rec = {"schema": "herness.artifact.v1", "path": src.relative_to(ROOT.resolve()).as_posix(), "sha256": digest(src), "size": src.stat().st_size, "link": link or ""}
    store.parent.mkdir(parents=True, exist_ok=True)
    with store.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec

def verify(record_path: Path) -> list[str]:
    problems = []
    for line in record_path.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        r = json.loads(line); p = ROOT / r["path"]
        if not p.is_file(): problems.append(f"missing {r['path']}"); continue
        if digest(p) != r["sha256"]: problems.append(f"digest mismatch {r['path']}")
    return problems

def main(argv=None):
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("record"); p.add_argument("path"); p.add_argument("--link", default=""); p.add_argument("--store", default=str(STORE))
    v = sub.add_parser("verify"); v.add_argument("store", nargs="?", default=str(STORE))
    a = ap.parse_args(argv)
    try:
        if a.cmd == "record": print(json.dumps(record(Path(a.path), a.link, Path(a.store)), ensure_ascii=False)); return 0
        probs = verify(Path(a.store)); print("\n".join(probs) or "OK"); return 1 if probs else 0
    except Exception as exc: print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr); return 2

if __name__ == "__main__": raise SystemExit(main())
