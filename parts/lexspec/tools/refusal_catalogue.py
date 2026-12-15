"""Generate the machine-readable refusal catalogue from the document, and check it against contract 0.1.

Why this is the right next step rather than a nice-to-have: the family published `portfolio-0.1.json` on 2026-10-31
(`cases/audit/`), and it fixes the shape of a refusal code as `{code, means, remedy}`. Our catalogue exists only as a
markdown table, so no validator can read it — which is the same defect the audit kept finding: a claim that lives in
prose and is compared with nothing.

The generator is one-way and reproducible: `docs/11-REFUSAL-CODES.md` stays the source of truth, the JSON is derived,
and `--check` fails when the two disagree.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs" / "11-REFUSAL-CODES.md"
TARGET = ROOT / "schemas" / "refusal-codes-0.1.json"
CONTRACT_VERSION = "0.1"


def cells(line: str) -> list[str]:
    """Split a markdown row on unescaped pipes."""
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    parts, current, index = [], [], 0
    while index < len(body):
        char = body[index]
        if char == "\\" and index + 1 < len(body) and body[index + 1] == "|":
            current.append("|")
            index += 2
            continue
        if char == "|":
            parts.append("".join(current).strip())
            current = []
        else:
            current.append(char)
        index += 1
    parts.append("".join(current).strip())
    return parts


def parse_source() -> list[dict]:
    codes: list[dict] = []
    group = ""
    for line in SOURCE.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()
            group = heading.split("—")[0].strip()
            continue
        if not line.startswith("| `"):
            continue
        parts = cells(line)
        if len(parts) < 3:
            continue
        codes.append(
            {
                "code": parts[0].strip("`").strip(),
                "means": parts[1],
                "remedy": parts[2],
                "group": group,
            }
        )
    return codes


def render(codes: list[dict]) -> str:
    document = {
        "contract": f"portfolio-{CONTRACT_VERSION}",
        "generated_from": "docs/11-REFUSAL-CODES.md",
        "note": (
            "Derived, never hand-edited: the markdown catalogue is the source of truth and `python "
            "tools/refusal_catalogue.py --check` fails when this file disagrees with it. The shape follows "
            "cases/audit/portfolio-0.1.json ($defs/refusal_code: code, means, remedy)."
        ),
        "codes": codes,
    }
    return json.dumps(document, ensure_ascii=False, indent=2) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Generate or check the machine-readable refusal catalogue.")
    ap.add_argument("--check", action="store_true", help="fail when the committed file differs from the document")
    args = ap.parse_args(argv)

    content = render(parse_source())
    if args.check:
        if not TARGET.is_file():
            print(f"refusal_catalogue: {TARGET.relative_to(ROOT)} is missing; run python tools/refusal_catalogue.py")
            return 1
        if TARGET.read_text(encoding="utf-8") != content:
            print(
                f"refusal_catalogue: STALE {TARGET.relative_to(ROOT)} — the catalogue no longer matches "
                f"docs/11-REFUSAL-CODES.md; regenerate and commit"
            )
            return 1
        print(f"refusal_catalogue: {TARGET.relative_to(ROOT)} matches the document")
        return 0

    TARGET.write_text(content, encoding="utf-8", newline="\n")
    count = len(json.loads(content)["codes"])
    print(f"refusal_catalogue: wrote {TARGET.relative_to(ROOT)} ({count} codes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
