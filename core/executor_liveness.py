"""Pure liveness classifier for executor claims (OLD-001 shared-state caution).

A task shown as `claimed` only says a lock was taken; it is NOT evidence that a
subagent turn is actually running (DSH subagents are non-resident between lead
wakes) or that progress happened. This helper classifies each active claim using
optional attempt/result observation timestamps supplied by the caller. It never
touches the network, never sends DSH messages and never changes claims.

States:
  "dead"        claimed but no attempt/result observation for the task, or the
                only observation is older than stale_seconds
  "active"      claimed and a recent observation (< stale_seconds) exists
  "idle"        no claim on the task
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class LivenessVerdict:
    task_id: str
    owner: str | None
    status: str                 # claimed|running|other
    liveness: str               # active|dead|idle
    last_observation: str | None
    age_seconds: float | None
    reason: str


def _parse_ts(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(timezone.utc)


def classify_claim(*, task_id: str, status: str, owner: str | None, claimed_at: str | None,
                   observations: list[str] | None, now: str,
                   stale_seconds: float = 3600.0) -> LivenessVerdict:
    """Classify one claim from caller-supplied local observation timestamps only.

    `observations` are timestamps of real evidence of work on this task (e.g.
    attempt log entries or completed result files), NOT claim creation time.
    """
    if status not in ("claimed", "running"):
        return LivenessVerdict(task_id, owner, status, "idle", None, None, "not_claimed")
    now_dt = _parse_ts(now)
    if now_dt is None:
        return LivenessVerdict(task_id, owner, status, "dead", None, None, "invalid_now")
    parsed = sorted(t for t in (_parse_ts(x) for x in (observations or [])) if t is not None)
    if not parsed:
        return LivenessVerdict(task_id, owner, status, "dead", None, None,
                               "no_attempt_or_result_observed: claim is not proof of execution")
    last = parsed[-1]
    age = (now_dt - last).total_seconds()
    stamp = last.strftime("%Y-%m-%dT%H:%M:%SZ")
    if age < 0:
        return LivenessVerdict(task_id, owner, status, "active", stamp, age, "observation_is_in_future")
    if age >= stale_seconds:
        return LivenessVerdict(task_id, owner, status, "dead", stamp, age, "last_observation_stale")
    return LivenessVerdict(task_id, owner, status, "active", stamp, age, "recent_observation")


def summarize_claims(tasks: list[object], *, observations_by_task: dict[str, list[str]], now: str,
                     stale_seconds: float = 3600.0) -> dict:
    """Return aggregate counts + per-task verdicts for claimed/running tasks."""
    out = []
    for task in tasks:
        status = getattr(task, "status", None)
        owner = getattr(task, "owner", None)
        tid = getattr(task, "id", None)
        if status not in ("claimed", "running"):
            continue
        v = classify_claim(task_id=str(tid), status=str(status), owner=owner,
                           claimed_at=getattr(task, "claimed_at", None),
                           observations=observations_by_task.get(tid, []), now=now,
                           stale_seconds=stale_seconds)
        out.append(v.__dict__)
    counts = {"active": sum(x["liveness"] == "active" for x in out),
              "dead": sum(x["liveness"] == "dead" for x in out),
              "claimed_total": len(out)}
    return {"at": now, "counts": counts, "claims": out}
