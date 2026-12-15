"""Stacks: a set of modules assembled for a territory, plus its lockfile.

A stack is the product's central object: *this* selection of modules, checked
together, frozen at a digest, so that a later rating or audit can point at
exactly what was assembled. The lockfile is generated, never hand-edited
(``C7_STACK_LOCK_MISMATCH``).
"""

from __future__ import annotations

import json
from pathlib import Path

from . import refusals
from .canonical import digest as _digest
from .compat import check_modules
from .jsonschema_lite import validate as js_validate
from .store import Registry, load_schema

MODES = ("compose", "compare", "audit")


class StackError(ValueError):
    def __init__(self, message: str, code: str = "C7_STACK_MODULE_UNKNOWN"):
        super().__init__(message)
        self.code = code


def load_stack(path: str | Path) -> dict:
    with Path(path).open("r", encoding="utf-8") as fh:
        raw = json.load(fh)
    errors = js_validate(raw, load_schema("stack.schema.json"))
    if errors:
        raise StackError(f"stack does not match its schema: {errors[0]['message']}", "C1_SCHEMA_INVALID")
    return raw


def check_stack(raw: dict, registry: Registry, strict: bool = False, include_inactive: bool = False) -> tuple[dict, dict]:
    """Return ``(report, lock)`` for a stack."""
    module_ids = [str(m) for m in raw.get("modules", [])]
    if not module_ids:
        raise StackError("stack contains no modules", "C7_STACK_EMPTY")

    missing = [mid for mid in module_ids if registry.get(mid) is None]
    if missing:
        raise StackError(f"unknown modules: {', '.join(sorted(missing))}", "C7_STACK_MODULE_UNKNOWN")

    origin = raw.get("origin") or {"policy": "single_order"}
    report = check_modules(registry, module_ids, origin, include_inactive=include_inactive)
    report["stack"] = {
        "id": raw.get("id"),
        "title": raw.get("title", ""),
        "mode": raw.get("mode", "compose"),
        "target": raw.get("target", {}),
        "origin": origin,
    }
    report["registry_digest"] = registry.digest
    if strict:
        for f in report["findings"]:
            if f["verdict"] == "RESOLVED":
                f["severity"] = "warning"

    lock = {
        "schema": "nomos.lock/1",
        "stack": raw.get("id"),
        "registry_digest": registry.digest,
        "modules": [
            {
                "id": mid,
                "uid": registry.get(mid).uid,
                "digest": registry.get(mid).digest,
            }
            for mid in sorted(module_ids)
        ],
        "report_sha256": _digest(report),
        "not_claimed": [dict(x) for x in report["not_claimed"]],
    }
    return report, lock


def verify_lock(path: str | Path, lock: dict) -> list[dict]:
    """Compare a committed lockfile with a rebuild, byte for byte.

    A generated artifact that is never re-checked is a wish, not a contract: the
    lock could be hand-edited, or could have been written against a registry that
    has since moved. LexSpec's cross-audit note of 2026-11-06 found exactly this.
    """
    from . import refusals

    committed = json.loads(Path(path).read_text(encoding="utf-8"))
    findings: list[dict] = []
    for key in sorted(set(committed) | set(lock)):
        if committed.get(key) == lock.get(key):
            continue
        findings.append(refusals.finding(
            "C7_STACK_LOCK_MISMATCH",
            f"{Path(path).name}: {key}",
            str(lock.get(key))[:120],
            str(committed.get(key))[:120],
        ))
    return findings


def write_json(path: str | Path, payload: dict) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2, sort_keys=True)
        fh.write("\n")


def human_summary(report: dict) -> str:
    c = report["counts"]
    lines = [
        f"stack:   {report['stack']['id']} ({report['stack']['mode']})",
        f"modules: {c['modules']}  atoms: {c['atoms']}  pairs checked: {c['pairs_checked']}",
        f"verdict: {report['verdict']}   assembly: {report['assembly']}",
        f"findings: {c['findings']} (conflicts {c['conflicts']}, resolved {c['resolved']}, undetermined {c['undetermined']})",
    ]
    for f in report["findings"]:
        lines.append(f"  [{f['severity']:>8}] {f['verdict']:<13} {f['a']}  <->  {f['b']}")
        lines.append(f"             {f['reason']}")
        if f.get("resolution"):
            r = f["resolution"]
            lines.append(f"             rule={r['rule']} winner={r['winner']} basis={r['basis']}")
    if report["gaps"]:
        lines.append(f"gaps: {len(report['gaps'])}")
        for g in report["gaps"]:
            lines.append(f"  [{g['code']}] {g['subject']}: {g['expected']} -> {g['observed']}")
    lines.append("not claimed:")
    for nc in report["not_claimed"]:
        lines.append(f"  {nc['code']}  {nc['text']}")
    return "\n".join(lines)
