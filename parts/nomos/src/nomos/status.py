"""One screen of state: corpus, cells, library, registry, validation.

The repository has twenty-two commands. None of them answers "is everything
current", which is the question a person actually asks before reading anything.
This module gathers the cheap checks into one snapshot.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import cells, library
from .store import ROOT, Registry, build_index, load_schema, validate_module


def snapshot(registry: Registry | None = None) -> dict:
    registry = Registry.load() if registry is None else registry
    cell_report = cells.report(registry)
    sources = library.load_sources()
    queue = library.queue(sources)["items"]

    index_path = ROOT / "registry" / "index.json"
    current = False
    if index_path.exists():
        try:
            current = json.loads(index_path.read_text(encoding="utf-8")) == build_index(registry)
        except json.JSONDecodeError:
            current = False

    schema = load_schema("module.schema.json")
    validation = sum(len(validate_module(module, schema)) for module in registry.modules)

    return {
        "schema": "nomos.status/1",
        "modules": len(registry.modules),
        "atoms": sum(len(module.atoms) for module in registry.modules),
        "sources": len(registry.sources),
        "jurisdictions": sorted({module.jurisdiction for module in registry.modules}),
        "cells": cell_report["counts"],
        "library": {
            "sources": len(sources),
            "queue": len(queue),
            "adopted": sum(1 for entry in sources if entry.get("adopt")),
        },
        "registry_current": current,
        "validation_findings": validation,
    }


def render(payload: dict) -> str:
    cell_counts = payload["cells"]
    lines = [
        f"corpus:   {payload['modules']} modules, {payload['atoms']} atoms, {payload['sources']} sources "
        f"({', '.join(payload['jurisdictions'])})",
        f"cells:    {cell_counts['cells']} signatures, {cell_counts['archetypes']} archetypes, "
        f"{cell_counts['candidates']} candidates",
        f"library:  {payload['library']['sources']} sources, queue {payload['library']['queue']}, "
        f"adopted {payload['library']['adopted']}",
        f"registry: {'current' if payload['registry_current'] else 'STALE (run `nomos registry build`)'}",
        f"validate: {'clean' if payload['validation_findings'] == 0 else str(payload['validation_findings']) + ' finding(s)'}",
    ]
    return "\n".join(lines)
