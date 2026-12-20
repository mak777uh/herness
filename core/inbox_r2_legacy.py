"""T-370 helper: legacy T-340/T-357 detection and lost_raw messages (read-only).

Kept separate from core/inbox_r2.py so the main checker is a short orchestrator:
`inbox_r2` calls these helpers without any filesystem or global side effects.
"""
from __future__ import annotations
from typing import Any


def has_item_raw(items: dict[str, dict]) -> bool:
    return any(isinstance(item.get("raw"), str) for item in items.values())


def layout_name(*, legacy_layout: bool, raw_envelopes_present: bool) -> str:
    if raw_envelopes_present:
        return "envelopes"
    return "legacy_t357_items_only" if legacy_layout else "t340_no_raw_on_disk"


def is_item_fallback(item: dict[str, Any]) -> bool:
    why = item.get("why")
    return isinstance(why, str) and why.lstrip().startswith("fallback")


def is_legacy_t357_layout(*, items: dict[str, dict], raw_messages: list, require_envelopes: bool) -> bool:
    """T-357 layout: zero envelopes, not required, items carry duplicated raw."""
    if raw_messages or require_envelopes:
        return False
    return has_item_raw(items)
