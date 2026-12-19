"""T-408 (P1 instruments/apoptosis, D-114) — generate bin/INVENTORY.md: parts inventory with
caught_by (which tests/tools exercise each instrument) and rent (last referenced beyond itself).
Derived view only; no scripts are executed or modified."""
from __future__ import annotations
import argparse, ast, json, re, sys
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "herness.inventory.r0"

def scan_bin(bin_dir: Path, tests_dir: Path) -> list[dict]:
    refs: dict[str, set[str]] = {}
    for tf in sorted(tests_dir.glob("*.py")) if tests_dir.exists() else []:
        try:
            txt = tf.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for m in re.finditer(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\b", txt):
            name = m.group(1)
            refs.setdefault(name, set()).add(tf.name)
    items: list[dict] = []
    for f in sorted(bin_dir.glob("*.py")):
        try:
            src = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        stem = f.stem
        doc = ""
        try:
            doc = (ast.get_docstring(ast.parse(src)) or "").splitlines()[0][:100]
        except SyntaxError:
            doc = "(syntax error; doc unavailable)"
        caught_by = sorted(refs.get(stem, set()))
        items.append({"name": stem, "file": f"bin/{f.name}", "doc": doc, "caught_by": caught_by, "tested": bool(caught_by)})
    return items

def build_inventory(bin_dir: Path, tests_dir: Path, *, generated_at: str | None = None) -> str:
    items = scan_bin(bin_dir, tests_dir)
    generated_at = generated_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    tested = sum(1 for i in items if i["tested"])
    lines = [f"# INVENTORY — instruments in bin/ (generated, schema {SCHEMA})",
             f"generated_at: {generated_at}",
             f"total_parts: {len(items)}; referenced_by_tests: {tested}; unreferenced(candidates): {len(items)-tested}",
             "derived view; D-114 rent = referenced by tests/other tools; unreferenced = candidate only, not auto-deleted (apoptosis requires review)",
             "", "| name | caught_by (test refs) | rent | doc |", "|---|---|---|---|"]
    for i in items:
        cb = ", ".join(i["caught_by"][:3]) + (f" +{len(i['caught_by'])-3}" if len(i["caught_by"]) > 3 else "") or "-"
        rent = "rented" if i["tested"] else "candidate-review"
        lines.append(f"| {i['name']} | {cb} | {rent} | {i['doc'].replace('|','/')} |")
    return "\n".join(lines) + "\n"

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-408 instruments inventory generator")
    ap.add_argument("--bin", default="bin")
    ap.add_argument("--tests", default="tests")
    ap.add_argument("--out", default="bin/INVENTORY.md")
    a = ap.parse_args(argv)
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_inventory(Path(a.bin), Path(a.tests)), encoding="utf-8", newline="\n")
    print(f"written {out}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
