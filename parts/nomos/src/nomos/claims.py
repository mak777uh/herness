"""Claims against a stack: supported, contradicted, undetermined, not mentioned.

Equivalence asks "does the candidate say the same thing". A claim asks a smaller and
more practical question: "does this stack actually support this statement". The shape
is ContractNLI's (entailment / contradiction / not mentioned) with evidence, and the
opposition relation is Hohfeld's: a duty is the opposite of a privilege, a right of a
no-right, a power of a disability, a liability of an immunity.

A claim is not a legal question and the answer is not a legal opinion: it says what
the encoded stack contains, with the atoms that produced the answer. Whether the stack
is right about the law is the question the rest of the tool refuses to answer.
"""

from __future__ import annotations

import json
from pathlib import Path

from .compat import INACTIVE_STATUSES, NOT_CLAIMED
from .model import RELATIONS

METHOD = "nomos.claims/1"

OPPOSITES = {
    "right": "no_right",
    "no_right": "right",
    "duty": "privilege",
    "privilege": "duty",
    "power": "disability",
    "disability": "power",
    "liability": "immunity",
    "immunity": "liability",
}

VERDICTS = ("SUPPORTED", "CONTRADICTED", "UNDETERMINED", "NOT_MENTIONED", "CONFLICTED")

NOT_CLAIMED_CLAIMS = tuple(NOT_CLAIMED) + (
    {"code": "NC-20", "text": "A verdict describes the encoded stack, not the law in force or its application in practice."},
)


def load_claims(path: Path) -> dict:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("schema") != "nomos.claims/1":
        raise ValueError(f"{path}: expected schema nomos.claims/1")
    claims = payload.get("claims")
    if not isinstance(claims, list) or not claims:
        raise ValueError(f"{path}: no claims")
    for claim in claims:
        for field in ("id", "actor", "action", "relation"):
            if not claim.get(field):
                raise ValueError(f"{path}: claim {claim.get('id', '?')} lacks {field}")
        if claim["relation"] not in RELATIONS:
            raise ValueError(f"{path}: claim {claim['id']} relation {claim['relation']!r} is not Hohfeldian")
    return payload


def _actor_matches(atom, actor: str) -> bool:
    return atom.bearer == actor or atom.bearer == "any" or actor == "any"


def _covers(atom, claim: dict) -> bool:
    """The claim describes a case; the atom applies when its conditions include it."""
    wanted = set(claim.get("conditions") or [])
    return wanted.issubset(set(atom.conditions))


def _evaluate_claim(registry, modules, claim: dict) -> dict:
    candidates = []
    for module in modules:
        if module.status in INACTIVE_STATUSES:
            continue
        for atom in module.atoms:
            if atom.action.action_class != claim["action"]:
                continue
            if not _actor_matches(atom, claim["actor"]):
                continue
            if not _covers(atom, claim):
                continue
            if claim.get("object") and atom.action.object != claim["object"]:
                continue
            candidates.append((module, atom))

    evidence = [
        {
            "atom": f"{module.id}#{atom.id}",
            "relation": atom.relation,
            "force": atom.deontic,
            "applies": atom.applies,
            "status": module.status,
            "anchor": atom.anchor.sha256 if atom.anchor else None,
        }
        for module, atom in candidates
    ]

    with_standard = [c for c in candidates if c[1].standards]
    if with_standard:
        module, atom = with_standard[0]
        return {
            "id": claim["id"],
            "text": claim.get("text", ""),
            "claim": {k: claim[k] for k in ("actor", "action", "relation", "conditions") if k in claim},
            "verdict": "UNDETERMINED",
            "reason": f"atom {module.id}#{atom.id} carries an evaluative standard; the stack cannot answer it",
            "evidence": [{"atom": f"{module.id}#{atom.id}", "relation": atom.relation,
                          "force": atom.deontic, "applies": atom.applies, "status": module.status,
                          "anchor": atom.anchor.sha256 if atom.anchor else None}],
        }

    same = [c for c in candidates if c[1].relation == claim["relation"] and c[1].applies is True]
    opposite = [c for c in candidates if OPPOSITES.get(c[1].relation) == claim["relation"] and c[1].applies is True]
    unstated = [c for c in candidates if c[1].applies is None]

    if same and opposite:
        verdict, reason = "CONFLICTED", "the stack both supports and contradicts this claim"
    elif same:
        verdict, reason = "SUPPORTED", "an atom with the same relation is in force"
    elif opposite:
        verdict, reason = "CONTRADICTED", "the stack holds the opposite relation"
    elif unstated:
        verdict, reason = "UNDETERMINED", "the matching atom does not state whether it applies"
    elif candidates:
        verdict, reason = "UNDETERMINED", "a related atom exists, but with neither the same nor the opposite relation"
    else:
        verdict, reason = "NOT_MENTIONED", "no atom in the stack covers this action and actor"

    return {
        "id": claim["id"],
        "text": claim.get("text", ""),
        "claim": {k: claim[k] for k in ("actor", "action", "relation", "conditions") if k in claim},
        "verdict": verdict,
        "reason": reason,
        "evidence": evidence,
    }


def evaluate(registry, stack_raw: dict, claims_payload: dict) -> dict:
    modules = [registry.get(module_id) for module_id in stack_raw["modules"]]
    modules = [m for m in modules if m is not None]
    rows = [_evaluate_claim(registry, modules, claim) for claim in claims_payload["claims"]]
    counts = {verdict: sum(1 for row in rows if row["verdict"] == verdict) for verdict in VERDICTS}
    return {
        "schema": "nomos.claims.report/1",
        "method": METHOD,
        "stack": stack_raw["id"],
        "claims": rows,
        "counts": counts,
        "not_claimed": [dict(item) for item in NOT_CLAIMED_CLAIMS],
    }


def render(report: dict) -> str:
    counts = report["counts"]
    summary = "  ".join(f"{name.lower()} {counts[name]}" for name in VERDICTS if counts[name])
    lines = [f"claims against {report['stack']}: {len(report['claims'])} ({summary})"]
    for row in report["claims"]:
        lines.append(f"  {row['verdict']:<13} {row['id']}: {row['text'] or row['reason']}")
        if row["verdict"] in ("CONTRADICTED", "CONFLICTED", "UNDETERMINED") and row["evidence"]:
            lines.append("                evidence: " + ", ".join(e["atom"] for e in row["evidence"][:3]))
    lines.append("")
    for nc in report["not_claimed"]:
        lines.append(f"{nc['code']}  {nc['text']}")
    return "\n".join(lines)
