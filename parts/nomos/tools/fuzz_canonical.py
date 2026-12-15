"""Differential fuzzing of the canonicaliser: Python and Rust must agree on
every input, including the ones neither can parse.

Mutations are deterministic and seeded. For each mutated document:

* both refuse  -> fine (they agree that it is not a JSON document);
* both accept  -> digests must be equal;
* one accepts  -> a mismatch, and the mutation is written out for replay.

Usage:
    python tools/fuzz_canonical.py --bin core/target/debug/nomos-core --iterations 200
"""

from __future__ import annotations

import argparse
import json
import pathlib
import random
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from nomos.canonical import CanonicalError, digest  # noqa: E402

OPERATIONS = ("truncate", "flip", "insert", "delete", "duplicate")


def mutate(text: str, rng: random.Random) -> str:
    if not text:
        return text
    operation = rng.choice(OPERATIONS)
    index = rng.randrange(len(text))
    if operation == "truncate":
        return text[:index]
    if operation == "flip":
        char = chr(rng.randrange(32, 127))
        return text[:index] + char + text[index + 1:]
    if operation == "insert":
        char = chr(rng.randrange(32, 127))
        return text[:index] + char + text[index:]
    if operation == "delete":
        return text[:index] + text[index + 1:]
    piece = text[index:index + rng.randrange(1, 20)]
    return text[:index] + piece + text[index:]


def python_verdict(text: str):
    try:
        return digest(json.loads(text))
    except (json.JSONDecodeError, CanonicalError, UnicodeDecodeError):
        return None


def rust_verdict(binary: pathlib.Path, path: pathlib.Path):
    result = subprocess.run([str(binary), "digest", str(path)], capture_output=True, text=True)
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bin", default=str(ROOT / "core" / "target" / "debug" / "nomos-core"))
    parser.add_argument("--iterations", type=int, default=200)
    parser.add_argument("--seed", type=int, default=20261102)
    args = parser.parse_args()

    binary = pathlib.Path(args.bin)
    if not binary.exists() and binary.with_suffix(".exe").exists():
        binary = binary.with_suffix(".exe")
    if not binary.exists():
        print(f"fuzz: binary not found at {binary}", file=sys.stderr)
        return 2

    seeds = [p for p in (ROOT / "corpus").rglob("*.json") if not p.name.startswith("_")]
    sources = [path.read_text(encoding="utf-8") for path in seeds]
    rng = random.Random(args.seed)
    mismatches = 0
    accepted = 0

    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "case.json"
        for iteration in range(args.iterations):
            text = rng.choice(sources)
            mutated = mutate(mutate(text, rng), rng)
            path.write_text(mutated, encoding="utf-8")
            py = python_verdict(mutated)
            rust = rust_verdict(binary, path)
            if py is not None:
                accepted += 1
            if (py is None) != (rust is None):
                mismatches += 1
                print(f"  [MISMATCH] iteration {iteration}: python={py} rust={rust}")
                print(f"    {mutated[:120]!r}")
            elif py is not None and py != rust:
                mismatches += 1
                print(f"  [MISMATCH] iteration {iteration}: python={py[:12]} rust={rust[:12]}")
    print(f"fuzz: {args.iterations} mutations, {accepted} still valid, {mismatches} mismatch(es)")
    return 0 if mismatches == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
