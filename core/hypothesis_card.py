"""OOA-001 triage (2026-12-20): hypothesis/intent card for herness research tasks.

Pure stdlib contract implementing the useful discipline from the OOA/GOL research
program (organizational operator algebra; docs/OOA-TRIAGE-HERNESS-20261219.md):
before work, state a falsifiable hypothesis, falsifier, prereg baseline, at least
one concrete witness and explicit non-claims.  This is deliberately NOT a boarding
or execution gate (existing board tasks unaffected); it is a small, testable card
that research tasks/results can reference.

Slightly adapted to herness: `intent` is the goal restated as a checkable predicate,
`non_claims` separates what the check does NOT establish (unverifiable boundaries).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

SCHEMA = "herness.hypothesis-card.v1"


class HypothesisError(ValueError):
    """Invalid/incomplete hypothesis card (fail-closed)."""


@dataclass(frozen=True)
class HypothesisCard:
    id: str
    intent: str                 # goal restated as a checkable predicate
    hypothesis: str             # if X then Y, measurable
    falsifier: str              # observable outcome that refutes the hypothesis
    baseline: str               # preregistered baseline / sham comparison
    witness: str                # concrete example/run satisfying preconditions
    non_claims: tuple[str, ...] = field(default_factory=tuple)
    prereg_at: str = ""
    task_id: str = ""

    def validate(self) -> None:
        for name in ("id", "intent", "hypothesis", "falsifier", "baseline", "witness"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise HypothesisError(f"{name} must be a non-empty string")
        if not isinstance(self.non_claims, tuple) or any(not isinstance(x, str) or not x.strip() for x in self.non_claims):
            raise HypothesisError("non_claims must be a tuple of non-empty strings")
        if not self.prereg_at.strip():
            raise HypothesisError("prereg_at (UTC timestamp) must be stated before running the experiment")
        # A non-claim is required to make the unverifiable boundary explicit.
        if not self.non_claims:
            raise HypothesisError("non_claims: at least one explicit 'what this does NOT establish' item required")

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return {"schema": SCHEMA, **asdict(self), "non_claims": list(self.non_claims)}

    @classmethod
    def from_dict(cls, data: object) -> "HypothesisCard":
        if not isinstance(data, dict) or data.get("schema") != SCHEMA:
            raise HypothesisError("expected herness.hypothesis-card.v1 object")
        non_claims = data.get("non_claims")
        if not isinstance(non_claims, list):
            raise HypothesisError("non_claims must be a list")
        card = cls(
            id=str(data.get("id", "")), intent=str(data.get("intent", "")),
            hypothesis=str(data.get("hypothesis", "")), falsifier=str(data.get("falsifier", "")),
            baseline=str(data.get("baseline", "")), witness=str(data.get("witness", "")),
            non_claims=tuple(non_claims), prereg_at=str(data.get("prereg_at", "")),
            task_id=str(data.get("task_id", "")),
        )
        card.validate()
        return card


def validate_card_dict(data: object) -> dict[str, Any]:
    return HypothesisCard.from_dict(data).to_dict()


def check_result_against_card(card: HypothesisCard, result: dict[str, Any]) -> list[str]:
    """Lightweight post-check: result must state a verdict and explicitly record
    whether the pre-registered falsifier was observed (boolean `falsifier_hit`),
    not silently reinterpret the hypothesis. Returns a list of problems."""
    problems: list[str] = []
    try:
        card.validate()
    except HypothesisError as exc:
        return [f"card invalid: {exc}"]
    if not isinstance(result, dict):
        return ["result must be an object"]
    if not isinstance(result.get("verdict"), str) or result["verdict"] not in ("PASS", "FAIL", "PARTIAL", "VOID", "N-A", "UNKNOWN"):
        problems.append("result.verdict missing or not a known verdict")
    if not isinstance(result.get("falsifier_hit"), bool):
        problems.append("result.falsifier_hit must be a boolean (was the preregistered falsifier observed?)")
    if not isinstance(result.get("evidence"), list) or not result["evidence"]:
        problems.append("result.evidence must be a non-empty list")
    if result.get("card_id") != card.id:
        problems.append("result.card_id must match card.id")
    return problems
