"""Ratings: quality of a module *as a component*, never political desirability.

A single star rating of a law would be captured by politics within a week. So a
rating here is a small vector of things that can be counted from the artifact
itself, each with the finding it came from and the weight it carried:

=============  ====  ============================================================
dimension      w     what it counts
=============  ====  ============================================================
traceability   0.30  anchored atoms, source strength, human review
closure        0.25  applicability stated, escapes consistent, terms closed
enforceability 0.25  prohibitions with a sanction, duties with a procedure
definitions    0.10  terms defined and actually used
specificity    0.10  conditions and parameters per atom (vague norms score low)
=============  ====  ============================================================

Every rating names the method version, the evidence, and the fact that it does
not measure desirability or legal merit. A rating without a method is an
opinion (``C8_RATING_METHOD_MISSING``).
"""

from __future__ import annotations

from . import refusals
from .model import Module

METHOD = "nomos.rating/1"
WEIGHTS = {
    "traceability": 0.30,
    "closure": 0.25,
    "enforceability": 0.25,
    "definitions": 0.10,
    "specificity": 0.10,
}

_SOURCE_STRENGTH = {"official": 1.0, "official-mirror": 0.9, "consolidated": 0.75, "secondary": 0.5, "authored": 0.55}


def _clamp(value: float) -> float:
    return max(0.0, min(100.0, value))


def _traceability(module: Module, source_kind: str) -> tuple[float, list[str]]:
    atoms = module.atoms or ()
    if not atoms:
        return 0.0, ["no atoms"]
    anchored = sum(1 for a in atoms if a.anchor and a.anchor.sha256)
    ratio = anchored / len(atoms)
    strength = _SOURCE_STRENGTH.get(source_kind, 0.4)
    method = str(module.extraction.get("method", "unknown"))
    reviewed = bool(module.extraction.get("reviewed_by"))
    review_bonus = 0.1 if reviewed else 0.0
    score = 100.0 * (0.55 * ratio + 0.35 * strength + review_bonus)
    return _clamp(score), [f"anchored {anchored}/{len(atoms)}", f"source {source_kind}", f"method {method}"]


def _closure(module: Module) -> tuple[float, list[str]]:
    atoms = module.atoms or ()
    if not atoms:
        return 0.0, ["no atoms"]
    stated = sum(1 for a in atoms if a.applies is not None)
    escaped = {e.get("atom") for e in module.escapes}
    fresh = sum(1 for a in atoms if a.applies is not True and a.id in escaped)
    open_atoms = sum(1 for a in atoms if a.applies is not True)
    score = 100.0 * (0.6 * stated / len(atoms) + 0.4 * (fresh / open_atoms if open_atoms else 1.0))
    return _clamp(score), [f"applies stated {stated}/{len(atoms)}", f"escapes {fresh}/{open_atoms} open atoms"]


def _enforceability(module: Module, registry) -> tuple[float, list[str]]:
    duties = [a for a in module.atoms if a.deontic == "O"]
    prohibitions = [a for a in module.atoms if a.deontic == "F"]
    implemented = set()
    sanctioned = set()
    for m in registry.modules:
        if module.id in (m.implements or ()):
            implemented.add(m.id)
            if "sanction" in (m.tags or ()):
                sanctioned.add(m.id)
    duty_score = 1.0 if not duties else (1.0 if implemented else 0.0)
    prohibition_score = 1.0 if not prohibitions else (1.0 if sanctioned else 0.0)
    score = 100.0 * (0.5 * duty_score + 0.5 * prohibition_score)
    evidence = [f"duties {len(duties)}, prohibitions {len(prohibitions)}"]
    if duties and not implemented:
        evidence.append("no implementing procedure")
    if prohibitions and not sanctioned:
        evidence.append("no sanction")
    return _clamp(score), evidence


def _definitions(module: Module) -> tuple[float, list[str]]:
    terms = module.terms or ()
    if not terms:
        return 100.0, ["no terms declared"]
    closed = sum(1 for t in terms if t.status == "closed")
    used = 0
    for term in terms:
        haystack = " ".join(
            [str(a.note) for a in module.atoms]
            + [a.action.object for a in module.atoms]
            + [a.action.verb for a in module.atoms]
            + [c for a in module.atoms for c in a.conditions]
        )
        if term.name in haystack:
            used += 1
    score = 100.0 * (0.7 * closed / len(terms) + 0.3 * used / len(terms))
    return _clamp(score), [f"closed terms {closed}/{len(terms)}", f"used {used}/{len(terms)}"]


def _specificity(module: Module) -> tuple[float, list[str]]:
    atoms = module.atoms or ()
    if not atoms:
        return 0.0, ["no atoms"]
    total = sum(len(a.conditions) + (len(a.quantity) if isinstance(a.quantity, dict) else 0) for a in atoms)
    per_atom = total / len(atoms)
    # 0 conditions = vague (40), 1 = 70, 2 = 90, 3+ = 100
    score = _clamp(40 + 20 * min(per_atom, 3))
    return score, [f"{per_atom:.2f} conditions/params per atom"]


def rate(module: Module, registry) -> dict:
    source = registry.sources.get(module.source)
    kind = source.kind if source else "unknown"
    dims = {
        "traceability": _traceability(module, kind),
        "closure": _closure(module),
        "enforceability": _enforceability(module, registry),
        "definitions": _definitions(module),
        "specificity": _specificity(module),
    }
    total = 0.0
    dimensions = {}
    for name, (score, evidence) in dims.items():
        weight = WEIGHTS[name]
        total += score * weight
        dimensions[name] = {"score": round(score, 1), "weight": weight, "evidence": evidence}

    score = round(total, 1)
    band = "A" if score >= 85 else "B" if score >= 70 else "C" if score >= 50 else "D"
    flags: list[dict] = []
    if module.extraction.get("method") == "model" and not module.extraction.get("reviewed_by"):
        flags.append(refusals.finding("C9_CLAIM_STRONG_WORD", module.id, "human review for model-assisted extraction", "unreviewed"))
    if kind in ("secondary", "unknown"):
        flags.append(refusals.finding("C4_SOURCE_WEAK", module.id, "official source", kind))
    if kind == "authored":
        flags.append(refusals.finding("C4_SOURCE_AUTHORED", module.id, "an official reference", "authored text"))

    return {
        "schema": "nomos.rating/1",
        "module": module.id,
        "module_digest": module.digest,
        "method": METHOD,
        "score": score,
        "band": band,
        "dimensions": dimensions,
        "flags": flags,
        "not_claimed": "Component quality only: this score does not measure legal merit, fairness or political desirability.",
    }
