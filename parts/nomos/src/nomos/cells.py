"""Cells: the invariant units a territory actually assembles, not laws and not editions.

A *cell* is one Hohfeldian relation about one action class, one actor role and one object,
after the crosswalk. Conditions are **variants** of the cell, not new cells; an edition is
a version of the text, not a new cell.

This is the answer to "which of the endless statutes and versions do we need": we need the
cells that recur across orders and that participate in assembly. The report classifies each
cell as an `archetype` (seen in two or more orders), a `candidate` (one order, one module)
or a `variant set` (several condition sets under one signature).
"""

from __future__ import annotations

from .compat import INACTIVE_STATUSES

METHOD = "nomos.cells/1"

NOT_CLAIMED_CELLS = (
    {"code": "NC-23", "text": "A cell is an encoding signature, not a legal concept recognised by any order."},
    {"code": "NC-24", "text": "Recurrence across orders is evidence of usefulness, not of correctness or of equivalence."},
    {"code": "NC-25", "text": "The cell set is a candidate core, not a complete inventory of any sphere of life."},
)


def _actor(role: str | None, crosswalk: dict) -> str:
    return (crosswalk.get("actors") or {}).get(role or "any", role or "any")


def _object(obj: str, crosswalk: dict) -> str:
    return (crosswalk.get("objects") or {}).get(obj, obj)


def _correlative(atom) -> tuple[str, str, str, str | None]:
    """A right and its correlative duty are two projections of one relation.

    The strict signature keeps the side (who bears the right), because assembly
    needs to know it. The correlative signature asks the other question: do two
    orders encode the *same relation*, one as a right and the other as a duty? For
    that, the right is read from the side that owes: `data_subject right against
    controller` and `controller duty toward data_subject` become the same tuple.
    """
    if atom.relation == "right":
        return ("duty", "O", atom.counterparty or "any", atom.bearer)
    if atom.relation == "duty":
        return ("duty", atom.deontic, atom.bearer, atom.counterparty)
    if atom.relation == "no_right":
        return ("privilege", "P", atom.counterparty or "any", atom.bearer)
    if atom.relation == "liability":
        return ("power", "NONE", atom.counterparty or "any", atom.bearer)
    return (atom.relation, atom.deontic, atom.bearer, atom.counterparty)


def signature(atom, crosswalk: dict, correlative: bool = False) -> tuple:
    """A cell is a directed relation: the counterparty is part of it (Markovich)."""
    if correlative:
        relation, force, bearer, counterparty = _correlative(atom)
        return (
            atom.action.action_class,
            relation,
            force,
            _actor(bearer, crosswalk),
            _actor(counterparty, crosswalk),
            _object(atom.action.object, crosswalk),
        )
    return (
        atom.action.action_class,
        atom.relation,
        atom.deontic,
        _actor(atom.bearer, crosswalk),
        _actor(atom.counterparty, crosswalk),
        _object(atom.action.object, crosswalk),
    )


def report(registry, min_orders: int = 2, correlative: bool = False) -> dict:
    crosswalk = getattr(registry, "crosswalk", None) or {}
    groups: dict[tuple, list] = {}
    for module, atom in registry.atoms():
        if module.status in INACTIVE_STATUSES:
            continue
        groups.setdefault(signature(atom, crosswalk, correlative), []).append((module, atom))

    cells: list[dict] = []
    for key, members in sorted(groups.items()):
        orders = sorted({module.jurisdiction for module, _ in members})
        modules = sorted({module.id for module, _ in members})
        variants = sorted({tuple(sorted(atom.conditions)) for _, atom in members})
        cells.append({
            "cell": {
                "action_class": key[0],
                "relation": key[1],
                "force": key[2],
                "actor": key[3],
                "counterparty": key[4],
                "object": key[5],
            },
            "orders": orders,
            "modules": modules,
            "variants": [list(variant) for variant in variants],
            "kind": "archetype" if len(orders) >= min_orders else "candidate",
            "with_standard": any(atom.standards for _, atom in members),
        })

    archetypes = [cell for cell in cells if cell["kind"] == "archetype"]
    candidates = [cell for cell in cells if cell["kind"] == "candidate"]
    coverage: dict[str, int] = {}
    for cell in cells:
        for order in cell["orders"]:
            coverage[order] = coverage.get(order, 0) + 1

    return {
        "schema": "nomos.cells.report/1",
        "method": METHOD,
        "min_orders": min_orders,
        "cells": cells,
        "counts": {
            "cells": len(cells),
            "archetypes": len(archetypes),
            "candidates": len(candidates),
            "with_variants": sum(1 for cell in cells if len(cell["variants"]) > 1),
            "with_standards": sum(1 for cell in cells if cell.get("with_standard")),
        },
        "coverage": dict(sorted(coverage.items())),
        "not_claimed": [dict(item) for item in NOT_CLAIMED_CELLS],
    }


def core(payload: dict) -> list[dict]:
    """The minimal set: archetypes only, one entry per signature."""
    return [cell for cell in payload["cells"] if cell["kind"] == "archetype"]


def render(payload: dict) -> str:
    counts = payload["counts"]
    lines = [
        f"cells: {counts['cells']} signatures — {counts['archetypes']} archetypes, "
        f"{counts['candidates']} candidates, {counts['with_variants']} with variants",
    ]
    for cell in payload["cells"]:
        mark = "A" if cell["kind"] == "archetype" else "c"
        orders = "+".join(cell["orders"])
        variants = len(cell["variants"])
        variant_note = f"  variants {variants}" if variants > 1 else ""
        lines.append(
            f"  {mark} {cell['cell']['action_class']:<24} {cell['cell']['relation']:<10} "
            f"{cell['cell']['force']:<4} {cell['cell']['actor']:<18} -> {cell['cell']['counterparty']:<18} "
            f"[{orders}]{variant_note}"
        )
    lines.append("")
    for nc in payload["not_claimed"]:
        lines.append(f"{nc['code']}  {nc['text']}")
    return "\n".join(lines)
