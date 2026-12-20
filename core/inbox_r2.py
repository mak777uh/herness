"""T-370 / INBOX-R2 §3.6 conservation gate — pure, read-only code check.

Raw owner message -> atoms -> decisions -> refs -> derived state.

This module only reads a parsed `herness.gtd.r1` object (dict).  It never writes,
never executes anything, imports no store/network/process modules.  A problem is
a typed `Problem(code, ref, message)`; an empty list means the checked object is
balanced.  The gate catches STRUCTURAL loss (lost raw, orphan decision, stale
derived state, eternal pending, broken refs, duplicate envelope, etc.), not
semantic misrouting of triage; planted-defect recall lives in gate_probe's
`inbox` profile.

Contract (see docs/audits/HERNESS-INBOX-R2-20261219.md §3.6 and docs/INBOX-R1.md):
  * every raw envelope is covered by at least one atom/fallback note (parent_id =
    raw.id) — a raw with no covering atom is a lost raw;
  * every atom belongs to an existing parent (raw envelope or another atom);
    a chat/audit atom without a raw envelope violates raw provenance;
  * raw_messages are unique by id; quick capture without a parent deduplicates
    by its own id; a raw envelope must carry non-empty text;
  * every decision references an existing atom (item_id in items);
  * decision outcome is a closed enum; author is `agent` (INBOX-R1);
  * derived state = state of the LAST appended decision for the item
    (no decision -> new);
  * pending forever: an item undecided (state new) or needs_context for longer
    than `max_age_s` is flagged; `eternal_pending` means age is unbounded/missing;
  * decision references (goal_refs/task_refs/note_refs) and item links must be
    non-empty strings.

NOTE on versions: the older T-357 `herness.gtd.r1` (pure Rust snapshot) stores raw
messages only duplicated in `items[].raw` and may have zero `raw_messages[]`
(a whole-file fallback).  The gate distinguishes:
  - legacy T-357 layout (no raw_messages at all, items[].raw present): checked by
    per-atom raw presence + parent_id resolve among items/raw; NOT flagged as
    `lost_raw` for missing envelopes (recorded as `legacy_no_envelopes` info);
  - envelope layout (raw_messages present, as produced by T-363 append_raw_capture
    / append_split): every envelope must be covered.
Set `require_envelopes=True` to require raw envelopes even for legacy files.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from .inbox_r2_legacy import is_item_fallback, is_legacy_t357_layout, layout_name

SCHEMA = "herness.gtd.r1"
OUTCOMES = ("task", "subgoal", "reference", "someday", "ignored", "needs_context")
DECISION_STATES = {
    "task": "triaged",
    "subgoal": "triaged",
    "reference": "triaged",
    "someday": "deferred",
    "ignored": "deferred",
    "needs_context": "needs_context",
}
OPEN_STATES = ("new", "needs_context")
DEFAULT_MAX_AGE_S = 24 * 3600.0


@dataclass
class Problem:
    code: str
    ref: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "ref": self.ref, "message": self.message}


@dataclass
class ConservationReport:
    problems: list[Problem] = field(default_factory=list)
    items: dict[str, str] = field(default_factory=dict)          # item id -> derived state
    last_decision: dict[str, int] = field(default_factory=dict)  # item id -> index of last decision
    undecided: list[str] = field(default_factory=list)
    needs_context: list[str] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.problems

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema": "herness.inbox.conservation.v1",
            "ok": self.ok,
            "problems": [p.as_dict() for p in self.problems],
            "items": self.items,
            "last_decision": self.last_decision,
            "undecided": self.undecided,
            "needs_context": self.needs_context,
            "metrics": self.metrics,
        }


def _parse_at(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    try:
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def _now_ts(now: datetime | str | float | int) -> float:
    if isinstance(now, (int, float)) and not isinstance(now, bool):
        return float(now)
    parsed = _parse_at(now) if isinstance(now, str) else now
    if parsed is None:
        raise ValueError("now: expected timezone-aware datetime, RFC3339 string or epoch seconds")
    if parsed.tzinfo is None:
        raise ValueError("now: naive datetime is not accepted")
    return parsed.astimezone(timezone.utc).timestamp()


def _str_list(value: Any) -> list | None:
    return value if isinstance(value, list) else None


def check_conservation(gtd: Any, *, now: datetime | str | float | int | None = None,
                       max_age_s: float = DEFAULT_MAX_AGE_S,
                       require_envelopes: bool = False,
                       ttl_s: float | None = None) -> ConservationReport:
    """Check the conservation law over one parsed gtd object (pure, read-only).

    `ttl_s` is the optional per-check freshness threshold; by default the
    audit-level `max_age_s` (24h) is used so "вечный pending" is visible without
    inventing a production TTL.  Thresholds are parameters, not policy claims.
    """
    report = ConservationReport()
    problems = report.problems

    def bad(code: str, ref: str, message: str) -> None:
        problems.append(Problem(code, ref, message))

    if not isinstance(gtd, dict):
        bad("invalid_root", "$", "gtd: expected a JSON object")
        return _finish(report, max_age_s)
    if gtd.get("schema") != SCHEMA:
        bad("schema", "$", f"schema must be {SCHEMA}, got {gtd.get('schema')!r}")
    items_raw = gtd.get("items", [])
    decisions_raw = gtd.get("decisions", [])
    raws_raw = gtd.get("raw_messages", [])
    if not isinstance(items_raw, list):
        bad("invalid_items", "items", "items: expected a list")
        items_raw = []
    if not isinstance(decisions_raw, list):
        bad("invalid_decisions", "decisions", "decisions: expected a list")
        decisions_raw = []
    if not isinstance(raws_raw, list):
        bad("invalid_raw_messages", "raw_messages", "raw_messages: expected a list")
        raws_raw = []
    # duplicate delivery: two raw envelopes claiming the same source message id
    seen_source: dict[str, str] = {}
    for raw in raws_raw:
        if isinstance(raw, dict):
            sid = raw.get("source_message_id")
            if isinstance(sid, str) and sid.strip():
                if sid in seen_source:
                    bad("duplicate_source_message_id", raw.get("id", "$"),
                        f"raw envelope repeats source_message_id {sid!r} "
                        f"(first in {seen_source[sid]})")
                else:
                    seen_source[sid] = str(raw.get("id"))

    items: dict[str, dict] = {}
    for index, item in enumerate(items_raw):
        if not isinstance(item, dict):
            bad("invalid_item", f"items[{index}]", "item must be an object")
            continue
        item_id = item.get("id")
        if not isinstance(item_id, str) or not item_id.strip():
            bad("item_id", f"items[{index}]", "item id must be a non-empty string")
            continue
        if item_id in items:
            bad("duplicate_item_id", item_id, f"duplicate item id {item_id!r}")
            continue
        items[item_id] = item
        if not isinstance(item.get("text"), str) or not item["text"].strip():
            bad("empty_text", item_id, f"item {item_id}: text is empty")
        # legacy T-340 items may omit raw; T-357+ always carries raw (normalized text)
        if "raw" in item and (not isinstance(item["raw"], str)):
            bad("raw_type", item_id, f"item {item_id}: raw must be a string")

    raws: dict[str, dict] = {}
    for index, raw in enumerate(raws_raw):
        if not isinstance(raw, dict):
            bad("invalid_raw", f"raw_messages[{index}]", "raw envelope must be an object")
            continue
        raw_id = raw.get("id")
        if not isinstance(raw_id, str) or not raw_id.strip():
            bad("raw_id", f"raw_messages[{index}]", "raw envelope id must be a non-empty string")
            continue
        if raw_id in raws:
            bad("duplicate_raw_id", raw_id, f"duplicate raw envelope id {raw_id!r}")
            continue
        if raw_id in items:
            bad("raw_item_collision", raw_id, f"raw id {raw_id!r} collides with an item id")
        raws[raw_id] = raw
        if not isinstance(raw.get("text"), str) or not raw["text"].strip():
            bad("empty_raw_text", raw_id, f"raw envelope {raw_id}: text is empty")

    # Two storage layouts (see docs/INBOX-R1.md §1): envelopes present ->
    # every envelope must be covered by an atom/fallback; zero envelopes ->
    # legacy T-357 layout where raw is duplicated on each item and parent_id
    # is a provenance pointer only (not resolvable to an envelope).
    # legacy T-357 layout = zero raw envelopes, but items still carry duplicated
    # `raw` text.  T-340 legacy (no envelopes AND no item.raw on disk) is NOT a
    # legitimate layout: its raw exists only after Rust normalizes text on load,
    # i.e. the stored raw is absent — the gate must flag it (lost_raw).
    legacy_layout = is_legacy_t357_layout(items=items, raw_messages=raws_raw,
                                          require_envelopes=require_envelopes)
    report.metrics["layout"] = layout_name(legacy_layout=legacy_layout,
                                           raw_envelopes_present=bool(raws_raw) or require_envelopes)

    # --- coverage: raw -> atoms -------------------------------------------
    covering: dict[str, int] = {raw_id: 0 for raw_id in raws}
    fallback_count = 0
    for item_id, item in items.items():
        kind = item.get("kind")
        if kind not in ("task", "note") and "kind" in item:
            bad("item_kind", item_id, f"item {item_id}: kind must be task|note, got {kind!r}")
        parent = item.get("parent_id", "")
        if parent is None:
            parent = ""
        if not isinstance(parent, str):
            bad("parent_type", item_id, f"item {item_id}: parent_id must be a string")
            continue
        has_raw_field = "raw" in item
        raw_text = item.get("raw", "")
        raw_ok = has_raw_field and isinstance(raw_text, str) and bool(raw_text.strip())
        if has_raw_field and not isinstance(raw_text, str):
            bad("raw_type", item_id, f"item {item_id}: raw must be a string")
            raw_text = ""
        lost = None
        if has_raw_field and isinstance(raw_text, str) and not raw_text.strip() and not legacy_layout:
            bad("empty_item_raw", item_id, f"item {item_id}: raw text is empty")
        if legacy_layout:
            # T-357 layout: raw lives on the item; parent_id points to a raw
            # envelope that is not stored.  Deep coverage is the item raw text.
            if has_raw_field and not raw_ok:
                lost = f"item {item_id}: raw text is empty in legacy layout"
            if is_item_fallback(item):
                fallback_count += 1
        elif parent and parent in raws:
            covering[parent] += 1
            if is_item_fallback(item):
                fallback_count += 1
            envelope_text = raws[parent].get("text")
            if isinstance(envelope_text, str) and isinstance(raw_text, str) \
                    and raw_text.strip() and raw_text.strip() != envelope_text.strip():
                bad("raw_mismatch", item_id,
                    f"item {item_id}: raw text differs from envelope {parent}")
        elif parent and parent in items:
            pass  # child of another atom (allowed by INBOX-R1)
        elif parent:
            if raws:
                bad("orphan_parent", item_id, f"item {item_id}: parent_id {parent!r} not found")
            else:
                lost = (f"item {item_id}: has parent_id {parent!r} without stored raw "
                        f"or envelope (Rust normalizes raw from text on load only)")
        elif not has_raw_field:
            lost = (f"item {item_id}: no stored raw and no envelope "
                    f"(Rust normalizes raw from text on load only)")
        else:
            source = item.get("source")
            if "kind" in item and source in ("chat", "audit"):
                bad("atom_without_envelope", item_id,
                    f"item {item_id}: source={source} atom has no raw envelope parent")
            # quick capture without parent: its own raw is the evidence
            if not raw_ok:
                lost = f"item {item_id}: no raw envelope parent and no own raw text"
        if lost is not None:
            bad("lost_raw", item_id, lost)
    if not legacy_layout:
        for raw_id, count in covering.items():
            if count == 0:
                bad("lost_raw", raw_id, f"raw envelope {raw_id} is not covered by any atom/fallback")

    # --- decisions -> atoms, closed enums, derived state -------------------
    last_index: dict[str, int] = {}
    for index, decision in enumerate(decisions_raw):
        ref = f"decisions[{index}]"
        if not isinstance(decision, dict):
            bad("invalid_decision", ref, "decision must be an object")
            continue
        item_id = decision.get("item_id")
        if not isinstance(item_id, str) or not item_id.strip():
            bad("decision_item_missing", ref, "decision has no item_id")
            continue
        if item_id not in items:
            bad("orphan_decision", ref, f"decision {index} references missing item {item_id!r}")
        outcome = decision.get("outcome")
        if outcome not in OUTCOMES:
            bad("decision_outcome", ref, f"decision {index}: unknown outcome {outcome!r}")
        author = decision.get("author")
        if author != "agent":
            bad("decision_author", ref, f"decision {index}: author must be agent, got {author!r}")
        why = decision.get("why")
        if not isinstance(why, str) or not why.strip():
            bad("decision_why", ref, f"decision {index}: why must be non-empty")
        if _parse_at(decision.get("at")) is None:
            bad("decision_at", ref, f"decision {index}: at must be RFC3339 with timezone")
        for key in ("goal_refs", "task_refs", "note_refs"):
            values = decision.get(key, [])
            if not isinstance(values, list):
                bad("decision_refs", ref, f"decision {index}: {key} must be a list")
                continue
            for value in values:
                if not isinstance(value, str) or not value.strip():
                    bad("decision_refs", ref, f"decision {index}: blank ref in {key}")
        if item_id in items:
            last_index[item_id] = index

    for item_id, item in items.items():
        if item_id in last_index:
            last = decisions_raw[last_index[item_id]]
            outcome = last.get("outcome") if isinstance(last, dict) else None
            state = DECISION_STATES.get(outcome, "invalid")
        else:
            state = "new"
        report.items[item_id] = state
        explicit = item.get("derived_state")
        if explicit is not None and explicit != state:
            bad("derived_state", item_id,
                f"item {item_id}: derived_state {explicit!r} != last decision state {state!r}")

    # --- age metrics ------------------------------------------------------
    now_ts = _now_ts(now) if now is not None else None
    threshold = float(ttl_s) if ttl_s is not None else float(max_age_s)
    ages: list[float] = []
    for item_id, item in items.items():
        state = report.items[item_id]
        if state not in OPEN_STATES:
            continue
        decided_at: datetime | None = None
        if item_id in last_index:
            last = decisions_raw[last_index[item_id]]
            if isinstance(last, dict):
                decided_at = _parse_at(last.get("at"))
        else:
            decided_at = _parse_at(item.get("at"))
        if decided_at is None:
            bad("eternal_pending", item_id,
                f"item {item_id}: {state} has no parseable age anchor (age is unbounded)")
            ages.append(float("inf"))
            continue
        if now_ts is not None:
            age = max(0.0, now_ts - decided_at.timestamp())
            ages.append(age)
            if age > threshold:
                bad("stale_pending", item_id,
                    f"item {item_id}: {state} for {age:.0f}s > threshold {threshold:.0f}s")
    report.last_decision = last_index
    report.undecided = [i for i, s in report.items.items() if s == "new"]
    report.needs_context = [i for i, s in report.items.items() if s == "needs_context" and i in items]

    if now_ts is not None and ages:
        finite = [a for a in ages if a != float("inf")]
        report.metrics["undecided_age_max"] = max(finite) if finite else None
        report.metrics["undecided_age_max_infinite"] = len(finite) != len(ages)
    elif ages:
        report.metrics["undecided_age_max"] = None
    else:
        report.metrics["undecided_age_max"] = 0.0
    report.metrics["raw_total"] = len(raws)
    report.metrics["atoms_total"] = len(items)
    report.metrics["decisions_total"] = len(decisions_raw)
    # "orphan" is the loss metric (lost_raw + orphan_* refs).  Stale/eternal
    # pending and invalid enums are separate problems and do not inflate it.
    report.metrics["orphan"] = sum(1 for p in problems
                                   if p.code in ("orphan_decision", "orphan_parent", "lost_raw"))
    report.metrics["orphan_decisions"] = sum(1 for p in problems if p.code == "orphan_decision")
    report.metrics["lost_raw"] = sum(1 for p in problems if p.code == "lost_raw")
    report.metrics["fallback_atoms"] = fallback_count
    report.metrics["fallback_share"] = (fallback_count / len(items)) if items else 0.0
    report.metrics["needs_context"] = len(report.needs_context)
    report.metrics["needs_context_share"] = (len(report.needs_context) / len(items)) if items else 0.0
    report.metrics["undecided"] = len(report.undecided)
    report.metrics["uncovered_raw"] = sum(1 for c in covering.values() if c == 0) if not legacy_layout else 0
    report.metrics["legacy_layout"] = legacy_layout
    report.metrics["pending_threshold_s"] = threshold
    # "decided_items" is only informational for share denominators
    decided_items = sum(1 for s in report.items.values() if s not in OPEN_STATES)
    report.metrics["decided_items"] = decided_items
    return _finish(report, max_age_s)


def _finish(report: ConservationReport, max_age_s: float) -> ConservationReport:
    report.metrics["max_age_s"] = float(max_age_s)
    return report
