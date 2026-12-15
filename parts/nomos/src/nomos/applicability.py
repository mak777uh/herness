"""Applicability: which order is being applied, and by whom.

Priority between two norms is the last question, not the first. Before it:

* **Which forum is applying?** A resolution is relative to a forum; without one,
  a cross-order answer is an assumption, and the report says so (`NC-27`).
* **Does the forum displace the foreign norm, or refuse its result?** An
  overriding mandatory provision *replaces* the otherwise applicable law; public
  policy only *blocks* a result that is manifestly incompatible with the forum.
  These are different operations and get different verdicts.
* **Where does a referral chain end?** `renvoi` is a declared mapping of
  jurisdiction to jurisdiction. If it cycles, the chain is refused and the forum's
  own law applies by an explicit fallback.

The referral graph is declared in the stack origin, never inferred from the
corpus: an inferred renvoi would be a guess dressed as doctrine.
"""

from __future__ import annotations

from .model import Atom, Module


def forum(origin: dict | None) -> str | None:
    if not origin:
        return None
    value = origin.get("applying_forum")
    return str(value) if value else None


def referrals(origin: dict | None) -> dict[str, str]:
    if not origin:
        return {}
    raw = origin.get("referrals") or {}
    return {str(key): str(value) for key, value in raw.items()}


def chain(origin: dict | None) -> dict:
    """Follow the declared referrals from the forum, detecting a cycle."""
    start = forum(origin)
    if start is None:
        return {"forum": None, "path": [], "terminal": None, "cycle": None}
    mapping = referrals(origin)
    path = [start]
    seen = {start: 0}
    current = start
    while current in mapping:
        current = mapping[current]
        if current in seen:
            return {"forum": start, "path": path + [current], "terminal": None,
                    "cycle": path[seen[current]:] + [current]}
        seen[current] = len(path)
        path.append(current)
    return {"forum": start, "path": path, "terminal": current, "cycle": None}


def resolve_cross(a_mod: Module, a: Atom, b_mod: Module, b: Atom, origin: dict | None) -> dict | None:
    """Applicability for a cross-order pair, or None when the forum does not decide it."""
    applying = forum(origin)
    if applying is None:
        return None
    travelled = chain(origin)
    if travelled["cycle"]:
        cycle = " -> ".join(travelled["cycle"])
        side = "a" if a_mod.jurisdiction == applying else "b" if b_mod.jurisdiction == applying else None
        if side is None:
            return None
        return {"rule": "renvoi_cycle_fallback", "winner": side,
                "basis": f"referral cycle {cycle}; the forum's own law applies"}

    if a_mod.jurisdiction == applying and b_mod.jurisdiction != applying:
        local, local_atom, foreign, foreign_atom, side = a_mod, a, b_mod, b, "a"
    elif b_mod.jurisdiction == applying and a_mod.jurisdiction != applying:
        local, local_atom, foreign, foreign_atom, side = b_mod, b, a_mod, a, "b"
    else:
        return None

    if getattr(local_atom, "mandatory", False):
        return {"rule": "override_mandatory", "winner": side,
                "basis": f"{local.id}#{local_atom.id} is an overriding mandatory provision of {applying}"}
    if getattr(local_atom, "public_policy", False):
        return {"rule": "block_public_policy", "winner": side,
                "basis": f"{local.id}#{local_atom.id} states the public policy of {applying}; "
                         f"the result of {foreign.id}#{foreign_atom.id} is not applied"}
    return None


def report(origin: dict | None, modules, pairs: list[tuple]) -> dict:
    """What the declared origin does to the cross-order pairs of a stack."""
    travelled = chain(origin)
    rows = []
    for a_mod, a, b_mod, b, kind in pairs:
        resolution = resolve_cross(a_mod, a, b_mod, b, origin)
        rows.append({
            "pair": f"{a_mod.id}#{a.id} <-> {b_mod.id}#{b.id}",
            "kind": kind,
            "rule": resolution["rule"] if resolution else None,
            "winner": resolution["winner"] if resolution else None,
        })
    return {
        "schema": "nomos.applicability.report/1",
        "forum": travelled["forum"],
        "path": travelled["path"],
        "terminal": travelled["terminal"],
        "cycle": travelled["cycle"],
        "pairs": rows,
        "resolved": sum(1 for row in rows if row["rule"]),
    }
