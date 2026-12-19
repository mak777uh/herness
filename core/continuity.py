"""T-367 Continuity Protocol R0: verified continuation state + handoff between executors.

Pure, read-only computation over an existing task/board snapshot + ContextPack-like dicts;
no new powers, no agents, no network, no writes. Separates agent-reported from verified state,
flags stale revisions / unread comments / lease generation / unresolved side effects, returns
next_safe_action for a new executor (D-148).
"""
from __future__ import annotations
from typing import Any

def _s(v: Any) -> str:
    return "" if v is None else str(v)

def compute_continuation_state(task: dict, pack: dict | None = None, *, board_revision: int | None = None,
                                task_revision: int | None = None, lease: dict | None = None,
                                comments: list[dict] | None = None, unresolved_side_effects: list[dict] | None = None,
                                reader_id: str = "new-executor") -> dict:
    """D-148 R0: returned state is advisory JSON with explicit `blockers` (never silently green).
    `reported`: what agent claims (verdict/PASS, completed). `verified`: evidence + verification + acceptance.
    """
    pack = pack or {}
    task = task or {}
    status = _s(task.get("status"))
    verdict = _s(task.get("verdict"))
    limitations = _s(task.get("limitations"))
    evidence = task.get("evidence") or []
    has_evidence = bool(evidence) and all(isinstance(e, dict) and _s(e.get("ref")) and _s(e.get("sha256")) for e in evidence)
    verification = task.get("verification") or {}
    acceptance = task.get("acceptance_record") or {}
    verified_ok = (verification.get("ok") is True or _s(verification.get("state")).lower() in ("passed", "verified")) and bool(acceptance)
    reported_done = status in ("done", "submitted", "verified", "accepted") and verdict in ("PASS", "PARTIAL")
    blockers: list[dict] = []
    blockers += pack.get("blockers", []) if isinstance(pack.get("blockers"), list) else []
    # stale revision
    if board_revision is not None and task_revision is not None and board_revision != task_revision:
        blockers.append({"code": "stale_revision", "message": f"pack revision {task_revision} != current {board_revision}"})
    # unread comments/questions
    unread = [c for c in (comments or []) if isinstance(c, dict) and c.get("read_by", {}).get(reader_id) is False]
    if unread:
        blockers.append({"code": "unread_comments", "message": f"{len(unread)} unread comment(s) for {reader_id}"})
    # lease generation
    if isinstance(lease, dict):
        gen_pack = pack.get("lease_generation")
        if gen_pack is not None and gen_pack != lease.get("generation"):
            blockers.append({"code": "stale_lease", "message": f"lease generation {lease.get('generation')} != pack {gen_pack}"})
        if lease.get("holder") and lease.get("holder") != reader_id and not lease.get("expired"):
            blockers.append({"code": "lease_held", "message": f"lease held by {lease.get('holder')}"})
    # unresolved side effects
    if unresolved_side_effects:
        blockers.append({"code": "unresolved_side_effects", "message": f"{len(unresolved_side_effects)} unresolved side effect(s) (e.g. idempotent op receipt not committed)"})
    # failed/blocked/needs context → cannot treat as continuation-ready
    if status in ("blocked", "needs_revision", "rejected") or pack.get("termination_reason") == "blocked":
        blockers.append({"code": "blocked_or_rework", "message": f"status={status}"})
    # reported vs verified
    if reported_done and not verified_ok:
        blockers.append({"code": "unverified_completion", "message": "agent reports done but verification/acceptance missing (reported != verified)"})
    if status == "done" and not has_evidence:
        blockers.append({"code": "missing_evidence", "message": "done без evidence/ref+sha256"})
    if limitations == "" and status in ("done",):
        blockers.append({"code": "missing_limitations", "message": "done без limitations"})
    # open work from pack legal moves
    open_work = pack.get("open_work") or []
    if not isinstance(open_work, list):
        open_work = [open_work]
    # next safe action
    if any(b.get("code") == "stale_revision" for b in blockers):
        nsa = "refresh_pack_before_any_action: перечитайте ContextPack (stale revision)"
    elif any(b.get("code") in ("lease_held", "stale_lease") for b in blockers):
        nsa = "do_not_write_until_lease_resolved: не предпринимать мутаций под чужим/устаревшим lease"
    elif any(b.get("code") == "unverified_completion" for b in blockers):
        nsa = "verify_before_accept: затребовать verification/acceptance, не считать reported=PASS"
    elif any(b.get("code") in ("blocked_or_rework",) for b in blockers):
        nsa = "unblock_or_rework: разобрать причину blocked/rework"
    elif any(b.get("code") == "unre" + "ad_comments" for b in blockers):
        nsa = "read_unread_comments: прочитать непрочитанные комментарии/вопросы перед продолжением"
    elif any(b.get("code") == "unresolved_side_effects" for b in blockers):
        nsa = "reconcile_side_effects: сверить незавершённые операции/квитанции (идемпотентно) перед продолжением"
    elif blockers:
        nsa = "inspect_blockers: устранить/эскалировать зафиксированные блокеры"
    elif open_work:
        nsa = f"continue_open_work: {open_work[0] if isinstance(open_work[0], str) else 'следующий открытый шаг из ContextPack'}"
    elif reported_done and verified_ok:
        nsa = "nothing_to_continue: подтверждено verification; открытых шагов нет"
    else:
        nsa = "collect_context: открытых задач нет — получить актуальный ContextPack"
    return {
        "schema": "herness.continuity.r0",
        "task_id": task.get("id"),
        "reported": {"status": status, "verdict": verdict, "done_claim": reported_done},
        "verified": {"has_evidence": has_evidence, "verified_ok": verified_ok, "acceptance_present": bool(acceptance)},
        "open_work": open_work,
        "blockers": blockers,
        "continuation_ready": not blockers,
        "next_safe_action": nsa,
        "reader_id": reader_id,
    }
