"""Cell relations and checks: typed mappings, correlative gaps, dead cells.

Borrowed from NIST IR 8477 (relationship type + rationale) and from Hohfeld
(the counterparty is part of the relation, not metadata). Both are recorded as
signals, not refusals: a catalogue can legitimately contain a dead cell, but the
report must say so instead of implying coverage.
"""

from __future__ import annotations

from . import refusals
from .compat import INACTIVE_STATUSES

RELATIONS = ("equal", "subset", "superset", "intersects", "no_relationship")


def _conditions(atom) -> set[str]:
    return set(atom.conditions)


def relate(left, right) -> str:
    """Classify two atoms with the same action class and actor (NIST IR 8477 style)."""
    if left.action.object != right.action.object:
        return "no_relationship"
    if (left.counterparty or "any") != (right.counterparty or "any"):
        return "no_relationship"
    if left.deontic != right.deontic or left.relation != right.relation:
        return "no_relationship"
    a, b = _conditions(left), _conditions(right)
    if a == b:
        return "equal"
    if a < b:
        return "subset"
    if b < a:
        return "superset"
    return "intersects"


def relations(registry) -> dict:
    modules = [m for m in registry.modules if m.status not in INACTIVE_STATUSES]
    atoms = [(m, a) for m in modules for a in m.atoms]
    counts = {name: 0 for name in RELATIONS}
    rows: list[dict] = []
    groups: dict[tuple, list] = {}
    for module, atom in atoms:
        groups.setdefault((atom.action.action_class, atom.bearer, atom.counterparty or "any"), []).append((module, atom))
    for group in groups.values():
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                left_mod, left = group[i]
                right_mod, right = group[j]
                relation = relate(left, right)
                counts[relation] += 1
                rows.append({
                    "left": f"{left_mod.id}#{left.id}",
                    "right": f"{right_mod.id}#{right.id}",
                    "action_class": left.action.action_class,
                    "relation": relation,
                })
    rows.sort(key=lambda row: (row["action_class"], row["left"], row["right"]))
    return {"counts": counts, "rows": rows}


def check(registry, stack_action_classes: set[str] | None = None) -> list[dict]:
    modules = [m for m in registry.modules if m.status not in INACTIVE_STATUSES]
    findings: list[dict] = []

    rights = {
        (m.id, a.action.action_class): a.counterparty
        for m in modules
        for a in m.atoms
        if a.relation == "right" and a.counterparty
    }
    duties = {
        (a.action.action_class, a.bearer)
        for m in modules
        for a in m.atoms
        if a.relation == "duty"
    }
    for (module_id, action_class), counterparty in sorted(rights.items()):
        if (action_class, counterparty) not in duties:
            findings.append(refusals.finding(
                "X1_CORRELATIVE_UNENCODED",
                f"{module_id}#{action_class}",
                f"a duty cell for {counterparty} on this action",
                "the right has no encoded correlative duty",
            ))

    if stack_action_classes is not None:
        for m in modules:
            for a in m.atoms:
                if a.action.action_class not in stack_action_classes:
                    findings.append(refusals.finding(
                        "X2_DEAD_CELL",
                        f"{m.id}#{a.id}",
                        "a stack that uses this action class",
                        "no stack references it",
                    ))
    return findings


def render(payload: dict) -> str:
    counts = payload["relations"]["counts"]
    summary = "  ".join(f"{name} {counts[name]}" for name in RELATIONS if counts[name])
    lines = [f"cell relations: {sum(counts.values())} pairs ({summary or 'none'})"]
    for finding in payload["findings"]:
        lines.append(f"  [{finding['code']}] {finding['subject']}: {finding['observed']}")
    return "\n".join(lines)
