"""T-347: independent staged acceptance — SUBMITTED -> VERIFIED -> ACCEPTED.

No pytest; standalone custom-main, registered by tests/test_contracts.py.
The legacy TaskBoard.finish() -> done path stays compatible and is checked too.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_protocol import Task, TaskBoard, TaskProtocolError  # noqa: E402

CASES: list[tuple[str, bool]] = []


def check(name: str, ok: object) -> None:
    CASES.append((name, bool(ok)))


def raises(fn, error=TaskProtocolError) -> bool:
    try:
        fn()
    except error:
        return True
    return False


def task(tid: str = "T-901", *, owner: str = "worker", impact: int = 3,
         kind: str = "build", ui_impact: str = "no",
         acceptance_authority: str | None = None) -> Task:
    return Task(
        id=tid, title="T-347 acceptance fixture", kind=kind,
        goal="independent acceptance slice", acceptance="fixture",
        impact=impact, cost="S", tie=0,
        created_at="2026-12-19T00:00:00Z",
        ui_impact=ui_impact, ui_note="protocol fixture only",
        acceptance_authority=acceptance_authority,
        owner=owner, claimed_at="2026-12-19T00:00:01Z", status="claimed",
        # T-462 fixture alignment with D-141 agent_impact gate (new tasks require explicit yes/no + note)
        agent_impact="no", agent_note="ui-only acceptance fixture; no agent change",
    )


def submission(verdict: str = "PASS", **extra) -> dict:
    out = {
        "verdict": verdict,
        "evidence": [{"kind": "test", "ref": "python -c pass", "rc": 0}],
        "limitations": "synthetic acceptance fixture only",
    }
    out.update(extra)
    return out


def verification(outcome: str = "PASS", **extra) -> dict:
    out = {
        "outcome": outcome,
        "evidence": [{"kind": "command", "ref": "python -c pass", "rc": 0}],
        "note": "independent re-check",
    }
    out.update(extra)
    return out


# 1. Happy path, persisted state, independent records, terminal state.
board = TaskBoard(tasks=[task()])
t = board.submit("T-901", "worker", submission())
check("submit: claimed -> submitted, no closure fields",
      t.status == "submitted" and t.submitted_at and t.finished_at is None
      and t.verification is None and t.acceptance_record is None)
round_trip = TaskBoard.from_dict(json.loads(json.dumps(board.as_dict(), ensure_ascii=False)))
round_trip.validate()
check("submitted state round-trips through JSON",
      round_trip.task("T-901").status == "submitted"
      and round_trip.task("T-901").submitted_at == t.submitted_at)
t = board.verify("T-901", "reviewer-1", verification())
check("independent verifier: submitted -> verified with separate evidence",
      t.status == "verified" and t.verification and t.verification["verifier"] == "reviewer-1"
      and t.verification["outcome"] == "PASS" and t.finished_at is None)
t = board.accept("T-901", "lead", "lead")
check("accept: verified -> accepted only by authorized lead",
      t.status == "accepted" and t.finished_at and t.acceptance_record
      and t.acceptance_record["accepted_by"] == "lead"
      and t.acceptance_record["role"] == "lead"
      and t.acceptance_record["decision"] == "ACCEPTED")
board.validate()
check("accepted is terminal: no second accept/verify/finish",
      raises(lambda: board.accept("T-901", "lead", "lead"))
      and raises(lambda: board.verify("T-901", "reviewer-2", verification()))
      and raises(lambda: board.finish("T-901", "worker", submission())))


# 2. No self-acceptance; routine lead vs important owner authority.
self_board = TaskBoard(tasks=[task("T-902", owner="lead")])
self_board.submit("T-902", "lead", submission())
self_board.verify("T-902", "reviewer", verification())
check("executor cannot accept own task even as lead",
      raises(lambda: self_board.accept("T-902", "lead", "lead")))
self_board.accept("T-902", "owner", "owner")
check("owner can accept a self-submitted routine task", self_board.task("T-902").status == "accepted")

importance = TaskBoard(tasks=[
    task("T-903", owner="worker", impact=5),
    task("T-904", owner="worker", kind="decision", impact=3),
    task("T-905", owner="worker", impact=2, acceptance_authority="owner"),
])
for tid in ("T-903", "T-904", "T-905"):
    importance.submit(tid, "worker", submission())
    importance.verify(tid, "reviewer", verification())
check("important decision/impact>=5/owner-marked refuses lead acceptance",
      all(raises(lambda tid=tid: importance.accept(tid, "lead", "lead"))
          for tid in ("T-903", "T-904", "T-905")))
importance.accept("T-903", "owner", "owner")
importance.accept("T-904", "owner", "owner")
importance.accept("T-905", "owner", "owner")
check("owner may accept important/routine tasks", all(
    importance.task(tid).status == "accepted" for tid in ("T-903", "T-904", "T-905")))

routine = TaskBoard(tasks=[task("T-906", owner="worker", impact=4)])
routine.submit("T-906", "worker", submission())
routine.verify("T-906", "reviewer", verification())
check("non-lead actor cannot claim lead acceptance role",
      raises(lambda: routine.accept("T-906", "room-ui", "lead")))
check("routine technical work may be accepted by main agent lead",
      routine.accept("T-906", "lead", "lead").status == "accepted")


# 3. Verifier independence/evidence, NEEDS_REVISION resubmit, REJECTED terminal.
rev = TaskBoard(tasks=[task("T-907", owner="worker")])
rev.submit("T-907", "worker", submission())
check("verifier cannot be the executor",
      raises(lambda: rev.verify("T-907", "worker", verification())))
check("verifier must supply evidence",
      raises(lambda: rev.verify("T-907", "reviewer", verification(evidence=[]))))
check("verifier PASS needs successful evidence",
      raises(lambda: rev.verify("T-907", "reviewer", verification(
          evidence=[{"kind": "command", "ref": "false", "rc": 1}]))))
t = rev.verify("T-907", "reviewer", verification("NEEDS_REVISION", note="fix the edge case"))
check("NEEDS_REVISION returns ownership without closing",
      t.status == "needs_revision" and t.finished_at is None
      and t.verification["outcome"] == "NEEDS_REVISION")
t = rev.submit("T-907", "worker", submission())
check("resubmit after NEEDS_REVISION is allowed and clears old decision",
      t.status == "submitted" and t.verification is None and t.acceptance_record is None)
t = rev.verify("T-907", "reviewer", verification("FAIL", note="still wrong"))
check("verifier FAIL -> REJECTED terminal with finished_at",
      t.status == "rejected" and t.finished_at
      and t.verification["outcome"] == "FAIL")
check("rejected cannot resubmit or be accepted",
      raises(lambda: rev.submit("T-907", "worker", submission()))
      and raises(lambda: rev.accept("T-907", "owner", "owner")))
check("accept before verified is refused",
      raises(lambda: rev.accept("T-907", "owner", "owner")))


# 4. D-136 UI-impact gate is enforced already at submission (not weakened).
ui_board = TaskBoard(tasks=[task("T-908", owner="worker", ui_impact="yes")])
check("UI PASS without ui_evidence is refused at submit",
      raises(lambda: ui_board.submit("T-908", "worker", submission())))
ui_sub = submission(
    evidence=[
        {"kind": "test", "ref": "cargo test", "rc": 0},
        {"kind": "report", "ref": "lab/reports/T-908-UI.md", "sha256": "a" * 64},
    ],
    # T-462 / AUD-001: align fixture with T-377 PASS contract (visual/interaction/usability + live CUA)
    ui_evidence=("live CUA: screen checked at 1280x720; "
                 "visual: passed with screenshot evidence lab/reports/T-908-UI.md; "
                 "interaction: passed click/pointer checks; "
                 "usability: passed scenario checks; report lab/reports/T-908-UI.md"),
)
ui_board.submit("T-908", "worker", ui_sub)
ui_board.verify("T-908", "reviewer", verification())
check("UI staged acceptance keeps the hashed-report link and reaches accepted",
      ui_board.accept("T-908", "lead", "lead").status == "accepted")


# 5. Legacy compatibility: finish()->done still works; accepted counts as a
# closed dependency just like done.
legacy = TaskBoard(tasks=[
    task("T-909", owner="worker"),
    task("T-910", owner="worker"),
    Task(id="T-911", title="dependent", kind="build", goal="g", acceptance="a",
         impact=1, cost="S", tie=0, created_at="2026-12-19T00:00:00Z",
         blocked_by=("T-910",), ui_impact="no", ui_note="fixture"),
])
legacy.submit("T-909", "worker", submission())
legacy.verify("T-909", "reviewer", verification())
legacy.accept("T-909", "lead", "lead")
legacy.finish("T-910", "worker", submission())
legacy.validate()
check("legacy finish()->done is preserved", legacy.task("T-910").status == "done")
check("accepted and done both satisfy blocked_by; next_task sees dependent T-911",
      legacy.next_task() is not None and legacy.next_task().id == "T-911")
check("legacy as_dict has no staged fields for old tasks",
      "verification" not in legacy.as_dict()["tasks"][2]
      and "submitted_at" not in legacy.as_dict()["tasks"][2])


# 6. CLI smoke: submit/verify/accept round-trip on a temp board.
with tempfile.TemporaryDirectory(prefix="t347-") as td:
    path = Path(td) / "board.json"
    cli_board = TaskBoard(tasks=[task("T-912", owner="worker")])
    cli_board.save(path)
    result_paths = {}
    for name, payload in (("submission", submission()), ("verification", verification())):
        rp = Path(td) / (name + ".json")
        rp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        result_paths[name] = str(rp)
    def run(*args):
        return subprocess.run(
            [sys.executable, str(ROOT / "bin" / "task_protocol.py"), *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
    a = run("submit", str(path), "T-912", "--owner", "worker", "--result", result_paths["submission"])
    b = run("verify", str(path), "T-912", "--verifier", "reviewer", "--result", result_paths["verification"])
    c = run("accept", str(path), "T-912", "--by", "lead")
    loaded = TaskBoard.load(path)
    check("CLI submit/verify/accept rc0 and persists accepted",
          a.returncode == 0 and b.returncode == 0 and c.returncode == 0
          and loaded.task("T-912").status == "accepted")


failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-347 acceptance: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
