"""Equivalence: do two stacks regulate the same thing the same way?

Precedence chooses a winner. Equivalence asks a different question: given a
reference stack, how far does a candidate deviate, atom by atom? The answer is
reported on two axes that are not the same thing:

* **coverage** — is the reference atom present at all in the candidate?
* **width** — does the candidate apply in the same cases (conditions), with the
  same force (duty / prohibition / permission), with the same quantity?

Deviations are named, not scored. "Narrower" is not a defect: a territory may
deliberately adopt a narrower permission. Hiding that behind a similarity score
would be the same mistake as a single star rating.

The operation is deliberately atom-level and refuses to total up: a stack is
equivalent only if every reference atom has an equal counterpart and nothing
important is extra. Anything else is a list of differences for a human.
"""

from __future__ import annotations

from .compat import OBJECT_SUBSUMES, conditions_disjoint
from .model import Atom, Module

METHOD = "nomos.equivalence/1"

VERDICT_ORDER = {"EQUIVALENT": 0, "EQUIVALENT_WITH_DEVIATIONS": 1, "NOT_COMPARABLE": 2, "DIVERGENT": 3}

NOT_CLAIMED = (
    {"code": "NC-10", "text": "Equivalence is asserted over the atoms encoded, not over legal effect: two norms can be formally equal and practically different."},
    {"code": "NC-11", "text": "A narrower candidate is a deviation, not a defect; the territory may have chosen it deliberately."},
)


def _actor_key(actor: str, crosswalk: dict) -> str:
    return str(crosswalk.get("actors", {}).get(actor, actor))


def _objects_overlap(a: str, b: str) -> bool:
    return a == b or b in OBJECT_SUBSUMES.get(a, set()) or a in OBJECT_SUBSUMES.get(b, set())


def _conditions(atom: Atom) -> frozenset[str]:
    return frozenset(atom.conditions)


def _relation(reference: Atom, candidate: Atom, action_relation: str = "same") -> tuple[str, str]:
    """Return (relation, detail) for a matched pair."""
    if reference.deontic != candidate.deontic:
        return "DIFFERENT", f"force {reference.deontic} vs {candidate.deontic}"

    if reference.quantity != candidate.quantity:
        return "DIFFERENT", f"quantity {reference.quantity!r} vs {candidate.quantity!r}"

    narrower: list[str] = []
    broader: list[str] = []
    if action_relation == "narrower":
        narrower.append(f"candidate act {candidate.action.action_class} is a sub-act of {reference.action.action_class}")
    elif action_relation == "broader":
        broader.append(f"candidate act {candidate.action.action_class} is a super-act of {reference.action.action_class}")

    ref_conditions, cand_conditions = _conditions(reference), _conditions(candidate)
    if ref_conditions < cand_conditions:
        narrower.append(f"candidate adds {sorted(cand_conditions - ref_conditions)}")
    elif cand_conditions < ref_conditions:
        broader.append(f"candidate drops {sorted(ref_conditions - cand_conditions)}")
    elif ref_conditions != cand_conditions:
        return "DIFFERENT", f"conditions differ: +{sorted(cand_conditions - ref_conditions)} / -{sorted(ref_conditions - cand_conditions)}"

    if narrower and broader:
        return "DIFFERENT", "; ".join(narrower + broader)
    if narrower:
        return "NARROWER", "; ".join(narrower)
    if broader:
        return "BROADER", "; ".join(broader)
    return "EQUAL", "same act, conditions and quantity"


def _jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    if not a and not b:
        return 1.0
    union = a | b
    return len(a & b) / len(union) if union else 1.0


def _action_relation(reference: str, candidate: str, crosswalk: dict) -> str | None:
    """same | narrower | broader | None — is the candidate act a sub-act of the reference?"""
    if reference == candidate:
        return "same"
    actions = crosswalk.get("actions", {})
    if candidate in actions.get(reference, []):
        return "narrower"
    if reference in actions.get(candidate, []):
        return "broader"
    return None


def _match_score(reference: Atom, candidate: Atom, action_relation: str) -> float:
    """How good a counterpart is this? Only called for candidate acts that are comparable."""
    score = 3.0 if reference.deontic == candidate.deontic else 0.0
    score += 1.0 if action_relation == "same" else 0.3
    score += 1.0 if reference.action.object == candidate.action.object else 0.5
    score += _jaccard(_conditions(reference), _conditions(candidate))
    score += 0.5 if reference.quantity == candidate.quantity else 0.0
    return score


