"""Pool coverage: what the whole marketplace actually contains.

A marketplace is only as useful as its inventory map. This report answers three
questions a territory asks before drafting anything:

* which legal orders cover which action classes;
* where the pool is thin (an action class covered by one order only);
* what each order costs in source strength and component quality.

It is a map, not a ranking: a thin class may be thin because the subject is
narrow, not because the pool is bad.
"""

from __future__ import annotations

from .rating import rate

METHOD = "nomos.pool/1"

NOT_CLAIMED = (
    {"code": "NC-12", "text": "A coverage map counts encoded modules, not legal completeness: a class absent here may be regulated elsewhere in the same order."},
)


def report(registry) -> dict:
    from .compat import INACTIVE_STATUSES

    modules = [m for m in registry.modules if m.status not in INACTIVE_STATUSES]
    jurisdictions = sorted({m.jurisdiction for m in modules})
    classes = sorted({a.action.action_class for _, a in registry.atoms()})

    matrix: dict[str, dict[str, list[str]]] = {cls: {jur: [] for jur in jurisdictions} for cls in classes}
    for module, atom in registry.atoms():
        matrix[atom.action.action_class][module.jurisdiction].append(module.id)

    coverage = {}
    for cls, row in matrix.items():
        covered_by = sorted(j for j, ids in row.items() if ids)
        coverage[cls] = {
            "covered_by": covered_by,
            "missing_in": sorted(set(jurisdictions) - set(covered_by)),
            "modules": sum(len(ids) for ids in row.values()),
        }

    orders = {}
    for jurisdiction in jurisdictions:
        own = [m for m in modules if m.jurisdiction == jurisdiction]
        ratings = [rate(m, registry)["score"] for m in own]
        orders[jurisdiction] = {
            "modules": len(own),
            "atoms": sum(len(m.atoms) for m in own),
            "action_classes": len({a.action.action_class for m in own for a in m.atoms}),
            "sources": sorted({m.source for m in own}),
            "source_kinds": sorted({registry.sources[m.source].kind for m in own if m.source in registry.sources}),
            "authored": sum(1 for m in own if (registry.sources.get(m.source) and registry.sources[m.source].kind == "authored")),
            "mean_rating": round(sum(ratings) / len(ratings), 1) if ratings else 0.0,
        }

    return {
        "schema": "nomos.pool/1",
        "method": METHOD,
        "orders": orders,
        "matrix": matrix,
        "coverage": coverage,
        "totals": {
            "jurisdictions": len(jurisdictions),
            "modules": len(modules),
            "atoms": sum(len(m.atoms) for m in modules),
            "action_classes": len(classes),
            "sources": len(registry.sources),
            "authored_modules": sum(1 for m in modules if registry.sources.get(m.source) and registry.sources[m.source].kind == "authored"),
        },
        "thin_classes": sorted(cls for cls, row in coverage.items() if len(row["covered_by"]) <= 1),
        "not_claimed": [dict(x) for x in NOT_CLAIMED],
    }


def render(data: dict) -> str:
    lines = []
    orders = data["orders"]
    header = ["order", "modules", "atoms", "classes", "sources", "authored", "mean rating"]
    widths = [max(len(header[0]), *(len(j) for j in orders))] + [9, 7, 8, 9, 9, 11]
    lines.append("  ".join(h.ljust(w) for h, w in zip(header, widths)))
    for jurisdiction, row in orders.items():
        cells = [
            jurisdiction,
            str(row["modules"]),
            str(row["atoms"]),
            str(row["action_classes"]),
            ",".join(row["source_kinds"]),
            str(row["authored"]),
            f"{row['mean_rating']:.1f}",
        ]
        lines.append("  ".join(c.ljust(w) for c, w in zip(cells, widths)))

    lines.append("")
    lines.append("coverage by action class (modules per order):")
    jurisdictions = list(orders)
    col = max(len(c) for c in data["matrix"]) + 2
    lines.append("action class".ljust(col) + "  ".join(j.rjust(4) for j in jurisdictions))
    for cls in sorted(data["matrix"]):
        row = data["matrix"][cls]
        lines.append(cls.ljust(col) + "  ".join(str(len(row[j]) or ".").rjust(4) for j in jurisdictions))

    if data["thin_classes"]:
        lines.append("")
        lines.append("thin classes (covered by one order): " + ", ".join(data["thin_classes"]))
    lines.append("")
    for nc in data["not_claimed"]:
        lines.append(f"{nc['code']}  {nc['text']}")
    return "\n".join(lines)
