"""Provenance: who made this reading, from what, and which checks it passed.

PROV-O (W3C) separates three things that a file often conflates: the **entity**
(the artifact), the **activity** that produced it, and the **agent** responsible.
A module's `extraction` block already carries the agent and the date; this module
turns the corpus into a graph with those three node types and checks that no module
is an orphan — an artifact nobody claims to have produced is not evidence.

The check is deliberately small. It does not prove that the agent existed, that the
review happened, or that the reading is right. It proves that the corpus does not
contain an anonymous module, which is the one provenance claim a repository can
verify about itself.
"""

from __future__ import annotations

from . import refusals
from .canonical import sha256_hex

METHOD = "nomos.provenance/1"
GRAPH_SCHEMA = "nomos.provenance.graph/1"


def _source_node(source) -> dict:
    return {
        "id": source.id,
        "type": "entity",
        "url": getattr(source, "url", None),
        "kind": getattr(source, "kind", None),
        "retrieved_at": getattr(source, "retrieved_at", None),
        "text_sha256": getattr(source, "text_sha256", None) or getattr(source, "doc_sha256", None),
        "licence": getattr(source, "licence", None),
    }


def graph(registry) -> dict:
    entities: list[dict] = []
    activities: list[dict] = []
    agents: dict[str, dict] = {}

    for source in sorted(registry.sources.values(), key=lambda s: s.id):
        entities.append(_source_node(source))

    for module in registry.modules:
        entities.append({
            "id": module.digest,
            "type": "entity",
            "subtype": "module",
            "module": module.id,
            "work_id": module.work_id,
            "edition": module.edition,
            "locator": module.locator,
            "source": module.source,
            "eli": module.eli,
        })
        extraction = dict(module.extraction or {})
        agent_id = extraction.get("by") or ""
        activity_id = "act:" + sha256_hex(module.id.encode("utf-8"))[:16]
        activities.append({
            "id": activity_id,
            "type": extraction.get("method", "manual"),
            "agent": agent_id or None,
            "date": extraction.get("date"),
            "reviewed_by": extraction.get("reviewed_by"),
            "used": [module.source, module.locator],
            "generated": module.digest,
        })
        if agent_id:
            agents.setdefault(agent_id, {"id": agent_id, "type": "agent"})

    return {
        "schema": GRAPH_SCHEMA,
        "method": METHOD,
        "entities": entities,
        "activities": activities,
        "agents": sorted(agents.values(), key=lambda a: a["id"]),
        "counts": {
            "entities": len(entities),
            "modules": len(registry.modules),
            "activities": len(activities),
            "agents": len(agents),
            "sources": len(registry.sources),
        },
    }


def check(registry) -> list[dict]:
    findings: list[dict] = []
    for module in registry.modules:
        extraction = dict(module.extraction or {})
        if not extraction.get("by"):
            findings.append(refusals.finding("P1_PROV_AGENT_MISSING", module.id, "an agent in extraction.by", "anonymous"))
        if not extraction.get("date"):
            findings.append(refusals.finding("P1_PROV_DATE_MISSING", module.id, "a date in extraction.date", "undated"))
        if module.eli and not str(module.eli).startswith(("http://", "https://")):
            findings.append(refusals.finding("P1_ELI_MALFORMED", module.id, "an http(s) identifier", str(module.eli)))
    for source in sorted(registry.sources.values(), key=lambda s: s.id):
        if not getattr(source, "url", None) or not getattr(source, "licence", None):
            findings.append(refusals.finding("P1_SOURCE_UNPINNED", source.id, "url and licence", "missing"))
    return findings


def render(payload: dict) -> str:
    counts = payload["counts"]
    lines = [
        f"provenance: {counts['modules']} modules, {counts['agents']} agents, {counts['sources']} sources",
        f"  entities {counts['entities']}  activities {counts['activities']}",
    ]
    for agent in payload["agents"]:
        made = sum(1 for activity in payload["activities"] if activity["agent"] == agent["id"])
        lines.append(f"  agent {agent['id']}: {made} module(s)")
    return "\n".join(lines)
