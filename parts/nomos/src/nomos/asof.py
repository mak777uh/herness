"""Applicability as of a date: which rules were in force for an event?

Temporal questions are not a detail. A model asked about an old fact pattern tends to
apply the newest rule (Prior et al., *Asking For An Old Friend*, arXiv:2605.23497);
the same failure exists in a corpus with `valid_from`/`valid_to` if nobody filters.

`nomos asof` filters the modules of a stack by the date of the facts and checks the
filtered stack. Modules with no dates are kept and flagged: "unknown" is not "always
in force", and the report says so.
"""

from __future__ import annotations

from .compat import NOT_CLAIMED, check_modules
from .model import Module

METHOD = "nomos.asof/1"

NOT_CLAIMED_ASOF = tuple(NOT_CLAIMED) + (
    {"code": "NC-17", "text": "Modules without dates are kept and listed: absence of a date is not evidence that the rule applied."},
)


def applicability(module: Module, date: str) -> tuple[bool, str]:
    if module.status == "repealed" and not module.valid_to:
        return False, "status is repealed"
    if module.valid_from and module.valid_from > date:
        return False, f"not in force until {module.valid_from}"
    if module.valid_to and module.valid_to < date:
        return False, f"repealed on {module.valid_to}"
    if not module.valid_from and not module.valid_to:
        return True, "no dates: kept, applicability unproven"
    return True, f"in force on {date}"


def _one_edition_per_work(kept: list[str], registry, excluded: list[dict]) -> list[str]:
    """If several editions of one work are in force, only the latest is the rule.

    The overlap itself is a corpus defect (`C1_EDITION_OVERLAP` at validation),
    but the query still has to answer, and inventing two rules would be worse than
    picking the later edition and saying so.
    """
    by_work: dict[str, list] = {}
    for module_id in kept:
        module = registry.get(module_id)
        by_work.setdefault(module.work_id, []).append(module)
    chosen: list[str] = []
    for work_id, modules in by_work.items():
        if len(modules) == 1:
            chosen.append(modules[0].id)
            continue
        modules.sort(key=lambda m: (m.valid_from or "", m.id))
        winner = modules[-1]
        chosen.append(winner.id)
        for module in modules[:-1]:
            excluded.append({"id": module.id, "reason": f"superseded edition of {work_id} by {winner.id}"})
    order = {module_id: index for index, module_id in enumerate(kept)}
    return sorted(chosen, key=lambda module_id: order[module_id])


def check_as_of(stack_raw: dict, registry, date: str) -> dict:
    kept: list[str] = []
    excluded: list[dict] = []
    undated: list[str] = []
    for module_id in stack_raw["modules"]:
        module = registry.get(module_id)
        if module is None:
            excluded.append({"id": module_id, "reason": "unknown module"})
            continue
        applies, reason = applicability(module, date)
        if applies:
            kept.append(module_id)
            if not module.valid_from and not module.valid_to:
                undated.append(module_id)
        else:
            excluded.append({"id": module_id, "reason": reason})

    if not kept:
        from .stack import StackError

        raise StackError(f"no module was in force on {date}", "C7_STACK_EMPTY")

    kept = _one_edition_per_work(kept, registry, excluded)

    origin = stack_raw.get("origin") or {"policy": "single_order"}
    report = check_modules(registry, kept, origin)
    report["schema"] = "nomos.asof.report/1"
    report["method"] = METHOD
    report["as_of"] = date
    report["kept"] = kept
    report["excluded"] = excluded
    report["undated"] = undated
    report["not_claimed"] = [dict(x) for x in NOT_CLAIMED_ASOF]
    return report


def render(report: dict) -> str:
    lines = [
        f"as of {report['as_of']}: {len(report['kept'])} modules in force, {len(report['excluded'])} excluded",
        f"verdict: {report['verdict']}",
    ]
    for entry in report["excluded"]:
        lines.append(f"  excluded {entry['id']}: {entry['reason']}")
    if report["undated"]:
        lines.append("  undated (kept, applicability unproven): " + ", ".join(report["undated"]))
    lines.append("")
    for nc in report["not_claimed"]:
        lines.append(f"{nc['code']}  {nc['text']}")
    return "\n".join(lines)
