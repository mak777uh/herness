"""Layers: a territory is a chain, not a flat stack.

The product's first real user is not a person but a **place**: a constitution at
the top, a country, a region, a city, a district, a house and a plot at the
bottom. Each layer may add rules and may **tighten** the layer above it. It may
not loosen them without an explicit delegation from above.

Three consequences, and this module implements all three:

1. **Assembly is a chain.** A leaf territory resolves its ancestors and checks
   every adjacent pair. The effective pool for a person is the concatenation of
   the layers on their chain, pinned by a digest.
2. **Monotone tightening.** A child that adds conditions narrows the regulated
   cases; that is a tightening for a permission and a loosening for a duty (a
   narrower duty demands less). The direction is computed, not assumed.
3. **Delegation is explicit.** A city may set its own rule for an action class
   only if an ancestor declared that class delegated. Without it, a loosening is
   a conflict resolved in favour of the parent (`layer_superior`), and the
   report says so.

What is *not* here: voting, signatures, membership. The chain fixes what the
rules are; who may change them is the next layer of the problem (`NC-13`).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .compat import OBJECT_SUBSUMES, _classify, conditions_disjoint, gap_analysis
from .model import Atom, Module
from .store import Registry, ROOT

METHOD = "nomos.layers/1"

LEVELS = ("constitutional", "state", "region", "municipality", "district", "site", "parcel")

NOT_CLAIMED = (
    {"code": "NC-13", "text": "The chain checks rules, not authority: who may adopt or amend a layer is not modelled."},
    {"code": "NC-14", "text": "Only adjacent layers are compared; a grandparent rule is assumed to reach the leaf through each step."},
)


@dataclass(frozen=True)
class Territory:
    id: str
    name: str
    level: str
    parent: str | None
    stack: str
    delegations: tuple[str, ...] = ()
    note: str = ""


def load_territories(directory: Path | None = None) -> dict[str, Territory]:
    directory = ROOT / "territories" if directory is None else directory
    out: dict[str, Territory] = {}
    for path in sorted(directory.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        territory = Territory(
            id=str(raw["id"]),
            name=str(raw.get("name", raw["id"])),
            level=str(raw["level"]),
            parent=(None if raw.get("parent") in (None, "") else str(raw["parent"])),
            stack=str(raw["stack"]),
            delegations=tuple(str(x) for x in raw.get("delegations", [])),
            note=str(raw.get("note", "")),
        )
        out[territory.id] = territory
    return out


def resolve_chain(leaf: str, territories: dict[str, Territory]) -> list[Territory]:
    if leaf not in territories:
        raise KeyError(f"unknown territory {leaf!r}")
    chain: list[Territory] = []
    seen: set[str] = set()
    current: str | None = leaf
    while current is not None:
        if current in seen:
            raise ValueError(f"territory cycle at {current!r}")
        seen.add(current)
        if current not in territories:
            raise KeyError(f"unknown ancestor {current!r}")
        territory = territories[current]
        chain.append(territory)
        current = territory.parent
    chain.reverse()
    return chain


def _objects_overlap(a: str, b: str) -> bool:
    return a == b or b in OBJECT_SUBSUMES.get(a, set()) or a in OBJECT_SUBSUMES.get(b, set())


def _width(parent: Atom, child: Atom) -> str:
    """Tightened, loosened or different, with the direction depending on the force."""
    p, c = frozenset(parent.conditions), frozenset(child.conditions)
    if p == c:
        return "UNCHANGED"
    wider = c > p  # child applies in fewer cases
    if parent.deontic in ("P", "P_NOT"):
        return "TIGHTENED" if wider else "LOOSENED"
    if parent.deontic in ("O", "F"):
        return "LOOSENED" if wider else "TIGHTENED"
    return "UNCHANGED"


def check_pair(parent_module: Module, parent: Atom, child_module: Module, child: Atom, delegations: tuple[str, ...]):
    if parent.action.action_class != child.action.action_class:
        return None
    if not (parent.actor == child.actor or "any" in (parent.actor, child.actor)):
        return None
    if not _objects_overlap(parent.action.object, child.action.object):
        return None
    if conditions_disjoint(parent, child):
        return None

    delegated = parent.action.action_class in delegations
    pair = f"{parent_module.id}#{parent.id} -> {child_module.id}#{child.id}"

    if parent.deontic == child.deontic:
        if parent.deontic not in ("O", "F", "P", "P_NOT"):
            return None
        width = _width(parent, child)
        if width == "UNCHANGED":
            return None
        if width == "TIGHTENED":
            return {"pair": pair, "relation": "TIGHTENED", "verdict": "COMPATIBLE", "detail": "the child narrowed the norm"}
        if width == "LOOSENED":
            if delegated:
                return {
                    "pair": pair,
                    "relation": "DELEGATED",
                    "verdict": "UNDETERMINED",
                    "detail": "the child widened a delegated norm; the ancestor must confirm",
                }
            return {
                "pair": pair,
                "relation": "LAYER_LOOSENED",
                "verdict": "CONFLICT",
                "detail": "the child widened the norm without delegation",
            }
        return {"pair": pair, "relation": "WIDTH_DIFFERS", "verdict": "UNDETERMINED", "detail": "conditions differ in both directions"}

    kind = _classify(parent.deontic, child.deontic)
    if kind in ("contradiction", "permission_conflict"):
        if delegated:
            return {
                "pair": pair,
                "relation": "DELEGATED",
                "verdict": "UNDETERMINED",
                "detail": f"the ancestor delegated {parent.action.action_class}; the child may decide differently",
            }
        return {
            "pair": pair,
            "relation": "LAYER_CONFLICT",
            "verdict": "RESOLVED",
            "resolution": {"rule": "layer_superior", "winner": "parent", "basis": f"{parent_module.id} is at a higher layer"},
            "detail": f"{parent.deontic} vs {child.deontic} without delegation",
        }

    return None


def check_chain(leaf: str, territories: dict[str, Territory], registry: Registry, load_stack) -> dict:
    chain = resolve_chain(leaf, territories)
    layers = []
    for territory in chain:
        raw = load_stack(ROOT / territory.stack)
        modules = [registry.get(mid) for mid in raw["modules"]]
        layers.append((territory, raw, [m for m in modules if m is not None]))

    findings: list[dict] = []
    for index in range(len(layers) - 1):
        parent_territory, _, parent_modules = layers[index]
        child_territory, child_raw, child_modules = layers[index + 1]
        delegations = tuple(child_territory.delegations)
        for parent_module in parent_modules:
            for parent_atom in parent_module.atoms:
                for child_module in child_modules:
                    for child_atom in child_module.atoms:
                        result = check_pair(parent_module, parent_atom, child_module, child_atom, delegations)
                        if result is None:
                            continue
                        result["from_layer"] = parent_territory.id
                        result["to_layer"] = child_territory.id
                        findings.append(result)

    verdict = "COMPATIBLE"
    order = {"COMPATIBLE": 0, "RESOLVED": 1, "UNDETERMINED": 2, "CONFLICT": 3}
    for finding in findings:
        if order[finding["verdict"]] > order[verdict]:
            verdict = finding["verdict"]

    pool = sorted({module.id for _, _, modules in layers for module in modules})
    leaf_modules = layers[-1][2]
    gaps = gap_analysis(registry, [m for _, _, modules in layers for m in modules])

    return {
        "schema": "nomos.chain/1",
        "method": METHOD,
        "leaf": leaf,
        "chain": [
            {"id": t.id, "name": t.name, "level": t.level, "stack": t.stack, "delegations": list(t.delegations)}
            for t in chain
        ],
        "verdict": verdict,
        "effective_pool": pool,
        "pool_digest": _pool_digest(registry, pool, chain),
        "leaf_modules": sorted({m.id for m in leaf_modules}),
        "findings": findings,
        "gaps": gaps,
        "not_claimed": [dict(x) for x in NOT_CLAIMED],
    }


def _pool_digest(registry: Registry, module_ids: list[str], chain: list[Territory]) -> str:
    """The digest answers "which pool am I in", so it covers the chain and its delegations.

    Two cities with the same modules but different delegations are not the same pool:
    one may decide a matter and the other may not.
    """
    from .canonical import digest as _digest

    return _digest(
        {
            "modules": [{"id": mid, "digest": registry.get(mid).digest} for mid in module_ids if registry.get(mid)],
            "chain": [{"id": t.id, "level": t.level, "delegations": list(t.delegations)} for t in chain],
        }
    )


def render(report: dict) -> str:
    lines = [f"chain: {' -> '.join(c['id'] for c in report['chain'])}"]
    lines.append(f"verdict: {report['verdict']}")
    lines.append(f"pool: {len(report['effective_pool'])} modules, digest {report['pool_digest'][:16]}")
    for layer in report["chain"]:
        mark = "  " if not layer["delegations"] else "* "
        lines.append(f"  {mark}{layer['level']:<15} {layer['id']:<20} {layer['stack']}  delegations={layer['delegations'] or '-'}")
    if report["findings"]:
        lines.append("")
        for finding in report["findings"]:
            lines.append(f"  [{finding['verdict']:<13}] {finding['relation']:<14} {finding['pair']}")
            lines.append(f"                  {finding['detail']}")
            if finding.get("resolution"):
                lines.append(f"                  rule={finding['resolution']['rule']} winner={finding['resolution']['winner']}")
    if report["gaps"]:
        lines.append("")
        lines.append(f"gaps: {len(report['gaps'])}")
    lines.append("")
    for nc in report["not_claimed"]:
        lines.append(f"{nc['code']}  {nc['text']}")
    return "\n".join(lines)
