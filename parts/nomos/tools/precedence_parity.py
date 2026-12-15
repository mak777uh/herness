"""Differential parity for precedence: Python `resolve` vs the Rust core.

Two sources of cases:

* **corpus** — every pair of atoms in the same action class and jurisdiction,
  which is where the rules actually fire today;
* **random** — deterministic descriptors over instruments, jurisdictions,
  specificity, dates and exceptions, which covers the branches the corpus does
  not reach (hierarchy, recency, full ties, exceptions).

Usage:
    python tools/precedence_parity.py --bin core/target/debug/nomos-core
"""

from __future__ import annotations

import argparse
import itertools
import json
import pathlib
import random
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from nomos import store  # noqa: E402
from nomos.precedence import resolve  # noqa: E402

INSTRUMENTS = ("constitution", "treaty", "statute", "case_law", "regulation", "model_law", "guidance")
JURISDICTIONS = ("UK", "RU", "CA")


def corpus_cases() -> list[tuple]:
    registry = store.Registry.load()
    cases = []
    for left in registry.modules:
        for right in registry.modules:
            if left.id >= right.id:
                continue
            for a in left.atoms:
                for b in right.atoms:
                    if a.action.action_class != b.action.action_class:
                        continue
                    cases.append((left, a, right, b))
    return cases


def random_cases(count: int, rng: random.Random) -> list[tuple]:
    from nomos.model import module_from_dict

    cases = []
    for index in range(count):
        instrument = rng.choice(INSTRUMENTS)
        conditions = rng.randrange(0, 4)
        params = rng.randrange(0, 3)
        valid_from = rng.choice(["2018-01-01", "2020-06-01", "2024-02-29", ""])
        jurisdiction = rng.choice(JURISDICTIONS)
        excepts = rng.choice([[], ["other#a1"], ["other"]])
        other_jurisdiction = rng.choice([jurisdiction, "RU"])
        instrument_b = rng.choice(INSTRUMENTS)
        conditions_b = rng.randrange(0, 4)
        params_b = rng.randrange(0, 3)
        valid_b = rng.choice(["2018-01-01", "2020-06-01", "2024-02-29", ""])

        left = module_from_dict(_raw(f"left{index}", jurisdiction, instrument, valid_from,
                                    conditions, params, excepts))
        right = module_from_dict(_raw(f"other{index}", other_jurisdiction, instrument_b, valid_b,
                                      conditions_b, params_b, []))
        cases.append((left, left.atoms[0], right, right.atoms[0]))
    return cases


def _raw(module_id: str, jurisdiction: str, instrument: str, valid_from: str,
         conditions: int, params: int, excepts: list[str]) -> dict:
    return {
        "schema": "nomos.module/1",
        "id": module_id,
        "title": module_id,
        "jurisdiction": jurisdiction,
        "source": "s",
        "locator": "l",
        "instrument": instrument,
        "status": "in_force",
        "valid_from": valid_from or None,
        "valid_to": None,
        "terms": [],
        "tags": [],
        "atoms": [{
            "id": "a1",
            "relation": "duty",
            "bearer": "controller",
            "counterparty": "data_subject",
            "action": {"verb": "v", "object": "o", "class": "c", "negated": False},
            "conditions": [f"c{i}" for i in range(conditions)],
            "quantity": {"k": 1} if params else None,
            "excepts": excepts,
            "applies": True,
        }],
        "escapes": [],
        "conflicts_policy": {"default": "refuse"},
        "extraction": {"method": "manual", "by": "tests", "date": "2026-11-02"},
    }


def case_payload(left, a, right, b) -> dict:
    def side(module, atom):
        return {
            "module": module.id,
            "jurisdiction": module.jurisdiction,
            "instrument": module.instrument,
            "valid_from": module.valid_from or "",
            "atom": atom.id,
            "conditions": len(atom.conditions),
            "params": len(atom.quantity) if isinstance(atom.quantity, dict) else 0,
            "excepts": list(atom.excepts),
        }
    return {"a": side(left, a), "b": side(right, b)}


def rust_resolve(binary: pathlib.Path, payload: dict, tmp: pathlib.Path) -> dict | None:
    path = tmp / "case.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    result = subprocess.run([str(binary), "resolve", str(path)], capture_output=True, text=True)
    if result.returncode != 0:
        return {"error": result.stderr.strip()}
    return json.loads(result.stdout)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bin", default=str(ROOT / "core" / "target" / "debug" / "nomos-core"))
    parser.add_argument("--random", type=int, default=400)
    parser.add_argument("--seed", type=int, default=20261102)
    args = parser.parse_args()

    binary = pathlib.Path(args.bin)
    if not binary.exists() and binary.with_suffix(".exe").exists():
        binary = binary.with_suffix(".exe")
    if not binary.exists():
        print(f"parity: binary not found at {binary}", file=sys.stderr)
        return 2

    rng = random.Random(args.seed)
    cases = corpus_cases() + random_cases(args.random, rng)
    mismatches = 0
    fired = {}

    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = pathlib.Path(tmp)
        for left, a, right, b in cases:
            expected = resolve(left, a, right, b)
            observed = rust_resolve(binary, case_payload(left, a, right, b), tmpdir)
            expected_dict = expected.as_dict() if expected else None
            if observed != expected_dict:
                mismatches += 1
                print(f"  [MISMATCH] {left.id}#{a.id} vs {right.id}#{b.id}")
                print(f"    python={expected_dict}")
                print(f"    rust={observed}")
            if expected:
                fired[expected.rule] = fired.get(expected.rule, 0) + 1

    print(f"precedence parity: {len(cases)} cases, rules fired {dict(sorted(fired.items()))}, {mismatches} mismatch(es)")
    return 0 if mismatches == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
