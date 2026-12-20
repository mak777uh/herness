"""T-347 loop slice: task_loop staged contour submit→verify→accept.

Проверяет, что run_loop больше не закрывает задачу через legacy finish():
вердикт executor становится submit, независимый verifier-executor проводит
verify, lead принимает только рутинную работу, owner-authority остаётся
verified, NEEDS_REVISION возвращается в бюджет попыток, ошибки verifier —
fail-closed стоп.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_loop import LoopError, LoopPaths, run_loop  # noqa: E402
from core.task_protocol import Task, TaskBoard  # noqa: E402

CASES = []


def check(name, ok):
    CASES.append((name, bool(ok)))


def fixture(td, impact=1, kind="build", authority=None):
    root = Path(td)
    kwargs = {}
    if authority is not None:
        kwargs["acceptance_authority"] = authority
    task = Task(id="T-001", title="staged", kind=kind, goal="g", acceptance="a",
                impact=impact, cost="S", tie=0, created_at="2026-12-20T00:00:00Z",
                ui_impact="no", ui_note="fx", **kwargs)
    TaskBoard(tasks=[task]).save(root / "board.json")
    paths = LoopPaths(board=root / "board.json", questions=root / "q.jsonl",
                      attempts=root / "a.jsonl", stuck=root / "s.jsonl",
                      out_dir=root, lock=root / "l.lock")
    return root, paths


EXECUTOR_PASS = lambda c: {"verdict": "PASS",  # noqa: E731
                           "evidence": [{"kind": "command", "ref": "fake", "rc": 0}],
                           "limitations": "fx"}
VERIFIER_PASS = lambda c: {"outcome": "PASS",  # noqa: E731
                           "evidence": [{"kind": "command", "ref": "pytest", "rc": 0}]}


# 1. Full contour: submit → verify PASS → lead accept (routine impact).
with tempfile.TemporaryDirectory() as td:
    root, paths = fixture(td)
    seen = {}

    def verifier(context):
        seen.update(context)
        return VERIFIER_PASS(context)

    report = run_loop(paths, "worker-1", EXECUTOR_PASS, max_tasks=1,
                      max_attempts=3, verifier=verifier)
    task = TaskBoard.load(root / "board.json").task("T-001")
    check("staged PASS: accepted, verification+acceptance records stored",
          task.status == "accepted"
          and task.verification and task.verification["outcome"] == "PASS"
          and task.verification["verifier"] == "verifier"
          and task.acceptance_record and task.acceptance_record["decision"] == "ACCEPTED"
          and task.acceptance_record["role"] == "lead"
          and report.finished[0]["status"] == "accepted")
    check("verifier got independent context: role=verifier, submission packet",
          seen.get("role") == "verifier" and seen.get("owner") == "verifier"
          and (seen.get("submission") or {}).get("verdict") == "PASS")

# 2. No verifier: honest submit-only parking, no self-close.
with tempfile.TemporaryDirectory() as td:
    root, paths = fixture(td)
    report = run_loop(paths, "worker-1", EXECUTOR_PASS, max_tasks=1, max_attempts=3)
    task = TaskBoard.load(root / "board.json").task("T-001")
    check("no verifier: submitted (not done), no acceptance",
          task.status == "submitted" and task.verification is None
          and task.acceptance_record is None
          and report.finished[0]["status"] == "submitted")

# 3. Owner authority (impact>=5): verified stays, lead cannot accept.
with tempfile.TemporaryDirectory() as td:
    root, paths = fixture(td, impact=5)
    report = run_loop(paths, "worker-1", EXECUTOR_PASS, max_tasks=1,
                      max_attempts=3, verifier=VERIFIER_PASS)
    task = TaskBoard.load(root / "board.json").task("T-001")
    check("impact>=5: verified awaits owner, acceptance_record empty",
          task.status == "verified" and task.acceptance_record is None
          and report.finished[0]["status"] == "verified")

# 4. Explicit owner-marked routine task also stays verified.
with tempfile.TemporaryDirectory() as td:
    root, paths = fixture(td, authority="owner")
    run_loop(paths, "worker-1", EXECUTOR_PASS, max_tasks=1,
             max_attempts=3, verifier=VERIFIER_PASS)
    task = TaskBoard.load(root / "board.json").task("T-001")
    check("acceptance_authority=owner: stays verified", task.status == "verified")

# 5. NEEDS_REVISION returns to attempt budget; second submit can pass.
with tempfile.TemporaryDirectory() as td:
    root, paths = fixture(td)
    calls = {"n": 0}

    def flaky_verifier(context):
        calls["n"] += 1
        if calls["n"] == 1:
            return {"outcome": "NEEDS_REVISION",
                    "evidence": [{"kind": "report", "ref": "r", "sha256": "a" * 64}],
                    "note": "add missing test"}
        return VERIFIER_PASS(context)

    report = run_loop(paths, "worker-1", EXECUTOR_PASS, max_tasks=1,
                      max_attempts=3, verifier=flaky_verifier)
    task = TaskBoard.load(root / "board.json").task("T-001")
    check("NEEDS_REVISION: retried within budget, final accepted",
          calls["n"] == 2 and task.status == "accepted"
          and any(a.get("measure") == "needs-revision" for a in report.attempts))

# 6. NEEDS_REVISION at last attempt parks as needs_revision (no infinite loop).
with tempfile.TemporaryDirectory() as td:
    root, paths = fixture(td)
    nr = lambda c: {"outcome": "NEEDS_REVISION",  # noqa: E731
                    "evidence": [{"kind": "report", "ref": "r", "sha256": "a" * 64}],
                    "note": "still bad"}
    report = run_loop(paths, "worker-1", EXECUTOR_PASS, max_tasks=1,
                      max_attempts=1, verifier=nr)
    task = TaskBoard.load(root / "board.json").task("T-001")
    check("NEEDS_REVISION budget exhausted: parks needs_revision",
          task.status == "needs_revision" and report.finished[0]["status"] == "needs_revision")

# 7. Verifier FAIL -> rejected, terminal for the run.
with tempfile.TemporaryDirectory() as td:
    root, paths = fixture(td)
    vf = lambda c: {"outcome": "FAIL",  # noqa: E731
                    "evidence": [{"kind": "report", "ref": "r", "sha256": "b" * 64}],
                    "note": "evidence contradicts claim"}
    report = run_loop(paths, "worker-1", EXECUTOR_PASS, max_tasks=1,
                      max_attempts=3, verifier=vf)
    task = TaskBoard.load(root / "board.json").task("T-001")
    check("verifier FAIL: rejected with note",
          task.status == "rejected"
          and task.verification["outcome"] == "FAIL"
          and task.verification["note"] == "evidence contradicts claim")

# 8. Verifier infra error -> fail-closed stop, task stays submitted.
with tempfile.TemporaryDirectory() as td:
    root, paths = fixture(td)

    def broken_verifier(context):
        return {"action": "error", "error": "verifier timeout"}

    report = run_loop(paths, "worker-1", EXECUTOR_PASS, max_tasks=1,
                      max_attempts=3, verifier=broken_verifier)
    task = TaskBoard.load(root / "board.json").task("T-001")
    check("verifier error: stop_reason=verify_error, task submitted",
          report.stop_reason == "verify_error" and task.status == "submitted"
          and report.finished[0].get("verify_error"))

# 9. Invalid verifier outcome -> verify_error, not a silent pass.
with tempfile.TemporaryDirectory() as td:
    root, paths = fixture(td)
    bad = lambda c: {"outcome": "MAYBE", "evidence": []}  # noqa: E731
    report = run_loop(paths, "worker-1", EXECUTOR_PASS, max_tasks=1,
                      max_attempts=3, verifier=bad)
    task = TaskBoard.load(root / "board.json").task("T-001")
    check("invalid verifier outcome: verify_error, submitted",
          report.stop_reason == "verify_error" and task.status == "submitted")

# 10. verifier_actor == owner refused upfront.
with tempfile.TemporaryDirectory() as td:
    root, paths = fixture(td)
    try:
        run_loop(paths, "worker-1", EXECUTOR_PASS, max_tasks=1,
                 verifier=VERIFIER_PASS, verifier_actor="worker-1")
        check("verifier_actor==owner refused", False)
    except LoopError:
        check("verifier_actor==owner refused", True)

# 11. auto_accept=False leaves verified even for routine work.
with tempfile.TemporaryDirectory() as td:
    root, paths = fixture(td)
    run_loop(paths, "worker-1", EXECUTOR_PASS, max_tasks=1,
             max_attempts=3, verifier=VERIFIER_PASS, auto_accept=False)
    task = TaskBoard.load(root / "board.json").task("T-001")
    check("auto_accept=False: verified, no acceptance_record",
          task.status == "verified" and task.acceptance_record is None)

# 12. Legacy finish() still available on board (compat), loop never calls it.
with tempfile.TemporaryDirectory() as td:
    root, paths = fixture(td)
    board = TaskBoard.load(root / "board.json")
    board.claim("T-001", "worker-1")
    board.finish("T-001", "worker-1", {"verdict": "PASS",
                                       "evidence": [{"kind": "command", "ref": "x", "rc": 0}],
                                       "agent_impact": "no", "agent_note": "не влияет",
                                       "limitations": "fx"})
    check("legacy board.finish unchanged (done)", board.task("T-001").status == "done")

# 13. T-353 opt-in lease: claim несёт lease-поля, heartbeat продлевает,
#     задача проходит staged-контур до accepted.
import time  # noqa: E402

with tempfile.TemporaryDirectory() as td:
    root, paths = fixture(td)
    seen_lease = {}

    def slow_executor(context):
        if context.get("attempt") == 1:
            return {"action": "attempt", "outcome": "FAIL",
                    "measure": "wait", "note": "retry once"}
        return EXECUTOR_PASS(context)

    report = run_loop(paths, "worker-1", slow_executor, max_tasks=1,
                      max_attempts=3, verifier=VERIFIER_PASS, lease_ttl=3600)
    task = TaskBoard.load(root / "board.json").task("T-001")
    check("lease_ttl: accepted + lease fields present (generation>=1)",
          task.status == "accepted"
          and (task.lease_generation or 0) >= 1
          and task.lease_owner == "worker-1"
          and task.lease_until and task.heartbeat_at)

# 14. Истёкший lease останавливает цикл (stop_reason=lease_expired),
#     задача остаётся claimed с просроченным lease для явного reap.
with tempfile.TemporaryDirectory() as td:
    root, paths = fixture(td)

    def sleepy_executor(context):
        time.sleep(1.2)
        return {"action": "attempt", "outcome": "FAIL",
                "measure": "slow", "note": "still working"}

    report = run_loop(paths, "worker-1", sleepy_executor, max_tasks=1,
                      max_attempts=3, lease_ttl=1)
    task = TaskBoard.load(root / "board.json").task("T-001")
    check("expired lease: stop_reason=lease_expired, task stays claimed",
          report.stop_reason == "lease_expired"
          and task.status == "claimed"
          and task.lease_until is not None
          and report.attempts[-1].get("outcome") == "lease_expired")

# 15. Невалидный lease_ttl отклоняется до старта.
with tempfile.TemporaryDirectory() as td:
    root, paths = fixture(td)
    try:
        run_loop(paths, "worker-1", EXECUTOR_PASS, max_tasks=1, lease_ttl=0)
        check("lease_ttl=0 refused", False)
    except LoopError:
        check("lease_ttl=0 refused", True)

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-347 loop staged: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