def _assign_pairs(reference_atoms, candidate_atoms, crosswalk: dict) -> tuple[dict, set, set]:
    """One-to-one assignment: a candidate atom can fill at most one reference slot.

    Greedy by score, deterministic on ties. Greedy is deliberate: a globally
    optimal assignment would hide disagreements behind an optimisation, and the
    point of this operation is to expose them.
    """
    scored = []
    for ref_index, (ref_module, ref_atom) in enumerate(reference_atoms):
        ref_actor = _actor_key(ref_atom.actor, crosswalk)
        for cand_index, (cand_module, cand_atom) in enumerate(candidate_atoms):
            if _actor_key(cand_atom.actor, crosswalk) != ref_actor:
                continue
            action_relation = _action_relation(ref_atom.action.action_class, cand_atom.action.action_class, crosswalk)
            if action_relation is None:
                continue
            if not _objects_overlap(ref_atom.action.object, cand_atom.action.object):
                continue
            if conditions_disjoint(ref_atom, cand_atom):
                continue
            score = _match_score(ref_atom, cand_atom, action_relation)
            scored.append((score, ref_index, cand_index))

    scored.sort(key=lambda item: (-item[0], item[1], item[2]))
    assignment: dict[int, int] = {}
    used_ref: set[int] = set()
    used_cand: set[int] = set()
    for score, ref_index, cand_index in scored:
        if ref_index in used_ref or cand_index in used_cand:
            continue
        assignment[ref_index] = cand_index
        used_ref.add(ref_index)
        used_cand.add(cand_index)
    return assignment, used_ref, used_cand


def compare(reference_ids, candidate_ids, registry, crosswalk: dict | None = None) -> dict:
    crosswalk = crosswalk or {"actors": {}}
    reference_modules = [registry.get(mid) for mid in reference_ids if registry.get(mid) is not None]
    candidate_modules = [registry.get(mid) for mid in candidate_ids if registry.get(mid) is not None]

    reference_atoms = [(m, a) for m in reference_modules for a in m.atoms]
    candidate_atoms = [(m, a) for m in candidate_modules for a in m.atoms]
    reference_atoms.sort(key=lambda pair: (pair[0].id, pair[1].id))
    candidate_atoms.sort(key=lambda pair: (pair[0].id, pair[1].id))

    rows = []
    assignment, used_ref, used_cand = _assign_pairs(reference_atoms, candidate_atoms, crosswalk)
    for ref_index, (module, atom) in enumerate(reference_atoms):
        if ref_index not in assignment:
            rows.append(
                {
                    "reference": f"{module.id}#{atom.id}",
                    "candidate": None,
                    "relation": "MISSING",
                    "detail": "no candidate atom with the same class, actor, object and compatible conditions",
                }
            )
            continue
        cand_module, cand_atom = candidate_atoms[assignment[ref_index]]
        action_relation = _action_relation(atom.action.action_class, cand_atom.action.action_class, crosswalk) or "same"
        relation, detail = _relation(atom, cand_atom, action_relation)
        rows.append(
            {
                "reference": f"{module.id}#{atom.id}",
                "candidate": f"{cand_module.id}#{cand_atom.id}",
                "relation": relation,
                "detail": detail,
                "reference_force": atom.deontic,
                "candidate_force": cand_atom.deontic,
            }
        )

    for cand_index, (module, atom) in enumerate(candidate_atoms):
        if cand_index in used_cand:
            continue
        rows.append(
            {
                "reference": None,
                "candidate": f"{module.id}#{atom.id}",
                "relation": "EXTRA",
                "detail": "the candidate regulates an atom the reference does not",
            }
        )

    relations = [row["relation"] for row in rows]
    if any(r in ("DIFFERENT", "MISSING") for r in relations):
        verdict = "DIVERGENT"
    elif any(r in ("NARROWER", "BROADER") for r in relations):
        verdict = "EQUIVALENT_WITH_DEVIATIONS"
    elif all(r == "EQUAL" for r in relations) and rows:
        verdict = "EQUIVALENT"
    else:
        verdict = "NOT_COMPARABLE"

    counts = {key: relations.count(key) for key in ("EQUAL", "NARROWER", "BROADER", "DIFFERENT", "MISSING", "EXTRA")}
    return {
        "schema": "nomos.equivalence/1",
        "method": METHOD,
        "reference": list(reference_ids),
        "candidate": list(candidate_ids),
        "crosswalk": crosswalk,
        "verdict": verdict,
        "counts": counts,
        "atoms": len(rows),
        "rows": rows,
        "not_claimed": [dict(x) for x in NOT_CLAIMED],
    }
