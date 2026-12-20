"""T-554 NEXUS-01 lane scaffold — S0 design-only, pure stdlib, no runtime wiring.

Machine-readable lane registry + deterministic validator for the NEXUS primitives
named in docs/nexus/AUDIT-01.md (commit 4a563538): Event with evidence classes
observed|inferred|proved|predicted, ActionContract (pre/act/post, reversibility,
capability, evidence_class_required, verification_at, calibration_ttl_s), and a
synthetic two-contract document-move fixture.  The helper only VALIDATES a
caller-supplied fixture: it never performs an action, never touches the network
or a real filesystem tree, creates no journal and stores nothing.  HSJ2/HSJ3 are
referenced as the existing journal format only — no second journal is created.

Epistemic model (fail-closed, deterministic for a caller-supplied ``now``):
  * classes: observed, inferred, proved, predicted.  Only ``observed`` and
    ``proved`` may justify an irreversible transition; ``inferred`` and
    ``predicted`` there produce the typed failure ``evidence_insufficient``.
  * a contract whose verification_at is missing/future or whose calibration TTL
    elapsed is stale -> tier ``unknown`` -> every transition is refused
    (``verification_stale`` + ``tier_unknown``).
  * an event whose TTL elapsed or that is future-dated is expired -> not usable
    (``evidence_expired`` / ``evidence_missing`` + ``tier_unknown``).
  * a required capability absent from the granted set (or granted set given as
    None = unknown) -> ``capability_missing``.
  * unknown evidence class -> ``unknown_evidence_class`` + ``tier_unknown``.
  * reversibility: irreversible > compensable > reversible; the default for a
    contract that does not state it is ``irreversible`` (delete is irreversible
    by default; rename is treated as reversible ONLY when the caller says so).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
import hashlib
import re
from typing import Any, Iterable

SCHEMA = "herness.nexus-lane.v1"
FIXTURE_SCHEMA = "herness.nexus-lane.fixture.v1"

EVIDENCE_CLASSES = ("observed", "inferred", "proved", "predicted")
REVERSIBILITY = ("irreversible", "compensable", "reversible")
TIERS = ("proved", "observed", "inferred", "predicted", "unknown")
# Rank of a tier / class; higher is stronger.  unknown is weakest (fail-closed).
TIER_RANK = {"proved": 4, "observed": 3, "inferred": 2, "predicted": 1, "unknown": 0}
# Classes admitted for irreversible transitions: only these two.
IRREVERSIBLE_CLASSES = ("observed", "proved")
# Fail-closed defaults when a contract omits them.
DEFAULT_REVERSIBILITY = "irreversible"
DEFAULT_REQUIRED_CLASS = "observed"

FAILURE_CODES = (
    "unknown_evidence_class",
    "evidence_expired",
    "verification_stale",
    "evidence_missing",
    "evidence_insufficient",
    "capability_missing",
    "tier_unknown",
    "precondition_unmet",
    "postcondition_unmet",
)


class NexusLaneError(ValueError):
    """Invalid lane input (fixture object, duplicate id, bad timestamp)."""


class ValidationFailure(dict):
    """One typed refusal: {code, contract_id?, event_id?, detail}; JSON-friendly."""

    def __init__(self, code: str, *, contract_id: str | None = None, event_id: str | None = None,
                 detail: str = "") -> None:
        super().__init__(code=code, contract_id=contract_id, event_id=event_id, detail=detail)
        self.code = code

    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    def __str__(self) -> str:
        parts = [str(self["code"])]
        if self.get("contract_id"):
            parts.append(f"contract={self['contract_id']}")
        if self.get("event_id"):
            parts.append(f"event={self['event_id']}")
        if self.get("detail"):
            parts.append(str(self["detail"]))
        return " ".join(parts)


# ---------------------------------------------------------------------------
# Time: caller-supplied UTC instants only; no wall-clock default anywhere.
# ---------------------------------------------------------------------------
_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z$")


def parse_ts(value: object, what: str = "timestamp") -> datetime:
    """Parse an ISO-8601 UTC instant ending in Z; anything else fails closed."""
    if isinstance(value, datetime):
        if value.tzinfo is None or value.utcoffset() is None:
            raise NexusLaneError(f"{what} must be timezone-aware")
        return value.astimezone(timezone.utc)
    if not isinstance(value, str) or not _TS_RE.match(value):
        raise NexusLaneError(f"{what} must be an ISO-8601 UTC timestamp ending in Z")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError as exc:
        raise NexusLaneError(f"{what} is not a valid calendar instant: {value!r}") from exc


def format_ts(dt: datetime) -> str:
    return parse_ts(dt, "datetime").strftime("%Y-%m-%dT%H:%M:%SZ")


def _nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _int_nonneg(value: object, what: str) -> int:
    if type(value) is not int or value < 0:
        raise NexusLaneError(f"{what} must be a non-negative integer")
    return value


def _require_keys(data: object, required: set[str], kind: str, *, optional: set[str] | None = None) -> dict:
    if not isinstance(data, dict):
        raise NexusLaneError(f"{kind} must be an object")
    optional = optional or set()
    missing = sorted(required - set(data))
    extra = sorted(set(data) - required - optional)
    if missing:
        raise NexusLaneError(f"{kind} missing required fields: {', '.join(missing)}")
    if extra:
        raise NexusLaneError(f"{kind} has unknown fields: {', '.join(extra)}")
    return data


# ---------------------------------------------------------------------------
# Primitives
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Event:
    """Append-only-style observation delta with provenance, class and TTL.

    ``payload_digest`` is a caller-supplied SHA-256 hex string (or "") proving
    which payload this synthetic event is about; the helper never hashes live
    content.  ``ttl_s`` is how long the evidence stays usable after ``at``.
    """

    id: str
    source: str
    at: str
    evidence_class: str
    ttl_s: int
    payload_digest: str = ""

    def __post_init__(self) -> None:
        if not _nonempty(self.id):
            raise NexusLaneError("Event.id must be a nonempty string")
        if not _nonempty(self.source):
            raise NexusLaneError("Event.source must be a nonempty string")
        parse_ts(self.at, "Event.at")
        if not _nonempty(self.evidence_class) or self.evidence_class not in EVIDENCE_CLASSES:
            # Fail-closed at construction: an unknown class is never admitted.
            raise NexusLaneError(f"Event.evidence_class unknown: {self.evidence_class!r}")
        _int_nonneg(self.ttl_s, "Event.ttl_s")
        if not isinstance(self.payload_digest, str):
            raise NexusLaneError("Event.payload_digest must be a string")
        if self.payload_digest and not re.fullmatch(r"[0-9a-fA-F]{64}", self.payload_digest):
            raise NexusLaneError("Event.payload_digest must be 64 hex characters or empty")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: object) -> "Event":
        d = _require_keys(data, {"id", "source", "at", "evidence_class", "ttl_s"}, "Event", optional={"payload_digest"})
        return cls(id=d["id"], source=d["source"], at=d["at"], evidence_class=d["evidence_class"],
                   ttl_s=d["ttl_s"], payload_digest=d.get("payload_digest", "") or "")

    def expired(self, now: datetime) -> bool:
        """True when the evidence is not usable at ``now`` (ttl elapsed or future)."""
        at, n = parse_ts(self.at, "Event.at"), parse_ts(now, "now")
        if at > n:
            return True
        return (n - at).total_seconds() >= self.ttl_s


@dataclass(frozen=True)
class Precondition:
    """Declared precondition; checked against evidence or the synthetic state.

    requirement:
      any   : at least one usable event satisfies the evidence requirement;
      all   : every event id in ``evidence_refs`` is present and usable;
      state : ``state[subject] == expected`` (declared world fact);
      present : ``state[subject]`` is truthy.
    """

    id: str
    requirement: str = "any"
    subject: str = ""
    evidence_class: str | None = None
    evidence_refs: tuple[str, ...] = ()
    expected: Any = None
    description: str = ""

    def __post_init__(self) -> None:
        if not _nonempty(self.id):
            raise NexusLaneError("Precondition.id must be a nonempty string")
        if self.requirement not in ("any", "all", "state", "present"):
            raise NexusLaneError(f"Precondition.requirement unknown: {self.requirement!r}")
        if self.evidence_class is not None and self.evidence_class not in EVIDENCE_CLASSES:
            raise NexusLaneError(f"Precondition.evidence_class unknown: {self.evidence_class!r}")
        if not isinstance(self.evidence_refs, tuple) or any(not _nonempty(x) for x in self.evidence_refs):
            raise NexusLaneError("Precondition.evidence_refs must be a tuple of nonempty strings")
        if self.requirement in ("all", "any") and not self.subject and not self.evidence_refs:
            raise NexusLaneError("evidence precondition needs subject or evidence_refs")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: object) -> "Precondition":
        d = _require_keys(data, {"id"}, "Precondition",
                          optional={"requirement", "subject", "evidence_class", "evidence_refs", "expected", "description"})
        refs = d.get("evidence_refs", ()) or ()
        if not isinstance(refs, (list, tuple)):
            raise NexusLaneError("Precondition.evidence_refs must be a list")
        return cls(id=d["id"], requirement=d.get("requirement", "any"), subject=d.get("subject", ""),
                   evidence_class=d.get("evidence_class"), evidence_refs=tuple(refs),
                   expected=d.get("expected"), description=d.get("description", ""))


@dataclass(frozen=True)
class ActionContract:
    """Ground-truth transition contract Pre -> Action -> Post with calibration.

    ``reversibility`` defaults to ``irreversible`` (fail-closed): a deletion
    that omits the flag is treated as irreversible; a rename becomes reversible
    only when the caller explicitly states it.  ``verification_at`` +
    ``calibration_ttl_s`` bound the contract's freshness; a missing, future or
    stale verification yields tier unknown and refuses every transition.
    """

    id: str
    pre_conditions: tuple[Precondition, ...]
    act: str
    post_conditions: tuple[str, ...]
    reversibility: str = DEFAULT_REVERSIBILITY
    capability: str = ""
    evidence_class_required: str = DEFAULT_REQUIRED_CLASS
    verification_at: str = ""
    calibration_ttl_s: int = 0

    def __post_init__(self) -> None:
        if not _nonempty(self.id):
            raise NexusLaneError("ActionContract.id must be a nonempty string")
        if (not isinstance(self.pre_conditions, tuple) or not self.pre_conditions
                or any(not isinstance(p, Precondition) for p in self.pre_conditions)):
            raise NexusLaneError("ActionContract.pre_conditions must be a nonempty tuple of Precondition")
        if not _nonempty(self.act):
            raise NexusLaneError("ActionContract.act must be a nonempty string")
        if (not isinstance(self.post_conditions, tuple) or not self.post_conditions
                or any(not _nonempty(x) for x in self.post_conditions)):
            raise NexusLaneError("ActionContract.post_conditions must be a nonempty tuple of nonempty strings")
        if not _nonempty(self.reversibility) or self.reversibility not in REVERSIBILITY:
            raise NexusLaneError(f"ActionContract.reversibility unknown: {self.reversibility!r}")
        if not _nonempty(self.capability):
            raise NexusLaneError("ActionContract.capability must be a nonempty string")
        if not _nonempty(self.evidence_class_required) or self.evidence_class_required not in EVIDENCE_CLASSES:
            raise NexusLaneError(f"ActionContract.evidence_class_required unknown: {self.evidence_class_required!r}")
        if not _nonempty(self.verification_at):
            raise NexusLaneError("ActionContract.verification_at is required (fail-closed)")
        parse_ts(self.verification_at, "ActionContract.verification_at")
        _int_nonneg(self.calibration_ttl_s, "ActionContract.calibration_ttl_s")
        if self.calibration_ttl_s == 0:
            raise NexusLaneError("ActionContract.calibration_ttl_s must be positive (no perpetual verification)")
        if self.reversibility == "irreversible" and self.evidence_class_required not in IRREVERSIBLE_CLASSES:
            raise NexusLaneError("irreversible contract requires evidence_class_required observed|proved")

    def to_dict(self) -> dict[str, Any]:
        return {**asdict(self), "pre_conditions": [p.to_dict() for p in self.pre_conditions]}

    @classmethod
    def from_dict(cls, data: object) -> "ActionContract":
        d = _require_keys(data, {"id", "act", "post_conditions"}, "ActionContract",
                          optional={"pre_conditions", "reversibility", "capability", "evidence_class_required",
                                    "verification_at", "calibration_ttl_s"})
        pres = d.get("pre_conditions", ()) or ()
        posts = d.get("post_conditions", ()) or ()
        if not isinstance(pres, (list, tuple)):
            raise NexusLaneError("ActionContract.pre_conditions must be a list")
        if not isinstance(posts, (list, tuple)):
            raise NexusLaneError("ActionContract.post_conditions must be a list")
        return cls(
            id=d["id"], act=d["act"],
            pre_conditions=tuple(p if isinstance(p, Precondition) else Precondition.from_dict(p) for p in pres),
            post_conditions=tuple(posts),
            reversibility=d.get("reversibility", DEFAULT_REVERSIBILITY),
            capability=d.get("capability", ""),
            evidence_class_required=d.get("evidence_class_required", DEFAULT_REQUIRED_CLASS),
            verification_at=d.get("verification_at", ""),
            calibration_ttl_s=d.get("calibration_ttl_s", 0),
        )

    def stale(self, now: datetime) -> bool:
        """True when verification is missing in time terms, future-dated, or older than the TTL."""
        verified = parse_ts(self.verification_at, "ActionContract.verification_at")
        n = parse_ts(now, "now")
        age = int((n - verified).total_seconds())
        if age < 0:
            return True
        return age >= int(self.calibration_ttl_s)


# ---------------------------------------------------------------------------
# Lane evaluation
# ---------------------------------------------------------------------------
@dataclass
class LaneReport:
    """Deterministic result of ``validate_lane``; ``ok`` is all-or-nothing."""

    ok: bool
    now: str
    tiers: dict[str, str] = field(default_factory=dict)
    admitted: tuple[str, ...] = ()
    refused: tuple[str, ...] = ()
    failures: tuple[ValidationFailure, ...] = ()

    def codes(self) -> list[str]:
        return [f["code"] for f in self.failures]

    def for_contract(self, contract_id: str) -> list[ValidationFailure]:
        return [f for f in self.failures if f.get("contract_id") == contract_id]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA, "ok": self.ok, "now": self.now, "tiers": dict(self.tiers),
            "admitted": list(self.admitted), "refused": list(self.refused),
            "failures": [dict(f) for f in self.failures],
        }


def _matching_events(pre: Precondition, events: dict[str, Event], state: dict[str, Any]) -> list[Event]:
    """Events linked to precondition ``pre`` by id reference, digest or tag."""
    tags = state.get("evidence_tags") if isinstance(state.get("evidence_tags"), dict) else {}
    digests = state.get("evidence_digests") if isinstance(state.get("evidence_digests"), dict) else {}
    wanted_digest = digests.get(pre.subject) if pre.subject else None
    out = []
    for ev in events.values():
        if ev.id in pre.evidence_refs:
            out.append(ev)
            continue
        if pre.subject and wanted_digest and ev.payload_digest == wanted_digest:
            out.append(ev)
            continue
        if pre.subject and pre.subject in (tags.get(ev.id) or ()):
            out.append(ev)
    return out


def _tier_for(contract: ActionContract, events: Iterable[Event], now: datetime) -> str:
    """Strongest usable evidence class supports, or unknown (stale contract / no usable evidence)."""
    if contract.stale(now):
        return "unknown"
    usable = [ev for ev in events if not ev.expired(now)]
    if not usable:
        return "unknown"
    best = max(TIER_RANK.get(ev.evidence_class, 0) for ev in usable)
    for name in ("proved", "observed", "inferred", "predicted"):
        if TIER_RANK[name] == best:
            return name
    return "unknown"


def _evaluate_contract(contract: ActionContract, events: dict[str, Event], now: datetime,
                       granted: set[str], state: dict[str, Any], check_post: bool) -> list[ValidationFailure]:
    fails: list[ValidationFailure] = []
    cid = contract.id

    # 1. granted capability (granted, not merely described; None grant = empty).
    if contract.capability not in granted:
        fails.append(ValidationFailure("capability_missing", contract_id=cid, detail=contract.capability))

    # 2. freshness of the contract's own verification.
    if contract.stale(now):
        fails.append(ValidationFailure("verification_stale", contract_id=cid,
                                       detail=f"calibration ttl {contract.calibration_ttl_s}s exceeded or verification future-dated"))
        fails.append(ValidationFailure("tier_unknown", contract_id=cid, detail="stale verification -> tier unknown"))

    # 3. classes named by the contract or the events must be known.
    for p in contract.pre_conditions:
        if p.evidence_class is not None and p.evidence_class not in EVIDENCE_CLASSES:
            fails.append(ValidationFailure("unknown_evidence_class", contract_id=cid, detail=f"precondition {p.id}"))
            fails.append(ValidationFailure("tier_unknown", contract_id=cid, detail=f"unknown evidence class in {p.id}"))
    for ev in events.values():
        if ev.evidence_class not in EVIDENCE_CLASSES:
            fails.append(ValidationFailure("unknown_evidence_class", contract_id=cid, event_id=ev.id,
                                           detail=f"event evidence_class {ev.evidence_class!r}"))
            fails.append(ValidationFailure("tier_unknown", contract_id=cid, event_id=ev.id, detail="unknown evidence class"))

    # 4. preconditions.
    irreversible = contract.reversibility == "irreversible"
    for p in contract.pre_conditions:
        if p.requirement in ("any", "all"):
            required = p.evidence_class or contract.evidence_class_required
            if p.requirement == "any":
                matched = _matching_events(p, events, state)
                usable = [ev for ev in matched if not ev.expired(now)]
                if not matched:
                    fails.append(ValidationFailure("evidence_missing", contract_id=cid, detail=p.id))
                    fails.append(ValidationFailure("tier_unknown", contract_id=cid, detail=f"no evidence for {p.id}"))
                    continue
                if not usable:
                    for ev in matched:
                        fails.append(ValidationFailure("evidence_expired", contract_id=cid, event_id=ev.id, detail=p.id))
                    fails.append(ValidationFailure("tier_unknown", contract_id=cid, detail=f"only expired evidence for {p.id}"))
                    continue
                admitted = [ev for ev in usable if (ev.evidence_class in IRREVERSIBLE_CLASSES and irreversible)
                            or (not irreversible and TIER_RANK.get(ev.evidence_class, 0) >= TIER_RANK[required])]
                if not admitted:
                    fails.append(ValidationFailure("evidence_insufficient", contract_id=cid, detail=f"{p.id}: need {required}"
                                                   + (" observed|proved" if irreversible else "")))
                    fails.append(ValidationFailure("tier_unknown", contract_id=cid, detail=f"evidence class too weak for {p.id}"))
            else:  # all referenced events must be present, fresh and class-admissible
                for ref in p.evidence_refs:
                    ev = events.get(ref)
                    if ev is None:
                        fails.append(ValidationFailure("evidence_missing", contract_id=cid, detail=f"{p.id}: {ref}"))
                        fails.append(ValidationFailure("tier_unknown", contract_id=cid, detail=f"missing event {ref}"))
                        continue
                    if ev.expired(now):
                        fails.append(ValidationFailure("evidence_expired", contract_id=cid, event_id=ref, detail=p.id))
                        fails.append(ValidationFailure("tier_unknown", contract_id=cid, event_id=ref, detail="expired evidence"))
                        continue
                    ok_class = ((ev.evidence_class in IRREVERSIBLE_CLASSES) if irreversible
                                else (ev.evidence_class == "proved" or ev.evidence_class == required))
                    if not ok_class:
                        fails.append(ValidationFailure("evidence_insufficient", contract_id=cid, event_id=ref,
                                                       detail=f"{p.id}: class {ev.evidence_class} not admitted"))
                        fails.append(ValidationFailure("tier_unknown", contract_id=cid, event_id=ref, detail=f"weak evidence for {p.id}"))
        elif p.requirement == "state":
            if p.subject not in state or state.get(p.subject) != p.expected:
                fails.append(ValidationFailure("precondition_unmet", contract_id=cid, detail=f"{p.id}: {p.subject} != {p.expected!r}"))
                fails.append(ValidationFailure("tier_unknown", contract_id=cid, detail=f"state check failed: {p.id}"))
        else:  # present
            if not state.get(p.subject):
                fails.append(ValidationFailure("precondition_unmet", contract_id=cid, detail=f"{p.id}: {p.subject} absent"))
                fails.append(ValidationFailure("tier_unknown", contract_id=cid, detail=f"presence check failed: {p.id}"))

    # 5. optional observation of postconditions after the synthetic action.
    if check_post:
        observed = state.get("post_verified") or ()
        for post in contract.post_conditions:
            if post not in observed:
                fails.append(ValidationFailure("postcondition_unmet", contract_id=cid, detail=post))
                fails.append(ValidationFailure("tier_unknown", contract_id=cid, detail=f"postcondition not observed: {post}"))
    return fails


def validate_lane(contracts: Iterable[ActionContract], events: Iterable[Event], *, now: str | datetime,
                  capabilities: Iterable[str] | None = (), state: dict[str, Any] | None = None,
                  check_post: bool = False) -> LaneReport:
    """Validate all contracts in a lane at caller-supplied ``now`` (UTC).

    ``capabilities`` is the granted capability set (None = unknown grant = empty).
    Returns a LaneReport; ``ok`` is True only when every contract is admitted.
    Raises NexusLaneError on malformed input (duplicates, bad timestamp).
    """
    now_dt = parse_ts(now, "now")
    state = dict(state or {})
    by_id: dict[str, Event] = {}
    for ev in events:
        if not isinstance(ev, Event):
            raise NexusLaneError("events must be Event instances")
        if ev.id in by_id:
            raise NexusLaneError(f"duplicate event id: {ev.id}")
        by_id[ev.id] = ev
    seen: set[str] = set()
    tiers: dict[str, str] = {}
    admitted: list[str] = []
    refused: list[str] = []
    failures: list[ValidationFailure] = []
    granted = set() if capabilities is None else set(capabilities)
    for contract in contracts:
        if not isinstance(contract, ActionContract):
            raise NexusLaneError("contracts must be ActionContract instances")
        if contract.id in seen:
            raise NexusLaneError(f"duplicate contract id: {contract.id}")
        seen.add(contract.id)
        tiers[contract.id] = _tier_for(contract, by_id.values(), now_dt)
        cfails = _evaluate_contract(contract, by_id, now_dt, granted, state, check_post)
        if cfails:
            failures.extend(cfails)
            refused.append(contract.id)
        else:
            admitted.append(contract.id)
    return LaneReport(ok=not failures and not refused, now=format_ts(now_dt), tiers=tiers,
                      admitted=tuple(admitted), refused=tuple(refused), failures=tuple(failures))


# ---------------------------------------------------------------------------
# Hypothesis card bridge (reuses core/hypothesis_card.py contract)
# ---------------------------------------------------------------------------
_DESIGN_ONLY = re.compile(r"design[\s-]*only", re.IGNORECASE)


def validate_hypothesis_card(card: object) -> dict[str, Any]:
    """Validate a lane card through core.hypothesis_card.HypothesisCard (fail-closed).

    Returns the normalised dict.  Raises core.hypothesis_card.HypothesisError
    on any contract violation; additionally requires ``non_claims`` to state
    the S0 design-only boundary so a lane card cannot silently claim runtime
    evidence.  The lane does not create or mutate cards.
    """
    from core import hypothesis_card as hc
    if not isinstance(card, dict):
        raise hc.HypothesisError("hypothesis card must be a dict")
    validated = hc.HypothesisCard.from_dict(card)
    if not any(_DESIGN_ONLY.search(claim) for claim in validated.non_claims):
        raise hc.HypothesisError("non_claims must state the S0 design-only boundary")
    return validated.to_dict()


# ---------------------------------------------------------------------------
# Synthetic fixture: moving documents between folders (no filesystem access)
# ---------------------------------------------------------------------------
def synthetic_fixture() -> dict[str, Any]:
    """Deterministic synthetic lane: reversible rename vs irreversible delete.

    Scenario (all names synthetic): document ``report`` belongs_to folder ``A``;
    target folder ``B`` exists.  Two contracts:
      * ``rename_doc_a_to_b`` — reversibility stated ``reversible``, capability
        ``fs.move``, fresh verification, requires ``observed`` evidence for
        write permission; reversible so weaker classes are tolerated in general.
      * ``delete_doc_a`` — reversibility explicitly ``irreversible``, capability
        ``fs.delete``, fresh verification, requires ``observed`` evidence.
    Returns {"schema", "now", "capabilities", "state", "contracts", "events"}.
    """
    now = "2026-12-20T03:59:59Z"
    verified = "2026-12-20T03:45:00Z"
    digest_state = hashlib.sha256(b"doc:report in folder A; folder B exists").hexdigest()
    pres_rename = (
        Precondition(id="write permission on folder A", requirement="any", subject="write_permission_a",
                     description="synthetic observation of write permission on the source folder"),
        Precondition(id="target folder B exists", requirement="state", subject="target_exists", expected=True),
        Precondition(id="document report belongs_to folder A", requirement="state", subject="belongs_to", expected="folder A"),
    )
    rename = ActionContract(
        id="rename_doc_a_to_b", pre_conditions=pres_rename, act="fs.rename(report, A->B)",
        post_conditions=("report belongs_to folder B", "folder A no longer contains report"),
        reversibility="reversible", capability="fs.move", evidence_class_required="observed",
        verification_at=verified, calibration_ttl_s=3600,
    )
    pres_delete = (
        Precondition(id="write permission on folder A", requirement="any", subject="write_permission_a",
                     evidence_class="observed"),
        Precondition(id="target exists: report belongs_to folder A", requirement="state", subject="belongs_to",
                     expected="folder A"),
    )
    delete = ActionContract(
        id="delete_doc_a", pre_conditions=pres_delete, act="fs.delete(report)",
        post_conditions=("report does not exist",),
        reversibility="irreversible", capability="fs.delete", evidence_class_required="observed",
        verification_at=verified, calibration_ttl_s=1800,
    )
    events = (
        Event(id="ev-observed-perm", source="harness:synthetic-uia", at="2026-12-20T03:59:00Z",
              evidence_class="observed", ttl_s=600, payload_digest=digest_state),
        Event(id="ev-inferred-perm", source="harness:synthetic-llm", at="2026-12-20T03:59:00Z",
              evidence_class="inferred", ttl_s=600),
    )
    state = {
        "target_exists": True,
        "belongs_to": "folder A",
        "evidence_digests": {"write_permission_a": digest_state},
        "evidence_tags": {"ev-observed-perm": ("write_permission_a",), "ev-inferred-perm": ("write_permission_a",)},
    }
    return {"schema": FIXTURE_SCHEMA, "now": now, "capabilities": ("fs.move", "fs.delete"),
            "state": state, "contracts": (rename, delete), "events": events}


def fixture_report(fixture: dict[str, Any] | None = None, *, now: str | None = None,
                   capabilities: Iterable[str] | None = None, events: Iterable[Event] | None = None,
                   state: dict[str, Any] | None = None, check_post: bool = False) -> LaneReport:
    """Evaluate the synthetic fixture (or overrides) with ``validate_lane``."""
    fx = fixture if fixture is not None else synthetic_fixture()
    return validate_lane(
        fx["contracts"], fx["events"] if events is None else events,
        now=fx["now"] if now is None else now,
        capabilities=fx["capabilities"] if capabilities is None else capabilities,
        state=fx["state"] if state is None else state, check_post=check_post,
    )
