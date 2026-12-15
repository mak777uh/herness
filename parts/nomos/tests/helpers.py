"""Shared fixtures for the test suite."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from nomos.anchors import normalize  # noqa: E402
from nomos.canonical import sha256_hex  # noqa: E402
from nomos.model import Module, Source, module_from_dict  # noqa: E402


def anchor(quote: str = "The controller shall process personal data.") -> dict:
    return {"quote": quote, "lang": "en", "sha256": sha256_hex(normalize(quote).encode("utf-8"))}


def make_module(
    mid: str,
    *,
    relation: str = "duty",
    bearer: str = "controller",
    counterparty: str | None = "data_subject",
    verb: str = "process",
    obj: str = "personal_data",
    action_class: str = "process_personal_data",
    negated: bool = False,
    conditions: list[str] | None = None,
    applies: bool | None = True,
    anchor_value: dict | str | None = None,
    jurisdiction: str = "UK",
    instrument: str = "regulation",
    valid_from: str = "2018-05-25",
    excepts: list[str] | None = None,
    escapes: list[dict] | None = None,
    alternative: bool = False,
    tags: list[str] | None = None,
) -> Module:
    raw = {
        "schema": "nomos.module/1",
        "id": mid,
        "title": mid,
        "jurisdiction": jurisdiction,
        "source": "test-source",
        "locator": "test",
        "instrument": instrument,
        "status": "in_force",
        "valid_from": valid_from,
        "terms": [],
        "atoms": [
            {
                "id": "a1",
                "relation": relation,
                "bearer": bearer,
                "counterparty": counterparty,
                "action": {"verb": verb, "object": obj, "class": action_class, "negated": negated},
                "conditions": conditions or [],
                "applies": applies,
                "excepts": excepts or [],
                "alternative": alternative,
                "anchor": None
                if anchor_value == "none"
                else (anchor() if anchor_value is None else anchor_value),
            }
        ],
        "escapes": escapes or [],
        "conflicts_policy": {"default": "refuse"},
        "extraction": {"method": "manual", "by": "tests"},
        "tags": tags or [],
    }
    return module_from_dict(raw)


def registry(modules: list[Module]):
    from nomos.store import Registry

    source = Source(
        id="test-source",
        title="Synthetic test source",
        publisher="tests",
        url="https://example.invalid/test",
        kind="official",
        retrieved_at="2026-11-01",
        text_sha256="0" * 64,
        lang="en",
        instrument="regulation",
        jurisdiction="UK",
    )
    return Registry(modules, {"test-source": source})
