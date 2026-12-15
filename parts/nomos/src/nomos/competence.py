"""Competence: was the enacting authority entitled to enact this module?

A stack can be logically consistent and legally stillborn: the norms may not
conflict, and the body that enacted one of them may have had no power to do so.
This module separates that question from compatibility. It answers with three
verdicts, because "no basis found" is not "no basis exists":

* ``authorized`` — the authority is in the register and its competence covers
  the instrument, jurisdiction and domain of the module;
* ``unauthorized`` — the authority exists but the act is outside its competence;
* ``undetermined`` — the module names no authority, or the authority is unknown.

The register is declared, not inferred: ``corpus/_authorities.json``.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import refusals
from .store import ROOT

REGISTER = ROOT / "corpus" / "_authorities.json"


def load_authorities(path: Path | None = None) -> dict:
    path = REGISTER if path is None else path
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema") != "nomos.authorities/1":
        raise ValueError(f"{path}: expected schema nomos.authorities/1")
    return {entry["id"]: entry for entry in payload["authorities"]}


def evaluate_module(module, authorities: dict) -> dict:
    authority_id = getattr(module, "enacting_authority", None)
    basis = getattr(module, "competence_basis", None)

    if not authority_id:
        return {"module": module.id, "verdict": "undetermined", "authority": None,
                "reason": "no enacting authority declared"}
    authority = authorities.get(authority_id)
    if authority is None:
        return {"module": module.id, "verdict": "undetermined", "authority": authority_id,
                "reason": "authority is not in the register"}

    if module.instrument not in authority.get("instruments", []):
        return {"module": module.id, "verdict": "unauthorized", "authority": authority_id,
                "reason": f"{authority_id} may enact {authority.get('instruments')}, not {module.instrument}"}

    if authority.get("jurisdiction") not in ("*", module.jurisdiction):
        return {"module": module.id, "verdict": "unauthorized", "authority": authority_id,
                "reason": f"{authority_id} has jurisdiction {authority.get('jurisdiction')}, module is {module.jurisdiction}"}

    domains = authority.get("domains", [])
    if "*" not in domains and not (set(module.tags) & set(domains)):
        return {"module": module.id, "verdict": "unauthorized", "authority": authority_id,
                "reason": f"domain {sorted(module.tags)} is outside {domains}"}

    reason = "declared competence" if authority.get("basis") == "self-declared" else f"basis: {authority.get('basis')}"
    if basis:
        reason = f"{reason} ({basis})"
    return {"module": module.id, "verdict": "authorized", "authority": authority_id, "reason": reason}


def evaluate(registry, modules=None) -> dict:
    authorities = load_authorities()
    modules = list(registry.modules) if modules is None else list(modules)
    rows = [evaluate_module(module, authorities) for module in modules]
    counts = {name: sum(1 for row in rows if row["verdict"] == name)
              for name in ("authorized", "unauthorized", "undetermined")}
    return {
        "schema": "nomos.competence.report/1",
        "authorities": len(authorities),
        "counts": counts,
        "rows": rows,
    }


def findings(report: dict) -> list[dict]:
    out = []
    for row in report["rows"]:
        if row["verdict"] == "unauthorized":
            out.append(refusals.finding("C8_COMPETENCE_UNAUTHORIZED", row["module"],
                                        "an act within the authority's competence", row["reason"]))
        elif row["verdict"] == "undetermined":
            out.append(refusals.finding("C8_COMPETENCE_UNDETERMINED", row["module"],
                                        "a declared enacting authority", row["reason"]))
    return out


def render(report: dict) -> str:
    counts = report["counts"]
    lines = [f"competence: {counts['authorized']} authorized, {counts['unauthorized']} unauthorized, "
             f"{counts['undetermined']} undetermined ({report['authorities']} authorities)"]
    for row in report["rows"]:
        if row["verdict"] != "authorized":
            lines.append(f"  {row['verdict']:<12} {row['module']}: {row['reason']}")
    return "\n".join(lines)
