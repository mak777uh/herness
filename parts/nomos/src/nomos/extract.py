"""Model-free extraction baseline, scored on structure rather than on prose.

The `herness` rule for extraction work is that a proposal is not an extraction until
it is measured against a gold encoding, and that the measurement must be on the
downstream structure — relation, actor, action, force — not on text similarity
(Horner et al., arXiv:2506.08899, found extraction to be the dominant error source).

This module is deliberately a **rules baseline**: it is deterministic, it never
invents an anchor, and it exists to give the model-backed proposer something honest
to beat. `nomos extract eval` scores it against the manually encoded corpus, so the
number it prints is a floor, not a claim.

What it does not do: it does not write modules. A proposal still needs a human to
confirm the span and author the atom (`docs/ingestion.md`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

METHOD = "nomos.extract/1"

_PROPOSER_VERSION = "rules/2"

# order matters: the first cue that matches wins
_NEGATION = ("shall not", "must not", "may not", "is prohibited", "are prohibited",
             "не допускается", "запрещается", "не вправе")
_PRIVILEGE = ("may ", "is entitled", "are entitled", "вправе", "имеет право")
_DUTY = ("shall", "must", "is required", "are required", "обязан", "должен")

_ACTORS = (
    ("supervisory authority", "supervisory_authority"),
    ("commissioner", "supervisory_authority"),
    ("data protection authority", "supervisory_authority"),
    ("controller", "controller"),
    ("processor", "processor"),
    ("operator", "operator"),
    ("organization", "organization"),
    ("organisation", "organization"),
    ("data subject", "data_subject"),
    ("individual", "individual"),
    ("state", "state"),
)

_CLASSES = (
    ("erase", "erase", "erase_personal_data"),
    ("delete", "erase", "erase_personal_data"),
    ("destroy", "erase", "erase_personal_data"),
    ("уничтож", "erase", "erase_personal_data"),
    ("access", "access", "access_personal_data"),
    ("copy of", "access", "access_personal_data"),
    ("collect", "collect", "collect_personal_data"),
    ("собира", "collect", "collect_personal_data"),
    ("consent", "obtain", "obtain_consent"),
    ("согласи", "obtain", "obtain_consent"),
    ("breach", "notify", "notify_breach"),
    ("уведом", "notify", "notify_breach"),
    ("complain", "handle", "handle_complaints"),
    ("fine", "fine", "impose_fine"),
    ("publish", "publish", "publish_privacy_policy"),
    ("make available", "publish", "publish_privacy_policy"),
    ("inform", "inform", "inform_data_subject"),
    ("disclos", "process", "process_personal_data"),
    ("use", "use", "use_personal_data"),
    ("process", "process", "process_personal_data"),
    ("обработ", "process", "process_personal_data"),
)

_OBJECTS = (
    ("special categor", "special_category_data"),
    ("personal information", "personal_data"),
    ("personal data", "personal_data"),
    ("персональн", "personal_data"),
)

_CONDITION_CUE = re.compile(r"\b(if|where|when|unless|subject to|provided that|except where)\b(.{3,120})", re.I)
_STOP = {"the", "a", "an", "of", "to", "for", "in", "on", "that", "this", "is", "are", "and", "or", "with"}


@dataclass(frozen=True)
class Proposal:
    quote: str
    relation: str
    negated: bool
    force: str
    bearer: str
    verb: str
    action_class: str
    object: str
    conditions: tuple[str, ...] = field(default_factory=tuple)
    confidence: float = 0.5

    def as_dict(self) -> dict:
        return {
            "quote": self.quote,
            "relation": self.relation,
            "negated": self.negated,
            "force": self.force,
            "bearer": self.bearer,
            "verb": self.verb,
            "action_class": self.action_class,
            "object": self.object,
            "conditions": list(self.conditions),
            "confidence": self.confidence,
        }


def _tokens(text: str) -> list[str]:
    return [t for t in re.split(r"[^a-zA-Zа-яА-Я0-9_]+", text.lower()) if t and t not in _STOP]


def propose(sentence: str) -> Proposal:
    text = " ".join(sentence.split())
    lower = text.lower()

    negated = any(cue in lower for cue in _NEGATION)
    if negated:
        relation, force, base = "duty", "F", 0.85
    elif any(cue in lower for cue in _PRIVILEGE):
        relation, force, base = "privilege", "P", 0.85
    elif any(cue in lower for cue in _DUTY):
        relation, force, base = "duty", "O", 0.9
    else:
        relation, force, base = "duty", "O", 0.35

    bearer = "any"
    for cue, actor in _ACTORS:
        if cue in lower:
            bearer = actor
            break

    verb, action_class = "process", "process_personal_data"
    for cue, candidate_verb, candidate_class in _CLASSES:
        if cue in lower:
            verb, action_class = candidate_verb, candidate_class
            break

    object_name = "personal_data"
    for cue, candidate in _OBJECTS:
        if cue in lower:
            object_name = candidate
            break

    conditions: list[str] = []
    match = _CONDITION_CUE.search(text)
    if match:
        words = _tokens(match.group(2))[:3]
        if words:
            conditions.append("_".join(words))

    confidence = base
    if bearer == "any":
        confidence -= 0.2
    if verb == "process" and "process" not in lower and "обработ" not in lower:
        confidence -= 0.1

    return Proposal(
        quote=text,
        relation=relation,
        negated=negated,
        force=force,
        bearer=bearer,
        verb=verb,
        action_class=action_class,
        object=object_name,
        conditions=tuple(conditions),
        confidence=round(max(confidence, 0.05), 2),
    )


def _normalise_actor(actor: str, crosswalk: dict) -> str:
    return (crosswalk.get("actors") or {}).get(actor, actor)


def _jaccard(first: tuple[str, ...], second: tuple[str, ...]) -> float:
    a, b = set(first), set(second)
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def evaluate_source(registry, source_id: str) -> dict:
    modules = [m for m in registry.modules if m.source == source_id]
    if not modules:
        raise ValueError(f"source {source_id!r} has no modules")

    fields = ("relation", "negated", "force", "bearer", "action_class", "object")
    hits = {name: 0 for name in fields}
    total = 0
    jaccard_sum = 0.0
    matched = 0
    rows = []

    for module in modules:
        for atom in module.atoms:
            if atom.anchor is None:
                continue
            total += 1
            proposal = propose(atom.anchor.quote)
            gold = {
                "relation": atom.relation,
                "negated": atom.action.negated,
                "force": atom.deontic,
                "bearer": _normalise_actor(atom.bearer, registry.crosswalk),
                "action_class": atom.action.action_class,
                "object": atom.action.object,
            }
            predicted = {
                "relation": proposal.relation,
                "negated": proposal.negated,
                "force": proposal.force,
                "bearer": _normalise_actor(proposal.bearer, registry.crosswalk),
                "action_class": proposal.action_class,
                "object": proposal.object,
            }
            row_hits = {name: predicted[name] == gold[name] for name in fields}
            for name in fields:
                hits[name] += int(row_hits[name])
            jaccard = _jaccard(proposal.conditions, atom.conditions)
            jaccard_sum += jaccard
            atom_match = row_hits["action_class"] and row_hits["relation"]
            matched += int(atom_match)
            rows.append({
                "atom": f"{module.id}#{atom.id}",
                "matched": atom_match,
                "conditions_jaccard": round(jaccard, 3),
                "field_hits": row_hits,
                "proposal": proposal.as_dict(),
            })

    accuracy = {name: round(hits[name] / total, 3) if total else 0.0 for name in fields}
    macro = round(sum(accuracy.values()) / len(accuracy), 3)
    return {
        "schema": "nomos.extract.report/1",
        "method": METHOD,
        "proposer": _PROPOSER_VERSION,
        "source": source_id,
        "gold_atoms": total,
        "accuracy": accuracy,
        "macro_accuracy": macro,
        "conditions_jaccard": round(jaccard_sum / total, 3) if total else 0.0,
        "matched_atoms": matched,
        "matched_rate": round(matched / total, 3) if total else 0.0,
        "rows": rows,
        "not_claimed": [
            "The gold is this repository's own encoding: the score measures agreement with it, not with the statute.",
            "A rules baseline is a floor for a model-backed proposer, not evidence that extraction is solved.",
            "No atom is written from a proposal; a human confirms the span and authors the atom.",
        ],
    }


def render(report: dict) -> str:
    acc = report["accuracy"]
    lines = [
        f"extraction baseline {report['proposer']} on {report['source']}: {report['gold_atoms']} gold atoms",
        "  accuracy  " + "  ".join(f"{name} {acc[name]:.2f}" for name in acc),
        f"  macro {report['macro_accuracy']:.2f}  conditions jaccard {report['conditions_jaccard']:.2f}  "
        f"matched atoms {report['matched_atoms']}/{report['gold_atoms']} ({report['matched_rate']:.0%})",
    ]
    for row in report["rows"]:
        if not row["matched"]:
            lines.append(f"  miss {row['atom']}: proposed {row['proposal']['action_class']} "
                         f"[{row['proposal']['force']}] by {row['proposal']['bearer']}")
    lines.append("")
    for item in report["not_claimed"]:
        lines.append(f"not claimed: {item}")
    return "\n".join(lines)
