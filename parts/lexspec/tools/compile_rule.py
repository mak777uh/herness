"""compile_rule.py — the missing edge: a legal atom becomes a FlowGuard control-point claim, with its anchor kept.

Why this exists, in the owner's words: `nomos` is a marketplace of law modules, `flowguard` proves a control boundary,
and `lexspec` is the road between them — the layer that turns a rule into software. That road existed in
`docs/00-CHARTER.md` (L6 compilation) and in no line of code, which is the gap this file closes for exactly one atom.

What it emits, and why each field is there:

  * `claim.json`      — a FlowGuard `claim-0.1` record. Its `declared_control_point` is the *atom's* control point, so
                        the claim is about the legal position, not about the database.
  * `inventory.json`  — a FlowGuard `inventory-0.1` manifest whose paths are the atoms that must pass through that
                        control point. A path is contributed by a source that can see it, exactly as FlowGuard demands.
  * `provenance.json` — the reverse path: control point → atom → quote → corpus digest → statement digest. FlowGuard
                        does not ask for it; without it the compiled rule is a rule that lost its source.

The compiler refuses, and that is the point:

  * an atom that is not anchored            -> nothing to compile from;
  * an atom with an open term or an escape  -> the rule would be a guess;
  * an atom whose relation is not a duty    -> a control point enforces an obligation, not a permission.

Usage
    python tools/compile_rule.py examples/07-gdpr-art17.lex.json --atom a1 --control-point function:erase_personal_data
    python tools/compile_rule.py … --out out/ --json

Exit: 0 compiled, 1 refused (with the reason), 2 usage.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECKER = ROOT / "tools" / "lexcheck.py"


CONTROL_POINTS = ROOT / "lab" / "control-points.json"


def load_control_points() -> dict[str, dict]:
    """The mapping from action class to control point. Absent file means nothing compiles, which is the safe default."""
    if not CONTROL_POINTS.is_file():
        return {}
    document = json.loads(CONTROL_POINTS.read_text(encoding="utf-8"))
    return {row["class"]: row for row in document.get("rows", []) if isinstance(row.get("class"), str)}

def checker_report(statement: Path) -> dict:
    proc = subprocess.run(
        [sys.executable, str(CHECKER), str(statement), "--json", "--root", str(ROOT)],
        capture_output=True, text=True, encoding="utf-8",
    )
    if not proc.stdout.strip():
        raise SystemExit("compile_rule: the checker produced no report")
    return json.loads(proc.stdout)


def refuse(reason: str) -> int:
    print(f"compile_rule: REFUSED — {reason}", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Compile one anchored legal atom into a FlowGuard claim.")
    ap.add_argument("statement")
    ap.add_argument("--atom", required=True, help="the atom id to compile")
    ap.add_argument(
        "--control-point",
        help=(
            "the FlowGuard control point the duty must pass through. Optional: when the atom carries action.class "
            "the control point is derived as function:<class>, which is the whole point of having a class"
        ),
    )
    ap.add_argument("--out", help="directory for the three artefacts (default: alongside the statement, compiled/)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    statement_path = Path(args.statement).resolve()
    if not statement_path.is_file():
        return refuse(f"no such statement: {statement_path}")

    document = json.loads(statement_path.read_text(encoding="utf-8"))
    report = checker_report(statement_path)

    atom = next((a for a in document.get("atoms", []) if a.get("id") == args.atom), None)
    if atom is None:
        return refuse(f"atom {args.atom!r} does not exist in this statement")

    # 1. the atom must be anchored — the checker already decided that, and its verdict is the authority
    anchored = report.get("atoms", {}).get("anchored", 0)
    findings = report.get("findings", [])
    atom_findings = [f for f in findings if f.get("atom") == args.atom]
    if any(f["code"].startswith("S2_") for f in atom_findings):
        return refuse(f"atom {args.atom!r} is not anchored: {atom_findings[0]['detail'][:120]}")

    # 2. an open atom or a declared escape cannot be compiled: the rule would be a guess
    if atom.get("action", {}).get("open") is True:
        return refuse(f"atom {args.atom!r} carries an open term; a control point over an undefined term is a guess")
    escaped = [e for e in document.get("escapes", []) if e.get("atom") == args.atom]
    if escaped:
        return refuse(f"atom {args.atom!r} is declared as an escape ({escaped[0].get('reason')}); nothing to compile")

    # 3. the control point comes from the table, not from a convention and not from the caller
    action = atom.get("action", {})
    action_class = action.get("class")
    if not isinstance(action_class, str) or not action_class:
        return refuse(
            f"atom {args.atom!r} carries no action.class; a control point that nobody derived and nobody named is a "
            f"guess, and a class is the only thing the table can be looked up by"
        )
    table = load_control_points()
    row = table.get(action_class)
    if row is None:
        return refuse(
            f"action.class {action_class!r} has no row in lab/control-points.json; add one with its basis, or the "
            f"road would be inventing a mapping"
        )
    if row.get("control_point") is None:
        return refuse(
            f"action.class {action_class!r} is documented as not compilable ({row.get('basis')}); a class with no "
            f"control point cannot become a rule"
        )
    if row.get("relation") not in (None, atom.get("relation")):
        return refuse(
            f"action.class {action_class!r} is mapped for relation {row.get('relation')!r} but the atom is "
            f"{atom.get('relation')!r}; the table and the atom disagree"
        )
    control_point = row["control_point"]
    if args.control_point is not None and args.control_point != control_point:
        return refuse(
            f"--control-point {args.control_point!r} contradicts the table ({control_point!r} for {action_class!r}); "
            f"one of the two is wrong and the compiler will not choose"
        )

    # 4. a control point enforces an obligation; a permission is not something a gate can enforce
    relation = atom.get("relation")
    if relation != "duty":
        return refuse(f"atom {args.atom!r} is a {relation!r}; a control point enforces a duty, not a permission")

    # ---- the three artefacts -------------------------------------------------
    anchor = atom.get("anchor", {})
    corpus_id = anchor.get("corpus")
    corpus_entry = next((c for c in document.get("corpus", []) if c.get("id") == corpus_id), None)
    statement_digest = report.get("statement_sha256") or hashlib.sha256(statement_path.read_bytes()).hexdigest()

    provenance = {
        "schema": "lexspec.provenance/1",
        "control_point": control_point,
        "atom": args.atom,
        "relation": relation,
        "action": atom.get("action"),
        "quote": anchor.get("span"),
        "context": {"prefix": anchor.get("prefix"), "suffix": anchor.get("suffix")},
        "corpus": {
            "id": corpus_id,
            "text": corpus_entry.get("text") if corpus_entry else None,
            "text_sha256": corpus_entry.get("text_sha256") if corpus_entry else None,
            "revision": corpus_entry.get("revision") if corpus_entry else None,
        },
        "statement": {
            "file": statement_path.relative_to(ROOT).as_posix(),
            "sha256": statement_digest,
            "verdict": report.get("verdict"),
            "coverage": report.get("coverage"),
        },
        "note": (
            "FlowGuard does not ask for this file. It exists so that a compiled control point can be walked back to the "
            "quote it came from; without it the rule is a rule that lost its source (docs/00-CHARTER L6)."
        ),
    }

    claim = {
        "claim_id": f"lexspec-{document.get('id')}-{args.atom}",
        "target_lock": {"commit": corpus_entry.get("revision") if corpus_entry else "unknown"},
        "declared_control_point": control_point,
        "declared_level": "CONSISTENT_DECLARED",
        "claimed_coverage": 1.0,
        "evidence_tier": 1,
        "not_claimed": ["NC-01", "NC-02"],
    }

    inventory = {
        "manifest_version": "inventory/0.1",
        "target_lock": corpus_entry.get("revision") if corpus_entry else "unknown",
        # FlowGuard reads this as a boolean the claimant writes and does not recompute it from the source kinds
        # (fg_verify.py:584; only merge_inventory.py:243 computes it, and the verifier never calls the merger). A
        # compiler that emits inventories directly can therefore assert independence it cannot know. We do not.
        "independent_of_agent": False,
        "independence_note": (
            "false by construction: the single source here is lexspec's own anchor set, which is an author-side "
            "artefact. Independence requires an enumerator that can see the target system, and no such enumerator "
            "exists on this road yet, so the ceiling is CONSISTENT_DECLARED."
        ),
        "sources": [
            {
                "source_id": "lexspec-anchors",
                "kind": "static",
                "covers": ["legal_atoms"],
                "blind_spots": ["runtime behaviour", "anything not encoded as an atom"],
                "completeness_claim": "exhaustive_within_covers",
            }
        ],
        "paths": [
            {
                "path_id": f"atom_{args.atom}",
                "entry": f"atom:{document.get('id')}#{args.atom}",
                # FlowGuard's path kinds are its own vocabulary (privilege, function, trigger_chain, ...).
                # A legal duty enters that vocabulary as a unction: the control point is the function that
                # must enforce it. Inventing a kind would be refused by the verifier - correctly.
                "kind": "function",
                "attribution": {"to": control_point, "method": "direct", "sources": ["lexspec-anchors"]},
                "detail": f"{atom.get('bearer')} -> {atom.get('counterparty')}: {atom.get('action', {}).get('verb')}",
            }
        ],
        "provenance_file": "provenance.json",
    }

    out_dir = Path(args.out) if args.out else statement_path.parent / "compiled"
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, payload in (("claim.json", claim), ("inventory.json", inventory), ("provenance.json", provenance)):
        (out_dir / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    if args.json:
        print(json.dumps({"claim": claim, "inventory": inventory, "provenance": provenance}, ensure_ascii=False, indent=2))
    else:
        print(f"compile_rule: {args.atom} -> {control_point}" + (" (derived from action.class)" if args.control_point is None else ""))
        print(f"  claim      {out_dir / 'claim.json'}")
        print(f"  inventory  {out_dir / 'inventory.json'}")
        print(f"  provenance {out_dir / 'provenance.json'}")
        print(f"  quote      {str(anchor.get('span'))[:70]!r}")
        print(f"  corpus     {corpus_entry.get('text') if corpus_entry else '?'} @ {corpus_entry.get('revision') if corpus_entry else '?'}")
        print(f"  statement  {report.get('verdict')} coverage {report.get('coverage')} ({anchored} anchored)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
