"""Competition: which module should a territory choose for a slot?

A slot is an action class the stack already covers (say ``process_personal_data``).
For each slot, every module in the pool that covers the same class is a candidate.
A candidate is scored on three things a territory can actually check:

* **component quality** — the rating of the module as an artifact (45%);
* **conflict cost** — how many unresolved conflicts appear if the candidate replaces
  the incumbents of that slot (30%);
* **assembly cost** — how the number of gaps changes under the same replacement (25%).

The result is a leaderboard, not a verdict: choosing a law is a political act, and
the tool only says what the choice costs in the terms the tool can measure. That
boundary is printed with the leaderboard (``NC-09``).

A candidate must also play the same deontic role as the incumbent: an exception
that refuses access is not a competing access right, and scoring it as one would
let a denial win a leaderboard on component quality alone.
"""

from __future__ import annotations

from .compat import INACTIVE_STATUSES, NOT_CLAIMED, check_modules
from .model import Module
from .rating import rate

WEIGHTS = {"rating": 0.45, "conflicts": 0.30, "gaps": 0.25}
METHOD = "nomos.competition/1"

_NC = list(NOT_CLAIMED) + [
    {"code": "NC-09", "text": "A leaderboard ranks measurable costs, not legitimacy; choosing a law is a political act."}
]


def _slots(modules: list[Module]) -> dict[str, list[str]]:
    slots: dict[str, list[str]] = {}
    for m in modules:
        for atom in m.atoms:
            slots.setdefault(atom.action.action_class, [])
            if m.id not in slots[atom.action.action_class]:
                slots[atom.action.action_class].append(m.id)
    return slots


def _score(rating_score: float, conflicts_delta: int, gaps_delta: int) -> float:
    conflict_score = 100.0 if conflicts_delta <= 0 else max(0.0, 100.0 - 40.0 * conflicts_delta)
    gap_score = 100.0 if gaps_delta <= 0 else max(0.0, 100.0 - 20.0 * gaps_delta)
    return round(
        WEIGHTS["rating"] * rating_score
        + WEIGHTS["conflicts"] * conflict_score
        + WEIGHTS["gaps"] * gap_score,
        1,
    )


def leaderboard(stack_raw: dict, registry, limit: int = 20) -> dict:
    base_ids = [str(m) for m in stack_raw.get("modules", [])]
    base_modules = [registry.get(mid) for mid in base_ids if registry.get(mid) is not None]
    origin = stack_raw.get("origin") or {"policy": "single_order"}
    base = check_modules(registry, base_ids, origin)
    base_conflicts = base["counts"]["conflicts"]
    base_gaps = len(base["gaps"])

    rows: list[dict] = []
    excluded: list[dict] = []
    for slot, incumbents in sorted(_slots(base_modules).items()):
        incumbent_forces = {
            atom.deontic
            for module in base_modules
            if module.id in incumbents
            for atom in module.atoms
            if atom.action.action_class == slot
        }
        candidates = [
            m
            for m in registry.modules
            if m.id not in base_ids
            and m.status not in INACTIVE_STATUSES
            and any(a.action.action_class == slot for a in m.atoms)
        ]
        for candidate in candidates:
            candidate_forces = {a.deontic for a in candidate.atoms if a.action.action_class == slot}
            if candidate_forces.isdisjoint(incumbent_forces):
                # An exception that refuses access is not a competing access right.
                excluded.append(
                    {
                        "slot": slot,
                        "candidate": candidate.id,
                        "reason": f"role mismatch: incumbent {sorted(incumbent_forces)} vs candidate {sorted(candidate_forces)}",
                    }
                )
                continue
            trial = [mid for mid in base_ids if mid not in incumbents] + [candidate.id]
            report = check_modules(registry, trial, origin)
            conflicts_delta = report["counts"]["conflicts"] - base_conflicts
            gaps_delta = len(report["gaps"]) - base_gaps
            rating = rate(candidate, registry)
            rows.append(
                {
                    "slot": slot,
                    "incumbents": sorted(incumbents),
                    "candidate": candidate.id,
                    "candidate_jurisdiction": candidate.jurisdiction,
                    "candidate_uid": candidate.uid,
                    "score": _score(rating["score"], conflicts_delta, gaps_delta),
                    "rating": rating["score"],
                    "band": rating["band"],
                    "conflicts_delta": conflicts_delta,
                    "gaps_delta": gaps_delta,
                    "verdict_if_chosen": report["verdict"],
                }
            )

    rows.sort(key=lambda r: (-r["score"], r["candidate"]))
    return {
        "schema": "nomos.competition/1",
        "method": METHOD,
        "stack": stack_raw.get("id"),
        "origin": origin,
        "slots": len(_slots(base_modules)),
        "candidates": len(rows),
        "baseline": {
            "verdict": base["verdict"],
            "conflicts": base_conflicts,
            "gaps": base_gaps,
            "modules": len(base_modules),
        },
        "leaderboard": rows[:limit],
        "excluded": excluded,
        "weights": WEIGHTS,
        "not_claimed": [dict(x) for x in _NC],
    }
