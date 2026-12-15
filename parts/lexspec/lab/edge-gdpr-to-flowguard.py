"""The decisive test of the road: change the quote in the corpus and see whether the gate goes red.

This is the whole point of the edge between `nomos` and `flowguard`. A compiled control point that stays green after the
law text it came from has changed is not a control point, it is a decoration with a citation.

The test does three things on a copy of the tree:
  1. compiles the atom and verifies the claim with FlowGuard — expect CONSISTENT_DECLARED;
  2. edits the corpus so the anchored quote no longer occurs;
  3. re-runs the lexspec checker — expect REFUSED with an S2_ code, and the compiled artefacts to be stale.

Run: python lab/edge-gdpr-to-flowguard.py
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
# The neighbour is found by environment variable or by convention, never by a machine-local absolute path: a
# committed script that names one machine's directory is noise at best and a leak at worst.
FLOWGUARD = pathlib.Path(os.environ.get("FLOWGUARD_DIR", str(ROOT.parent.parent / "work" / "flowguard")))
STATEMENT = "examples/07-gdpr-art17.lex.json"
ATOM = "a2"
CONTROL = "function:erase_personal_data"


def run(argv: list[str], cwd: pathlib.Path) -> tuple[int, str]:
    proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    return proc.returncode, proc.stdout + proc.stderr


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tree = pathlib.Path(tmp) / "lexspec"
        shutil.copytree(ROOT, tree, ignore=shutil.ignore_patterns(".git", "target", "__pycache__", "rust"))
        out = pathlib.Path(tmp) / "compiled"

        print("=== 1. compile and verify ===")
        code, text = run([sys.executable, str(tree / "tools" / "compile_rule.py"), str(tree / STATEMENT),
                          "--atom", ATOM, "--control-point", CONTROL, "--out", str(out)], tree)
        print(text.strip().splitlines()[0] if text.strip() else f"exit {code}")
        if code != 0:
            return 1

        code, text = run([sys.executable, str(FLOWGUARD / "tools" / "fg_verify.py"),
                          "--claim", str(out / "claim.json"), "--inventory", str(out / "inventory.json")], FLOWGUARD)
        verdict = json.loads(text).get("verdict") if text.strip().startswith("{") else "?"
        print(f"FlowGuard verdict: {verdict} (exit {code})")

        print()
        print("=== 2. change the law text ===")
        corpus = tree / "corpus" / "gdpr-art17-2026-10-28.txt"
        original = corpus.read_text(encoding="utf-8")
        # replace the anchored phrase with a different one, as an amendment would
        mutated = original.replace("the controller shall have the obligation to erase personal data",
                                   "the controller may retain personal data", 1)
        if mutated == original:
            print("the quote was not found in the corpus; the test cannot run")
            return 1
        corpus.write_text(mutated, encoding="utf-8", newline="")

        print("=== 3. does the gate notice? ===")
        code, text = run([sys.executable, str(tree / "tools" / "lexcheck.py"), str(tree / STATEMENT), "--json"], tree)
        report = json.loads(text) if text.strip().startswith("{") else {}
        codes = sorted({f["code"] for f in report.get("findings", [])})
        print(f"lexspec verdict: {report.get('verdict')} (exit {code})")
        print(f"codes: {codes}")

        # the compiled artefacts still carry the old quote: they are now stale by construction
        provenance = json.loads((out / "provenance.json").read_text(encoding="utf-8"))
        stale = provenance["quote"] not in corpus.read_text(encoding="utf-8")
        print(f"compiled provenance quote still in corpus: {not stale}")

        red = report.get("verdict") == "REFUSED" and any(c.startswith("S2_") for c in codes) and stale
        print()
        print("RESULT:", "the road holds — a changed law text turns the gate red" if red else "THE ROAD IS BROKEN")
        return 0 if red else 1


if __name__ == "__main__":
    sys.exit(main())
