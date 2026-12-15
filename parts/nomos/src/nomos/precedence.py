"""Precedence: which of two conflicting provisions governs?

Legal orders resolve conflicts with rules, not with averages. Nomos implements
the four classical rules, in this order, and *records the arithmetic* of each
proposal:

1. **Exception** — the atom is explicitly excepted by the other module
   (``lex specialis`` in its strongest, explicit form).
2. **Hierarchy** — constitution > treaty > statute > regulation > guidance
   (``lex superior``).
3. **Specificity** — more conditions, then more parameters (``lex specialis``).
4. **Recency** — later ``valid_from`` (``lex posterior``).

A resolution is a *proposal with a stated basis*, never a legal opinion. If no
rule applies, the pair stays a conflict: FlowGuard's lesson is that silently
preferring one source is how two sources become one source again.

Cross-jurisdiction pairs are not resolved here at all: conflict rules are
intra-order. They are reported as ``cross_jurisdiction`` and require an
equivalence analysis this version does not have.
"""

from __future__ import annotations

from dataclasses import dataclass

from .model import Atom, Module

INSTRUMENT_RANK = {
    "constitution": 5,
    "treaty": 4,
    "statute": 3,
    "case_law": 3,
    "regulation": 2,
    "model_law": 1,
    "guidance": 0,
}


@dataclass(frozen=True)
class Resolution:
    rule: str
    winner: str  # "a" | "b"
    basis: str

    def as_dict(self) -> dict:
        return {"rule": self.rule, "winner": self.winner, "basis": self.basis}


def _rank(module: Module) -> int:
    return INSTRUMENT_RANK.get(module.instrument, 0)


def _specificity(atom: Atom) -> tuple[int, int]:
    params = len(atom.quantity) if isinstance(atom.quantity, dict) else 0
    return (len(atom.conditions), params)


def _excepts(module: Module, atom: Atom, other_module: Module, other_atom: Atom) -> bool:
    markers = {
        other_module.id,
        f"{other_module.id}#{other_atom.id}",
        other_atom.id,
    }
    return bool(markers & set(atom.excepts))


def resolve(a_mod: Module, a: Atom, b_mod: Module, b: Atom) -> Resolution | None:
    if a_mod.jurisdiction != b_mod.jurisdiction:
        return None

    if _excepts(a_mod, a, b_mod, b):
        # A declares B as its exception, so B governs in the excepted case.
        return Resolution("lex_specialis_exception", "b", f"{b_mod.id}#{b.id} is the declared exception to {a_mod.id}#{a.id}")
    if _excepts(b_mod, b, a_mod, a):
        return Resolution("lex_specialis_exception", "a", f"{a_mod.id}#{a.id} is the declared exception to {b_mod.id}#{b.id}")

    ra, rb = _rank(a_mod), _rank(b_mod)
    if ra != rb:
        winner = "a" if ra > rb else "b"
        hi, lo = (a_mod, b_mod) if winner == "a" else (b_mod, a_mod)
        return Resolution("lex_superior", winner, f"{hi.instrument}({_rank(hi)}) > {lo.instrument}({_rank(lo)})")

    sa, sb = _specificity(a), _specificity(b)
    if sa != sb:
        winner = "a" if sa > sb else "b"
        return Resolution("lex_specialis", winner, f"conditions/params {sa} vs {sb}")

    da, db = a_mod.valid_from or "", b_mod.valid_from or ""
    if da and db and da != db:
        winner = "a" if da > db else "b"
        return Resolution("lex_posterior", winner, f"valid_from {da} vs {db}")

    return None
