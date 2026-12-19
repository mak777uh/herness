"""T-417 (wide-audit v2 §12.3/12.12): minimal typed durable submission packet
and cancellation contract.

This module defines and validates the durable JSON representations only; wiring
workers/verifiers/integrators and cancellation transitions into TaskBoard/task_loop
is intentionally left to T-421/T-424/T-419.  No network/keys/powers are added.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .task_protocol import TaskProtocolError, _text, _utc_seconds

SUBMISSION_PACKET_SCHEMA = "herness.submission-packet.v1"
CANCELLATION_SCHEMA = "herness.cancellation.v1"
SAFE_NEXT_TRANSITIONS = (
    "submitted", "needs_context", "waiting_owner", "blocked", "failed",
    "needs_revision", "cancelled",
)
PROOF_STATES = ("unverified", "verified", "unknown", "not_run")
CANCEL_ROLES = ("owner", "lead")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")


def _object_list(value: object, where: str) -> list[dict]:
    if not isinstance(value, list):
        raise TaskProtocolError(f"{where}: ожидался список объектов")
    if not all(isinstance(item, dict) for item in value):
        raise TaskProtocolError(f"{where}: элементы должны быть объектами")
    return value


def _sha64(value: object, where: str) -> str:
    if not isinstance(value, str) or not HEX64.fullmatch(value):
        raise TaskProtocolError(f"{where}: ожидался sha256 hex64")
    return value


def _int(value: object, where: str, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise TaskProtocolError(f"{where}: ожидалось целое >= {minimum}")
    return value


@dataclass(frozen=True)
class SubmissionPacket:
    """Durable typed worker → host result packet (v1 contract)."""

    schema: str
    task_id: str
    attempt: int
    parent_intent: str
    idempotency_key: str
    intent_revision: int
    goal_revision: int
    context_revision: int
    base_head: str
    base_dirty: bool
    principal: str
    grant_ref: str
    deliverable_digests: tuple[dict, ...]
    executed_commands: tuple[dict, ...]
    journal: dict
    proof_state: str
    limitations: str
    not_claimed: tuple[str, ...]
    questions: tuple[str, ...]
    requested_next_transition: str

    def validate(self) -> None:
        if self.schema != SUBMISSION_PACKET_SCHEMA:
            raise TaskProtocolError(f"packet.schema: ожидался {SUBMISSION_PACKET_SCHEMA}")
        _text(self.task_id, "packet.task_id")
        _int(self.attempt, "packet.attempt", 1)
        for field_name in ("parent_intent", "idempotency_key", "base_head", "principal",
                           "grant_ref", "limitations"):
            _text(getattr(self, field_name), f"packet.{field_name}")
        for field_name in ("intent_revision", "goal_revision", "context_revision"):
            _int(getattr(self, field_name), f"packet.{field_name}", 0)
        if not isinstance(self.base_dirty, bool):
            raise TaskProtocolError("packet.base_dirty: ожидался bool")
        if self.proof_state not in PROOF_STATES:
            raise TaskProtocolError(f"packet.proof_state: ожидалось одно из {PROOF_STATES}")
        if self.requested_next_transition not in SAFE_NEXT_TRANSITIONS:
            raise TaskProtocolError(
                f"packet.requested_next_transition: ожидалось одно из {SAFE_NEXT_TRANSITIONS}"
            )
        if not isinstance(self.deliverable_digests, tuple):
            raise TaskProtocolError("packet.deliverable_digests: ожидался tuple")
        for index, item in enumerate(self.deliverable_digests):
            if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
                raise TaskProtocolError(
                    f"packet.deliverable_digests[{index}]: ожидалось {{path,sha256}}"
                )
            _text(item.get("path"), f"packet.deliverable_digests[{index}].path")
            _sha64(item.get("sha256"), f"packet.deliverable_digests[{index}].sha256")
        if not isinstance(self.executed_commands, tuple):
            raise TaskProtocolError("packet.executed_commands: ожидался tuple")
        for index, item in enumerate(self.executed_commands):
            if not isinstance(item, dict) or not {"ref", "rc", "count"}.issubset(item):
                raise TaskProtocolError(
                    f"packet.executed_commands[{index}]: нужны ref, rc, count"
                )
            _text(item.get("ref"), f"packet.executed_commands[{index}].ref")
            rc = item.get("rc")
            if isinstance(rc, bool) or not isinstance(rc, int):
                raise TaskProtocolError(f"packet.executed_commands[{index}].rc: ожидалось целое")
            _int(item.get("count"), f"packet.executed_commands[{index}].count", 0)
        if not isinstance(self.journal, dict) or set(self.journal) != {"path", "sha256", "head"}:
            raise TaskProtocolError("packet.journal: ожидалось {path,sha256,head}")
        _text(self.journal.get("path"), "packet.journal.path")
        _sha64(self.journal.get("sha256"), "packet.journal.sha256")
        _text(self.journal.get("head"), "packet.journal.head")
        if not isinstance(self.not_claimed, tuple):
            raise TaskProtocolError("packet.not_claimed: ожидался tuple")
        if not isinstance(self.questions, tuple):
            raise TaskProtocolError("packet.questions: ожидался tuple")
        for field_name, values in (("not_claimed", self.not_claimed),
                                   ("questions", self.questions)):
            for index, item in enumerate(values):
                _text(item, f"packet.{field_name}[{index}]")

    def as_dict(self) -> dict:
        return {
            "schema": self.schema, "task_id": self.task_id, "attempt": self.attempt,
            "parent_intent": self.parent_intent, "idempotency_key": self.idempotency_key,
            "intent_revision": self.intent_revision,
            "goal_revision": self.goal_revision,
            "context_revision": self.context_revision,
            "base_head": self.base_head, "base_dirty": self.base_dirty,
            "principal": self.principal, "grant_ref": self.grant_ref,
            "deliverable_digests": [dict(x) for x in self.deliverable_digests],
            "executed_commands": [dict(x) for x in self.executed_commands],
            "journal": dict(self.journal), "proof_state": self.proof_state,
            "limitations": self.limitations,
            "not_claimed": list(self.not_claimed), "questions": list(self.questions),
            "requested_next_transition": self.requested_next_transition,
        }

    @classmethod
    def from_dict(cls, data: object) -> "SubmissionPacket":
        if not isinstance(data, dict):
            raise TaskProtocolError("packet: ожидался объект")
        required = {
            "schema", "task_id", "attempt", "parent_intent", "idempotency_key",
            "intent_revision", "goal_revision", "context_revision", "base_head",
            "base_dirty", "principal", "grant_ref", "deliverable_digests",
            "executed_commands", "journal", "proof_state", "limitations",
            "not_claimed", "questions", "requested_next_transition",
        }
        if set(data) != required:
            raise TaskProtocolError(
                f"packet: поля должны быть ровно {sorted(required)}; получено {sorted(data)}"
            )
        digests = _object_list(data["deliverable_digests"], "packet.deliverable_digests")
        commands = _object_list(data["executed_commands"], "packet.executed_commands")
        for key in ("not_claimed", "questions"):
            if not isinstance(data[key], list):
                raise TaskProtocolError(f"packet.{key}: ожидался список")
        for field_name in ("parent_intent", "idempotency_key", "base_head", "principal",
                           "grant_ref", "limitations", "proof_state",
                           "requested_next_transition", "task_id"):
            if not isinstance(data[field_name], str):
                raise TaskProtocolError(f"packet.{field_name}: ожидалась строка")
        if not isinstance(data["base_dirty"], bool):
            raise TaskProtocolError("packet.base_dirty: ожидался bool")
        if not isinstance(data["journal"], dict):
            raise TaskProtocolError("packet.journal: ожидался объект")
        packet = cls(
            schema=str(data["schema"]),
            task_id=data["task_id"],
            attempt=data["attempt"],
            parent_intent=data["parent_intent"],
            idempotency_key=data["idempotency_key"],
            intent_revision=data["intent_revision"],
            goal_revision=data["goal_revision"],
            context_revision=data["context_revision"],
            base_head=data["base_head"],
            base_dirty=data["base_dirty"],
            principal=data["principal"],
            grant_ref=data["grant_ref"],
            deliverable_digests=tuple(dict(x) for x in digests),
            executed_commands=tuple(dict(x) for x in commands),
            journal=dict(data["journal"]),
            proof_state=data["proof_state"],
            limitations=data["limitations"],
            not_claimed=tuple(data["not_claimed"]),
            questions=tuple(data["questions"]),
            requested_next_transition=data["requested_next_transition"],
        )
        packet.validate()
        return packet


@dataclass(frozen=True)
class Cancellation:
    """Typed cancellation operation (concept v1; state transition wiring is T-421)."""

    schema: str
    operation_id: str
    task_id: str
    actor: str
    actor_role: str
    intent_revision: int
    reason: str
    requested_at: str

    def validate(self) -> None:
        if self.schema != CANCELLATION_SCHEMA:
            raise TaskProtocolError(f"cancellation.schema: ожидался {CANCELLATION_SCHEMA}")
        for field_name in ("operation_id", "task_id", "actor", "reason"):
            _text(getattr(self, field_name), f"cancellation.{field_name}")
        if self.actor_role not in CANCEL_ROLES:
            raise TaskProtocolError(f"cancellation.actor_role: ожидалось одно из {CANCEL_ROLES}")
        _int(self.intent_revision, "cancellation.intent_revision", 0)
        _utc_seconds(self.requested_at, "cancellation.requested_at")

    def as_dict(self) -> dict:
        return {
            "schema": self.schema, "operation_id": self.operation_id,
            "task_id": self.task_id, "actor": self.actor,
            "actor_role": self.actor_role, "intent_revision": self.intent_revision,
            "reason": self.reason, "requested_at": self.requested_at,
        }

    @classmethod
    def from_dict(cls, data: object) -> "Cancellation":
        if not isinstance(data, dict):
            raise TaskProtocolError("cancellation: ожидался объект")
        required = {
            "schema", "operation_id", "task_id", "actor", "actor_role",
            "intent_revision", "reason", "requested_at",
        }
        if set(data) != required:
            raise TaskProtocolError(
                f"cancellation: поля должны быть ровно {sorted(required)}; получено {sorted(data)}"
            )
        for field_name in ("schema", "operation_id", "task_id", "actor", "actor_role",
                           "reason", "requested_at"):
            if not isinstance(data[field_name], str):
                raise TaskProtocolError(f"cancellation.{field_name}: ожидалась строка")
        cancellation = cls(**{key: data[key] for key in required})
        cancellation.validate()
        return cancellation

    def stales_passport(self, passport_intent_revision: int) -> bool:
        """An intent revision at or before this cancellation cannot be issued again."""
        _int(passport_intent_revision, "passport_intent_revision", 0)
        return passport_intent_revision <= self.intent_revision
