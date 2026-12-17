"""T-266 / E-0208 opt-in host B1 5+5 slot validator.

Pure host-side deterministic validation; no LLM, network, loopmod, or sealed
contract changes. B1/B5 questions and budgets are untouched. Semantic truth is
a separate manual/holdout review — a host-valid slot set is not a semantic pass.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

B1_SLOT_SCHEMA = "b1-slots-v1"
GROUPS = ("working", "undeclared")
SLOTS_PER_GROUP = 5
EXPECTED_IDS = tuple(f"{group}-{i}" for group in GROUPS for i in range(1, SLOTS_PER_GROUP + 1))


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _norm(value: str) -> str:
    return " ".join(value.split()).casefold()


def _source_lines(value: Any) -> list[str] | None:
    if isinstance(value, str):
        return value.splitlines()
    if isinstance(value, (list, tuple)) and all(isinstance(line, str) for line in value):
        return list(value)
    return None


def validate_b1_slots(
    plan: dict[str, Any],
    subanswers: list[dict[str, Any]],
    sources: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Validate a B1 10-slot result (5 working + 5 undeclared).

    Each subanswer may carry a ``slots`` list; slots are aggregated across the
    planned subtasks. ``sources`` maps canonical /mnt paths to source text or a
    sequence of source lines (line numbers are 1-based). Validation checks types,
    exact 5+5 counts, unique stable slot IDs/statements/support, quote presence
    on the cited source line, wrong sources and conflicting support. Missing or
    invalid slots are returned in ``unfilled``. No answer is coerced or repaired.
    """
    if not isinstance(plan, dict) or not plan.get("decomposed"):
        raise ValueError("plan is not a decomposed task")
    subtasks = plan.get("subtasks") or []
    allowed_sources: set[str] = set()
    for st in subtasks:
        if isinstance(st, dict) and isinstance(st.get("files"), list):
            allowed_sources.update(f for f in st["files"] if isinstance(f, str))
    if not allowed_sources and isinstance(plan.get("files"), list):
        allowed_sources.update(f for f in plan["files"] if isinstance(f, str))

    errors: list[str] = []
    src_map = sources if isinstance(sources, Mapping) else None
    if src_map is None:
        errors.append("sources_unavailable")

    # T-265's duplicate subtask protection remains active on this opt-in path.
    sub_seen: dict[str, Any] = {}
    duplicate_subtask_ids: set[str] = set()
    for item in subanswers if isinstance(subanswers, list) else []:
        if not isinstance(item, dict):
            continue
        sid = item.get("subtask_id") or item.get("id")
        if isinstance(sid, str) and sid:
            if sid in sub_seen:
                duplicate_subtask_ids.add(sid)
            else:
                sub_seen[sid] = item
    errors.extend(f"duplicate_subtask_id:{sid}" for sid in sorted(duplicate_subtask_ids))

    raw: list[tuple[Any, int, Any]] = []
    for item in subanswers if isinstance(subanswers, list) else []:
        if not isinstance(item, dict):
            continue
        sid = item.get("subtask_id") or item.get("id")
        if "slots" not in item or item.get("slots") is None:
            continue
        slots = item.get("slots")
        if not isinstance(slots, list):
            errors.append(f"slots_not_list:{sid or '?'}")
            continue
        for idx, slot in enumerate(slots):
            raw.append((sid, idx, slot))

    ids_seen: dict[str, list[int]] = {}
    for idx, (_sid, _inner, slot) in enumerate(raw):
        if isinstance(slot, dict):
            slot_id = slot.get("slot_id")
            if isinstance(slot_id, str) and slot_id:
                ids_seen.setdefault(slot_id, []).append(idx)
    duplicate_ids = sorted(slot_id for slot_id, indexes in ids_seen.items() if len(indexes) > 1)
    errors.extend(f"duplicate_slot_id:{slot_id}" for slot_id in duplicate_ids)

    valid_by_id: dict[str, dict[str, Any]] = {}
    seen_stmt: dict[str, tuple[str, tuple[str, int, str]]] = {}
    seen_support: dict[tuple[str, int, str], str] = {}
    duplicate_statements: set[str] = set()
    duplicate_supports: set[str] = set()
    conflicts: list[dict[str, Any]] = []

    for _sid, inner, slot in raw:
        if not isinstance(slot, dict):
            errors.append(f"invalid_slot_object:{_sid or '?'}:{inner}")
            continue
        slot_id = slot.get("slot_id")
        group = slot.get("group")
        statement = slot.get("statement")
        source = slot.get("source")
        line = slot.get("line")
        quote = slot.get("quote")
        reasons: list[str] = []
        if not isinstance(slot_id, str) or not slot_id:
            reasons.append("invalid_slot_id")
        elif slot_id not in EXPECTED_IDS:
            reasons.append("unknown_slot_id")
        elif len(ids_seen.get(slot_id, [])) > 1:
            reasons.append("duplicate_slot_id")
        if group not in GROUPS:
            reasons.append("invalid_group")
        elif isinstance(slot_id, str) and slot_id in EXPECTED_IDS and not slot_id.startswith(group + "-"):
            reasons.append("slot_id_group_mismatch")
        if not _nonempty(statement):
            reasons.append("invalid_statement")
        if not _nonempty(source):
            reasons.append("invalid_source")
        elif source not in allowed_sources:
            reasons.append("wrong_source")
        line_ok = isinstance(line, int) and not isinstance(line, bool) and line >= 1
        if not line_ok:
            reasons.append("invalid_line")
        if not _nonempty(quote):
            reasons.append("invalid_quote")
        line_text: str | None = None
        if _nonempty(source) and source in allowed_sources:
            if src_map is None:
                reasons.append("sources_unavailable")
            else:
                lines = _source_lines(src_map.get(source))
                if lines is None:
                    reasons.append("source_unavailable")
                elif line_ok:
                    if line > len(lines):
                        reasons.append("line_out_of_range")
                    else:
                        line_text = lines[line - 1]
        if _nonempty(quote) and line_text is not None and quote not in line_text:
            reasons.append("quote_not_on_source_line")
        if reasons:
            errors.append(f"invalid_slot:{slot_id if isinstance(slot_id, str) else '?'}:{'|'.join(sorted(set(reasons)))}")
            continue

        stmt_key = _norm(statement)
        support_key = (source, line, _norm(quote))
        bad = False
        if stmt_key in seen_stmt:
            previous_id, previous_support = seen_stmt[stmt_key]
            if previous_support == support_key:
                duplicate_statements.update({previous_id, slot_id})
                errors.append(f"duplicate_statement:{previous_id},{slot_id}")
            else:
                conflicts.append({
                    "statement": statement,
                    "slot_ids": [previous_id, slot_id],
                    "reason": "same_statement_different_source_or_quote",
                })
                errors.append(f"conflict_statement:{previous_id},{slot_id}")
            valid_by_id.pop(previous_id, None)
            bad = True
        if support_key in seen_support:
            previous_id = seen_support[support_key]
            if previous_id != slot_id:
                duplicate_supports.update({previous_id, slot_id})
                errors.append(f"duplicate_support:{previous_id},{slot_id}")
                valid_by_id.pop(previous_id, None)
                bad = True
        if bad:
            continue
        seen_stmt[stmt_key] = (slot_id, support_key)
        seen_support[support_key] = slot_id
        valid_by_id[slot_id] = slot

    counts = {
        group: sum(1 for sid, slot in valid_by_id.items() if slot.get("group") == group)
        for group in GROUPS
    }
    for group in GROUPS:
        if counts[group] != SLOTS_PER_GROUP:
            errors.append(f"group_count:{group}:{counts[group]}")
    unfilled = [slot_id for slot_id in EXPECTED_IDS if slot_id not in valid_by_id]
    errors.extend(f"missing_slot:{slot_id}" for slot_id in unfilled)
    if not raw:
        errors.append("no_slots")
    valid = bool(not errors and not unfilled and len(valid_by_id) == len(EXPECTED_IDS)
                 and all(counts[group] == SLOTS_PER_GROUP for group in GROUPS))
    status = "complete" if valid else ("incomplete" if unfilled else "invalid")
    return {
        "schema": B1_SLOT_SCHEMA,
        "valid": valid,
        "status": status,
        "slots": [dict(valid_by_id[slot_id]) for slot_id in EXPECTED_IDS if slot_id in valid_by_id],
        "unfilled": unfilled,
        "filled": len(valid_by_id),
        "expected": len(EXPECTED_IDS),
        "counts": counts,
        "errors": errors,
        "duplicates": duplicate_ids,
        "duplicate_statements": sorted(duplicate_statements),
        "duplicate_supports": sorted(duplicate_supports),
        "duplicate_subtask_ids": sorted(duplicate_subtask_ids),
        "conflicts": conflicts,
        "semantic_review_required": True,
        "semantic_verdict": None,
        "verdict_scope": "host_slots_only",
    }
