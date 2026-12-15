"""Compatibility: do two provisions, or a whole stack, hold together?

Design commitments, each traceable to the pinned-repo analysis in
``docs/insights/round-01.md``:

* **Only comparable pairs are compared.** Same actor, same action class,
  overlapping object, non-disjoint conditions. Everything else is silence, not
  compatibility.
* **The verdict is an ordered severity, not a boolean** (FlowGuard's level
  lattice): ``COMPATIBLE < RESOLVED < UNDETERMINED < CONFLICT``. Any unresolved
  conflict caps the stack at ``CONFLICT`` no matter how many pairs are clean.
* **Conflicts are refused, not averaged.** A resolution is reported with the
  rule and the arithmetic that produced it, and it is still flagged for review.
* **Unknowns stay unknown.** An unstated applicability or a cross-jurisdiction
  pair yields ``UNDETERMINED`` rather than a friendly ``compatible``.
* **Every report carries a closed list of what it does not claim.**
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from . import refusals
from .model import Atom, Module
from .precedence import INSTRUMENT_RANK, Resolution, resolve

#: broader object -> objects it contains
OBJECT_SUBSUMES: dict[str, set[str]] = {
    "personal_data": {"special_category_data", "biometric_data", "health_data"},
    "data": {"personal_data", "special_category_data", "biometric_data", "health_data"},
    "legal_entity": {"company", "foundation"},
}

#: condition literals that cannot hold at the same time
CONDITION_OPPOSITES: tuple[tuple[str, str], ...] = (
    ("consent_given", "consent_withdrawn"),
    ("consent_given", "consent_refused"),
    ("in_force", "repealed"),
    ("lawful", "unlawful"),
    ("within_territory", "outside_territory"),
)

#: deontic pairs with an opposing force
OPPOSING = {frozenset(("O", "F")), frozenset(("O", "P_NOT")), frozenset(("F", "P"))}

VERDICT_ORDER = {"COMPATIBLE": 0, "RESOLVED": 1, "UNDETERMINED": 2, "CONFLICT": 3}

#: roles that must be created by some module before a duty can be addressed to them
INSTITUTIONAL_ROLES = frozenset({"supervisory_authority", "state", "court", "regulator", "parliament", "tribunal"})

NOT_CLAIMED = (
    {"code": "NC-01", "text": "No claim of legal validity, correctness or fitness for any jurisdiction."},
    {"code": "NC-02", "text": "No claim that the corpus is complete: absence of a finding is not absence of a conflict."},
    {"code": "NC-03", "text": "Resolutions are proposals with a stated basis, not legal opinions."},
    {"code": "NC-04", "text": "Cross-jurisdiction equivalence is not assessed: territory precedence is a declared choice, not a finding that two orders say the same thing."},
    {"code": "NC-05", "text": "Ratings measure component quality (anchoring, closure, provenance), not political desirability."},
    {"code": "NC-06", "text": "No claim that extraction is error-free: every atom is only as good as its anchor and review."},
    {"code": "NC-07", "text": "No claim about enforcement in practice, litigation outcomes or regulator behaviour."},
    {"code": "NC-08", "text": "No claim that the compatibility rules cover every doctrine of legal conflict."},
    {"code": "NC-26", "text": "An evaluative standard is recorded as a procedure (who decides, on which facts, with which burden); the engine never evaluates it."},
    {"code": "NC-27", "text": "Without a declared applying forum, a cross-order resolution assumes the territory itself is the forum; the assumption is printed, not hidden."},
)


@dataclass(frozen=True)
class PairResult:
    a: str
    b: str
    verdict: str
    kind: str
    severity: str
    reason: str
    resolution: dict | None = None

    def as_dict(self) -> dict:
        out = {
            "a": self.a,
            "b": self.b,
            "verdict": self.verdict,
            "kind": self.kind,
            "severity": self.severity,
            "reason": self.reason,
        }
        if self.resolution:
            out["resolution"] = self.resolution
        return out


def _literal_negated(cond: str) -> tuple[str, bool]:
    return (cond[4:], True) if cond.startswith("not:") else (cond, False)


def conditions_disjoint(a: Atom, b: Atom) -> bool:
    """True when two condition sets cannot be satisfied together."""
    for ca in a.conditions:
        na, neg_a = _literal_negated(ca)
        for cb in b.conditions:
            nb, neg_b = _literal_negated(cb)
            if na == nb and neg_a != neg_b:
                return True
            if (na, nb) in CONDITION_OPPOSITES or (nb, na) in CONDITION_OPPOSITES:
                return True
    return False


def actors_overlap(a: Atom, b: Atom) -> bool:
    aa, ba = a.actor, b.actor
    return aa == ba or "any" in (aa, ba)


def objects_overlap(a: Atom, b: Atom) -> bool:
    oa, ob = a.action.object, b.action.object
    if oa == ob:
        return True
    return ob in OBJECT_SUBSUMES.get(oa, set()) or oa in OBJECT_SUBSUMES.get(ob, set())


def _classify(da: str, db: str) -> str | None:
    if da == "NONE" or db == "NONE":
        return None
    pair = frozenset((da, db))
    if pair == frozenset(("O", "F")) or pair == frozenset(("O", "P_NOT")):
        return "contradiction"
    if pair == frozenset(("F", "P")):
        return "permission_conflict"
    if da == db == "P":
        return "duplicate_basis"
    if da == db == "O":
        return "cumulative_obligation"
    return None


def _territory_precedence(a_mod: Module, b_mod: Module, origin: dict | None) -> Resolution | None:
    """A hypothetical territory may mix legal orders and declare what governs.

    Without a declared order, two legal orders do not conflict: they are simply
    not comparable. With one, the earlier jurisdiction in the list wins, and the
    resolution is reported exactly like any other rule.
    """
    if not origin or origin.get("policy") != "mixed_declared":
        return None
    order = [str(x) for x in origin.get("precedence", [])]
    ia = order.index(a_mod.jurisdiction) if a_mod.jurisdiction in order else None
    ib = order.index(b_mod.jurisdiction) if b_mod.jurisdiction in order else None
    if ia is None and ib is None:
        return None
    if ia is not None and ib is not None:
        winner = "a" if ia < ib else "b"
        return Resolution("territory_precedence", winner, f"declared order {order}: {a_mod.jurisdiction} vs {b_mod.jurisdiction}")
    winner = "a" if ia is not None else "b"
    adopted = a_mod.jurisdiction if ia is not None else b_mod.jurisdiction
    return Resolution("territory_precedence", winner, f"{adopted} is adopted by the territory; the other order is external")


def check_pair(a_mod: Module, a: Atom, b_mod: Module, b: Atom, origin: dict | None = None) -> PairResult | None:
    if a.id == b.id and a_mod.id == b_mod.id:
        return None
    if a.action.action_class != b.action.action_class:
        return None
    if not actors_overlap(a, b) or not objects_overlap(a, b):
        return None
    if conditions_disjoint(a, b):
        return None

    if a.standards or b.standards:
        ids = ", ".join(standard.get("id", "?") for standard in (*a.standards, *b.standards))
        return PairResult(f"{a_mod.id}#{a.id}", f"{b_mod.id}#{b.id}", "UNDETERMINED", "standard_unresolved", "warning",
                          f"an evaluative standard is involved ({ids}); the outcome depends on its decision maker")

    kind = _classify(a.deontic, b.deontic)
    if kind is None:
        return None

    left = f"{a_mod.id}#{a.id}"
    right = f"{b_mod.id}#{b.id}"

    if kind in ("contradiction", "permission_conflict") and a_mod.jurisdiction != b_mod.jurisdiction:
        from . import applicability

        applied = applicability.resolve_cross(a_mod, a, b_mod, b, origin)
        if applied is not None:
            return PairResult(left, right, "RESOLVED", applied["rule"], "info", applied["basis"], applied)
        resolution = _territory_precedence(a_mod, b_mod, origin)
        if resolution is not None:
            return PairResult(left, right, "RESOLVED", "cross_jurisdiction", "info",
                              f"resolved by {resolution.rule}", resolution.as_dict())
        return PairResult(left, right, "UNDETERMINED", "cross_jurisdiction", "warning",
                          f"{a_mod.jurisdiction} vs {b_mod.jurisdiction}: no territory precedence declared")

    if a.applies is not True or b.applies is not True:
        return PairResult(left, right, "UNDETERMINED", "applicability_unstated", "warning",
                          "applies is not true for at least one atom")

    if kind == "cumulative_obligation":
        return PairResult(left, right, "COMPATIBLE", "cumulative_obligation", "info",
                          "both atoms impose a duty; obligations add up rather than collide")

    if kind == "permission_conflict":
        weak = [atom for atom in (a, b) if atom.deontic == "P" and atom.strength == "weak"]
        if weak:
            loser = "a" if weak[0] is a else "b"
            winner = "b" if loser == "a" else "a"
            return PairResult(left, right, "RESOLVED", "weak_permission", "info",
                              "a weak permission is only the absence of a prohibition; the prohibition prevails",
                              {"rule": "weak_permission", "winner": winner,
                               "basis": "a weak permission cannot derogate a prohibition"})

    if kind == "duplicate_basis":
        if a.alternative or b.alternative:
            return PairResult(left, right, "COMPATIBLE", "alternative_bases", "info",
                              "the provision offers these bases as alternatives; no governing basis is implied")
        return PairResult(left, right, "UNDETERMINED", "duplicate_basis", "warning",
                          "two overlapping permissions for the same action: the governing basis must be named")

    resolution = resolve(a_mod, a, b_mod, b)
    if resolution is not None:
        return PairResult(left, right, "RESOLVED", kind, "info",
                          f"resolved by {resolution.rule}", resolution.as_dict())

    code = "C5_COMPAT_PERMISSION" if kind == "permission_conflict" else "C5_COMPAT_CONFLICT"
    return PairResult(left, right, "CONFLICT", kind, "blocking",
                      f"{a.deontic}({a.action.verb}) vs {b.deontic}({b.action.verb}) with no applicable precedence rule")


INACTIVE_STATUSES = ("repealed", "unknown")


def check_modules(registry, module_ids: Iterable[str] | None = None, origin: dict | None = None,
                  include_inactive: bool = False) -> dict:
    """Check a set of modules (or the whole registry) and return a verdict report.

    Modules that are repealed or of unknown status do not participate: a repealed norm
    cannot conflict with anything. They are listed in ``inactive`` so the exclusion is
    visible rather than silent.
    """
    if module_ids is None:
        modules = list(registry.modules)
    else:
        modules = [registry.get(mid) for mid in module_ids]
        modules = [m for m in modules if m is not None]

    inactive = [m.id for m in modules if m.status in INACTIVE_STATUSES]
    if not include_inactive:
        modules = [m for m in modules if m.status not in INACTIVE_STATUSES]

    atoms = [(m, a) for m in modules for a in m.atoms]
    atoms.sort(key=lambda pair: (pair[0].id, pair[1].id))

    findings: list[PairResult] = []
    pairs = 0
    by_class: dict[str, list] = {}
    for pair in atoms:
        by_class.setdefault(pair[1].action.action_class, []).append(pair)
    for group in by_class.values():
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                a_mod, a = group[i]
                b_mod, b = group[j]
                pairs += 1
                result = check_pair(a_mod, a, b_mod, b, origin)
                if result is None or result.verdict == "COMPATIBLE":
                    continue
                findings.append(result)

    severity = "COMPATIBLE"
    for f in findings:
        if VERDICT_ORDER[f.verdict] > VERDICT_ORDER[severity]:
            severity = f.verdict

    gaps = gap_analysis(registry, modules)
    from . import competence as competence_mod

    competence_report = competence_mod.evaluate(registry, modules)
    counts = {
        "modules": len(modules),
        "atoms": len(atoms),
        "pairs_checked": pairs,
        "findings": len(findings),
        "conflicts": sum(1 for f in findings if f.verdict == "CONFLICT"),
        "resolved": sum(1 for f in findings if f.verdict == "RESOLVED"),
        "undetermined": sum(1 for f in findings if f.verdict == "UNDETERMINED"),
    }

    return {
        "schema": "nomos.report/1",
        "verdict": severity,
        "counts": counts,
        "findings": [f.as_dict() for f in findings],
        "gaps": gaps,
        "assembly": "complete" if not gaps else "gaps",
        "competence": {
            "counts": competence_report["counts"],
            "problems": [row for row in competence_report["rows"] if row["verdict"] != "authorized"],
        },
        "inactive": inactive,
        "not_claimed": [dict(x) for x in NOT_CLAIMED]
        + ([{"code": "NC-22", "text": f"{len(inactive)} module(s) excluded as repealed or unknown; pass --include-inactive to check them."}] if inactive else []),
    }


def _performance_actor(atom: Atom) -> str:
    """Who has to perform: the bearer of a duty, the counterparty of a right."""
    return atom.counterparty or atom.bearer if atom.relation == "right" else atom.bearer


def _implements_behaviourally(target: Module, impl: Module, deontic: str) -> bool:
    """A procedure must act on the same action, for the actor who owes the performance.

    A sanction is checked more weakly: it must carry a power. A fine does not share an
    action class with the prohibition it sanctions, and pretending otherwise would
    require inventing a taxonomy of sanctions.
    """
    if deontic == "F":
        return any(atom.relation == "power" for atom in impl.atoms)
    for atom in target.atoms:
        if atom.deontic != deontic:
            continue
        actor = _performance_actor(atom)
        for step in impl.atoms:
            if step.action.action_class != atom.action.action_class:
                continue
            if step.bearer == actor or step.bearer == "any":
                return True
    return False


def gap_analysis(registry, modules: list[Module]) -> list[dict]:
    """Obligations without a procedure, prohibitions without a sanction,
    duties addressed to an institution the stack never creates."""
    gaps: list[dict] = []
    implementing: dict[str, list[str]] = {}
    institutions: set[str] = set()
    for m in registry.modules:
        for target in getattr(m, "implements", ()) or ():
            implementing.setdefault(target, []).append(m.id)
        for role in getattr(m, "institutions", ()) or ():
            institutions.add(role)

    in_stack = {m.id for m in modules}

    def implementers(target: Module, tag: str, deontic: str) -> set[str]:
        out = set()
        for mid in implementing.get(target.id, []):
            implementation = registry.get(mid)
            if implementation is None or tag not in (implementation.tags or ()):
                continue
            if _implements_behaviourally(target, implementation, deontic):
                out.add(mid)
        return out

    for m in modules:
        if "procedure" in (m.tags or ()) or "sanction" in (m.tags or ()):
            continue  # a procedure step does not itself need a procedure
        for atom in m.atoms:
            if atom.deontic == "O" and not (implementers(m, "procedure", "O") & in_stack):
                gaps.append(refusals.finding("C6_GAP_PROCEDURE", f"{m.id}#{atom.id}",
                                             "a procedure module implementing this duty", "none in stack"))
            if atom.deontic == "F" and not (implementers(m, "sanction", "F") & in_stack):
                gaps.append(refusals.finding("C6_GAP_SANCTION", f"{m.id}#{atom.id}",
                                             "a sanction module", "none in stack"))
            actor = atom.actor
            if actor in INSTITUTIONAL_ROLES and actor not in institutions:
                gaps.append(refusals.finding("C6_GAP_INSTITUTION", f"{m.id}#{atom.id}",
                                             f"an institution creating {actor!r}", "absent"))
    # dedupe, keep order
    seen = set()
    out = []
    for g in gaps:
        key = (g["code"], g["subject"])
        if key in seen:
            continue
        seen.add(key)
        out.append(g)
    return out
