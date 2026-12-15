"""Coverage and independence against a declared Universe of Cases.

Alchourrón and Bulygin define completeness and independence only *relative to* a
universe of cases and a universe of solutions. This module makes that relative
claim measurable:

* a **question** declares the case (actor, action class, object, conditions) and the
  force a regime is expected to produce;
* a question is **covered** when an atom of the corpus answers it: same actor,
  same action class, same object, the question's conditions are a subset of the
  atom's, and the atom's deontic force is the expected one;
* an atom is **redundant** when removing it changes no answer.

What this is not: a legal decision. Matching is retrieval over encoded atoms, not
an interpretation of the law, and a covered question says "the corpus contains an
atom that answers this", not "this is the law".
"""

from __future__ import annotations

import json
from pathlib import Path

from .cells import _actor
from .compat import INACTIVE_STATUSES
from .store import load_crosswalk

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_UC = ROOT / "evaluation" / "uc" / "data-protection.json"
UC_DIR = ROOT / "evaluation" / "uc"


def load_uc(path: Path | None = None) -> dict:
    path = DEFAULT_UC if path is None else Path(path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema") != "nomos.uc/1":
        raise ValueError(f"{path}: expected schema nomos.uc/1")
    if not payload.get("questions"):
        raise ValueError(f"{path}: a universe of cases needs at least one question")
    return payload


def _atoms(registry) -> list[tuple]:
    return [(module, atom) for module in registry.modules
            if module.status not in INACTIVE_STATUSES for atom in module.atoms]


def _answers(question: dict, atoms: list[tuple], crosswalk: dict) -> list[tuple]:
    """An atom answers a question when its preconditions are facts of the case.

    The case lists the facts; the atom is satisfied if it asks for nothing beyond
    them. The direction matters: `atom.conditions <= case.conditions`, not the
    other way round, or an atom with fewer requirements would "cover" a case it
    knows nothing about.
    """
    expected = question["expected"]
    facts = set(question.get("conditions", []))
    required = set(question.get("requires", []))
    actor = _actor(question["actor"], crosswalk)
    out = []
    for module, atom in atoms:
        if atom.action.action_class != question["action_class"]:
            continue
        if _actor(atom.bearer, crosswalk) != actor:
            continue
        if atom.action.object != question["object"]:
            continue
        if not set(atom.conditions) <= facts:
            continue
        if not required <= set(atom.conditions):
            continue
        if atom.deontic != expected:
            continue
        out.append((module, atom))
    return out


def evaluate(registry, uc: dict | None = None) -> dict:
    uc = load_uc() if uc is None else uc
    if not uc.get("questions"):
        raise ValueError("a universe of cases needs at least one question")
    crosswalk = load_crosswalk()
    atoms = _atoms(registry)
    rows = []
    for question in uc["questions"]:
        answers = _answers(question, atoms, crosswalk)
        rows.append({
            "id": question["id"],
            "question": question.get("question", ""),
            "covered": bool(answers),
            "answers": [f"{module.id}#{atom.id}" for module, atom in answers],
        })
    covered = sum(1 for row in rows if row["covered"])

    baseline = {row["id"] for row in rows if row["covered"]}
    redundant = []
    for index, (module, atom) in enumerate(atoms):
        without = atoms[:index] + atoms[index + 1:]
        surviving = {question["id"] for question in uc["questions"] if _answers(question, without, crosswalk)}
        if surviving == baseline:
            redundant.append(f"{module.id}#{atom.id}")

    total = len(rows)
    return {
        "schema": "nomos.coverage.report/1",
        "uc": uc.get("id"),
        "questions": total,
        "covered": covered,
        "coverage": round(covered / total, 3) if total else 0.0,
        "missing": [row["id"] for row in rows if not row["covered"]],
        "rows": rows,
        "atoms": len(atoms),
        "redundant": sorted(redundant),
        "independence": round(1 - len(redundant) / len(atoms), 3) if atoms else 0.0,
    }


def evaluate_all(registry) -> dict:
    """Every declared universe, so a sphere cannot be quoted without the others."""
    reports = []
    for path in sorted(UC_DIR.glob("*.json")):
        uc = load_uc(path)
        report = evaluate(registry, uc)
        reports.append({"uc": report["uc"], "covered": report["covered"],
                        "questions": report["questions"], "coverage": report["coverage"],
                        "missing": report["missing"], "redundant": len(report["redundant"]),
                        "atoms": report["atoms"]})
    return {"schema": "nomos.coverage.all/1", "spheres": reports}


def render(report: dict) -> str:
    lines = [
        f"coverage: {report['covered']}/{report['questions']} questions covered "
        f"({report['coverage']:.0%}) · universe {report['uc']}",
        f"independence: {report['atoms'] - len(report['redundant'])}/{report['atoms']} atoms change an answer "
        f"({report['independence']:.0%})",
    ]
    for row in report["rows"]:
        if not row["covered"]:
            lines.append(f"  gap  {row['id']:<26} {row['question']}")
    return "\n".join(lines)
