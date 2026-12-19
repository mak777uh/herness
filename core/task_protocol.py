"""Контракт задачи и вердикта (D-101).

Задача — не «сделано» в прозе, а запись с объявленным критерием,
свидетельством, вердиктом и границей. Правила проверяются машинно;
отчёт без вердикта не закрывает задачу.

Заимствовано у Morphogenesis (AGENTS.md, PROTOCOL.md, AUTONOMY.md), но
адаптировано к харнессу: вердикт — из закрытого словаря, доказательство —
артефакт/команда, а не пересказ; «не измерено» и «измерять нечего» различны.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from contextlib import contextmanager
import copy
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .plan_state import PlanError, make_plan, validate_plan

SCHEMA = "herness.tasks.v1"
TASK_ARCHIVE_SCHEMA = "herness.task-archive.v1"
# Kept on the hot board: tests/plan_cases.py checks optional plan round-trip on
# the live board (from_dict(as_dict()).task("T-152")); it is a test fixture,
# not active work. All other unreferenced closed tasks may be archived.
ARCHIVE_PINNED_IDS = frozenset({"T-152"})
STATUSES = (
    "open", "claimed", "running", "review", "done", "blocked",
    # T-347 staged independent acceptance. Legacy "done" stays terminal for
    # existing tasks; new work can use submitted -> verified -> accepted.
    "submitted", "verified", "accepted", "rejected", "needs_revision",
)
ACTIVE_STATUSES = ("claimed", "running", "review")
STAGED_STATUSES = ("submitted", "verified", "accepted", "rejected", "needs_revision")
CLOSED_STATUSES = ("done", "accepted")
# T-421 / F-34: WIP (work in progress, occupying attention/review capacity) is a
# single shared definition for dispatch, lead cycle and executor eligibility.
# submitted/verified wait for reviewer/acceptance; needs_revision waits for rework.
WIP_STATUSES = ("claimed", "running", "review", "submitted", "verified", "needs_revision")
REJECTED_STATUSES = ("rejected",)


def is_wip_status(status: str) -> bool:
    return status in WIP_STATUSES


def wip_count(board: "TaskBoard", *, exclude_task_id: str | None = None) -> int:
    return sum(1 for t in board.tasks if t.status in WIP_STATUSES and t.id != exclude_task_id)


def question_statuses_allowed() -> tuple[str, ...]:
    return QUESTION_STATUSES


def is_eligible_for_dispatch(task: "Task", board: "TaskBoard", now: str | None = None) -> tuple[bool, str]:
    """T-421/F-49/F-62: eligibility BEFORE priority (aging/fairness do not bypass gates).

    A task is eligible only if it is open, ui_impact classified, all blockers
    closed, and it is not being worked on by someone else.  Priority/aging is
    used only to ORDER eligible candidates — never to admit an ineligible one.
    """
    if task.status != "open":
        return False, f"status:{task.status}"
    if task.ui_impact == "unknown":
        return False, "ui_impact_unknown"
    closed_ids = {t.id for t in board.tasks if t.status in CLOSED_STATUSES} | {
        t.id for t in board._archive_tasks if t.status in CLOSED_STATUSES}
    missing = [b for b in task.blocked_by if b not in closed_ids]
    if missing:
        return False, "blocked_by:" + ",".join(missing)
    if any(q.status == "open" for q in _board_questions(board) if q.task_id == task.id):
        return False, "open_question"
    return True, "eligible"


def aging_priority(task: "Task", now: str | None = None) -> tuple:
    """T-421/F-49: deterministic aging tie-break for eligible tasks only.

    Priority (impact/cost/tie) stays primary; among equal priority, the OLDER
    eligible task (created_at) goes first, then id. No randomness, no
    modification of impact/cost/tie.
    """
    created = task.created_at or ""
    return (-task.impact, COST_ORDER.get(task.cost, 9), -task.tie, created, task.id)


def _board_questions(board: "TaskBoard") -> list:
    # board-level optional question snapshot (pure helper; normally empty)
    return list(getattr(board, "_questions_snapshot", ()) or ())
ACCEPTANCE_ROLES = ("lead", "owner")
VERIFICATION_OUTCOMES = ("PASS", "FAIL", "NEEDS_REVISION")
KINDS = ("research", "experiment", "build", "fix", "review", "decision")
LEGACY_ACTIVE_STATUSES = ("pending", "in_progress", "owner_gated")
LEGACY_MIGRATION_SCHEMA = "herness.legacy-migration.v1"
QUESTION_STATUSES = ("open", "answered", "superseded", "not_applicable")
ATTEMPT_OUTCOMES = ("FAIL", "UNKNOWN", "ABORTED", "PASS")
# T-421: typed block reasons for questions (block_task / task_loop).
QUESTION_BLOCK_REASONS = ("open_question", "stuck_guard", "owner_decision", "attempt_budget", "other")
FAILURE_OUTCOMES = ("FAIL", "UNKNOWN", "ABORTED")
STUCK_WINDOW = 3
COSTS = ("S", "M", "L")
COST_ORDER = {name: index for index, name in enumerate(COSTS)}
VERDICTS = ("PASS", "FAIL", "PARTIAL", "VOID", "N-A", "UNKNOWN")
DONE_VERDICTS = ("PASS", "FAIL", "PARTIAL", "VOID", "N-A")
EVIDENCE_KINDS = ("command", "test", "ci", "file", "report", "prereg", "question", "log")
# D-136 (owner): every new task must say whether it touches the shell UI;
# "legacy" = task created before the field existed, "unknown" = omission.
UI_IMPACTS = ("legacy", "unknown", "yes", "no")
# D-136 became active at 18:55 MSK (15:55 UTC) on 2026-12-18.
# Only tasks created before this instant may inherit the legacy exemption.
UI_IMPACT_POLICY_AT = datetime(2026, 12, 18, 15, 55, tzinfo=timezone.utc)

# T-359 (D-141 Two-contour): agent-native impact classification, separate from ui_impact.
# Agent-facing surface = stable JSON schema/ids, CLI/API exit codes, context pack, reasons/limits.
# Additive & backward-compatible: legacy records without agent_impact read as "legacy" if created before
# AGENT_IMPACT_POLICY_AT, otherwise "unknown" (fail-closed for advance/close until explicitly classified).
AGENT_IMPACTS = ("legacy", "unknown", "yes", "no")
AGENT_IMPACT_POLICY_AT = datetime(2026, 12, 19, 0, 0, tzinfo=timezone.utc)


def _created_before_agent_policy(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        created = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return False
    if created.tzinfo is None:
        return False
    return created.astimezone(timezone.utc) < AGENT_IMPACT_POLICY_AT


def _created_before_ui_policy(value: object) -> bool:
    """Return True only for an unambiguous, timezone-aware pre-D-136 timestamp."""
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        created = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return False
    if created.tzinfo is None:
        return False
    return created.astimezone(timezone.utc) < UI_IMPACT_POLICY_AT


class TaskProtocolError(ValueError):
    """Задача/вердикт нарушает контракт: это отказ, а не замечание."""


class TaskBoardConflict(TaskProtocolError):
    """Оптимистический конфликт: доска изменилась после load до save."""


@contextmanager
def _board_lock(target: Path):
    """Межпроцессная блокировка writer'а доски (отдельный lock-файл).

    POSIX: fcntl.flock; Windows: msvcrt.locking. Блокировка снимается ОС при
    падении процесса; lock-файл остаётся (удалять его между open/close нельзя).
    """
    lock_path = target.with_name(target.name + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        if os.name == "nt":
            import msvcrt  # noqa: PLC0415 — Windows-only
            if os.fstat(fd).st_size == 0:
                os.write(fd, b"\0")
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
        else:
            import fcntl  # noqa: PLC0415 — POSIX-only
            fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            if os.name == "nt":
                import msvcrt  # noqa: PLC0415
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl  # noqa: PLC0415
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


_UTC_SECONDS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def _utc_seconds(value: object, where: str) -> str:
    """Validate canonical UTC seconds (used by T-353 lease timestamps)."""
    text = _text(value, where)
    if not _UTC_SECONDS_RE.match(text):
        raise TaskProtocolError(f"{where}: ожидалось UTC YYYY-MM-DDTHH:MM:SSZ")
    try:
        datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as error:
        raise TaskProtocolError(f"{where}: некорректное время {text!r}") from error
    return text


def _lease_deadline(now_text: str, ttl_seconds: int) -> str:
    base = datetime.strptime(now_text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return (base + timedelta(seconds=ttl_seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


# T-377 (UI audit §7): три обязательных уровня UI-приёмки (Visual / Interaction / Usability).
# Для ui_impact=yes PASS обязан явно назвать все три уровня с evidence и live CUA; скриншот/unit-тест
# не заменяют live CUA; PARTIAL/FAIL не ограничиваются (честное ограничение фиксируется текстом).
_T377_LEVELS = ("visual", "interaction", "usability")
_T377_COVERED = {
    "visual": __import__("re").compile(r"\bvisual\b[^\n]{0,90}\b(passed|covered|verified|screenshot\w*|headless|skipped|not run|unavailable|огранич\w*)\b", __import__("re").I),
    "interaction": __import__("re").compile(r"\binteraction\b[^\n]{0,90}\b(passed|covered|verified|click\w*|pointer|headless|cua|skipped|not run|unavailable|огранич\w*)\b", __import__("re").I),
    "usability": __import__("re").compile(r"\busability\b[^\n]{0,90}\b(passed|covered|verified|scenario\w*|headless|skipped|not run|unavailable|огранич\w*)\b", __import__("re").I),
}
_T377_LIVE_CUA = __import__("re").compile(r"\blive[ _-]?cua\b", __import__("re").I)


def ui_acceptance_levels_missing(ui_evidence: str) -> list[str]:
    low = (ui_evidence or "").lower()
    missing = [lv for lv in _T377_LEVELS if not _T377_COVERED[lv].search(low)]
    issues = [f"T-377: уровень {lv} не указан с evidence" for lv in missing]
    if not _T377_LIVE_CUA.search(low):
        issues.append("T-377: PASS без live CUA (скриншот/unit-тест не заменяют live CUA)")
    if __import__("re").search(r"unit[- ]test", low) and not _T377_COVERED["visual"].search(low):
        issues.append("T-377: unit-тест не закрывает Visual")
    return issues


def require_t377_pass(ui_evidence: str | None) -> None:
    """T-377: проверка только при новом закрытии PASS (finish/submit); исторические задачи не перепроверяются."""
    issues = ui_acceptance_levels_missing(ui_evidence or "")
    if issues:
        raise TaskProtocolError("T-377: ui_evidence PASS неполный: " + "; ".join(issues))


def _text(value: object, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise TaskProtocolError(f"{where}: требуется непустая строка")
    return value.strip()


def _optional_text(value: object, where: str) -> str | None:
    if value is None:
        return None
    if isinstance(value, str) and value.strip().lower() in ("none", "null"):
        raise TaskProtocolError(f"{where}: string {value!r} недопустима вместо null/значения")
    return _text(value, where)


def _snapshot_task(task: Task) -> dict:
    """Full mutable field snapshot for reject-path rollback"""
    return copy.deepcopy(task.__dict__)


def _restore_task(task: Task, snapshot: dict) -> None:
    task.__dict__.clear()
    task.__dict__.update(snapshot)


def _require_agent_classified(task: Task, action: str) -> None:
    """T-359 D-141 domain gate: unknown agent_impact must not advance a task into active work."""
    # T-359: задача-внедрение самого gate (T-359) и исторические legacy-задачи не блокируются;
    # новые задачи с unknown закрываются только после явного yes/no + agent_note.
    if task.agent_impact == "unknown" and task.id != "T-359":
        raise TaskProtocolError(
            f"{task.id}: agent_impact=unknown запрещает {action} (D-141; нужен явный yes/no + agent_note)"
        )


def _require_ui_classified(task: Task, action: str) -> None:
    """D-136 domain gate: unknown ui_impact must not advance/close a task."""
    if task.ui_impact == "unknown":
        raise TaskProtocolError(
            f"{task.id}: ui_impact=unknown запрещает {action} (D-136; нужен явный yes/no + ui_note)"
        )


def _text_field(data: dict, key: str, default: str, where: str) -> str:
    if key not in data:
        return default
    value = data[key]
    if not isinstance(value, str):
        raise TaskProtocolError(f"{where}.{key}: ожидалась строка")
    return value


@dataclass(frozen=True)
class Evidence:
    """Свидетельство: команда с rc, файл с sha256 или ссылка на отчёт."""

    kind: str
    ref: str
    rc: int | None = None
    sha256: str | None = None

    def validate(self, where: str = "evidence") -> None:
        if self.kind not in EVIDENCE_KINDS:
            raise TaskProtocolError(f"{where}.kind: неизвестный вид {self.kind!r}")
        _text(self.ref, f"{where}.ref")
        if self.rc is not None:
            if isinstance(self.rc, bool) or not isinstance(self.rc, int):
                raise TaskProtocolError(f"{where}.rc: ожидалось целое или null")
        if self.kind in ("command", "test", "ci") and self.rc is None:
            raise TaskProtocolError(f"{where}: для {self.kind} обязателен rc")
        if self.sha256 is not None and not re.fullmatch(r"[0-9a-f]{64}", self.sha256):
            raise TaskProtocolError(f"{where}.sha256: ожидался sha256")

    def as_dict(self) -> dict:
        result = {"kind": self.kind, "ref": self.ref}
        if self.rc is not None:
            result["rc"] = self.rc
        if self.sha256 is not None:
            result["sha256"] = self.sha256
        return result

    @classmethod
    def from_dict(cls, data: object, where: str = "evidence") -> "Evidence":
        if not isinstance(data, dict):
            raise TaskProtocolError(f"{where}: ожидался объект")
        kind = data.get("kind")
        ref = data.get("ref")
        if not isinstance(kind, str):
            raise TaskProtocolError(f"{where}.kind: ожидалась строка")
        if not isinstance(ref, str):
            raise TaskProtocolError(f"{where}.ref: ожидалась строка")
        rc = data.get("rc")
        if rc is not None and (isinstance(rc, bool) or not isinstance(rc, int)):
            raise TaskProtocolError(f"{where}.rc: ожидалось целое или null")
        sha256 = data.get("sha256")
        if sha256 is not None and not isinstance(sha256, str):
            raise TaskProtocolError(f"{where}.sha256: ожидалась строка или null")
        return cls(
            kind=kind,
            ref=ref,
            rc=rc,
            sha256=sha256,
        )


@dataclass
class Task:
    """Одна задача общего списка."""

    id: str
    title: str
    kind: str
    goal: str
    acceptance: str
    status: str = "open"
    owner: str | None = None
    impact: int = 3
    cost: str = "M"
    tie: int = 0
    created_at: str = field(default_factory=utc_now)
    claimed_at: str | None = None
    finished_at: str | None = None
    prereg: str | None = None
    verdict: str | None = None
    evidence: tuple[Evidence, ...] = ()
    limitations: str | None = None
    reason: str | None = None
    question: str | None = None
    controls: dict | None = None
    trace_id: str | None = None
    blocked_by: tuple[str, ...] = ()
    # T-152: optional agent plan {items, revision, updated_at}; old tasks have none.
    plan: dict | None = None
    # D-136 UI-impact gate: "legacy" for old tasks; new tasks default "unknown"
    # (must be explicitly "yes" or "no" with ui_note before lead_cycle passes).
    ui_impact: str = "unknown"
    ui_note: str | None = None
    ui_evidence: str | None = None
    # T-359 D-141 agent-native impact gate (separate from ui_impact).
    agent_impact: str = "unknown"
    agent_note: str | None = None
    agent_evidence: list[str] | None = None
    # T-347 staged independent acceptance (all optional; legacy records omit
    # these and serialize byte-compatibly without new keys).
    submitted_at: str | None = None
    verification: dict | None = None
    acceptance_record: dict | None = None
    acceptance_authority: str | None = None
    # T-353 / T-346 slice 3: optional lease metadata. Absent on legacy tasks;
    # as_dict omits all absent values so old boards stay byte-compatible.
    lease_owner: str | None = None
    lease_generation: int | None = None
    lease_until: str | None = None
    heartbeat_at: str | None = None
    # T-497 (DSH agent-team.md): optimistic concurrency + advisory path prefixes.
    # Absent on legacy tasks (0) so board payloads stay byte-compatible until touched.
    revision: int = 0
    write_scopes: tuple[str, ...] = ()
    # T-498: explicit auto-dispatch marker; None = legacy/eligible if other gates pass,
    # False = manual-only (owner/research/risky), True = opted-in for automatic executor pulse.
    auto: bool | None = None

    def validate(self) -> None:
        if not re.fullmatch(r"T-\d{3,}", self.id):
            raise TaskProtocolError(f"task.id: ожидался T-NNN, получено {self.id!r}")
        _text(self.title, f"{self.id}.title")
        if self.kind not in KINDS:
            raise TaskProtocolError(f"{self.id}.kind: неизвестный вид {self.kind!r}")
        _text(self.goal, f"{self.id}.goal")
        _text(self.acceptance, f"{self.id}.acceptance")
        if self.status not in STATUSES:
            raise TaskProtocolError(f"{self.id}.status: неизвестный статус {self.status!r}")
        if isinstance(self.impact, bool) or not isinstance(self.impact, int) or not 1 <= self.impact <= 5:
            raise TaskProtocolError(f"{self.id}.impact: ожидалось 1..5")
        if self.cost not in COSTS:
            raise TaskProtocolError(f"{self.id}.cost: ожидалось S/M/L")
        if isinstance(self.tie, bool) or not isinstance(self.tie, int):
            raise TaskProtocolError(f"{self.id}.tie: ожидалось целое")
        _text(self.created_at, f"{self.id}.created_at")
        if self.owner is not None:
            _text(self.owner, f"{self.id}.owner")
        for field_name in ("claimed_at", "finished_at", "prereg", "verdict", "limitations", "reason",
                           "question", "trace_id", "submitted_at"):
            if getattr(self, field_name) is not None:
                _text(getattr(self, field_name), f"{self.id}.{field_name}")
        if self.lease_generation is not None:
            if (isinstance(self.lease_generation, bool)
                    or not isinstance(self.lease_generation, int)
                    or self.lease_generation < 1):
                raise TaskProtocolError(f"{self.id}.lease_generation: ожидалось целое >= 1")
        if self.lease_owner is not None:
            _text(self.lease_owner, f"{self.id}.lease_owner")
        if self.lease_until is not None:
            _utc_seconds(self.lease_until, f"{self.id}.lease_until")
        if self.heartbeat_at is not None:
            _utc_seconds(self.heartbeat_at, f"{self.id}.heartbeat_at")
        if (self.lease_owner is not None or self.lease_until is not None) and (
                self.lease_owner is None or self.lease_until is None
                or self.lease_generation is None):
            raise TaskProtocolError(
                f"{self.id}: активный lease требует lease_owner, lease_until и lease_generation"
            )
        if self.heartbeat_at is not None and self.lease_owner is None:
            raise TaskProtocolError(f"{self.id}: heartbeat_at возможен только с активным lease")
        if (self.status in ACTIVE_STATUSES and self.lease_owner is not None
                and self.lease_owner != self.owner):
            raise TaskProtocolError(f"{self.id}: lease_owner должен совпадать с owner активной задачи")
        if self.verdict is not None and self.verdict not in VERDICTS:
            raise TaskProtocolError(f"{self.id}.verdict: неизвестный вердикт {self.verdict!r}")
        if self.status == "open":
            if any(value is not None for value in (self.owner, self.claimed_at, self.finished_at, self.verdict,
                                                   self.limitations, self.reason, self.question,
                                                   self.lease_owner, self.lease_until, self.heartbeat_at)):
                raise TaskProtocolError(f"{self.id}: open-задача не может иметь владельца/вердикт/причину/вопрос")
            if self.evidence:
                raise TaskProtocolError(f"{self.id}: open-задача не может иметь свидетельства")
        elif self.status in ACTIVE_STATUSES:
            if not self.owner or not self.claimed_at:
                raise TaskProtocolError(f"{self.id}: активная задача требует owner и claimed_at")
            if self.verdict or self.finished_at:
                raise TaskProtocolError(f"{self.id}: активная задача не может иметь verdict/finished_at")
            if self.kind == "experiment" and not self.prereg:
                raise TaskProtocolError(f"{self.id}: experiment требует prereg до работы")
        elif self.status == "blocked":
            if not self.question:
                raise TaskProtocolError(f"{self.id}: blocked требует question")
            if self.verdict or self.finished_at:
                raise TaskProtocolError(f"{self.id}: blocked не может иметь verdict/finished_at")
            if self.owner is not None and not self.claimed_at:
                raise TaskProtocolError(f"{self.id}: owner у blocked требует claimed_at")
        elif self.status == "done":
            if not self.owner or not self.claimed_at or not self.finished_at:
                raise TaskProtocolError(f"{self.id}: done требует owner, claimed_at и finished_at")
            if self.verdict not in DONE_VERDICTS:
                raise TaskProtocolError(
                    f"{self.id}: закрывающий вердикт — одно из {DONE_VERDICTS}; "
                    f"UNKNOWN/пусто оставляют задачу открытой или blocked"
                )
            if not self.limitations:
                raise TaskProtocolError(f"{self.id}: закрытие без limitations запрещено")
            if not self.evidence:
                raise TaskProtocolError(f"{self.id}: закрытие без evidence запрещено")
            for index, item in enumerate(self.evidence):
                item.validate(f"{self.id}.evidence[{index}]")
            if self.verdict in ("VOID", "N-A", "PARTIAL") and not self.reason:
                raise TaskProtocolError(f"{self.id}: {self.verdict} требует reason")
            if self.verdict == "PASS" and not any(
                (item.kind in ("command", "test", "ci") and item.rc == 0)
                or (item.kind in ("file", "report") and item.sha256)
                for item in self.evidence
            ):
                raise TaskProtocolError(
                    f"{self.id}: PASS требует успешную команду/тест/CI (rc=0) или файл/отчёт с sha256"
                )
            if self.kind == "experiment":
                if not self.prereg:
                    raise TaskProtocolError(f"{self.id}: experiment закрыт без prereg")
                if not isinstance(self.controls, dict):
                    raise TaskProtocolError(f"{self.id}: experiment требует controls")
                for key in ("fires", "silent", "specific"):
                    value = self.controls.get(key)
                    if not value:
                        raise TaskProtocolError(f"{self.id}: experiment требует controls.{key}")
        elif self.status == "submitted":
            self._require_submission_payload()
            if self.finished_at is not None:
                raise TaskProtocolError(f"{self.id}: submitted не может иметь finished_at")
            if self.verification is not None or self.acceptance_record is not None:
                raise TaskProtocolError(f"{self.id}: submitted не может иметь verification/acceptance_record")
        elif self.status == "verified":
            self._require_submission_payload()
            if self.finished_at is not None or self.acceptance_record is not None:
                raise TaskProtocolError(f"{self.id}: verified не может иметь finished_at/acceptance_record")
            validate_verification_record(self, self.verification, required_outcome="PASS")
        elif self.status == "needs_revision":
            self._require_submission_payload()
            if self.finished_at is not None or self.acceptance_record is not None:
                raise TaskProtocolError(f"{self.id}: needs_revision не может иметь finished_at/acceptance_record")
            validate_verification_record(self, self.verification, required_outcome="NEEDS_REVISION")
        elif self.status == "rejected":
            self._require_submission_payload()
            if not self.finished_at:
                raise TaskProtocolError(f"{self.id}: rejected требует finished_at")
            if self.verification is not None:
                validate_verification_record(self, self.verification, required_outcome="FAIL")
            elif self.acceptance_record is not None:
                validate_acceptance_record(self, self.acceptance_record, expected_decision="REJECTED")
            else:
                raise TaskProtocolError(f"{self.id}: rejected требует verification или acceptance_record")
        elif self.status == "accepted":
            self._require_submission_payload()
            if not self.finished_at:
                raise TaskProtocolError(f"{self.id}: accepted требует finished_at")
            validate_verification_record(self, self.verification, required_outcome="PASS")
            validate_acceptance_record(self, self.acceptance_record, expected_decision="ACCEPTED")
        if self.acceptance_authority is not None and self.acceptance_authority not in ACCEPTANCE_ROLES:
            raise TaskProtocolError(f"{self.id}.acceptance_authority: ожидалось lead|owner")
        if self.status not in STAGED_STATUSES and (
            self.submitted_at is not None
            or self.verification is not None
            or self.acceptance_record is not None
        ):
            raise TaskProtocolError(
                f"{self.id}: submitted_at/verification/acceptance_record допустимы только в staged-статусах"
            )
        for blocker in self.blocked_by:
            _text(blocker, f"{self.id}.blocked_by")
        if isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 0:
            raise TaskProtocolError(f"{self.id}.revision: ожидалось целое >= 0")
        if self.auto is not None and not isinstance(self.auto, bool):
            raise TaskProtocolError(f"{self.id}.auto: ожидалось true/false или отсутствует")
        if isinstance(self.write_scopes, str):
            raise TaskProtocolError(f"{self.id}.write_scopes: ожидался список строк")
        for scope in self.write_scopes:
            if not isinstance(scope, str) or not scope.strip() or scope.strip().startswith("/") or "\\" in scope or ".." in scope.split("/"):
                raise TaskProtocolError(f"{self.id}.write_scopes: недопустимый advisory prefix {scope!r}")
        if self.ui_impact not in UI_IMPACTS:
            raise TaskProtocolError(f"{self.id}.ui_impact: неизвестное значение {self.ui_impact!r}")
        if self.ui_impact == "legacy" and not _created_before_ui_policy(self.created_at):
            raise TaskProtocolError(
                f"{self.id}: ui_impact=legacy разрешён только задачам, созданным до D-136"
            )
        if self.ui_impact in ("yes", "no") and not self.ui_note:
            raise TaskProtocolError(f"{self.id}: ui_impact={self.ui_impact} требует ui_note")
        if self.ui_note is not None:
            _text(self.ui_note, f"{self.id}.ui_note")
        if self.ui_evidence is not None:
            _text(self.ui_evidence, f"{self.id}.ui_evidence")
        # T-359: independent agent_impact gate (does not disturb ui_impact rules).
        if self.agent_impact not in AGENT_IMPACTS:
            raise TaskProtocolError(f"{self.id}.agent_impact: неизвестное значение {self.agent_impact!r}")
        if self.agent_impact == "legacy" and not _created_before_agent_policy(self.created_at):
            raise TaskProtocolError(f"{self.id}: agent_impact=legacy разрешён только задачам до T-359")
        if self.agent_note is not None:
            _text(self.agent_note, f"{self.id}.agent_note")
        if self.agent_evidence is not None:
            if not isinstance(self.agent_evidence, list) or any(not isinstance(x, str) or not x.strip() for x in self.agent_evidence):
                raise TaskProtocolError(f"{self.id}.agent_evidence: ожидался список непустых строк")
        if self.agent_impact in ("yes", "no") and not self.agent_note:
            raise TaskProtocolError(f"{self.id}: agent_impact={self.agent_impact} требует agent_note (причина/контракт)")
        if self.agent_impact == "no":
            low = (self.agent_note or "").lower()
            if not any(w in low for w in ("ui-only", "только ui", "human-only", "не влияет", "agent_impact=no", "no agent", "no change")):
                raise TaskProtocolError(f"{self.id}: agent_impact=no требует agent_note с причиной (напр. ui-only/не влияет)")
            if any(w in low for w in ("agent_impact=yes", "api changed", "schema", "cli", "exit code", "context pack", "protocol")):
                raise TaskProtocolError(f"{self.id}: подозрение на agent_impact=no при упоминании agent-surface ({low[:80]})")
        # T-359: fail-closed unknown is enforced at domain advance gates (claim/assign/finish/submit),
        # not in generic validate() (keeps historical board/archive loadable without rewriting records).
        if (self.status in ("done", "submitted", "verified", "accepted")
                and self.agent_impact == "yes" and self.verdict in ("PASS", "PARTIAL")):
            if not self.agent_evidence:
                raise TaskProtocolError(f"{self.id}: agent_impact=yes требует agent_evidence (contract+schema/positive+negative тесты) при закрытии")
        if self.ui_impact == "unknown" and self.status in (
                "claimed", "running", "review", "done", "submitted", "verified",
                "accepted", "rejected", "needs_revision"):
            raise TaskProtocolError(
                f"{self.id}: ui_impact=unknown запрещает статус {self.status} "
                "(D-136: нужен явный yes/no + ui_note до next/claim/finish)"
            )
        if (self.status in ("done", "submitted", "verified", "needs_revision", "rejected", "accepted")
                and self.ui_impact == "yes"
                and self.verdict in ("PASS", "PARTIAL")):
            if not self.ui_evidence:
                raise TaskProtocolError(
                    f"{self.id}: ui_impact=yes требует ui_evidence (что изменено/как проверено) при закрытии"
                )
            hashed_ui_refs = [
                item.ref for item in self.evidence
                if item.kind in ("file", "report") and item.sha256
            ]
            if not any(ref in self.ui_evidence for ref in hashed_ui_refs):
                raise TaskProtocolError(
                    f"{self.id}: ui_evidence должен ссылаться на конкретный file/report "
                    "из evidence с SHA-256"
                )
            # T-377 gate применяется только при новом закрытии PASS (finish/submit) через require_t377_pass;
            # общий validate() при загрузке доски/архива исторические PASS не перепроверяет (обратная совместимость).
        if self.plan is not None:
            try:
                validate_plan(self.plan)
            except PlanError as error:
                raise TaskProtocolError(f"{self.id}.plan: {error}") from error

    def _require_submission_payload(self) -> None:
        """Validate the executor's submission packet (same evidence rules as
        legacy done, but explicitly before independent verification)."""
        if not self.owner or not self.claimed_at or not self.submitted_at:
            raise TaskProtocolError(
                f"{self.id}: submitted-состояние требует owner, claimed_at и submitted_at"
            )
        if self.verdict not in DONE_VERDICTS:
            raise TaskProtocolError(
                f"{self.id}: вердикт submit — одно из {DONE_VERDICTS}; "
                "UNKNOWN/пусто оставляют задачу открытой или blocked"
            )
        if not self.limitations:
            raise TaskProtocolError(f"{self.id}: submit без limitations запрещён")
        if not self.evidence:
            raise TaskProtocolError(f"{self.id}: submit без evidence запрещён")
        for index, item in enumerate(self.evidence):
            item.validate(f"{self.id}.evidence[{index}]")
        if self.verdict in ("VOID", "N-A", "PARTIAL") and not self.reason:
            raise TaskProtocolError(f"{self.id}: {self.verdict} требует reason")
        if self.verdict == "PASS" and not any(
            (item.kind in ("command", "test", "ci") and item.rc == 0)
            or (item.kind in ("file", "report") and item.sha256)
            for item in self.evidence
        ):
            raise TaskProtocolError(
                f"{self.id}: PASS требует успешную команду/тест/CI (rc=0) или файл/отчёт с sha256"
            )
        if self.kind == "experiment":
            if not self.prereg:
                raise TaskProtocolError(f"{self.id}: experiment submit без prereg")
            if not isinstance(self.controls, dict):
                raise TaskProtocolError(f"{self.id}: experiment требует controls")
            for key in ("fires", "silent", "specific"):
                if not self.controls.get(key):
                    raise TaskProtocolError(f"{self.id}: experiment требует controls.{key}")

    def as_dict(self) -> dict:
        result = {
            "id": self.id,
            "title": self.title,
            "kind": self.kind,
            "goal": self.goal,
            "acceptance": self.acceptance,
            "status": self.status,
            "owner": self.owner,
            "impact": self.impact,
            "cost": self.cost,
            "tie": self.tie,
            "created_at": self.created_at,
            "claimed_at": self.claimed_at,
            "finished_at": self.finished_at,
            "prereg": self.prereg,
            "verdict": self.verdict,
            "evidence": [item.as_dict() for item in self.evidence],
            "limitations": self.limitations,
            "reason": self.reason,
            "question": self.question,
            "controls": self.controls,
            "trace_id": self.trace_id,
            "blocked_by": list(self.blocked_by),
        }
        if self.plan is not None:
            result["plan"] = self.plan
        if self.ui_impact != "legacy":
            result["ui_impact"] = self.ui_impact
        if self.ui_note is not None:
            result["ui_note"] = self.ui_note
        if self.ui_evidence is not None:
            result["ui_evidence"] = self.ui_evidence
        if self.agent_impact not in ("legacy", "unknown") or self.agent_note is not None or self.agent_evidence is not None:
            result["agent_impact"] = self.agent_impact
            if self.agent_note is not None:
                result["agent_note"] = self.agent_note
            if self.agent_evidence is not None:
                result["agent_evidence"] = list(self.agent_evidence)
        # T-347 optional staged-acceptance fields: omitted for legacy tasks so
        # the existing board payload does not grow until the staged flow is used.
        if self.submitted_at is not None:
            result["submitted_at"] = self.submitted_at
        if self.verification is not None:
            result["verification"] = self.verification
        if self.acceptance_record is not None:
            result["acceptance_record"] = self.acceptance_record
        if self.acceptance_authority is not None:
            result["acceptance_authority"] = self.acceptance_authority
        # T-353 lease metadata is omitted when absent so legacy task JSON stays
        # byte-compatible; only lease-aware claims add these keys.
        if self.lease_owner is not None:
            result["lease_owner"] = self.lease_owner
        if self.lease_generation is not None:
            result["lease_generation"] = self.lease_generation
        if self.lease_until is not None:
            result["lease_until"] = self.lease_until
        if self.heartbeat_at is not None:
            result["heartbeat_at"] = self.heartbeat_at
        if self.revision:
            result["revision"] = self.revision
        if self.write_scopes:
            result["write_scopes"] = list(self.write_scopes)
        if self.auto is not None:
            result["auto"] = self.auto
        return result

    @classmethod
    def from_dict(cls, data: object) -> "Task":
        if not isinstance(data, dict):
            raise TaskProtocolError("task: ожидался объект")
        evidence_data = data.get("evidence", [])
        if not isinstance(evidence_data, list):
            raise TaskProtocolError("task.evidence: ожидался список")
        blocked_data = data.get("blocked_by", [])
        if not isinstance(blocked_data, list):
            raise TaskProtocolError("task.blocked_by: ожидался список")
        blocked: list[str] = []
        for item in blocked_data:
            if not isinstance(item, str):
                raise TaskProtocolError("task.blocked_by: элементы должны быть строками")
            blocked.append(item)
        created_at = _text_field(data, "created_at", "", "task")
        if "ui_impact" in data:
            ui_impact = data["ui_impact"]
            if not isinstance(ui_impact, str):
                raise TaskProtocolError("task.ui_impact: ожидалась строка")
        else:
            ui_impact = "legacy" if _created_before_ui_policy(created_at) else "unknown"
        return cls(
            id=_text_field(data, "id", "", "task"),
            title=_text_field(data, "title", "", "task"),
            kind=_text_field(data, "kind", "", "task"),
            goal=_text_field(data, "goal", "", "task"),
            acceptance=_text_field(data, "acceptance", "", "task"),
            status=_text_field(data, "status", "open", "task"),
            owner=_optional_text(data.get("owner"), "task.owner") if data.get("owner") is not None else None,
            impact=data.get("impact", 3),
            cost=_text_field(data, "cost", "M", "task"),
            tie=data.get("tie", 0),
            created_at=created_at,
            claimed_at=_optional_text(data.get("claimed_at"), "task.claimed_at") if data.get("claimed_at") is not None else None,
            finished_at=_optional_text(data.get("finished_at"), "task.finished_at") if data.get("finished_at") is not None else None,
            prereg=data.get("prereg"),
            verdict=data.get("verdict"),
            evidence=tuple(Evidence.from_dict(item, f"task.evidence[{index}]")
                           for index, item in enumerate(evidence_data)),
            limitations=_optional_text(data.get("limitations"), "task.limitations") if data.get("limitations") is not None else None,
            reason=_optional_text(data.get("reason"), "task.reason") if data.get("reason") is not None else None,
            question=data.get("question"),
            controls=data.get("controls"),
            trace_id=data.get("trace_id"),
            blocked_by=tuple(blocked),
            plan=data.get("plan") if isinstance(data.get("plan"), dict) else None,
            ui_impact=ui_impact,
            ui_note=_optional_text(data.get("ui_note"), "task.ui_note") if data.get("ui_note") is not None else None,
            ui_evidence=_optional_text(data.get("ui_evidence"), "task.ui_evidence") if data.get("ui_evidence") is not None else None,
            agent_impact=data.get("agent_impact", "legacy" if _created_before_agent_policy(created_at) else "unknown") if isinstance(data.get("agent_impact", "legacy" if _created_before_agent_policy(created_at) else "unknown"), str) else "unknown",
            agent_note=_optional_text(data.get("agent_note"), "task.agent_note") if data.get("agent_note") is not None else None,
            agent_evidence=list(data.get("agent_evidence")) if isinstance(data.get("agent_evidence"), list) else None,
            submitted_at=_optional_text(data.get("submitted_at"), "task.submitted_at") if data.get("submitted_at") is not None else None,
            verification=data.get("verification"),
            acceptance_record=data.get("acceptance_record"),
            acceptance_authority=data.get("acceptance_authority"),
            lease_owner=_optional_text(data.get("lease_owner"), "task.lease_owner") if data.get("lease_owner") is not None else None,
            lease_generation=data.get("lease_generation"),
            lease_until=_optional_text(data.get("lease_until"), "task.lease_until") if data.get("lease_until") is not None else None,
            heartbeat_at=_optional_text(data.get("heartbeat_at"), "task.heartbeat_at") if data.get("heartbeat_at") is not None else None,
            revision=data.get("revision", 0),
            write_scopes=tuple(data.get("write_scopes", [])) if isinstance(data.get("write_scopes", []), list) else (),
            auto=data.get("auto") if isinstance(data.get("auto"), bool) else None,
        )


def required_acceptance_authority(task: Task) -> str:
    """Who may accept: owner for decisions/high-impact (or explicitly marked),
    lead for routine technical work. Legacy done tasks are not affected."""
    if task.kind == "decision" or task.impact >= 5:
        return "owner"
    if task.acceptance_authority == "owner":
        return "owner"
    return "lead"


def validate_verification_record(task: Task, record: object, required_outcome: str | None = None) -> None:
    """Strict independent-verifier record. Verifier != executor owner; own
    evidence is required and a PASS needs a successful command/test/CI or a
    file/report with sha256. Unknown keys fail closed."""
    if not isinstance(record, dict):
        raise TaskProtocolError(f"{task.id}.verification: ожидался объект")
    unknown = set(record) - {"verifier", "at", "outcome", "evidence", "note"}
    if unknown:
        raise TaskProtocolError(f"{task.id}.verification: неизвестные поля {sorted(unknown)}")
    for key in ("verifier", "at", "outcome"):
        _text(record.get(key), f"{task.id}.verification.{key}")
    outcome = record["outcome"]
    if outcome not in VERIFICATION_OUTCOMES:
        raise TaskProtocolError(
            f"{task.id}.verification.outcome: ожидалось {'|'.join(VERIFICATION_OUTCOMES)}"
        )
    if required_outcome is not None and outcome != required_outcome:
        raise TaskProtocolError(
            f"{task.id}.verification.outcome: ожидалось {required_outcome}, получено {outcome}"
        )
    if record["verifier"] == task.owner:
        raise TaskProtocolError(
            f"{task.id}: исполнитель {task.owner!r} не может быть независимым верификатором"
        )
    evidence_data = record.get("evidence")
    if not isinstance(evidence_data, list) or not evidence_data:
        raise TaskProtocolError(f"{task.id}.verification: независимый верификатор обязан дать evidence")
    evidence_items: list[Evidence] = []
    for index, item in enumerate(evidence_data):
        evidence = Evidence.from_dict(item, f"{task.id}.verification.evidence[{index}]")
        evidence.validate(f"{task.id}.verification.evidence[{index}]")
        evidence_items.append(evidence)
    if outcome == "PASS" and not any(
        (item.kind in ("command", "test", "ci") and item.rc == 0)
        or (item.kind in ("file", "report") and item.sha256)
        for item in evidence_items
    ):
        raise TaskProtocolError(
            f"{task.id}.verification: PASS требует успешную команду/тест/CI (rc=0) "
            "или файл/отчёт с sha256"
        )
    note = record.get("note")
    if note is not None:
        _text(note, f"{task.id}.verification.note")
    if outcome in ("FAIL", "NEEDS_REVISION") and not (isinstance(note, str) and note.strip()):
        raise TaskProtocolError(f"{task.id}.verification: {outcome} требует непустой note")


def validate_acceptance_record(task: Task, record: object, expected_decision: str | None = None) -> None:
    """Acceptance is separate from verification and never self-granted."""
    if not isinstance(record, dict):
        raise TaskProtocolError(f"{task.id}.acceptance_record: ожидался объект")
    unknown = set(record) - {"accepted_by", "role", "decision", "at", "note"}
    if unknown:
        raise TaskProtocolError(f"{task.id}.acceptance_record: неизвестные поля {sorted(unknown)}")
    for key in ("accepted_by", "role", "decision", "at"):
        _text(record.get(key), f"{task.id}.acceptance_record.{key}")
    role = record["role"]
    if role not in ACCEPTANCE_ROLES:
        raise TaskProtocolError(f"{task.id}.acceptance_record.role: ожидалось lead|owner")
    decision = record["decision"]
    if decision not in ("ACCEPTED", "REJECTED"):
        raise TaskProtocolError(f"{task.id}.acceptance_record.decision: ожидалось ACCEPTED|REJECTED")
    if expected_decision is not None and decision != expected_decision:
        raise TaskProtocolError(
            f"{task.id}.acceptance_record.decision: ожидалось {expected_decision}, получено {decision}"
        )
    actor = record["accepted_by"]
    if actor == task.owner:
        raise TaskProtocolError(
            f"{task.id}: исполнитель {task.owner!r} не может принимать собственную работу"
        )
    if (role == "lead" and actor != "lead") or (role == "owner" and actor != "owner"):
        raise TaskProtocolError(
            f"{task.id}.acceptance_record: роль {role!r} может использовать только {role!r}"
        )
    if role == "lead" and required_acceptance_authority(task) == "owner":
        raise TaskProtocolError(
            f"{task.id}: важная задача/решение требует принятия владельцем (role=owner)"
        )
    note = record.get("note")
    if note is not None:
        _text(note, f"{task.id}.acceptance_record.note")
    if decision == "REJECTED" and not (isinstance(note, str) and note.strip()):
        raise TaskProtocolError(f"{task.id}.acceptance_record: REJECTED требует непустой note")


@dataclass
class TaskBoard:
    """Общий список задач. chosen: next() — код, а не ручной выбор."""

    schema: str = SCHEMA
    updated_at: str = field(default_factory=utc_now)
    tasks: list[Task] = field(default_factory=list)
    # T-346: digest of the file bytes this board was loaded from; not serialized.
    # A save refuses to overwrite a newer board; None keeps old in-memory fixtures.
    _source_sha256: str | None = field(default=None, repr=False, compare=False)
    # T-379: closed tasks moved to lab/tasks/archive/board-*.json. Loaded for
    # read-only lookup/blocker closure but never serialized back into board.json.
    _archive_tasks: tuple[Task, ...] = field(default_factory=tuple, repr=False, compare=False)
    # T-421: health metric of the last save attempt (bytes/limit/headroom/ok).
    last_size_health: dict | None = field(default=None, repr=False, compare=False)

    def validate(self) -> None:
        if self.schema != SCHEMA:
            raise TaskProtocolError(f"board.schema: ожидался {SCHEMA}")
        _text(self.updated_at, "board.updated_at")
        seen: set[str] = set()
        for task in self.tasks:
            task.validate()
            if task.id in seen:
                raise TaskProtocolError(f"board: дубль id {task.id}")
            seen.add(task.id)

    def add_task(self, task: Task) -> Task:
        """Add a new task by stable ID; raise if the ID already exists.

        T-427: used by the external-audit watcher for idempotent intake.
        """
        task.validate()
        if any(item.id == task.id for item in self.tasks):
            raise TaskProtocolError(f"board: дубль id {task.id}")
        if any(item.id == task.id for item in self._archive_tasks):
            raise TaskProtocolError(f"board: id {task.id} уже в архиве")
        self.tasks.append(task)
        self.updated_at = utc_now()
        return task

    def task(self, task_id: str) -> Task:
        for item in self.tasks:
            if item.id == task_id:
                return item
        for item in self._archive_tasks:
            if item.id == task_id:
                return item
        raise TaskProtocolError(f"нет задачи {task_id}")

    def next_task(self) -> Task | None:
        # T-421/F-49: eligibility filter first, then priority (aging tie-break on
        # created_at keeps old eligible tasks from starving, without letting them
        # bypass ui_impact/blockers/unknown).
        candidates = []
        for task in self.tasks:
            ok, _why = is_eligible_for_dispatch(task, self)
            if ok:
                candidates.append(task)
        if not candidates:
            return None
        candidates.sort(key=lambda task: aging_priority(task))
        return candidates[0]

    def claim(self, task_id: str, owner: str, *, lease_ttl: int | None = None,
              now: str | None = None) -> Task:
        _text(owner, "owner")
        if lease_ttl is not None and (
                isinstance(lease_ttl, bool) or not isinstance(lease_ttl, int) or lease_ttl <= 0):
            raise TaskProtocolError("lease_ttl: целое число секунд > 0")
        now_text = _utc_seconds(now, "now") if now is not None else utc_now()
        task = self.task(task_id)
        if task.status != "open":
            raise TaskProtocolError(f"{task_id}: claim возможен только из open, сейчас {task.status}")
        _require_ui_classified(task, "claim")
        if task.question:
            raise TaskProtocolError(f"{task_id}: открытый вопрос мешает claim")
        # T-434/N-PY-02: a direct claim must not bypass unresolved or nonexistent blockers.
        for blocker in task.blocked_by:
            try:
                blocker_task = self.task(blocker)
            except TaskProtocolError as exc:
                raise TaskProtocolError(f"{task_id}: blocked_by ссылается на несуществующую задачу {blocker}") from exc
            if blocker_task.status not in CLOSED_STATUSES:
                raise TaskProtocolError(f"{task_id}: заблокирована незавершённой задачей {blocker} ({blocker_task.status})")
            if blocker_task.verdict not in ("PASS", "N-A") and blocker_task.status == "done":
                raise TaskProtocolError(f"{task_id}: блокер {blocker} завершён с вердиктом {blocker_task.verdict}, не PASS/N-A")
        previous = (
            task.owner, task.status, task.claimed_at, self.updated_at,
            task.lease_owner, task.lease_generation, task.lease_until, task.heartbeat_at,
            task.revision,
        )
        task.owner = owner
        task.status = "claimed"
        task.claimed_at = now_text
        task.revision = (task.revision or 0) + 1
        if lease_ttl is not None:
            task.lease_owner = owner
            task.lease_generation = (task.lease_generation or 0) + 1
            task.lease_until = _lease_deadline(now_text, lease_ttl)
            task.heartbeat_at = now_text
        self.updated_at = now_text
        try:
            task.validate()
        except Exception:
            (task.owner, task.status, task.claimed_at, self.updated_at,
             task.lease_owner, task.lease_generation, task.lease_until, task.heartbeat_at,
             task.revision) = previous
            raise
        return task

    def set_plan(self, task_id: str, todos) -> Task:
        """T-152: whole-list plan for a board task; previous revision → next."""
        task = self.task(task_id)
        previous = task.plan
        task.plan = make_plan(todos, previous=previous)
        self.updated_at = utc_now()
        try:
            task.validate()
        except Exception:
            task.plan = previous
            raise
        return task

    def update_task(self, task_id: str, *, expected_revision: int, updater, actor: str = "lead") -> Task:
        """T-497/CAS: mutate a task only if its revision matches; increment by one.

        updater(task) performs in-place edits; Task.validate() must pass. On any
        mismatch/validation error the task and updated_at are restored (snapshot),
        so a stale writer never overwrites a newer revision. writeScopes are
        advisory path prefixes for coordinating disjoint edits, not locks.
        """
        if isinstance(expected_revision, bool) or not isinstance(expected_revision, int) or expected_revision < 0:
            raise TaskProtocolError(f"{task_id}: expected_revision должен быть целым >= 0")
        task = self.task(task_id)
        current = task.revision or 0
        if current != expected_revision:
            raise TaskBoardConflict(f"{task_id}: revision {current} != ожидаемой {expected_revision}")
        # T-497: explicit scope editing is allowed via CAS; validate normalized
        # values inside Task.validate (advisory prefixes only, not filesystem enforcement).
        before = _snapshot_task(task)
        before_updated = self.updated_at
        try:
            updater(task)
            task.revision = expected_revision + 1
            self.updated_at = utc_now()
            task.validate()
        except Exception:
            _restore_task(task, before)
            self.updated_at = before_updated
            raise
        return task

    def set_write_scopes(self, task_id: str, scopes, *, expected_revision: int) -> Task:
        """CAS setter for advisory writeScopes (normalized relative prefixes)."""
        if isinstance(scopes, str) or not isinstance(scopes, (list, tuple)):
            raise TaskProtocolError(f"{task_id}.write_scopes: ожидался список строк")
        norm = []
        for s in scopes:
            if not isinstance(s, str) or not s.strip():
                raise TaskProtocolError(f"{task_id}.write_scopes: пустой префикс")
            v = s.strip().replace("\\", "/")
            while v.startswith("./"):
                v = v[2:]
            if v.startswith("/") or ".." in v.split("/"):
                raise TaskProtocolError(f"{task_id}.write_scopes: недопустимый префикс {s!r}")
            norm.append(v)
        return self.update_task(task_id, expected_revision=expected_revision, updater=lambda task: setattr(task, "write_scopes", tuple(norm)))

    def finish(self, task_id: str, owner: str, result: dict) -> Task:
        _text(owner, "owner")
        task = self.task(task_id)
        if task.status not in ACTIVE_STATUSES:
            raise TaskProtocolError(f"{task_id}: finish возможен только из активной задачи")
        if task.owner != owner:
            raise TaskProtocolError(f"{task_id}: владелец {owner!r} не совпадает с {task.owner!r}")
        _require_ui_classified(task, "finish")
        if not isinstance(result, dict):
            raise TaskProtocolError("result: ожидался объект")
        evidence_data = result.get("evidence", [])
        if not isinstance(evidence_data, list):
            raise TaskProtocolError("result.evidence: ожидался список")
        parsed_evidence = tuple(
            Evidence.from_dict(item, f"{task.id}.finish.evidence[{index}]")
            for index, item in enumerate(evidence_data)
        )
        before = _snapshot_task(task)
        before_updated = self.updated_at
        try:
            if "ui_impact" in result:
                if not isinstance(result.get("ui_impact"), str):
                    raise TaskProtocolError("result.ui_impact: ожидалась строка")
                task.ui_impact = result["ui_impact"]
            if "ui_note" in result:
                task.ui_note = result.get("ui_note")
            if "ui_evidence" in result:
                task.ui_evidence = result.get("ui_evidence")
            if "agent_impact" in result:
                task.agent_impact = result.get("agent_impact")
                task.agent_note = result.get("agent_note")
                task.agent_evidence = result.get("agent_evidence")
            task.verdict = result.get("verdict")
            task.evidence = parsed_evidence
            task.limitations = result.get("limitations")
            task.reason = result.get("reason")
            task.prereg = result.get("prereg", task.prereg)
            task.controls = result.get("controls", task.controls)
            task.finished_at = result.get("finished_at") or utc_now()
            task.status = "done"
            self.updated_at = utc_now()
            if task.agent_impact == "unknown" and "agent_impact" not in result:
                _require_agent_classified(task, "finish")
            if task.verdict == "PASS" and task.ui_impact == "yes":
                require_t377_pass(task.ui_evidence)
            task.validate()
        except Exception:
            # T-417/F-08: restore every field (including prereg/controls,
            # previous running/claimed status and board.updated_at).
            _restore_task(task, before)
            self.updated_at = before_updated
            raise
        task.revision = (task.revision or 0) + 1
        return task

    def submit(self, task_id: str, owner: str, result: dict) -> Task:
        """T-347: executor submits a packet; status becomes submitted, NOT done.

        The submitter is task.owner. Independent verification is a separate
        `verify(...)` call; acceptance is another separate `accept(...)`.
        Legacy `finish()` below is intentionally kept for old-compatible direct
        done closure; new work uses this staged flow.
        """
        _text(owner, "owner")
        task = self.task(task_id)
        if task.status not in ("claimed", "running", "review", "needs_revision"):
            raise TaskProtocolError(
                f"{task_id}: submit возможен из active/needs_revision, сейчас {task.status}"
            )
        if task.owner != owner:
            raise TaskProtocolError(f"{task_id}: владелец {owner!r} не совпадает с {task.owner!r}")
        _require_ui_classified(task, "submit")
        if not isinstance(result, dict):
            raise TaskProtocolError("result: ожидался объект")
        evidence_data = result.get("evidence", [])
        if not isinstance(evidence_data, list):
            raise TaskProtocolError("result.evidence: ожидался список")
        parsed_evidence = tuple(
            Evidence.from_dict(item, f"{task.id}.submit.evidence[{index}]")
            for index, item in enumerate(evidence_data)
        )
        before = _snapshot_task(task)
        before_updated = self.updated_at
        try:
            if "ui_impact" in result:
                if not isinstance(result.get("ui_impact"), str):
                    raise TaskProtocolError("result.ui_impact: ожидалась строка")
                task.ui_impact = result["ui_impact"]
            if "ui_note" in result:
                task.ui_note = result.get("ui_note")
            if "ui_evidence" in result:
                task.ui_evidence = result.get("ui_evidence")
            task.verdict = result.get("verdict")
            task.evidence = parsed_evidence
            task.limitations = result.get("limitations")
            task.reason = result.get("reason")
            task.prereg = result.get("prereg", task.prereg)
            task.controls = result.get("controls", task.controls)
            task.submitted_at = result.get("submitted_at") or utc_now()
            task.finished_at = None
            task.verification = None
            task.acceptance_record = None
            task.status = "submitted"
            self.updated_at = utc_now()
            if task.verdict == "PASS" and task.ui_impact == "yes":
                require_t377_pass(task.ui_evidence)
            task.validate()
        except Exception:
            _restore_task(task, before)
            self.updated_at = before_updated
            raise
        return task

    def verify(self, task_id: str, verifier: str, result: dict) -> Task:
        """T-347: independent verifier checks a SUBMITTED packet.

        PASS -> verified (not accepted); FAIL -> rejected; NEEDS_REVISION ->
        needs_revision (owner may resubmit). Verifier must differ from owner
        and provide own evidence; no state is accepted here.
        """
        _text(verifier, "verifier")
        task = self.task(task_id)
        if task.status != "submitted":
            raise TaskProtocolError(f"{task_id}: verify возможен только из submitted, сейчас {task.status}")
        if verifier == task.owner:
            raise TaskProtocolError(
                f"{task_id}: исполнитель {task.owner!r} не может быть независимым верификатором"
            )
        _require_ui_classified(task, "verify")
        if not isinstance(result, dict):
            raise TaskProtocolError("result: ожидался объект")
        outcome = result.get("outcome")
        record: dict = {
            "verifier": verifier,
            "at": result.get("at") or utc_now(),
            "outcome": outcome,
            "evidence": result.get("evidence") or [],
        }
        if result.get("note") is not None:
            record["note"] = result.get("note")
        validate_verification_record(task, record)
        before = _snapshot_task(task)
        before_updated = self.updated_at
        try:
            task.verification = record
            if outcome == "PASS":
                task.status = "verified"
                task.finished_at = None
            elif outcome == "NEEDS_REVISION":
                task.status = "needs_revision"
                task.finished_at = None
            else:
                task.status = "rejected"
                task.finished_at = record["at"]
            self.updated_at = utc_now()
            task.validate()
        except Exception:
            _restore_task(task, before)
            self.updated_at = before_updated
            raise
        return task

    def accept(self, task_id: str, actor: str, role: str, note: str | None = None) -> Task:
        """T-347: accept a VERIFIED task. Never by the executor; lead only
        routine work, owner for decisions/high-impact. Records its own act."""
        _text(actor, "actor")
        _text(role, "role")
        task = self.task(task_id)
        if task.status != "verified":
            raise TaskProtocolError(f"{task_id}: accept возможен только из verified, сейчас {task.status}")
        if actor == task.owner:
            raise TaskProtocolError(
                f"{task_id}: исполнитель {task.owner!r} не может принимать собственную работу"
            )
        _require_ui_classified(task, "accept")
        record: dict = {
            "accepted_by": actor,
            "role": role,
            "decision": "ACCEPTED",
            "at": utc_now(),
        }
        if note is not None:
            record["note"] = note
        validate_acceptance_record(task, record, expected_decision="ACCEPTED")
        before = _snapshot_task(task)
        before_updated = self.updated_at
        try:
            task.acceptance_record = record
            task.status = "accepted"
            task.finished_at = record["at"]
            self.updated_at = utc_now()
            task.validate()
        except Exception:
            _restore_task(task, before)
            self.updated_at = before_updated
            raise
        return task

    def requeue_rejected(self, task_id: str, actor: str, note: str | None = None,
                         *, now: str | None = None) -> Task:
        """T-417/F-31: explicit requeue path for a rejected task.

        Rejected is terminal for automatic submit/accept; a human/lead must
        explicitly requeue it to open before a new claim.  The prior rejection
        verdict/evidence could not be closed without this explicit step.
        """
        _text(actor, "actor")
        if note is not None:
            _text(note, "note")
        now_text = _utc_seconds(now, "now") if now is not None else utc_now()
        task = self.task(task_id)
        if task.status != "rejected":
            raise TaskProtocolError(
                f"{task_id}: requeue_rejected возможен только из rejected, сейчас {task.status}"
            )
        _require_ui_classified(task, "requeue_rejected")
        before = _snapshot_task(task)
        before_updated = self.updated_at
        try:
            task.status = "open"
            task.owner = None
            task.claimed_at = None
            task.submitted_at = None
            task.finished_at = None
            task.verdict = None
            task.evidence = ()
            task.limitations = None
            task.reason = None
            task.question = None
            task.verification = None
            task.acceptance_record = None
            task.lease_owner = None
            task.lease_generation = None
            task.lease_until = None
            task.heartbeat_at = None
            self.updated_at = now_text
            task.validate()
        except Exception:
            _restore_task(task, before)
            self.updated_at = before_updated
            raise
        return task

    reopen_rejected = requeue_rejected
    requeue = requeue_rejected

    def resubmit_rejected(self, task_id: str, owner: str, result: dict, *, actor: str,
                          note: str | None = None, now: str | None = None) -> Task:
        """T-421/F-31: explicit rejected resubmit path with a typed audit trail.

        A rejected task cannot silently go back to submit; an explicit actor
        (owner or lead) must authorize rework.  The rejected verdict/verification
        is kept in history (task['rejection_history'] not stored — recorded in
        the returned task's `reason` note), then the task is reopened to `open`
        without an owner; the next submit must come from a new claim.  The
        transition is refused when the task is not `rejected` or has open
        questions.
        """
        _text(actor, "actor")
        if actor not in ("owner", "lead"):
            raise TaskProtocolError(f"{task_id}: resubmit_rejected только owner|lead, получено {actor!r}")
        task = self.task(task_id)
        if task.status != "rejected":
            raise TaskProtocolError(f"{task_id}: resubmit_rejected возможен только из rejected, сейчас {task.status}")
        if note is not None:
            _text(note, "note")
        now_text = _utc_seconds(now, "now") if now is not None else utc_now()
        _require_ui_classified(task, "resubmit_rejected")
        before = _snapshot_task(task)
        before_updated = self.updated_at
        try:
            task.status = "open"
            task.owner = None
            task.claimed_at = None
            task.submitted_at = None
            task.finished_at = None
            task.verdict = None
            task.evidence = ()
            task.limitations = None
            # open tasks must be free of reason/verdict per Task.validate; the
            # explicit resubmission audit line is returned via the caller's note.
            task.reason = None
            task.question = None
            task.verification = None
            task.acceptance_record = None
            task.lease_owner = None
            task.lease_generation = None
            task.lease_until = None
            task.heartbeat_at = None
            self.updated_at = now_text
            task.validate()
        except Exception:
            _restore_task(task, before)
            self.updated_at = before_updated
            raise
        return task

    def as_dict(self) -> dict:
        return {
            "schema": self.schema,
            "updated_at": self.updated_at,
            "tasks": [task.as_dict() for task in self.tasks],
        }

    @classmethod
    def from_dict(cls, data: object) -> "TaskBoard":
        if not isinstance(data, dict):
            raise TaskProtocolError("board: ожидался объект")
        tasks = data.get("tasks")
        if not isinstance(tasks, list):
            raise TaskProtocolError("board.tasks: ожидался список")
        schema = data.get("schema", SCHEMA)
        if not isinstance(schema, str):
            raise TaskProtocolError("board.schema: ожидалась строка")
        updated_at = data.get("updated_at", utc_now())
        if not isinstance(updated_at, str):
            raise TaskProtocolError("board.updated_at: ожидалась строка")
        return cls(
            schema=schema,
            updated_at=updated_at,
            tasks=[Task.from_dict(item) for item in tasks],
        )

    @classmethod
    def load(cls, path: str | Path) -> "TaskBoard":
        raw = Path(path).read_bytes()
        board = cls.from_dict(json.loads(raw.decode("utf-8")))
        board._source_sha256 = hashlib.sha256(raw).hexdigest()
        board._archive_tasks = load_task_archive(path)
        return board

    def save(self, path: str | Path) -> None:
        self.validate()
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with _board_lock(target):
            self._save_locked(target)

    def save_locked(self, path: str | Path) -> None:
        """Save while the caller already holds ``_board_lock(path)``.

        Used by T-352 for the board+outbox transaction.  The optimistic digest
        check and atomic temp+replace are identical to ``save``.
        """
        self.validate()
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        self._save_locked(target)

    def _save_locked(self, target: Path) -> None:
        # Board has a 1 MiB gate; indent=0 keeps one line per value while preserving headroom
        # (1 MiB gate reached with T-340; measured size ~959 KB vs ~1.048 MB with indent=1).
        payload = (json.dumps(self.as_dict(), ensure_ascii=False, indent=0) + "\n").encode("utf-8")
        # T-421 / F-19: hard 1 MiB save gate BEFORE any write (existing board bytes
        # stay intact on refusal; health metric exposed via self.last_size_health).
        from .board_gate import MAX_BOARD_BYTES, check_board_size

        self.last_size_health = check_board_size(payload)
        if not self.last_size_health["ok"]:
            raise TaskProtocolError(self.last_size_health["error"])
        current = target.read_bytes() if target.exists() else None
        if self._source_sha256 is not None:
            current_sha = hashlib.sha256(current).hexdigest() if current is not None else None
            if current_sha != self._source_sha256:
                raise TaskBoardConflict(
                    f"{target}: доска изменилась после загрузки; перезагрузите и повторите"
                )
        # Unique temp in target dir + atomic replace: a crash before replace leaves
        # the previous board bytes intact; under the lock no stale .tmp can win.
        fd, temp_name = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp",
                                         dir=str(target.parent))
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, target)
        except BaseException:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
            raise
        self._source_sha256 = hashlib.sha256(payload).hexdigest()

    @classmethod
    def mutate(cls, path: str | Path, action, attempts: int = 8):
        """Locked read-modify-write with retry on optimistic conflict.

        The action gets a freshly loaded/validated board and returns its result.
        On a conflict the board is reloaded; semantic errors (e.g. task already
        claimed) propagate to the caller. No in-memory rollback is attempted.
        """
        last: TaskBoardConflict | None = None
        for _ in range(max(1, int(attempts))):
            board = cls.load(path)
            board.validate()
            result = action(board)
            try:
                board.save(path)
                return result
            except TaskBoardConflict as error:
                last = error
        raise last or TaskBoardConflict(f"{path}: конкурентное изменение доски")


def _archive_entry_sha256(entry: dict) -> str:
    """Canonical digest of one original board entry (stable across EOL)."""
    canonical = json.dumps(entry, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _archive_dir(board_path: str | Path) -> Path:
    return Path(board_path).parent / "archive"


def _read_task_archive(board_path: str | Path) -> tuple[tuple[Task, ...], dict[str, dict]]:
    """Read all board-*.json archive shards; verify every stored task digest."""
    directory = _archive_dir(board_path)
    if not directory.is_dir():
        return (), {}
    tasks: list[Task] = []
    by_id: dict[str, dict] = {}
    seen: set[str] = set()
    for shard in sorted(directory.glob("board-*.json")):
        data = json.loads(shard.read_text(encoding="utf-8"))
        if data.get("schema") != TASK_ARCHIVE_SCHEMA:
            raise TaskProtocolError(f"{shard}: неожиданная схема архива")
        entries = data.get("tasks")
        if not isinstance(entries, list):
            raise TaskProtocolError(f"{shard}: archive.tasks ожидался список")
        for item in entries:
            if not isinstance(item, dict) or not isinstance(item.get("task"), dict):
                raise TaskProtocolError(f"{shard}: повреждённая запись архива")
            entry = item["task"]
            task_id = entry.get("id")
            if not isinstance(task_id, str) or not task_id:
                raise TaskProtocolError(f"{shard}: запись без id")
            if task_id in seen:
                raise TaskProtocolError(f"{shard}: дубль id в архиве {task_id}")
            actual = _archive_entry_sha256(entry)
            if item.get("sha256") != actual:
                raise TaskProtocolError(f"{shard}: sha256 не совпадает для {task_id}")
            task = Task.from_dict(entry)
            task.validate()
            if task.status not in CLOSED_STATUSES:
                raise TaskProtocolError(f"{shard}: {task_id} не closed ({task.status})")
            seen.add(task_id)
            tasks.append(task)
            by_id[task_id] = entry
    return tuple(tasks), by_id


def load_task_archive(board_path: str | Path) -> tuple[Task, ...]:
    """Load all verified archive shards adjacent to a board path (T-379)."""
    return _read_task_archive(board_path)[0]


def archive_board(board_path: str | Path, *, archive_dir: str | Path | None = None,
                  now: str | None = None, attempts: int = 4) -> dict:
    """Archive closed, unreferenced tasks from board.json with hashes.

    A done task referenced by blocked_by of a non-closed task stays on the
    active board so ``next_task`` and UI readers need no special archive path.
    Archived entries are byte-for-byte the original JSON objects (canonical
    digest stored per entry); the board keeps all open/blocked/claimed state.
    """
    target = Path(board_path)
    directory = Path(archive_dir) if archive_dir is not None else _archive_dir(target)
    last_conflict: TaskBoardConflict | None = None
    for _ in range(max(1, int(attempts))):
        before = target.read_bytes()
        raw_board = json.loads(before.decode("utf-8"))
        raw_entries = raw_board.get("tasks")
        if not isinstance(raw_entries, list):
            raise TaskProtocolError("board.tasks: ожидался список")
        raw_by_id = {entry.get("id"): entry for entry in raw_entries
                     if isinstance(entry, dict) and isinstance(entry.get("id"), str)}
        board = TaskBoard.load(target)
        board.validate()
        referenced = {blocker for task in board.tasks
                      if task.status not in CLOSED_STATUSES
                      for blocker in task.blocked_by}
        candidates = [task for task in board.tasks
                      if task.status in CLOSED_STATUSES and task.id not in referenced
                      and task.id not in ARCHIVE_PINNED_IDS]
        existing_tasks, existing_entries = _read_task_archive(target)
        existing_ids = {task.id for task in existing_tasks}
        to_archive = [task for task in candidates if task.id not in existing_ids]
        if to_archive:
            directory.mkdir(parents=True, exist_ok=True)
            entries = []
            for task in to_archive:
                if task.id not in raw_by_id:
                    raise TaskProtocolError(f"{task.id}: нет исходной записи для архива")
                original = raw_by_id[task.id]
                entries.append({"id": task.id, "sha256": _archive_entry_sha256(original),
                                "task": original})
            stamp = utc_now().replace("-", "").replace(":", "").replace("+00:00", "Z")
            payload = {
                "schema": TASK_ARCHIVE_SCHEMA,
                "archived_at": now or utc_now(),
                "source_board_sha256": hashlib.sha256(before).hexdigest(),
                "tasks": entries,
            }
            encoded = (json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")
            content = encoded.encode("utf-8")
            shard = directory / f"board-{stamp}-{hashlib.sha256(content).hexdigest()[:8]}.json"
            # unique tmp + atomic replace; a retry after a conflict reuses the
            # already-written archive entries through existing_ids.
            fd, tmp_name = tempfile.mkstemp(prefix=shard.name + ".", suffix=".tmp",
                                            dir=str(directory))
            try:
                with os.fdopen(fd, "wb") as handle:
                    handle.write(content)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(tmp_name, shard)
            except BaseException:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
                raise
        archived_ids = existing_ids | {task.id for task in to_archive}
        board.tasks = [task for task in board.tasks if task.id not in archived_ids]
        board.updated_at = utc_now()
        # Persist full original objects elsewhere and keep no copies in board.
        try:
            board.save(target)
        except TaskBoardConflict as error:
            last_conflict = error
            continue
        after_bytes = target.read_bytes()
        return {
            "archived": len(to_archive),
            "archived_total": len(archived_ids),
            "remaining": len(board.tasks),
            "archive_dir": str(directory),
            "before_bytes": len(before),
            "after_bytes": len(after_bytes),
            "board_sha256": hashlib.sha256(after_bytes).hexdigest(),
            "shard": str(shard) if to_archive else None,
        }
    raise last_conflict or TaskBoardConflict(f"{target}: архив не применён")


def _legacy_sort_key(item: dict) -> tuple:
    """Детерминированный порядок: task-N по номеру, прочие id — в конце."""
    legacy_id = str(item.get("id", ""))
    match = re.fullmatch(r"task-(\d+)", legacy_id)
    if match:
        return (0, int(match.group(1)), legacy_id)
    return (1, 0, legacy_id)


def import_legacy(
    board: TaskBoard,
    queue_path: str | Path,
    map_path: str | Path,
    now: str | None = None,
) -> dict:
    """T-102: импортировать активные legacy-пункты как blocked-триаж.

    Legacy-очередь НЕ переписывается. Completed-пункты не импортируются и не
    получают задним числом вердикт. Активные пункты (pending/in_progress/
    owner_gated) получают T-201+ и попадают в board как blocked с вопросом:
    критерий приёмки и владелец не формализованы. Маппинг — в legacy-map.json.
    """
    queue_path = Path(queue_path)
    map_path = Path(map_path)
    raw = queue_path.read_bytes()
    source_sha = hashlib.sha256(raw).hexdigest()
    queue = json.loads(raw.decode("utf-8"))
    items = queue.get("items")
    if not isinstance(items, list):
        raise TaskProtocolError("legacy queue: items должен быть списком")
    migrated_at = now or utc_now()
    existing_map: dict = {}
    if map_path.exists():
        existing_map = json.loads(map_path.read_text(encoding="utf-8"))
        if existing_map.get("source_sha256") != source_sha:
            raise TaskProtocolError(
                "legacy queue изменилась после миграции: legacy-map.json не совпадает по sha256; "
                "новая миграция должна быть явной (не переписывать legacy/карту молча)"
            )
    mapping: dict = dict(existing_map.get("items") or {})
    used = {task.id for task in board.tasks}
    next_number = 201
    imported = 0
    already = 0
    skipped_completed = 0
    active_items = []
    for item in items:
        if not isinstance(item, dict):
            raise TaskProtocolError("legacy queue: элемент должен быть объектом")
        status = str(item.get("status", ""))
        legacy_id = str(item.get("id", "")).strip()
        if not legacy_id:
            raise TaskProtocolError("legacy queue: элемент без id")
        if status in LEGACY_ACTIVE_STATUSES:
            active_items.append(item)
        elif status == "completed":
            skipped_completed += 1
        # прочие статусы — не активны и не completed; не импортируем
    active_items.sort(key=_legacy_sort_key)
    created: list[Task] = []
    for item in active_items:
        legacy_id = str(item.get("id"))
        title = str(item.get("title", "")).strip() or f"Legacy-задача {legacy_id}"
        why = str(item.get("why", "")).strip()
        legacy_status = str(item.get("status", ""))
        mapping_entry = mapping.get(legacy_id)
        if mapping_entry is None:
            while f"T-{next_number:03d}" in used:
                next_number += 1
            task_id = f"T-{next_number:03d}"
            next_number += 1
            mapping[legacy_id] = {
                "task_id": task_id,
                "legacy_status": legacy_status,
                "title": title,
                "why": why,
                "owner": item.get("owner"),
                "impact": item.get("impact"),
                "cost": item.get("cost"),
                "tie": item.get("tie"),
            }
        else:
            task_id = str(mapping_entry.get("task_id", ""))
            if not re.fullmatch(r"T-\d{3,}", task_id):
                raise TaskProtocolError(f"legacy-map: плохой task_id для {legacy_id}: {task_id!r}")
        if any(task.id == task_id for task in board.tasks):
            already += 1
            continue
        try:
            impact = int(item.get("impact", 3))
        except (TypeError, ValueError):
            impact = 3
        impact = max(1, min(5, impact))
        cost = str(item.get("cost", "M"))
        if cost not in COSTS:
            cost = "M"
        try:
            tie = int(item.get("tie", 0))
        except (TypeError, ValueError):
            tie = 0
        question = (
            f"Legacy-задача {legacy_id} ({legacy_status}): подтвердить актуальность, владельца "
            "и критерий приёмки до взятия. Исходная причина: " + (why or "не указана")
        )
        task = Task(
            id=task_id,
            title=title,
            kind="build",
            goal=f"D-101/T-102 legacy queue: {legacy_id}",
            acceptance=(
                "Legacy-перенос: критерий приёмки не формализован; подтвердить критерий "
                "и владельца до взятия (старые completed не переписываются)."
            ),
            status="blocked",
            owner=None,
            impact=impact,
            cost=cost,
            tie=tie,
            created_at=migrated_at,
            question=question,
            trace_id=f"legacy:{legacy_id}",
            blocked_by=(),
        )
        board.tasks.append(task)
        created.append(task)
        imported += 1
        used.add(task_id)
    board.validate()
    payload = {
        "schema": LEGACY_MIGRATION_SCHEMA,
        "decision": "D-101/T-102: активные legacy-пункты импортированы как blocked-триаж; legacy не переписан; completed не импортированы и не получили вердикт задним числом",
        "source": str(queue_path),
        "source_sha256": source_sha,
        "source_updated": queue.get("updated"),
        "migrated_at": migrated_at,
        "active_statuses": list(LEGACY_ACTIVE_STATUSES),
        "skipped_statuses": ["completed"],
        "counts": {
            "legacy_items": len(items),
            "active": len(active_items),
            "imported": imported,
            "already_present": already,
            "skipped_completed": skipped_completed,
        },
        "items": mapping,
    }
    map_path.parent.mkdir(parents=True, exist_ok=True)
    temp = map_path.with_suffix(map_path.suffix + ".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(map_path)
    return payload


# ---------------------------------------------------------------------------
# T-103: очередь вопросов, попытки, stuck-guard, worklist/AGENT_STATE
# ---------------------------------------------------------------------------


@dataclass
class Question:
    id: str
    task_id: str
    question: str
    asked_by: str = "task_protocol"
    asked_at: str = field(default_factory=utc_now)
    owner: str = "owner"
    status: str = "open"
    answer: str | None = None
    answered_by: str | None = None
    answered_at: str | None = None
    # T-421: lifecycle closure for questions that became superseded / not_applicable
    closed_by: str | None = None
    closed_at: str | None = None
    close_reason: str | None = None
    # T-421: typed block reason of the task while blocked (open_question|stuck_guard|owner_decision|other)
    block_reason: str | None = None

    def validate(self) -> None:
        if not re.fullmatch(r"Q-\d{3,}", self.id):
            raise TaskProtocolError(f"question.id: ожидался Q-NNN, получено {self.id!r}")
        if not re.fullmatch(r"T-\d{3,}", self.task_id):
            raise TaskProtocolError(f"{self.id}.task_id: ожидался T-NNN")
        _text(self.question, f"{self.id}.question")
        for name in ("asked_by", "asked_at", "owner"):
            _text(getattr(self, name), f"{self.id}.{name}")
        if self.status not in QUESTION_STATUSES:
            raise TaskProtocolError(f"{self.id}.status: неизвестный статус {self.status!r}")
        if self.status == "answered":
            _text(self.answer, f"{self.id}.answer")
            _text(self.answered_by, f"{self.id}.answered_by")
            _text(self.answered_at, f"{self.id}.answered_at")
        elif self.status in ("superseded", "not_applicable"):
            # T-421: closed without an answer, but with reason + who/when.
            _text(self.closed_by, f"{self.id}.closed_by")
            _text(self.closed_at, f"{self.id}.closed_at")
            _text(self.close_reason, f"{self.id}.close_reason")
            if self.answer is not None or self.answered_by is not None or self.answered_at is not None:
                raise TaskProtocolError(f"{self.id}: {self.status} вопрос не может иметь ответ")
        else:
            if self.answer is not None or self.answered_by is not None or self.answered_at is not None:
                raise TaskProtocolError(f"{self.id}: open-вопрос не может иметь ответ")
            if self.closed_by is not None or self.closed_at is not None or self.close_reason is not None:
                raise TaskProtocolError(f"{self.id}: open-вопрос не может быть закрыт без ответа")
        for name in ("answer", "answered_by", "answered_at", "closed_by", "closed_at", "close_reason", "block_reason"):
            value = getattr(self, name)
            if value is not None:
                _text(value, f"{self.id}.{name}")
        if self.block_reason is not None and self.block_reason not in QUESTION_BLOCK_REASONS:
            raise TaskProtocolError(f"{self.id}.block_reason: неизвестный тип {self.block_reason!r}")

    def as_dict(self) -> dict:
        return {
            "id": self.id, "task_id": self.task_id, "question": self.question,
            "asked_by": self.asked_by, "asked_at": self.asked_at, "owner": self.owner,
            "status": self.status, "answer": self.answer,
            "answered_by": self.answered_by, "answered_at": self.answered_at,
            **({"closed_by": self.closed_by} if self.closed_by is not None else {}),
            **({"closed_at": self.closed_at} if self.closed_at is not None else {}),
            **({"close_reason": self.close_reason} if self.close_reason is not None else {}),
            **({"block_reason": self.block_reason} if self.block_reason is not None else {}),
        }

    @classmethod
    def from_dict(cls, data: object) -> "Question":
        if not isinstance(data, dict):
            raise TaskProtocolError("question: ожидался объект")
        return cls(
            id=str(data.get("id", "")), task_id=str(data.get("task_id", "")),
            question=str(data.get("question", "")), asked_by=str(data.get("asked_by", "task_protocol")),
            asked_at=str(data.get("asked_at", "")),
            owner=_optional_text(data.get("owner", "owner"), "question.owner"),
            status=_optional_text(data.get("status", "open"), "question.status"),
            answer=_optional_text(data.get("answer"), "question.answer") if data.get("answer") is not None else None,
            answered_by=_optional_text(data.get("answered_by"), "question.answered_by") if data.get("answered_by") is not None else None,
            answered_at=_optional_text(data.get("answered_at"), "question.answered_at") if data.get("answered_at") is not None else None,
            closed_by=_optional_text(data.get("closed_by"), "question.closed_by") if data.get("closed_by") is not None else None,
            closed_at=_optional_text(data.get("closed_at"), "question.closed_at") if data.get("closed_at") is not None else None,
            close_reason=_optional_text(data.get("close_reason"), "question.close_reason") if data.get("close_reason") is not None else None,
            block_reason=_optional_text(data.get("block_reason"), "question.block_reason") if data.get("block_reason") is not None else None,
        )


@dataclass
class QuestionQueue:
    """Очередь вопросов: записи не удаляются; ответ меняет статус."""

    path: Path | None = None
    questions: list[Question] = field(default_factory=list)

    def validate(self) -> None:
        seen: set[str] = set()
        for question in self.questions:
            question.validate()
            if question.id in seen:
                raise TaskProtocolError(f"questions: дубль id {question.id}")
            seen.add(question.id)

    @classmethod
    def load(cls, path: str | Path) -> "QuestionQueue":
        path = Path(path)
        queue = cls(path=path)
        if not path.exists():
            return queue
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError as error:
                raise TaskProtocolError(f"{path}:{lineno}: битый JSON ({error})") from error
            queue.questions.append(Question.from_dict(data))
        queue.validate()
        return queue

    def save(self, path: str | Path | None = None) -> None:
        target = Path(path) if path is not None else self.path
        if target is None:
            raise TaskProtocolError("questions: путь не задан")
        self.validate()
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_suffix(target.suffix + ".tmp")
        temp.write_text("".join(json.dumps(q.as_dict(), ensure_ascii=False) + "\n" for q in self.questions), encoding="utf-8")
        temp.replace(target)
        self.path = target

    def next_id(self) -> str:
        numbers = [int(q.id.split("-")[1]) for q in self.questions if re.fullmatch(r"Q-\d{3,}", q.id)]
        return f"Q-{max(numbers, default=0) + 1:04d}"

    def by_id(self, qid: str) -> Question:
        for question in self.questions:
            if question.id == qid:
                return question
        raise TaskProtocolError(f"нет вопроса {qid}")

    def open_for_task(self, task_id: str) -> list[Question]:
        return [q for q in self.questions if q.task_id == task_id and q.status == "open"]

    def open_questions(self) -> list[Question]:
        return [q for q in self.questions if q.status == "open"]

    def ask(self, task_id: str, text: str, owner: str = "owner", asked_by: str = "task_protocol",
            asked_at: str | None = None) -> Question:
        question = Question(
            id=self.next_id(), task_id=task_id, question=text, owner=owner,
            asked_by=asked_by, asked_at=asked_at or utc_now(),
        )
        question.validate()
        self.questions.append(question)
        if self.path is not None:
            self.save()
        return question

    def answer(self, qid: str, answer: str, by: str, at: str | None = None) -> Question:
        question = self.by_id(qid)
        if question.status != "open":
            raise TaskProtocolError(f"{qid}: вопрос уже {question.status}")
        question.answer = _text(answer, f"{qid}.answer")
        question.answered_by = _text(by, f"{qid}.answered_by")
        question.answered_at = at or utc_now()
        question.status = "answered"
        question.validate()
        if self.path is not None:
            self.save()
        return question

    def close(self, qid: str, status: str, by: str, reason: str, at: str | None = None) -> Question:
        """T-421: close an open question without an answer.

        `status` must be 'superseded' or 'not_applicable'; `reason` is a linked
        explanation (what made it obsolete / why it is not applicable) and is
        required.  Closed questions are never deleted; re-closing is rejected.
        """
        if status not in ("superseded", "not_applicable"):
            raise TaskProtocolError(f"{qid}: close статус должен быть superseded|not_applicable, получено {status!r}")
        question = self.by_id(qid)
        if question.status != "open":
            raise TaskProtocolError(f"{qid}: вопрос уже {question.status}, повторное закрытие запрещено")
        # T-421: validate on a COPY first — a rejected close must leave the open
        # question untouched (no half-closed status without reason/actor).
        from dataclasses import replace as _dc_replace
        closed = _dc_replace(question, status=status, closed_by=_text(by, f"{qid}.closed_by"),
                             closed_at=at or utc_now(), close_reason=_text(reason, f"{qid}.close_reason"))
        closed.validate()
        question.status = closed.status
        question.closed_by = closed.closed_by
        question.closed_at = closed.closed_at
        question.close_reason = closed.close_reason
        if self.path is not None:
            self.save()
        return question


@dataclass(frozen=True)
class Attempt:
    task_id: str
    owner: str
    at: str
    outcome: str
    measure: str | None = None
    note: str | None = None

    def validate(self) -> None:
        if not re.fullmatch(r"T-\d{3,}", self.task_id):
            raise TaskProtocolError(f"attempt.task_id: {self.task_id!r}")
        _text(self.owner, "attempt.owner")
        _text(self.at, "attempt.at")
        if self.outcome not in ATTEMPT_OUTCOMES:
            raise TaskProtocolError(f"attempt.outcome: {self.outcome!r}")
        if self.measure is not None:
            _text(self.measure, "attempt.measure")
        if self.note is not None:
            _text(self.note, "attempt.note")

    def as_dict(self) -> dict:
        return {"task_id": self.task_id, "owner": self.owner, "at": self.at,
                "outcome": self.outcome, "measure": self.measure, "note": self.note}

    @classmethod
    def from_dict(cls, data: object) -> "Attempt":
        if not isinstance(data, dict):
            raise TaskProtocolError("attempt: ожидался объект")
        return cls(
            task_id=str(data.get("task_id", "")), owner=_optional_text(data.get("owner", ""), "attempt.owner"),
            at=str(data.get("at", "")), outcome=str(data.get("outcome", "")),
            measure=_optional_text(data.get("measure"), "attempt.measure") if data.get("measure") is not None else None,
            note=_optional_text(data.get("note"), "attempt.note") if data.get("note") is not None else None,
        )


@dataclass
class AttemptLog:
    path: Path | None = None
    attempts: list[Attempt] = field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path) -> "AttemptLog":
        path = Path(path)
        log = cls(path=path)
        if not path.exists():
            return log
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError as error:
                raise TaskProtocolError(f"{path}:{lineno}: битый JSON ({error})") from error
            attempt = Attempt.from_dict(data)
            attempt.validate()
            log.attempts.append(attempt)
        return log

    def append(self, attempt: Attempt) -> None:
        attempt.validate()
        self.attempts.append(attempt)
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(attempt.as_dict(), ensure_ascii=False) + "\n")

    def for_task(self, task_id: str) -> list[Attempt]:
        return [a for a in self.attempts if a.task_id == task_id]


def stuck_signal(attempts: list[Attempt], window: int = STUCK_WINDOW) -> tuple[bool, str]:
    """3 последних одинаковых провала/UNKNOWN с одним и тем же измерением — стоп.

    measure=None и measure="" считаются одинаковым «нет нового числа». PASS и
    различающиеся измерения/исходы сигнал не дают.
    """
    recent = attempts[-window:]
    if len(recent) < window:
        return False, ""
    outcomes = [a.outcome for a in recent]
    if any(outcome not in FAILURE_OUTCOMES for outcome in outcomes):
        return False, ""
    if len(set(outcomes)) != 1:
        return False, ""
    measures = [("" if a.measure is None else a.measure.strip()) for a in recent]
    if len(set(measures)) != 1:
        return False, ""
    measure = measures[0] or "не указано"
    return True, (
        f"{window} одинаковых исходов {outcomes[0]} с одинаковым измерением {measure!r}: "
        "нового числа нет"
    )


def _append_jsonl(path: str | Path, payload: dict) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


def block_task(board: TaskBoard, questions: QuestionQueue, task_id: str, actor: str,
               question: str, question_owner: str = "owner",
               block_reason: str = "open_question") -> tuple[Task, Question]:
    _text(actor, "actor")
    _text(question, "question")
    _text(question_owner, "question_owner")
    if block_reason not in QUESTION_BLOCK_REASONS:
        raise TaskProtocolError(f"block_reason: неизвестный тип {block_reason!r}")
    task = board.task(task_id)
    if task.status not in ACTIVE_STATUSES:
        raise TaskProtocolError(f"{task_id}: block возможен только из активной задачи, сейчас {task.status}")
    if task.owner != actor:
        raise TaskProtocolError(f"{task_id}: block владельцем {actor!r} не совпадает с {task.owner!r}")
    previous = task.status
    task.status = "blocked"
    task.question = question.strip()
    try:
        task.validate()
        queued = questions.ask(task_id, task.question, owner=question_owner, asked_by=actor)
        queued.block_reason = block_reason
        queued.validate()
    except Exception:
        task.status = previous
        task.question = None
        raise
    board.updated_at = utc_now()
    return task, queued


def ensure_questions(board: TaskBoard, questions: QuestionQueue, asked_at: str | None = None) -> list[Question]:
    """Синхронизировать blocked-задачи с очередью; существующие вопросы не теряются."""
    added: list[Question] = []
    for task in board.tasks:
        if task.status != "blocked" or not task.question:
            continue
        if questions.open_for_task(task.id):
            continue
        added.append(questions.ask(task.id, task.question, asked_by="task_protocol", asked_at=asked_at))
    return added


def unblock_task(board: TaskBoard, questions: QuestionQueue, task_id: str, actor: str) -> Task:
    _text(actor, "actor")
    task = board.task(task_id)
    if task.status != "blocked":
        raise TaskProtocolError(f"{task_id}: unblock возможен только из blocked, сейчас {task.status}")
    open_questions = questions.open_for_task(task_id)
    if open_questions:
        ids = ", ".join(q.id for q in open_questions)
        raise TaskProtocolError(f"{task_id}: сначала ответьте на вопросы {ids}")
    if task.owner is not None and actor not in (task.owner, "owner"):
        raise TaskProtocolError(f"{task_id}: unblock владельцем {actor!r} не совпадает с {task.owner!r}")
    task.status = "open"
    task.owner = None
    task.claimed_at = None
    task.question = None
    task.validate()
    board.updated_at = utc_now()
    return task


def record_attempt(board: TaskBoard, attempts: AttemptLog, questions: QuestionQueue,
                   stuck_path: str | Path, task_id: str, owner: str, outcome: str,
                   measure: str | None = None, note: str | None = None, at: str | None = None,
                   question_owner: str = "owner") -> dict:
    task = board.task(task_id)
    if task.status not in ACTIVE_STATUSES:
        raise TaskProtocolError(f"{task_id}: attempt возможен только из активной задачи, сейчас {task.status}")
    if task.owner != owner:
        raise TaskProtocolError(f"{task_id}: attempt владельцем {owner!r} не совпадает с {task.owner!r}")
    attempt = Attempt(task_id=task_id, owner=owner, at=at or utc_now(), outcome=outcome,
                      measure=measure, note=note)
    attempt.validate()
    attempts.append(attempt)
    stuck, reason = stuck_signal(attempts.for_task(task_id))
    if not stuck:
        return {"stuck": False, "attempt": attempt.as_dict()}
    question = (
        f"Stuck-guard: {reason}. Задача остановлена после {STUCK_WINDOW} одинаковых попыток; "
        "нужен разбор, новый сигнал или изменение подхода."
    )
    task, queued = block_task(board, questions, task_id, owner, question,
                              question_owner=question_owner, block_reason="stuck_guard")
    record = {
        "task_id": task_id, "at": attempt.at, "outcome": attempt.outcome,
        "measure": attempt.measure, "reason": reason, "question_id": queued.id,
        "attempts": [a.as_dict() for a in attempts.for_task(task_id)[-STUCK_WINDOW:]],
        "analysis": "Цикл остановлен: три одинаковых исхода/измерения не дают нового сигнала.",
    }
    _append_jsonl(stuck_path, record)
    return {"stuck": True, "reason": reason, "question": queued.as_dict(),
            "attempt": attempt.as_dict(), "stuck_record": record}


def _priority(task: Task) -> tuple:
    return (-task.impact, COST_ORDER[task.cost], -task.tie, task.id)


def _rejection_reason(task: Task) -> str:
    verification = task.verification if isinstance(task.verification, dict) else {}
    acceptance = task.acceptance_record if isinstance(task.acceptance_record, dict) else {}
    text = (verification.get("note") or acceptance.get("note") or task.reason
            or task.limitations or "")
    return " ".join(str(text).split())[:300]


def _load_stuck(path: str | Path | None) -> list[dict]:
    if path is None:
        return []
    target = Path(path)
    if not target.exists():
        return []
    records = []
    for lineno, line in enumerate(target.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise TaskProtocolError(f"{target}:{lineno}: битый JSON ({error})") from error
    return records


def load_stuck(path: str | Path | None) -> list[dict]:
    """Публичное чтение append-only stuck.jsonl (для CLI/worklist)."""
    return _load_stuck(path)


def render_worklist(board: TaskBoard, questions: QuestionQueue, attempts: AttemptLog | None = None,
                    stuck_records: list[dict] | None = None) -> str:
    """Детерминированный worklist; не зависит от текущего времени."""
    attempts = attempts or AttemptLog()
    stuck_records = stuck_records or _load_stuck(None)
    closed_ids = {x.id for x in board.tasks if x.status in CLOSED_STATUSES}
    open_tasks = sorted([t for t in board.tasks if t.status == "open"
                         and t.ui_impact != "unknown" and all(
        b in closed_ids for b in t.blocked_by)], key=_priority)
    active = sorted([t for t in board.tasks if t.status in ACTIVE_STATUSES], key=lambda t: t.id)
    awaiting = sorted([t for t in board.tasks if t.status in ("submitted", "verified", "needs_revision")],
                      key=lambda t: t.id)
    rejected = sorted([t for t in board.tasks if t.status == "rejected"], key=lambda t: t.id)
    blocked = sorted([t for t in board.tasks if t.status == "blocked"], key=lambda t: t.id)
    done = sorted([t for t in board.tasks if t.status in CLOSED_STATUSES],
                  key=lambda t: (t.finished_at or "", t.id), reverse=True)
    awaiting_bit = f" awaiting: {len(awaiting)};" if awaiting else ""
    rejected_bit = f" rejected: {len(rejected)};" if rejected else ""
    lines = [
        "# WORKLIST — HERNESS",
        "",
        "<!-- Сгенерировано: python bin/task_protocol.py worklist --write. Не править вручную. -->",
        f"Доска: schema `{board.schema}`, updated_at `{board.updated_at}`.",
        "",
        "## Сводка",
        f"- всего задач: {len(board.tasks)}",
        f"- open: {sum(1 for t in board.tasks if t.status == 'open')}; "
        f"active: {len(active)};{awaiting_bit}{rejected_bit} blocked: {len(blocked)}; done: {len(done)}",
        f"- вопросов: {len(questions.questions)} (open {len(questions.open_questions())})",
        f"- stuck-записей: {len(stuck_records)}",
        "",
        "## Следующая задача (`next`)",
    ]
    nxt = board.next_task()
    if nxt is None:
        lines.append("- нет готовых open-задач.")
    else:
        lines += [f"- `{nxt.id}` — {nxt.title}", f"  - goal: {nxt.goal}", f"  - acceptance: {nxt.acceptance}"]
    lines += ["", "## Готовые к взятию (порядок `next`)", ""]
    if not open_tasks:
        lines.append("- —")
    for task in open_tasks:
        lines.append(f"- `{task.id}` · impact {task.impact} · {task.cost} · tie {task.tie} — {task.title}")
        lines.append(f"  - acceptance: {task.acceptance}")
    lines += ["", "## Активные", ""]
    if not active:
        lines.append("- —")
    for task in active:
        lines.append(f"- `{task.id}` — {task.title} · owner: {task.owner} · status: {task.status}")
    if awaiting:
        lines += ["", "## Ждут проверки/приёмки", ""]
        for task in awaiting:
            lines.append(
                f"- `{task.id}` — {task.title} · owner: {task.owner} · status: {task.status}"
            )
    if rejected:
        lines += ["", "## Отклонённые (rejected — нужна явная переочередь)", ""]
        for task in rejected:
            lines.append(
                f"- `{task.id}` — {task.title} · owner: {task.owner} · status: rejected · "
                f"verdict: {task.verdict} · rejected_at: {task.finished_at}"
            )
            lines.append(f"  - причина: {_rejection_reason(task) or '—'}")
            lines.append(
                f"  - requeue: python bin/task_protocol.py requeue <board> {task.id} "
                "--actor <lead|owner> [--note ...]"
            )
    lines += ["", "## Заблокированные и вопросы", ""]
    if not blocked:
        lines.append("- —")
    for task in blocked:
        lines.append(f"- `{task.id}` — {task.title}")
        open_q = questions.open_for_task(task.id)
        if open_q:
            for q in open_q:
                lines.append(f"  - `{q.id}` ({q.owner}, {q.status}): {q.question}")
        else:
            lines.append(f"  - вопрос не в очереди: {task.question}")
    lines += ["", "## Закрытые (последние)", ""]
    if not done:
        lines.append("- —")
    for task in done[:20]:
        lines.append(f"- `{task.id}` — {task.verdict} · {task.finished_at} — {task.title}")
    lines += ["", "## Stuck-guard", ""]
    if not stuck_records:
        lines.append("- —")
    for rec in stuck_records:
        lines.append(f"- `{rec.get('task_id')}` · {rec.get('at')} · {rec.get('outcome')} / {rec.get('measure')}: {rec.get('reason')}")
        lines.append(f"  - вопрос: `{rec.get('question_id')}`; {rec.get('analysis')}")
    lines.append("")
    return "\n".join(lines)


def render_agent_state(board: TaskBoard, questions: QuestionQueue, attempts: AttemptLog | None = None,
                       stuck_records: list[dict] | None = None) -> str:
    """Короткое состояние для агента; полный список — WORKLIST.md и questions.jsonl."""
    attempts = attempts or AttemptLog()
    stuck_records = stuck_records or []
    open_q = questions.open_questions()
    active = [t for t in board.tasks if t.status in ACTIVE_STATUSES]
    awaiting = [t for t in board.tasks if t.status in ("submitted", "verified", "needs_revision")]
    rejected = [t for t in board.tasks if t.status == "rejected"]
    blocked = [t for t in board.tasks if t.status == "blocked"]
    nxt = board.next_task()
    lines = [
        "# AGENT_STATE — HERNESS",
        "",
        "<!-- Сгенерировано: python bin/task_protocol.py worklist --write. Не править вручную. -->",
        f"Доска обновлена: `{board.updated_at}`; задач: {len(board.tasks)}; "
        f"open: {sum(1 for t in board.tasks if t.status == 'open')}; active: {len(active)}; "
        + (f"awaiting: {len(awaiting)}; " if awaiting else "")
        + (f"rejected: {len(rejected)}; " if rejected else "")
        + f"blocked: {len(blocked)}; done: {sum(1 for t in board.tasks if t.status in CLOSED_STATUSES)}; "
        f"вопросов open: {len(open_q)}; stuck: {len(stuck_records)}.",
        "",
        "## Следующий шаг",
    ]
    if nxt is None:
        lines.append("- готовых open-задач нет; см. вопросы и blocked.")
    else:
        lines += [f"- `{nxt.id}` — {nxt.title}", f"- acceptance: {nxt.acceptance}"]
    lines += ["", "## Активные", ""]
    if not active:
        lines.append("- —")
    for task in active:
        lines.append(f"- `{task.id}` — {task.title} (owner: {task.owner})")
    if awaiting:
        lines += ["", "## Ждут проверки/приёмки", ""]
        for task in awaiting:
            lines.append(f"- `{task.id}` — {task.title} (owner: {task.owner}; status: {task.status})")
    if rejected:
        lines += ["", "## Отклонённые (rejected — нужна явная переочередь)", ""]
        for task in rejected:
            lines.append(
                f"- `{task.id}` — {task.title} (owner: {task.owner}; verdict: {task.verdict}; "
                f"{_rejection_reason(task) or '—'}) — requeue: "
                f"python bin/task_protocol.py requeue <board> {task.id} --actor <lead|owner>"
            )
    lines += ["", "## Вопросы, требующие ответа", ""]
    if not open_q:
        lines.append("- —")
    for q in open_q[:20]:
        lines.append(f"- `{q.id}` · owner {q.owner} · `{q.task_id}`: {q.question}")
    if len(open_q) > 20:
        lines.append(f"- … ещё {len(open_q) - 20}; полный список — questions.jsonl и WORKLIST.md")
    lines += ["", "## Команды", "", "```bash",
              "python bin/task_protocol.py next lab/tasks/board.json",
              "python bin/task_protocol.py claim lab/tasks/board.json T-NNN --owner <agent>",
              "python bin/task_protocol.py attempt lab/tasks/board.json T-NNN --owner <agent> --outcome FAIL --measure <число>",
              "python bin/task_protocol.py finish lab/tasks/board.json T-NNN --owner <agent> --result result.json",
              "python bin/task_protocol.py questions lab/tasks/board.json --sync",
              "python bin/task_protocol.py worklist lab/tasks/board.json --write",
              "python bin/task_loop.py lab/tasks/board.json --owner <agent> --lock <lock> --executor <command>",
              "python bin/task_dispatch.py lab/tasks/board.json --max-per-agent 1",
              "python bin/lead_cycle.py --root C:/111/herness --lab C:/111/herness-lab --ui-repo C:/111/herness-ui-rs",
              "```", ""]
    return "\n".join(lines)
