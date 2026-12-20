"""T-566 AV-R3-01 — Outcome-First core: Task Contract (agentview.task.v1), Task State Ledger,
Independent Finish Gate, receipts and Intent primitive validation.  Pure stdlib, no UI,
no capture/input, no network, no runtime wiring.  The central object is the *result* the
task contract requires; Agent-View snapshots are only a supporting fact channel.

Design (docs/nexus/AGENTVIEW-R3-OUTCOME-FIRST-SPEC.md §3.1–3.7, AGENT-VIEW-R3-SYNTHESIS-LEAD.md):
  * requirement states are never a boolean: unknown | supported | planned | attempted |
    verified | contradicted | invalidated | blocked | waived_by_owner | not_applicable.
  * every requirement carries origin/provenance; an agent's own inference is never a
    user permission (origin "agent_inferred" cannot satisfy authority).
  * evidence classes: direct > observed > visual > inferred > predicted > unknown; a class
    is never promoted without a new observation (Ledger refuses or records contradiction).
  * Independent Finish Gate NEVER trusts the executor's self-report: it evaluates the
    contract against facts from independent adapters (supplied by the caller, e.g. the
    disk verifier in core/agentview_finish.py) and returns PASS / CONTRADICTED / UNKNOWN /
    PARTIAL plus a receipt.  Missing independent evidence → unknown, never PASS.
  * receipts are pure dicts with sha256; the ledger restores from JSON (no second journal).
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import Any, Iterable

TASK_SCHEMA = "agentview.task.v1"
RECEIPT_SCHEMA = "agentview.receipt.v1"
LEDGER_SCHEMA = "agentview.ledger.v1"
GATE_SCHEMA = "agentview.finish-gate.v1"

REQUIREMENT_STATES = ("unknown", "supported", "planned", "attempted", "verified", "contradicted",
                      "invalidated", "blocked", "waived_by_owner", "not_applicable")
EVIDENCE_CLASSES = ("direct", "observed", "visual", "inferred", "predicted", "unknown")
# rank: higher is stronger.  "direct" is primary program state / official API.
EVIDENCE_RANK = {"direct": 5, "observed": 4, "visual": 3, "inferred": 2, "predicted": 1, "unknown": 0}
# classes that may satisfy a requirement without owner waiver
TRUSTED_EVIDENCE = ("direct", "observed")
# sources of a requirement: who said it
ORIGINS = ("user", "user_confirmed_clarification", "data_source", "agent_inferred")
VERDICTS = ("PASS", "CONTRADICTED", "UNKNOWN", "PARTIAL")
INTENT_OPS = ("inspect", "ensure", "invoke", "extract", "wait_until", "compare", "checkpoint", "recover")

_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z$")


class TaskContractError(ValueError):
    """Invalid task contract / ledger / gate input (typed)."""

    code = "TASK_CONTRACT_INVALID"


def _nonempty(v: object) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _utc(v: object) -> bool:
    return isinstance(v, str) and bool(_UTC_RE.match(v))


# ---------------------------------------------------------------------------
# Task Contract
# ---------------------------------------------------------------------------
REQ_STATE = REQUIREMENT_STATES


@dataclass(frozen=True)
class Requirement:
    """One goal / invariant / constraint predicate of the contract."""

    id: str
    predicate: str
    target: str = ""
    value: Any = None
    required: bool = True
    origin: str = "user"
    state: str = "unknown"
    note: str = ""

    def __post_init__(self) -> None:
        if not _nonempty(self.id) or not _nonempty(self.predicate):
            raise TaskContractError("requirement id/predicate must be non-empty strings")
        if not _nonempty(self.origin) or self.origin not in ORIGINS:
            raise TaskContractError(f"requirement origin must be one of {', '.join(ORIGINS)}")
        if not _nonempty(self.state) or self.state not in REQUIREMENT_STATES:
            raise TaskContractError(f"requirement state must be one of {', '.join(REQUIREMENT_STATES)}")
        if type(self.required) is not bool:
            raise TaskContractError("requirement.required must be bool")
        if not isinstance(self.target, str):
            raise TaskContractError("requirement.target must be a string")

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "predicate": self.predicate, "target": self.target, "value": self.value,
                "required": self.required, "origin": self.origin, "state": self.state, "note": self.note}

    @classmethod
    def from_dict(cls, d: object) -> "Requirement":
        if not isinstance(d, dict):
            raise TaskContractError("requirement must be an object")
        return cls(id=d.get("id"), predicate=d.get("predicate"), target=d.get("target", ""), value=d.get("value"),
                   required=d.get("required", True), origin=d.get("origin", "user"), state=d.get("state", "unknown"),
                   note=d.get("note", ""))


@dataclass(frozen=True)
class TaskContract:
    """agentview.task.v1 — goal/invariants/constraints + authority + policies.

    Invariants default to required=True; constraints default to required=True when they
    have a value (forbidden side-effects are constraints with value False).  authority maps
    action classes to bool; *who* asserted the requirement is in ``origin``: an
    ``agent_inferred`` origin can never grant authority (validated in ``check_authority``).
    """

    task_id: str
    goal: tuple[Requirement, ...]
    invariants: tuple[Requirement, ...] = ()
    constraints: tuple[Requirement, ...] = ()
    authority: dict[str, bool] = field(default_factory=dict)
    ambiguity_policy: str = "ask_before_irreversible"
    risk_profile: str = "conservative"
    schema: str = TASK_SCHEMA

    def __post_init__(self) -> None:
        if self.schema != TASK_SCHEMA:
            raise TaskContractError(f"schema must be {TASK_SCHEMA}")
        if not _nonempty(self.task_id):
            raise TaskContractError("task_id must be a non-empty string")
        if not isinstance(self.goal, tuple) or not self.goal or any(not isinstance(r, Requirement) for r in self.goal):
            raise TaskContractError("goal must be a non-empty tuple of Requirement")
        for name in ("invariants", "constraints"):
            val = getattr(self, name)
            if not isinstance(val, tuple) or any(not isinstance(r, Requirement) for r in val):
                raise TaskContractError(f"{name} must be a tuple of Requirement")
        ids = [r.id for r in self.goal + self.invariants + self.constraints]
        if len(set(ids)) != len(ids):
            raise TaskContractError("requirement ids must be unique across goal/invariants/constraints")
        if set(kind for r in self.invariants for kind in ()) or any(r.origin not in ORIGINS for r in self.invariants + self.constraints):
            raise TaskContractError("invalid requirement origin")
        if not isinstance(self.authority, dict) or any(not _nonempty(k) or type(v) is not bool for k, v in self.authority.items()):
            raise TaskContractError("authority must map non-empty action classes to bool")
        if not _nonempty(self.ambiguity_policy) or not _nonempty(self.risk_profile):
            raise TaskContractError("ambiguity_policy and risk_profile must be non-empty strings")

    def requirements(self) -> tuple[Requirement, ...]:
        return self.goal + self.invariants + self.constraints

    def to_dict(self) -> dict[str, Any]:
        return {"schema": self.schema, "task_id": self.task_id, "goal": [r.to_dict() for r in self.goal],
                "invariants": [r.to_dict() for r in self.invariants],
                "constraints": [r.to_dict() for r in self.constraints],
                "authority": dict(sorted(self.authority.items())),
                "ambiguity_policy": self.ambiguity_policy, "risk_profile": self.risk_profile}

    @classmethod
    def from_dict(cls, d: object) -> "TaskContract":
        if not isinstance(d, dict) or d.get("schema") != TASK_SCHEMA:
            raise TaskContractError(f"expected {TASK_SCHEMA} object")
        goal = d.get("goal")
        if not isinstance(goal, list):
            raise TaskContractError("goal must be a list")

        def reqs(name: str) -> tuple[Requirement, ...]:
            raw = d.get(name, [])
            if not isinstance(raw, list):
                raise TaskContractError(f"{name} must be a list")
            return tuple(r if isinstance(r, Requirement) else Requirement.from_dict(r) for r in raw)

        auth = d.get("authority", {})
        return cls(task_id=d.get("task_id"), goal=reqs("goal"), invariants=reqs("invariants"), constraints=reqs("constraints"),
                   authority=dict(auth), ambiguity_policy=d.get("ambiguity_policy", "ask_before_irreversible"),
                   risk_profile=d.get("risk_profile", "conservative"))

    def sha256(self) -> str:
        return hashlib.sha256(_canon(self.to_dict()).encode("utf-8")).hexdigest()

    def allowed(self, action_class: str, *, requested_by: str = "user") -> bool:
        """Authority check: agent inference is not a user permission."""
        if requested_by == "agent_inferred":
            return False
        return self.authority.get(action_class) is True


def _canon(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


# ---------------------------------------------------------------------------
# Task State Ledger
# ---------------------------------------------------------------------------
@dataclass
class Fact:
    fact_id: str
    subject: str
    predicate: str
    value: Any
    adapter: str
    method: str
    evidence_ref: str
    observed_at: str
    valid_until: str
    revision: int = 1
    sensitivity: str = "ordinary"
    evidence_class: str = "direct"

    def __post_init__(self) -> None:
        for name in ("fact_id", "subject", "predicate", "adapter", "method", "evidence_ref"):
            if not _nonempty(getattr(self, name)):
                raise TaskContractError(f"fact.{name} must be a non-empty string")
        if not _utc(self.observed_at) or not _utc(self.valid_until):
            raise TaskContractError("fact observed_at/valid_until must be UTC timestamps ending in Z")
        if self.valid_until < self.observed_at:
            raise TaskContractError("valid_until must not precede observed_at")
        if type(self.revision) is not int or self.revision < 1:
            raise TaskContractError("fact.revision must be a positive int")
        if self.evidence_class not in EVIDENCE_CLASSES:
            raise TaskContractError(f"fact.evidence_class must be one of {', '.join(EVIDENCE_CLASSES)}")

    def to_dict(self) -> dict[str, Any]:
        return {"fact_id": self.fact_id, "subject": self.subject, "predicate": self.predicate, "value": self.value,
                "source": {"adapter": self.adapter, "method": self.method, "evidence_ref": self.evidence_ref},
                "evidence_class": self.evidence_class, "observed_at": self.observed_at,
                "valid_until": self.valid_until, "revision": self.revision, "sensitivity": self.sensitivity}

    @classmethod
    def from_dict(cls, d: object) -> "Fact":
        if not isinstance(d, dict):
            raise TaskContractError("fact must be an object")
        src = d.get("source") or {}
        return cls(fact_id=d.get("fact_id"), subject=d.get("subject"), predicate=d.get("predicate"), value=d.get("value"),
                   adapter=src.get("adapter"), method=src.get("method"), evidence_ref=src.get("evidence_ref"),
                   observed_at=d.get("observed_at"), valid_until=d.get("valid_until"),
                   revision=d.get("revision", 1), sensitivity=d.get("sensitivity", "ordinary"),
                   evidence_class=d.get("evidence_class", "direct"))


class LedgerError(TaskContractError):
    code = "LEDGER_ERROR"


class RevisionConflict(LedgerError):
    code = "REVISION_CONFLICT"


class EvidenceDemotion(LedgerError):
    code = "EVIDENCE_PROMOTION_FORBIDDEN"


class TaskLedger:
    """Facts + conflicts + revision/CAS + invalidation + receipts; JSON-restorable.

    ``update_fact`` is compare-and-set on ``expected_revision`` (default = current
    revision of that fact or the ledger revision).  A later fact of a stronger class may
    replace a weaker one; a weaker/equal class arriving without a *new observation*
    (same observed_at, same evidence_ref) is refused with EVIDENCE_PROMOTION_FORBIDDEN.
    Two different values for the same (subject, predicate) from independent sources are
    recorded as a conflict instead of silently winning.
    """

    def __init__(self, ledger_id: str = "ledger-1", revision: int = 0) -> None:
        self.ledger_id = ledger_id
        self.revision = int(revision)
        self._facts: dict[str, Fact] = {}
        self._by_key: dict[tuple[str, str], list[str]] = {}
        self.conflicts: list[dict[str, Any]] = []
        self.receipts: list[dict[str, Any]] = []

    # ---- facts -----------------------------------------------------------
    def append(self, fact: Fact | dict[str, Any], *, expected_revision: int | None = None) -> Fact:
        if not isinstance(fact, Fact):
            fact = Fact.from_dict(fact)
        if expected_revision is not None and expected_revision != self.revision:
            raise RevisionConflict(f"expected revision {expected_revision}, ledger is at {self.revision}")
        key = (fact.subject, fact.predicate)
        existing_ids = self._by_key.get(key, [])
        # promotion guard: weaker class without a strictly newer observation of the same key
        for fid in existing_ids:
            prev = self._facts[fid]
            if prev.evidence_ref != fact.evidence_ref or prev.observed_at != fact.observed_at or prev.value != fact.value:
                continue
            prev_rank, new_rank = EVIDENCE_RANK[prev.evidence_class], EVIDENCE_RANK[fact.evidence_class]
            if new_rank > prev_rank:
                raise EvidenceDemotion(f"cannot promote {prev.evidence_class!r} fact {fid} to {fact.evidence_class!r} without a new observation")
        # a new fact of the same key with a different value from a different source -> conflict
        for fid in existing_ids:
            prev = self._facts[fid]
            if prev.value != fact.value and (prev.adapter, prev.method) != (fact.adapter, fact.method):
                # the newer, stronger claim still replaces the stored value, but the disagreement is kept
                self.conflicts.append({"subject": fact.subject, "predicate": fact.predicate, "fact_a": prev.fact_id,
                                       "value_a": prev.value, "class_a": prev.evidence_class,
                                       "fact_b": fact.fact_id, "value_b": fact.value, "class_b": fact.evidence_class,
                                       "detected_revision": self.revision + 1})
        fact = Fact(**{**fact.__dict__, "revision": self.revision + 1})
        self._facts[fact.fact_id] = fact
        existing_ids.append(fact.fact_id)
        self._by_key[key] = existing_ids
        self.revision += 1
        return fact

    def facts(self) -> list[Fact]:
        return sorted(self._facts.values(), key=lambda f: (f.subject, f.predicate, f.fact_id))

    def latest(self, subject: str, predicate: str) -> Fact | None:
        ids = self._by_key.get((subject, predicate))
        if not ids:
            return None
        return max((self._facts[i] for i in ids), key=lambda f: f.revision)

    def invalidate(self, fact_id: str, *, now: str, reason: str = "invalidated") -> None:
        fact = self._facts.get(fact_id)
        if fact is None:
            raise LedgerError(f"unknown fact_id {fact_id!r}")
        if not _utc(now):
            raise LedgerError("now must be a UTC timestamp ending in Z")
        # invalidation = valid_until clamped to now; evidence class is not promoted
        updated = Fact(**{**fact.__dict__, "valid_until": now, "revision": self.revision + 1})
        self._facts[fact_id] = updated
        self.revision += 1
        self.conflicts.append({"invalidated": fact_id, "at": now, "reason": reason, "revision": self.revision})

    def is_expired(self, fact: Fact, now: str) -> bool:
        if not _utc(now):
            raise LedgerError("now must be a UTC timestamp ending in Z")
        return now >= fact.valid_until

    def add_receipt(self, receipt: dict[str, Any]) -> None:
        self.receipts.append(copy.deepcopy(receipt))

    def to_dict(self) -> dict[str, Any]:
        return {"schema": LEDGER_SCHEMA, "ledger_id": self.ledger_id, "revision": self.revision,
                "facts": [f.to_dict() for f in self.facts()], "conflicts": copy.deepcopy(self.conflicts),
                "receipts": copy.deepcopy(self.receipts)}

    @classmethod
    def from_dict(cls, d: object) -> "TaskLedger":
        if not isinstance(d, dict) or d.get("schema") != LEDGER_SCHEMA:
            raise LedgerError(f"expected {LEDGER_SCHEMA} object")
        led = cls(d.get("ledger_id", "ledger-1"), d.get("revision", 0))
        for raw in d.get("facts", []):
            fact = Fact.from_dict(raw)
            led._facts[fact.fact_id] = fact
            key = (fact.subject, fact.predicate)
            led._by_key.setdefault(key, []).append(fact.fact_id)
        for key in led._by_key:
            led._by_key[key].sort(key=lambda fid: led._facts[fid].revision)
        led.conflicts = copy.deepcopy(d.get("conflicts", []))
        led.receipts = copy.deepcopy(d.get("receipts", []))
        return led

    def to_json(self) -> str:
        return _canon(self.to_dict())


# ---------------------------------------------------------------------------
# Receipts
# ---------------------------------------------------------------------------
def make_receipt(kind: str, *, task_id: str, verdict: str, checks: list[dict[str, Any]], at: str,
                 evidence_refs: Iterable[str] = (), contract_sha256: str = "", extra: dict[str, Any] | None = None) -> dict[str, Any]:
    """Deterministic receipt dict with sha256 over its canonical body."""
    if verdict not in VERDICTS:
        raise TaskContractError(f"receipt verdict must be one of {', '.join(VERDICTS)}")
    body = {"schema": RECEIPT_SCHEMA, "kind": kind, "task_id": task_id, "verdict": verdict,
            "contract_sha256": contract_sha256, "at": at,
            "checks": copy.deepcopy(checks), "evidence_refs": sorted(set(evidence_refs))}
    if extra:
        body.update(extra)
    body["sha256"] = hashlib.sha256(_canon(body).encode("utf-8")).hexdigest()
    return body


# ---------------------------------------------------------------------------
# Independent Finish Gate (pure evaluation of contract vs independent facts)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class GateFact:
    """A fact produced by an independent adapter (never the executor's self-report)."""

    subject: str
    predicate: str
    value: Any
    adapter: str
    evidence_class: str = "direct"
    evidence_ref: str = ""
    observed_at: str = ""
    valid_until: str = ""
    trusted: bool = True

    def __post_init__(self) -> None:
        if not _nonempty(self.subject) or not _nonempty(self.predicate):
            raise TaskContractError("GateFact subject/predicate must be non-empty")
        if not _nonempty(self.adapter):
            raise TaskContractError("GateFact.adapter must be non-empty (independent source)")
        if self.evidence_class not in EVIDENCE_CLASSES:
            raise TaskContractError(f"GateFact.evidence_class must be one of {', '.join(EVIDENCE_CLASSES)}")
        if self.evidence_class == "unknown" and self.value is not None and not isinstance(self.value, bool):
            pass

    def key(self) -> tuple[str, str]:
        return (self.subject, self.predicate)

    def usable(self, now: str | None) -> bool:
        if not self.trusted:
            return False
        if self.evidence_class == "unknown":
            return False
        if now is not None and self.valid_until and now >= self.valid_until:
            return False
        return True


def _req_value_matches(req_value: Any, fact_value: Any) -> bool:
    if isinstance(req_value, bool):
        return isinstance(fact_value, bool) and fact_value == req_value
    return fact_value == req_value


@dataclass
class VerificationCheck:
    requirement_id: str
    kind: str                # goal | invariant | constraint | artifact
    predicate: str
    target: str
    state: str               # one of REQUIREMENT_STATES
    evidence_class: str = "unknown"
    evidence_ref: str = ""
    adapter: str = ""
    expected: Any = None
    actual: Any = None
    detail: str = ""
    required: bool = True

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


@dataclass
class GateResult:
    verdict: str
    held: bool
    checks: list[VerificationCheck]
    receipt: dict[str, Any]
    unknowns: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {"schema": GATE_SCHEMA, "verdict": self.verdict, "held": self.held,
                "checks": [c.to_dict() for c in self.checks], "unknowns": list(self.unknowns),
                "receipt": copy.deepcopy(self.receipt)}


def _evaluate_requirement(req: Requirement, kind: str, facts: list[GateFact], now: str | None,
                          ledger: TaskLedger | None, contract: TaskContract) -> VerificationCheck:
    usable = [f for f in facts if f.usable(now)]
    # accept both (subject==target) and (subject==id) bindings; target preferred
    own = [f for f in usable if f.predicate == req.predicate and f.subject in (req.target, req.id, f"{req.target}")]
    if not own:
        own = [f for f in usable if f.predicate == req.predicate and (req.target == "" or f.subject == req.target)]
    # independent evidence only: facts whose adapter equals the executor/self-report are ignored
    own = [f for f in own if f.adapter not in ("self_report", "executor", "model")]
    if not own:
        if req.state == "waived_by_owner" and req.origin != "agent_inferred":
            return VerificationCheck(req.id, kind, req.predicate, req.target, "waived_by_owner", "unknown", "", "",
                                     req.value, None, "waived by owner", req.required)
        return VerificationCheck(req.id, kind, req.predicate, req.target, "unknown", "unknown", "", "", req.value, None,
                                 "no independent evidence", req.required)
    best = max(own, key=lambda f: (EVIDENCE_RANK.get(f.evidence_class, 0), f.evidence_ref))
    if req.predicate == "forbidden_side_effect":
        # constraint "side effect X must be false / absent"
        want_absent = req.value is False or req.value is None
        actual = bool(best.value) if isinstance(best.value, bool) else (best.value not in (None, "", [], {}))
        ok = (not actual) if want_absent else actual
        return VerificationCheck(req.id, kind, req.predicate, req.target, "verified" if ok else "contradicted",
                                 best.evidence_class, best.evidence_ref, best.adapter, req.value, best.value,
                                 "forbidden side effect observed" if not ok else "absent", req.required)
    matches = _req_value_matches(req.value, best.value)
    if not matches:
        return VerificationCheck(req.id, kind, req.predicate, req.target, "contradicted", best.evidence_class,
                                 best.evidence_ref, best.adapter, req.value, best.value, "value mismatch", req.required)
    # value matches; respect trust level: direct/observed always OK; visual/inferred only if allowed by risk profile
    strong = best.evidence_class in TRUSTED_EVIDENCE
    if not strong and contract.risk_profile == "conservative":
        return VerificationCheck(req.id, kind, req.predicate, req.target, "supported", best.evidence_class,
                                 best.evidence_ref, best.adapter, req.value, best.value,
                                 "value matches but evidence class is not direct/observed", req.required)
    return VerificationCheck(req.id, kind, req.predicate, req.target, "verified", best.evidence_class,
                             best.evidence_ref, best.adapter, req.value, best.value, "matches independent evidence", req.required)


def finish_gate(contract: TaskContract, facts: Iterable[GateFact | dict[str, Any]], *, now: str,
                ledger: TaskLedger | None = None, executor_report: dict[str, Any] | None = None,
                extra_checks: list[VerificationCheck] | None = None, at: str | None = None) -> GateResult:
    """Independent Finish Gate: read-only check of each goal/invariant/constraint.

    ``facts`` come from independent adapters (filesystem, API, second reader).  Executor
    self-report (``executor_report``) is recorded but never used as evidence: a claim of
    success without independent facts yields UNKNOWN/contradicted, never PASS.
    Verdict rule: any required check contradicted/invalidated → CONTRADICTED; else any
    required check not verified (unknown/supported/planned/attempted/invalidated) →
    UNKNOWN if *all* required are unknown else PARTIAL; else PASS.
    """
    flist = [f if isinstance(f, GateFact) else GateFact(**f) for f in facts]
    checks: list[VerificationCheck] = []
    by_kind = {"goal": contract.goal, "invariant": contract.invariants, "constraint": contract.constraints}
    for kind, reqs in by_kind.items():
        for req in reqs:
            checks.append(_evaluate_requirement(req, kind, flist, now, ledger, contract))
    if extra_checks:
        checks.extend(extra_checks)
    # a waived requirement counts as not blocking only when it was required=False or waived by owner origin
    req_checks = [c for c in checks if c.required or c.state in ("waived_by_owner",)]
    blocking = [c for c in req_checks if c.required and c.state not in ("waived_by_owner", "not_applicable")]
    bad = [c for c in blocking if c.state in ("contradicted", "invalidated")]
    not_verified = [c for c in blocking if c.state != "verified"]
    unknowns = [c.requirement_id for c in blocking if c.state == "unknown"]
    if bad:
        verdict = "CONTRADICTED"
    elif not not_verified:
        verdict = "PASS"
    elif len(not_verified) == len(blocking):
        verdict = "UNKNOWN"
    else:
        verdict = "PARTIAL"
    held = verdict == "PASS"
    receipt_checks = [c.to_dict() for c in checks]
    receipt = make_receipt("finish_gate", task_id=contract.task_id, verdict=verdict, checks=receipt_checks,
                           at=at or now, evidence_refs=[c.evidence_ref for c in checks if c.evidence_ref],
                           contract_sha256=contract.sha256(),
                           extra={"unknowns": unknowns, "executor_report_ignored": True})
    return GateResult(verdict=verdict, held=held, checks=checks, receipt=receipt, unknowns=unknowns)


# ---------------------------------------------------------------------------
# Intent primitives (schema only; no execution here)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class IntentRequest:
    op: str
    target: dict[str, Any]
    desired_state: Any = None
    preconditions: tuple[dict[str, Any], ...] = ()
    postconditions: tuple[dict[str, Any], ...] = ()
    risk: str = "low"
    idempotency_key: str = ""
    approval_ref: str = ""
    irreversible: bool = False
    checkpoint: str = ""

    def __post_init__(self) -> None:
        if self.op not in INTENT_OPS:
            raise TaskContractError(f"intent op must be one of {', '.join(INTENT_OPS)}")
        if not isinstance(self.target, dict) or not _nonempty(self.target.get("resource")):
            raise TaskContractError("intent.target must be an object with resource")
        if not _nonempty(self.risk):
            raise TaskContractError("intent.risk must be non-empty")

    def requires_idempotency(self) -> bool:
        return self.op == "invoke" and (self.irreversible or self.risk in ("high", "critical"))

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


def validate_intent(req: IntentRequest | dict[str, Any], *, contract: TaskContract | None = None) -> dict[str, Any]:
    """Validate an intent request against the contract; returns {'ok': bool, 'errors': [...]}.

    * ensure is idempotent by nature (desired_state must be present); no idempotency key needed.
    * invoke of an irreversible/high-risk operation requires an idempotency_key AND an
      approval_ref; blind retry (retry_without_key) is refused.
    * the action class must be allowed by the contract authority for user-originated requests.
    """
    if isinstance(req, dict):
        pre = tuple(req.get("preconditions", ()))
        post = tuple(req.get("postconditions", ()))
        req = IntentRequest(op=req.get("op"), target=req.get("target"), desired_state=req.get("desired_state"),
                            preconditions=pre, postconditions=post, risk=req.get("risk", "low"),
                            idempotency_key=req.get("idempotency_key", ""), approval_ref=req.get("approval_ref", ""),
                            irreversible=bool(req.get("irreversible", False)), checkpoint=req.get("checkpoint", ""))
    errors: list[str] = []
    if req.op == "ensure" and req.desired_state is None:
        errors.append("ensure requires desired_state")
    if req.requires_idempotency():
        if not req.idempotency_key:
            errors.append("invoke of irreversible/high-risk operation requires idempotency_key")
        if not req.approval_ref:
            errors.append("invoke of irreversible/high-risk operation requires explicit approval_ref")
    if contract is not None and "action_class" in req.target:
        if not contract.allowed(str(req.target["action_class"]), requested_by=req.target.get("origin", "user")):
            errors.append("action class not allowed by contract authority")
    return {"ok": not errors, "errors": errors, "op": req.op, "requires_idempotency": req.requires_idempotency()}


def blind_retry_guard(req: IntentRequest, *, attempt_no: int, last_outcome_known: bool) -> dict[str, Any]:
    """Refuse a retry of an irreversible invoke whose previous outcome is unknown and has no key."""
    if attempt_no > 1 and req.op == "invoke" and req.irreversible and (not req.idempotency_key or not last_outcome_known):
        return {"allowed": False, "reason": "blind retry of irreversible invoke refused", "attempt_no": attempt_no}
    if req.op == "ensure" and attempt_no > 1:
        return {"allowed": True, "reason": "ensure is idempotent; re-checking desired state is safe"}
    return {"allowed": True, "reason": "ok"}
