"""Closed refusal vocabulary.

Every check in Nomos reports through a code from this catalogue. Codes are
stable and are never renumbered or reused: a code identifies one defect class
for the lifetime of the format. Adding a code requires a reproducer, a catalogue
line and a test that fires it (``tests/test_refusals.py`` enforces coverage).

Shape of a finding: ``code / subject / expected / observed / next_action /
retryable``. A response carries at most three findings; the budget is applied by
the reporter, not by the caller, so a partial failure cannot hide behind a
truncated list.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

MAX_FINDINGS = 3


@dataclass(frozen=True)
class Refusal:
    code: str
    layer: str
    title: str
    next_action: str
    retryable: bool = False
    auto_fixable: bool = False


CATALOGUE: tuple[Refusal, ...] = (
    # C0 — canonical form and identity
    Refusal("C0_CANON_FLOAT", "C0", "A float reached the canonical form", "store integers with an explicit scale", False, True),
    Refusal("C0_DIGEST_MISMATCH", "C0", "Content does not hash to its recorded digest", "recompute the digest from the artifact, never trust the copy", False, False),
    # C1 — shape
    Refusal("C1_SCHEMA_INVALID", "C1", "Artifact does not match its JSON Schema", "fix the artifact; the schema is the contract", False, True),
    Refusal("C1_ID_DUPLICATE", "C1", "Two artifacts claim the same id", "give one of them a new id; ids are never recycled", False, False),
    Refusal("C1_EDITION_OVERLAP", "C1", "Two editions of one work are in force on the same date", "make the intervals meet instead of overlapping", False, False),
    Refusal("C1_RELATION_INVALID", "C1", "Hohfeld relation outside the closed set", "pick one of the eight relations", False, True),
    Refusal("C1_COUNTERPARTY_MISSING", "C1", "A relational atom has no counterparty", "name the party the duty is owed to, or use an absolute relation", False, True),
    Refusal("C1_TERM_OPEN", "C1", "A term is declared open, so the atom cannot be closed", "define the term or record the atom as an escape", False, False),
    # C2 — anchors
    Refusal("C2_ANCHOR_MISSING", "C2", "An atom has no anchor into an official text", "add a quote and its sha256; an unanchored atom is not evidence", False, False),
    Refusal("C2_ANCHOR_NOT_FOUND", "C2", "The quote does not occur in the named source revision", "re-read the source; do not adjust the quote to fit the claim", False, False),
    Refusal("C2_ANCHOR_AMBIGUOUS", "C2", "The quote occurs more than once in the source", "add prefix/suffix context until the span is unique", False, True),
    Refusal("C2_ANCHOR_HASH_MISMATCH", "C2", "The quote does not hash to the recorded sha256", "recompute the anchor from the bytes that were actually read", False, True),
    # C3 — coverage and escapes
    Refusal("C3_COVERAGE_LOW", "C3", "Coverage is below the threshold the verdict needs", "close more atoms or lower the claim, not the threshold", False, False),
    Refusal("C3_ESCAPE_UNDECLARED", "C3", "An open atom is not covered by a declared escape", "declare the escape with a reason, or close the atom", False, False),
    Refusal("C3_ESCAPE_STALE", "C3", "A declared escape points at an atom that is now closed", "remove the stale escape; both directions are checked", False, True),
    Refusal("C3_APPLIES_UNSTATED", "C3", "Applicability is unstated for an atom", "set applies to true or false; silence is not negation", False, False),
    # C4 — sources
    Refusal("C4_SOURCE_UNREACHABLE", "C4", "The official source could not be fetched", "retry later; keep the last verified digest, never a guess", True, False),
    Refusal("C4_SOURCE_CHANGED", "C4", "The source bytes changed since extraction", "re-extract against the new revision and issue a new module digest", False, False),
    Refusal("C4_SOURCE_WEAK", "C4", "The module rests on a secondary source", "promote the module to an official source before rating it highly", False, False),
    Refusal("C4_SOURCE_HASH_UNVERIFIED", "C4", "The recorded source digest was never verified against bytes", "run `nomos sources verify` and record the result", True, False),
    Refusal("C4_SOURCE_AUTHORED", "C4", "The module rests on a user-authored text, not an official source", "compare it against an official reference before publishing a stack", False, False),
    Refusal("C4_SOURCE_AUTHOR_MISSING", "C4", "An authored source names no author", "name the author; an anonymous law is not attributable", False, True),
    # C5 — compatibility
    Refusal("C5_COMPAT_CONFLICT", "C5", "Two atoms impose contradictory deontic force and no rule resolves it", "remove one atom, add an explicit exception, or leave the stack unresolved", False, False),
    Refusal("C5_COMPAT_PERMISSION", "C5", "A permission is contradicted by a prohibition", "state which one governs; do not average them", False, False),
    Refusal("C5_COMPAT_UNDETERMINED", "C5", "The pair cannot be compared with the evidence available", "add class, actor, condition or object detail, or accept the unknown", True, False),
    Refusal("C5_COMPAT_DUPLICATE_BASIS", "C5", "Two overlapping permissions claim the same action", "name the basis that governs; overlapping bases are a defect in use", False, False),
    Refusal("C5_COMPAT_CROSS_JURISDICTION", "C5", "Atoms come from different legal orders", "run an equivalence check; conflict rules are intra-order only", False, False),
    # C6 — assembly gaps
    Refusal("C6_GAP_PROCEDURE", "C6", "An obligation has no procedure that implements it", "add the procedure module or record the gap", False, False),
    Refusal("C6_GAP_SANCTION", "C6", "A prohibition has no sanction behind it", "add the sanction module or downgrade enforceability", False, False),
    Refusal("C6_GAP_INSTITUTION", "C6", "A duty names an institution the stack does not create", "add the institution module or mark the actor as external", False, False),
    Refusal("C6_ORPHAN_TERM", "C6", "A term is defined but never used", "remove the term or use it; unused terms inflate coverage", False, True),
    # C7 — stack and lock
    Refusal("C7_STACK_MODULE_UNKNOWN", "C7", "The stack references a module absent from the registry", "add the module or fix the id", False, True),
    Refusal("C7_STACK_EMPTY", "C7", "The stack contains no modules", "select at least one module", False, True),
    Refusal("C7_STACK_LOCK_MISMATCH", "C7", "The lockfile does not match the current registry", "re-run the assembler; never hand-edit the lock", False, False),
    # C8 — ratings
    Refusal("C8_RATING_METHOD_MISSING", "C8", "A rating carries no method version", "name the method; a rating without a method is an opinion", False, False),
    Refusal("C8_RATING_EVIDENCE_MISSING", "C8", "A rating cites no evidence", "attach the finding ids the score was computed from", False, False),
    # C9 — claims and language
    Refusal("C9_CLAIM_STRONG_WORD", "C9", "A claim uses language stronger than its evidence type", "lower the wording or raise the evidence", False, False),
    Refusal("C9_CLAIM_NOT_CLAIMED_MISSING", "C9", "A report omits the not-claimed boundary", "every verdict ships with what it does not assert", False, True),
    # L — source library
    Refusal("L1_DUPLICATE_ID", "L", "Two library entries share an id", "merge them or give one a new id; ids are never reused", False, False),
    Refusal("L2_MISSING_FIELD", "L", "A library entry lacks a required field", "fill it; a source without a claim is a bookmark, not a source", False, True),
    Refusal("L3_BAD_STATUS", "L", "A library entry uses a status or relevance outside the closed set", "pick one of read/partial/unread/rejected and core/useful/peripheral/rejected", False, True),
    Refusal("L4_READ_WITHOUT_NOTE", "L", "An entry claims `read` but records no reading", "write what was read and when, or downgrade the status", False, False),
    Refusal("L5_ADOPT_WITHOUT_PATH", "L", "An entry claims an adoption but names no repository path", "name the file that carries the adoption, or drop the claim", False, False),
    Refusal("L6_UNKNOWN_PATH", "L", "An adoption points at a path that does not exist", "fix the path or the claim", False, True),
    Refusal("L7_REJECTED_WITHOUT_REASON", "L", "A rejected entry carries no reason", "state why; a rejection without a reason will be re-litigated", False, False),
    Refusal("L8_REGISTRY_STALE", "L", "The generated registry does not match the sources", "run `nomos library build`", False, True),
    # P — provenance
    Refusal("P1_PROV_AGENT_MISSING", "P1", "A module names no agent that produced it", "set extraction.by; an anonymous artifact is not evidence", False, False),
    Refusal("P1_PROV_DATE_MISSING", "P1", "A module records no extraction date", "set extraction.date", False, True),
    Refusal("P1_ELI_MALFORMED", "P1", "An external identifier is not an http(s) URI", "use the official ELI or drop the field", False, True),
    Refusal("P1_SOURCE_UNPINNED", "P1", "A source has no url or no licence", "pin the document and its licence", False, False),
    # X — cell catalogue signals
    Refusal("X1_CORRELATIVE_UNENCODED", "X1", "A right has no encoded correlative duty on the same action", "encode the duty or record the asymmetry as a gap", False, True),
    Refusal("X2_DEAD_CELL", "X2", "A cell is not used by any stack", "adopt it in a stack or record why it exists", False, True),
    # D — documents
    Refusal("D1_STALE_NUMBER", "D1", "A number in a document disagrees with the artefacts", "regenerate or fix the document", False, True),
    Refusal("D2_STALE_VERSION", "D2", "A document still speaks in a historical version", "state the current state", False, True),
    Refusal("D3_ROADMAP_DONE", "D3", "The roadmap lists work that is implemented", "remove the row or reopen the work", False, True),
    Refusal("D4_CLAIMS_EMPTY", "D4", "The claim registry has no typed claims", "add a claim with a command and an expectation", False, True),
    Refusal("D5_CLAIM_OVERSTATED", "D5", "A claim is worded more strongly than its evidence type permits", "lower the wording or raise the evidence", False, True),
    # I — the interop channel
    Refusal("I1_INTEROP_EMPTY", "I1", "The interop channel has no README or no protocol", "write the protocol first", False, True),
    Refusal("I2_NOTE_NO_COMMITS", "I2", "A note does not name both commits", "add the header", False, True),
    Refusal("I3_NOTE_DIRECTION", "I3", "A note names the same repository as sender and receiver", "fix the direction", False, True),
    Refusal("I4_NOTE_NOT_IN_LEDGER", "I4", "A note is not listed in the ledger", "add the row", False, True),
    Refusal("I5_LEDGER_WITHOUT_NOTE", "I5", "The ledger lists a note that does not exist", "remove the row or write the note", False, True),
    # C8 — competence
    Refusal("C8_COMPETENCE_UNAUTHORIZED", "C8", "The enacting authority had no competence for this act", "cite the enabling basis or leave the act out", False, False),
    Refusal("C8_COMPETENCE_UNDETERMINED", "C8", "The module names no enacting authority, or the authority is unknown", "declare the authority in corpus/_authorities.json", False, True),
)

BY_CODE = {r.code: r for r in CATALOGUE}


def get(code: str) -> Refusal:
    try:
        return BY_CODE[code]
    except KeyError as exc:  # pragma: no cover - programming error
        raise KeyError(f"unknown refusal code {code!r}") from exc


def finding(code: str, subject: str, expected: str = "", observed: str = "", detail: str = "") -> dict:
    """Build one finding. Unknown codes fail loudly rather than printing free text."""
    r = get(code)
    return {
        "code": code,
        "layer": r.layer,
        "subject": subject,
        "expected": expected,
        "observed": observed,
        "detail": detail,
        "next_action": r.next_action,
        "retryable": r.retryable,
        "auto_fixable": r.auto_fixable,
    }


def cap(findings: Iterable[dict], limit: int = MAX_FINDINGS) -> list[dict]:
    out = list(findings)
    return out[:limit]


def codes() -> list[str]:
    return [r.code for r in CATALOGUE]
