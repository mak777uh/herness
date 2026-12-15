"""Ingestion: propose, queue, review. Nothing enters the corpus by itself.

The pipeline is deliberately dull:

1. a source text is snapshotted and normalised;
2. a **proposer** cuts it into sentences and marks those that carry deontic language
   (`shall`, `must`, `may`, `обязан`, `вправе`, `не допускается`, …);
3. each proposal becomes a candidate in a **queue** with its exact span, a guessed
   locator and a guessed deontic force — but no actor, action or object;
4. a human **accepts or rejects** each candidate, and the decision is recorded.

A candidate never becomes a module automatically. The proposer is a filter for
attention, not an encoder: guessing the actor and the action class from prose is the
exact step where a model would invent, and the schema refuses to accept it (the
required fields are absent from the proposal, so an accepted candidate still has to
be authored by a human).

The receipt makes a run reproducible: source digest, proposer version, counts, queue
digest. There is no timestamp in the digest — same input, same queue.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .anchors import normalize
from .canonical import digest as _digest
from .canonical import sha256_hex

PROPOSER = "rules/1"
METHOD = "nomos.ingest/1"

MARKERS: dict[str, dict[str, tuple[str, ...]]] = {
    "en": {
        "duty": (" shall ", " must ", " is required to ", " are required to "),
        "prohibition": (" shall not ", " must not ", " may not ", " is prohibited "),
        "privilege": (" may ", " is entitled to ", " are entitled to "),
    },
    "ru": {
        "duty": ("обязан", "должен", "должна", "должно", "должны"),
        "prohibition": ("не допускается", "запрещается", "не вправе"),
        "privilege": ("вправе", "имеет право", "имеют право"),
    },
}

_LOCATOR = re.compile(r"(Article\s+\d+[A-Za-z]*(?:\(\d+\))?|Статья\s+\d+(?:\.\d+)?)")
_SENTENCE = re.compile(r"[^.!?]+[.!?]")


_BODY_TAGS = ("<eubody", "<body", "<p1group")


def _body(text: str) -> str:
    """Take the legislative body out of an XML document, not its metadata preamble.

    Published statute XML carries a large head of RDF/metadata before the text, and a
    proposer that reads the whole file proposes sentences about the publisher — which
    is exactly what happened on the first run (see cases/010). The body starts at the
    first body-level element and runs to the end of the document.
    """
    low = text.lower()
    starts = [low.find(tag) for tag in _BODY_TAGS if low.find(tag) >= 0]
    if starts:
        return text[min(starts):]
    return text


def _is_noise(quote: str) -> bool:
    letters = [ch for ch in quote if ch.isalpha()]
    if not letters:
        return True
    if sum(1 for ch in letters if ch.isupper()) / len(letters) > 0.4:
        return True
    if sum(1 for ch in quote if ch.isdigit()) / max(1, len(quote)) > 0.3:
        return True
    if "://" in quote:
        return True
    # a heading without a full stop merges into the first sentence of the provision
    if re.search(r"\b(CHAPTER|Section|Part|Глава)\b", quote[:120]):
        return True
    return False


@dataclass(frozen=True)
class Proposal:
    id: str
    quote: str
    start: int
    end: int
    locator: str
    force: str
    status: str = "proposed"
    reviewer: str = ""
    note: str = ""

    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "quote": self.quote,
            "start": self.start,
            "end": self.end,
            "locator": self.locator,
            "proposed_force": self.force,
            "status": self.status,
            "reviewer": self.reviewer,
            "note": self.note,
        }


def _force(sentence: str, lang: str) -> str:
    low = f" {sentence.lower()} "
    table = MARKERS.get(lang, MARKERS["en"])
    for force in ("prohibition", "duty", "privilege"):
        for marker in table[force]:
            if marker in low:
                return force
    return "unknown"


def _locator(text: str, offset: int) -> str:
    matches = list(_LOCATOR.finditer(text, 0, offset))
    return matches[-1].group(1) if matches else ""


def propose(text: str, lang: str = "en", min_length: int = 40) -> list[Proposal]:
    normalised = normalize(_body(text))
    proposals: list[Proposal] = []
    for match in _SENTENCE.finditer(normalised):
        quote = match.group(0).strip()
        if len(quote) < min_length or _is_noise(quote):
            continue
        force = _force(quote, lang)
        if force == "unknown":
            continue
        start = match.start() + (len(match.group(0)) - len(match.group(0).lstrip()))
        end = start + len(quote)
        proposals.append(
            Proposal(
                id=sha256_hex(f"{lang}:{start}:{quote}".encode("utf-8"))[:12],
                quote=quote,
                start=start,
                end=end,
                locator=_locator(normalised, start),
                force=force,
            )
        )
    return proposals


def build_queue(source: str, text: str, lang: str = "en") -> dict:
    proposals = propose(text, lang)
    return {
        "schema": "nomos.queue/1",
        "method": METHOD,
        "proposer": PROPOSER,
        "source": source,
        "lang": lang,
        "text_sha256": sha256_hex(normalize(_body(text)).encode("utf-8")),
        "candidates": [p.as_dict() for p in proposals],
    }


def build_receipt(queue: dict, source_bytes: int = 0, seconds: float = 0.0) -> dict:
    return {
        "schema": "nomos.ingest/1",
        "method": METHOD,
        "proposer": PROPOSER,
        "source": queue["source"],
        "text_sha256": queue["text_sha256"],
        "candidates": len(queue["candidates"]),
        "by_force": {
            force: sum(1 for c in queue["candidates"] if c["proposed_force"] == force)
            for force in ("duty", "prohibition", "privilege")
        },
        "source_bytes": source_bytes,
        "proposer_seconds": round(seconds, 3),
        "queue_digest": _digest(queue["candidates"]),
    }


def decide(queue: dict, candidate_id: str, decision: str, reviewer: str, note: str = "") -> dict:
    """Record an accept/reject. The queue is the only place a decision lives."""
    if decision not in ("accepted", "rejected"):
        raise ValueError(f"decision must be accepted or rejected, got {decision!r}")
    found = False
    candidates = []
    for candidate in queue["candidates"]:
        if candidate["id"] == candidate_id:
            found = True
            candidate = {**candidate, "status": decision, "reviewer": reviewer, "note": note}
        candidates.append(candidate)
    if not found:
        raise KeyError(f"candidate {candidate_id!r} is not in the queue")
    return {**queue, "candidates": candidates}


def pending(queue: dict) -> list[dict]:
    return [c for c in queue["candidates"] if c["status"] == "proposed"]


def write_json(path: str | Path, payload: dict) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def summarise(queue: dict) -> str:
    counts = {status: sum(1 for c in queue["candidates"] if c["status"] == status) for status in ("proposed", "accepted", "rejected")}
    return (
        f"source {queue['source']}  candidates {len(queue['candidates'])}  "
        f"proposed {counts['proposed']}  accepted {counts['accepted']}  rejected {counts['rejected']}"
    )
