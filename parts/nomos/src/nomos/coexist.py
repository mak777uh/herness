"""Coexistence of frameworks: two internally consistent orders, no common arbiter.

Parajudica (Moreau, Rossi, Stalla-Bourdillon, arXiv:2512.05453) makes a point that a
conflict engine tends to miss: two normative frameworks can each be internally
consistent and still disagree, because there is no shared superiority relation. Their
results are locally monotone and globally non-monotone.

`nomos coexist` therefore does **not** produce a global verdict. It checks each
framework for internal consistency and reports the places where the two regulate the
same act with a different force or different conditions. That list is the product; a
"compatible" stamp across orders would be a claim nobody can support.
"""

from __future__ import annotations

from .compat import NOT_CLAIMED, check_modules, conditions_disjoint, objects_overlap

METHOD = "nomos.coexist/1"

NOT_CLAIMED_COEXIST = tuple(NOT_CLAIMED) + (
    {
        "code": "NC-18",
        "text": "Coexistence is not global compatibility: no arbiter is assumed, so no combined verdict is issued.",
    },
    {
        "code": "NC-19",
        "text": "A divergence is a difference in the encoded force or conditions, not a legal opinion about which order should govern.",
    },
)


def _norm_actor(actor: str, crosswalk: dict) -> str:
    return (crosswalk.get("actors") or {}).get(actor, actor)


def _divergences(a_modules, b_modules, crosswalk: dict | None = None) -> list[dict]:
    crosswalk = crosswalk or {}
    out: list[dict] = []
    for left in a_modules:
        for right in b_modules:
            for a in left.atoms:
                for b in right.atoms:
                    if a.action.action_class != b.action.action_class:
                        continue
                    if a.deontic == "NONE" or b.deontic == "NONE":
                        continue
                    if _norm_actor(a.bearer, crosswalk) != _norm_actor(b.bearer, crosswalk) and not (
                        a.bearer == "any" or b.bearer == "any"
                    ):
                        continue
                    if not objects_overlap(a, b):
                        continue
                    if conditions_disjoint(a, b):
                        continue
                    if a.deontic == b.deontic:
                        continue  # same force: a variant of scope, not a divergence
                    out.append({
                        "a": f"{left.id}#{a.id}",
                        "b": f"{right.id}#{b.id}",
                        "action_class": a.action.action_class,
                        "force_a": a.deontic,
                        "force_b": b.deontic,
                        "kind": "force",
                        "conditions_a": list(a.conditions),
                        "conditions_b": list(b.conditions),
                    })
    out.sort(key=lambda row: (row["action_class"], row["a"], row["b"]))
    return out


def coexist(a_raw: dict, b_raw: dict, registry) -> dict:
    a_ids = list(a_raw["modules"])
    b_ids = list(b_raw["modules"])
    a_report = check_modules(registry, a_ids, a_raw.get("origin"))
    b_report = check_modules(registry, b_ids, b_raw.get("origin"))
    a_modules = [registry.get(module_id) for module_id in a_ids]
    b_modules = [registry.get(module_id) for module_id in b_ids]

    divergences = _divergences(a_modules, b_modules, getattr(registry, "crosswalk", None))
    internally_clean = a_report["verdict"] != "CONFLICT" and b_report["verdict"] != "CONFLICT"
    verdict = "COEXISTING" if internally_clean else "FRAMEWORK_CONFLICT"

    return {
        "schema": "nomos.coexist.report/1",
        "method": METHOD,
        "a": {"id": a_raw["id"], "verdict": a_report["verdict"], "modules": len(a_ids)},
        "b": {"id": b_raw["id"], "verdict": b_report["verdict"], "modules": len(b_ids)},
        "verdict": verdict,
        "divergences": divergences,
        "counts": {
            "divergences": len(divergences),
            "force": sum(1 for d in divergences if d["kind"] == "force"),
            "conditions": sum(1 for d in divergences if d["kind"] == "conditions"),
        },
        "not_claimed": [dict(item) for item in NOT_CLAIMED_COEXIST],
    }


def render(report: dict) -> str:
    lines = [
        f"coexistence: {report['a']['id']} ({report['a']['verdict']}) + {report['b']['id']} ({report['b']['verdict']})",
        f"verdict: {report['verdict']}  divergences: {report['counts']['divergences']} "
        f"(force {report['counts']['force']}, conditions {report['counts']['conditions']})",
    ]
    for row in report["divergences"]:
        lines.append(f"  {row['action_class']}: {row['a']} [{row['force_a']}] vs {row['b']} [{row['force_b']}]")
    lines.append("")
    for nc in report["not_claimed"]:
        lines.append(f"{nc['code']}  {nc['text']}")
    return "\n".join(lines)
