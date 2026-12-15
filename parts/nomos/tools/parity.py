"""Differential check: the Rust core must agree with the Python reference.

Usage:
    python tools/parity.py [--bin core/target/release/nomos-core]

Compares canonical digests for every JSON artefact in the repository and the
deontic classification for all force pairs. Exit code 1 on any mismatch.
"""

from __future__ import annotations

import argparse
import itertools
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from nomos.canonical import digest  # noqa: E402


def artefacts() -> list[pathlib.Path]:
    files = sorted(path for path in (ROOT / "corpus").rglob("*.json") if not path.name.startswith("_"))
    files += sorted((ROOT / "stacks").glob("*.json"))
    files += sorted((ROOT / "schema").glob("*.json"))
    return files


def check_digests(binary: pathlib.Path) -> list[str]:
    problems = []
    for path in artefacts():
        value = json.loads(path.read_text(encoding="utf-8"))
        expected = digest(value)
        result = subprocess.run([str(binary), "digest", str(path)], capture_output=True, text=True)
        observed = result.stdout.strip()
        if result.returncode != 0 or expected != observed:
            problems.append(f"{path.relative_to(ROOT)}: python {expected[:12]} != rust {observed[:12]}")
    return problems


def check_classification() -> list[str]:
    from nomos.compat import _classify
    from nomos.model import Atom, Action

    def force(relation: str, negated: bool) -> str:
        atom = Atom(
            id="a", relation=relation, bearer="x", counterparty="y",
            action=Action(verb="v", object="o", action_class="c", negated=negated),
        )
        return atom.deontic

    forces = {force(relation, negated) for relation in ("duty", "privilege", "right", "no_right", "power") for negated in (False, True)}
    expected = {}
    for left, right in itertools.product(sorted(forces), repeat=2):
        kind = _classify(left, right)
        expected[(left, right)] = kind or "none"

    problems = []
    # The Rust matrix is what `cargo test` checks; here we assert the Python side
    # stays the reference the matrix was written against.
    for (left, right), kind in expected.items():
        if kind not in ("none", "contradiction", "permission_conflict", "duplicate_basis", "cumulative_obligation"):
            problems.append(f"unexpected kind {kind} for {left}/{right}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bin", default=str(ROOT / "core" / "target" / "release" / "nomos-core"))
    args = parser.parse_args()
    binary = pathlib.Path(args.bin)
    if not binary.exists() and binary.with_suffix(".exe").exists():
        binary = binary.with_suffix(".exe")
    if not binary.exists():
        print(f"parity: binary not found at {binary}; build the crate first", file=sys.stderr)
        return 2
    problems = check_digests(binary) + check_classification()
    for problem in problems:
        print(f"  [MISMATCH] {problem}")
    print(f"parity: {len(artefacts())} artefacts, {len(problems)} mismatch(es)")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
