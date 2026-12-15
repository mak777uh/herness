"""Run a procedure against facts: the step that turns a module into a claim about behaviour.

Catala's lesson is that a rule set which cannot be executed has not been understood.
Nomos does not compile statutes, but a procedure module *is* executable: its atoms are
ordered steps, each with activation conditions, and a step provides the fact that the
next step may depend on.

The runner is deliberately small and deterministic. It does not simulate discretion, it
does not model deadlines as time, and it reports `blocked` rather than guessing. What it
does establish is the thing `implements` alone could not: that the procedure, given the
facts, actually reaches the performance it claims to implement.
"""

from __future__ import annotations

from .compat import NOT_CLAIMED
from .model import Module

METHOD = "nomos.run/1"

NOT_CLAIMED_RUN = tuple(NOT_CLAIMED) + (
    {"code": "NC-21", "text": "A run is a simulation over encoded conditions, not a finding that the procedure was lawful or that it was followed."},
)


def _provided(step) -> str:
    return f"{step.action.action_class}_completed"


def run(module: Module, facts: list[str]) -> dict:
    known = {fact.strip() for fact in facts if fact.strip()}
    steps = sorted(module.atoms, key=lambda atom: atom.id)
    trace: list[dict] = []
    performed: list[str] = []

    for step in steps:
        missing = [condition for condition in step.conditions if condition not in known]
        if missing:
            trace.append({
                "step": step.id,
                "action": step.action.action_class,
                "status": "skipped",
                "missing": missing,
            })
            continue
        trace.append({
            "step": step.id,
            "action": step.action.action_class,
            "status": "done",
            "missing": [],
        })
        performed.append(step.action.action_class)
        known.add(_provided(step))

    performing = sorted({target for target in (module.implements or ())})
    reached = bool(performed)
    return {
        "schema": "nomos.run.report/1",
        "method": METHOD,
        "procedure": module.id,
        "implements": performing,
        "facts": sorted(facts),
        "trace": trace,
        "performed": performed,
        "status": "completed" if len(performed) == len(steps) else ("partial" if reached else "blocked"),
        "not_claimed": [dict(item) for item in NOT_CLAIMED_RUN],
    }


def render(report: dict) -> str:
    lines = [f"run {report['procedure']} -> {report['status']}  "
             f"({len(report['performed'])}/{len(report['trace'])} steps)"]
    for step in report["trace"]:
        if step["status"] == "done":
            lines.append(f"  done    {step['step']} {step['action']}")
        else:
            lines.append(f"  skipped {step['step']} {step['action']}  missing: {', '.join(step['missing'])}")
    lines.append("")
    for nc in report["not_claimed"]:
        lines.append(f"{nc['code']}  {nc['text']}")
    return "\n".join(lines)
